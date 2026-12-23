"""Working-tree canon: versions, Skills, checkpoints, references, conformance.

Also the methodology fingerprint and the snapshot export. Every check takes explicit
paths or already-read file facts and returns a `Check`, so it can be called directly.
This module parses identity and structure only; it never interprets a methodology
rule.
"""

from __future__ import annotations

import json
import re
import secrets
import sys
import tempfile
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Final, override

from . import checks
from .attestation import BYTE_ORDER_MARK, sha256_hex, split_lines
from .checks import Check
from .gitio import Git, ProcessError, run_process
from .manifest import (
    Manifest,
    ProfileSpec,
    SkillSpec,
    VersionSource,
    profile_effective,
    profile_read_required,
)

FINGERPRINT_HEADER: Final[str] = "ijos-methodology-fingerprint-v1\n"
HEADER_WINDOW: Final[int] = 40
CONFORMANCE_TIMEOUT: Final[float] = 300.0
SUMMARY_LIMIT: Final[int] = 200
DETAIL_ITEMS: Final[int] = 6
SNAPSHOT_DIRECTORY: Final[str] = "ijos-agent-snapshots"
SNAPSHOT_MODE: Final[int] = 0o444
STAGE_VOCABULARY_KEYS: Final[tuple[str, str]] = ("_vocabulary", "stage")
MANDATORY_REFERENCE_PREFIXES: Final[tuple[str, ...]] = ("Templates/", "Knowledge/", "Methodology/")

_VERSION: Final[re.Pattern[str]] = re.compile(r"^v?(\d+)\.(\d+)(?:\.(\d+))?$")
_SKILLS_ROW: Final[re.Pattern[str]] = re.compile(
    r"^\|\s*Skill\s+(\d{2})\s*\|\s*\*\*(.+?)\*\*\s*\|\s*(.+?)\s*\|\s*`(.+?)`\s*\|"
)
_CHECKPOINT_NUMBER: Final[re.Pattern[str]] = re.compile(r"Checkpoint\s+(\d+)")
_REFERENCE: Final[re.Pattern[str]] = re.compile(
    r"`((?:Templates|Knowledge|Methodology|Docs|Tests|Tools|Capabilities|Runtime|Agents)"
    r"/[A-Za-z0-9_./-]+)`"
)


class SnapshotError(RuntimeError):
    """The bound commit is missing, or its files do not hash to the recorded values."""


# --------------------------------------------------------------------------- #
# Versions
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True, order=True)
class Version:
    """An IJOS version compared as an integer triple: `0.5` equals `0.5.0`."""

    major: int
    minor: int
    patch: int = 0

    @override
    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"


def parse_version(text: object) -> Version | None:
    """`X.Y` or `X.Y.Z` with an optional leading `v`; anything else is `None`."""
    if not isinstance(text, str):
        return None
    match = _VERSION.match(text.strip())
    if match is None:
        return None
    return Version(int(match.group(1)), int(match.group(2)), int(match.group(3) or 0))


def read_version_source(root: Path, source: VersionSource) -> tuple[Version | None, str]:
    """The version one source declares, and the reason when there is none."""
    try:
        text = (root / source.path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None, "unreadable"
    if source.kind == "regex" and source.pattern is not None:
        match = re.search(source.pattern, text, re.MULTILINE)
        if match is None:
            return None, "no version declaration"
        version = parse_version(match.group(1))
    else:
        try:
            value: Any = json.loads(text)
        except json.JSONDecodeError:
            return None, "not valid JSON"
        for part in (source.key or "").split("."):
            value = value.get(part) if isinstance(value, dict) else None
        version = parse_version(value)
    return version, "" if version is not None else "declaration is not a version"


@dataclass(frozen=True, slots=True)
class VersionReport:
    check: Check
    declared: Version | None
    sources: dict[str, str | None]


def check_versions(root: Path, manifest: Manifest) -> VersionReport:
    """V1: every version declaration parses, and all agree."""
    sources: dict[str, str | None] = {}
    found: list[Version] = []
    problems: list[str] = []
    for source in manifest.version_sources:
        version, reason = read_version_source(root, source)
        sources[source.path] = str(version) if version is not None else None
        if version is None:
            problems.append(f"{source.path}: {reason}")
        else:
            found.append(version)
    distinct = sorted(set(found))
    if not problems and len(distinct) > 1:
        declared = ", ".join(f"{path} {value}" for path, value in sources.items())
        problems.append(f"declarations disagree: {declared}")
    if problems:
        return VersionReport(checks.failed("V1", "; ".join(problems)), None, sources)
    declared_version = distinct[0]
    detail = f"{declared_version} in {len(sources)} declarations"
    return VersionReport(checks.passed("V1", detail), declared_version, sources)


def is_supported(manifest: Manifest, declared: Version) -> bool:
    minimum = parse_version(manifest.supported.minimum)
    below = parse_version(manifest.supported.below)
    return minimum is not None and below is not None and minimum <= declared < below


def check_supported(manifest: Manifest, declared: Version | None) -> Check:
    """V2: the declared version lies inside the agent's supported range."""
    if declared is None:
        return checks.skipped("V2", "not evaluated: no declared version (V1)")
    supported = manifest.supported
    span = f"{supported.minimum} up to, not including, {supported.below}"
    if is_supported(manifest, declared):
        return checks.passed("V2", f"{declared} is inside {span}")
    return checks.failed("V2", f"{declared} is outside the supported range {span}")


# --------------------------------------------------------------------------- #
# File facts
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class FileFacts:
    """Identity of one governing or methodology file: hash, size and lines."""

    path: str
    role: str
    exists: bool
    sha256: str | None
    size: int
    lines: tuple[str, ...]
    error: str | None

    @property
    def readable(self) -> bool:
        return self.exists and self.error is None and self.sha256 is not None

    @property
    def line_count(self) -> int:
        return len(self.lines)

    @property
    def text(self) -> str:
        return "\n".join(self.lines)

    def problem(self) -> str | None:
        """Why the file cannot be used, or `None`."""
        if not self.exists:
            return f"{self.path} is missing"
        if self.error is not None:
            return f"{self.path}: {self.error}"
        return None

    def summary(self) -> dict[str, Any]:
        return {
            "sha256": self.sha256,
            "bytes": self.size,
            "lines": self.line_count,
            "role": self.role,
        }


def facts_from_bytes(path: str, role: str, data: bytes) -> FileFacts:
    sha256 = sha256_hex(data)
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return FileFacts(path, role, True, sha256, len(data), (), "not valid UTF-8")
    return FileFacts(path, role, True, sha256, len(data), tuple(split_lines(text)), None)


def read_facts(root: Path, path: str, role: str) -> FileFacts:
    """Read one repository file; a missing or unreadable file is recorded, not raised."""
    target = root / path
    try:
        data = target.read_bytes()
    except FileNotFoundError:
        return FileFacts(path, role, False, None, 0, (), "missing")
    except OSError as exc:
        return FileFacts(path, role, target.exists(), None, 0, (), f"unreadable ({exc.strerror})")
    return facts_from_bytes(path, role, data)


@dataclass(frozen=True, slots=True)
class Canon:
    """The governing and methodology files of one source, read once."""

    governing: FileFacts
    process: FileFacts
    skills: dict[str, FileFacts]
    profiles: dict[str, FileFacts]

    def methodology(self) -> list[FileFacts]:
        """Process document, Skills and profiles, in manifest order."""
        return [self.process, *self.skills.values(), *self.profiles.values()]

    def by_path(self) -> dict[str, FileFacts]:
        return {facts.path: facts for facts in (self.governing, *self.methodology())}

    def bindable(self) -> dict[str, dict[str, Any]]:
        """Per-file facts of every readable methodology file, keyed by path."""
        return {facts.path: facts.summary() for facts in self.methodology() if facts.readable}


def load_canon(root: Path, manifest: Manifest) -> Canon:
    """Read `AGENTS.md`, the process document, the Skills and the profiles."""
    return Canon(
        governing=read_facts(root, manifest.governing.path, "governing"),
        process=read_facts(root, manifest.process.path, "process"),
        skills={spec.key: read_facts(root, spec.path, "skill") for spec in manifest.skills},
        profiles={
            spec.product: read_facts(root, spec.path, "profile") for spec in manifest.profiles
        },
    )


def _clean(line: str) -> str:
    return unicodedata.normalize("NFC", line.lstrip(BYTE_ORDER_MARK)).strip()


def _first_content_line(lines: Sequence[str]) -> str:
    for line in lines:
        cleaned = _clean(line)
        if cleaned:
            return cleaned
    return ""


def _listing(items: Sequence[str]) -> str:
    shown = ", ".join(items[:DETAIL_ITEMS])
    more = len(items) - DETAIL_ITEMS
    return f"{shown} and {more} more" if more > 0 else shown


# --------------------------------------------------------------------------- #
# V3: tracked and identical to HEAD
# --------------------------------------------------------------------------- #


def check_tracked_clean(git: Git | None, root: Path, manifest: Manifest) -> Check:
    """V3: governing and methodology files are tracked and identical to `HEAD`.

    A profile that exists neither in the working tree nor in git is not this check's
    concern: D3 reports a missing profile.
    """
    if git is None:
        return checks.skipped("V3", "not evaluated: git is unavailable (R1)")
    always = [
        manifest.governing.path,
        manifest.process.path,
        *(spec.path for spec in manifest.skills),
    ]
    profiles = [spec.path for spec in manifest.profiles]
    required = [*always, *(path for path in profiles if (root / path).exists())]
    untracked = git.untracked(required)
    status = git.status([*always, *profiles])
    if untracked is None or status is None:
        return checks.failed("V3", "git could not report the state of the files")
    problems: list[str] = []
    if untracked:
        problems.append(f"not tracked: {_listing(untracked)}")
    if status:
        problems.append(f"differs from HEAD: {_listing(status)}")
    count = len(required)
    return checks.decide("V3", problems, f"{count} files tracked and identical to HEAD")


# --------------------------------------------------------------------------- #
# G: governing file, checkpoints, stage vocabulary
# --------------------------------------------------------------------------- #


def check_governing(facts: FileFacts, manifest: Manifest) -> Check:
    """G1: the governing file is present with its anchors."""
    spec = manifest.governing
    title = (
        f"{spec.path} present, with its role statement and its pointer to {manifest.process.path}"
    )
    problem = facts.problem()
    if problem is not None:
        return checks.failed("G1", problem, title=title)
    problems: list[str] = []
    if facts.line_count < spec.min_lines:
        problems.append(f"{facts.line_count} lines, fewer than {spec.min_lines}")
    text = facts.text
    missing = sum(1 for anchor in spec.anchors if anchor not in text)
    if missing:
        problems.append(f"{missing} of {len(spec.anchors)} required anchors not found")
    return checks.decide("G1", problems, f"{facts.line_count} lines, anchors found", title=title)


def checkpoint_problems(facts: FileFacts, manifest: Manifest) -> list[str]:
    """Why a process document does not declare exactly the manifest's checkpoints."""
    spec = manifest.process
    problem = facts.problem()
    if problem is not None:
        return [problem]
    if facts.line_count < spec.min_lines:
        return [f"{facts.path} has {facts.line_count} lines, fewer than {spec.min_lines}"]
    cleaned = [_clean(line) for line in facts.lines]
    if spec.checkpoints_heading not in cleaned:
        return [f"heading '{spec.checkpoints_heading}' not found"]
    start = cleaned.index(spec.checkpoints_heading) + 1
    row = ""
    for line in cleaned[start:]:
        if line.startswith("#"):
            break
        if line.startswith("|"):
            row = line
            break
    if not row:
        return ["no checkpoint table under the checkpoints heading"]
    numbers = [int(number) for number in _CHECKPOINT_NUMBER.findall(row)]
    expected = list(spec.checkpoints)
    if numbers != expected:
        return [f"the checkpoint table declares {numbers}; exactly {expected} are expected"]
    return []


def check_checkpoints(facts: FileFacts, manifest: Manifest) -> Check:
    """G2: the process document declares exactly the expected checkpoints."""
    expected = ", ".join(str(number) for number in manifest.process.checkpoints)
    count = len(manifest.process.checkpoints)
    title = f"{manifest.process.path} declares exactly {count} checkpoints ({expected})"
    problems = checkpoint_problems(facts, manifest)
    return checks.decide("G2", problems, f"checkpoints {expected}", title=title)


def _load_json_object(path: Path) -> tuple[dict[str, Any] | None, str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, "missing"
    except (OSError, UnicodeDecodeError):
        return None, "unreadable"
    except json.JSONDecodeError:
        return None, "not valid JSON"
    if not isinstance(data, dict):
        return None, "not a JSON object"
    return data, ""


def check_stage_vocabulary(root: Path, manifest: Manifest) -> Check:
    """G3: the run-state template's stage vocabulary equals the manifest's stages."""
    template = manifest.dependencies.run_state_template
    title = f"Stage vocabulary in {template} equals the manifest's stages"
    data, reason = _load_json_object(root / template)
    if data is None:
        return checks.failed("G3", f"{template}: {reason}", title=title)
    value: Any = data
    for key in STAGE_VOCABULARY_KEYS:
        value = value.get(key) if isinstance(value, dict) else None
    expected = list(manifest.stage_names)
    if value != expected:
        return checks.failed(
            "G3", f"the template declares {value}; the manifest declares {expected}", title=title
        )
    return checks.passed("G3", " > ".join(expected), title=title)


# --------------------------------------------------------------------------- #
# S: Skills
# --------------------------------------------------------------------------- #


def check_skills_table(facts: FileFacts, manifest: Manifest) -> Check:
    """S0: the Skills table of the process document agrees with the manifest."""
    spec = manifest.process
    title = f"The Skills table in {spec.path} agrees with the manifest"
    problem = facts.problem()
    if problem is not None:
        return checks.failed("S0", problem, title=title)
    cleaned = [_clean(line) for line in facts.lines]
    if spec.skills_heading not in cleaned:
        return checks.failed("S0", f"heading '{spec.skills_heading}' not found", title=title)
    rows: set[tuple[str, str, str, str]] = set()
    for line in cleaned[cleaned.index(spec.skills_heading) + 1 :]:
        if line.startswith("#"):
            break
        match = _SKILLS_ROW.match(line)
        if match is not None:
            number, short_name, english, path = (group.strip() for group in match.groups())
            rows.add((number, short_name, english, path))
    expected = {
        (skill.number, unicodedata.normalize("NFC", skill.short_name), skill.english, skill.path)
        for skill in manifest.skills
    }
    if rows == expected:
        return checks.passed("S0", f"{len(rows)} Skills, as in the manifest", title=title)
    problems: list[str] = []
    missing = sorted(f"Skill {row[0]} ({row[2]})" for row in expected - rows)
    unknown = sorted(f"Skill {row[0]} ({row[2]})" for row in rows - expected)
    if missing:
        problems.append(f"not in the table as the manifest declares: {_listing(missing)}")
    if unknown:
        problems.append(f"in the table but not in the manifest: {_listing(unknown)}")
    return checks.failed("S0", "; ".join(problems), title=title)


def skill_check_id(skill: SkillSpec) -> str:
    """`S1`, `S2`, `S3`: the check ID follows the Skill number."""
    return f"S{int(skill.number)}"


def skill_problems(facts: FileFacts, skill: SkillSpec) -> list[str]:
    """Why a Skill file is missing, truncated or lacks its identity header."""
    problem = facts.problem()
    if problem is not None:
        return [problem]
    problems: list[str] = []
    if facts.line_count < skill.min_lines:
        problems.append(f"{facts.line_count} lines, fewer than {skill.min_lines}: truncated")
    heading = f"# Skill {skill.number}"
    if not _first_content_line(facts.lines).startswith(heading):
        problems.append(f"the first line is not '{heading}'")
    window = [_clean(line) for line in facts.lines[:HEADER_WINDOW]]
    short_name = unicodedata.normalize(
        "NFC", f"**Short name:** {skill.short_name} ({skill.english})"
    )
    if not any(line.startswith(short_name) for line in window):
        problems.append("the '**Short name:**' line of this Skill is not in the header")
    if not any(line.startswith("**Version:**") for line in window):
        problems.append("no '**Version:**' line in the header")
    return problems


def check_skill(facts: FileFacts, skill: SkillSpec) -> Check:
    """S1 to S3: the Skill file exists, is not truncated and carries its identity header."""
    title = (
        f"{skill.english} Skill (Skill {skill.number}): file exists, is not truncated, "
        "carries its identity header"
    )
    detail = f"{skill.path}, {facts.line_count} lines"
    return checks.decide(skill_check_id(skill), skill_problems(facts, skill), detail, title=title)


def check_methodology_directory(root: Path, manifest: Manifest) -> Check:
    """S4: the methodology directory holds no entry the manifest does not know.

    Entries whose name starts with a dot are operating-system metadata, not
    methodology, and are not counted.
    """
    known = {
        *(spec.path for spec in manifest.skills),
        *(spec.path for spec in manifest.profiles),
        *manifest.methodology_ignore,
    }
    directories = sorted(
        {
            str(PurePosixPath(path).parent)
            for path in (
                *(spec.path for spec in manifest.skills),
                *(spec.path for spec in manifest.profiles),
            )
        }
    )
    title = f"{', '.join(directories)}/ holds no file the manifest does not know"
    unknown: list[str] = []
    for directory in directories:
        try:
            names = sorted(entry.name for entry in (root / directory).iterdir())
        except OSError as exc:
            return checks.failed(
                "S4", f"{directory}/ cannot be listed: {exc.strerror}", title=title
            )
        unknown.extend(
            f"{directory}/{name}"
            for name in names
            if not name.startswith(".") and f"{directory}/{name}" not in known
        )
    if unknown:
        return checks.failed("S4", f"unknown: {_listing(unknown)}", title=title)
    return checks.passed("S4", "", title=title)


# --------------------------------------------------------------------------- #
# D: dependencies, references, profile, conformance
# --------------------------------------------------------------------------- #


def check_dependencies(root: Path, manifest: Manifest) -> tuple[Check, list[dict[str, Any]]]:
    """D1: the templates and knowledge files exist; the run-state template is JSON."""
    spec = manifest.dependencies
    listing: list[dict[str, Any]] = []
    problems: list[str] = []
    for path in (*spec.templates, *spec.knowledge):
        present = (root / path).is_file()
        listing.append({"path": path, "mandatory": True, "present": present})
        if not present:
            problems.append(f"{path} is missing")
    listing.append(
        {
            "path": spec.conformance,
            "mandatory": True,
            "present": (root / spec.conformance).is_file(),
        }
    )
    _data, reason = _load_json_object(root / spec.run_state_template)
    if reason and reason != "missing":
        problems.append(f"{spec.run_state_template}: {reason}")
    elif reason and spec.run_state_template not in spec.templates:
        problems.append(f"{spec.run_state_template} is missing")
    count = len(spec.templates) + len(spec.knowledge)
    return checks.decide("D1", problems, f"{count} files present"), listing


def check_references(root: Path, files: Sequence[FileFacts]) -> Check:
    """D2: every repository path the given files reference in backticks exists.

    A missing `Templates/`, `Knowledge/` or `Methodology/` path fails the check; a
    missing path under another prefix is advisory.
    """
    mandatory: dict[str, str] = {}
    advisory: dict[str, str] = {}
    total = 0
    for facts in files:
        if not facts.readable:
            continue
        for reference in sorted(set(_REFERENCE.findall(facts.text))):
            total += 1
            relative = reference.rstrip("/")
            if ".." not in PurePosixPath(relative).parts and (root / relative).exists():
                continue
            target = mandatory if reference.startswith(MANDATORY_REFERENCE_PREFIXES) else advisory
            target.setdefault(reference, facts.path)
    if mandatory:
        missing = [f"{reference} (in {source})" for reference, source in sorted(mandatory.items())]
        return checks.failed("D2", f"missing: {_listing(missing)}")
    if advisory:
        missing = [f"{reference} (in {source})" for reference, source in sorted(advisory.items())]
        return checks.warned("D2", f"advisory, missing: {_listing(missing)}")
    return checks.passed("D2", f"{total} references resolve")


def profile_problems(facts: FileFacts, profile: ProfileSpec) -> list[str]:
    """Why a profile file is missing, truncated or lacks its identity header."""
    problem = facts.problem()
    if problem is not None:
        return [problem]
    problems: list[str] = []
    if facts.line_count < profile.min_lines:
        problems.append(f"{facts.line_count} lines, fewer than {profile.min_lines}: truncated")
    if _first_content_line(facts.lines) != profile.title:
        problems.append(f"the first line is not '{profile.title}'")
    window = [_clean(line) for line in facts.lines[:HEADER_WINDOW]]
    if not any(line.startswith("**Version:**") for line in window):
        problems.append("no '**Version:**' line in the header")
    return problems


def check_profiles(
    profiles: Mapping[str, FileFacts],
    manifest: Manifest,
    product: str | None,
    *,
    all_mandatory: bool = False,
) -> Check:
    """D3: each product profile is present with its identity header.

    Mandatory for the profile a declared product requires (its own profile, or every
    profile for `UNCERTAIN`), and for every profile when `all_mandatory` is set; advisory
    otherwise.
    """
    names = " and ".join(spec.title.lstrip("# ") for spec in manifest.profiles) or "Product profile"
    title = f"{names} present with its identity header"
    blocking: list[str] = []
    advisory: list[str] = []
    for spec in manifest.profiles:
        problems = profile_problems(profiles[spec.product], spec)
        required = all_mandatory or profile_read_required(product, spec.product)
        (blocking if required else advisory).extend(problems)
    mandatory = all_mandatory or any(
        profile_read_required(product, spec.product) for spec in manifest.profiles
    )
    if blocking:
        return checks.failed("D3", "; ".join(blocking), mandatory=True, title=title)
    if advisory:
        detail = "advisory for this product: " + "; ".join(advisory)
        return checks.warned("D3", detail, mandatory=False, title=title)
    paths = ", ".join(spec.path for spec in manifest.profiles)
    return checks.passed("D3", paths, mandatory=mandatory, title=title)


def run_conformance(root: Path, manifest: Manifest) -> tuple[Check, dict[str, Any]]:
    """D4: the canonical conformance suite exits 0."""
    relative = manifest.dependencies.conformance
    title = f"The canonical conformance suite exits 0 ({relative})"
    script = root / relative
    if not script.is_file():
        info = {"ran": False, "exit_code": None, "summary": ""}
        return checks.failed("D4", f"{relative} is missing", title=title), info
    try:
        result = run_process(
            [sys.executable, "-I", "-B", str(script)], cwd=root, timeout=CONFORMANCE_TIMEOUT
        )
    except ProcessError as exc:
        info = {"ran": False, "exit_code": None, "summary": str(exc)[:SUMMARY_LIMIT]}
        return checks.failed("D4", str(exc), title=title), info
    rows = [row.strip() for row in result.text.splitlines() if row.strip()]
    if not rows:
        rows = [row.strip() for row in result.error_text.splitlines() if row.strip()]
    summary = rows[-1][:SUMMARY_LIMIT] if rows else ""
    info = {"ran": True, "exit_code": result.returncode, "summary": summary}
    if result.returncode != 0:
        detail = f"exit code {result.returncode}: {summary}" if summary else "non-zero exit code"
        return checks.failed("D4", detail, title=title), info
    return checks.passed("D4", summary, title=title), info


# --------------------------------------------------------------------------- #
# Effective set and fingerprint
# --------------------------------------------------------------------------- #


def effective_paths(
    manifest: Manifest, product: str | None, available: Mapping[str, Any]
) -> list[str]:
    """The effective set, in path order: process, Skills, and the profile a product needs.

    Before the product is declared the widest set applies. Only paths present in
    `available` are returned.
    """
    paths = [manifest.process.path, *(spec.path for spec in manifest.skills)]
    paths.extend(
        spec.path for spec in manifest.profiles if profile_effective(product, spec.product)
    )
    return sorted(path for path in paths if path in available)


def fingerprint(hashes: Mapping[str, str]) -> str:
    """SHA-256 over the header and one `<path>\\0<sha256>\\n` entry per file, in path order."""
    payload = FINGERPRINT_HEADER + "".join(f"{path}\0{hashes[path]}\n" for path in sorted(hashes))
    return sha256_hex(payload.encode("utf-8"))


def fingerprint_of(
    manifest: Manifest, product: str | None, files: Mapping[str, Mapping[str, Any]]
) -> tuple[str, list[str]]:
    """The fingerprint of the effective set of `files`, and that set."""
    effective = effective_paths(manifest, product, files)
    return fingerprint({path: str(files[path]["sha256"]) for path in effective}), effective


# --------------------------------------------------------------------------- #
# Snapshots
# --------------------------------------------------------------------------- #


def snapshot_root() -> Path:
    return Path(tempfile.gettempdir()) / SNAPSHOT_DIRECTORY


def snapshot_path(commit: str, path: str) -> Path:
    return snapshot_root() / commit / PurePosixPath(path)


def _matches(target: Path, sha256: str) -> bool:
    try:
        return target.is_file() and sha256_hex(target.read_bytes()) == sha256
    except OSError:
        return False


def read_bound_file(git: Git, commit: str, path: str, sha256: str) -> bytes:
    """Content of `path` at `commit`, verified against the recorded hash."""
    data = git.show(commit, path)
    if data is None:
        raise SnapshotError(f"{path} does not exist at the bound commit {commit[:7]}")
    if sha256_hex(data) != sha256:
        raise SnapshotError(f"{path} at the bound commit {commit[:7]} does not match its binding")
    return data


def export_snapshot(
    git: Git, commit: str, files: Mapping[str, Mapping[str, Any]], *, write: bool = True
) -> dict[str, Path]:
    """Verify the bound files of `commit` and export them to the snapshot directory.

    A snapshot file that is present and hashes to the recorded value is kept; a missing
    or wrong one is written again from `git show <commit>:<path>`. With `write` off
    nothing is written: the commit is verified and the paths are returned.
    Raises `SnapshotError` when the commit or a file is missing or does not match.
    """
    if git.resolve_commit(commit) != commit:
        raise SnapshotError(f"the bound commit {commit[:7]} is missing from the repository")
    exported: dict[str, Path] = {}
    for path, meta in files.items():
        sha256 = str(meta["sha256"])
        target = snapshot_path(commit, path)
        exported[path] = target
        if _matches(target, sha256):
            continue
        data = read_bound_file(git, commit, path, sha256)
        if not write:
            continue
        try:
            target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            temporary = target.with_name(f".{target.name}.{secrets.token_hex(6)}.tmp")
            temporary.write_bytes(data)
            temporary.chmod(SNAPSHOT_MODE)
            temporary.replace(target)
        except OSError as exc:
            raise SnapshotError(
                f"the snapshot of {path} cannot be written: {exc.strerror}"
            ) from exc
    return exported


def snapshot_canon(
    manifest: Manifest, commit: str, files: Mapping[str, Mapping[str, Any]], root: Path
) -> Canon:
    """The canon a snapshot-bound run reads: bound files from the snapshot directory.

    `AGENTS.md` is always read from the working tree.
    """

    def bound(path: str, role: str) -> FileFacts:
        if path not in files:
            return FileFacts(path, role, False, None, 0, (), "missing")
        target = snapshot_path(commit, path)
        try:
            return facts_from_bytes(path, role, target.read_bytes())
        except OSError as exc:
            return FileFacts(path, role, False, None, 0, (), f"unreadable ({exc.strerror})")

    return Canon(
        governing=read_facts(root, manifest.governing.path, "governing"),
        process=bound(manifest.process.path, "process"),
        skills={spec.key: bound(spec.path, "skill") for spec in manifest.skills},
        profiles={spec.product: bound(spec.path, "profile") for spec in manifest.profiles},
    )

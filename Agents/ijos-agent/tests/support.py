"""Synthetic repository factory and helpers for the IJOS Agent tests.

Everything here is synthetic: Subject A, Company One, `IJOS-Topic-One`. The factory
builds a git repository in a temporary directory that satisfies every Warm-up check and
holds a copy of the real controller, launcher and installer. The tests then drive that
copy through the launcher, as a session would, so they never read a real project and
never write to the real repository or to the user's home.

The helpers that recompute a hash (fingerprint, line digest, state integrity) follow
`SPECIFICATION.md` and the implementation brief, not the controller's code, so that a
test compares the controller with the specification.
"""

from __future__ import annotations

import atexit
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

TESTS_DIR: Final[Path] = Path(__file__).resolve().parent
AGENT_DIR: Final[Path] = TESTS_DIR.parent
REAL_REPOSITORY: Final[Path] = AGENT_DIR.parents[1]
AUDIT_DRIVER: Final[Path] = TESTS_DIR / "audit_driver.py"

STATUS_PREFIX: Final[str] = "IJOS-WARMUP STATUS: "
STOP_DIRECTIVE: Final[tuple[str, ...]] = (
    "STOP. This IJOS investigation is not authorized and must not proceed.",
    "Do not start or continue Discovery, Synthesis or Writing, do not research the subject",
    "by other means, and do not substitute generic research. Report the failed checks to",
    "the owner.",
)
NEXT_ACTION: Final[str] = "NEXT ACTION"

PENDING: Final[str] = "PENDING_ATTESTATION"
AUTHORIZED: Final[str] = "AUTHORIZED"
BLOCKED: Final[str] = "BLOCKED"
VERIFIED: Final[str] = "VERIFIED"
VALID: Final[str] = "VALID"

EXIT_OK: Final[int] = 0
EXIT_BLOCKED: Final[int] = 2
EXIT_USAGE: Final[int] = 64

GOVERNING: Final[str] = "AGENTS.md"
PROCESS: Final[str] = "Docs/ijos-process.md"
DISCOVERY: Final[str] = "Methodology/research-intake-orchestration-v1.md"
SYNTHESIS: Final[str] = "Methodology/research-synthesis-article-blueprint-v1.md"
WRITING: Final[str] = "Methodology/research-final-writing-editorial-revision-v1.md"
PROFILE: Final[str] = "Methodology/dossier-profile-v1.md"
LITE_PROFILE: Final[str] = "Methodology/lite-profile-v1.md"
CORPUS_PROFILE: Final[str] = "Methodology/corpus-profile-v1.md"
CHANGELOG: Final[str] = "CHANGELOG.md"
RUN_STATE_TEMPLATE: Final[str] = "Templates/run-state.json"
CONFORMANCE: Final[str] = "Tests/ijos-conformance/check.py"
CONFORMANCE_FAIL_MARKER: Final[str] = "Tests/ijos-conformance/FAIL"
CONFORMANCE_SUMMARY: Final[str] = "3/3 checks passed"
MANIFEST: Final[str] = "Agents/ijos-agent/manifest.json"
PROTOCOL: Final[str] = "Agents/ijos-agent/skill/SKILL.md"
REGISTRATION: Final[str] = "Agents/ijos-agent/local/registration.json"

STATE_FILE: Final[str] = "ijos-warmup.json"
REPORT_FILE: Final[str] = "ijos-warmup-report.md"
RUN_STATE_FILE: Final[str] = "run-state.json"
REGISTER_FILE: Final[str] = "owner-decision-register.md"
SNAPSHOT_DIRECTORY: Final[str] = "ijos-agent-snapshots"
BLOCKED_RECORD_DIRECTORY: Final[str] = "ijos-agent-warmup"

WORKSPACE_NAME: Final[str] = "IJOS-Topic-One"
PROJECT_NAME: Final[str] = "Subject A"
SESSION: Final[str] = "session-one"

# The release source, relative to an installation, so that every copy has its own.
RELEASE_SOURCE: Final[str] = "../releases.git"
CURRENT_VERSION: Final[str] = "0.5.0"
LEGACY_VERSION: Final[str] = "0.4.1"
LEGACY_LINE: Final[str] = "0.4.x"
CURRENT_CANON: Final[str] = "0.5"
LEGACY_CANON: Final[str] = "0.4"

STAGES: Final[tuple[str, ...]] = (
    "DISCOVERY",
    "RESEARCH",
    "SYNTHESIS",
    "WRITING",
    "MACHINE_COMPLETE",
)
STAGE_SKILL: Final[dict[str, str]] = {
    "DISCOVERY": DISCOVERY,
    "RESEARCH": DISCOVERY,
    "SYNTHESIS": SYNTHESIS,
    "WRITING": WRITING,
    "MACHINE_COMPLETE": WRITING,
}
SKILL_FILES: Final[tuple[str, ...]] = (DISCOVERY, SYNTHESIS, WRITING)
ARTICLE_SET: Final[tuple[str, ...]] = tuple(sorted((PROCESS, *SKILL_FILES)))
DOSSIER_SET: Final[tuple[str, ...]] = tuple(sorted((PROCESS, *SKILL_FILES, PROFILE)))
LITE_SET: Final[tuple[str, ...]] = tuple(sorted((PROCESS, *SKILL_FILES, LITE_PROFILE)))
CORPUS_SET: Final[tuple[str, ...]] = tuple(sorted((PROCESS, *SKILL_FILES, CORPUS_PROFILE)))
WIDEST_SET: Final[tuple[str, ...]] = tuple(
    sorted((PROCESS, *SKILL_FILES, PROFILE, LITE_PROFILE, CORPUS_PROFILE))
)

WARMUP_ID_PATTERN: Final[re.Pattern[str]] = re.compile(r"^WU-\d{8}T\d{6}Z-[0-9a-f]{8}$")
TIMESTAMP_PATTERN: Final[re.Pattern[str]] = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
SHA256_PATTERN: Final[re.Pattern[str]] = re.compile(r"^[0-9a-f]{64}$")
COMMIT_PATTERN: Final[re.Pattern[str]] = re.compile(r"^[0-9a-f]{40}$")
FAILED_CHECK_PATTERN: Final[re.Pattern[str]] = re.compile(r"^\[FAIL\] ([A-Z]\d) ")
CHECK_LINE_PATTERN: Final[re.Pattern[str]] = re.compile(r"^\[(FAIL|WARN|SKIP)\] ([A-Z]\d) ")

WRONG_ANSWER: Final[str] = "This text is not the line that was asked for; it is a wrong answer."


@dataclass(frozen=True)
class SkillRow:
    """One Skill of the synthetic canon, as the Skills table declares it."""

    key: str
    number: str
    short_name: str
    english: str
    path: str


SKILLS: Final[tuple[SkillRow, ...]] = (
    SkillRow("discovery", "01", "کاوش", "Discovery", DISCOVERY),
    SkillRow("synthesis", "02", "پالایش", "Synthesis", SYNTHESIS),
    SkillRow("writing", "03", "نگارش", "Writing", WRITING),
)

CHECKPOINT_ROW: Final[str] = (
    "| | Checkpoint 1 - Placeholder One | Checkpoint 2 - Placeholder Two "
    "| Checkpoint 3 - Placeholder Three |"
)
CHECKPOINT_DIVIDER: Final[str] = "| --- | --- | --- | --- |"

GITIGNORE: Final[str] = """\
# Machine-local registration of the synthetic agent (never tracked)
Agents/ijos-agent/local/

__pycache__/
"""

CONFORMANCE_STUB: Final[str] = '''\
"""Synthetic conformance stub: passes unless a sibling file named FAIL exists."""

import sys
from pathlib import Path

if (Path(__file__).parent / "FAIL").exists():
    print("2/3 checks passed")
    sys.exit(1)
print("3/3 checks passed")
'''

REGISTER_HEADER: Final[str] = """\
# Owner Decision Register

| ID | Date | Stage / CP | Decision | Status |
| --- | --- | --- | --- | --- |
"""


# --------------------------------------------------------------------------- #
# Hashes recomputed from the specification
# --------------------------------------------------------------------------- #


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha256(path: Path) -> str:
    return sha256_hex(path.read_bytes())


def spec_fingerprint(hashes: Mapping[str, str]) -> str:
    """The methodology fingerprint as SPECIFICATION section 4.4 defines it."""
    payload = "ijos-methodology-fingerprint-v1\n" + "".join(
        f"{path}\0{hashes[path]}\n" for path in sorted(hashes)
    )
    return sha256_hex(payload.encode("utf-8"))


_INVISIBLE: Final[re.Pattern[str]] = re.compile("[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")


def spec_normalize(text: str) -> str:
    """Line normalization as SPECIFICATION section 4.5 defines it."""
    composed = unicodedata.normalize("NFC", text)
    visible = _INVISIBLE.sub("", composed)
    return re.sub(r"\s+", " ", visible).strip()


def spec_line_digest(text: str) -> str:
    return sha256_hex(spec_normalize(text).encode("utf-8"))


def spec_integrity(state: Mapping[str, Any]) -> str:
    """The integrity hash of a state file as the implementation brief defines it."""
    body = {key: value for key, value in state.items() if key != "integrity"}
    canonical = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return sha256_hex(canonical.encode("utf-8"))


def read_lines(path: Path) -> list[str]:
    """Lines as the Read tool numbers them: split on line feeds."""
    lines = path.read_text(encoding="utf-8").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines


# --------------------------------------------------------------------------- #
# Synthetic canon
# --------------------------------------------------------------------------- #


def sentences(label: str, canon: str, count: int) -> list[str]:
    """Numbered synthetic sentences of 40 to 80 characters, in paragraphs of five."""
    lines: list[str] = []
    for number in range(1, count + 1):
        line = f"{label} sentence {number:04d} is neutral placeholder text of the {canon} canon."
        if not 40 <= len(line) <= 80:
            raise ValueError(f"synthetic sentence has {len(line)} characters: {line}")
        lines.append(line)
        if number % 5 == 0:
            lines.append("")
    if lines and lines[-1] != "":
        lines.append("")
    return lines


def governing_text(version: str, canon: str) -> str:
    lines = [
        "# AGENTS.md",
        "",
        "Governing instructions of IJOS, the Investigative Journalism Operating System.",
        "",
        "This synthetic file stands in for the governing file in automated tests only.",
        "",
        "## Role",
        "",
        *sentences("Governing role", canon, 10),
        "## Canonical process",
        "",
        "`Docs/ijos-process.md` is the single definition of the synthetic pipeline.",
        "",
        *sentences("Governing process", canon, 10),
        "## Restricted data",
        "",
        "`Knowledge/owner-editorial-profile-v1.md` is a synthetic placeholder file.",
        "",
        *sentences("Governing data", canon, 10),
        "## Current state",
        "",
        f"Repository version v{version}. Synthetic content for automated tests only.",
    ]
    return "\n".join(lines) + "\n"


def skills_table_row(skill: SkillRow) -> str:
    return (
        f"| Skill {skill.number} | **{skill.short_name}** | {skill.english} "
        f"| `{skill.path}` | Placeholder decision {skill.number} |"
    )


def process_text(version: str, canon: str) -> str:
    lines = [
        "# IJOS Canonical Process",
        "",
        f"**Version:** {version} (synthetic canon)",
        "**Status:** Synthetic placeholder canon for automated tests only.",
        "",
        "---",
        "",
        "## 0. Synthetic section zero",
        "",
        *sentences("Process zero", canon, 70),
        "## 1. The three skills",
        "",
        "| Skill | Short name | English | Methodology file | Decides |",
        "| --- | --- | --- | --- | --- |",
        *(skills_table_row(skill) for skill in SKILLS),
        "",
        "## 2. Synthetic section two",
        "",
        *sentences("Process two", canon, 50),
        "## 3. The three human checkpoints",
        "",
        "The synthetic pipeline names its owner-intervention points in the table below.",
        "",
        CHECKPOINT_ROW,
        CHECKPOINT_DIVIDER,
        "| **Skill** | 01 | 02 | 03 |",
        "",
        "## 3b. Synthetic section three b",
        "",
        "The register template is `Templates/owner-decision-register.md`.",
        "",
        *sentences("Process three", canon, 40),
        "## 4. Synthetic section four",
        "",
        *sentences("Process four", canon, 70),
        "## 4c. Synthetic section four c",
        "",
        "The run-state template is `Templates/run-state.json`.",
        "",
        *sentences("Process state", canon, 60),
        "## 5. Synthetic section five",
        "",
        *sentences("Process five", canon, 70),
    ]
    return "\n".join(lines) + "\n"


_SKILL_REFERENCES: Final[dict[str, tuple[str, ...]]] = {
    "discovery": ("Templates/loopback-record.md", "Templates/README.md"),
    "synthesis": ("Templates/visual-evidence-register.md", "Knowledge/style-guide-v1.md"),
    "writing": ("Knowledge/style-guide-v1.md", "Knowledge/owner-editorial-profile-v1.md"),
}


def skill_text(skill: SkillRow, canon: str) -> str:
    first, second = _SKILL_REFERENCES[skill.key]
    lines = [
        f"# Skill {skill.number} - Synthetic {skill.english} Placeholder",
        "",
        f"**Short name:** {skill.short_name} ({skill.english})",
        f"**Version:** 1.0 (synthetic canon {canon})",
        "**Canonical process:** `Docs/ijos-process.md` defines the synthetic pipeline.",
        "",
        "---",
        "",
        "## Synthetic part one",
        "",
        f"This placeholder Skill points to `{first}` and to `{second}`.",
        "",
        *sentences(skill.english, canon, 40),
        "## Synthetic part two",
        "",
        *sentences(f"{skill.english} closing", canon, 30),
    ]
    return "\n".join(lines) + "\n"


def profile_text(canon: str) -> str:
    lines = [
        "# Dossier Product Profile",
        "",
        "**File:** `Methodology/dossier-profile-v1.md`",
        "**Version:** v1 (synthetic)",
        "**Canonical process:** `Docs/ijos-process.md` defines the synthetic pipeline.",
        "",
        "---",
        "",
        *sentences("Profile", canon, 50),
    ]
    return "\n".join(lines) + "\n"


def lite_profile_text(canon: str) -> str:
    lines = [
        "# Lite Research Product Profile",
        "",
        "**File:** `Methodology/lite-profile-v1.md`",
        "**Version:** v1 (synthetic)",
        "**Canonical process:** `Docs/ijos-process.md` defines the synthetic pipeline.",
        "",
        "---",
        "",
        *sentences("Lite profile", canon, 50),
    ]
    return "\n".join(lines) + "\n"


def corpus_profile_text(canon: str) -> str:
    lines = [
        "# Corpus Report Product Profile",
        "",
        "**File:** `Methodology/corpus-profile-v1.md`",
        "**Version:** v1 (synthetic)",
        "**Canonical process:** `Docs/ijos-process.md` defines the synthetic pipeline.",
        "",
        "---",
        "",
        *sentences("Corpus profile", canon, 50),
    ]
    return "\n".join(lines) + "\n"


def changelog_text(versions: Sequence[str], *, agent_entry: bool) -> str:
    lines = ["# Changelog", ""]
    if agent_entry:
        lines.extend(
            [
                "## [Agent 1.0.0] - IJOS Agent and mandatory Warm-up",
                "",
                "Synthetic entry. It adds an execution component and changes no methodology.",
                "",
            ]
        )
    for version in versions:
        lines.extend([f"## [{version}] - Synthetic release", "", "- Synthetic change entry.", ""])
    return "\n".join(lines)


def run_state_template_text(version: str) -> str:
    template = {
        "run_id": "",
        "workspace": "IJOS-<topic>/",
        "ijos_version": version,
        "stage": "DISCOVERY",
        "active_checkpoint": None,
        "owner_decisions_active": [],
        "product_type": None,
        "depth_preset": None,
        "tasks": [],
        "_vocabulary": {
            "stage": list(STAGES),
            "status": ["PENDING", "RUNNING", "COMPLETE", "FAILED", "BLOCKED", "DEFERRED"],
            "product_type": ["ARTICLE", "DOSSIER", "LITE", "CORPUS"],
            "depth_preset": ["COMPACT", "COMPREHENSIVE"],
        },
    }
    return json.dumps(template, indent=2) + "\n"


def placeholder_text(title: str) -> str:
    return f"# {title}\n\nSynthetic placeholder file for automated tests only.\n"


def canon_files(version: str, canon: str, *, current: bool) -> dict[str, str]:
    """The repository files of one synthetic IJOS state, keyed by repository path."""
    versions = [CURRENT_VERSION, LEGACY_VERSION] if current else [LEGACY_VERSION]
    files = {
        ".gitignore": GITIGNORE,
        GOVERNING: governing_text(version, canon),
        CHANGELOG: changelog_text(versions, agent_entry=current),
        PROCESS: process_text(version, canon),
        "Methodology/README.md": placeholder_text("Methodology"),
        RUN_STATE_TEMPLATE: run_state_template_text(version),
        "Templates/README.md": placeholder_text("Templates"),
        "Templates/owner-decision-register.md": REGISTER_HEADER,
        "Templates/synthesis-ledger.md": placeholder_text("Synthesis Ledger"),
        "Templates/loopback-record.md": placeholder_text("Loopback Record"),
        "Templates/visual-evidence-register.md": placeholder_text("Visual Evidence Register"),
        "Knowledge/style-guide-v1.md": placeholder_text("Style Guide"),
        "Knowledge/owner-editorial-profile-v1.md": placeholder_text("Owner Editorial Profile"),
        "Knowledge/editorial-learning-log.md": placeholder_text("Editorial Learning Log"),
        CONFORMANCE: CONFORMANCE_STUB,
    }
    for skill in SKILLS:
        files[skill.path] = skill_text(skill, canon)
    if current:
        files[PROFILE] = profile_text(canon)
        files[LITE_PROFILE] = lite_profile_text(canon)
        files[CORPUS_PROFILE] = corpus_profile_text(canon)
    return files


def synthetic_manifest(root_commit: str, legacy_commit: str) -> dict[str, Any]:
    """The real manifest schema with small `min_lines` and the synthetic commits.

    Every compatibility entry names `legacy_commit`. The synthetic repository declares
    the version of its second entry, so that entry never decides a binding here: a run
    that records the declared version is bound to `HEAD`. The tests that need a real
    predecessor build one and point the entry at it.
    """
    return {
        "schema_version": 1,
        "agent": {"name": "ijos-agent", "version": "2.1.0"},
        "repository": {
            "id": "ijos",
            "environment": "cross-platform",
            "root_commit": root_commit,
            "release_source": RELEASE_SOURCE,
            "required_paths": [
                "AGENTS.md",
                "CHANGELOG.md",
                "Docs/ijos-process.md",
                "Methodology",
                "Templates",
                "Knowledge",
                "Tests/ijos-conformance/check.py",
            ],
        },
        "supported_ijos_versions": {"minimum": "0.5.0", "below": "0.7.0"},
        "version_sources": [
            {
                "path": "AGENTS.md",
                "kind": "regex",
                "pattern": "Repository version v?(\\d+\\.\\d+(?:\\.\\d+)?)",
            },
            {
                "path": "Docs/ijos-process.md",
                "kind": "regex",
                "pattern": "^\\*\\*Version:\\*\\* v?(\\d+\\.\\d+(?:\\.\\d+)?)",
            },
            {
                "path": "CHANGELOG.md",
                "kind": "regex",
                "pattern": "^## \\[v?(\\d+\\.\\d+(?:\\.\\d+)?)\\]",
            },
            {"path": "Templates/run-state.json", "kind": "json", "key": "ijos_version"},
            {
                "path": "Agents/ijos-agent/skill/SKILL.md",
                "kind": "regex",
                "pattern": "--protocol v?(\\d+\\.\\d+(?:\\.\\d+)?)",
            },
        ],
        "governing": {
            "path": "AGENTS.md",
            "anchors": [
                "Governing instructions of IJOS, the Investigative Journalism Operating System",
                "## Restricted data",
                "`Docs/ijos-process.md`",
            ],
            "min_lines": 20,
        },
        "process": {
            "path": "Docs/ijos-process.md",
            "skills_heading": "## 1. The three skills",
            "checkpoints_heading": "## 3. The three human checkpoints",
            "checkpoints": [1, 2, 3],
            "min_lines": 40,
        },
        "skills": {
            skill.key: {
                "number": skill.number,
                "short_name": skill.short_name,
                "english": skill.english,
                "path": skill.path,
                "min_lines": 30,
            }
            for skill in SKILLS
        },
        "profiles": {
            "DOSSIER": {"path": PROFILE, "title": "# Dossier Product Profile", "min_lines": 20},
            "LITE": {
                "path": LITE_PROFILE,
                "title": "# Lite Research Product Profile",
                "min_lines": 20,
            },
            "CORPUS": {
                "path": CORPUS_PROFILE,
                "title": "# Corpus Report Product Profile",
                "min_lines": 20,
            },
        },
        "methodology_ignore": ["Methodology/README.md"],
        "dependencies": {
            "templates": [
                "Templates/run-state.json",
                "Templates/owner-decision-register.md",
                "Templates/synthesis-ledger.md",
                "Templates/loopback-record.md",
                "Templates/visual-evidence-register.md",
            ],
            "knowledge": [
                "Knowledge/style-guide-v1.md",
                "Knowledge/owner-editorial-profile-v1.md",
                "Knowledge/editorial-learning-log.md",
            ],
            "run_state_template": "Templates/run-state.json",
            "conformance": "Tests/ijos-conformance/check.py",
        },
        "stages": {
            "DISCOVERY": "discovery",
            "RESEARCH": "discovery",
            "SYNTHESIS": "synthesis",
            "WRITING": "writing",
            "MACHINE_COMPLETE": "writing",
        },
        "products": ["ARTICLE", "DOSSIER", "LITE", "CORPUS", "UNCERTAIN"],
        "retired_products": {
            "DATA_DRIVEN": {"commit": legacy_commit, "source": "Docs/ijos-process.md section 4c"},
        },
        "depth_presets": ["COMPACT", "COMPREHENSIVE"],
        "legacy_versions": {
            "0.4": {"commit": legacy_commit, "source": "Docs/ijos-process.md section 4c"},
            "0.5.0": {"commit": legacy_commit, "source": "Docs/ijos-process.md section 4c"},
            "0.5.1": {"commit": legacy_commit, "source": "Docs/ijos-process.md section 4c"},
        },
        "source_folder_names": ["Research Material", "Research Materials"],
        "workspace": {
            "name_pattern": "^IJOS-[A-Za-z0-9][A-Za-z0-9._-]{0,63}$",
            "run_state": "run-state.json",
            "state": "ijos-warmup.json",
            "report": "ijos-warmup-report.md",
            "decision_register": "owner-decision-register.md",
        },
    }


# --------------------------------------------------------------------------- #
# Command results
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Result:
    """Exit code and output of one launcher or installer command."""

    command: tuple[str, ...]
    code: int
    out: str
    err: str

    @property
    def lines(self) -> list[str]:
        return self.out.splitlines()

    @property
    def status(self) -> str | None:
        """The status of the first output line, or `None` when there is no status line."""
        first = self.lines[0] if self.lines else ""
        return first.removeprefix(STATUS_PREFIX) if first.startswith(STATUS_PREFIX) else None

    @property
    def payload(self) -> dict[str, Any]:
        """The JSON object a `--json` command printed."""
        value = json.loads(self.out)
        if not isinstance(value, dict):
            raise AssertionError(f"the --json output is not one object: {self.out[:200]}")
        return value

    def failed_checks(self) -> list[str]:
        """IDs of the checks the report lists as `[FAIL]`."""
        found = (FAILED_CHECK_PATTERN.match(line) for line in self.lines)
        return [match.group(1) for match in found if match is not None]

    def check_statuses(self) -> dict[str, str]:
        """Status of every check the report lists as not passed, by check ID."""
        found = (CHECK_LINE_PATTERN.match(line) for line in self.lines)
        return {match.group(2): match.group(1) for match in found if match is not None}

    def after_stop_directive(self) -> list[str] | None:
        """The lines that follow the stop directive, or `None` when it is absent."""
        lines = self.lines
        size = len(STOP_DIRECTIVE)
        for index in range(len(lines) - size + 1):
            if tuple(lines[index : index + size]) == STOP_DIRECTIVE:
                return lines[index + size :]
        return None

    def next_action(self) -> list[str]:
        """The lines of the NEXT ACTION block, without its heading."""
        lines = self.lines
        if NEXT_ACTION not in lines:
            return []
        return lines[lines.index(NEXT_ACTION) + 1 :]

    def describe(self) -> str:
        return (
            f"command: {' '.join(self.command)}\nexit code: {self.code}\n"
            f"--- stdout ---\n{self.out}\n--- stderr ---\n{self.err}"
        )


def _remove_tree(path: Path) -> None:
    """Remove a tree, also when a test left a directory without write permission."""

    def retry(function: Callable[..., Any], target: str, _error: BaseException) -> None:
        parent = os.path.dirname(target)
        for location in (parent, target):
            try:
                os.chmod(location, 0o700)
            except OSError:
                continue
        function(target)

    shutil.rmtree(path, onexc=retry)


# --------------------------------------------------------------------------- #
# The synthetic repository
# --------------------------------------------------------------------------- #


class Sandbox:
    """One temporary directory: a synthetic IJOS repository, an empty home and a project.

    Layout under `root`:

    - `canonical repository/`  the synthetic repository (two commits, registered);
    - `releases.git/`          its release source, which holds every commit as a release;
    - `home/`                  an empty directory used as `HOME`;
    - `tmp/`                   the system temporary directory of every command;
    - `elsewhere/`             the working directory of every command;
    - `Subject A/`             a project, created by `project()`.

    The two commits are built once per test process; every sandbox gets its own copy of
    that repository, in its own temporary directory, and registers it there.
    """

    def __init__(self, *, register: bool = True, from_template: bool = True) -> None:
        executable = shutil.which("git")
        if executable is None:
            raise RuntimeError("git is required to run the IJOS Agent tests")
        self.git_executable: str = executable
        self.root: Path = Path(tempfile.mkdtemp(prefix="ijos-agent-tests-")).resolve()
        self.repo: Path = self.root / "canonical repository"
        self.releases: Path = self.root / "releases.git"
        self.home: Path = self.root / "home"
        self.tmp: Path = self.root / "tmp"
        self.elsewhere: Path = self.root / "elsewhere"
        self.agent: Path = self.repo / "Agents" / "ijos-agent"
        self.launcher: Path = self.agent / "skill" / "ijos.py"
        self.installer: Path = self.agent / "install.py"
        self.legacy_commit: str = ""
        self.head: str = ""
        try:
            for directory in (self.home, self.tmp, self.elsewhere):
                directory.mkdir()
            if from_template:
                template = _template()
                shutil.copytree(template.repo, self.repo, symlinks=True)
                shutil.copytree(template.releases, self.releases, symlinks=True)
                self.legacy_commit = template.legacy_commit
                self.head = template.head
            else:
                self.repo.mkdir()
                self._build()
            if register:
                self.register()
        except BaseException:
            self.destroy()
            raise

    # -- construction -------------------------------------------------------- #

    def _build(self) -> None:
        self._write_files(canon_files(LEGACY_VERSION, LEGACY_CANON, current=False))
        self.git("init", "-q", "-b", "main")
        self.legacy_commit = self.commit("chore: synthetic IJOS 0.4.1 canon", publish=False)

        self._write_files(canon_files(CURRENT_VERSION, CURRENT_CANON, current=True))
        ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
        shutil.copytree(AGENT_DIR / "ijos_warmup", self.agent / "ijos_warmup", ignore=ignore)
        shutil.copytree(AGENT_DIR / "skill", self.agent / "skill", ignore=ignore)
        shutil.copy2(AGENT_DIR / "install.py", self.installer)
        shutil.copy2(REAL_REPOSITORY / "install.py", self.repo / "install.py")
        self.set_protocol(CURRENT_VERSION)
        self.write_manifest(synthetic_manifest(self.legacy_commit, self.legacy_commit))
        self.git("init", "-q", "--bare", "-b", "main", str(self.releases), cwd=self.root)
        self.git("remote", "add", "origin", RELEASE_SOURCE)
        self.head = self.commit("feat: synthetic IJOS 0.5.0 canon and the IJOS Agent")

    def _write_files(self, files: Mapping[str, str]) -> None:
        for relative, text in files.items():
            self.write(relative, text)

    def destroy(self) -> None:
        if self.root.exists():
            _remove_tree(self.root)

    # -- environment and processes ------------------------------------------- #

    def environment(self, **extra: str) -> dict[str, str]:
        """A minimal environment: an empty home and a private temporary directory."""
        env = {
            "PATH": os.environ.get("PATH", os.defpath),
            "HOME": str(self.home),
            "TMPDIR": str(self.tmp),
        }
        env.update(extra)
        return env

    def _git_environment(self) -> dict[str, str]:
        return self.environment(
            GIT_AUTHOR_NAME="IJOS Agent Tests",
            GIT_AUTHOR_EMAIL="ijos-agent-tests@example.com",
            GIT_COMMITTER_NAME="IJOS Agent Tests",
            GIT_COMMITTER_EMAIL="ijos-agent-tests@example.com",
            GIT_AUTHOR_DATE="2026-01-05T09:00:00+0000",
            GIT_COMMITTER_DATE="2026-01-05T09:00:00+0000",
            GIT_CONFIG_GLOBAL=os.devnull,
            GIT_CONFIG_NOSYSTEM="1",
            GIT_TERMINAL_PROMPT="0",
            LC_ALL="C",
        )

    def git(self, *arguments: str, cwd: Path | None = None, check: bool = True) -> str:
        """Run git in the synthetic repository (or `cwd`) and return its output."""
        completed = subprocess.run(
            [self.git_executable, *arguments],
            cwd=cwd if cwd is not None else self.repo,
            env=self._git_environment(),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
            check=False,
        )
        if check and completed.returncode != 0:
            raise AssertionError(
                f"git {' '.join(arguments)} failed ({completed.returncode}): {completed.stderr}"
            )
        return completed.stdout.strip()

    def execute(
        self,
        command: Sequence[str],
        *,
        cwd: Path | None = None,
        stdin: str | None = None,
        env: Mapping[str, str] | None = None,
        timeout: float = 180.0,
    ) -> Result:
        """Run one command with the minimal environment, away from the repository."""
        environment = dict(env) if env is not None else self.environment()
        directory = cwd if cwd is not None else self.elsewhere
        if stdin is None:
            completed = subprocess.run(
                list(command),
                cwd=directory,
                env=environment,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                check=False,
            )
        else:
            completed = subprocess.run(
                list(command),
                cwd=directory,
                env=environment,
                input=stdin,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                check=False,
            )
        return Result(tuple(command), completed.returncode, completed.stdout, completed.stderr)

    def run(
        self,
        *arguments: str,
        cwd: Path | None = None,
        stdin: str | None = None,
        env: Mapping[str, str] | None = None,
        launcher: Path | None = None,
    ) -> Result:
        """Run the launcher (`skill/ijos.py`) of the synthetic repository."""
        script = launcher if launcher is not None else self.launcher
        return self.execute(
            [sys.executable, str(script), *arguments], cwd=cwd, stdin=stdin, env=env
        )

    def install(
        self,
        *arguments: str,
        cwd: Path | None = None,
        env: Mapping[str, str] | None = None,
        installer: Path | None = None,
    ) -> Result:
        """Run the installer (`install.py`) of the synthetic repository."""
        script = installer if installer is not None else self.installer
        return self.execute([sys.executable, str(script), *arguments], cwd=cwd, env=env)

    def register(self) -> None:
        """Write the registration of SPECIFICATION section 3, as the installer does."""
        record = {
            "schema_version": 1,
            "repository_id": "ijos",
            "canonical_root": str(self.repo),
            "registered_at": "2026-01-05T09:00:00Z",
        }
        self.write(REGISTRATION, json.dumps(record, indent=2) + "\n")

    # -- repository files ---------------------------------------------------- #

    def path(self, relative: str) -> Path:
        return self.repo / relative

    def read(self, relative: str) -> str:
        return self.path(relative).read_text(encoding="utf-8")

    def write(self, relative: str, text: str) -> None:
        target = self.path(relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def replace(self, relative: str, old: str, new: str) -> None:
        """Replace the first occurrence of `old`, which must be present."""
        text = self.read(relative)
        if old not in text:
            raise AssertionError(f"{relative} does not contain {old!r}")
        self.write(relative, text.replace(old, new, 1))

    def append(self, relative: str, line: str) -> None:
        self.write(relative, self.read(relative) + line + "\n")

    def change_one_byte(self, relative: str) -> None:
        """Change exactly one byte of a body sentence of the file."""
        data = bytearray(self.path(relative).read_bytes())
        position = data.index(b" sentence 0001 ") + len(b" sentence 000")
        data[position : position + 1] = b"7"
        self.path(relative).write_bytes(bytes(data))

    def remove(self, relative: str) -> None:
        self.path(relative).unlink()

    def commit(self, message: str = "test: synthetic change", *, publish: bool = True) -> str:
        """Commit every change of the working tree and return the new `HEAD`.

        A new investigation starts only from a published release, so the commit becomes the
        published release of the version it declares, unless `publish` is off.
        """
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)
        self.head = self.git("rev-parse", "HEAD")
        if publish:
            self.publish()
        return self.head

    def publish(self) -> None:
        """Make `HEAD` the published release of the version it declares."""
        declared = self.declared_version() if self.path(RUN_STATE_TEMPLATE).is_file() else ""
        version = declared if re.fullmatch(r"\d+\.\d+\.\d+", declared) else CURRENT_VERSION
        self.git("tag", "-f", f"v{version}")
        refs = ("+HEAD:refs/heads/main", "+refs/tags/*:refs/tags/*")
        self.git("fetch", "-q", str(self.repo), *refs, cwd=self.releases)

    def protocol(self) -> str:
        """The release that the installed `SKILL.md` names: what a new session follows."""
        found = re.search(r"--protocol (\S+)", self.read(PROTOCOL))
        assert found is not None
        return found.group(1)

    def set_protocol(self, version: str) -> None:
        text = re.sub(r"--protocol \S+", f"--protocol {version}", self.read(PROTOCOL))
        self.write(PROTOCOL, text)

    def show(self, commit: str, relative: str) -> bytes:
        """Content of a file at a commit, as git stores it."""
        completed = subprocess.run(
            [self.git_executable, "show", f"{commit}:{relative}"],
            cwd=self.repo,
            env=self._git_environment(),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=120,
            check=True,
        )
        return completed.stdout

    def declared_version(self) -> str:
        """The version the run-state template declares."""
        return str(json.loads(self.read(RUN_STATE_TEMPLATE))["ijos_version"])

    def manifest(self) -> dict[str, Any]:
        value = json.loads(self.read(MANIFEST))
        if not isinstance(value, dict):
            raise AssertionError("the synthetic manifest is not an object")
        return value

    def write_manifest(self, manifest: Mapping[str, Any]) -> None:
        self.write(MANIFEST, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

    def hashes(self, paths: Iterable[str]) -> dict[str, str]:
        """SHA-256 of working-tree files, keyed by repository path."""
        return {relative: file_sha256(self.path(relative)) for relative in paths}

    def fingerprint(self, paths: Iterable[str]) -> str:
        """The specification's fingerprint of working-tree files."""
        return spec_fingerprint(self.hashes(paths))

    def fail_conformance(self) -> None:
        self.write(CONFORMANCE_FAIL_MARKER, "synthetic failure marker\n")

    # -- projects and workspaces --------------------------------------------- #

    def project(self, name: str = PROJECT_NAME) -> Path:
        """Create an empty project directory next to the repository."""
        directory = self.root / name
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def workspace(self, project: Path, name: str = WORKSPACE_NAME) -> Path:
        return project / name

    def existing_run(
        self,
        project: Path,
        *,
        name: str = WORKSPACE_NAME,
        ijos_version: str | None = None,
        stage: str | None = "DISCOVERY",
        product_type: str | None = None,
        extra: Mapping[str, Any] | None = None,
    ) -> Path:
        """A workspace that holds a `run-state.json` and no Warm-up state."""
        workspace = project / name
        workspace.mkdir(parents=True, exist_ok=True)
        run_state: dict[str, Any] = {
            "run_id": "RUN-TEST-0001",
            "workspace": f"{name}/",
            "active_checkpoint": None,
            "owner_decisions_active": [],
            "tasks": [],
        }
        if stage is not None:
            run_state["stage"] = stage
        if ijos_version is not None:
            run_state["ijos_version"] = ijos_version
        if product_type is not None:
            run_state["product_type"] = product_type
        if extra is not None:
            run_state.update(extra)
        self.write_run_state(workspace, run_state)
        return workspace

    def write_run_state(self, workspace: Path, run_state: Mapping[str, Any]) -> None:
        text = json.dumps(run_state, indent=2) + "\n"
        (workspace / RUN_STATE_FILE).write_text(text, encoding="utf-8")

    def write_register(self, workspace: Path, rows: Sequence[Sequence[str]]) -> Path:
        """Write an Owner Decision Register with the given table rows."""
        body = "".join("| " + " | ".join(row) + " |\n" for row in rows)
        path = workspace / REGISTER_FILE
        path.write_text(REGISTER_HEADER + body, encoding="utf-8")
        return path

    # -- state and evidence -------------------------------------------------- #

    def state_path(self, workspace: Path) -> Path:
        return workspace / STATE_FILE

    def state(self, workspace: Path) -> dict[str, Any]:
        value = json.loads(self.state_path(workspace).read_text(encoding="utf-8"))
        if not isinstance(value, dict):
            raise AssertionError("the state file is not an object")
        return value

    def save_state(self, workspace: Path, state: dict[str, Any], *, restamp: bool) -> None:
        """Write a state file; `restamp` recomputes the integrity hash as the brief defines it."""
        if restamp:
            state["integrity"] = spec_integrity(state)
        text = json.dumps(state, ensure_ascii=False, indent=2) + "\n"
        self.state_path(workspace).write_text(text, encoding="utf-8")

    def report(self, workspace: Path) -> str:
        return (workspace / REPORT_FILE).read_text(encoding="utf-8")

    def record(self, workspace: Path) -> dict[str, Any]:
        """The latest Warm-up execution record of a workspace."""
        records: list[dict[str, Any]] = self.state(workspace)["warmups"]
        return records[-1]

    def events(self, workspace: Path) -> list[str]:
        return [str(entry["event"]) for entry in self.state(workspace)["history"]]

    def pending_items(self, workspace: Path) -> list[dict[str, Any]]:
        pending = self.state(workspace)["pending"]
        return list(pending["items"]) if pending is not None else []

    def pending_files(self, workspace: Path) -> list[str]:
        return [str(item["file"]) for item in self.pending_items(workspace)]

    def challenged_lines(self, workspace: Path) -> list[tuple[str, int, str]]:
        """`(file, line number, text)` for every line of the open challenge."""
        found: list[tuple[str, int, str]] = []
        for item in self.pending_items(workspace):
            lines = read_lines(Path(str(item["read_path"])))
            for entry in item["lines"]:
                number = int(entry["line"])
                found.append((str(item["file"]), number, lines[number - 1]))
        return found

    def answers(self, workspace: Path, *, wrong: Iterable[str] = ()) -> str:
        """Correct answers for the open challenge, in the plain `@@ <file>:<n>` form.

        The lines are read from the path the challenge names, as a session would read
        them. Files named in `wrong` get a wrong answer instead.
        """
        spoiled = set(wrong)
        blocks = [
            f"@@ {file}:{number}\n{WRONG_ANSWER if file in spoiled else text}\n"
            for file, number, text in self.challenged_lines(workspace)
        ]
        return "".join(blocks)

    def answers_json(self, workspace: Path) -> str:
        """Correct answers for the open challenge, in the JSON form."""
        entries = [
            {"file": file, "line": number, "text": text}
            for file, number, text in self.challenged_lines(workspace)
        ]
        return json.dumps({"answers": entries}, ensure_ascii=False)

    # -- commands ------------------------------------------------------------ #

    def warmup(
        self,
        project: Path,
        *extra: str,
        mode: str = "new",
        workspace: str | None = WORKSPACE_NAME,
        session: str | None = None,
    ) -> Result:
        arguments = ["warmup", "--mode", mode, "--project", str(project)]
        if self.path(PROTOCOL).is_file():
            arguments.extend(["--protocol", self.protocol()])
        if workspace is not None:
            arguments.extend(["--workspace", workspace])
        if session is not None:
            arguments.extend(["--session", session])
        return self.run(*arguments, *extra)

    def resume(self, project: Path, *extra: str, session: str | None = None) -> Result:
        return self.warmup(project, *extra, mode="resume", workspace=None, session=session)

    def attest(self, workspace: Path, *extra: str, answers: str | None = None) -> Result:
        """Submit answers for the open challenge; the correct ones unless given."""
        text = answers if answers is not None else self.answers(workspace)
        return self.run("attest", "--workspace", str(workspace), *extra, stdin=text)

    def gate(self, workspace: Path, stage: str, *extra: str) -> Result:
        return self.run("gate", "--workspace", str(workspace), "--stage", stage, *extra)

    def status(self, workspace: Path, *extra: str) -> Result:
        return self.run("status", "--workspace", str(workspace), *extra)

    def selfcheck(self, *extra: str) -> Result:
        return self.run("selfcheck", *extra)

    def rebind(self, workspace: Path, decision: str, *extra: str) -> Result:
        return self.run(
            "rebind", "--workspace", str(workspace), "--owner-decision", decision, *extra
        )

    def attest_until_authorized(self, workspace: Path, *first: str) -> Result:
        """Answer every challenge of a cycle; the first submission carries `first`."""
        result = self.attest(workspace, *first)
        for _round in range(4):
            if result.status != PENDING or result.code != EXIT_OK:
                break
            result = self.attest(workspace)
        if result.status != AUTHORIZED:
            raise AssertionError(f"the cycle was not authorized\n{result.describe()}")
        return result

    def authorize(
        self,
        project: Path | None = None,
        *,
        product: str = "ARTICLE",
        depth: str | None = None,
        session: str | None = None,
        workspace: str = WORKSPACE_NAME,
    ) -> Path:
        """A new run, taken to `AUTHORIZED`; returns the workspace."""
        directory = project if project is not None else self.project()
        result = self.warmup(directory, workspace=workspace, session=session)
        if result.status != PENDING:
            raise AssertionError(f"the Warm-up was not verified\n{result.describe()}")
        declaration = ["--product", product]
        if depth is not None:
            declaration.extend(["--depth", depth])
        self.attest_until_authorized(directory / workspace, *declaration)
        return directory / workspace

    def pass_gate(self, workspace: Path, stage: str, *extra: str) -> Result:
        """Run a gate and answer its challenge, if it issues one."""
        result = self.gate(workspace, stage, *extra)
        if result.status == PENDING and result.code == EXIT_OK:
            result = self.attest_until_authorized(workspace)
        if result.status != AUTHORIZED:
            raise AssertionError(f"the gate for {stage} did not pass\n{result.describe()}")
        return result

    def snapshot_path(self, commit: str, relative: str) -> Path:
        return self.tmp / SNAPSHOT_DIRECTORY / commit / relative

    def blocked_records(self) -> list[Path]:
        directory = self.tmp / BLOCKED_RECORD_DIRECTORY
        return sorted(directory.glob("*.json")) if directory.is_dir() else []


_TEMPLATES: Final[list[Sandbox]] = []


def _template() -> Sandbox:
    """The unregistered synthetic repository every sandbox is copied from."""
    if not _TEMPLATES:
        template = Sandbox(register=False, from_template=False)
        atexit.register(template.destroy)
        _TEMPLATES.append(template)
    return _TEMPLATES[0]


# --------------------------------------------------------------------------- #
# Test case base
# --------------------------------------------------------------------------- #


class ControllerAssertions(unittest.TestCase):
    """Assertions on the output of a controller command."""

    def assert_no_traceback(self, result: Result) -> None:
        for stream in (result.out, result.err):
            self.assertNotIn("Traceback (most recent call last)", stream, result.describe())

    def assert_status(self, result: Result, status: str, code: int = EXIT_OK) -> None:
        """The first output line carries `status` and the exit code is `code`."""
        self.assert_no_traceback(result)
        self.assertEqual(result.status, status, result.describe())
        self.assertEqual(result.code, code, result.describe())

    def assert_blocked(
        self,
        result: Result,
        failed: Iterable[str] | None = None,
        also: Iterable[str] = (),
        *,
        remediation_lines: int | None = None,
    ) -> None:
        """Fail-closed output: exit 2, status `BLOCKED`, the stop directive, no authorization.

        With `failed`, every named check must be reported as `[FAIL]`, no check outside
        `failed` and `also` may be reported as failed, and the stop directive is followed
        by one remediation line per failed check (or by `remediation_lines` lines).
        """
        self.assert_no_traceback(result)
        self.assertEqual(result.code, EXIT_BLOCKED, result.describe())
        self.assertEqual(result.lines[0], STATUS_PREFIX + BLOCKED, result.describe())
        tail = result.after_stop_directive()
        self.assertIsNotNone(tail, "the stop directive is missing\n" + result.describe())
        assert tail is not None
        self.assertTrue(tail, "no remediation line follows the stop directive")
        self.assertTrue(all(line.strip() for line in tail), result.describe())
        self.assertNotIn(AUTHORIZED, result.out, result.describe())
        self.assertNotIn(NEXT_ACTION, result.out, result.describe())
        if failed is not None:
            required = set(failed)
            reported = set(result.failed_checks())
            self.assertLessEqual(required, reported, result.describe())
            self.assertLessEqual(reported, required | set(also), result.describe())
            expected = remediation_lines if remediation_lines is not None else len(reported)
            self.assertEqual(len(tail), expected, result.describe())

    def assert_usage_error(self, result: Result) -> None:
        """Exit code 64 and no authorization."""
        self.assert_no_traceback(result)
        self.assertEqual(result.code, EXIT_USAGE, result.describe())
        self.assertNotIn(STATUS_PREFIX + AUTHORIZED, result.out, result.describe())
        self.assertNotIn(STATUS_PREFIX + VALID, result.out, result.describe())


class SyntheticCase(ControllerAssertions):
    """A test case with its own synthetic repository for every test."""

    box: Sandbox

    def setUp(self) -> None:
        self.box = Sandbox()
        self.addCleanup(self.box.destroy)

"""Report text, the Markdown report file and the NEXT ACTION blocks.

Everything printed here is paths, identifiers, hashes and check results. No subject,
instruction, source file name or file content is ever printed
(SPECIFICATION section 8).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from . import checks

STATUS_PREFIX: Final[str] = "IJOS-WARMUP STATUS: "
USAGE_STATUS: Final[str] = "USAGE_ERROR"
STOP_DIRECTIVE: Final[tuple[str, ...]] = (
    "STOP. This IJOS investigation is not authorized and must not proceed.",
    "Do not start or continue Discovery, Synthesis or Writing, do not research the subject",
    "by other means, and do not substitute generic research. Report the failed checks to",
    "the owner.",
)
NEXT_ACTION: Final[str] = "NEXT ACTION"
HEREDOC_TAG: Final[str] = "IJOS_ATTEST"
PRODUCT_LINE: Final[str] = "Declare the product as Docs/ijos-process.md section 0 defines it."
REPLACED_PROTOCOL: Final[str] = (
    "The protocol this session was started with belongs to another release of IJOS. Read "
    "{file} below in full. It replaces the earlier one: from now on follow only that file, "
    "from its Step 3 on."
)
SNAPSHOT_SENTENCE: Final[str] = (
    "Tell the owner at the next checkpoint that a newer local methodology exists; "
    "switching needs an owner decision (rebind)."
)
SHORT_COMMIT: Final[int] = 7
SHORT_FINGERPRINT: Final[int] = 16
SHORT_HASH: Final[int] = 12


@dataclass(frozen=True, slots=True)
class View:
    """Live values that replace those recorded when the Warm-up ran."""

    product: str | None = None
    depth: str | None = None
    stage: str | None = None
    bound_version: str | None = None
    source: str | None = None
    commit: str | None = None
    fingerprint: str | None = None
    authorized_stages: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class SnapshotNote:
    """What an authorized snapshot-bound run must be told."""

    bound_version: str
    bound_commit: str
    newer_version: str | None
    newer_commit: str | None
    paths: tuple[tuple[str, str], ...]


def status_line(status: str) -> str:
    return f"{STATUS_PREFIX}{status}"


def quoted(value: str | Path) -> str:
    """A value inside double quotes, safe to paste into a POSIX shell command."""
    text = str(value)
    for char in ("\\", '"', "$", "`"):
        text = text.replace(char, f"\\{char}")
    return f'"{text}"'


def _short(value: Any, length: int) -> str:
    return str(value)[:length] if value else "unknown"


def _check_status(record: Mapping[str, Any], check_id: str) -> str | None:
    for check in record.get("checks", []):
        if check["id"] == check_id:
            return str(check["status"])
    return None


def _clean_text(record: Mapping[str, Any]) -> str:
    status = _check_status(record, "V3")
    if status == checks.PASS:
        return "clean (identical to HEAD)"
    if status == checks.FAIL:
        return "not clean"
    return "not checked"


def _version_text(record: Mapping[str, Any], view: View) -> str:
    versions = record["ijos_version"]
    declared = versions.get("declared")
    supported = "supported" if versions.get("supported") else "not supported by this agent"
    bound = view.bound_version or versions.get("bound")
    if declared is None:
        current = "the repository declares no readable version"
    else:
        current = f"{declared} ({supported})"
    if bound and bound != declared:
        return f"{bound} (bound); the repository now declares {current}"
    return current


def _output_text(product: str | None, depth: str | None) -> str:
    if product is None:
        return "not declared yet"
    return f"{product} ({depth})" if depth else product


def _source_folders_text(folders: Sequence[Mapping[str, Any]]) -> list[str]:
    if not folders:
        return ["Source folders: none named, none found by convention"]
    lines = [f"Source folders: {len(folders)}"]
    for folder in folders:
        kind = "required" if folder["required"] else "conventional"
        noun = "entry" if folder["entries"] == 1 else "entries"
        state = f"{folder['entries']} {noun}" if folder["present"] else "MISSING"
        lines.append(f"  {folder['path']} ({kind}, {state})")
    return lines


def _release_lines(found: Mapping[str, Any] | None) -> list[str]:
    """The release check of a new investigation; nothing for any other command."""
    if found is None:
        return []
    results = {
        "NEWEST": "this is the newest release",
        "UPDATED": f"updated from {found['updated_from']}; now the newest release",
        "NOT_CHECKED": "NOT DONE; a newer release may exist",
        "NOT_UPDATED": f"{found['newest'] or 'a newer release'} exists and was NOT INSTALLED",
        "REFUSED": "refused; see the failed checks",
    }
    return [f"Release check: {results[found['result']]} (source {found['source']})"]


def _skill_lines(record: Mapping[str, Any]) -> list[str]:
    lines: list[str] = []
    for skill in record.get("skills", {}).values():
        state = "verified" if skill.get("verified") else "NOT VERIFIED"
        lines.append(
            f"  Skill {skill['number']} {skill.get('english', '')}: {skill['path']} "
            f"[{_short(skill.get('sha256'), SHORT_HASH)}] {state}"
        )
    for product, profile in record.get("profiles", {}).items():
        if not profile.get("present"):
            lines.append(f"  Profile {product}: {profile['path']} is not in this methodology")
            continue
        if profile.get("effective"):
            state = "verified" if profile.get("verified") else "NOT VERIFIED"
        else:
            state = "present, not in the effective set"
        lines.append(
            f"  Profile {product}: {profile['path']} "
            f"[{_short(profile.get('sha256'), SHORT_HASH)}] {state}"
        )
    return lines


def _researcher_lines(researcher: Mapping[str, Any]) -> list[str]:
    """Which copy of the editorial profile and the learning log applies."""
    if not researcher.get("directory"):
        return ["Researcher configuration: none; the shipped defaults apply"]
    lines = [f"Researcher configuration: {researcher['directory']}"]
    for item in researcher["files"].values():
        state = _short(item.get("sha256"), SHORT_HASH) if item["own"] else "shipped default"
        lines.append(f"  {item['label']}: {item['path']} [{state}]")
    return lines


def editorial_lines(style_guide: Path, researcher: Mapping[str, Any], problem: str) -> list[str]:
    """The editorial files Skill 03 reads, each at the path that applies to this run."""
    lines = [
        "Editorial files of this run (Docs/ijos-process.md section 9):",
        f"   - {style_guide}  (shared, read-only)",
    ]
    for item in researcher["files"].values():
        kind = "the researcher's own copy" if item["own"] else "shipped default, read-only"
        lines.append(f"   - {item['path']}  ({kind})")
    if problem:
        lines.append(f"   Tell the owner: {problem}")
    return lines


def report_lines(record: Mapping[str, Any], view: View | None = None) -> list[str]:
    """The plain-text report of one Warm-up execution record."""
    live = view if view is not None else View()
    repository = record["repository"]
    methodology = record["methodology"]
    agent = record["agent"]
    conformance = record["conformance"]
    dependencies = record.get("dependencies", [])
    project = record.get("project")
    output = record.get("output") or {}

    lines = [
        "IJOS Warm-up report",
        f"Warm-up ID: {record['warmup_id']}   Time: {record['timestamp']}   Mode: {record['mode']}",
        f"Repository: {repository['root']}",
        (
            f"Identity: {repository['id']}; "
            f"registered: {'yes' if repository['registered'] else 'no'}; "
            f"release {repository.get('release') or 'none (between releases)'}; "
            f"HEAD {_short(repository['head'], SHORT_COMMIT)}; "
            f"governing and methodology files: {_clean_text(record)}"
        ),
        f"IJOS version: {_version_text(record, live)}",
        *_release_lines(record.get("release_check")),
        f"Agent: {agent['name']} {agent['version']}",
        (
            "Methodology: this run is not bound to a version (B1)"
            if "B1" in record["failed"]
            else f"Methodology: source {live.source or methodology['source']}; "
            f"bound commit {_short(live.commit or methodology['commit'], SHORT_COMMIT)}; "
            f"fingerprint {_short(live.fingerprint or methodology['fingerprint'], SHORT_FINGERPRINT)}"
        ),
        *_skill_lines(record),
        (
            f"Dependencies: {sum(1 for item in dependencies if item['present'])} of "
            f"{len(dependencies)} present"
        ),
    ]
    summary = str(conformance.get("summary") or "")
    if conformance.get("ran"):
        outcome = f"exit code {conformance['exit_code']}"
        lines.append(f"Conformance: {outcome}; {summary}" if summary else f"Conformance: {outcome}")
    else:
        lines.append(f"Conformance: not run; {summary}" if summary else "Conformance: not run")
    lines.extend(_researcher_lines(record.get("researcher") or {}))

    if project is not None:
        product = live.product if view is not None else output.get("product_type")
        depth = live.depth if view is not None else output.get("depth_preset")
        stage = live.stage or record.get("stage")
        lines.append(f"Project: {project['path']}")
        kind = "resumed run" if record["mode"] == "resume" else f"{record['mode']} run"
        lines.append(f"Workspace: {project['workspace'] or 'not identified'} ({kind})")
        lines.extend(_source_folders_text(project.get("source_folders", [])))
        lines.append(f"Output type: {_output_text(product, depth)}")
        stage_text = f"Stage: {stage}"
        if live.authorized_stages:
            stage_text += f"; authorized stages: {', '.join(live.authorized_stages)}"
        lines.append(stage_text)

    found = record.get("checks", [])
    counts = {name: 0 for name in (checks.PASS, checks.FAIL, checks.WARN, checks.SKIP)}
    for check in found:
        counts[check["status"]] += 1
    lines.append(
        f"Checks: {len(found)} total; {counts[checks.PASS]} PASS, {counts[checks.FAIL]} FAIL, "
        f"{counts[checks.WARN]} WARN, {counts[checks.SKIP]} SKIP"
    )
    lines.extend(check_line(check) for check in found if check["status"] != checks.PASS)
    return lines


def check_line(check: Mapping[str, Any]) -> str:
    """One check as `[FAIL] P1 <title>: <detail>`."""
    line = f"[{check['status']}] {check['id']} {check['title']}"
    return f"{line}: {check['detail']}" if check.get("detail") else line


def report_markdown(
    status: str, record: Mapping[str, Any], view: View | None, notes: Sequence[str]
) -> str:
    """The same report as Markdown, for `<workspace>/ijos-warmup-report.md`."""
    body = report_lines(record, view)[1:]
    lines = ["# IJOS Warm-up report", "", f"**Status:** {status}", ""]
    lines.extend(f"{note}" for note in notes if note)
    if notes:
        lines.append("")
    in_checks = False
    for line in body:
        if line.startswith("["):
            if not in_checks:
                lines.extend(["", "## Checks that did not pass", ""])
                in_checks = True
            lines.append(f"- `{line}`")
        elif line.startswith("  "):
            lines.append(f"  - {line.strip()}")
        else:
            label, separator, value = line.partition(": ")
            lines.append(f"- **{label}:** {value}" if separator else f"- {line}")
    return "\n".join(lines) + "\n"


def remediation_lines(failed: Sequence[Mapping[str, Any]]) -> list[str]:
    """One remediation line per failed check."""
    return [
        f"- {check['id']}: {checks.REMEDIATION.get(check['id'], 'Report this check to the owner.')}"
        for check in failed
    ]


def blocked_lines(remediation: Sequence[str]) -> list[str]:
    """The stop directive, then the remediation lines."""
    return [*STOP_DIRECTIVE, *remediation]


def attest_command(launcher: Path, workspace: Path, *, products: Sequence[str] | None) -> str:
    """The attest command; `products` is the vocabulary to choose from when one is needed."""
    command = f"python3 {quoted(launcher)} attest --workspace {quoted(workspace)}"
    if products is not None:
        command += f" --product <{'|'.join(products)}>"
    return command


def pending_lines(
    *,
    launcher: Path,
    workspace: Path,
    items: Sequence[Mapping[str, Any]],
    line_counts: Mapping[str, int | None],
    products: Sequence[str] | None,
    protocol: str,
) -> list[str]:
    """The NEXT ACTION block of a pending attestation.

    `products` is the product vocabulary when the product is still to be declared, and
    `None` once it is known. `protocol` is the path of the session's own protocol,
    which is listed when the session follows that of another release.
    """
    lines = [NEXT_ACTION]
    if any(item["file"] == protocol for item in items):
        lines.append(REPLACED_PROTOCOL.format(file=protocol))
    product_needed = products is not None
    command = attest_command(launcher, workspace, products=products)
    if not items:
        if product_needed:
            lines.append(PRODUCT_LINE)
        lines.extend(["Run:", command])
        return lines
    lines.append(
        "1. Read each file in full, from its first line to its last. Where the reading tool "
        "returns only part of a file, continue until the last line:"
    )
    for item in items:
        count = line_counts.get(str(item["file"]))
        size = f"{count} lines" if count is not None else "line count unknown"
        lines.append(f"   - {item['read_path']}  ({item['file']}, {size})")
    lines.append("2. Quote these lines exactly:")
    for item in items:
        numbers = ", ".join(str(entry["line"]) for entry in item["lines"])
        lines.append(f"   - {item['file']}: lines {numbers}")
    if product_needed:
        lines.append(PRODUCT_LINE)
    lines.append("3. Run:")
    lines.append(f"{command} <<'{HEREDOC_TAG}'")
    for item in items:
        for entry in item["lines"]:
            lines.append(f"@@ {item['file']}:{entry['line']}")
            lines.append(f"<text of line {entry['line']}>")
    lines.append(HEREDOC_TAG)
    return lines


def authorized_lines(
    *,
    launcher: Path,
    workspace: Path,
    stage: str,
    next_stage: str | None,
    version: str,
    commit: str,
    session: str | None,
    record_version: bool,
    snapshot: SnapshotNote | None,
    editorial: Sequence[str] = (),
    notice: str = "",
) -> list[str]:
    """The NEXT ACTION block of an authorized stage. `notice` is for the owner."""
    lines = [
        NEXT_ACTION,
        f"Proceed with stage {stage} under IJOS {version} (commit {_short(commit, SHORT_COMMIT)}).",
    ]
    if record_version:
        lines.append(
            f'Record ijos_version "{version}" in run-state.json (Docs/ijos-process.md section 4c).'
        )
    else:
        lines.append(
            f"Leave run-state.json without ijos_version: the run continues under {version} "
            "(Docs/ijos-process.md section 4c)."
        )
    if notice:
        lines.append(f"Tell the owner now: {notice}")
    lines.extend(editorial)
    if next_stage is not None:
        gate = (
            f"python3 {quoted(launcher)} gate --workspace {quoted(workspace)} --stage {next_stage}"
        )
        if session:
            gate += f" --session {quoted(session)}"
        lines.append(f"Before the next stage, run: {gate}")
    if snapshot is not None:
        newer_version = snapshot.newer_version or "an unreadable version"
        lines.append(
            f"This run is bound to IJOS {snapshot.bound_version} "
            f"(commit {_short(snapshot.bound_commit, SHORT_COMMIT)}). The local methodology has "
            f"changed since: the working tree now holds IJOS {newer_version} "
            f"(HEAD {_short(snapshot.newer_commit, SHORT_COMMIT)})."
        )
        lines.append("Read the methodology only from these snapshot files:")
        lines.extend(f"   - {path}  ({name})" for name, path in snapshot.paths)
        lines.append(SNAPSHOT_SENTENCE)
    return lines


def usage_lines(message: str) -> list[str]:
    """The output of a usage error: no check ran and nothing changed."""
    return [
        status_line(USAGE_STATUS),
        f"Usage error: {message}",
        "Nothing was authorized and no status changed. Correct the command and run it again.",
    ]

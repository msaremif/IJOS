"""Outcomes: what a command prints and returns, and the state-bound output helpers.

An `Outcome` holds the status, the exit code, the text and the JSON payload of one
command. Everything printed here is paths, identifiers, hashes and check results.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from . import attestation, checks, report
from . import state as state_io
from .binding import SOURCE_SNAPSHOT, is_version_line
from .manifest import Manifest
from .methodology import effective_paths, fingerprint_of, snapshot_path
from .project import absolute
from .release import PROTOCOL
from .repository import Repository, same_path
from .researcher import STYLE_GUIDE, check_configuration

EXIT_OK: Final[int] = 0
EXIT_BLOCKED: Final[int] = 2
EXIT_USAGE: Final[int] = 64

PENDING: Final[str] = state_io.PENDING_ATTESTATION
AUTHORIZED: Final[str] = state_io.AUTHORIZED
BLOCKED: Final[str] = state_io.BLOCKED
VERIFIED: Final[str] = checks.VERIFIED
VALID: Final[str] = "VALID"
USAGE_ERROR: Final[str] = report.USAGE_STATUS

# The Skill that reads the editorial files.
EDITORIAL_SKILL: Final[str] = "writing"

NO_STATE: Final[str] = "this workspace holds no Warm-up state; run warmup first"
WORKSPACE_MOVED: Final[str] = "the workspace was moved since the Warm-up; run warmup --mode resume"


class UsageError(ValueError):
    """The command cannot be run as given: exit code 64, nothing changes."""


@dataclass(frozen=True, slots=True)
class Outcome:
    """The result of one command: what to print and the exit code."""

    status: str
    exit_code: int
    text: str
    payload: dict[str, Any]


@dataclass(frozen=True, slots=True)
class Environment:
    """What every command works with."""

    agent_dir: Path
    manifest: Manifest
    repository: Repository
    at: str
    history: checks.Check


def compose(status: str, message: Sequence[str], body: Sequence[str], tail: Sequence[str]) -> str:
    """The printed text: the status line, the message, the report, then the closing block."""
    lines = [report.status_line(status), *message, *body]
    if tail:
        lines.extend(["", *tail])
    return "\n".join(lines)


def record_of(state: Mapping[str, Any]) -> dict[str, Any] | None:
    """The execution record of the current cycle, or the latest one."""
    records: list[dict[str, Any]] = state.get("warmups") or []
    warmup_id = state["authorization"].get("warmup_id")
    for record in reversed(records):
        if record.get("warmup_id") == warmup_id:
            return record
    return records[-1] if records else None


def make_payload(
    status: str,
    exit_code: int,
    message: str,
    *,
    state: Mapping[str, Any] | None = None,
    state_path: Path | None = None,
    workspace: Path | None = None,
    record: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """The `--json` object every command prints: the same keys for every command."""
    shown = record if record is not None else (record_of(state) if state is not None else None)
    warmup_id = shown.get("warmup_id") if shown is not None else None
    if state is not None:
        warmup_id = state["authorization"].get("warmup_id") or warmup_id
        workspace = workspace or Path(str(state["workspace"]))
    return {
        "status": status,
        "exit_code": exit_code,
        "message": message,
        "warmup_id": warmup_id,
        "workspace": str(workspace) if workspace is not None else None,
        "state_path": str(state_path) if state_path is not None else None,
        "record": shown,
        "pending": state["pending"] if state is not None else None,
        "binding": state["binding"] if state is not None else None,
        "authorization": state["authorization"] if state is not None else None,
        "output": state["output"] if state is not None else None,
    }


def usage(message: str) -> Outcome:
    """A usage error: exit code 64, nothing checked and nothing changed."""
    text = "\n".join(report.usage_lines(message))
    return Outcome(USAGE_ERROR, EXIT_USAGE, text, make_payload(USAGE_ERROR, EXIT_USAGE, message))


def blocked(
    message: str,
    remediation: Sequence[str],
    *,
    body: Sequence[str] = (),
    state: Mapping[str, Any] | None = None,
    state_path: Path | None = None,
    workspace: Path | None = None,
    record: Mapping[str, Any] | None = None,
) -> Outcome:
    """A blocked outcome: exit code 2, ending with the stop directive and the remediation."""
    text = compose(BLOCKED, [f"Blocked: {message}"], body, report.blocked_lines(remediation))
    payload = make_payload(
        BLOCKED,
        EXIT_BLOCKED,
        message,
        state=state,
        state_path=state_path,
        workspace=workspace,
        record=record,
    )
    return Outcome(BLOCKED, EXIT_BLOCKED, text, payload)


def warmup_command(env: Environment, workspace: Path) -> str:
    """The command that starts a new cycle for an existing workspace."""
    launcher = report.quoted(env.repository.launcher)
    return f"python3 {launcher} warmup --mode resume --project {report.quoted(workspace)}"


def rerun(env: Environment, workspace: Path | None) -> str:
    """The remediation line of a block that a new cycle resolves."""
    if workspace is None:
        return "- Remove the cause, then run the Warm-up again."
    return f"- Remove the cause, then start a new cycle: {warmup_command(env, workspace)}"


def view(env: Environment, state: Mapping[str, Any]) -> report.View:
    """The live values of a state, shown in place of those recorded at Warm-up time."""
    binding = state.get("binding")
    output = state["output"]
    authorization = state["authorization"]
    if binding is None:
        return report.View(
            product=output["product_type"],
            depth=output["depth_preset"],
            stage=authorization["stage"],
            authorized_stages=tuple(authorization["authorized_stages"]),
        )
    fingerprint, _effective = fingerprint_of(env.manifest, output["product_type"], binding["files"])
    return report.View(
        product=output["product_type"],
        depth=output["depth_preset"],
        stage=authorization["stage"],
        bound_version=binding["ijos_version"],
        source=binding["source"],
        commit=binding["commit"],
        fingerprint=fingerprint,
        authorized_stages=tuple(authorization["authorized_stages"]),
    )


def report_body(env: Environment, state: Mapping[str, Any]) -> list[str]:
    """The report of the current cycle with the live values of the state."""
    record = record_of(state)
    return report.report_lines(record, view(env, state)) if record is not None else []


def write_report(
    env: Environment, state: Mapping[str, Any], status: str, notes: Sequence[str]
) -> None:
    """Rewrite `<workspace>/ijos-warmup-report.md` with the latest report."""
    record = record_of(state)
    if record is None:
        return
    path = Path(str(state["workspace"])) / env.manifest.workspace.report
    text = report.report_markdown(status, record, view(env, state), notes)
    state_io.write_text_atomic(path, text)


def line_counts(items: Sequence[Mapping[str, Any]]) -> dict[str, int | None]:
    """The number of lines of each challenged file, as the session will read it."""
    counts: dict[str, int | None] = {}
    for item in items:
        try:
            text = Path(str(item["read_path"])).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            counts[str(item["file"])] = None
        else:
            counts[str(item["file"])] = len(attestation.split_lines(text))
    return counts


def snapshot_note(env: Environment, state: Mapping[str, Any]) -> report.SnapshotNote | None:
    """What a snapshot-bound run is told when a stage is authorized; `None` otherwise."""
    binding = state["binding"]
    if binding["source"] != SOURCE_SNAPSHOT:
        return None
    newer = binding.get("newer_local_version") or {}
    effective = effective_paths(env.manifest, state["output"]["product_type"], binding["files"])
    paths = tuple((path, str(snapshot_path(str(binding["commit"]), path))) for path in effective)
    return report.SnapshotNote(
        bound_version=str(binding["ijos_version"]),
        bound_commit=str(binding["commit"]),
        newer_version=newer.get("ijos_version"),
        newer_commit=newer.get("head"),
        paths=paths,
    )


def pending_outcome(
    env: Environment,
    state: Mapping[str, Any],
    state_path: Path,
    message: Sequence[str],
    exit_code: int = EXIT_OK,
) -> Outcome:
    """A pending outcome: the report, then the files to read and the lines to quote."""
    pending = state["pending"] or {}
    items: list[dict[str, Any]] = pending.get("items") or []
    tail = report.pending_lines(
        launcher=env.repository.launcher,
        workspace=Path(str(state["workspace"])),
        items=items,
        line_counts=line_counts(items),
        products=env.manifest.products if state["output"]["product_type"] is None else None,
        protocol=PROTOCOL,
    )
    notes = list(message)
    binding = state.get("binding")
    if binding is not None and binding["source"] == SOURCE_SNAPSHOT:
        notes.append(
            "This run reads its bound methodology from a snapshot: read the files at the "
            "snapshot paths listed below, not the working tree."
        )
    text = compose(PENDING, notes, report_body(env, state), tail)
    payload = make_payload(
        PENDING, exit_code, " ".join(message), state=state, state_path=state_path
    )
    return Outcome(PENDING, exit_code, text, payload)


def authorized_outcome(
    env: Environment, state: Mapping[str, Any], state_path: Path, message: Sequence[str]
) -> Outcome:
    """An authorized outcome: the report, then how to proceed and the next gate."""
    authorization = state["authorization"]
    binding = state["binding"]
    stage = str(authorization["stage"])
    version = str(binding["ijos_version"])
    editorial: list[str] = []
    if env.manifest.stages[stage] == EDITORIAL_SKILL:
        root = env.repository.root
        configuration, researcher = check_configuration(root)
        problem = "" if configuration.status == checks.PASS else configuration.detail
        editorial = report.editorial_lines(root / STYLE_GUIDE, researcher, problem)
    release_check = (record_of(state) or {}).get("release_check") or {}
    first = len(authorization["authorized_stages"]) == 1
    tail = report.authorized_lines(
        launcher=env.repository.launcher,
        workspace=Path(str(state["workspace"])),
        stage=stage,
        next_stage=env.manifest.next_stage(stage),
        version=version,
        commit=str(binding["commit"]),
        session=authorization.get("session"),
        record_version=not is_version_line(version),
        snapshot=snapshot_note(env, state),
        editorial=editorial,
        notice=str(release_check.get("notice") or "") if first else "",
    )
    text = compose(AUTHORIZED, message, report_body(env, state), tail)
    payload = make_payload(
        AUTHORIZED, EXIT_OK, " ".join(message), state=state, state_path=state_path
    )
    return Outcome(AUTHORIZED, EXIT_OK, text, payload)


def block_state(
    env: Environment,
    state: dict[str, Any],
    state_path: Path,
    reason: str,
    event: str,
    detail: Mapping[str, Any] | None = None,
) -> None:
    """Record a blocked cycle in the state file: nothing stays authorized."""
    authorization = state["authorization"]
    authorization["status"] = BLOCKED
    authorization["reason"] = reason
    state["pending"] = None
    state_io.add_event(state, env.at, event, {"reason": reason, **(detail or {})})
    state_io.save(state_path, state)
    write_report(env, state, BLOCKED, [f"Blocked: {reason}"])


def blocked_from_state(
    env: Environment,
    state: Mapping[str, Any],
    state_path: Path,
    reason: str,
    remediation: Sequence[str] | None = None,
) -> Outcome:
    """A blocked outcome that carries the report and the state of the workspace."""
    workspace = Path(str(state["workspace"]))
    lines = list(remediation) if remediation is not None else [rerun(env, workspace)]
    return blocked(reason, lines, body=report_body(env, state), state=state, state_path=state_path)


def open_state(env: Environment, workspace_argument: str) -> tuple[dict[str, Any], Path] | Outcome:
    """Load the state of a workspace, or the blocked outcome that explains why not."""
    workspace = absolute(workspace_argument)
    state_path = workspace / env.manifest.workspace.state
    try:
        state = state_io.load(state_path)
    except state_io.StateError as exc:
        return blocked(
            str(exc),
            [
                f"- Owner action: restore or remove {state_path}; then start a new cycle: "
                f"{warmup_command(env, workspace)}"
            ],
            workspace=workspace,
            state_path=state_path,
        )
    if state is None:
        return blocked(NO_STATE, [rerun(env, workspace)], workspace=workspace)
    if not same_path(Path(str(state["workspace"])), workspace):
        return blocked(WORKSPACE_MOVED, [rerun(env, workspace)], workspace=workspace)
    return state, state_path

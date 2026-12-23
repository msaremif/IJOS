"""The commands of the controller: one function per command, each returning an `Outcome`.

Every command fails closed: an unexpected error is exit code 2 with status `BLOCKED`,
never an authorization. The commands receive paths and vocabulary only; there is no
parameter through which a subject, an instruction or file content could arrive.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

from . import attestation, checks, report
from . import state as state_io
from .binding import BindingRequest, plan_binding, run_state_problem
from .cycle import CycleRequest, declared_versions, run_cycle, selfcheck
from .decision import decision_problem, requirement
from .history import with_history
from .manifest import Manifest, ManifestError, load_manifest
from .methodology import SnapshotError, load_canon
from .outcome import (
    AUTHORIZED,
    BLOCKED,
    EXIT_BLOCKED,
    EXIT_OK,
    EXIT_USAGE,
    PENDING,
    VALID,
    Environment,
    Outcome,
    UsageError,
    authorized_outcome,
    block_state,
    blocked,
    blocked_from_state,
    compose,
    make_payload,
    open_state,
    pending_outcome,
    report_body,
    rerun,
    usage,
    warmup_command,
    write_report,
)
from .platforms import running_session
from .project import MODE_RESUME, MODES, absolute, holds_run, read_run_state
from .reads import (
    DEPTH_PRODUCT,
    FILE_CHANGED,
    PURPOSE_GATE,
    authorize,
    declare,
    ensure_snapshot,
    issue,
    item_changed,
    profile_check,
    read_path,
    record_check,
    recorded_output,
    required_reads,
    unattested,
)
from .release import PROTOCOL, UpdateError, installed_release, local_changes
from .repository import RepositoryFacts, is_inside, locate, verify_identity

__all__ = [
    "EXIT_BLOCKED",
    "EXIT_OK",
    "EXIT_USAGE",
    "Outcome",
    "UsageError",
    "blocked_outcome",
    "run_attest",
    "run_gate",
    "run_rebind",
    "run_selfcheck",
    "run_status",
    "run_version",
    "run_warmup",
    "usage_outcome",
]

NEW_SESSION: Final[str] = "new session: run warmup --mode resume"
EMPTY_SESSION: Final[str] = (
    "--session is empty. Omit it: the controller reads the session ID from the host "
    "platform where the platform gives one"
)
VERSION: Final[str] = "VERSION"
DECLARE_PRODUCT: Final[str] = "declare the product with --product"
THREE_FAILURES: Final[str] = "three failed attestations in this cycle; run warmup again"
NOT_AUTHORIZED_YET: Final[str] = (
    "the Warm-up of this cycle is not authorized yet; complete the read attestation first"
)

_DECISION_ID: Final[re.Pattern[str]] = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_SESSION_LIMIT: Final[int] = 200

type Answers = str | Callable[[], str] | None


def usage_outcome(message: str) -> Outcome:
    """The outcome of a command line that cannot be parsed."""
    return usage(message)


def blocked_outcome(message: str) -> Outcome:
    """The outcome of an error outside any command: `BLOCKED`, exit code 2."""
    return blocked(
        message, ["- Report this error to the owner. Nothing was authorized by this command."]
    )


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _check_stage(manifest: Manifest, stage: str | None) -> str | None:
    value = _clean(stage)
    if value is not None and value not in manifest.stages:
        raise UsageError(f"--stage must be one of {', '.join(manifest.stage_names)}")
    return value


def _check_output(
    manifest: Manifest, product: str | None, depth: str | None, current: str | None
) -> tuple[str | None, str | None]:
    """Validate `--product` and `--depth` against the vocabulary."""
    product = _clean(product)
    depth = _clean(depth)
    if product is not None and product not in manifest.products:
        retired = manifest.retired(product)
        if retired is not None:
            raise UsageError(f"--product: {retired.problem}")
        raise UsageError(f"--product must be one of {', '.join(manifest.products)}")
    if depth is not None and depth not in manifest.depth_presets:
        raise UsageError(f"--depth must be one of {', '.join(manifest.depth_presets)}")
    if depth is not None and (product or current) != DEPTH_PRODUCT:
        raise UsageError(f"--depth is valid only with the {DEPTH_PRODUCT} product")
    return product, depth


def _check_session(session: str | None) -> str | None:
    """The session the caller names, or the one the host platform names."""
    if session is None:
        session = running_session()
    if session is not None and not session.strip():
        raise UsageError(EMPTY_SESSION)
    value = _clean(session)
    if value is not None and (len(value) > _SESSION_LIMIT or not value.isprintable()):
        raise UsageError("--session must be a printable identifier of at most 200 characters")
    return value


def _warmup(
    env: Environment,
    *,
    project: str,
    mode: str,
    workspace: str | None,
    source_folders: Sequence[str],
    stage: str | None,
    session: str | None,
    protocol: str | None,
) -> Outcome:
    if mode not in MODES:
        raise UsageError(f"--mode must be one of {', '.join(MODES)}")
    if not project.strip():
        raise UsageError("--project needs a path")
    request = CycleRequest(
        project=project,
        mode=mode,
        workspace=_clean(workspace),
        source_folders=tuple(folder for folder in source_folders if folder.strip()),
        stage=_check_stage(env.manifest, stage),
        session=_check_session(session),
        protocol=_clean(protocol),
    )
    return run_cycle(env, request)


def _identity_failure(
    env: Environment, state: dict[str, Any], state_path: Path, event: str
) -> tuple[Outcome | None, RepositoryFacts]:
    """Re-verify R1 to R4; a failure blocks the cycle."""
    found, facts = verify_identity(env.repository, env.manifest)
    failed = [check.to_json() for check in found.values() if check.blocks]
    if not failed:
        return None, facts
    ids = ", ".join(check["id"] for check in failed)
    reason = f"the repository identity is no longer verified: {ids}"
    block_state(env, state, state_path, reason, event, {"failed": [c["id"] for c in failed]})
    lines = [report.check_line(check) for check in failed]
    outcome = blocked(
        reason,
        report.remediation_lines(failed),
        body=[*report_body(env, state), *lines],
        state=state,
        state_path=state_path,
    )
    return outcome, facts


def _read_answers(answers: Answers) -> str:
    if answers is None:
        return ""
    return answers if isinstance(answers, str) else answers()


def _attest(
    env: Environment,
    *,
    workspace: str,
    product: str | None,
    depth: str | None,
    answers: Answers,
) -> Outcome:
    manifest = env.manifest
    opened = open_state(env, workspace)
    if isinstance(opened, Outcome):
        return opened
    state, state_path = opened
    authorization = state["authorization"]
    product, depth = _check_output(manifest, product, depth, state["output"]["product_type"])

    if authorization["status"] == BLOCKED:
        return blocked_from_state(
            env, state, state_path, str(authorization.get("reason") or "this cycle is blocked")
        )
    pending = state["pending"]
    binding = state.get("binding")
    if pending is None or binding is None:
        if authorization["status"] == AUTHORIZED and binding is not None:
            message = ["No read is pending. This cycle is already authorized."]
            if product is not None or depth is not None:
                message.append(
                    "--product and --depth were not applied: the output type of an authorized "
                    "cycle is changed with gate."
                )
            return authorized_outcome(env, state, state_path, message)
        return blocked_from_state(env, state, state_path, "no read challenge is open; run warmup")

    event = "ATTESTATION_FAILED"
    failure, _facts = _identity_failure(env, state, state_path, event)
    if failure is not None:
        return failure
    # The challenged files are compared before a snapshot is exported again: a
    # re-export would hide that a snapshot file changed after the challenge.
    items: list[dict[str, Any]] = list(pending.get("items") or [])
    if any(item_changed(item) for item in items):
        block_state(env, state, state_path, FILE_CHANGED, event)
        return blocked_from_state(env, state, state_path, FILE_CHANGED)
    try:
        ensure_snapshot(env, binding)
    except SnapshotError as exc:
        block_state(env, state, state_path, str(exc), event)
        return blocked_from_state(env, state, state_path, str(exc))

    try:
        parsed = attestation.parse_answers(_read_answers(answers)) if items else []
    except attestation.AnswerFormatError as exc:
        raise UsageError(str(exc)) from exc
    verification = attestation.verify(items, parsed)
    if items and not verification.passed and not verification.failed and product is None:
        expected = ", ".join(str(item["file"]) for item in items)
        if parsed:
            raise UsageError(f"the answers name none of the challenged files ({expected})")
        raise UsageError("no answers were supplied on standard input or with --answers-file")

    by_file = {str(item["file"]): item for item in items}
    for file in verification.passed:
        item = by_file[file]
        state["attested"][file] = {
            "sha256": item["sha256"],
            "at": env.at,
            "lines": [entry["line"] for entry in item["lines"]],
        }
    if verification.passed:
        state_io.add_event(
            state, env.at, "ATTESTATION_PASSED", {"files": list(verification.passed)}
        )
    if verification.failed:
        authorization["failed_attestations"] = int(authorization["failed_attestations"]) + 1
        count = authorization["failed_attestations"]
        if count >= attestation.MAX_FAILED_ATTESTATIONS:
            block_state(
                env,
                state,
                state_path,
                THREE_FAILURES,
                event,
                {"files": list(verification.failed), "failed_attestations": count},
            )
            return blocked_from_state(env, state, state_path, THREE_FAILURES)
        state_io.add_event(
            state,
            env.at,
            event,
            {"files": list(verification.failed), "failed_attestations": count},
        )

    if product is not None:
        profile = profile_check(env, binding, product)
        record_check(state, profile)
        if profile.blocks:
            reason = f"D3 failed for product {product}: {profile.detail}"
            block_state(env, state, state_path, reason, event, {"failed": ["D3"]})
            return blocked(
                reason,
                report.remediation_lines([profile.to_json()]),
                body=report_body(env, state),
                state=state,
                state_path=state_path,
            )
        declare(env, state, product, depth, "attest")
    declared = state["output"]["product_type"]

    stage = str(pending["stage"])
    try:
        redrawn = issue(env, binding, list(verification.failed))
        kept = [by_file[file] for file in verification.unanswered]
        covered = {str(item["file"]) for item in (*kept, *redrawn)}
        required = required_reads(manifest, stage, declared)
        added = issue(
            env,
            binding,
            [file for file in unattested(env, state, required) if file not in covered],
        )
    except attestation.FileChangedError:
        block_state(env, state, state_path, FILE_CHANGED, event)
        return blocked_from_state(env, state, state_path, FILE_CHANGED)
    position = {file: index for index, file in enumerate(required)}
    open_items = sorted(
        (*kept, *redrawn, *added), key=lambda item: position.get(str(item["file"]), len(position))
    )

    if open_items or declared is None:
        changed = bool(redrawn or added)
        state["pending"] = {
            "purpose": pending["purpose"],
            "stage": stage,
            "issued_at": env.at if changed else pending["issued_at"],
            "items": open_items,
        }
        authorization["status"] = PENDING
        state_io.save(state_path, state)
        if verification.failed:
            count = authorization["failed_attestations"]
            message = [
                f"Attestation failed for: {', '.join(verification.failed)} "
                f"(failed submission {count} of {attestation.MAX_FAILED_ATTESTATIONS}).",
                "A new challenge was drawn for those files. Read them again in full.",
            ]
            return pending_outcome(env, state, state_path, message)
        if not open_items:
            message = [f"All required files are attested; {DECLARE_PRODUCT}."]
            return pending_outcome(env, state, state_path, message, EXIT_USAGE)
        done = ", ".join(verification.passed) or "none"
        return pending_outcome(env, state, state_path, [f"Attested: {done}. Reads remain."])

    purpose = str(pending["purpose"])
    authorize(env, state, purpose, stage)
    state_io.save(state_path, state)
    message = [f"Read attestation complete. Stage {stage} is authorized."]
    write_report(env, state, AUTHORIZED, message)
    return authorized_outcome(env, state, state_path, message)


def _gate_refused(
    env: Environment,
    state: dict[str, Any],
    state_path: Path,
    stage: str,
    reason: str,
    remediation: str,
) -> Outcome:
    """Refuse a gate without touching the cycle's authorization."""
    state_io.add_event(state, env.at, "GATE_BLOCKED", {"stage": stage, "reason": reason})
    state_io.save(state_path, state)
    return blocked_from_state(env, state, state_path, reason, [remediation])


def _gate(
    env: Environment,
    *,
    workspace: str,
    stage: str,
    product: str | None,
    depth: str | None,
    session: str | None,
) -> Outcome:
    manifest = env.manifest
    target = _check_stage(manifest, stage)
    if target is None:
        raise UsageError("--stage is required")
    session = _check_session(session)
    opened = open_state(env, workspace)
    if isinstance(opened, Outcome):
        return opened
    state, state_path = opened
    authorization = state["authorization"]
    product, depth = _check_output(manifest, product, depth, state["output"]["product_type"])
    event = "GATE_BLOCKED"

    if authorization["status"] == BLOCKED:
        return blocked_from_state(
            env, state, state_path, str(authorization.get("reason") or "this cycle is blocked")
        )
    binding = state.get("binding")
    workspace_path = Path(str(state["workspace"]))
    if authorization.get("authorized_at") is None or binding is None:
        launcher = report.quoted(env.repository.launcher)
        return _gate_refused(
            env,
            state,
            state_path,
            target,
            NOT_AUTHORIZED_YET,
            "- Complete the open read attestation, then run the gate again. To see it: "
            f"python3 {launcher} status --workspace {report.quoted(workspace_path)}",
        )
    recorded = authorization.get("session")
    if recorded and session != recorded:
        return _gate_refused(
            env,
            state,
            state_path,
            target,
            NEW_SESSION,
            f"- Start a new cycle in this session: {warmup_command(env, workspace_path)}",
        )

    failure, facts = _identity_failure(env, state, state_path, event)
    if failure is not None:
        return failure

    run_state = read_run_state(workspace_path, manifest)
    if run_state.present and not run_state.valid:
        reason = run_state.error or "run-state.json cannot be used"
        block_state(env, state, state_path, reason, event, {"stage": target})
        return blocked(
            reason,
            report.remediation_lines([checks.failed("P6", reason).to_json()]),
            body=report_body(env, state),
            state=state,
            state_path=state_path,
        )
    if run_state.present and run_state.ijos_version is None:
        unrecorded = run_state_problem(binding, run_state, manifest)
        if unrecorded is not None:
            return _gate_refused(
                env,
                state,
                state_path,
                target,
                unrecorded,
                f'- Record ijos_version "{binding["ijos_version"]}" in run-state.json '
                "(Docs/ijos-process.md section 4c), then run the gate again.",
            )
    recorded_product, recorded_depth = recorded_output(state, run_state)
    resolved = product or recorded_product
    resolved_depth = depth if product is not None or depth is not None else recorded_depth

    canon = load_canon(env.repository.root, manifest)
    versions, _supported = declared_versions(env)
    plan = plan_binding(
        BindingRequest(
            manifest=manifest,
            git=env.repository.git,
            root=env.repository.root,
            canon=canon,
            declared=versions.declared,
            head=facts.head,
            run_state=run_state,
            product=resolved,
            at=env.at,
            existing=binding,
            keep_snapshot=True,
        )
    )
    if not plan.ok or plan.binding is None:
        block_state(env, state, state_path, plan.detail, event, {"stage": target, "failed": ["B1"]})
        return blocked(
            plan.detail,
            report.remediation_lines([checks.failed("B1", plan.detail).to_json()]),
            body=report_body(env, state),
            state=state,
            state_path=state_path,
        )
    binding = plan.binding
    state["binding"] = binding
    notes: list[str] = []
    if plan.drifted:
        state_io.add_event(
            state,
            env.at,
            "AUTHORIZATION_INVALIDATED",
            {"reason": "methodology changed since binding", "changed": list(plan.changed)},
        )
        state_io.add_event(
            state,
            env.at,
            "REAUTHORIZED_FROM_SNAPSHOT",
            {"commit": binding["commit"], "ijos_version": binding["ijos_version"]},
        )
        notes.append(
            "The local methodology changed since this run was bound. The working-tree "
            "authorization is invalidated; the run continues under its binding from a snapshot."
        )

    if resolved is not None and resolved != state["output"]["product_type"]:
        profile = profile_check(env, binding, resolved)
        record_check(state, profile)
        if profile.blocks:
            reason = f"D3 failed for product {resolved}: {profile.detail}"
            block_state(env, state, state_path, reason, event, {"stage": target, "failed": ["D3"]})
            return blocked(
                reason,
                report.remediation_lines([profile.to_json()]),
                body=report_body(env, state),
                state=state,
                state_path=state_path,
            )
    if resolved is not None:
        source = "gate" if product is not None else "run-state"
        declare(env, state, resolved, resolved_depth, source)
    declared = state["output"]["product_type"]

    required = required_reads(manifest, target, declared)
    missing = unattested(env, state, required)
    if not missing:
        authorize(env, state, PURPOSE_GATE, target)
        state_io.save(state_path, state)
        message = [*notes, f"Gate passed. Stage {target} is authorized."]
        write_report(env, state, AUTHORIZED, message)
        return authorized_outcome(env, state, state_path, message)

    pending = state["pending"]
    reusable = (
        pending is not None
        and pending.get("purpose") == PURPOSE_GATE
        and pending.get("stage") == target
        and [str(item["file"]) for item in pending["items"]] == missing
        and not any(item_changed(item) for item in pending["items"])
        and all(
            item["read_path"] == str(read_path(env, binding, str(item["file"])))
            for item in pending["items"]
        )
    )
    if not reusable:
        try:
            items = issue(env, binding, missing)
        except attestation.FileChangedError:
            block_state(env, state, state_path, FILE_CHANGED, event, {"stage": target})
            return blocked_from_state(env, state, state_path, FILE_CHANGED)
        state["pending"] = {
            "purpose": PURPOSE_GATE,
            "stage": target,
            "issued_at": env.at,
            "items": items,
        }
    authorization["status"] = PENDING
    state_io.save(state_path, state)
    message = [
        *notes,
        f"Stage {target} needs these files read in this cycle before it is authorized.",
    ]
    return pending_outcome(env, state, state_path, message)


def _status(env: Environment, *, workspace: str) -> Outcome:
    """Read-only: the recorded state, checked against the repository as it is now."""
    manifest = env.manifest
    opened = open_state(env, workspace)
    if isinstance(opened, Outcome):
        return opened
    state, state_path = opened
    authorization = state["authorization"]
    recorded = str(authorization["status"])
    binding = state.get("binding")

    problems: list[str] = []
    notes: list[str] = []
    failed: list[dict[str, Any]] = []
    found, facts = verify_identity(env.repository, manifest)
    failed.extend(check.to_json() for check in found.values() if check.blocks)
    problems.extend(report.check_line(check) for check in failed)

    if binding is None:
        problems.append("the run has no binding")
    elif not failed:
        versions, _supported = declared_versions(env)
        plan = plan_binding(
            BindingRequest(
                manifest=manifest,
                git=env.repository.git,
                root=env.repository.root,
                canon=load_canon(env.repository.root, manifest),
                declared=versions.declared,
                head=facts.head,
                run_state=read_run_state(Path(str(state["workspace"])), manifest),
                product=state["output"]["product_type"],
                at=env.at,
                existing=binding,
                keep_snapshot=True,
                write=False,
            )
        )
        if not plan.ok:
            problems.append(f"[FAIL] B1 {checks.TITLES['B1']}: {plan.detail}")
            failed.append(checks.failed("B1", plan.detail).to_json())
        elif plan.drifted:
            notes.append(
                "The working tree differs from the binding: the next gate invalidates the "
                "working-tree authorization and continues from a snapshot."
            )
        current = [manifest.governing.path, PROTOCOL]
        if plan.ok and recorded == AUTHORIZED:
            notes.extend(
                f"{file} changed since it was attested: the next gate requires it to be read again."
                for file in unattested(env, state, current)
            )

    body = report_body(env, state)
    if recorded == AUTHORIZED and not problems:
        stages = ", ".join(authorization["authorized_stages"]) or "none"
        message = [f"The authorization is valid. Authorized stages: {stages}.", *notes]
        text = compose(VALID, message, body, [])
        payload = make_payload(VALID, EXIT_OK, message[0], state=state, state_path=state_path)
        return Outcome(VALID, EXIT_OK, text, payload)

    if recorded == PENDING and not problems:
        message = ["A read attestation is open. The stage it guards is not authorized yet."]
        return pending_outcome(env, state, state_path, message, EXIT_BLOCKED)

    if problems:
        reason = "the recorded state is not valid now: " + "; ".join(problems)
        remediation = report.remediation_lines(failed) or [
            rerun(env, Path(str(state["workspace"])))
        ]
    else:
        reason = str(authorization.get("reason") or "this cycle is blocked")
        remediation = [rerun(env, Path(str(state["workspace"])))]
    return blocked(reason, remediation, body=body, state=state, state_path=state_path)


def _rebind(
    env: Environment, *, workspace: str, owner_decision: str, register: str | None
) -> Outcome:
    manifest = env.manifest
    decision = owner_decision.strip()
    if _DECISION_ID.match(decision) is None:
        raise UsageError("--owner-decision must be a decision ID such as D-004")
    workspace_path = absolute(workspace)
    state_path = workspace_path / manifest.workspace.state
    try:
        state = state_io.load(state_path)
    except state_io.StateError as exc:
        return blocked(
            str(exc),
            [f"- Owner action: restore or remove {state_path}."],
            workspace=workspace_path,
            state_path=state_path,
        )
    if not workspace_path.is_dir() or not holds_run(workspace_path, manifest.workspace):
        return blocked(
            "this workspace holds no run to rebind",
            ["- Name the workspace of the run whose version the owner decided to switch."],
            workspace=workspace_path,
        )
    project = workspace_path.parent
    register_path = (
        absolute(register)
        if register
        else (workspace_path / manifest.workspace.decision_register).resolve()
    )
    if not is_inside(register_path, project):
        raise UsageError("the Owner Decision Register must be a file inside the project")
    versions, _supported = declared_versions(env)
    target = str(versions.declared) if versions.declared is not None else None
    problem = decision_problem(register_path, decision, target)
    if problem is not None:
        return blocked(
            f"rebind refused: {problem}; the run stays on its bound version",
            [f"- {requirement(target)}"],
            body=report_body(env, state) if state is not None else (),
            state=state,
            state_path=state_path if state is not None else None,
            workspace=workspace_path,
        )
    session = state["authorization"].get("session") if state is not None else None
    request = CycleRequest(
        project=str(workspace_path),
        mode=MODE_RESUME,
        workspace=None,
        session=session,
        owner_decision=decision,
    )
    return run_cycle(env, request)


def _run(agent_dir: Path, command: Callable[[Environment], Outcome]) -> Outcome:
    """Run one command; an unexpected error is `BLOCKED`, exit code 2."""
    try:
        agent = agent_dir.resolve()
        repository = locate(agent)
        manifest, git, history = with_history(agent, load_manifest(agent), repository.git)
        env = Environment(
            agent, manifest, replace(repository, git=git), state_io.timestamp(), history
        )
    except ManifestError as exc:
        return blocked(
            f"the agent manifest cannot be used: {exc}",
            ["- Owner action: restore manifest.json of the IJOS Agent from the repository."],
        )
    except Exception as exc:
        return blocked(
            f"unexpected error: {type(exc).__name__}: {exc}",
            ["- Report this error to the owner."],
        )
    try:
        return command(env)
    except UsageError as exc:
        return usage(str(exc))
    except Exception as exc:
        return blocked(
            f"unexpected error: {type(exc).__name__}: {exc}",
            ["- Report this error to the owner. Nothing was authorized by this command."],
        )


def run_warmup(
    agent_dir: Path,
    *,
    project: str | os.PathLike[str],
    mode: str,
    workspace: str | os.PathLike[str] | None = None,
    source_folders: Sequence[str | os.PathLike[str]] = (),
    stage: str | None = None,
    session: str | None = None,
    protocol: str | None = None,
) -> Outcome:
    """`warmup`: run every check, write the evidence, issue the read challenge."""
    return _run(
        agent_dir,
        lambda env: _warmup(
            env,
            project=os.fspath(project),
            mode=mode,
            workspace=os.fspath(workspace) if workspace is not None else None,
            source_folders=[os.fspath(folder) for folder in source_folders],
            stage=stage,
            session=session,
            protocol=protocol,
        ),
    )


def run_attest(
    agent_dir: Path,
    *,
    workspace: str | os.PathLike[str],
    product: str | None = None,
    depth: str | None = None,
    answers: Answers = None,
) -> Outcome:
    """`attest`: verify the submitted lines; authorize, or issue the remaining challenge."""
    return _run(
        agent_dir,
        lambda env: _attest(
            env, workspace=os.fspath(workspace), product=product, depth=depth, answers=answers
        ),
    )


def run_gate(
    agent_dir: Path,
    *,
    workspace: str | os.PathLike[str],
    stage: str,
    product: str | None = None,
    depth: str | None = None,
    session: str | None = None,
) -> Outcome:
    """`gate`: the automatic check before a stage (SPECIFICATION section 6)."""
    return _run(
        agent_dir,
        lambda env: _gate(
            env,
            workspace=os.fspath(workspace),
            stage=stage,
            product=product,
            depth=depth,
            session=session,
        ),
    )


def run_status(agent_dir: Path, *, workspace: str | os.PathLike[str]) -> Outcome:
    """`status`: read-only state and live validity. Never writes."""
    return _run(agent_dir, lambda env: _status(env, workspace=os.fspath(workspace)))


def run_rebind(
    agent_dir: Path,
    *,
    workspace: str | os.PathLike[str],
    owner_decision: str,
    register: str | os.PathLike[str] | None = None,
) -> Outcome:
    """`rebind`: bind the run to the current version by an ACTIVE owner decision."""
    return _run(
        agent_dir,
        lambda env: _rebind(
            env,
            workspace=os.fspath(workspace),
            owner_decision=owner_decision,
            register=os.fspath(register) if register is not None else None,
        ),
    )


def _version(env: Environment) -> Outcome:
    """What is installed here: the version, the release, the exact revision and the agent."""
    git = env.repository.git
    versions, _supported = declared_versions(env)
    head = git.head() if git is not None else None
    release = installed_release(git) if git is not None and head is not None else None
    try:
        changed = bool(local_changes(git)) if git is not None and head is not None else False
    except UpdateError:
        changed = False
    agent = env.manifest.agent
    lines = [
        f"IJOS {versions.declared or 'unreadable version'}",
        f"Release: {release or 'none (this commit is not a release)'}",
        f"Revision: {head or 'unknown'}{' with local changes' if changed else ''}",
        f"Agent: {agent.name} {agent.version}",
        f"Installation: {env.repository.root}",
    ]
    return Outcome(VERSION, EXIT_OK, "\n".join(lines), make_payload(VERSION, EXIT_OK, lines[0]))


def run_version(agent_dir: Path) -> Outcome:
    """`--version`: report what is installed. Checks and changes nothing."""
    return _run(agent_dir, _version)


def run_selfcheck(agent_dir: Path) -> Outcome:
    """`selfcheck`: repository, version, Skills and dependencies only."""
    return _run(agent_dir, selfcheck)

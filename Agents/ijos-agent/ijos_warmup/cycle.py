"""One Warm-up execution: every check, the evidence record and the read challenge.

The checks run in the order of SPECIFICATION section 4.1. `rebind` runs the same
verification with an owner decision; `selfcheck` runs the repository part only.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from . import attestation, checks, report
from . import state as state_io
from .binding import SOURCE_SNAPSHOT, SOURCE_WORKTREE, BindingPlan, BindingRequest, plan_binding
from .checks import Check
from .methodology import (
    Canon,
    VersionReport,
    check_checkpoints,
    check_dependencies,
    check_governing,
    check_methodology_directory,
    check_profiles,
    check_references,
    check_skill,
    check_skills_table,
    check_stage_vocabulary,
    check_supported,
    check_tracked_clean,
    check_versions,
    fingerprint_of,
    is_supported,
    load_canon,
    run_conformance,
    skill_check_id,
    skill_problems,
)
from .outcome import (
    BLOCKED,
    EXIT_OK,
    PENDING,
    VERIFIED,
    Environment,
    Outcome,
    blocked,
    compose,
    make_payload,
    pending_outcome,
    rerun,
    write_report,
)
from .project import (
    MODE_NEW,
    MODE_RESUME,
    NO_RUN_STATE,
    Layout,
    RunState,
    check_run_state,
    check_source_folders,
    check_writable,
    read_run_state,
    resolve_layout,
)
from .reads import (
    FILE_CHANGED,
    PURPOSE_REBIND,
    PURPOSE_WARMUP,
    current_hash,
    declare,
    installed_protocol,
    issue,
    recorded_output,
    required_reads,
    unattested,
)
from .release import PROTOCOL
from .repository import RepositoryFacts, verify_repository
from .researcher import check_configuration
from .synchronization import CHECK_ID as RELEASE_CHECK
from .synchronization import synchronize

MODE_SELFCHECK: Final[str] = "selfcheck"


@dataclass(frozen=True, slots=True)
class CycleRequest:
    """The arguments of one Warm-up execution."""

    project: str
    mode: str
    workspace: str | None = None
    source_folders: tuple[str, ...] = ()
    stage: str | None = None
    session: str | None = None
    owner_decision: str | None = None
    protocol: str | None = None


@dataclass(frozen=True, slots=True)
class CanonReport:
    """The working-tree checks V3, G, S and D with what they found."""

    found: dict[str, Check]
    dependencies: list[dict[str, Any]]
    conformance: dict[str, Any]
    researcher: dict[str, Any]


def canon_checks(
    env: Environment,
    canon: Canon,
    *,
    work_tree: bool,
    reads_worktree: bool,
    product: str | None,
    profiles_mandatory: bool,
    bound: Canon | None,
) -> CanonReport:
    """V3, G1 to G3, S0 to S4 and D1 to D5 for the working tree."""
    manifest = env.manifest
    root = env.repository.root
    git = env.repository.git
    found: dict[str, Check] = {}

    if not reads_worktree:
        found["V3"] = checks.skipped("V3", "not applicable: the run reads from a snapshot")
    elif not work_tree:
        found["V3"] = checks.skipped("V3", "not evaluated: no git working tree (R2)")
    else:
        found["V3"] = checks.guarded("V3", lambda: check_tracked_clean(git, root, manifest))

    process = bound.process if bound is not None else canon.process
    found["G1"] = checks.guarded("G1", lambda: check_governing(canon.governing, manifest))
    found["G2"] = checks.guarded("G2", lambda: check_checkpoints(process, manifest))
    found["G3"] = checks.guarded("G3", lambda: check_stage_vocabulary(root, manifest))
    found["S0"] = checks.guarded("S0", lambda: check_skills_table(canon.process, manifest))
    for skill in manifest.skills:
        facts = canon.skills[skill.key]
        found[skill_check_id(skill)] = checks.guarded(
            skill_check_id(skill), lambda facts=facts, skill=skill: check_skill(facts, skill)
        )
    found["S4"] = checks.guarded("S4", lambda: check_methodology_directory(root, manifest))

    dependencies: list[dict[str, Any]] = []
    try:
        found["D1"], dependencies = check_dependencies(root, manifest)
    except Exception as exc:
        found["D1"] = checks.failed("D1", f"unexpected error: {type(exc).__name__}: {exc}")
    found["D2"] = checks.guarded(
        "D2", lambda: check_references(root, [canon.governing, *canon.methodology()])
    )
    found["D3"] = checks.guarded(
        "D3",
        lambda: check_profiles(canon.profiles, manifest, product, all_mandatory=profiles_mandatory),
    )

    conformance: dict[str, Any] = {"ran": False, "exit_code": None, "summary": ""}
    if not reads_worktree:
        found["D4"] = checks.skipped("D4", "not applicable: the run reads from a snapshot")
        conformance["summary"] = "the run reads from a snapshot"
    else:
        try:
            found["D4"], conformance = run_conformance(root, manifest)
        except Exception as exc:
            found["D4"] = checks.failed("D4", f"unexpected error: {type(exc).__name__}: {exc}")

    researcher: dict[str, Any] = {}
    try:
        found["D5"], researcher = check_configuration(root)
    except Exception as exc:
        found["D5"] = checks.failed("D5", f"unexpected error: {type(exc).__name__}: {exc}")

    if not reads_worktree:
        for check_id in checks.SNAPSHOT_ADVISORY:
            if check_id in found:
                found[check_id] = checks.advisory(found[check_id])
    return CanonReport(found, dependencies, conformance, researcher)


def check_release(
    env: Environment,
    request: CycleRequest,
    found: Mapping[str, Check],
    state: Mapping[str, Any] | None,
    state_problem: str | None,
    run_state: RunState,
) -> tuple[Check, dict[str, Any] | None]:
    """R7: a new investigation gets the newest approved release; a bound one keeps its own.

    An investigation is new until it is bound or has a `run-state.json`. This is the only
    place where a command contacts the network, and it does not return when it installed a
    release: the Warm-up then starts again as a program of that release.
    """
    git = env.repository.git
    if state_problem is not None or found["P3"].status != checks.PASS:
        return checks.skipped(RELEASE_CHECK, "not evaluated: no workspace (P1 to P3, B1)"), None
    bound = state is not None and state.get("binding") is not None
    if request.owner_decision is not None or run_state.present or bound:
        return checks.skipped(
            RELEASE_CHECK, "not applicable: an existing investigation keeps its version"
        ), None
    if git is None or any(found[item].status != checks.PASS for item in checks.IDENTITY_ORDER):
        return checks.skipped(
            RELEASE_CHECK, "not evaluated: the repository identity failed (R1 to R4)"
        ), None
    manifest = env.manifest
    reported = (manifest.governing.path, *manifest.methodology_paths)
    check, facts = synchronize(git, env.agent_dir, manifest, reported)
    return check, facts.to_json()


def declared_versions(env: Environment) -> tuple[VersionReport, Check]:
    """V1 and V2 for the working tree."""
    manifest = env.manifest
    try:
        versions = check_versions(env.repository.root, manifest)
    except Exception as exc:
        failure = checks.failed("V1", f"unexpected error: {type(exc).__name__}: {exc}")
        versions = VersionReport(failure, None, {})
    supported = checks.guarded("V2", lambda: check_supported(manifest, versions.declared))
    return versions, supported


def build_record(
    env: Environment,
    *,
    warmup_id: str,
    mode: str,
    session: str | None,
    facts: RepositoryFacts,
    versions: VersionReport,
    canon: Canon,
    plan: BindingPlan | None,
    found: Sequence[Check],
    canon_report: CanonReport,
    layout: Layout | None,
    source_folders: Sequence[dict[str, Any]],
    run_state: RunState,
    stage: str | None,
    product: str | None,
    depth: str | None,
    release_check: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One execution record (SPECIFICATION section 4.6): identifiers, hashes and checks only."""
    manifest = env.manifest
    binding = plan.binding if plan is not None and plan.ok else None
    if binding is not None:
        files: dict[str, Any] = {path: dict(meta) for path, meta in binding["files"].items()}
        source = str(binding["source"])
        commit: str | None = str(binding["commit"])
        bound_version: str | None = str(binding["ijos_version"])
    else:
        files = canon.bindable()
        source = SOURCE_WORKTREE
        commit = facts.head
        bound_version = None
    fingerprint, effective = fingerprint_of(manifest, product, files)
    read_canon = plan.canon if plan is not None and plan.canon is not None else canon
    by_id = {check.id: check for check in found}

    skills: dict[str, Any] = {}
    for skill in manifest.skills:
        if source == SOURCE_SNAPSHOT:
            verified = not skill_problems(read_canon.skills[skill.key], skill)
        else:
            check = by_id.get(skill_check_id(skill))
            verified = check is not None and check.status == checks.PASS
        skills[skill.key] = {
            "number": skill.number,
            "english": skill.english,
            "path": skill.path,
            "sha256": files.get(skill.path, {}).get("sha256"),
            "verified": verified,
        }
    profiles: dict[str, Any] = {}
    for spec in manifest.profiles:
        if source == SOURCE_SNAPSHOT:
            verified = spec.path in files and read_canon.profiles[spec.product].readable
        else:
            check = by_id.get("D3")
            verified = check is not None and check.status == checks.PASS
        profiles[spec.product] = {
            "path": spec.path,
            "sha256": files.get(spec.path, {}).get("sha256"),
            "present": spec.path in files,
            "effective": spec.path in effective,
            "verified": verified,
        }

    declared = versions.declared
    project: dict[str, Any] | None = None
    if layout is not None:
        project = {
            "path": str(layout.project),
            "workspace": str(layout.workspace) if layout.workspace is not None else None,
            "source_folders": list(source_folders),
            "run_state": run_state.to_json(),
        }
    return {
        "warmup_id": warmup_id,
        "timestamp": env.at,
        "mode": mode,
        "session": session,
        "agent": {"name": manifest.agent.name, "version": manifest.agent.version},
        "repository": {
            "root": str(env.repository.root),
            "id": manifest.repository.id,
            "environment": manifest.repository.environment,
            "head": facts.head,
            "root_commit": facts.root_commit,
            "registered": facts.registered,
            "release": facts.release,
        },
        "release_check": dict(release_check) if release_check is not None else None,
        "ijos_version": {
            "declared": str(declared) if declared is not None else None,
            "sources": dict(versions.sources),
            "supported": declared is not None and is_supported(manifest, declared),
            "bound": bound_version,
        },
        "methodology": {
            "source": source,
            "commit": commit,
            "fingerprint": fingerprint,
            "effective": effective,
            "files": {manifest.governing.path: canon.governing.summary(), **files},
        },
        "skills": skills,
        "profiles": profiles,
        "dependencies": canon_report.dependencies,
        "conformance": canon_report.conformance,
        "researcher": canon_report.researcher,
        "project": project,
        "output": {"product_type": product, "depth_preset": depth},
        "stage": stage,
        "checks": [check.to_json() for check in found],
        "result": checks.result_of(found),
        "failed": checks.failed_ids(found),
    }


def _binding_summary(binding: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if binding is None:
        return None
    return {key: binding.get(key) for key in ("ijos_version", "commit", "source", "bound_by")}


def _plan(
    env: Environment,
    request: CycleRequest,
    found: Mapping[str, Check],
    facts: RepositoryFacts,
    canon: Canon,
    versions: VersionReport,
    state: Mapping[str, Any] | None,
    state_problem: str | None,
    run_state: RunState,
    product: str | None,
) -> tuple[Check, BindingPlan | None]:
    """B1: decide the binding, or say which earlier check prevents the decision."""
    if state_problem is not None:
        return checks.failed("B1", state_problem), None
    if found["P3"].status != checks.PASS:
        return checks.skipped("B1", "not evaluated: no workspace (P1 to P3)"), None
    if found["P6"].status == checks.FAIL:
        return checks.skipped("B1", "not evaluated: run-state.json cannot be used (P6)"), None
    if any(found[check_id].status != checks.PASS for check_id in checks.IDENTITY_ORDER):
        return checks.skipped(
            "B1", "not evaluated: the repository identity failed (R1 to R4)"
        ), None
    existing = state.get("binding") if state is not None else None
    needs_declared = request.owner_decision is not None or (
        existing is None and (request.mode == MODE_NEW or not run_state.present)
    )
    if needs_declared and versions.declared is None:
        return checks.skipped("B1", "not evaluated: no declared version to bind to (V1)"), None
    plan = plan_binding(
        BindingRequest(
            manifest=env.manifest,
            git=env.repository.git,
            root=env.repository.root,
            canon=canon,
            declared=versions.declared,
            head=facts.head,
            run_state=run_state,
            product=product,
            at=env.at,
            existing=existing,
            new_run=request.mode == MODE_NEW,
            owner_decision=request.owner_decision,
        )
    )
    if plan.ok:
        return checks.passed("B1", plan.detail), plan
    if plan.dependent:
        return checks.skipped("B1", f"not evaluated: {plan.detail}"), plan
    return checks.failed("B1", plan.detail), plan


def run_cycle(env: Environment, request: CycleRequest) -> Outcome:
    """One Warm-up execution: every check, the evidence and the read challenge."""
    manifest = env.manifest
    repository = env.repository
    warmup_id = state_io.new_warmup_id(env.at)
    found: dict[str, Check] = {}

    repository_checks, facts = verify_repository(repository, manifest)
    found.update(repository_checks)
    found["R6"] = env.history
    canon = load_canon(repository.root, manifest)
    versions, supported = declared_versions(env)
    found["V1"] = versions.check
    found["V2"] = supported

    layout = resolve_layout(
        request.project, request.workspace, request.mode, manifest, repository.root
    )
    found.update({"P1": layout.p1, "P2": layout.p2, "P3": layout.p3})
    workspace = layout.workspace if layout.p3.status == checks.PASS else None
    state_path = workspace / manifest.workspace.state if workspace is not None else None

    state: dict[str, Any] | None = None
    state_problem: str | None = None
    if state_path is not None:
        try:
            state = state_io.load(state_path)
        except state_io.StateError as exc:
            state_problem = str(exc)

    run_state = NO_RUN_STATE
    if request.mode == MODE_RESUME and workspace is not None:
        run_state = read_run_state(workspace, manifest)
    found["P6"] = checks.guarded(
        "P6", lambda: check_run_state(request.mode, layout, run_state, manifest)
    )
    product, depth = recorded_output(state, run_state)
    found[RELEASE_CHECK], release_check = check_release(
        env, request, found, state, state_problem, run_state
    )

    binding_check, plan = _plan(
        env, request, found, facts, canon, versions, state, state_problem, run_state, product
    )
    reads_worktree = plan is None or not plan.ok or plan.source == SOURCE_WORKTREE
    canon_report = canon_checks(
        env,
        canon,
        work_tree=found["R2"].status == checks.PASS,
        reads_worktree=reads_worktree,
        product=product,
        profiles_mandatory=False,
        bound=plan.canon if plan is not None and plan.ok else None,
    )
    found.update(canon_report.found)
    if not reads_worktree:
        found["V1"] = checks.advisory(found["V1"])
        found["V2"] = checks.advisory(found["V2"])

    found["P4"] = checks.guarded("P4", lambda: check_writable(layout))
    source_folders: list[dict[str, Any]] = []
    try:
        found["P5"], source_folders = check_source_folders(
            layout.project,
            request.source_folders,
            manifest,
            project_available=layout.p1.status == checks.PASS,
        )
    except Exception as exc:
        found["P5"] = checks.failed("P5", f"unexpected error: {type(exc).__name__}: {exc}")

    blocked_elsewhere = bool(checks.failed_ids(found.values()))
    if plan is not None and plan.ok and plan.created and blocked_elsewhere:
        binding_check = checks.skipped(
            "B1", "not bound: the Warm-up is blocked by the failed checks above"
        )
    found["B1"] = binding_check

    stage = request.stage
    if stage is None and request.mode == MODE_RESUME and run_state.stage in manifest.stages:
        stage = run_state.stage
    if stage is None and state is not None and request.owner_decision is not None:
        stage = state["authorization"].get("stage")
    if stage is None:
        stage = manifest.first_stage

    ordered = checks.ordered(found, checks.WARMUP_ORDER)
    record = build_record(
        env,
        warmup_id=warmup_id,
        mode=request.mode,
        session=request.session,
        facts=facts,
        versions=versions,
        canon=canon,
        plan=plan,
        found=ordered,
        canon_report=canon_report,
        layout=layout,
        source_folders=source_folders,
        run_state=run_state,
        stage=stage,
        product=product,
        depth=depth,
        release_check=release_check,
    )
    failed = [check.to_json() for check in ordered if check.blocks]

    if failed or plan is None or plan.binding is None or workspace is None or state_path is None:
        return _cycle_blocked(env, request, record, failed, layout, state, state_problem)
    return _cycle_verified(
        env, request, record, plan, workspace, state_path, state, stage, product, depth, layout
    )


def _cycle_blocked(
    env: Environment,
    request: CycleRequest,
    record: dict[str, Any],
    failed: Sequence[Mapping[str, Any]],
    layout: Layout,
    state: dict[str, Any] | None,
    state_problem: str | None,
) -> Outcome:
    """A blocked Warm-up: evidence in the workspace if it exists, else outside the project."""
    manifest = env.manifest
    ids = ", ".join(check["id"] for check in failed) or "no binding"
    reason = f"mandatory checks failed: {ids}"
    workspace = layout.workspace if layout.p3.status == checks.PASS else None
    stored: Path | None = None
    saved_state: dict[str, Any] | None = None
    state_path: Path | None = None
    if workspace is not None and workspace.is_dir() and state_problem is None:
        state_path = workspace / manifest.workspace.state
        candidate = state if state is not None else state_io.new_state(layout.project, workspace)
        candidate["project"] = str(layout.project)
        candidate["workspace"] = str(workspace)
        candidate["warmups"].append(record)
        candidate["authorization"] = {
            **state_io.new_authorization(),
            "status": BLOCKED,
            "warmup_id": record["warmup_id"],
            "session": request.session,
            "stage": record["stage"],
            "reason": reason,
        }
        candidate["attested"] = {}
        candidate["pending"] = None
        state_io.add_event(
            candidate,
            env.at,
            "WARMUP_BLOCKED",
            {"warmup_id": record["warmup_id"], "failed": [check["id"] for check in failed]},
        )
        try:
            state_io.save(state_path, candidate)
            write_report(env, candidate, BLOCKED, [f"Blocked: {reason}"])
        except OSError:
            state_path = None
        else:
            saved_state = candidate
            stored = state_path
    if stored is None:
        stored = state_io.save_blocked_record(record)

    remediation = report.remediation_lines(failed)
    if state_problem is not None and layout.workspace is not None:
        remediation.append(
            f"- Owner action: restore or remove {layout.workspace / manifest.workspace.state}."
        )
    body = [*report.report_lines(record), f"Record: {stored}"]
    return blocked(
        reason,
        remediation,
        body=body,
        state=saved_state,
        state_path=state_path,
        workspace=workspace,
        record=record,
    )


def _cycle_verified(
    env: Environment,
    request: CycleRequest,
    record: dict[str, Any],
    plan: BindingPlan,
    workspace: Path,
    state_path: Path,
    state: dict[str, Any] | None,
    stage: str,
    product: str | None,
    depth: str | None,
    layout: Layout,
) -> Outcome:
    """A verified Warm-up: new cycle, binding, evidence and the read challenge."""
    manifest = env.manifest
    binding = plan.binding
    assert binding is not None
    purpose = PURPOSE_REBIND if request.owner_decision is not None else PURPOSE_WARMUP
    previous = state.get("binding") if state is not None else None
    if state is None:
        state = state_io.new_state(layout.project, workspace)
    protocol = installed_protocol(env, request.protocol)
    if request.owner_decision is not None and not unattested(
        env, {**state, "binding": binding}, [PROTOCOL]
    ):
        # `rebind` runs in the session of the cycle before it, which follows this protocol.
        protocol = current_hash(env, binding, PROTOCOL)
    state["binding"] = binding
    state["attested"] = {}
    state["authorization"] = {
        **state_io.new_authorization(),
        "status": PENDING,
        "warmup_id": record["warmup_id"],
        "session": request.session,
        "stage": stage,
        "protocol": protocol,
    }
    try:
        items = issue(
            env, binding, unattested(env, state, required_reads(manifest, stage, product))
        )
    except attestation.FileChangedError:
        return blocked(
            FILE_CHANGED,
            [rerun(env, workspace if workspace.is_dir() else None)],
            body=report.report_lines(record),
            workspace=workspace,
            record=record,
        )
    workspace.mkdir(exist_ok=True)
    state["project"] = str(layout.project)
    state["workspace"] = str(workspace)
    state["warmups"].append(record)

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
    if request.owner_decision is not None:
        state_io.add_event(
            state,
            env.at,
            "REBOUND",
            {
                "owner_decision": request.owner_decision,
                "old": _binding_summary(previous),
                "new": _binding_summary(binding),
            },
        )
    state_io.add_event(
        state,
        env.at,
        "WARMUP_VERIFIED",
        {"warmup_id": record["warmup_id"], "mode": request.mode, "stage": stage},
    )
    if product is not None:
        declare(env, state, product, depth, "run-state")

    state["pending"] = {"purpose": purpose, "stage": stage, "issued_at": env.at, "items": items}
    state_io.save(state_path, state)
    message = ["Warm-up verified. The run is authorized only after the read attestation below."]
    write_report(env, state, PENDING, message)
    return pending_outcome(env, state, state_path, message)


def selfcheck(env: Environment) -> Outcome:
    """Repository, version, Skills and dependencies only (R, V, G, S and D)."""
    found, facts = verify_repository(env.repository, env.manifest)
    found["R6"] = env.history
    canon = load_canon(env.repository.root, env.manifest)
    versions, supported = declared_versions(env)
    found["V1"] = versions.check
    found["V2"] = supported
    canon_report = canon_checks(
        env,
        canon,
        work_tree=found["R2"].status == checks.PASS,
        reads_worktree=True,
        product=None,
        profiles_mandatory=True,
        bound=None,
    )
    found.update(canon_report.found)
    ordered = checks.ordered(found, checks.SELFCHECK_ORDER)
    record = build_record(
        env,
        warmup_id=state_io.new_warmup_id(env.at),
        mode=MODE_SELFCHECK,
        session=None,
        facts=facts,
        versions=versions,
        canon=canon,
        plan=None,
        found=ordered,
        canon_report=canon_report,
        layout=None,
        source_folders=[],
        run_state=NO_RUN_STATE,
        stage=None,
        product=None,
        depth=None,
    )
    body = report.report_lines(record)
    failed = [check.to_json() for check in ordered if check.blocks]
    if failed:
        reason = f"mandatory checks failed: {', '.join(check['id'] for check in failed)}"
        return blocked(reason, report.remediation_lines(failed), body=body, record=record)
    message = (
        "Repository, version, Skills and dependencies are verified. No investigation was started."
    )
    text = compose(VERIFIED, [message], body, [])
    return Outcome(VERIFIED, EXIT_OK, text, make_payload(VERIFIED, EXIT_OK, message, record=record))

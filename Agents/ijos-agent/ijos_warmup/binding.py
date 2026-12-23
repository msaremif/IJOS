"""Version binding (B1): a run is bound to a version, a commit and per-file hashes.

Implements the table in SPECIFICATION section 5. The controller never changes a
binding by itself: when the working tree no longer matches a binding, the run continues
from a verified snapshot of its bound commit, and only `rebind` with an ACTIVE owner
decision binds a run to another version.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

from .gitio import Git, ProcessError, is_commit_id
from .manifest import UNCERTAIN, LegacyVersion, Manifest, profile_read_required
from .methodology import (
    Canon,
    SnapshotError,
    Version,
    checkpoint_problems,
    effective_paths,
    export_snapshot,
    facts_from_bytes,
    parse_version,
    profile_problems,
    skill_problems,
    snapshot_canon,
)
from .project import RunState

SOURCE_WORKTREE: Final[str] = "worktree"
SOURCE_SNAPSHOT: Final[str] = "snapshot"

BOUND_NEW_RUN: Final[str] = "new-run"
BOUND_FIRST: Final[str] = "resume-first-binding"
BOUND_LEGACY: Final[str] = "legacy-version"
BOUND_DECISION: Final[str] = "owner-decision"

# Docs/ijos-process.md section 4c: a run-state.json without ijos_version belongs to
# this version line. The manifest names the commit for it under `legacy_versions`.
ABSENT_VERSION_LINE: Final[str] = "0.4"
LINE_SUFFIX: Final[str] = ".x"
NO_EARLIER_VERSION: Final[str] = (
    "earlier versions are read only from a linked repository that holds them "
    "(install.py history PATH)"
)
NOT_MIGRATED: Final[str] = (
    "the run is not migrated; switching versions needs an owner decision (rebind)"
)


@dataclass(frozen=True, slots=True)
class BindingRequest:
    """Everything the binding decision depends on."""

    manifest: Manifest
    git: Git | None
    root: Path
    canon: Canon
    declared: Version | None
    head: str | None
    run_state: RunState
    product: str | None
    at: str
    existing: Mapping[str, Any] | None = None
    new_run: bool = False
    owner_decision: str | None = None
    keep_snapshot: bool = False
    write: bool = True


@dataclass(frozen=True, slots=True)
class BindingPlan:
    """The outcome of the binding decision."""

    ok: bool
    detail: str
    binding: dict[str, Any] | None = None
    created: bool = False
    drifted: bool = False
    changed: tuple[str, ...] = ()
    snapshot: dict[str, str] = field(default_factory=dict)
    canon: Canon | None = None
    dependent: bool = False

    @property
    def source(self) -> str:
        if self.binding is None:
            return SOURCE_WORKTREE
        return str(self.binding["source"])


def _refuse(detail: str, *, dependent: bool = False) -> BindingPlan:
    """No binding. `dependent` marks a refusal that only follows from another failed check."""
    return BindingPlan(ok=False, detail=detail, dependent=dependent)


def _parts(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def legacy_for(manifest: Manifest, version: Version) -> LegacyVersion | None:
    """The most specific legacy entry that covers `version`, or `None`."""
    actual = (version.major, version.minor, version.patch)
    best: LegacyVersion | None = None
    for legacy in manifest.legacy_versions:
        parts = _parts(legacy.version)
        covers = parts == actual[: len(parts)]
        if covers and (best is None or len(parts) > len(_parts(best.version))):
            best = legacy
    return best


def legacy_for_absent(manifest: Manifest) -> LegacyVersion | None:
    """The legacy entry for a run whose `run-state.json` records no version."""
    for legacy in manifest.legacy_versions:
        if legacy.version == ABSENT_VERSION_LINE:
            return legacy
    return None


def is_version_line(text: str) -> bool:
    """True for a binding recorded as a version line, such as `0.4.x`."""
    return text.endswith(LINE_SUFFIX)


def _legacy_of_binding(manifest: Manifest, bound: str) -> LegacyVersion | None:
    if is_version_line(bound):
        line = bound.removesuffix(LINE_SUFFIX)
        return next((item for item in manifest.legacy_versions if item.version == line), None)
    version = parse_version(bound)
    return legacy_for(manifest, version) if version is not None else None


def run_state_problem(
    binding: Mapping[str, Any], run_state: RunState, manifest: Manifest
) -> str | None:
    """Why `run-state.json` disagrees with the binding, or `None`."""
    if not run_state.present:
        return None
    if not run_state.valid:
        return run_state.error or "run-state.json cannot be used"
    bound = str(binding["ijos_version"])
    recorded = run_state.ijos_version
    absent_line = legacy_for_absent(manifest)
    bound_legacy = _legacy_of_binding(manifest, bound)
    if recorded is None:
        if absent_line is not None and bound_legacy == absent_line:
            return None
        return (
            f"run-state.json records no ijos_version, which means {ABSENT_VERSION_LINE}.x "
            f"(Docs/ijos-process.md section 4c), but the run is bound to IJOS {bound}; "
            f'record ijos_version "{bound}" in run-state.json'
        )
    version = parse_version(recorded)
    if version is None:
        return "run-state.json records an ijos_version that is not a version"
    if is_version_line(bound):
        agrees = bound_legacy is not None and legacy_for(manifest, version) == bound_legacy
    else:
        agrees = version == parse_version(bound)
    if agrees:
        return None
    return f"run-state.json records IJOS {version}, but the run is bound to IJOS {bound}; {NOT_MIGRATED}"


def _supported_products(manifest: Manifest, files: Mapping[str, Any]) -> list[str]:
    """The products whose profile, where they have one, the bound version holds."""
    return [
        name
        for name in manifest.products
        if name != UNCERTAIN
        and all(spec.path in files for spec in manifest.profiles if spec.product == name)
    ]


def _profile_gap(manifest: Manifest, product: str | None, files: Mapping[str, Any]) -> str | None:
    for spec in manifest.profiles:
        if profile_read_required(product, spec.product) and spec.path not in files:
            supported = " or ".join(_supported_products(manifest, files))
            return (
                f"product {product} needs {spec.path}, which the bound version does not hold; "
                f"under this binding the run can continue only as {supported}"
            )
    return None


def _short(commit: str) -> str:
    return commit[:7]


def _new_binding(
    version: str,
    commit: str,
    source: str,
    bound_by: str,
    request: BindingRequest,
    files: Mapping[str, Any],
) -> dict[str, Any]:
    return {
        "ijos_version": version,
        "commit": commit,
        "source": source,
        "bound_by": bound_by,
        "owner_decision": request.owner_decision,
        "bound_at": request.at,
        "files": {path: dict(meta) for path, meta in files.items()},
        "newer_local_version": None,
    }


def _bind_to_head(request: BindingRequest, bound_by: str) -> BindingPlan:
    """Bind to the declared version at `HEAD`, with the working-tree hashes.

    The caller requires V3 and D4, so the working tree equals `HEAD` for these files.
    """
    manifest = request.manifest
    if request.declared is None or request.head is None:
        return _refuse("the declared IJOS version or HEAD cannot be read (V1, R3)", dependent=True)
    files = request.canon.bindable()
    required = [manifest.process.path, *(spec.path for spec in manifest.skills)]
    missing = [path for path in required if path not in files]
    if missing:
        return _refuse(
            f"cannot bind: {', '.join(missing)} missing or unreadable (G2, S1 to S3)",
            dependent=True,
        )
    gap = _profile_gap(manifest, request.product, files)
    if gap is not None:
        return _refuse(gap)
    binding = _new_binding(
        str(request.declared), request.head, SOURCE_WORKTREE, bound_by, request, files
    )
    detail = f"bound to IJOS {request.declared} at {_short(request.head)} ({bound_by})"
    return BindingPlan(ok=True, detail=detail, binding=binding, created=True)


def _bind_legacy(request: BindingRequest, legacy: LegacyVersion, version: str) -> BindingPlan:
    """Bind to the commit the manifest names for an earlier version."""
    manifest = request.manifest
    git = request.git
    if git is None:
        return _refuse("git is unavailable (R1)")
    if git.resolve_commit(legacy.commit) != legacy.commit:
        return _refuse(
            f"the commit named for IJOS {legacy.version} ({_short(legacy.commit)}) is missing "
            "from the repository"
        )
    files: dict[str, Any] = {}
    for path in manifest.methodology_paths:
        data = git.show(legacy.commit, path)
        if data is None:
            continue
        facts = facts_from_bytes(path, manifest.role_of(path), data)
        if not facts.readable:
            return _refuse(f"{path} at commit {_short(legacy.commit)} is not readable text")
        files[path] = facts.summary()
    required = [manifest.process.path, *(spec.path for spec in manifest.skills)]
    missing = [path for path in required if path not in files]
    if missing:
        return _refuse(f"{', '.join(missing)} do not exist at commit {_short(legacy.commit)}")
    binding = _new_binding(version, legacy.commit, SOURCE_SNAPSHOT, BOUND_LEGACY, request, files)
    return _settle(request, binding, created=True)


def _bound_problems(manifest: Manifest, canon: Canon, product: str | None) -> list[str]:
    """Identity problems of the bound files a snapshot-bound run reads."""
    problems = checkpoint_problems(canon.process, manifest)
    for spec in manifest.skills:
        problems.extend(skill_problems(canon.skills[spec.key], spec))
    for spec in manifest.profiles:
        if profile_read_required(product, spec.product):
            problems.extend(profile_problems(canon.profiles[spec.product], spec))
    return problems


def _settle(request: BindingRequest, binding: dict[str, Any], *, created: bool) -> BindingPlan:
    """Decide where a bound run reads from, and verify what it reads."""
    manifest = request.manifest
    git = request.git
    if git is None:
        return _refuse("git is unavailable (R1)")
    problem = run_state_problem(binding, request.run_state, manifest)
    if problem is not None:
        return _refuse(problem)
    commit = str(binding["commit"])
    version = str(binding["ijos_version"])
    if not is_commit_id(commit) or git.resolve_commit(commit) != commit:
        return _refuse(
            f"the bound commit {_short(commit)} (IJOS {version}) is missing from this "
            f"installation; {NO_EARLIER_VERSION}"
        )
    files: Mapping[str, Any] = binding["files"]
    gap = _profile_gap(manifest, request.product, files)
    if gap is not None:
        return _refuse(gap)

    worktree = request.canon.by_path()
    effective = effective_paths(manifest, request.product, files)
    changed = [
        path
        for path in effective
        if path not in worktree or worktree[path].sha256 != files[path]["sha256"]
    ]
    previous = str(binding["source"])
    stays = request.keep_snapshot and previous == SOURCE_SNAPSHOT and not created
    if not changed and not stays:
        binding["source"] = SOURCE_WORKTREE
        binding["newer_local_version"] = None
        detail = f"IJOS {version} at {_short(commit)}; methodology unchanged since binding"
        return BindingPlan(ok=True, detail=detail, binding=binding, created=created)

    try:
        exported = export_snapshot(git, commit, files, write=request.write)
    except SnapshotError as exc:
        return _refuse(str(exc))
    canon = snapshot_canon(manifest, commit, files, request.root) if request.write else None
    if canon is not None:
        problems = _bound_problems(manifest, canon, request.product)
        if problems:
            return _refuse("the bound methodology cannot be used: " + "; ".join(problems))
    binding["source"] = SOURCE_SNAPSHOT
    if changed or binding.get("newer_local_version") is None:
        binding["newer_local_version"] = {
            "ijos_version": str(request.declared) if request.declared is not None else None,
            "head": request.head,
        }
    detail = (
        f"IJOS {version} at {_short(commit)}; the working tree differs from the binding, "
        "so the run reads its bound methodology from a snapshot"
    )
    return BindingPlan(
        ok=True,
        detail=detail,
        binding=binding,
        created=created,
        drifted=previous == SOURCE_WORKTREE and not created,
        changed=tuple(changed),
        snapshot={path: str(target) for path, target in exported.items()},
        canon=canon,
    )


def _first_binding(request: BindingRequest) -> BindingPlan:
    """A resumed run that has no binding yet: bind by what `run-state.json` records."""
    manifest = request.manifest
    recorded = request.run_state.ijos_version
    if recorded is None:
        legacy = legacy_for_absent(manifest)
        if legacy is None:
            return _refuse(
                f"run-state.json records no ijos_version, which means {ABSENT_VERSION_LINE}.x, "
                f"and this installation does not hold that version; {NO_EARLIER_VERSION}; "
                f"{NOT_MIGRATED}"
            )
        return _bind_legacy(request, legacy, f"{ABSENT_VERSION_LINE}{LINE_SUFFIX}")
    version = parse_version(recorded)
    if version is None:
        return _refuse(
            f"run-state.json records an ijos_version that is not a version; {NOT_MIGRATED}"
        )
    if request.declared is not None and version == request.declared:
        return _bind_to_head(request, BOUND_FIRST)
    legacy = legacy_for(manifest, version)
    if legacy is not None:
        return _bind_legacy(request, legacy, str(version))
    current = str(request.declared) if request.declared is not None else "unreadable (V1)"
    return _refuse(
        f"run-state.json records IJOS {version}, which is neither the current version "
        f"({current}) nor a version this installation holds; {NO_EARLIER_VERSION}; "
        f"{NOT_MIGRATED}",
        dependent=request.declared is None,
    )


def _well_formed(binding: Mapping[str, Any]) -> bool:
    files = binding.get("files")
    return (
        isinstance(binding.get("ijos_version"), str)
        and isinstance(binding.get("commit"), str)
        and binding.get("source") in (SOURCE_WORKTREE, SOURCE_SNAPSHOT)
        and isinstance(files, dict)
        and all(
            isinstance(meta, dict) and isinstance(meta.get("sha256"), str)
            for meta in files.values()
        )
    )


def plan_binding(request: BindingRequest) -> BindingPlan:
    """Apply SPECIFICATION section 5 and return the binding the run continues under."""
    if request.git is None or request.head is None:
        return _refuse("the repository state cannot be read (R1 to R3)", dependent=True)
    try:
        if request.owner_decision is not None:
            return _bind_to_head(request, BOUND_DECISION)
        if request.existing is not None:
            if not _well_formed(request.existing):
                return _refuse("the recorded binding is incomplete")
            return _settle(request, copy.deepcopy(dict(request.existing)), created=False)
        if request.new_run or not request.run_state.present:
            return _bind_to_head(request, BOUND_NEW_RUN)
        if not request.run_state.valid:
            return _refuse(request.run_state.error or "run-state.json cannot be used")
        return _first_binding(request)
    except ProcessError as exc:
        return _refuse(str(exc))

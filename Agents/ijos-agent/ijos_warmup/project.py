"""Project, workspace, source folders and run state (P checks).

The controller receives paths and vocabulary only. It never walks beyond the immediate
children of the project, and it records an entry count for a source folder, never a
file name (SPECIFICATION sections 4.2 and 8).
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from . import checks
from .checks import Check
from .manifest import Manifest, WorkspaceSpec
from .repository import is_inside, same_path

MODE_NEW: Final[str] = "new"
MODE_RESUME: Final[str] = "resume"
MODES: Final[tuple[str, str]] = (MODE_NEW, MODE_RESUME)


@dataclass(frozen=True, slots=True)
class RunState:
    """What `run-state.json` records, as far as the Warm-up reads it."""

    present: bool
    valid: bool
    error: str | None = None
    ijos_version: str | None = None
    stage: str | None = None
    product_type: str | None = None
    depth_preset: str | None = None

    def to_json(self) -> dict[str, Any]:
        return {"present": self.present, "ijos_version": self.ijos_version, "stage": self.stage}


NO_RUN_STATE: Final[RunState] = RunState(present=False, valid=True)


@dataclass(frozen=True, slots=True)
class Layout:
    """The project and workspace the arguments name, with the P1 to P3 checks."""

    project: Path
    workspace: Path | None
    workspace_exists: bool
    p1: Check
    p2: Check
    p3: Check


def absolute(value: str, base: Path | None = None) -> Path:
    """An absolute, resolved path for an argument; relative values use `base`."""
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = (base if base is not None else Path.cwd()) / path
    return path.resolve()


def holds_run(directory: Path, spec: WorkspaceSpec) -> bool:
    """True when the directory holds `run-state.json` or the Warm-up state file."""
    return (directory / spec.run_state).is_file() or (directory / spec.state).is_file()


def _readable_directory(path: Path) -> bool:
    return os.access(path, os.R_OK | os.X_OK)


def check_project(path: Path) -> Check:
    """P1: the project path exists, is a directory and is readable."""
    if not path.exists():
        return checks.failed("P1", f"{path} does not exist")
    if not path.is_dir():
        return checks.failed("P1", f"{path} is not a directory")
    if not _readable_directory(path):
        return checks.failed("P1", f"{path} is not readable")
    return checks.passed("P1", str(path))


def check_outside_repository(project: Path, root: Path) -> Check:
    """P2: the project is outside the repository. No investigation lives inside it."""
    if same_path(project, root):
        return checks.failed("P2", "the project path is the IJOS repository itself")
    if is_inside(root, project):
        return checks.failed("P2", "the project path contains the IJOS repository")
    if is_inside(project, root):
        return checks.failed("P2", "the project path lies inside the IJOS repository")
    return checks.passed("P2", "")


def _candidates(project: Path, spec: WorkspaceSpec) -> list[Path]:
    """Immediate subdirectories of the project that hold a run."""
    found = [
        entry
        for entry in project.iterdir()
        if not entry.name.startswith(".") and entry.is_dir() and holds_run(entry, spec)
    ]
    return sorted(found, key=lambda entry: entry.name)


def _new_workspace(project: Path, workspace: Path, spec: WorkspaceSpec) -> Check:
    if not same_path(workspace.parent, project):
        return checks.failed("P3", "a new workspace must sit directly inside the project")
    if re.fullmatch(spec.name_pattern, workspace.name) is None:
        return checks.failed(
            "P3", f"a new workspace must be named IJOS-<slug>; '{workspace.name}' is not"
        )
    if workspace.exists() and not workspace.is_dir():
        return checks.failed("P3", f"{workspace.name} exists and is not a directory")
    if workspace.is_dir() and holds_run(workspace, spec):
        return checks.failed(
            "P3", f"{workspace.name} already holds a run; resume it with --mode resume"
        )
    state = "exists, holds no run" if workspace.is_dir() else "will be created"
    return checks.passed("P3", f"{workspace.name} ({state})")


def _resumed_workspace(project: Path, workspace: Path, spec: WorkspaceSpec) -> Check:
    if not workspace.is_dir():
        return checks.failed("P3", f"the workspace {workspace} does not exist")
    if not is_inside(workspace, project):
        return checks.failed("P3", "the workspace is not inside the project")
    if not holds_run(workspace, spec):
        return checks.failed(
            "P3",
            f"{workspace.name} holds neither {spec.run_state} nor {spec.state}: "
            "there is no run to resume",
        )
    return checks.passed("P3", f"{workspace.name} (existing run)")


def resolve_layout(
    project_argument: str,
    workspace_argument: str | None,
    mode: str,
    manifest: Manifest,
    root: Path,
) -> Layout:
    """Apply SPECIFICATION section 4.2 to the arguments and run P1, P2 and P3."""
    spec = manifest.workspace
    given = absolute(project_argument)
    p1 = checks.guarded("P1", lambda: check_project(given))
    if p1.status != checks.PASS:
        p2 = checks.guarded("P2", lambda: check_outside_repository(given, root))
        p3 = checks.skipped("P3", "not evaluated: the project path is unavailable (P1)")
        return Layout(given, None, False, p1, p2, p3)

    given_is_workspace = holds_run(given, spec)
    project = given.parent if given_is_workspace else given
    p2 = checks.guarded("P2", lambda: check_outside_repository(project, root))

    workspace: Path | None = None
    problem: str | None = None
    if workspace_argument:
        workspace = absolute(workspace_argument, project)
    elif given_is_workspace:
        workspace = given
    elif mode == MODE_RESUME:
        try:
            candidates = _candidates(project, spec)
        except OSError as exc:
            return Layout(
                project,
                None,
                False,
                p1,
                p2,
                checks.failed("P3", f"the project cannot be listed: {exc.strerror}"),
            )
        if len(candidates) == 1:
            workspace = candidates[0]
        elif not candidates:
            problem = (
                f"no immediate subdirectory of the project holds {spec.run_state} or "
                f"{spec.state}: there is no run to resume"
            )
        else:
            names = ", ".join(entry.name for entry in candidates)
            problem = f"several workspaces hold a run ({names}); name one with --workspace"
    else:
        problem = "a new run needs --workspace IJOS-<slug>"

    if workspace is None:
        return Layout(project, None, False, p1, p2, checks.failed("P3", problem or "no workspace"))
    chosen = workspace
    if mode == MODE_NEW:
        p3 = checks.guarded("P3", lambda: _new_workspace(project, chosen, spec))
    else:
        p3 = checks.guarded("P3", lambda: _resumed_workspace(project, chosen, spec))
    return Layout(project, chosen, chosen.is_dir(), p1, p2, p3)


def check_writable(layout: Layout) -> Check:
    """P4: the workspace, or the project that will hold it, is writable."""
    if layout.workspace is None or layout.p3.status != checks.PASS:
        return checks.skipped("P4", "not evaluated: no workspace (P3)")
    target = layout.workspace if layout.workspace.is_dir() else layout.project
    if not os.access(target, os.W_OK | os.X_OK):
        return checks.failed("P4", f"{target} is not writable")
    return checks.passed("P4", str(target))


def _entry_count(directory: Path) -> int:
    """Number of directory entries whose name does not start with a dot."""
    return sum(1 for entry in directory.iterdir() if not entry.name.startswith("."))


def check_source_folders(
    project: Path, required: Sequence[str], manifest: Manifest, *, project_available: bool
) -> tuple[Check, list[dict[str, Any]]]:
    """P5: required source folders exist and are readable; conventional ones are listed."""
    if not project_available:
        return checks.skipped("P5", "not evaluated: the project path is unavailable (P1)"), []
    listing: list[dict[str, Any]] = []
    seen: list[Path] = []
    problems: list[str] = []
    for value in required:
        folder = absolute(value, project)
        if any(same_path(folder, other) for other in seen):
            continue
        seen.append(folder)
        present = folder.is_dir() and _readable_directory(folder)
        entries = _entry_count(folder) if present else 0
        listing.append(
            {"path": str(folder), "required": True, "present": present, "entries": entries}
        )
        if not present:
            problems.append(f"required source folder {folder} is missing or unreadable")

    conventional = {name.casefold() for name in manifest.source_folder_names}
    for entry in sorted(project.iterdir(), key=lambda item: item.name):
        if entry.name.casefold() not in conventional or not entry.is_dir():
            continue
        folder = entry.resolve()
        if any(same_path(folder, other) for other in seen):
            continue
        seen.append(folder)
        present = _readable_directory(folder)
        entries = _entry_count(folder) if present else 0
        listing.append(
            {"path": str(folder), "required": False, "present": present, "entries": entries}
        )
    found = sum(1 for item in listing if item["present"])
    return checks.decide("P5", problems, f"{found} source folders present"), listing


def read_run_state(workspace: Path, manifest: Manifest) -> RunState:
    """Read `run-state.json` of a workspace; problems are recorded, not raised."""
    path = workspace / manifest.workspace.run_state
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return NO_RUN_STATE
    except (OSError, UnicodeDecodeError):
        return RunState(present=True, valid=False, error="run-state.json cannot be read")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return RunState(
            present=True, valid=False, error=f"run-state.json is not valid JSON ({exc.msg})"
        )
    if not isinstance(data, dict):
        return RunState(present=True, valid=False, error="run-state.json is not a JSON object")

    problems: list[str] = []
    version = data.get("ijos_version")
    if isinstance(version, (int, float)) and not isinstance(version, bool):
        version = str(version)
    if version is not None and not isinstance(version, str):
        problems.append("ijos_version is not a string")
        version = None
    stage = data.get("stage")
    if stage is not None and not isinstance(stage, str):
        problems.append("stage is not a string")
        stage = None
    product = data.get("product_type")
    if product is not None and product not in manifest.products:
        retired = manifest.retired(product)
        problems.append(
            f"product_type: {retired.problem}"
            if retired is not None
            else "product_type is not in the product vocabulary"
        )
        product = None
    depth = data.get("depth_preset")
    if depth is not None and depth not in manifest.depth_presets:
        problems.append("depth_preset is not in the depth vocabulary")
        depth = None
    return RunState(
        present=True,
        valid=not problems,
        error="; ".join(problems) if problems else None,
        ijos_version=version.strip() or None if isinstance(version, str) else None,
        stage=stage,
        product_type=product,
        depth_preset=depth,
    )


def check_run_state(mode: str, layout: Layout, run_state: RunState, manifest: Manifest) -> Check:
    """P6: on resume, `run-state.json` parses and its version and stage are read."""
    if mode != MODE_RESUME:
        return checks.skipped("P6", "not applicable: new run")
    if layout.workspace is None or layout.p3.status != checks.PASS:
        return checks.skipped("P6", "not evaluated: no workspace (P3)")
    if not run_state.present:
        return checks.passed("P6", "no run-state.json yet; the Warm-up state file is present")
    if not run_state.valid:
        return checks.failed("P6", run_state.error or "run-state.json cannot be used")
    version = run_state.ijos_version or "not recorded"
    stage = run_state.stage or "not recorded"
    note = "" if stage in manifest.stages or run_state.stage is None else " (not in the vocabulary)"
    return checks.passed("P6", f"ijos_version {version}; stage {stage}{note}")

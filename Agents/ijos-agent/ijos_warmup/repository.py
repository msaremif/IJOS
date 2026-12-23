"""Locating the canonical repository, its identity and its registration (R checks).

The repository is resolved from the launcher's real path and from nothing else: no
directory is searched and no other copy is read. A copy at another path fails the
registration check until its own installer registers it, because registration names one
real path (SPECIFICATION section 3).
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Final

from . import checks
from .checks import Check
from .gitio import Git, ProcessError, find_git
from .manifest import MANIFEST_NAME, Manifest
from .release import installed_release

EXPECTED_ID: Final[str] = "ijos"
EXPECTED_ENVIRONMENT: Final[str] = "cross-platform"
PACKAGE_DIRECTORY: Final[str] = "ijos_warmup"
LAUNCHER_RELATIVE: Final[tuple[str, str]] = ("skill", "ijos.py")
REGISTRATION_RELATIVE: Final[tuple[str, str]] = ("local", "registration.json")
REGISTRATION_SCHEMA: Final[int] = 1
# The agent directory sits two levels below the repository root: Agents/<agent>/.
ROOT_DEPTH: Final[int] = 2


@dataclass(frozen=True, slots=True)
class Repository:
    """The repository this agent belongs to, as derived from the agent directory."""

    agent_dir: Path
    root: Path
    git: Git | None

    @property
    def launcher(self) -> Path:
        return self.agent_dir.joinpath(*LAUNCHER_RELATIVE)

    @property
    def registration_path(self) -> Path:
        return self.agent_dir.joinpath(*REGISTRATION_RELATIVE)


@dataclass(frozen=True, slots=True)
class RepositoryFacts:
    """What the identity checks established."""

    head: str | None
    root_commit: str | None
    registered: bool
    release: str | None = None


def locate(agent_dir: Path) -> Repository:
    """Derive the repository from the agent directory. Nothing is searched."""
    agent = agent_dir.resolve()
    parents = agent.parents
    root = parents[ROOT_DEPTH - 1] if len(parents) >= ROOT_DEPTH else agent
    executable = find_git()
    return Repository(agent, root, Git(executable, root) if executable is not None else None)


def same_path(first: Path, second: Path) -> bool:
    """True when two paths name the same existing location."""
    if first == second:
        return True
    try:
        return first.samefile(second)
    except OSError:
        return False


def is_inside(path: Path, parent: Path) -> bool:
    """True when `path` lies strictly inside `parent`.

    Each ancestor is compared as a location, so letter case and Unicode normalization
    of the given path cannot hide that it lies inside `parent`.
    """
    return any(same_path(ancestor, parent) for ancestor in path.parents)


def check_located(repository: Repository) -> Check:
    """R1: the repository is located from the launcher's real path; git is available."""
    problems: list[str] = []
    agent = repository.agent_dir
    if not (agent / PACKAGE_DIRECTORY).is_dir() or not (agent / MANIFEST_NAME).is_file():
        problems.append("the launcher does not sit in an agent directory")
    if not repository.launcher.is_file():
        problems.append("the launcher is not at skill/ijos.py of the agent directory")
    if repository.root == agent or not repository.root.is_dir():
        problems.append("no repository root above the agent directory")
    if repository.git is None:
        problems.append("git is not installed or not on PATH")
    return checks.decide("R1", problems, str(repository.root))


def check_work_tree(repository: Repository) -> Check:
    """R2: the root is a git working tree whose top level is the root itself."""
    git = repository.git
    if git is None:
        return checks.skipped("R2", "not evaluated: git is unavailable (R1)")
    if not repository.root.is_dir():
        return checks.skipped("R2", "not evaluated: no repository root (R1)")
    try:
        top = git.toplevel()
    except ProcessError as exc:
        return checks.failed("R2", str(exc))
    if top is None:
        return checks.failed("R2", f"{repository.root} is not a git working tree")
    if not same_path(top.resolve(), repository.root):
        return checks.failed(
            "R2", f"the git top level is {top}, not the repository root {repository.root}"
        )
    return checks.passed("R2", "top level equals the root")


def check_identity(
    repository: Repository, manifest: Manifest, *, work_tree: bool
) -> tuple[Check, str | None, str | None]:
    """R3: the manifest id and environment, and the repository's root commit, match.

    Returns the check, `HEAD` and the root commit.
    """
    spec = manifest.repository
    problems: list[str] = []
    if spec.id != EXPECTED_ID:
        problems.append(f"manifest id is '{spec.id}', not '{EXPECTED_ID}'")
    if spec.environment != EXPECTED_ENVIRONMENT:
        problems.append(
            f"manifest environment is '{spec.environment}', not '{EXPECTED_ENVIRONMENT}'"
        )
    git = repository.git
    if git is None or not work_tree:
        if problems:
            return checks.failed("R3", "; ".join(problems)), None, None
        return (
            checks.skipped("R3", "root commit not evaluated: no git working tree (R1, R2)"),
            None,
            None,
        )
    try:
        head = git.head()
        roots = git.root_commits()
    except ProcessError as exc:
        return checks.failed("R3", str(exc)), None, None
    root_commit = roots[0] if len(roots) == 1 else None
    if head is None:
        problems.append("the repository has no HEAD commit")
    elif not roots:
        problems.append("the repository's root commit cannot be read")
    elif len(roots) > 1:
        problems.append(f"the repository has {len(roots)} root commits; exactly one is expected")
    elif root_commit != spec.root_commit and git.is_shallow():
        problems.append("this is a shallow clone, which lacks the history IJOS verifies")
    elif root_commit != spec.root_commit:
        problems.append(
            f"root commit {roots[0][:12]} is not the canonical root commit {spec.root_commit[:12]}"
        )
    detail = f"{spec.id} ({spec.environment}), root commit {spec.root_commit[:12]}"
    return checks.decide("R3", problems, detail), head, root_commit


def read_registration(repository: Repository) -> tuple[dict[str, Any] | None, str]:
    """The registration object, or `None` and the reason it cannot be used."""
    path = repository.registration_path
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, "this installation is not registered (no local/registration.json)"
    except (OSError, UnicodeDecodeError):
        return None, "local/registration.json cannot be read"
    except json.JSONDecodeError:
        return None, "local/registration.json is not valid JSON"
    if not isinstance(data, dict):
        return None, "local/registration.json is not a JSON object"
    return data, ""


def check_registration(repository: Repository, manifest: Manifest) -> Check:
    """R4: `local/registration.json` names the real path of this repository root."""
    data, reason = read_registration(repository)
    if data is None:
        return checks.failed("R4", reason)
    problems: list[str] = []
    if data.get("schema_version") != REGISTRATION_SCHEMA:
        problems.append("the registration has an unknown schema version")
    if data.get("repository_id") != manifest.repository.id:
        problems.append("the registration is for another repository id")
    canonical = data.get("canonical_root")
    if not isinstance(canonical, str) or not canonical:
        problems.append("the registration names no canonical root")
    elif not same_path(Path(canonical), repository.root):
        problems.append(
            f"the registration names {canonical}, not this checkout at {repository.root}: "
            "the installation was copied or moved"
        )
    return checks.decide("R4", problems, "registered as the installation")


def check_required_paths(repository: Repository, manifest: Manifest) -> Check:
    """R5: the required repository paths exist and are readable."""
    problems: list[str] = []
    for relative in manifest.repository.required_paths:
        path = repository.root / relative
        if not path.exists():
            problems.append(f"{relative} is missing")
        elif not os.access(path, os.R_OK | (os.X_OK if path.is_dir() else 0)):
            problems.append(f"{relative} is not readable")
    count = len(manifest.repository.required_paths)
    return checks.decide("R5", problems, f"{count} paths present")


def verify_identity(
    repository: Repository, manifest: Manifest
) -> tuple[dict[str, Check], RepositoryFacts]:
    """Run R1 to R4 and return the checks with `HEAD` and the root commit."""
    located = checks.guarded("R1", lambda: check_located(repository))
    work_tree = checks.guarded("R2", lambda: check_work_tree(repository))
    head: str | None = None
    root_commit: str | None = None
    try:
        identity, head, root_commit = check_identity(
            repository, manifest, work_tree=work_tree.status == checks.PASS
        )
    except Exception as exc:
        identity = checks.failed("R3", f"unexpected error: {type(exc).__name__}: {exc}")
    registration = checks.guarded("R4", lambda: check_registration(repository, manifest))
    found = {"R1": located, "R2": work_tree, "R3": identity, "R4": registration}
    facts = RepositoryFacts(head, root_commit, registration.status == checks.PASS)
    return found, facts


def verify_repository(
    repository: Repository, manifest: Manifest
) -> tuple[dict[str, Check], RepositoryFacts]:
    """Run R1 to R5."""
    found, facts = verify_identity(repository, manifest)
    found["R5"] = checks.guarded("R5", lambda: check_required_paths(repository, manifest))
    if repository.git is not None and facts.head is not None:
        facts = replace(facts, release=installed_release(repository.git))
    return found, facts

"""The installed release, and moving an installation to another one.

A release is a tag `vX.Y.Z` of the canonical repository. Only `install.py update` calls
the functions that contact the remote or change the working tree, and only when the
researcher runs it: a run of IJOS never updates anything.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Final

from .gitio import Git, ProcessResult

_TAG: Final[re.Pattern[str]] = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
_VERSION: Final[re.Pattern[str]] = re.compile(r"^v?(\d+\.\d+\.\d+)$")
REMOTE: Final[str] = "origin"


class UpdateError(RuntimeError):
    """The update cannot be made; the installation is unchanged."""


@dataclass(frozen=True, slots=True)
class Position:
    """Where the working tree stands, so that an update can be undone."""

    commit: str
    branch: str | None


def tag_of(version: str) -> str:
    """The tag of a version written `0.7.0` or `v0.7.0`."""
    match = _VERSION.match(version.strip())
    if match is None:
        raise UpdateError(f"'{version}' is not a release number such as 0.7.0")
    return f"v{match.group(1)}"


def order(tag: str) -> tuple[int, ...]:
    match = _TAG.match(tag)
    return tuple(int(part) for part in match.groups()) if match is not None else ()


def installed_release(git: Git) -> str | None:
    """The release tag of the current commit, or `None`."""
    result = git.run("tag", "--points-at", "HEAD")
    tags = [line.strip() for line in result.text.splitlines() if _TAG.match(line.strip())]
    return max(tags, key=order) if result.returncode == 0 and tags else None


def releases(git: Git) -> list[str]:
    """The release tags this clone knows, oldest first."""
    result = git.run("tag", "--list", "v*")
    return sorted((t for t in map(str.strip, result.text.splitlines()) if _TAG.match(t)), key=order)


def local_changes(git: Git) -> list[str]:
    """Tracked files that differ from the current commit."""
    result = git.run("status", "--porcelain", "--untracked-files=no")
    if result.returncode != 0:
        raise UpdateError("git cannot read the state of the installation")
    return [line[3:] for line in result.text.splitlines() if line.strip()]


def _require(result: ProcessResult, action: str) -> None:
    if result.returncode != 0:
        rows = [row for row in result.error_text.splitlines() if row.strip()]
        raise UpdateError(f"{action} failed: {rows[-1].strip() if rows else 'no message from git'}")


def fetch(git: Git) -> None:
    """Fetch the release tags. An existing tag is never moved."""
    _require(git.run("fetch", "--quiet", "--tags", REMOTE), "fetching the releases")


def position(git: Git) -> Position:
    commit = git.head()
    if commit is None:
        raise UpdateError("the installation has no current commit")
    branch = git.run("symbolic-ref", "--quiet", "--short", "HEAD")
    name = branch.text.strip()
    return Position(commit, name if branch.returncode == 0 and name else None)


def verify_tag(git: Git, tag: str, root_commit: str) -> str:
    """The commit of a release that belongs to the canonical history."""
    commit = git.resolve_commit(f"refs/tags/{tag}")
    if commit is None:
        raise UpdateError(f"there is no release {tag}")
    result = git.run("rev-list", "--max-parents=0", commit)
    if result.returncode != 0 or result.text.split() != [root_commit]:
        raise UpdateError(f"{tag} does not belong to the canonical history")
    return commit


def move_to(git: Git, target: str) -> None:
    """Check out a commit without moving any branch."""
    result = git.run("-c", "advice.detachedHead=false", "checkout", "--quiet", "--detach", target)
    _require(result, "the checkout")


def restore(git: Git, previous: Position) -> None:
    """Return to where the installation stood before an update."""
    if previous.branch is None:
        move_to(git, previous.commit)
        return
    _require(git.run("checkout", "--quiet", previous.branch), "returning to the previous version")

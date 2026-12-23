"""The release check (R7): a new investigation starts from the newest approved release.

The Warm-up of a new investigation runs this check before it binds the run. It asks the
authoritative repository for its releases. A newer approved release is downloaded, verified
and installed, and the Warm-up starts again as a program of that release: no line of the
earlier release takes part in the investigation (SPECIFICATION section 7).

When the repository cannot be asked, or no newer release can be verified, the investigation
uses the installed release, and the output says so. An installation that is not an unchanged
release starts no new investigation. A run that is already bound never comes here.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

from . import checks, release, startup
from .checks import Check
from .gitio import Git, ProcessError
from .manifest import Manifest

CHECK_ID: Final[str] = "R7"
NEWEST: Final[str] = "NEWEST"
UPDATED: Final[str] = "UPDATED"
NOT_CHECKED: Final[str] = "NOT_CHECKED"
NOT_UPDATED: Final[str] = "NOT_UPDATED"
REFUSED: Final[str] = "REFUSED"

SHOWN_FILES: Final[int] = 5
INSTALL_HINT: Final[str] = "install a release with install.py update --to X.Y.Z"


@dataclass(slots=True)
class ReleaseCheck:
    """What the release check found. It is part of the Warm-up record."""

    source: str
    installed: str | None = None
    commit: str | None = None
    updated_from: str | None = None
    newest: str | None = None
    result: str = REFUSED
    notice: str = ""
    rejected: list[dict[str, str]] = field(default_factory=list)

    def to_json(self) -> dict[str, Any]:
        return {
            "result": self.result,
            "source": self.source,
            "installed": self.installed,
            "commit": self.commit,
            "newest": self.newest,
            "updated_from": self.updated_from,
            "rejected": list(self.rejected),
            "notice": self.notice,
        }


def _refused(found: ReleaseCheck, detail: str) -> tuple[Check, ReleaseCheck]:
    """The installation is not an unchanged release: no new investigation starts from it."""
    found.result = REFUSED
    return checks.failed(CHECK_ID, detail), found


def _kept(found: ReleaseCheck, result: str, detail: str) -> tuple[Check, ReleaseCheck]:
    """The installed release stays in use although a newer one exists or may exist."""
    found.result = result
    found.notice = (
        f"{detail}. This investigation uses {found.installed}, the last verified installation."
    )
    if found.updated_from is not None:
        found.notice += f" IJOS was updated to it from {found.updated_from} just now."
    return checks.warned(CHECK_ID, detail), found


def _current(found: ReleaseCheck) -> tuple[Check, ReleaseCheck]:
    """The installed release is the newest approved one."""
    found.newest = found.installed
    detail = f"{found.installed} is the newest release"
    if found.updated_from is None:
        found.result = NEWEST
    else:
        found.result = UPDATED
        found.notice = (
            f"IJOS was updated from {found.updated_from} to {found.installed} "
            "before this investigation started."
        )
        detail += f"; updated from {found.updated_from}"
    return checks.passed(CHECK_ID, detail), found


def _changed_files(files: Sequence[str]) -> str:
    listed = ", ".join(files[:SHOWN_FILES])
    more = len(files) - SHOWN_FILES
    return f"{listed} and {more} more" if more > 0 else listed


def _install(
    git: Git, agent_dir: Path, tag: str, commit: str, manifest: Manifest, lock: int
) -> None:
    """Download, verify and activate one release. The files change in the last step only."""
    repository = manifest.repository
    release.download_tag(git, tag, commit)
    release.verify_tag(git, tag, repository.root_commit)
    release.verify_source(git, tag, commit, repository.release_source)
    release.try_out(git, tag, commit)
    release.activate(git, agent_dir, tag, commit, lock)


def synchronize(
    git: Git, agent_dir: Path, manifest: Manifest, checked_elsewhere: Sequence[str]
) -> tuple[Check, ReleaseCheck]:
    """R7 for a new investigation. Does not return when a newer release was installed.

    `checked_elsewhere` are the files whose changes V3 reports; the check does not name the
    same cause twice. The caller has verified the identity of the installation.
    """
    source = manifest.repository.release_source
    found = ReleaseCheck(source, updated_from=startup.updated_from())
    try:
        found.installed = release.installed_release(git)
        found.commit = git.head()
        changed = release.local_changes(git)
    except (release.UpdateError, ProcessError) as exc:
        return _refused(found, str(exc))
    if changed:
        others = [path for path in changed if path not in checked_elsewhere]
        if not others:
            found.result = REFUSED
            return checks.skipped(CHECK_ID, "not evaluated: files were changed (V3)"), found
        return _refused(found, f"files of the installation were changed: {_changed_files(others)}")
    if found.installed is None:
        return _refused(found, f"the installation does not stand on a release; {INSTALL_HINT}")

    problem = release.source_problem(git, source)
    if problem is not None:
        return _kept(found, NOT_CHECKED, f"no release check was made: {problem}")
    try:
        known = release.published(git)
    except release.RemoteError as exc:
        return _kept(found, NOT_CHECKED, f"no release check was made: {exc}")
    if known.commits.get(found.installed) != found.commit:
        return _refused(
            found,
            f"{found.installed} of this installation is not a release on GitHub; {INSTALL_HINT}",
        )
    newer = release.newer_than(known, found.installed)
    if not newer:
        return _current(found)
    lock = startup.exclusive_descriptor()
    if lock is None:
        return _kept(found, NOT_UPDATED, f"{newer[0]} was not installed: no lock is held")
    try:
        candidates = release.approved(git, known, newer)
    except release.RemoteError as exc:
        return _kept(found, NOT_UPDATED, f"{newer[0]} was not installed: {exc}")
    found.rejected.extend(
        {"release": tag, "reason": "it is not on the main branch"}
        for tag in newer
        if tag not in candidates
    )
    if not candidates:
        return _current(found)

    found.newest = candidates[0]
    for tag in candidates:
        try:
            _install(git, agent_dir, tag, known.commits[tag], manifest, lock)
        except release.BrokenInstallationError as exc:
            return _refused(found, str(exc))
        except (release.UpdateError, ProcessError) as exc:
            found.rejected.append({"release": tag, "reason": str(exc)})
            if isinstance(exc, release.RemoteError):
                break
            continue
        origin = found.updated_from or found.installed
        return _refused(found, startup.continue_as_updated(agent_dir, origin, lock))
    reasons = "; ".join(
        item["reason"]
        if item["release"] in item["reason"]
        else f"{item['release']}: {item['reason']}"
        for item in found.rejected
    )
    return _kept(found, NOT_UPDATED, f"a newer release was not installed ({reasons})")

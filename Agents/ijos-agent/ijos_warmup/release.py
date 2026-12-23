"""The releases of IJOS: the installed one, the approved ones, and moving to one of them.

A release is a tag `vX.Y.Z` of the canonical repository. The Warm-up of a new investigation
(`synchronization.py`) and `install.py update` use this module; nothing else contacts the
remote or changes the working tree (SPECIFICATION section 7).

A release is never used before it was verified: it is downloaded into git's object store,
installed in a temporary folder with an empty home, and checks itself there. Only then do
the files of the installation change. A journal names that step while it lasts, so that an
interrupted one is undone by the next command.

This module imports only `gitio` and `startup`: it must load while an interrupted update
has left files of two releases.
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from .gitio import Git, ProcessError, ProcessResult, find_git, git_environment, run_process
from .startup import JOURNAL_RELATIVE

_NUMBER: Final[str] = r"(0|[1-9]\d*)"
_TAG: Final[re.Pattern[str]] = re.compile(rf"^v{_NUMBER}\.{_NUMBER}\.{_NUMBER}$")
_VERSION: Final[re.Pattern[str]] = re.compile(r"^v?(\d+\.\d+\.\d+)$")
_DECLARED: Final[re.Pattern[str]] = re.compile(
    r"^\*\*Version:\*\* v?(\d+\.\d+\.\d+)\b", re.MULTILINE
)
_WEB_ADDRESS: Final[re.Pattern[str]] = re.compile(
    r"^(?:https|ssh)://(?:[^@/]+@)?([^/:]+)(?::\d+)?/(.+?)(?:\.git)?/?$"
)
_SSH_ADDRESS: Final[re.Pattern[str]] = re.compile(r"^(?:[^@/]+@)([^/:]+):(?!/)(.+?)(?:\.git)?/?$")
_CREDENTIAL: Final[re.Pattern[str]] = re.compile(r"//[^/@\s]*@")
_FAILED_ROW: Final[re.Pattern[str]] = re.compile(r"^\s*(?:\[FAIL\]|[A-Z]\d )")

REMOTE: Final[str] = "origin"
MAIN: Final[str] = "refs/heads/main"
TRACKED_MAIN: Final[str] = "refs/remotes/origin/main"
PROCESS_DOCUMENT: Final[str] = "Docs/ijos-process.md"
MANIFEST: Final[str] = "Agents/ijos-agent/manifest.json"
PROTOCOL: Final[str] = "Agents/ijos-agent/skill/SKILL.md"
# What an installation needs at the same place in every release: the platforms' links and
# the installer lead there.
ENTRY_FILES: Final[tuple[str, ...]] = (
    PROTOCOL,
    "Agents/ijos-agent/skill/ijos.py",
    "install.py",
)
ASK_TIMEOUT: Final[float] = 30.0
DOWNLOAD_TIMEOUT: Final[float] = 180.0
TRIAL_TIMEOUT: Final[float] = 300.0
SHOWN_ROWS: Final[int] = 3

# What git says when it cannot ask the remote, by cause. The first match counts.
_CAUSES: Final[tuple[tuple[str, str, tuple[str, ...]], ...]] = (
    (
        "network",
        "GitHub could not be reached",
        (
            "could not resolve",
            "failed to connect",
            "couldn't connect",
            "could not connect",
            "connection refused",
            "connection reset",
            "connection closed",
            "timed out",
            "network is unreachable",
            "no route to host",
        ),
    ),
    (
        "authentication",
        "GitHub did not accept git's sign-in",
        (
            "authentication failed",
            "could not read username",
            "could not read password",
            "prompts disabled",
            "permission denied (publickey",
            "invalid username or",
            "bad credentials",
        ),
    ),
    (
        "access",
        "the IJOS repository was not found with git's GitHub account, or access was denied",
        ("not found", "error: 403", "error: 404", "access denied", "not granted"),
    ),
)
TIMED_OUT: Final[str] = "GitHub did not answer in time"


class UpdateError(RuntimeError):
    """The update cannot be made; the installation is unchanged."""


class RemoteError(UpdateError):
    """The remote could not be asked, or a download failed. `kind` names the cause."""

    def __init__(self, kind: str, detail: str) -> None:
        super().__init__(detail)
        self.kind = kind


class BrokenInstallationError(RuntimeError):
    """An update failed half-way and could not be undone."""


@dataclass(frozen=True, slots=True)
class Position:
    """Where the working tree stands, so that an update can be undone."""

    commit: str
    branch: str | None


@dataclass(frozen=True, slots=True)
class Published:
    """The release tags of the remote with their commits, and its `main` branch."""

    main: str
    commits: dict[str, str]


def tag_of(version: str) -> str:
    """The tag of a version written `0.7.0` or `v0.7.0`."""
    match = _VERSION.match(version.strip())
    if match is None:
        raise UpdateError(f"'{version}' is not a release number such as 0.7.0")
    return f"v{match.group(1)}"


def order(tag: str) -> tuple[int, ...]:
    """The numbers of a release tag, for comparison: `v0.7.10` is newer than `v0.7.9`."""
    match = _TAG.match(tag)
    return tuple(int(part) for part in match.groups()) if match is not None else ()


# --------------------------------------------------------------------------- #
# The installation
# --------------------------------------------------------------------------- #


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


def position(git: Git) -> Position:
    commit = git.head()
    if commit is None:
        raise UpdateError("the installation has no current commit")
    branch = git.run("symbolic-ref", "--quiet", "--short", "HEAD")
    name = branch.text.strip()
    return Position(commit, name if branch.returncode == 0 and name else None)


def _address(url: str) -> str:
    """One spelling for the addresses of one repository; another text stays as it is."""
    match = _WEB_ADDRESS.match(url) or _SSH_ADDRESS.match(url)
    return f"{match.group(1)}/{match.group(2)}".lower() if match is not None else url


def source_problem(git: Git, source: str) -> str | None:
    """Why the remote is not the authoritative repository, or `None` when it is."""
    result = git.run("remote", "get-url", REMOTE)
    url = result.text.strip()
    if result.returncode != 0 or not url:
        return f"the installation has no remote '{REMOTE}'; releases come only from {source}"
    if _address(url) != _address(source):
        shown = _CREDENTIAL.sub("//", url)
        return f"the remote '{REMOTE}' is {shown}; releases come only from {source}"
    return None


# --------------------------------------------------------------------------- #
# The remote
# --------------------------------------------------------------------------- #


def _message(text: str) -> str:
    """The row that names the problem: git's first error, else the last row."""
    rows = [row.strip() for row in text.splitlines() if row.strip()]
    errors = [row for row in rows if row.lower().startswith(("fatal:", "error:"))]
    chosen = (errors or rows[-1:] or ["no message from git"])[0]
    return _CREDENTIAL.sub("//", chosen).rstrip(".")


def _require(result: ProcessResult, action: str) -> None:
    if result.returncode != 0:
        raise UpdateError(f"{action} failed: {_message(result.error_text)}")


def _contact(git: Git, action: str, timeout: float, *arguments: str) -> ProcessResult:
    """Run a git command that contacts the remote. It sends git's own protocol only."""
    try:
        result = git.run(*arguments, timeout=timeout)
    except ProcessError as exc:
        raise RemoteError("timeout", f"{action} failed: {TIMED_OUT}") from exc
    if result.returncode == 0:
        return result
    said = result.error_text.lower()
    for kind, meaning, signs in _CAUSES:
        if any(sign in said for sign in signs):
            raise RemoteError(kind, f"{action} failed: {meaning}")
    raise RemoteError("other", f"{action} failed: {_message(result.error_text)}")


def fetch(git: Git) -> None:
    """Fetch the release tags. An existing tag is never moved."""
    action = "fetching the releases"
    _contact(git, action, DOWNLOAD_TIMEOUT, *_QUIET_FETCH, "--tags", REMOTE)


# No background maintenance: it would keep working in the installation after the command.
_QUIET_FETCH: Final[tuple[str, ...]] = (
    *("-c", "gc.auto=0", "-c", "maintenance.auto=false"),
    *("fetch", "--quiet"),
)


def published(git: Git) -> Published:
    """Ask the remote for its release tags and its `main` branch. Downloads nothing."""
    action = "asking for the releases"
    result = _contact(git, action, ASK_TIMEOUT, "ls-remote", REMOTE, MAIN, "refs/tags/v*")
    commits: dict[str, str] = {}
    peeled: dict[str, str] = {}
    main = ""
    for line in result.text.splitlines():
        commit, _separator, ref = line.partition("\t")
        name = ref.removeprefix("refs/tags/")
        if ref == MAIN:
            main = commit
        elif name.endswith("^{}") and _TAG.match(name.removesuffix("^{}")):
            peeled[name.removesuffix("^{}")] = commit
        elif _TAG.match(name):
            commits[name] = commit
    if not main or not commits:
        raise RemoteError("other", f"{action} failed: the repository names no release")
    return Published(main, {**commits, **peeled})


def newer_than(known: Published, installed: str) -> list[str]:
    """The published releases above the installed one, newest first."""
    newer = [tag for tag in known.commits if order(tag) > order(installed)]
    return sorted(newer, key=order, reverse=True)


def approved(git: Git, known: Published, tags: Sequence[str]) -> list[str]:
    """Those of the tags whose commit is on the remote's `main` branch.

    A tag on another branch is not an approved release. This downloads `main`.
    """
    action = "downloading the releases"
    _contact(
        git,
        action,
        DOWNLOAD_TIMEOUT,
        *(*_QUIET_FETCH, "--no-tags", REMOTE, f"+{MAIN}:{TRACKED_MAIN}"),
    )

    def on_main(commit: str) -> bool:
        return git.run("merge-base", "--is-ancestor", commit, TRACKED_MAIN).returncode == 0

    return [tag for tag in tags if on_main(known.commits[tag])]


def download_tag(git: Git, tag: str, commit: str) -> None:
    """Get the tag itself. A local tag of that name with another commit is never replaced."""
    ref = f"refs/tags/{tag}"
    present = git.resolve_commit(ref)
    if present is None:
        action = "downloading the release"
        arguments = (*_QUIET_FETCH, "--no-tags", REMOTE, f"{ref}:{ref}")
        _contact(git, action, DOWNLOAD_TIMEOUT, *arguments)
        present = git.resolve_commit(ref)
    if present != commit:
        raise UpdateError(f"the tag {tag} of this installation is not the one on GitHub")


# --------------------------------------------------------------------------- #
# Verification
# --------------------------------------------------------------------------- #


def _manifest_at(git: Git, tag: str, commit: str) -> dict[str, Any]:
    try:
        repository = json.loads((git.show(commit, MANIFEST) or b"").decode("utf-8"))["repository"]
        return dict(repository)
    except (KeyError, TypeError, ValueError) as exc:
        raise UpdateError(f"{tag} holds no readable manifest") from exc


def verify_tag(git: Git, tag: str, root_commit: str) -> str:
    """The commit of a release that belongs to the canonical history and is what it says."""
    commit = git.resolve_commit(f"refs/tags/{tag}")
    if commit is None:
        raise UpdateError(f"there is no release {tag}")
    result = git.run("rev-list", "--max-parents=0", commit)
    if result.returncode != 0 or result.text.split() != [root_commit]:
        raise UpdateError(f"{tag} does not belong to the canonical history")
    process = (git.show(commit, PROCESS_DOCUMENT) or b"").decode("utf-8", errors="replace")
    declared = _DECLARED.search(process)
    if declared is None or tag_of(declared.group(1)) != tag:
        said = f"version {declared.group(1)}" if declared is not None else "no version"
        raise UpdateError(f"{tag} declares {said}")
    missing = [path for path in ENTRY_FILES if git.show(commit, path) is None]
    if missing:
        raise UpdateError(f"{tag} lacks {', '.join(missing)}")
    return commit


def verify_source(git: Git, tag: str, commit: str, source: str) -> None:
    """A release that is installed automatically must name the same release source."""
    if _manifest_at(git, tag, commit).get("release_source") != source:
        raise UpdateError(f"{tag} names another release source")


def try_out(git: Git, tag: str, commit: str) -> None:
    """Install the release in a temporary folder with an empty home, where it checks itself.

    The program of the new release does this, so that it is judged by its own rules. The
    installation, the user's home and the researcher configuration are not involved.
    """
    with tempfile.TemporaryDirectory(prefix="ijos-release-") as scratch:
        folder = Path(scratch).resolve()
        copy, home = folder / "IJOS", folder / "home"
        home.mkdir()
        cloned = git.run("clone", "--quiet", "--shared", "--no-checkout", str(git.root), str(copy))
        _require(cloned, f"preparing the check of {tag}")
        move_to(Git(git.executable, copy), commit)
        environment = {
            key: value
            for key, value in git_environment().items()
            if key not in ("CLAUDE_CONFIG_DIR", "IJOS_CONFIG_DIR")
        }
        environment["HOME"] = str(home)
        command = [sys.executable, "-B", str(copy / "install.py"), "install"]
        command.extend(["--platform", "claude"])
        try:
            done = run_process(command, cwd=copy, timeout=TRIAL_TIMEOUT, env=environment)
        except ProcessError as exc:
            raise UpdateError(f"{tag} could not be checked: {exc}") from exc
        if done.returncode != 0:
            rows = (done.text + done.error_text).replace(str(copy), "the release").splitlines()
            shown = [row.strip() for row in rows if _FAILED_ROW.match(row)][:SHOWN_ROWS]
            reason = "; ".join(shown) or _message("\n".join(rows))
            raise UpdateError(f"{tag} failed its check: {reason}")


# --------------------------------------------------------------------------- #
# Moving the installation
# --------------------------------------------------------------------------- #


def move_to(git: Git, target: str, *, keep_open: Sequence[int] = ()) -> None:
    """Check out a commit without moving any branch."""
    arguments = ("-c", "advice.detachedHead=false", "checkout", "--quiet", "--detach", target)
    _require(git.run(*arguments, pass_fds=keep_open), "the checkout")


def restore(git: Git, previous: Position) -> None:
    """Return to where the installation stood before an update."""
    if previous.branch is None:
        move_to(git, previous.commit)
        return
    _require(git.run("checkout", "--quiet", previous.branch), "returning to the previous version")


def activate(git: Git, agent_dir: Path, tag: str, commit: str, lock: int) -> None:
    """Move the installation to a verified release, or leave it where it was.

    The caller holds the lock alone. git keeps it open as well: if this process is killed,
    no other command starts before git has ended.
    """
    journal = agent_dir.joinpath(*JOURNAL_RELATIVE)
    try:
        journal.parent.mkdir(parents=True, exist_ok=True)
        journal.write_text(json.dumps({"release": tag, "to": commit}) + "\n", encoding="utf-8")
    except OSError as exc:
        raise UpdateError(f"the installation is not writable ({exc.strerror})") from exc
    try:
        move_to(git, commit, keep_open=(lock,))
        if git.head() != commit or local_changes(git):
            raise UpdateError(f"the files are not those of {tag}")
        journal.unlink()
    except (UpdateError, ProcessError, OSError) as exc:
        problem = recover(agent_dir)
        if problem is not None:
            raise BrokenInstallationError(problem) from exc
        raise UpdateError(f"installing {tag} failed: {exc}") from exc


def _left_by_update(git: Git, path: str, target: str) -> bool:
    """True when a file is missing, or holds the new release's content or a first part of it."""
    file = git.root / path
    if file.is_symlink() or file.is_dir():
        return False
    try:
        content = file.read_bytes()
    except FileNotFoundError:
        return True
    return (git.show(target, path) or b"").startswith(content)


def _names(result: ProcessResult) -> list[str]:
    _require(result, "reading the state of the installation")
    return [name for name in result.text.split("\0") if name]


def recover(agent_dir: Path) -> str | None:
    """Undo an interrupted update: `None`, or why that is not possible.

    git moves `HEAD` last, so the files go back to `HEAD`. Only what the update itself left
    is replaced. A file with any other content stays, and the installation is refused.
    """
    root = agent_dir.parents[1]
    journal = agent_dir.joinpath(*JOURNAL_RELATIVE)
    before = "an update of IJOS was interrupted and cannot be undone: "
    executable = find_git()
    if executable is None:
        return before + "git is not installed or not on PATH"
    git = Git(executable, root)
    try:
        try:
            target = git.resolve_commit(str(json.loads(journal.read_text("utf-8"))["to"]))
        except (KeyError, TypeError, ValueError):
            target = None  # The journal itself was cut off: no file had been changed yet.
        if target is not None:
            changed = _names(git.run("diff", "--name-only", "-z", "HEAD"))
            added = _names(
                git.run(
                    "diff", "--name-only", "-z", "--no-renames", "--diff-filter=A", "HEAD", target
                )
            )
            foreign = [p for p in (*changed, *added) if not _left_by_update(git, p, target)]
            if foreign:
                return before + "these files were changed by something else: " + ", ".join(foreign)
            lock = git.run("rev-parse", "--git-path", "index.lock").text.strip()
            (root / lock).unlink(missing_ok=True)
            for path in added:
                (root / path).unlink(missing_ok=True)
            _require(git.run("reset", "--quiet", "--hard", "HEAD"), "restoring the files")
        if local_changes(git):
            return before + "files of the installation were changed"
        journal.unlink()
    except (UpdateError, ProcessError) as exc:
        return before + str(exc)
    except OSError as exc:
        return before + (exc.strerror or str(exc))
    return None

"""How a command of IJOS starts: with files of one release that cannot change under it.

An update replaces files of the installation. A command that loads its program while that
happens could run with parts of two releases. Each command therefore takes the lock of its
installation and then starts again, so that every file it loads is read under the lock.
Commands share the lock; a command that may change the installation holds it alone. The
lock belongs to the process and ends with it, also when the process is killed.

A command that finds an interrupted update undoes it before anything else.

This file must stay importable by old Python versions: the launcher comes here before it
continues with the Python that installed IJOS.
"""

from __future__ import annotations

import os
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Final

# The interpreter option that marks the second start: `exclusive:<fd>` or `shared:<fd>`.
OPTION: Final[str] = "ijos-held"
# The interpreter option of a Warm-up that installed a release and started again as it.
UPDATED_OPTION: Final[str] = "ijos-updated-from"
EXCLUSIVE: Final[str] = "exclusive"
SHARED: Final[str] = "shared"
# Written before an update changes files and removed after it (`release.activate`).
JOURNAL_RELATIVE: Final[tuple[str, str]] = ("local", "update.json")
LAUNCHER_RELATIVE: Final[tuple[str, str]] = ("skill", "ijos.py")
WAIT_SECONDS: Final[float] = 100.0
POLL_SECONDS: Final[float] = 0.05
BUSY: Final[str] = (
    "another IJOS command is still working in this installation. Run the same command again "
    "in a minute"
)


def held() -> tuple[str, int] | None:
    """The kind and the descriptor of the lock this process holds, or `None`."""
    value = sys._xoptions.get(OPTION)
    if not isinstance(value, str):
        return None
    kind, _separator, descriptor = value.partition(":")
    if kind not in (EXCLUSIVE, SHARED) or not descriptor.isdigit():
        return None
    return kind, int(descriptor)


def exclusive_descriptor() -> int | None:
    """The descriptor of the lock when this process holds it alone."""
    current = held()
    return current[1] if current is not None and current[0] == EXCLUSIVE else None


def updated_from() -> str | None:
    """The release this command replaced before it started again, or `None`."""
    value = sys._xoptions.get(UPDATED_OPTION)
    return value if isinstance(value, str) else None


def held_option(kind: str, descriptor: int) -> list[str]:
    """The interpreter options that tell a process which lock it was given."""
    return ["-B", "-X", f"{OPTION}={kind}:{descriptor}"]


def _start_again(command: Sequence[str], python: str, root: Path, kind: str) -> str:
    """Take the lock and replace this process. Returns only when that is not possible."""
    try:
        import fcntl
    except ImportError:
        return "IJOS does not support this operating system"
    wanted = fcntl.LOCK_EX if kind == EXCLUSIVE else fcntl.LOCK_SH
    try:
        descriptor = os.open(root, os.O_RDONLY)
        deadline = time.monotonic() + WAIT_SECONDS
        while True:
            try:
                fcntl.flock(descriptor, wanted | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    os.close(descriptor)
                    return BUSY
                time.sleep(POLL_SECONDS)
        os.set_inheritable(descriptor, True)
        os.execv(python, [python, *held_option(kind, descriptor), *command])  # noqa: S606
    except OSError as exc:
        return f"the installation cannot be locked ({exc.strerror or exc})"


def enter(command: Sequence[str], agent_dir: Path, *, python: str, exclusive: bool) -> str | None:
    """Continue under the lock of the installation: `None`, or why that is not possible.

    `command` is the script and its arguments. The first call replaces the process, which
    then arrives here again and gets `None`.
    """
    root = agent_dir.parents[1]
    journal = agent_dir.joinpath(*JOURNAL_RELATIVE)
    current = held()
    if current is None:
        kind = EXCLUSIVE if exclusive or journal.exists() else SHARED
        return _start_again(command, python, root, kind)
    if not journal.exists():
        return None
    kind, descriptor = current
    if kind == SHARED:
        # The update was interrupted while this command waited: undoing it needs the lock alone.
        os.close(descriptor)
        return _start_again(command, python, root, EXCLUSIVE)
    from .release import recover

    problem = recover(agent_dir)
    if problem is not None:
        return problem
    try:
        os.execv(python, [python, *held_option(kind, descriptor), *command])  # noqa: S606
    except OSError as exc:
        return f"the command cannot start again ({exc.strerror or exc})"


def continue_as_updated(agent_dir: Path, previous: str, descriptor: int) -> str:
    """Start the same command again as a program of the release that was just installed.

    The lock is kept, so nothing happens in between. Returns only when that is not possible.
    """
    launcher = str(agent_dir.joinpath(*LAUNCHER_RELATIVE))
    options = [*held_option(EXCLUSIVE, descriptor), "-X", f"{UPDATED_OPTION}={previous}"]
    try:
        os.execv(sys.executable, [sys.executable, *options, launcher, *sys.argv[1:]])  # noqa: S606
    except OSError as exc:
        return (
            "a newer release was installed and could not start "
            f"({exc.strerror or exc}); run the same command again"
        )

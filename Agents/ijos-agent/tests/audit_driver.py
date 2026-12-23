"""Run the launcher under an audit hook and log what it touches.

    python3 audit_driver.py <log file> <launcher> [launcher arguments...]

The hook records every file the process opens, every directory it lists, every child
process it starts and every network event, as one JSON object per line. The launcher
runs in this process as `__main__`, so its exit code and output are unchanged. The
tests read the log to check SPECIFICATION section 9.
"""

from __future__ import annotations

import fcntl
import json
import os
import runpy
import sys
from pathlib import Path
from typing import Any, Final

FILE_EVENTS: Final[frozenset[str]] = frozenset({"open", "os.listdir", "os.scandir"})
PROCESS_EVENTS: Final[frozenset[str]] = frozenset(
    {
        "subprocess.Popen",
        "os.system",
        "os.exec",
        "os.posix_spawn",
        "os.spawn",
        "os.fork",
        "os.forkpty",
        "os.startfile",
        "pty.spawn",
    }
)
NETWORK_PREFIXES: Final[tuple[str, ...]] = (
    "socket.",
    "urllib.",
    "http.",
    "ftplib.",
    "imaplib.",
    "nntplib.",
    "poplib.",
    "smtplib.",
    "telnetlib.",
    "ssl.",
    "webbrowser.",
)


def _plain(value: Any) -> Any:
    """A JSON-safe view of an audit argument; environments are reduced to their keys."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    if isinstance(value, os.PathLike):
        return os.fspath(value)
    if isinstance(value, dict):
        return {"keys": sorted(str(key) for key in value)}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    return repr(value)


def main() -> None:
    log_path, launcher, *arguments = sys.argv[1:]
    descriptor = os.open(log_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)

    def emit(record: dict[str, Any]) -> None:
        os.write(descriptor, (json.dumps(record) + "\n").encode("utf-8"))

    emit(
        {
            "event": "start",
            "sys_path": [entry for entry in sys.path if entry],
            "prefixes": sorted(
                {sys.prefix, sys.base_prefix, sys.exec_prefix, sys.base_exec_prefix}
            ),
            "modules": sorted(sys.modules),
        }
    )

    def hook(event: str, args: tuple[Any, ...]) -> None:
        if event in FILE_EVENTS:
            emit({"event": event, "path": _plain(args[0]) if args else None})
        elif event in PROCESS_EVENTS:
            emit({"event": event, "args": [_plain(item) for item in args]})
        elif event.startswith(NETWORK_PREFIXES):
            emit({"event": event, "network": True})

    # A command starts itself again to hold the lock of the installation, which would end the
    # audit. This process takes the lock first, so the launcher continues in it.
    held = os.open(Path(launcher).resolve().parents[3], os.O_RDONLY)
    fcntl.flock(held, fcntl.LOCK_EX)
    sys._xoptions["ijos-held"] = f"exclusive:{held}"
    sys.addaudithook(hook)
    sys.argv = [launcher, *arguments]
    try:
        runpy.run_path(launcher, run_name="__main__")
    finally:
        emit({"event": "end", "modules": sorted(sys.modules)})


if __name__ == "__main__":
    main()

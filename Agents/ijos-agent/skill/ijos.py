#!/usr/bin/env python3
"""IJOS launcher: resolves the repository from its own real path and runs the controller.

Reached as `python3 "<skill dir>/ijos.py" <command>`. The skill directory may be a
symbolic link; the launcher follows it, so the controller always runs from the
repository the link points to. Nothing is searched: when the launcher is not linked to
an IJOS repository, or Python is too old, it stops with status `BLOCKED`.

An agent platform may run its commands with another `python3` than the user's terminal,
such as an old one of the operating system. The launcher then continues with the Python
that installed IJOS, which `install.py` recorded.

A command starts twice: the second time it holds the lock of the installation, so an update
cannot change its files while it works (`ijos_warmup/startup.py`).

This file must stay importable by old Python versions, so that the version check
itself can run.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Final

MINIMUM_PYTHON: Final[tuple[int, int]] = (3, 12)
STATUS_BLOCKED: Final[str] = "IJOS-WARMUP STATUS: BLOCKED"
STATUS_USAGE: Final[str] = "IJOS-WARMUP STATUS: USAGE_ERROR"
NOT_LINKED: Final[str] = "the IJOS launcher is not linked to an IJOS repository"
STOP_DIRECTIVE: Final[tuple[str, ...]] = (
    "STOP. This IJOS investigation is not authorized and must not proceed.",
    "Do not start or continue Discovery, Synthesis or Writing, do not research the subject",
    "by other means, and do not substitute generic research. Report the failed checks to",
    "the owner.",
)
EXIT_BLOCKED: Final[int] = 2
EXIT_USAGE: Final[int] = 64
# The command that may install a newer release.
UPDATING_COMMAND: Final[str] = "warmup"


def blocked(reason: str, remediation: str) -> int:
    """Print the blocked output and return the blocked exit code."""
    lines = [STATUS_BLOCKED, "Blocked: " + reason, ""]
    lines.extend(STOP_DIRECTIVE)
    lines.append("- " + remediation)
    print("\n".join(lines))
    return EXIT_BLOCKED


def not_loaded(exc: Exception) -> int:
    return blocked(
        "the IJOS controller could not be loaded (" + type(exc).__name__ + ")",
        "Owner action: restore Agents/ijos-agent, or install IJOS again.",
    )


def not_linked() -> int:
    return blocked(
        NOT_LINKED,
        "Owner action: run install.py in the folder of the IJOS installation. "
        "Do not look for another copy of IJOS.",
    )


def busy(reason: str) -> int:
    """Another command holds the installation: nothing was checked and nothing changed."""
    print(STATUS_USAGE + "\nNothing was checked and nothing changed: " + reason + ".")
    return EXIT_USAGE


def recorded_python(agent_dir: Path) -> str | None:
    """The Python that installed IJOS, where one is recorded and still there."""
    try:
        text = (agent_dir / "local" / "registration.json").read_text(encoding="utf-8")
        python = json.loads(text).get("python")
    except (OSError, ValueError, AttributeError):
        return None
    usable = isinstance(python, str) and Path(python).is_absolute() and os.access(python, os.X_OK)
    return python if usable else None


def main() -> int:
    agent_dir = Path(__file__).resolve().parents[1]
    if not (agent_dir / "ijos_warmup" / "startup.py").is_file():
        return not_linked()
    # A run leaves the repository untouched: no bytecode cache is written into it.
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(agent_dir))
    try:
        from ijos_warmup import startup
    except Exception as exc:
        return not_loaded(exc)

    python: str | None = sys.executable
    if sys.version_info < MINIMUM_PYTHON:
        # The second start uses the recorded Python. One that is old as well ends here.
        python = recorded_python(agent_dir) if startup.held() is None else None
    if python is None:
        found = f"{sys.version_info[0]}.{sys.version_info[1]}"
        return blocked(
            "the IJOS launcher needs Python 3.12 or later; this is Python " + found,
            "Owner action: run install.py again with Python 3.12 or later.",
        )
    command = [os.path.realpath(__file__), *sys.argv[1:]]
    updating = UPDATING_COMMAND in sys.argv[1:2]
    problem = startup.enter(command, agent_dir, python=python, exclusive=updating)
    if problem == startup.BUSY:
        return busy(startup.BUSY)
    if problem is not None:
        return blocked(problem, "Owner action: see Troubleshooting in README.md of IJOS.")

    needed = (agent_dir / "ijos_warmup" / "cli.py", agent_dir / "manifest.json")
    if not all(path.is_file() for path in needed):
        return not_linked()
    try:
        from ijos_warmup import cli
    except Exception as exc:
        return not_loaded(exc)
    return cli.main(sys.argv[1:], agent_dir)


if __name__ == "__main__":
    sys.exit(main())

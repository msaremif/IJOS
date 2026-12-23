#!/usr/bin/env python3
"""IJOS launcher: resolves the repository from its own real path and runs the controller.

Reached as `python3 "<skill dir>/ijos.py" <command>`. The skill directory may be a
symbolic link; the launcher follows it, so the controller always runs from the
repository the link points to. Nothing is searched: when the launcher is not linked to
an IJOS repository, or Python is too old, it stops with status `BLOCKED`.

An agent platform may run its commands with another `python3` than the user's terminal,
such as an old one of the operating system. The launcher then continues with the Python
that installed IJOS, which `install.py` recorded.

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
NOT_LINKED: Final[str] = "the IJOS launcher is not linked to an IJOS repository"
STOP_DIRECTIVE: Final[tuple[str, ...]] = (
    "STOP. This IJOS investigation is not authorized and must not proceed.",
    "Do not start or continue Discovery, Synthesis or Writing, do not research the subject",
    "by other means, and do not substitute generic research. Report the failed checks to",
    "the owner.",
)
EXIT_BLOCKED: Final[int] = 2
# An interpreter option that marks the recorded Python: a wrong record starts no loop.
SWITCHED: Final[str] = "ijos-switched"


def blocked(reason: str, remediation: str) -> int:
    """Print the blocked output and return the blocked exit code."""
    lines = [STATUS_BLOCKED, "Blocked: " + reason, ""]
    lines.extend(STOP_DIRECTIVE)
    lines.append("- " + remediation)
    print("\n".join(lines))
    return EXIT_BLOCKED


def continue_with_recorded_python(agent_dir: Path) -> None:
    """Replace this process with the Python that installed IJOS, if one is recorded."""
    if SWITCHED in sys._xoptions:
        return
    try:
        text = (agent_dir / "local" / "registration.json").read_text(encoding="utf-8")
        python = json.loads(text).get("python")
        if isinstance(python, str) and Path(python).is_absolute():
            launcher = os.path.realpath(__file__)
            command = [python, "-X", SWITCHED, launcher, *sys.argv[1:]]
            os.execv(python, command)  # noqa: S606 -- the path the owner's installer wrote
    except (OSError, ValueError, AttributeError):
        return


def main() -> int:
    agent_dir = Path(__file__).resolve().parents[1]
    if sys.version_info < MINIMUM_PYTHON:
        continue_with_recorded_python(agent_dir)
        found = f"{sys.version_info[0]}.{sys.version_info[1]}"
        return blocked(
            "the IJOS launcher needs Python 3.12 or later; this is Python " + found,
            "Owner action: run install.py again with Python 3.12 or later.",
        )
    if (
        not (agent_dir / "ijos_warmup" / "cli.py").is_file()
        or not (agent_dir / "manifest.json").is_file()
    ):
        return blocked(
            NOT_LINKED,
            "Owner action: run install.py in the folder of the IJOS installation. "
            "Do not look for another copy of IJOS.",
        )
    # A run leaves the repository untouched: no bytecode cache is written into it.
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(agent_dir))
    try:
        from ijos_warmup import cli
    except Exception as exc:
        return blocked(
            "the IJOS controller could not be loaded (" + type(exc).__name__ + ")",
            "Owner action: restore Agents/ijos-agent, or install IJOS again.",
        )
    return cli.main(sys.argv[1:], agent_dir)


if __name__ == "__main__":
    sys.exit(main())

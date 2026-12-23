"""The agent platforms IJOS supports, and what differs between them.

The methodology, the controller and the skill file are the same everywhere. A platform
adds only what stands in this table: where it looks for a user's skills, how the skill
is invoked, and which environment variable names the running session.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Final

SKILL_NAME: Final[str] = "ijos"


@dataclass(frozen=True, slots=True)
class Platform:
    """One supported platform."""

    key: str
    title: str
    command: str
    skills: tuple[str, ...]
    invocation: str
    # The variable that relocates the first part of `skills`, where the platform has one.
    home_variable: str | None = None
    session_variable: str | None = None
    # Another user-level directory the platform reads first. A skill of the same name
    # there would hide this one.
    preferred: tuple[str, ...] | None = None

    def skills_directory(self, environ: Mapping[str, str]) -> Path:
        """The user-level directory in which the platform looks for skills."""
        moved = environ.get(self.home_variable, "").strip() if self.home_variable else ""
        if moved:
            return Path(moved).expanduser().joinpath(*self.skills[1:])
        return Path.home().joinpath(*self.skills)

    def entry(self, environ: Mapping[str, str]) -> Path:
        """The entry point of IJOS on this platform."""
        return self.skills_directory(environ) / SKILL_NAME

    def hiding_entry(self) -> Path | None:
        """Where a skill of the same name would take precedence over this entry point."""
        return Path.home().joinpath(*self.preferred, SKILL_NAME) if self.preferred else None


PLATFORMS: Final[tuple[Platform, ...]] = (
    Platform(
        key="claude",
        title="Claude Code",
        command="claude",
        skills=(".claude", "skills"),
        invocation="/ijos",
        home_variable="CLAUDE_CONFIG_DIR",
        session_variable="CLAUDE_CODE_SESSION_ID",
    ),
    Platform(
        key="codex",
        title="OpenAI Codex CLI",
        command="codex",
        skills=(".agents", "skills"),
        invocation="$ijos",
        session_variable="CODEX_THREAD_ID",
    ),
    Platform(
        key="antigravity",
        title="Google Antigravity CLI",
        command="agy",
        skills=(".agents", "skills"),
        invocation="/ijos",
        preferred=(".gemini", "config", "skills"),
    ),
)


def running_session(environ: Mapping[str, str] | None = None) -> str | None:
    """The session ID the host platform gives its commands, or `None`.

    Two platforms that both name a session (one started from the other) leave it
    undecided, and the cycle is then not bound to a session.
    """
    source = os.environ if environ is None else environ
    named = [
        value
        for platform in PLATFORMS
        if platform.session_variable
        and (value := source.get(platform.session_variable, "").strip())
    ]
    return named[0] if len(named) == 1 else None

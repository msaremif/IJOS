"""The only subprocess helper of the controller, and the git queries built on it.

No shell is ever used. `git` is resolved once with `shutil.which`. Every call has a
timeout. Environment variables that could point git at another repository are removed
before a git process starts.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

GIT_TIMEOUT: Final[float] = 60.0
COMMIT_PATTERN: Final[re.Pattern[str]] = re.compile(r"^[0-9a-f]{40}$")

# Variables that redirect git to another repository, index or object store.
_REDIRECTING_VARIABLES: Final[frozenset[str]] = frozenset(
    {
        "GIT_DIR",
        "GIT_WORK_TREE",
        "GIT_INDEX_FILE",
        "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES",
        "GIT_COMMON_DIR",
        "GIT_NAMESPACE",
        "GIT_CEILING_DIRECTORIES",
        "GIT_DISCOVERY_ACROSS_FILESYSTEM",
        "GIT_GRAFT_FILE",
        "GIT_REPLACE_REF_BASE",
        "GIT_SHALLOW_FILE",
        "GIT_PREFIX",
    }
)


class ProcessError(RuntimeError):
    """A child process could not be started, or it exceeded its timeout."""


@dataclass(frozen=True, slots=True)
class ProcessResult:
    """Exit code and raw output of one finished child process."""

    returncode: int
    stdout: bytes
    stderr: bytes

    @property
    def text(self) -> str:
        return self.stdout.decode("utf-8", errors="replace")

    @property
    def error_text(self) -> str:
        return self.stderr.decode("utf-8", errors="replace")


def run_process(
    args: Sequence[str],
    *,
    cwd: Path,
    timeout: float,
    env: Mapping[str, str] | None = None,
    pass_fds: Sequence[int] = (),
) -> ProcessResult:
    """Run one child process without a shell and return its exit code and output.

    The child gets the descriptors in `pass_fds` and no other. Raises `ProcessError` when the
    process cannot start or does not finish in time.
    """
    name = Path(args[0]).name if args else "process"
    try:
        completed = subprocess.run(  # noqa: S603 - fixed argv, shell=False, no user shell string
            list(args),
            cwd=cwd,
            env=dict(env) if env is not None else None,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=timeout,
            check=False,
            pass_fds=tuple(pass_fds),
        )
    except subprocess.TimeoutExpired as exc:
        raise ProcessError(f"{name} did not finish within {timeout:.0f} seconds") from exc
    except OSError as exc:
        raise ProcessError(f"{name} could not be started: {exc.strerror or exc}") from exc
    return ProcessResult(completed.returncode, completed.stdout, completed.stderr)


def find_git() -> str | None:
    """Absolute path of the `git` executable, or `None` when it is not installed."""
    return shutil.which("git")


def git_environment() -> dict[str, str]:
    """The environment for git: no repository redirection, no prompts, no index writes."""
    env = {key: value for key, value in os.environ.items() if key not in _REDIRECTING_VARIABLES}
    env["GIT_OPTIONAL_LOCKS"] = "0"
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_NO_REPLACE_OBJECTS"] = "1"
    env["LC_ALL"] = "C"
    return env


def is_commit_id(value: str) -> bool:
    """True for a full 40-character lowercase hexadecimal commit ID."""
    return bool(COMMIT_PATTERN.match(value))


@dataclass(frozen=True, slots=True)
class Git:
    """Git queries against one working tree.

    `earlier` is a linked repository that holds older IJOS versions (SPECIFICATION
    section 5.2). It answers only for a full commit ID this repository does not have.
    """

    executable: str
    root: Path
    earlier: Git | None = None

    def run(
        self, *args: str, timeout: float = GIT_TIMEOUT, pass_fds: Sequence[int] = ()
    ) -> ProcessResult:
        return run_process(
            [self.executable, *args],
            cwd=self.root,
            timeout=timeout,
            env=git_environment(),
            pass_fds=pass_fds,
        )

    def toplevel(self) -> Path | None:
        """Top level of the working tree that contains `root`, or `None`."""
        inside = self.run("rev-parse", "--is-inside-work-tree")
        if inside.returncode != 0 or inside.text.strip() != "true":
            return None
        result = self.run("rev-parse", "--show-toplevel")
        text = result.text.strip()
        if result.returncode != 0 or not text:
            return None
        return Path(text)

    def resolve_commit(self, revision: str) -> str | None:
        """Full ID of the commit `revision` names, or `None` when there is none."""
        result = self.run("rev-parse", "--verify", "--quiet", f"{revision}^{{commit}}")
        text = result.text.strip()
        if result.returncode == 0 and is_commit_id(text):
            return text
        if self.earlier is not None and is_commit_id(revision):
            return self.earlier.resolve_commit(revision)
        return None

    def head(self) -> str | None:
        return self.resolve_commit("HEAD")

    def root_commits(self) -> list[str]:
        """IDs of the parentless commits reachable from `HEAD`."""
        result = self.run("rev-list", "--max-parents=0", "HEAD")
        if result.returncode != 0:
            return []
        return [line.strip() for line in result.text.splitlines() if line.strip()]

    def is_shallow(self) -> bool:
        """True for a clone without its full history."""
        return self.run("rev-parse", "--is-shallow-repository").text.strip() == "true"

    def untracked(self, paths: Sequence[str]) -> list[str] | None:
        """The given paths git does not track; `None` when git could not answer."""
        if not paths:
            return []
        strict = self.run("ls-files", "--error-unmatch", "--", *paths)
        if strict.returncode == 0:
            return []
        listed = self.run("ls-files", "-z", "--", *paths)
        if listed.returncode != 0:
            return None
        tracked = {name for name in listed.text.split("\0") if name}
        return [path for path in paths if path not in tracked]

    def status(self, paths: Sequence[str]) -> list[str] | None:
        """`git status --porcelain` lines for the paths; `None` when git failed."""
        if not paths:
            return []
        result = self.run("status", "--porcelain", "--", *paths)
        if result.returncode != 0:
            return None
        return [line.rstrip() for line in result.text.splitlines() if line.strip()]

    def show(self, commit: str, path: str) -> bytes | None:
        """Content of `path` at `commit`, or `None` when the commit lacks the path."""
        if not is_commit_id(commit):
            return None
        result = self.run("show", "--no-textconv", f"{commit}:{path}")
        if result.returncode == 0:
            return result.stdout
        return self.earlier.show(commit, path) if self.earlier is not None else None

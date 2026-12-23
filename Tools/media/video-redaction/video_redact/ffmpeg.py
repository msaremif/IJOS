"""Discovery of and safe invocation of the ffmpeg toolchain.

Every external call in this tool goes through here. Two rules hold throughout:

* No shell. Arguments are always passed as a list to ``subprocess.run`` with
  ``shell=False``, so a filename containing a space, quote or semicolon is data
  and can never become a command.
* No implicit overwriting. ffmpeg's ``-y`` flag is never applied globally.
  Callers state their intent, and the source file is protected separately in
  :mod:`video_redact.paths`.
"""

from __future__ import annotations

import logging
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Sequence

from .errors import DependencyError, RenderError

__all__ = [
    "FFmpegTools",
    "discover_tools",
    "run_tool",
    "run_tool_bytes",
    "CompletedTool",
    "DEFAULT_TIMEOUT",
]

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT: Final[float] = 3600.0
_STDERR_TAIL_LINES: Final[int] = 25


@dataclass(frozen=True, slots=True)
class FFmpegTools:
    """Resolved absolute paths to the binaries this tool depends on."""

    ffmpeg: Path
    ffprobe: Path
    ffmpeg_version: str

    def describe(self) -> str:
        return f"{self.ffmpeg_version} (ffmpeg={self.ffmpeg}, ffprobe={self.ffprobe})"


@dataclass(frozen=True, slots=True)
class CompletedTool:
    """Result of one external invocation."""

    argv: tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str

    @property
    def ok(self) -> bool:
        return self.returncode == 0

    def stderr_tail(self, lines: int = _STDERR_TAIL_LINES) -> str:
        rows = [row for row in self.stderr.splitlines() if row.strip()]
        return "\n".join(rows[-lines:])


def discover_tools() -> FFmpegTools:
    """Locate ffmpeg and ffprobe, or explain precisely what is missing.

    Raises:
        DependencyError: either binary is absent or will not report a version.
    """
    missing: list[str] = []
    ffmpeg_path = shutil.which("ffmpeg")
    ffprobe_path = shutil.which("ffprobe")
    if ffmpeg_path is None:
        missing.append("ffmpeg")
    if ffprobe_path is None:
        missing.append("ffprobe")
    if missing:
        raise DependencyError(
            f"Required binary not found on PATH: {', '.join(missing)}. "
            f"On macOS install with:  brew install ffmpeg"
        )

    assert ffmpeg_path is not None and ffprobe_path is not None  # narrowed above
    ffmpeg = Path(ffmpeg_path).resolve()
    ffprobe = Path(ffprobe_path).resolve()

    probe = run_tool([str(ffmpeg), "-hide_banner", "-version"], timeout=30.0, check=False)
    if not probe.ok or not probe.stdout.strip():
        raise DependencyError(
            f"Found ffmpeg at {ffmpeg} but it did not report a version "
            f"(exit {probe.returncode}). The installation may be broken."
        )
    version_line = probe.stdout.splitlines()[0].strip()

    return FFmpegTools(ffmpeg=ffmpeg, ffprobe=ffprobe, ffmpeg_version=version_line)


def run_tool(
    argv: Sequence[str],
    *,
    timeout: float = DEFAULT_TIMEOUT,
    check: bool = True,
    stdin_data: str | None = None,
) -> CompletedTool:
    """Run an ffmpeg-family command without a shell.

    Args:
        argv: the full command, executable first. Never a shell string.
        timeout: seconds before the child is killed.
        check: raise :class:`RenderError` on a non-zero exit.
        stdin_data: optional text written to the child's stdin.

    Raises:
        RenderError: the command failed and ``check`` is true, timed out, or the
            executable could not be launched.
    """
    if not argv:
        raise RenderError("Refusing to run an empty command")

    command = [str(part) for part in argv]
    logger.debug("run: %s", " ".join(command))

    try:
        completed = subprocess.run(  # noqa: S603 - fixed argv, shell=False, no user shell string
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            input=stdin_data,
            shell=False,
            check=False,
        )
    except FileNotFoundError as exc:
        raise RenderError(f"Executable not found: {command[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise RenderError(
            f"{Path(command[0]).name} exceeded its {timeout:.0f}s timeout and was "
            f"terminated. The output must be treated as incomplete and unverified."
        ) from exc
    except OSError as exc:
        raise RenderError(f"Could not run {command[0]}: {exc}") from exc

    result = CompletedTool(
        argv=tuple(command),
        returncode=completed.returncode,
        stdout=completed.stdout or "",
        stderr=completed.stderr or "",
    )

    if check and not result.ok:
        raise RenderError(
            f"{Path(command[0]).name} failed with exit code {result.returncode}.\n"
            f"Last lines of its output:\n{result.stderr_tail()}"
        )
    return result


def run_tool_bytes(argv: Sequence[str], *, timeout: float = DEFAULT_TIMEOUT) -> bytes:
    """Run an ffmpeg-family command and return its raw stdout.

    :func:`run_tool` decodes stdout as text, which corrupts pixel data. This
    variant exists for the verification checks that need to read actual samples
    out of a frame rather than a statistic computed over it.

    Raises:
        RenderError: the command could not be launched, or timed out.
    """
    if not argv:
        raise RenderError("Refusing to run an empty command")

    command = [str(part) for part in argv]
    logger.debug("run (binary): %s", " ".join(command))

    try:
        completed = subprocess.run(  # noqa: S603 - fixed argv, shell=False, no user shell string
            command,
            capture_output=True,
            timeout=timeout,
            shell=False,
            check=False,
        )
    except FileNotFoundError as exc:
        raise RenderError(f"Executable not found: {command[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise RenderError(
            f"{Path(command[0]).name} exceeded its {timeout:.0f}s timeout and was "
            f"terminated."
        ) from exc
    except OSError as exc:
        raise RenderError(f"Could not run {command[0]}: {exc}") from exc

    return completed.stdout


def base_ffmpeg_argv(tools: FFmpegTools, *, overwrite: bool) -> list[str]:
    """Common leading arguments for every ffmpeg invocation.

    ``-nostdin`` matters more than it looks: without it ffmpeg consumes the
    terminal's stdin, which breaks the interactive prompts this tool relies on
    for plan approval.
    """
    return [
        str(tools.ffmpeg),
        "-hide_banner",
        "-nostdin",
        "-loglevel", "error",
        "-y" if overwrite else "-n",
    ]

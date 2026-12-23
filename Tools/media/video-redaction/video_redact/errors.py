"""Exception hierarchy for the video redaction tool.

Errors are specific so the CLI can distinguish an operator mistake (bad
timestamp, bad rectangle) from an environment problem (ffmpeg missing) from a
safety refusal (would overwrite the source).
"""

from __future__ import annotations

__all__ = [
    "VideoRedactError",
    "DependencyError",
    "ProbeError",
    "TimecodeError",
    "GeometryError",
    "PlanError",
    "RenderError",
    "VerificationError",
    "SafetyError",
]


class VideoRedactError(Exception):
    """Base class for every error raised by this tool."""


class DependencyError(VideoRedactError):
    """A required external binary is missing or unusable."""


class ProbeError(VideoRedactError):
    """ffprobe could not describe the input file."""


class TimecodeError(VideoRedactError):
    """A timestamp string could not be parsed, or an interval is invalid."""


class GeometryError(VideoRedactError):
    """A rectangle is malformed or cannot be placed inside the frame."""


class PlanError(VideoRedactError):
    """A redaction plan is malformed, inconsistent, or unreadable."""


class RenderError(VideoRedactError):
    """Rendering failed, or ffmpeg reported a non-zero exit status."""


class VerificationError(VideoRedactError):
    """Post-render verification failed or could not be completed."""


class SafetyError(VideoRedactError):
    """A refusal that protects the operator.

    Raised when an operation would overwrite the source video, write inside
    tracked repository content, or otherwise risk losing original material or
    leaking sensitive data. These are never downgraded to warnings.
    """

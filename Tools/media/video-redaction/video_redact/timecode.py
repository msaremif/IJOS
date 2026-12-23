"""Timestamp parsing and formatting.

Accepted input forms, all resolving to a float count of seconds:

    HH:MM:SS.mmm    01:02:03.500
    MM:SS.mmm          02:03.500
    SS.mmm                 3.500
    SS                         3

Parsing is deliberately strict. A timestamp that cannot be read exactly is an
error, never a guess: a silently misread interval would place a redaction over
the wrong part of the video, which under the failure-safe rule is the worst
outcome this tool can produce.
"""

from __future__ import annotations

import re
from typing import Final

from .errors import TimecodeError

__all__ = ["parse_timecode", "format_timecode", "validate_interval"]

# Whole string, no leading or trailing whitespace tolerated beyond an explicit
# strip. Fields are 1-2 digits except hours, which may be longer for long media.
_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"""
    ^
    (?:
        (?:(?P<hours>\d+):)?        # optional HH:
        (?P<minutes>\d{1,2}):       # MM:
    )?
    (?P<seconds>\d{1,2}|\d+)        # SS
    (?:\.(?P<fraction>\d{1,6}))?    # optional .mmm
    $
    """,
    re.VERBOSE,
)

_MAX_SECONDS: Final[float] = 24.0 * 3600.0 * 100.0  # ~100 days, sanity ceiling


def parse_timecode(value: str | float | int) -> float:
    """Parse a timestamp into seconds.

    Numeric input is accepted directly so a plan file may store either form.

    Raises:
        TimecodeError: the value is unparseable, negative, or out of range.
    """
    if isinstance(value, bool):
        # bool is an int subclass; accepting it would silently mean 0.0 or 1.0.
        raise TimecodeError(f"Timestamp must be a string or number, got bool: {value!r}")

    if isinstance(value, (int, float)):
        seconds = float(value)
        if seconds != seconds:  # NaN
            raise TimecodeError("Timestamp is NaN")
        _check_range(seconds, str(value))
        return seconds

    if not isinstance(value, str):
        raise TimecodeError(f"Timestamp must be a string or number, got {type(value).__name__}")

    text = value.strip()
    if not text:
        raise TimecodeError("Timestamp is empty")

    match = _PATTERN.match(text)
    if match is None:
        raise TimecodeError(
            f"Cannot parse timestamp {value!r}. Expected HH:MM:SS.mmm, MM:SS.mmm, or seconds."
        )

    hours = int(match.group("hours") or 0)
    minutes_raw = match.group("minutes")
    minutes = int(minutes_raw or 0)
    seconds_field = int(match.group("seconds"))
    fraction_raw = match.group("fraction")

    # When a higher-order field is present, lower fields must be true clock
    # fields. "00:00:75" is a typo, not 75 seconds, and must not be guessed at.
    if minutes_raw is not None and seconds_field >= 60:
        raise TimecodeError(
            f"Invalid timestamp {value!r}: seconds field is {seconds_field}, must be under 60"
        )
    if match.group("hours") is not None and minutes >= 60:
        raise TimecodeError(
            f"Invalid timestamp {value!r}: minutes field is {minutes}, must be under 60"
        )

    fraction = 0.0
    if fraction_raw is not None:
        fraction = int(fraction_raw) / (10 ** len(fraction_raw))

    total = hours * 3600.0 + minutes * 60.0 + seconds_field + fraction
    _check_range(total, value)
    return total


def _check_range(seconds: float, original: str) -> None:
    if seconds < 0.0:
        raise TimecodeError(f"Timestamp cannot be negative: {original!r}")
    if seconds > _MAX_SECONDS:
        raise TimecodeError(f"Timestamp is implausibly large: {original!r}")


def format_timecode(seconds: float, *, precision: int = 3) -> str:
    """Format seconds as HH:MM:SS.mmm.

    Used for plan files, manifests and contact-sheet labels, so the operator
    always reads the same representation the tool acted on.
    """
    if seconds != seconds:
        raise TimecodeError("Cannot format NaN as a timestamp")
    if seconds < 0.0:
        raise TimecodeError(f"Cannot format negative seconds: {seconds}")
    if precision < 0 or precision > 6:
        raise TimecodeError(f"precision must be between 0 and 6, got {precision}")

    whole = int(seconds)
    frac = seconds - whole
    hours, remainder = divmod(whole, 3600)
    minutes, secs = divmod(remainder, 60)

    if precision == 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"

    scaled = round(frac * (10**precision))
    # Rounding can carry into the next second (0.9999 at precision 3).
    if scaled >= 10**precision:
        scaled = 0
        secs += 1
        if secs == 60:
            secs = 0
            minutes += 1
            if minutes == 60:
                minutes = 0
                hours += 1

    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{scaled:0{precision}d}"


def validate_interval(start: float, end: float, *, duration: float | None = None) -> None:
    """Check that an interval is usable.

    Args:
        start: interval start in seconds.
        end: interval end in seconds.
        duration: media duration, when known, for an out-of-range check.

    Raises:
        TimecodeError: the interval is empty, inverted, or outside the media.
    """
    if end <= start:
        raise TimecodeError(
            f"Interval end ({format_timecode(end)}) must be after start "
            f"({format_timecode(start)}). A zero-length interval redacts nothing."
        )

    if duration is None:
        return

    if start >= duration:
        raise TimecodeError(
            f"Interval starts at {format_timecode(start)}, at or past the media "
            f"duration {format_timecode(duration)}. This redaction would never appear."
        )

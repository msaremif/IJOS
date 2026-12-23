"""Timestamp parsing and formatting."""

from __future__ import annotations

import pytest

from video_redact.errors import TimecodeError
from video_redact.timecode import format_timecode, parse_timecode, validate_interval


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("00:00:14.200", 14.2),
        ("01:02:03.500", 3723.5),
        ("02:03.5", 123.5),
        ("1:02", 62.0),
        ("3", 3.0),
        ("3.5", 3.5),
        ("0", 0.0),
        ("00:00:00.000", 0.0),
        ("  14.2  ", 14.2),
        ("99:00:00", 356400.0),
    ],
)
def test_parses_accepted_forms(text: str, expected: float) -> None:
    assert parse_timecode(text) == pytest.approx(expected)


@pytest.mark.parametrize("value", [0, 14.2, 3723])
def test_accepts_numbers(value: float) -> None:
    assert parse_timecode(value) == pytest.approx(float(value))


@pytest.mark.parametrize(
    "text",
    [
        "",
        "   ",
        "abc",
        "-1",
        "-00:00:01",
        "1:2:3:4",
        "00:00:75",     # seconds field out of range when minutes present
        "01:70:00",     # minutes field out of range when hours present
        "12:",
        ":12",
        "1.2.3",
        "1e3",
        "0x10",
        "١٤",           # non-ASCII digits must not be silently accepted
    ],
)
def test_rejects_unparseable(text: str) -> None:
    with pytest.raises(TimecodeError):
        parse_timecode(text)


def test_rejects_bool_because_it_is_an_int_subclass() -> None:
    with pytest.raises(TimecodeError):
        parse_timecode(True)


def test_rejects_nan_and_negative_numbers() -> None:
    with pytest.raises(TimecodeError):
        parse_timecode(float("nan"))
    with pytest.raises(TimecodeError):
        parse_timecode(-0.5)


def test_rejects_implausibly_large() -> None:
    with pytest.raises(TimecodeError):
        parse_timecode(10**12)


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [
        (0.0, "00:00:00.000"),
        (14.2, "00:00:14.200"),
        (3723.5, "01:02:03.500"),
        (59.9999, "00:01:00.000"),      # rounding carries into the next minute
        (3599.9999, "01:00:00.000"),    # and into the next hour
    ],
)
def test_formats(seconds: float, expected: str) -> None:
    assert format_timecode(seconds) == expected


def test_round_trip_is_stable() -> None:
    for text in ("00:00:14.200", "01:02:03.500", "00:00:00.001"):
        assert format_timecode(parse_timecode(text)) == text


def test_format_rejects_negative_and_bad_precision() -> None:
    with pytest.raises(TimecodeError):
        format_timecode(-1.0)
    with pytest.raises(TimecodeError):
        format_timecode(1.0, precision=9)


def test_interval_must_be_forward_and_non_empty() -> None:
    validate_interval(1.0, 2.0)
    with pytest.raises(TimecodeError):
        validate_interval(2.0, 2.0)
    with pytest.raises(TimecodeError):
        validate_interval(3.0, 1.0)


def test_interval_starting_past_the_end_is_rejected() -> None:
    with pytest.raises(TimecodeError):
        validate_interval(31.0, 32.0, duration=30.0)
    # Ending past the media is allowed: ffmpeg simply stops, and the region is
    # covered for as long as the video lasts.
    validate_interval(29.0, 45.0, duration=30.0)

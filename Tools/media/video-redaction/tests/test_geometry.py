"""Rectangle validation, clamping and even-alignment."""

from __future__ import annotations

import pytest

from video_redact.errors import GeometryError
from video_redact.geometry import Rect, align_even


def test_basic_properties() -> None:
    rect = Rect(x=10, y=20, width=100, height=50)
    assert (rect.right, rect.bottom, rect.area) == (110, 70, 5000)
    assert str(rect) == "100x50+10+20"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"x": -1, "y": 0, "width": 10, "height": 10},
        {"x": 0, "y": -5, "width": 10, "height": 10},
        {"x": 0, "y": 0, "width": 1, "height": 10},   # below the 2px minimum
        {"x": 0, "y": 0, "width": 10, "height": 0},
        {"x": 0, "y": 0, "width": -10, "height": 10},
    ],
)
def test_rejects_invalid(kwargs: dict[str, int]) -> None:
    with pytest.raises(GeometryError):
        Rect(**kwargs)


def test_rejects_non_integer_and_bool() -> None:
    with pytest.raises(GeometryError):
        Rect(x=0.5, y=0, width=10, height=10)  # type: ignore[arg-type]
    with pytest.raises(GeometryError):
        Rect(x=True, y=0, width=10, height=10)  # type: ignore[arg-type]


def test_is_immutable() -> None:
    rect = Rect(x=0, y=0, width=10, height=10)
    with pytest.raises(Exception):
        rect.x = 5  # type: ignore[misc]


def test_clamp_trims_at_the_frame_edge() -> None:
    clamped = Rect(x=1200, y=700, width=200, height=200).clamped(
        frame_width=1280, frame_height=720
    )
    assert clamped == Rect(x=1200, y=700, width=80, height=20)


def test_clamp_is_identity_when_inside() -> None:
    rect = Rect(x=10, y=10, width=100, height=100)
    assert rect.clamped(frame_width=1280, frame_height=720) is rect


def test_clamp_rejects_a_rectangle_entirely_outside() -> None:
    # This is the case that would otherwise render a video with no redaction
    # where one was intended, so it must be an error and not a no-op.
    with pytest.raises(GeometryError):
        Rect(x=2000, y=0, width=10, height=10).clamped(frame_width=1280, frame_height=720)
    with pytest.raises(GeometryError):
        Rect(x=0, y=800, width=10, height=10).clamped(frame_width=1280, frame_height=720)


def test_clamp_rejects_when_trimming_leaves_it_too_small() -> None:
    with pytest.raises(GeometryError):
        Rect(x=1279, y=0, width=100, height=100).clamped(
            frame_width=1280, frame_height=720
        )


def test_align_even_expands_outward() -> None:
    aligned = align_even(
        Rect(x=101, y=201, width=51, height=33), frame_width=1280, frame_height=720
    )
    assert aligned == Rect(x=100, y=200, width=52, height=34)
    # Never smaller than what was asked for.
    assert aligned.x <= 101
    assert aligned.right >= 101 + 51


def test_align_even_is_identity_when_already_even() -> None:
    rect = Rect(x=100, y=200, width=52, height=34)
    assert align_even(rect, frame_width=1280, frame_height=720) is rect


def test_align_even_trims_back_at_the_frame_edge() -> None:
    aligned = align_even(
        Rect(x=1270, y=710, width=50, height=50), frame_width=1280, frame_height=720
    )
    assert aligned == Rect(x=1270, y=710, width=10, height=10)
    assert aligned.right <= 1280
    assert aligned.bottom <= 720


def test_align_even_stays_inside_an_odd_sized_frame() -> None:
    aligned = align_even(
        Rect(x=100, y=100, width=99, height=99), frame_width=199, frame_height=199
    )
    assert aligned.right <= 199
    assert aligned.bottom <= 199
    assert aligned.width % 2 == 0
    assert aligned.height % 2 == 0


def test_from_normalized_covers_at_least_the_fraction() -> None:
    rect = Rect.from_normalized(
        0.1, 0.2, 0.3, 0.1, frame_width=1280, frame_height=720
    )
    assert rect.x <= int(0.1 * 1280)
    assert rect.right >= int(0.4 * 1280)


def test_from_normalized_clamps_an_overflowing_fraction() -> None:
    rect = Rect.from_normalized(
        0.9, 0.9, 0.5, 0.5, frame_width=1280, frame_height=720
    )
    assert rect.right <= 1280
    assert rect.bottom <= 720


@pytest.mark.parametrize(
    "kwargs",
    [
        {"x": -0.1, "y": 0.0, "width": 0.5, "height": 0.5},
        {"x": 1.5, "y": 0.0, "width": 0.5, "height": 0.5},
        {"x": 0.0, "y": 0.0, "width": 0.0, "height": 0.5},
        {"x": 0.0, "y": 0.0, "width": 0.5, "height": -0.2},
        {"x": float("nan"), "y": 0.0, "width": 0.5, "height": 0.5},
    ],
)
def test_from_normalized_rejects_invalid(kwargs: dict[str, float]) -> None:
    with pytest.raises(GeometryError):
        Rect.from_normalized(**kwargs, frame_width=1280, frame_height=720)


def test_dict_round_trip() -> None:
    rect = Rect(x=1, y=2, width=30, height=40)
    assert Rect.from_dict(rect.to_dict()) == rect


@pytest.mark.parametrize(
    "data",
    [
        {"x": 0, "y": 0, "width": 10},                          # missing height
        {"x": 0, "y": 0, "width": 10, "height": 10, "z": 1},    # unexpected key
        {"x": 0, "y": 0, "w": 10, "h": 10},                     # misspelled keys
        [0, 0, 10, 10],
        "not a dict",
    ],
)
def test_from_dict_is_strict(data: object) -> None:
    with pytest.raises(GeometryError):
        Rect.from_dict(data)

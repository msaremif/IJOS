"""Rectangle representation, validation and frame-safe alignment.

Coordinates are pixels in the *displayed* frame: the frame as a viewer sees it,
after ffmpeg has applied any rotation metadata. Every part of this tool that
touches coordinates -- frame extraction, the region picker, and rendering --
must agree on that convention, or a redaction lands in the wrong place.

Where a choice must be made between covering slightly more than requested and
covering slightly less, this module always covers more. Over-covering is a
cosmetic defect; under-covering discloses the information the operator asked to
hide.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Final, Self

from .errors import GeometryError

__all__ = ["Rect", "align_even"]

_MIN_SIDE: Final[int] = 2  # yuv420p chroma planes are half resolution


@dataclass(frozen=True, slots=True)
class Rect:
    """An axis-aligned rectangle in displayed-frame pixel coordinates.

    Attributes:
        x: left edge, pixels from the frame's left.
        y: top edge, pixels from the frame's top.
        width: width in pixels.
        height: height in pixels.
    """

    x: int
    y: int
    width: int
    height: int

    def __post_init__(self) -> None:
        for name in ("x", "y", "width", "height"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int):
                raise GeometryError(
                    f"Rectangle {name} must be an integer number of pixels, "
                    f"got {type(value).__name__}: {value!r}"
                )
        if self.width < _MIN_SIDE or self.height < _MIN_SIDE:
            raise GeometryError(
                f"Rectangle is too small to be a usable redaction: "
                f"{self.width}x{self.height}. Minimum side is {_MIN_SIDE}px."
            )
        if self.x < 0 or self.y < 0:
            raise GeometryError(
                f"Rectangle origin cannot be negative, got x={self.x}, y={self.y}. "
                f"Coordinates are measured from the top-left of the displayed frame."
            )

    @property
    def right(self) -> int:
        return self.x + self.width

    @property
    def bottom(self) -> int:
        return self.y + self.height

    @property
    def area(self) -> int:
        return self.width * self.height

    def __str__(self) -> str:
        return f"{self.width}x{self.height}+{self.x}+{self.y}"

    @classmethod
    def from_normalized(
        cls,
        x: float,
        y: float,
        width: float,
        height: float,
        *,
        frame_width: int,
        frame_height: int,
    ) -> Self:
        """Build a rectangle from fractions of the frame (0.0 to 1.0).

        Fractional pixel edges are rounded outward so the covered area is never
        smaller than the fraction requested.
        """
        for name, value in (("x", x), ("y", y), ("width", width), ("height", height)):
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                raise GeometryError(f"Normalized {name} must be a number, got {value!r}")
            if value != value:
                raise GeometryError(f"Normalized {name} is NaN")
        if not (0.0 <= x <= 1.0) or not (0.0 <= y <= 1.0):
            raise GeometryError(
                f"Normalized origin must be within 0.0-1.0, got x={x}, y={y}"
            )
        if width <= 0.0 or height <= 0.0:
            raise GeometryError(
                f"Normalized size must be positive, got width={width}, height={height}"
            )

        if frame_width < _MIN_SIDE or frame_height < _MIN_SIDE:
            raise GeometryError(
                f"Frame dimensions are unusable: {frame_width}x{frame_height}"
            )

        # Origin floors, far edge ceils: expand outward, never contract.
        px = math.floor(x * frame_width)
        py = math.floor(y * frame_height)
        right = min(frame_width, math.ceil((x + width) * frame_width))
        bottom = min(frame_height, math.ceil((y + height) * frame_height))

        # A fraction landing flush against the far edge must still leave room
        # for the minimum side, so pull the origin back rather than shrink.
        px = min(px, frame_width - _MIN_SIDE)
        py = min(py, frame_height - _MIN_SIDE)

        return cls(
            x=px,
            y=py,
            width=max(_MIN_SIDE, right - px),
            height=max(_MIN_SIDE, bottom - py),
        )

    def clamped(self, *, frame_width: int, frame_height: int) -> Rect:
        """Return this rectangle confined to the frame.

        A rectangle extending past an edge is trimmed at that edge. A rectangle
        entirely outside the frame is an error rather than a silent no-op: it
        means the operator's coordinates are wrong, and rendering it would
        produce a video with no redaction where one was intended.
        """
        if frame_width < _MIN_SIDE or frame_height < _MIN_SIDE:
            raise GeometryError(
                f"Frame dimensions are unusable: {frame_width}x{frame_height}"
            )
        if self.x >= frame_width or self.y >= frame_height:
            raise GeometryError(
                f"Rectangle {self} lies entirely outside the "
                f"{frame_width}x{frame_height} frame. Nothing would be redacted."
            )

        right = min(self.right, frame_width)
        bottom = min(self.bottom, frame_height)
        width = right - self.x
        height = bottom - self.y

        if width < _MIN_SIDE or height < _MIN_SIDE:
            raise GeometryError(
                f"Rectangle {self} is clipped to {width}x{height} by the "
                f"{frame_width}x{frame_height} frame, which is too small to redact."
            )
        if width == self.width and height == self.height:
            return self
        return Rect(x=self.x, y=self.y, width=width, height=height)

    def to_dict(self) -> dict[str, int]:
        return {"x": self.x, "y": self.y, "width": self.width, "height": self.height}

    @classmethod
    def from_dict(cls, data: Any) -> Self:
        if not isinstance(data, dict):
            raise GeometryError(f"Rectangle must be an object, got {type(data).__name__}")
        missing = {"x", "y", "width", "height"} - data.keys()
        if missing:
            raise GeometryError(
                f"Rectangle is missing required field(s): {', '.join(sorted(missing))}"
            )
        unexpected = data.keys() - {"x", "y", "width", "height"}
        if unexpected:
            raise GeometryError(
                f"Rectangle has unexpected field(s): {', '.join(sorted(unexpected))}"
            )
        return cls(
            x=data["x"], y=data["y"], width=data["width"], height=data["height"]
        )


def align_even(rect: Rect, *, frame_width: int, frame_height: int) -> Rect:
    """Snap a rectangle to even coordinates, expanding outward.

    Chroma-subsampled pixel formats (yuv420p, which covers essentially all
    phone and screen-recording footage) address colour in 2x2 blocks. Odd crop
    offsets and sizes are either rejected by ffmpeg or handled inconsistently
    across filters, so every rectangle is aligned before it reaches a
    filtergraph.

    Expansion is outward on all four sides. If expansion would leave the frame,
    the edge is trimmed back to the frame boundary and, if that leaves an odd
    dimension, reduced by one further pixel to stay legal. That single case is
    the only one where this function covers less than it was asked to; it costs
    at most one pixel on an edge already flush with the frame.
    """
    x = rect.x - (rect.x % 2)
    y = rect.y - (rect.y % 2)

    right = rect.right + (rect.right % 2)
    bottom = rect.bottom + (rect.bottom % 2)

    right = min(right, frame_width)
    bottom = min(bottom, frame_height)

    width = right - x
    height = bottom - y

    if width % 2:
        width -= 1
    if height % 2:
        height -= 1

    if width < _MIN_SIDE or height < _MIN_SIDE:
        raise GeometryError(
            f"Rectangle {rect} cannot be aligned to even pixel bounds inside a "
            f"{frame_width}x{frame_height} frame without becoming too small "
            f"({width}x{height})."
        )

    if (x, y, width, height) == (rect.x, rect.y, rect.width, rect.height):
        return rect
    return Rect(x=x, y=y, width=width, height=height)

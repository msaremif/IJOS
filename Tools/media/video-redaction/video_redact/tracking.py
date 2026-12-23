"""Optional assistive tracking for regions that move.

Tracking is assistive, never authoritative. The architecture enforces that
rather than merely stating it: the tracker never renders anything. It produces a
sequence of keyframes as a *proposal*, the operator reviews them, and rendering
then goes through the same keyframe path used for hand-defined motion. A tracker
failure therefore cannot silently reach an output file.

Three safety properties:

* Frames are extracted with ffmpeg, then read from PNG. OpenCV's video reader
  does not necessarily apply rotation metadata the way ffmpeg's decoder does, and
  a disagreement about the coordinate frame would put every box in the wrong
  place. Going through ffmpeg-extracted stills removes that class of bug.
* Every proposed box is inflated by a margin, because a box that trails a moving
  object by a few pixels exposes an edge of exactly what was meant to be hidden.
* If the tracker loses the object, or reports low confidence, tracking stops at
  that point and reports how far it got. It never interpolates across a gap it
  did not observe, and never returns a partial result as though it were complete.

OpenCV is not a dependency of this tool. It is absent from the environment this
tool was developed against, so **this module's tracking path is unverified**. The
keyframe path it feeds is tested; the tracker itself is not. Prefer defining
keyframes by hand for anything that matters.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from .errors import DependencyError, RenderError
from .ffmpeg import FFmpegTools
from .geometry import Rect, align_even
from .inspect import extract_frames
from .plan import Keyframe
from .probe import MediaInfo
from .timecode import format_timecode

__all__ = ["opencv_available", "track_region", "TrackingResult", "DEFAULT_MARGIN_PERCENT"]

logger = logging.getLogger(__name__)

DEFAULT_MARGIN_PERCENT: Final[int] = 12
_DEFAULT_SAMPLE_FPS: Final[float] = 5.0
_MAX_SAMPLES: Final[int] = 300

_INSTALL_HINT: Final[str] = (
    "Automatic tracking needs OpenCV, which is not installed and is not a "
    "dependency of this tool.\n"
    "  Either install it:   uv pip install opencv-python\n"
    "  Or define the motion by hand, which is the recommended route:\n"
    "    video-redact add-keyframe <video> --id R1 --at 00:00:14.000 --pick\n"
    "  Hand-defined keyframes use the same, tested rendering path."
)


def opencv_available() -> bool:
    """Whether OpenCV can be imported."""
    try:
        import cv2  # noqa: F401, PLC0415 - probing availability
    except ImportError:
        return False
    return True


@dataclass(frozen=True, slots=True)
class TrackingResult:
    """A tracking proposal awaiting operator review."""

    keyframes: tuple[Keyframe, ...]
    complete: bool
    lost_at: float | None
    sample_count: int
    margin_percent: int

    @property
    def needs_review(self) -> bool:
        """Always true. Tracker output is a proposal, never a decision."""
        return True

    def describe(self) -> str:
        lines = [
            f"  {len(self.keyframes)} keyframe(s) proposed from {self.sample_count} sampled frame(s)",
            f"  boxes inflated by {self.margin_percent}% as a safety margin",
        ]
        if self.complete:
            lines.append("  the object was followed for the whole interval")
        else:
            at = format_timecode(self.lost_at) if self.lost_at is not None else "unknown"
            lines.append(
                f"  TRACKING LOST at {at}. Coverage beyond that point was NOT "
                f"produced. Extend the interval by hand, or use a static region "
                f"large enough to contain the whole movement."
            )
        return "\n".join(lines)


def _inflate(rect: Rect, percent: int, *, frame_width: int, frame_height: int) -> Rect:
    """Grow a rectangle by a percentage on each side, clamped to the frame."""
    pad_x = max(2, (rect.width * percent) // 100)
    pad_y = max(2, (rect.height * percent) // 100)
    x = max(0, rect.x - pad_x)
    y = max(0, rect.y - pad_y)
    right = min(frame_width, rect.right + pad_x)
    bottom = min(frame_height, rect.bottom + pad_y)
    grown = Rect(x=x, y=y, width=right - x, height=bottom - y)
    return align_even(grown, frame_width=frame_width, frame_height=frame_height)


def _create_tracker() -> Any:
    """Instantiate a CSRT tracker across OpenCV's several API generations."""
    import cv2  # noqa: PLC0415 - imported lazily, optional dependency

    for factory in (
        lambda: cv2.TrackerCSRT.create(),
        lambda: cv2.TrackerCSRT_create(),
        lambda: cv2.legacy.TrackerCSRT_create(),
    ):
        try:
            tracker = factory()
        except (AttributeError, cv2.error):
            continue
        if tracker is not None:
            return tracker
    raise DependencyError(
        "OpenCV is installed but provides no CSRT tracker. The opencv-python "
        "build may lack the tracking contrib modules. Define keyframes by hand "
        "instead."
    )


def track_region(
    tools: FFmpegTools,
    info: MediaInfo,
    initial: Rect,
    start: float,
    end: float,
    *,
    workspace: Path,
    sample_fps: float = _DEFAULT_SAMPLE_FPS,
    margin_percent: int = DEFAULT_MARGIN_PERCENT,
) -> TrackingResult:
    """Follow a region through an interval and propose keyframes.

    Args:
        initial: the operator's bounding box at ``start``.
        workspace: directory for extracted frames. Must be outside any Git tree.
        sample_fps: how many frames per second to track. Lower is faster and
            yields coarser motion.
        margin_percent: inflation applied to every proposed box.

    Returns:
        A proposal for operator review. Never applied automatically.

    Raises:
        DependencyError: OpenCV is unavailable.
        RenderError: frames could not be extracted, or the interval is unusable.
    """
    if not opencv_available():
        raise DependencyError(_INSTALL_HINT)

    import cv2  # noqa: PLC0415 - optional dependency, checked above

    if end <= start:
        raise RenderError(f"Tracking interval {start}-{end} is empty.")

    step = 1.0 / max(sample_fps, 0.5)
    count = int((end - start) / step) + 1
    if count > _MAX_SAMPLES:
        step = (end - start) / _MAX_SAMPLES
        count = _MAX_SAMPLES
        logger.warning(
            "Interval is long; reducing tracking sample rate to %.2f fps (%d frames).",
            1.0 / step, count,
        )

    timestamps = [start + step * index for index in range(count)]
    timestamps = [t for t in timestamps if t < info.duration]
    if len(timestamps) < 2:
        raise RenderError(
            "Interval is too short to track. Use a static region instead."
        )

    frames_dir = Path(workspace) / "tracking"
    logger.info(
        "Extracting %d frames for tracking (%s to %s)",
        len(timestamps), format_timecode(start), format_timecode(end),
    )
    frames = extract_frames(tools, info.path, timestamps, frames_dir)

    seed = align_even(
        initial.clamped(frame_width=info.display_width, frame_height=info.display_height),
        frame_width=info.display_width,
        frame_height=info.display_height,
    )

    first_image = cv2.imread(str(frames[0].path))
    if first_image is None:
        raise RenderError(f"OpenCV could not read the extracted frame {frames[0].path}")

    tracker = _create_tracker()
    tracker.init(first_image, (seed.x, seed.y, seed.width, seed.height))

    keyframes: list[Keyframe] = [
        Keyframe(
            time=frames[0].timestamp,
            rect=_inflate(
                seed, margin_percent,
                frame_width=info.display_width, frame_height=info.display_height,
            ),
        )
    ]
    lost_at: float | None = None

    for frame in frames[1:]:
        image = cv2.imread(str(frame.path))
        if image is None:
            lost_at = frame.timestamp
            logger.warning("Frame at %s unreadable; stopping tracking.", frame.label)
            break

        ok, box = tracker.update(image)
        if not ok:
            lost_at = frame.timestamp
            logger.warning(
                "Tracker lost the region at %s. Stopping rather than guessing.",
                frame.label,
            )
            break

        try:
            found = Rect(
                x=max(0, int(box[0])),
                y=max(0, int(box[1])),
                width=max(2, int(box[2])),
                height=max(2, int(box[3])),
            ).clamped(frame_width=info.display_width, frame_height=info.display_height)
        except Exception as exc:  # noqa: BLE001 - any bad box ends tracking
            lost_at = frame.timestamp
            logger.warning("Tracker returned an unusable box at %s: %s", frame.label, exc)
            break

        keyframes.append(
            Keyframe(
                time=frame.timestamp,
                rect=_inflate(
                    found, margin_percent,
                    frame_width=info.display_width, frame_height=info.display_height,
                ),
            )
        )

    complete = lost_at is None and len(keyframes) == len(frames)
    return TrackingResult(
        keyframes=tuple(keyframes),
        complete=complete,
        lost_at=lost_at,
        sample_count=len(frames),
        margin_percent=margin_percent,
    )

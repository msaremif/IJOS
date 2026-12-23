"""Inspection aids: exact frame extraction and a timestamped contact sheet.

Before anything is redacted the operator has to find the moments that need
redacting, and read coordinates off a real frame. This module produces both.

A note on the contact sheet's format. ffmpeg's ``tile`` filter can build a
tiled image, but labelling the tiles needs ``drawtext``, which requires
libfreetype and is absent from many Homebrew ffmpeg builds -- including the one
this tool was developed against. An unlabelled grid is not good enough, because
the whole purpose is to read a timestamp off a frame and type it into a plan.

So the sheet is a self-contained HTML page: thumbnails are embedded as data URIs
with their timestamps as real text. It needs no fonts, no ffmpeg features beyond
scaling, and no external resources, and it remains readable after the working
directory is deleted.
"""

from __future__ import annotations

import base64
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from .errors import RenderError, TimecodeError
from .ffmpeg import FFmpegTools, base_ffmpeg_argv, run_tool
from .probe import MediaInfo
from .timecode import format_timecode

__all__ = [
    "extract_frame",
    "extract_frames",
    "build_contact_sheet",
    "ExtractedFrame",
    "DEFAULT_SHEET_FRAMES",
]

logger = logging.getLogger(__name__)

DEFAULT_SHEET_FRAMES: Final[int] = 24
_THUMB_WIDTH: Final[int] = 480
_MAX_SHEET_FRAMES: Final[int] = 400


@dataclass(frozen=True, slots=True)
class ExtractedFrame:
    """One still, with the timestamp it was taken at."""

    timestamp: float
    path: Path

    @property
    def label(self) -> str:
        return format_timecode(self.timestamp)


def _safe_stem(timestamp: float) -> str:
    """Filename-safe timestamp, e.g. 14.200s -> '00-00-14.200'."""
    return format_timecode(timestamp).replace(":", "-")


def extract_frame(
    tools: FFmpegTools,
    source: Path,
    timestamp: float,
    destination: Path,
    *,
    width: int | None = None,
) -> ExtractedFrame:
    """Extract a single frame at ``timestamp`` as a PNG.

    ``-ss`` is placed *before* ``-i``. In current ffmpeg that performs an
    accurate seek (it seeks to the preceding keyframe then decodes forward and
    discards), so it is both fast and frame-accurate. Placing ``-ss`` after
    ``-i`` would decode the whole file up to that point, which on a long
    recording turns a contact sheet into a multi-minute wait.

    Frames are written as PNG. A lossy intermediate would blur exactly the small
    text the operator is trying to locate.

    Args:
        width: optional scale-to width, preserving aspect. Used for thumbnails.

    Raises:
        RenderError: extraction failed or produced no file.
    """
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    argv = base_ffmpeg_argv(tools, overwrite=True)
    argv += ["-ss", f"{timestamp:.6f}", "-i", str(source)]
    if width is not None:
        # -2 keeps the height even and the aspect ratio intact.
        argv += ["-vf", f"scale={int(width)}:-2:flags=bicubic"]
    argv += ["-frames:v", "1", "-an", "-sn", "-dn", "-update", "1", "-c:v", "png", str(destination)]

    run_tool(argv, timeout=180.0, check=True)

    if not destination.is_file() or destination.stat().st_size == 0:
        raise RenderError(
            f"No frame was produced at {format_timecode(timestamp)}. The timestamp "
            f"may be at or past the end of the video."
        )
    return ExtractedFrame(timestamp=timestamp, path=destination)


def extract_frames(
    tools: FFmpegTools,
    source: Path,
    timestamps: list[float],
    directory: Path,
    *,
    width: int | None = None,
) -> list[ExtractedFrame]:
    """Extract several frames, one ffmpeg call each.

    One call per frame rather than a single ``fps=`` pass, because each frame's
    timestamp is then exactly known rather than inferred from its index. The
    contact sheet's labels are what the operator types into a plan, so they must
    be right.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)

    frames: list[ExtractedFrame] = []
    for index, timestamp in enumerate(timestamps):
        target = directory / f"frame-{index:04d}-{_safe_stem(timestamp)}.png"
        try:
            frames.append(
                extract_frame(tools, source, timestamp, target, width=width)
            )
        except RenderError as exc:
            # A frame at the very end of the file can legitimately fail; skipping
            # it is better than abandoning the whole sheet. Never silent.
            logger.warning(
                "Skipping frame at %s: %s", format_timecode(timestamp), exc
            )
    if not frames:
        raise RenderError(
            "No frames could be extracted. The source may be unreadable or "
            "shorter than expected."
        )
    return frames


def sheet_timestamps(
    info: MediaInfo,
    *,
    count: int = DEFAULT_SHEET_FRAMES,
    start: float | None = None,
    end: float | None = None,
) -> list[float]:
    """Evenly spaced sample times across the media, or across a sub-range.

    Samples are pulled slightly inside the range at both ends. A sample at
    exactly 0.0 is often a black or partially-composed first frame, and one at
    exactly the duration frequently fails to decode at all.
    """
    lower = 0.0 if start is None else max(0.0, start)
    upper = info.duration if end is None else min(info.duration, end)

    if upper <= lower:
        raise TimecodeError(
            f"Inspection range {format_timecode(lower)}-{format_timecode(upper)} is "
            f"empty. The media is {format_timecode(info.duration)} long."
        )
    if count < 1:
        raise TimecodeError(f"Frame count must be at least 1, got {count}")
    if count > _MAX_SHEET_FRAMES:
        raise TimecodeError(
            f"Frame count {count} exceeds the {_MAX_SHEET_FRAMES} limit for one sheet. "
            f"Narrow the time range instead."
        )

    span = upper - lower
    if count == 1:
        return [lower + span / 2.0]

    # Half-step inset at each end.
    step = span / count
    return [lower + step * (index + 0.5) for index in range(count)]


_SHEET_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Contact sheet __NAME__</title>
<style>
  :root { color-scheme: dark light; }
  * { box-sizing: border-box; }
  body { margin: 0; padding: 20px; background: #14161a; color: #e8eaed;
         font: 14px -apple-system, BlinkMacSystemFont, sans-serif; }
  h1 { font-size: 16px; margin: 0 0 4px; }
  .meta { color: #9aa0a6; margin-bottom: 4px; }
  .warn { color: #ffab40; margin: 12px 0 20px; padding: 10px 12px;
          border: 1px solid #5c4a1f; border-radius: 6px; background: #241f14; }
  .grid { display: grid; gap: 14px;
          grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); }
  figure { margin: 0; background: #1b1e24; border: 1px solid #2c3038;
           border-radius: 6px; overflow: hidden; }
  img { width: 100%; height: auto; display: block; }
  figcaption { padding: 7px 10px; font: 13px ui-monospace, SFMono-Regular, Menlo, monospace;
               color: #cbd0d6; border-top: 1px solid #2c3038; }
  @media (prefers-color-scheme: light) {
    body { background: #fbfbfc; color: #1a1c1f; }
    .meta { color: #5c6266; }
    figure { background: #fff; border-color: #dcdfe3; }
    figcaption { color: #33373b; border-color: #dcdfe3; }
    .warn { background: #fff8e6; border-color: #e6cf95; color: #6b4f0a; }
  }
</style>
</head>
<body>
<h1>Contact sheet</h1>
<div class="meta">__NAME__ &middot; __DURATION__ &middot; __RESOLUTION__ displayed pixels &middot; __COUNT__ frames</div>
<div class="warn">These frames are unredacted stills of the source material.
Do not commit this file or share it. Timestamps below are the exact times each
frame was taken and can be pasted straight into a redaction plan.</div>
<div class="grid">
__TILES__
</div>
</body>
</html>
"""


def build_contact_sheet(
    tools: FFmpegTools,
    info: MediaInfo,
    destination: Path,
    *,
    count: int = DEFAULT_SHEET_FRAMES,
    start: float | None = None,
    end: float | None = None,
    thumb_width: int = _THUMB_WIDTH,
    frames_dir: Path | None = None,
) -> Path:
    """Build a self-contained, timestamped contact sheet as a local HTML file.

    Args:
        destination: path of the ``.html`` file to write.
        count: number of frames to sample.
        start: optional start of a denser sub-range.
        end: optional end of a denser sub-range.
        thumb_width: thumbnail width in pixels.
        frames_dir: where the intermediate PNGs go. Defaults to a directory
            beside the sheet.

    Returns:
        The path written.
    """
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    working = Path(frames_dir) if frames_dir is not None else destination.parent / "frames"

    timestamps = sheet_timestamps(info, count=count, start=start, end=end)
    frames = extract_frames(tools, info.path, timestamps, working, width=thumb_width)

    tiles: list[str] = []
    for frame in frames:
        encoded = base64.b64encode(frame.path.read_bytes()).decode("ascii")
        tiles.append(
            "<figure>"
            f'<img src="data:image/png;base64,{encoded}" alt="frame at {frame.label}">'
            f"<figcaption>{frame.label}</figcaption>"
            "</figure>"
        )

    span = ""
    if start is not None or end is not None:
        low = format_timecode(start or 0.0)
        high = format_timecode(end if end is not None else info.duration)
        span = f" (range {low}-{high})"

    page = (
        _SHEET_PAGE.replace("__TILES__", "\n".join(tiles))
        .replace("__NAME__", _escape(info.path.name))
        .replace("__DURATION__", format_timecode(info.duration) + span)
        .replace("__RESOLUTION__", f"{info.display_width}x{info.display_height}")
        .replace("__COUNT__", str(len(frames)))
    )
    destination.write_text(page, encoding="utf-8")
    logger.info("Contact sheet written: %s (%d frames)", destination, len(frames))
    return destination


def _escape(text: str) -> str:
    return (
        text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    )

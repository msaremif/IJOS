"""Reading a video's technical properties with ffprobe.

The subtle part is orientation. ffprobe reports a video stream's *coded*
dimensions, but modern ffmpeg autorotates during decode, so filters and
extracted frames both operate on the *displayed* frame. For portrait phone
footage recorded as 1920x1080 with a 90 degree rotation, the coded size is
1920x1080 while everything this tool draws on is 1080x1920.

Getting that backwards would place every redaction in the wrong position, so
display dimensions are computed once, here, and used everywhere else.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any

from .errors import ProbeError
from .ffmpeg import FFmpegTools, run_tool
from .timecode import format_timecode

__all__ = ["MediaInfo", "probe_media"]

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class MediaInfo:
    """Technical description of one input video."""

    path: Path
    duration: float
    coded_width: int
    coded_height: int
    rotation: int
    fps: float
    video_codec: str
    audio_codec: str | None
    pix_fmt: str | None
    nb_frames: int | None
    size_bytes: int
    container: str

    @property
    def display_width(self) -> int:
        """Frame width as a viewer sees it, after rotation."""
        return self.coded_height if self.rotation in (90, 270) else self.coded_width

    @property
    def display_height(self) -> int:
        """Frame height as a viewer sees it, after rotation."""
        return self.coded_width if self.rotation in (90, 270) else self.coded_height

    @property
    def has_audio(self) -> bool:
        return self.audio_codec is not None

    @property
    def is_rotated(self) -> bool:
        return self.rotation % 360 != 0

    def summary(self) -> str:
        lines = [
            f"  file       {self.path}",
            f"  size       {self.size_bytes / 1_048_576:.1f} MiB ({self.container})",
            f"  duration   {format_timecode(self.duration)}",
            f"  displayed  {self.display_width}x{self.display_height}",
            f"  frame rate {self.fps:.3f} fps",
            f"  video      {self.video_codec}" + (f" / {self.pix_fmt}" if self.pix_fmt else ""),
            f"  audio      {self.audio_codec or 'none'}",
        ]
        if self.is_rotated:
            lines.append(
                f"  rotation   {self.rotation} degrees "
                f"(coded {self.coded_width}x{self.coded_height}; "
                f"use displayed coordinates above)"
            )
        return "\n".join(lines)


def probe_media(tools: FFmpegTools, path: Path) -> MediaInfo:
    """Describe a media file.

    Raises:
        ProbeError: ffprobe failed, produced unreadable output, or the file has
            no usable video stream.
    """
    path = Path(path)
    argv = [
        str(tools.ffprobe),
        "-v", "error",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    result = run_tool(argv, timeout=120.0, check=False)
    if not result.ok:
        raise ProbeError(
            f"ffprobe could not read {path.name}.\n{result.stderr_tail(10)}\n"
            f"The file may be corrupt, or not a media file."
        )

    try:
        data: Any = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise ProbeError(f"ffprobe returned output that is not JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ProbeError("ffprobe returned an unexpected structure")

    streams = data.get("streams") or []
    fmt = data.get("format") or {}

    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    if video is None:
        raise ProbeError(
            f"{path.name} contains no video stream. This tool redacts video "
            f"regions; an audio-only file has nothing to cover."
        )
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)

    coded_width = _positive_int(video.get("width"), "video width", path)
    coded_height = _positive_int(video.get("height"), "video height", path)
    duration = _read_duration(fmt, video, path)
    rotation = _read_rotation(video)
    fps = _read_fps(video)

    nb_frames_raw = video.get("nb_frames")
    nb_frames: int | None = None
    if isinstance(nb_frames_raw, str) and nb_frames_raw.isdigit():
        nb_frames = int(nb_frames_raw)
    elif isinstance(nb_frames_raw, int):
        nb_frames = nb_frames_raw

    try:
        size_bytes = int(fmt.get("size") or path.stat().st_size)
    except (TypeError, ValueError, OSError):
        size_bytes = 0

    info = MediaInfo(
        path=path,
        duration=duration,
        coded_width=coded_width,
        coded_height=coded_height,
        rotation=rotation,
        fps=fps,
        video_codec=str(video.get("codec_name") or "unknown"),
        audio_codec=str(audio.get("codec_name")) if audio is not None else None,
        pix_fmt=str(video["pix_fmt"]) if video.get("pix_fmt") else None,
        nb_frames=nb_frames,
        size_bytes=size_bytes,
        container=str(fmt.get("format_name") or "unknown"),
    )

    if info.is_rotated:
        logger.info(
            "Source carries %d degree rotation metadata; using displayed frame "
            "%dx%d for all coordinates.",
            info.rotation, info.display_width, info.display_height,
        )
    return info


def _positive_int(value: Any, label: str, path: Path) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ProbeError(f"{path.name}: ffprobe reported an unusable {label}: {value!r}")
    return value


def _read_duration(fmt: dict[str, Any], video: dict[str, Any], path: Path) -> float:
    """Prefer the container duration, falling back to the video stream's."""
    for source in (fmt.get("duration"), video.get("duration")):
        try:
            duration = float(source)
        except (TypeError, ValueError):
            continue
        if duration > 0.0:
            return duration
    raise ProbeError(
        f"{path.name}: ffprobe reported no usable duration. The file may be "
        f"truncated or still being written."
    )


def _read_rotation(video: dict[str, Any]) -> int:
    """Extract rotation, normalised to one of 0, 90, 180, 270.

    Two sources exist and both are still encountered in the wild: the display
    matrix in ``side_data_list`` (current) and a ``rotate`` tag (legacy). The
    display matrix reports the angle the *decoder* should apply, which is the
    negative of the tag convention, so both are normalised into the clockwise
    display rotation.
    """
    raw: float | None = None

    for side_data in video.get("side_data_list") or []:
        if not isinstance(side_data, dict):
            continue
        if "rotation" in side_data:
            try:
                raw = float(side_data["rotation"])
            except (TypeError, ValueError):
                continue
            break

    if raw is None:
        tag = (video.get("tags") or {}).get("rotate")
        if tag is not None:
            try:
                raw = float(tag)
            except (TypeError, ValueError):
                raw = None
        # A display-matrix angle is negated relative to the legacy tag.
        if raw is not None:
            raw = -raw

    if raw is None:
        return 0

    normalised = int(round(-raw)) % 360
    if normalised not in (0, 90, 180, 270):
        # Non-right-angle rotation is rare and cannot be represented as a simple
        # dimension swap; treat as unrotated and let the operator see the frames.
        logger.warning(
            "Source reports a %s degree rotation, which is not a right angle. "
            "Treating the frame as unrotated. Verify positions on an extracted "
            "frame before rendering.",
            normalised,
        )
        return 0
    return normalised


def _read_fps(video: dict[str, Any]) -> float:
    """Read the frame rate, preferring the average over the nominal rate."""
    for key in ("avg_frame_rate", "r_frame_rate"):
        value = video.get(key)
        if not isinstance(value, str) or "/" not in value:
            continue
        try:
            fraction = Fraction(value)
        except (ValueError, ZeroDivisionError):
            continue
        if fraction > 0:
            return float(fraction)
    logger.warning("Could not determine frame rate; assuming 25 fps for frame stepping.")
    return 25.0

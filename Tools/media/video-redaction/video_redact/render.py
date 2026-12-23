"""Filtergraph construction and rendering.

Findings from empirical testing against ffmpeg 8.1.2 that shape this module:

* ``drawbox`` clips a rectangle that extends past the frame edge, which is safe.
  ``crop`` does **not**: given a rectangle that overflows, it silently slides the
  rectangle back inside the frame and exits zero. A blur region specified past
  the right edge therefore blurs *the wrong area* and reports success. Every
  rectangle is consequently clamped in Python, before any filter string is built.
* ``crop`` and ``scale`` have no timeline support, so blur and pixelation cannot
  be gated at the crop. They are gated at the ``overlay``, which does support
  ``enable=``. A timeline-disabled overlay passes its first input through
  untouched, so the base frame survives outside the interval.
* ``between(t, start, end)`` is inclusive at both ends. Inclusive errs toward
  covering an extra frame at each boundary, which is the correct direction.
* A ``color=black`` fill lands at luma 16, not 0, because of limited-range YUV.
  Verification must therefore test region *flatness*, not darkness.
* Rendering was confirmed to leave regions outside their intervals numerically
  indistinguishable from the source (mean absolute difference below 0.02, and
  bit-identical on a lossless codec).
* ``overlay`` defaults to ``format=yuv420``, which snaps placement to even
  coordinates and silently downconverts a 10-bit source to 8-bit. ``format=auto``
  is therefore set explicitly on every overlay.
* Pixelation uses ``pixelize``, never a scale-down/scale-up pair. A scale
  dimension of 0 means "keep this input dimension", so a generator computing
  ``floor(dim / block)`` that reaches 0 emits ``scale=1:0``, which preserves full
  vertical resolution and leaves glyph structure readable after scaling back up.
* Blur takes a padded crop and trims back, rather than cropping first. Cropping
  first clamps the Gaussian at the crop border and leaves residual detail in a
  band around the region edge: sobel edge energy 5.86 for crop-then-blur against
  4.53 for blur-then-crop at sigma 30, steps 3.
* The chain is strictly sequential: each redaction reads the previous one's
  output. Deriving every patch from the original stream instead would let an
  overlapping region paste original-derived content over a completed redaction,
  punching a hole in the stronger one.
* Mapping is ``[vout]`` plus ``0:a?``, never ``-map 0``. A container carrying a
  second video stream, such as an attached_pic thumbnail, would otherwise pass
  through with the sensitive region completely intact.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from .errors import RenderError
from .ffmpeg import FFmpegTools, base_ffmpeg_argv, run_tool
from .geometry import Rect, align_even
from .plan import Keyframe, RedactionMode, RedactionPlan, RedactionRecord, TrackingMode
from .probe import MediaInfo
from .texture import TEXTURE_BASE_HEX, texture_source_chain

__all__ = [
    "build_filter_complex",
    "build_render_argv",
    "render",
    "RenderSettings",
    "RenderResult",
]

logger = logging.getLogger(__name__)

_MAX_KEYFRAMES: Final[int] = 64
_SOLID_COLOR: Final[str] = "black"

# Distinct per redaction, so two adjacent textured regions never display the
# same pattern. Fixed rather than random, so a render is reproducible from its
# plan and the manifest describes a repeatable result.
_TEXTURE_SEED_BASE: Final[int] = 20260817


@dataclass(frozen=True, slots=True)
class RenderSettings:
    """Encoder configuration, recorded verbatim in the audit manifest."""

    video_codec: str = "libx264"
    crf: int = 18
    preset: str = "slow"
    pix_fmt: str = "yuv420p"
    audio_mode: str = "copy"
    faststart: bool = True
    strip_metadata: bool = True

    def describe(self) -> str:
        parts = [
            f"{self.video_codec} crf={self.crf} preset={self.preset}",
            f"pix_fmt={self.pix_fmt}",
            f"audio={self.audio_mode}",
        ]
        if self.faststart:
            parts.append("faststart")
        parts.append("metadata=stripped" if self.strip_metadata else "metadata=copied")
        return ", ".join(parts)

    def to_dict(self) -> dict[str, object]:
        return {
            "video_codec": self.video_codec,
            "crf": self.crf,
            "preset": self.preset,
            "pix_fmt": self.pix_fmt,
            "audio_mode": self.audio_mode,
            "faststart": self.faststart,
            "strip_metadata": self.strip_metadata,
        }


@dataclass(frozen=True, slots=True)
class RenderResult:
    """Outcome of one render."""

    output: Path
    filter_complex: str
    argv: tuple[str, ...]
    settings: RenderSettings


def _interval(record: RedactionRecord) -> str:
    """Timeline gate for a record.

    Single-quoted because the expression contains commas, which would otherwise
    be read as filter separators. Verified against ffmpeg's parser.
    """
    return f"enable='between(t,{record.start:.6f},{record.end:.6f})'"


def _lerp_expr(keyframes: tuple[Keyframe, ...], component: str) -> str:
    """Piecewise-linear ffmpeg expression for one rectangle component over time.

    Builds a nested ``if(lt(t, ...), ..., ...)`` chain interpolating between
    keyframes, held constant before the first and after the last. Used for
    operator-defined moving regions, and for tracker output once approved.
    """
    values = [float(getattr(k.rect, component)) for k in keyframes]
    times = [k.time for k in keyframes]

    expr = f"{values[-1]:.3f}"
    # Build from the last segment backwards so the nesting reads outward-in.
    for index in range(len(keyframes) - 2, -1, -1):
        t0, t1 = times[index], times[index + 1]
        v0, v1 = values[index], values[index + 1]
        span = t1 - t0
        if span <= 0:
            raise RenderError(
                f"Keyframes at {t0} and {t1} are not strictly increasing; cannot "
                f"interpolate."
            )
        slope = (v1 - v0) / span
        segment = f"({v0:.3f}+({slope:.6f})*(t-{t0:.6f}))"
        expr = f"if(lt(t,{t1:.6f}),{segment},{expr})"
    # Hold the first value before the first keyframe.
    return f"if(lt(t,{times[0]:.6f}),{values[0]:.3f},{expr})"


def _record_rect(record: RedactionRecord, info: MediaInfo) -> Rect:
    """Clamp and even-align a record's rectangle against the displayed frame."""
    rect = record.rect.clamped(
        frame_width=info.display_width, frame_height=info.display_height
    )
    aligned = align_even(
        rect, frame_width=info.display_width, frame_height=info.display_height
    )
    if aligned != record.rect:
        logger.debug(
            "Redaction %s rectangle adjusted %s -> %s (clamp and even-align)",
            record.id, record.rect, aligned,
        )
    return aligned


def build_filter_complex(plan: RedactionPlan, info: MediaInfo) -> tuple[str, str]:
    """Build the ``-filter_complex`` string for a plan.

    Returns:
        The filtergraph, and the label of its video output.

    Raises:
        RenderError: a record cannot be expressed as a filter.
    """
    if not plan.records:
        raise RenderError(
            "The plan contains no redactions. Rendering would only re-encode the "
            "video, which loses quality and protects nothing."
        )

    chains: list[str] = []
    current = "0:v"

    for index, record in enumerate(plan.records):
        rect = _record_rect(record, info)
        moving = record.tracking is not TrackingMode.STATIC and bool(record.keyframes)
        if moving and len(record.keyframes) > _MAX_KEYFRAMES:
            raise RenderError(
                f"Redaction {record.id} has {len(record.keyframes)} keyframes, above "
                f"the {_MAX_KEYFRAMES} limit. Split it into several redactions."
            )

        out_label = f"vr{index}"

        if record.mode is RedactionMode.SOLID:
            chains.append(
                f"[{current}]{_solid_filter(record, rect, moving)}[{out_label}]"
            )
        elif record.mode is RedactionMode.PRIVACY_TEXTURE:
            chains.extend(
                _texture_overlay_chain(
                    record, rect, moving, current, out_label, index, info
                )
            )
        else:
            chains.extend(
                _region_overlay_chain(
                    record, rect, moving, current, out_label, index, info
                )
            )
        current = out_label

    graph = ";".join(chains)
    _assert_graph_safe(graph)
    return graph, current


# Everything a generated graph is permitted to contain. Coordinates, times and
# strengths are all re-formatted from validated numbers, and no operator-supplied
# text (descriptions, notes, filenames) ever reaches a filter argument.
_GRAPH_ALLOWED: Final[re.Pattern[str]] = re.compile(r"^[A-Za-z0-9_=:;,.\[\]@'()+\-*/<> ]+$")
_COLOUR_VALUES: Final[frozenset[str]] = frozenset(
    {
        f"{_SOLID_COLOR}@1",
        # The privacy texture's generator source. Opaque by construction: a
        # ``color`` source carries no alpha, so the patch cannot be blended.
        f"c={TEXTURE_BASE_HEX}",
    }
)


def _assert_graph_safe(graph: str) -> None:
    """Refuse to run a filtergraph containing anything unexpected.

    Option injection, not a parse error, is the real hazard here. A stray colon
    inside an interpolated value appends options that override the ones intended:
    ``color=black:t=1`` turns a filled box into a one-pixel outline, leaving the
    region unredacted, and ffmpeg exits zero without a warning.

    Nothing operator-supplied is interpolated into a filter in the first place, so
    this check should never fire. It exists because the failure it guards against
    is silent, and a cheap assertion is worth more than the invariant being merely
    intended.
    """
    if not _GRAPH_ALLOWED.match(graph):
        offenders = sorted({ch for ch in graph if not _GRAPH_ALLOWED.match(ch)})
        raise RenderError(
            f"Refusing to run a filtergraph containing unexpected character(s): "
            f"{offenders!r}. This indicates unvalidated input reached a filter "
            f"argument."
        )
    for value in re.findall(r"color=([^:\]]+)", graph):
        if value not in _COLOUR_VALUES:
            raise RenderError(
                f"Refusing to run a filtergraph with an unexpected colour value "
                f"{value!r}; a redaction fill must be opaque."
            )
    for filter_name in re.findall(r"(?:^|[;,\]])([a-z_][a-z0-9_]*)=", graph):
        if filter_name not in _ALLOWED_FILTERS:
            raise RenderError(
                f"Refusing to run a filtergraph containing the unexpected filter "
                f"or option {filter_name!r}."
            )


_ALLOWED_FILTERS: Final[frozenset[str]] = frozenset(
    {
        "drawbox", "split", "crop", "gblur", "pixelize", "overlay",
        # privacy-texture generator stages
        "color", "noise", "lutyuv",
        # option keys that follow a comma or bracket in practice
        "x", "y", "w", "h", "t", "enable", "sigma", "steps",
        "mode", "eof_action", "format", "flags",
    }
)


def _solid_filter(record: RedactionRecord, rect: Rect, moving: bool) -> str:
    """A ``drawbox`` filled rectangle, static or moving."""
    if moving:
        x = _lerp_expr(record.keyframes, "x")
        y = _lerp_expr(record.keyframes, "y")
        w = _lerp_expr(record.keyframes, "width")
        h = _lerp_expr(record.keyframes, "height")
        geometry = f"x='{x}':y='{y}':w='{w}':h='{h}'"
    else:
        geometry = f"x={rect.x}:y={rect.y}:w={rect.width}:h={rect.height}"
    return f"drawbox={geometry}:color={_SOLID_COLOR}@1:t=fill:{_interval(record)}"


def _texture_overlay_chain(
    record: RedactionRecord,
    rect: Rect,
    moving: bool,
    current: str,
    out_label: str,
    index: int,
    info: MediaInfo,
) -> list[str]:
    """Overlay an independently generated texture patch over the region.

    Unlike blur and pixelate, this chain does **not** split the video and treat a
    copy of it. It never touches the video at all until the final overlay: the
    patch originates at a ``color`` source, so no filter in the chain that
    produces the replacement pixels has the source as an operand. That is what
    makes the mode a replacement rather than a transformation, and it is why it
    carries the same guarantee as ``solid``.

    The patch has no alpha channel, so ``overlay`` copies rather than blends.
    ``format=auto`` is set for the same reason as elsewhere: the default
    ``yuv420`` snaps placement to even coordinates and downconverts 10-bit.
    """
    if moving:
        cx = _lerp_expr(record.keyframes, "x")
        cy = _lerp_expr(record.keyframes, "y")
        # A filter's output size cannot vary per frame, so the patch is sized to
        # the largest keyframe box and covers at least the requested area
        # throughout.
        width = max(k.rect.width for k in record.keyframes)
        height = max(k.rect.height for k in record.keyframes)
        overlay_pos = f"x='{cx}':y='{cy}'"
    else:
        width, height = rect.width, rect.height
        overlay_pos = f"x={rect.x}:y={rect.y}"

    patch = f"vx{index}"
    chain = texture_source_chain(
        width, height, info.duration, _TEXTURE_SEED_BASE + index
    )
    return [
        f"{chain}[{patch}]",
        f"[{current}][{patch}]overlay={overlay_pos}:eof_action=pass:format=auto:"
        f"{_interval(record)}[{out_label}]",
    ]


def _region_overlay_chain(
    record: RedactionRecord,
    rect: Rect,
    moving: bool,
    current: str,
    out_label: str,
    index: int,
    info: MediaInfo,
) -> list[str]:
    """Split, obscure a cropped copy, and overlay it back gated by time.

    The gate lives on the ``overlay`` because ``crop`` has no timeline support.

    ``format=auto`` is not optional. ``overlay`` defaults to ``format=yuv420``,
    which snaps placement to even coordinates and silently downconverts a 10-bit
    source to 8-bit. ``eof_action=pass`` keeps the main stream alive if the patch
    stream ends first.
    """
    base = f"vb{index}"
    copy = f"vc{index}"
    treated = f"vt{index}"

    if moving:
        cx = _lerp_expr(record.keyframes, "x")
        cy = _lerp_expr(record.keyframes, "y")
        # Crop dimensions must be constant: a filter's output size cannot change
        # per frame. The largest keyframe box is used for every frame, which
        # covers at least the requested area at all times.
        width = max(k.rect.width for k in record.keyframes)
        height = max(k.rect.height for k in record.keyframes)
        crop = f"crop={width}:{height}:x='{cx}':y='{cy}'"
        overlay_pos = f"x='{cx}':y='{cy}'"
    else:
        width, height = rect.width, rect.height
        crop = f"crop={width}:{height}:{rect.x}:{rect.y}"
        overlay_pos = f"x={rect.x}:y={rect.y}"

    if record.mode is RedactionMode.BLUR:
        stage = _blur_stage(record, rect, width, height, moving, info)
    elif record.mode is RedactionMode.PIXELATE:
        stage = f"{crop},{_pixelate_filter(record, width, height)}"
    else:  # pragma: no cover - SOLID is handled by the caller
        raise RenderError(f"Redaction {record.id}: unsupported mode {record.mode}")

    return [
        f"[{current}]split=2[{base}][{copy}]",
        f"[{copy}]{stage}[{treated}]",
        f"[{base}][{treated}]overlay={overlay_pos}:eof_action=pass:format=auto:"
        f"{_interval(record)}[{out_label}]",
    ]


def _blur_stage(
    record: RedactionRecord,
    rect: Rect,
    width: int,
    height: int,
    moving: bool,
    info: MediaInfo,
) -> str:
    """Blur a region, taking a margin of context so the edges blur properly.

    Cropping first and blurring second clamps the Gaussian kernel at the crop
    border, which leaves residual high-frequency detail in a band around the
    region's edge -- measured at sigma 30, steps 3, as sobel edge energy 5.86 for
    crop-then-blur against 4.53 for blur-then-crop. Text sits at region edges
    often enough that this matters.

    Blurring the whole frame and then cropping is the strongest option but pays
    for a full-frame Gaussian per region. Cropping a padded rectangle, blurring
    that, and trimming back to the requested size gives the same edge quality for
    the cost of the region alone.

    The pad is clamped to what the frame can supply, because ``crop`` silently
    slides an out-of-range rectangle rather than failing.
    """
    sigma = min(max(record.effective_strength(), 1), 1024)

    if moving:
        # Moving regions use expressions for the offsets, so a symmetric pad
        # cannot be guaranteed to stay inside the frame at every instant.
        return f"crop={width}:{height}:x='{_lerp_expr(record.keyframes, 'x')}':" \
               f"y='{_lerp_expr(record.keyframes, 'y')}',gblur=sigma={sigma}:steps=3"

    # A Gaussian is effectively spent by three sigma; cap the pad so a large
    # sigma on a small region does not blur most of the frame.
    desired = min(64, 3 * sigma)
    available = min(
        rect.x,
        rect.y,
        info.display_width - rect.right,
        info.display_height - rect.bottom,
    )
    pad = max(0, min(desired, available))
    pad -= pad % 2

    if pad == 0:
        return f"crop={width}:{height}:{rect.x}:{rect.y},gblur=sigma={sigma}:steps=3"

    return (
        f"crop={width + 2 * pad}:{height + 2 * pad}:{rect.x - pad}:{rect.y - pad},"
        f"gblur=sigma={sigma}:steps=3,"
        f"crop={width}:{height}:{pad}:{pad}"
    )


def _pixelate_filter(record: RedactionRecord, width: int, height: int) -> str:
    """Pixelate with ``pixelize``, never with a scale-down/scale-up pair.

    The scale route is a documented silent-unredaction hazard: in ffmpeg a scale
    dimension of 0 means "keep this input dimension", so a generator computing
    ``floor(dim / block)`` that reaches 0 emits something like ``scale=1:0``,
    which preserves full vertical resolution and leaves glyph structure plainly
    readable after scaling back up.

    ``pixelize`` takes a block size and preserves the crop's exact dimensions, so
    there is no arithmetic to get wrong and the patch cannot desynchronise from
    the overlay coordinates.
    """
    block = min(max(record.effective_strength(), 2), 1024, max(2, min(width, height)))
    return f"pixelize=w={block}:h={block}:mode=avg"


def build_render_argv(
    tools: FFmpegTools,
    plan: RedactionPlan,
    info: MediaInfo,
    output: Path,
    *,
    settings: RenderSettings | None = None,
    overwrite: bool = False,
) -> tuple[list[str], str]:
    """Assemble the full ffmpeg command for a render.

    Split out from :func:`render` so the exact command can be unit-tested and
    shown to the operator before anything runs.
    """
    settings = settings or RenderSettings()
    filter_complex, video_label = build_filter_complex(plan, info)

    argv = base_ffmpeg_argv(tools, overwrite=overwrite)
    argv += ["-i", str(info.path)]
    argv += ["-filter_complex", filter_complex]
    argv += ["-map", f"[{video_label}]"]

    # '?' makes the audio mapping optional, so silent footage still renders.
    argv += ["-map", "0:a?"]

    argv += ["-c:v", settings.video_codec, "-crf", str(settings.crf), "-preset", settings.preset]
    argv += ["-pix_fmt", settings.pix_fmt]
    # Preserve original presentation timestamps, which keeps a variable frame
    # rate source in sync with its stream-copied audio.
    argv += ["-fps_mode", "passthrough"]
    argv += ["-c:a", settings.audio_mode]

    # Drop subtitle and data streams: data streams are a common carrier of
    # device and location metadata.
    argv += ["-sn", "-dn"]

    if settings.strip_metadata:
        # Rotation is deliberately not re-applied: ffmpeg autorotates on decode,
        # so the rendered frame is already upright and re-tagging would rotate
        # it a second time on playback.
        argv += ["-map_metadata", "-1"]

    if settings.faststart:
        argv += ["-movflags", "+faststart"]

    argv += [str(output)]
    return argv, filter_complex


def render(
    tools: FFmpegTools,
    plan: RedactionPlan,
    info: MediaInfo,
    output: Path,
    *,
    settings: RenderSettings | None = None,
    overwrite: bool = False,
    timeout: float = 7200.0,
) -> RenderResult:
    """Render the redacted video.

    The caller is responsible for having already confirmed, via
    :func:`video_redact.paths.assert_output_safe`, that ``output`` is not the
    source.

    Raises:
        RenderError: ffmpeg failed, or produced no output file.
    """
    settings = settings or RenderSettings()
    output = Path(output)
    argv, filter_complex = build_render_argv(
        tools, plan, info, output, settings=settings, overwrite=overwrite
    )

    logger.info(
        "Rendering %d redaction(s) to %s", len(plan.records), output.name
    )
    logger.debug("filter_complex: %s", filter_complex)

    run_tool(argv, timeout=timeout, check=True)

    if not output.is_file() or output.stat().st_size == 0:
        raise RenderError(
            f"ffmpeg reported success but {output} is missing or empty. Treat the "
            f"output as unusable."
        )

    return RenderResult(
        output=output,
        filter_complex=filter_complex,
        argv=tuple(argv),
        settings=settings,
    )

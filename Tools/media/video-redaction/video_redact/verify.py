"""Post-render verification.

The governing rule is that a zero exit status from ffmpeg proves nothing. A
filtergraph can be syntactically perfect, encode cleanly, and still leave a
region exposed -- for instance because ``crop`` silently slid an out-of-bounds
rectangle somewhere else in the frame.

So verification measures the actual pixels of the actual output.

Coverage is measured per frame, over every frame of a redaction's interval, and
gated on the **maximum** PSNR against the source -- the least-changed frame.
Measurement showed why the average is useless: a box present for only the first
third of its interval averaged 13.4 dB, indistinguishable from a perfect
redaction, while its per-frame maximum was 66.4 dB.

Calibration against ffmpeg 8.1.2, region PSNR in dB (lower means more changed):

    region state                        worst frame in interval
    covered, solid                       8.8
    covered, pixelated                  16.3
    covered, blurred (weakest pass)     24.7
    ---- gate at 40 dB ----
    phantom region, never applied       60.1
    redaction lapsing mid-interval      66.4
    no redaction at all                  inf

Worst pass 24.7 against best failure 60.1, so the gate sits in a wide empty gap.

Two asymmetries are deliberate:

* A solid fill is additionally verified by *flatness* of the output region.
  Covering an already-black region changes nothing, and a difference test alone
  would report that correct redaction as a failure.
* A region covered outside its requested interval is a warning, never a failure.
  Covering too much is a cosmetic defect; covering too little is a disclosure.

One honest limitation: 4 KB of randomised bytes inside an mp4's mdat box was not
detected by any ffmpeg-only check -- no diagnostics, exit zero, full frame count
-- while genuinely corrupting pixels. Hash the output after writing and re-verify
before publishing.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Final

from .errors import VerificationError
from .ffmpeg import FFmpegTools, base_ffmpeg_argv, run_tool, run_tool_bytes
from .geometry import Rect
from .plan import RedactionMode, RedactionPlan, RedactionRecord
from .probe import MediaInfo, probe_media
from .texture import (
    CHROMA_DEVIATION_MAX,
    LUMA_BAND_HI,
    LUMA_BAND_LO,
    MIN_TEXTURE_SPREAD,
    SOURCE_CORRELATION_MAX,
)
from .timecode import format_timecode

__all__ = [
    "verify_output",
    "VerificationReport",
    "Finding",
    "Status",
    "build_verification_sheet",
]

logger = logging.getLogger(__name__)

# Per-frame PSNR of a region against the source, in dB. Lower means more
# changed, so a covered region must stay BELOW the gate on every frame.
# Calibration: correct solid 8.8, pixelate 16.3, blur 24.7; mid-interval lapse
# 66.4, phantom region 60.1, no redaction inf.
_REGION_MAX_PSNR: Final[float] = 40.0
_REGION_UNCERTAIN_PSNR: Final[float] = 48.0
_PSNR_IDENTICAL: Final[float] = 1000.0
_FLAT_MAX: Final[float] = 12.0
_CLEAN_MAX: Final[float] = 6.0
_SYNC_TOLERANCE: Final[float] = 0.25
_OUTLINE_COLOR: Final[str] = "yellow"


class Status(StrEnum):
    """Outcome of one check."""

    PASS = "pass"
    WARN = "warn"
    UNCERTAIN = "uncertain"
    FAIL = "fail"

    @property
    def blocks_success(self) -> bool:
        """Whether this status means the run must not be reported as successful."""
        return self in (Status.UNCERTAIN, Status.FAIL)


@dataclass(frozen=True, slots=True)
class Finding:
    """One verification result."""

    check: str
    status: Status
    detail: str
    redaction_id: str | None = None
    measurements: dict[str, float] = field(default_factory=dict)

    def render(self) -> str:
        scope = f"[{self.redaction_id}] " if self.redaction_id else ""
        marker = {
            Status.PASS: "pass",
            Status.WARN: "warn",
            Status.UNCERTAIN: "REVIEW",
            Status.FAIL: "FAIL",
        }[self.status]
        return f"  {marker:6}  {scope}{self.check}: {self.detail}"


@dataclass(slots=True)
class VerificationReport:
    """Everything measured about one rendered output."""

    output: Path
    findings: list[Finding] = field(default_factory=list)
    sheet: Path | None = None

    def add(self, finding: Finding) -> None:
        self.findings.append(finding)

    @property
    def failures(self) -> list[Finding]:
        return [f for f in self.findings if f.status is Status.FAIL]

    @property
    def needs_review(self) -> list[Finding]:
        return [f for f in self.findings if f.status is Status.UNCERTAIN]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.status is Status.WARN]

    @property
    def ok(self) -> bool:
        """True only when nothing failed and nothing needs review."""
        return not any(f.status.blocks_success for f in self.findings)

    def summary(self) -> str:
        counts = {status: 0 for status in Status}
        for finding in self.findings:
            counts[finding.status] += 1
        verdict = "VERIFIED" if self.ok else "NOT VERIFIED"
        return (
            f"{verdict}: {counts[Status.PASS]} passed, {counts[Status.WARN]} warning(s), "
            f"{counts[Status.UNCERTAIN]} needing review, {counts[Status.FAIL]} failed"
        )

    def render(self) -> str:
        lines = [self.summary()]
        order = (Status.FAIL, Status.UNCERTAIN, Status.WARN, Status.PASS)
        for status in order:
            for finding in self.findings:
                if finding.status is status:
                    lines.append(finding.render())
        return "\n".join(lines)


def _parse_metadata(stdout: str) -> dict[str, float]:
    """Read ``lavfi.signalstats.*`` values from a ``metadata=print`` dump."""
    values: dict[str, float] = {}
    for line in stdout.splitlines():
        line = line.strip()
        if "=" not in line or not line.startswith("lavfi."):
            continue
        key, _, raw = line.partition("=")
        try:
            values[key.rsplit(".", 1)[-1]] = float(raw)
        except ValueError:
            continue
    return values


def _region_stats(
    tools: FFmpegTools, path: Path, timestamp: float, rect: Rect
) -> dict[str, float]:
    """Luma statistics for one rectangle of one frame."""
    argv = base_ffmpeg_argv(tools, overwrite=True)
    argv += [
        "-ss", f"{timestamp:.6f}",
        "-i", str(path),
        "-frames:v", "1",
        "-an", "-sn", "-dn",
        "-vf",
        f"crop={rect.width}:{rect.height}:{rect.x}:{rect.y},"
        f"signalstats,metadata=print:file=-",
        "-f", "null", "-",
    ]
    result = run_tool(argv, timeout=120.0, check=False)
    stats = _parse_metadata(result.stdout)
    if not stats:
        raise VerificationError(
            f"Could not measure region {rect} at {format_timecode(timestamp)} in "
            f"{path.name}. Verification cannot be completed, so the output must "
            f"not be treated as verified."
        )
    return stats


def _region_difference(
    tools: FFmpegTools, source: Path, output: Path, timestamp: float, rect: Rect
) -> float:
    """Mean absolute luma difference of one rectangle between two files.

    Both files are seeked to the same timestamp, the rectangle is cropped from
    each, and the frames are subtracted. This is the measurement that detects a
    redaction which did not actually apply.
    """
    crop = f"crop={rect.width}:{rect.height}:{rect.x}:{rect.y}"
    argv = base_ffmpeg_argv(tools, overwrite=True)
    argv += [
        "-ss", f"{timestamp:.6f}", "-i", str(source),
        "-ss", f"{timestamp:.6f}", "-i", str(output),
        "-filter_complex",
        f"[0:v]{crop},format=gray[a];[1:v]{crop},format=gray[b];"
        f"[a][b]blend=difference,signalstats,metadata=print:file=-",
        "-frames:v", "1",
        "-f", "null", "-",
    ]
    result = run_tool(argv, timeout=180.0, check=False)
    stats = _parse_metadata(result.stdout)
    if "YAVG" not in stats:
        raise VerificationError(
            f"Could not compare region {rect} at {format_timecode(timestamp)} "
            f"between source and output. Verification is incomplete."
        )
    return stats["YAVG"]


def _interval_psnr(
    tools: FFmpegTools, source: Path, output: Path, record: RedactionRecord
) -> tuple[float, float, int]:
    """Per-frame PSNR of one region, over every frame of its interval.

    Returns ``(max, min, frame_count)``. The **maximum** is the figure that
    matters: it is the least-changed frame in the interval, so it catches a
    redaction that lapses partway through. Measurement showed why the average is
    useless here -- a box present for only the first third of its interval
    averaged 13.4 dB, indistinguishable from a perfect redaction, while its
    per-frame maximum was 66.4 dB.

    ``trim`` plus ``setpts`` restricts the comparison to the interval, and both
    inputs are trimmed identically because the ``psnr`` filter pairs frames by
    order, not by timestamp.
    """
    crop = f"crop={record.rect.width}:{record.rect.height}:{record.rect.x}:{record.rect.y}"
    trim = f"trim=start={record.start:.6f}:end={record.end:.6f},setpts=PTS-STARTPTS"
    argv = [
        str(tools.ffmpeg), "-hide_banner", "-nostdin", "-an",
        "-i", str(source), "-an", "-i", str(output),
        "-filter_complex",
        f"[0:v]{trim},{crop}[a];[1:v]{trim},{crop}[b];[a][b]psnr",
        "-f", "null", "-",
    ]
    result = run_tool(argv, timeout=1800.0, check=False)

    match = re.search(
        r"PSNR\s+y:(\S+)\s+u:\S+\s+v:\S+\s+average:(\S+)\s+min:(\S+)\s+max:(\S+)",
        result.stderr,
    )
    if match is None:
        raise VerificationError(
            f"Could not measure region {record.rect} over "
            f"{format_timecode(record.start)}-{format_timecode(record.end)}. "
            f"Verification is incomplete, so the output is not verified."
        )

    def as_float(text: str) -> float:
        # A stream-copied or byte-identical region reports 'inf'.
        return _PSNR_IDENTICAL if text == "inf" else float(text)

    frames = len(re.findall(r"n:\d+", result.stdout)) or _count_frames(result.stderr)
    return as_float(match.group(4)), as_float(match.group(3)), frames


def _count_frames(stderr: str) -> int:
    match = re.search(r"frame=\s*(\d+)", stderr)
    return int(match.group(1)) if match else 0


def _sample_times(record: RedactionRecord, info: MediaInfo) -> list[float]:
    """Timestamps inside an interval to test: start, middle and end.

    Inset from the boundaries by two frame durations. A sample placed exactly on
    a boundary lands on whichever frame the seek rounds to, which made an earlier
    measurement look as though the gate opened 10ms early.
    """
    margin = max(0.05, 2.0 / max(info.fps, 1.0))
    start = min(record.start + margin, record.end - 0.001)
    end = max(record.end - margin, record.start + 0.001)
    middle = (record.start + record.end) / 2.0
    candidates = sorted({round(t, 4) for t in (start, middle, end)})
    return [t for t in candidates if 0.0 <= t < info.duration]


def _boundary_times(record: RedactionRecord, info: MediaInfo) -> list[float]:
    """Timestamps just outside an interval, to check nothing bled over."""
    margin = max(0.15, 3.0 / max(info.fps, 1.0))
    times: list[float] = []
    before = record.start - margin
    after = record.end + margin
    if before >= 0.0:
        times.append(round(before, 4))
    if after < info.duration:
        times.append(round(after, 4))
    return times


def _verify_record(
    tools: FFmpegTools,
    record: RedactionRecord,
    source: Path,
    output: Path,
    info: MediaInfo,
    report: VerificationReport,
) -> None:
    """Measure one redaction inside and outside its interval."""
    rect = record.rect
    samples = _sample_times(record, info)
    if not samples:
        report.add(
            Finding(
                check="coverage",
                status=Status.FAIL,
                detail=(
                    f"interval {format_timecode(record.start)}-"
                    f"{format_timecode(record.end)} lies outside the "
                    f"{format_timecode(info.duration)} output; nothing was covered"
                ),
                redaction_id=record.id,
            )
        )
        return

    # The primary gate for every mode: no frame in the interval may resemble the
    # source. This is the check that catches a redaction which lapses partway
    # through, and it inspects every frame rather than sampling.
    coverage_measured = True
    try:
        worst_psnr, best_psnr, frames = _interval_psnr(tools, source, output, record)
    except VerificationError as exc:
        coverage_measured = False
        worst_psnr = best_psnr = 0.0
        frames = 0
        report.add(
            Finding(
                check="coverage (per frame)",
                status=Status.FAIL,
                detail=str(exc),
                redaction_id=record.id,
            )
        )

    if coverage_measured:
        _judge_interval_psnr(
            tools, record, source, worst_psnr, best_psnr, frames, samples, report
        )

    if record.mode is RedactionMode.SOLID:
        _verify_solid(tools, record, output, samples, report)
    elif record.mode is RedactionMode.PRIVACY_TEXTURE:
        _verify_privacy_texture(tools, record, source, output, samples, report)
    elif coverage_measured:
        report.add(
            Finding(
                check="strength advisory",
                status=Status.WARN,
                detail=(
                    f"mode '{record.mode}' reduces legibility but does not destroy "
                    f"the underlying pixels. For an identifier, prefer 'solid'."
                ),
                redaction_id=record.id,
            )
        )

    _verify_boundaries(tools, record, source, output, info, report)


def _judge_interval_psnr(
    tools: FFmpegTools,
    record: RedactionRecord,
    source: Path,
    worst_psnr: float,
    best_psnr: float,
    frames: int,
    samples: list[float],
    report: VerificationReport,
) -> None:
    """Turn a per-frame PSNR measurement into a verdict.

    Calibration across correct renders, a mid-interval lapse, a phantom region
    and an untouched file put the worst pass at 24.7 dB and the best failure at
    60.1 dB, so the gate at 40 dB sits in a wide empty gap.
    """
    label = "coverage (per frame)"
    measurements = {
        "worst_frame_psnr_db": worst_psnr,
        "best_frame_psnr_db": best_psnr,
        "frames_compared": float(frames),
    }

    if frames == 0:
        report.add(
            Finding(
                check=label, status=Status.FAIL, redaction_id=record.id,
                detail=(
                    "no frames were compared for this interval, so coverage could "
                    "not be established"
                ),
                measurements=measurements,
            )
        )
        return

    if worst_psnr <= _REGION_MAX_PSNR:
        report.add(
            Finding(
                check=label, status=Status.PASS, redaction_id=record.id,
                detail=(
                    f"all {frames} frame(s) in the interval differ from the source; "
                    f"least-changed frame {worst_psnr:.1f} dB, gate "
                    f"{_REGION_MAX_PSNR:.0f} dB (lower is more covered)"
                ),
                measurements=measurements,
            )
        )
        return

    # Something in the interval resembles the source. Distinguish a region that
    # was already uniform, where there was nothing to hide, from a real failure.
    flat_source = _source_is_uniform(tools, record, source, samples)
    if flat_source is True:
        report.add(
            Finding(
                check=label, status=Status.WARN, redaction_id=record.id,
                detail=(
                    f"least-changed frame is {worst_psnr:.1f} dB, above the "
                    f"{_REGION_MAX_PSNR:.0f} dB gate, but the source region is "
                    f"already uniform so there was nothing to obscure. Confirm the "
                    f"coordinates are right."
                ),
                measurements=measurements,
            )
        )
        return

    status = Status.UNCERTAIN if worst_psnr <= _REGION_UNCERTAIN_PSNR else Status.FAIL
    if status is Status.FAIL:
        detail = (
            f"at least one frame in the interval is essentially unchanged from the "
            f"source (least-changed frame {worst_psnr:.1f} dB against a "
            f"{_REGION_MAX_PSNR:.0f} dB gate, over {frames} frame(s)). The "
            f"redaction is absent or lapses partway through. Treat this region as "
            f"exposed."
        )
    else:
        detail = (
            f"the least-changed frame in the interval is {worst_psnr:.1f} dB, above "
            f"the {_REGION_MAX_PSNR:.0f} dB gate. Coverage may be weak or may lapse. "
            f"Inspect the interval, raise --strength, or use mode 'solid'."
        )
    report.add(
        Finding(
            check=label, status=status, detail=detail,
            redaction_id=record.id, measurements=measurements,
        )
    )


def _source_is_uniform(
    tools: FFmpegTools, record: RedactionRecord, source: Path, samples: list[float]
) -> bool | None:
    """Whether the source region is already flat, so nothing needed hiding."""
    try:
        for timestamp in samples:
            stats = _region_stats(tools, source, timestamp, record.rect)
            if stats.get("YMAX", 255.0) - stats.get("YMIN", 0.0) > _FLAT_MAX:
                return False
    except VerificationError:
        return None
    return True


def _region_pixels(
    tools: FFmpegTools, path: Path, timestamp: float, rect: Rect
) -> bytes:
    """Raw luma samples for one rectangle of one frame.

    Returned in full range, because ``-pix_fmt gray`` scales the coded values.
    Only used for correlation, which is invariant under that scaling, so the
    difference from the coded values ``signalstats`` reports does not matter --
    but the two must never be compared against the same threshold.
    """
    argv = base_ffmpeg_argv(tools, overwrite=True)
    argv += [
        "-ss", f"{timestamp:.6f}",
        "-i", str(path),
        "-frames:v", "1",
        "-an", "-sn", "-dn",
        "-vf", f"crop={rect.width}:{rect.height}:{rect.x}:{rect.y}",
        "-pix_fmt", "gray",
        "-f", "rawvideo", "-",
    ]
    data = run_tool_bytes(argv, timeout=120.0)
    expected = rect.width * rect.height
    if len(data) < expected:
        raise VerificationError(
            f"Could not read region {rect} at {format_timecode(timestamp)} from "
            f"{path.name}: expected {expected} samples, got {len(data)}. "
            f"Independence cannot be established, so the output must not be "
            f"treated as verified."
        )
    return data[:expected]


# Correlation is computed over a subsample. A full-frame keyboard region is a
# quarter of a million pixels per frame, and the statistic is stable long before
# that; the cap keeps verification proportionate without weakening it.
_CORRELATION_SAMPLE_CAP: Final[int] = 25_000


def _region_correlation(
    tools: FFmpegTools, source: Path, output: Path, timestamp: float, rect: Rect
) -> float | None:
    """Pearson correlation between a region of the source and of the output.

    This is the direct test for source contribution. If the output region were
    any blend ``a*source + (1-a)*fill``, its pixels would vary with the source's
    and the correlation would approach one, because the generated fill is nearly
    constant while the source region is not. Independent generation puts it at
    essentially zero.

    Returns:
        The coefficient, or None when the source region has no variance and the
        statistic is therefore undefined -- which is itself harmless, since a
        region with no variance carries nothing to leak.
    """
    a = _region_pixels(tools, source, timestamp, rect)
    b = _region_pixels(tools, output, timestamp, rect)
    count = min(len(a), len(b))
    step = max(1, count // _CORRELATION_SAMPLE_CAP)
    xs = a[0:count:step]
    ys = b[0:count:step]

    n = len(xs)
    if n < 2:
        return None
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    sxx = sxy = syy = 0.0
    for x, y in zip(xs, ys):
        dx = x - mean_x
        dy = y - mean_y
        sxx += dx * dx
        syy += dy * dy
        sxy += dx * dy
    if sxx <= 0.0 or syy <= 0.0:
        return None
    return sxy / ((sxx ** 0.5) * (syy ** 0.5))


def _verify_privacy_texture(
    tools: FFmpegTools,
    record: RedactionRecord,
    source: Path,
    output: Path,
    samples: list[float],
    report: VerificationReport,
) -> None:
    """Prove a textured region was replaced outright, not transformed.

    Four properties are measured, and a leak would have to defeat all of them at
    once to go unreported:

    * **Complete replacement.** Every pixel lies inside the generator's declared
      luma band. ``signalstats`` reports the region's minimum and maximum, so
      this is a statement about every pixel, not a sample of them. An uncovered
      or partially covered pixel would carry source luma, and the material under
      these regions runs to browser chrome and pale form fields above coded luma
      200, far outside a band that stops in the eighties.
    * **No transparency.** Both chroma planes stay neutral. The generator never
      writes chroma, so any admixture of source colour shows up here even where
      luma happens to be close.
    * **Zero source contribution.** The region's correlation with the same
      region of the source is essentially zero. This is the check that would
      catch an alpha blend that stayed inside the luma band.
    * **The generator ran.** The region carries real texture rather than having
      degenerated to a constant, which would still be safe but is not what the
      plan asked for, and more usefully catches a chain that lost a stage.

    Continuous coverage is not re-tested here: the per-frame PSNR gate applied to
    every mode already inspects every frame of the interval.
    """
    worst_lo, worst_hi = 255.0, 0.0
    worst_chroma, worst_chroma_at = 0.0, samples[0]
    worst_spread, worst_spread_at = 255.0, samples[0]
    band_at = samples[0]

    try:
        for timestamp in samples:
            # signalstats emits every plane's statistics, so one measurement
            # covers both the luma band and chroma neutrality.
            stats = _region_stats(tools, output, timestamp, record.rect)
            low = stats.get("YMIN", 0.0)
            high = stats.get("YMAX", 255.0)
            if low < worst_lo:
                worst_lo, band_at = low, timestamp
            if high > worst_hi:
                worst_hi, band_at = high, timestamp

            spread = high - low
            if spread < worst_spread:
                worst_spread, worst_spread_at = spread, timestamp

            for key in ("UMIN", "UMAX", "VMIN", "VMAX"):
                if key in stats:
                    deviation = abs(stats[key] - 128.0)
                    if deviation > worst_chroma:
                        worst_chroma, worst_chroma_at = deviation, timestamp
    except VerificationError as exc:
        report.add(
            Finding(
                check="texture: complete replacement",
                status=Status.FAIL,
                detail=str(exc),
                redaction_id=record.id,
            )
        )
        return

    in_band = worst_lo >= LUMA_BAND_LO and worst_hi <= LUMA_BAND_HI
    report.add(
        Finding(
            check="texture: complete replacement",
            status=Status.PASS if in_band else Status.FAIL,
            detail=(
                f"every pixel lies within the generated band: luma "
                f"{worst_lo:.0f}-{worst_hi:.0f} against the permitted "
                f"[{LUMA_BAND_LO},{LUMA_BAND_HI}]"
                if in_band else
                f"luma reaches {worst_lo:.0f}-{worst_hi:.0f} at "
                f"{format_timecode(band_at)}, outside the generated band "
                f"[{LUMA_BAND_LO},{LUMA_BAND_HI}]. Pixels that the generator "
                f"could not have produced are present, so part of the region is "
                f"uncovered or only partly covered. Treat it as exposed."
            ),
            redaction_id=record.id,
            measurements={"luma_min": worst_lo, "luma_max": worst_hi},
        )
    )

    neutral = worst_chroma <= CHROMA_DEVIATION_MAX
    report.add(
        Finding(
            check="texture: no transparency",
            status=Status.PASS if neutral else Status.FAIL,
            detail=(
                f"chroma stays neutral, departing from 128 by at most "
                f"{worst_chroma:.0f} (limit {CHROMA_DEVIATION_MAX:.0f})"
                if neutral else
                f"chroma departs from neutral by {worst_chroma:.0f} at "
                f"{format_timecode(worst_chroma_at)}, above the "
                f"{CHROMA_DEVIATION_MAX:.0f} limit. The generator writes no "
                f"chroma, so colour from the source is reaching the region."
            ),
            redaction_id=record.id,
            measurements={"chroma_deviation": worst_chroma},
        )
    )

    live = worst_spread >= MIN_TEXTURE_SPREAD
    report.add(
        Finding(
            check="texture: generator present",
            status=Status.PASS if live else Status.WARN,
            detail=(
                f"the region carries texture on every frame sampled (narrowest "
                f"luma spread {worst_spread:.0f})"
                if live else
                f"the region is nearly flat at {format_timecode(worst_spread_at)} "
                f"(luma spread {worst_spread:.0f}). The region is still covered, "
                f"but the texture generator may not have run as configured."
            ),
            redaction_id=record.id,
            measurements={"narrowest_luma_spread": worst_spread},
        )
    )

    _verify_texture_independence(tools, record, source, output, samples, report)


def _verify_texture_independence(
    tools: FFmpegTools,
    record: RedactionRecord,
    source: Path,
    output: Path,
    samples: list[float],
    report: VerificationReport,
) -> None:
    """Correlate the covered region against the source it replaced."""
    worst = 0.0
    worst_at = samples[0]
    undefined = 0
    try:
        for timestamp in samples:
            coefficient = _region_correlation(
                tools, source, output, timestamp, record.rect
            )
            if coefficient is None:
                undefined += 1
                continue
            if abs(coefficient) > abs(worst):
                worst, worst_at = coefficient, timestamp
    except VerificationError as exc:
        report.add(
            Finding(
                check="texture: zero source contribution",
                status=Status.FAIL,
                detail=str(exc),
                redaction_id=record.id,
            )
        )
        return

    if undefined == len(samples):
        report.add(
            Finding(
                check="texture: zero source contribution",
                status=Status.PASS,
                detail=(
                    "the source region has no variance at any sampled frame, so "
                    "there was no structure that could have been carried through"
                ),
                redaction_id=record.id,
            )
        )
        return

    independent = abs(worst) <= SOURCE_CORRELATION_MAX
    report.add(
        Finding(
            check="texture: zero source contribution",
            status=Status.PASS if independent else Status.FAIL,
            detail=(
                f"the covered region is uncorrelated with the source it replaced "
                f"(largest correlation {worst:+.4f}, limit "
                f"{SOURCE_CORRELATION_MAX:.2f})"
                if independent else
                f"the covered region correlates with the source at {worst:+.4f} "
                f"at {format_timecode(worst_at)}, above the "
                f"{SOURCE_CORRELATION_MAX:.2f} limit. Source pixels are "
                f"contributing to the region: the fill is blended, not a "
                f"replacement. Treat the region as exposed."
            ),
            redaction_id=record.id,
            measurements={"max_source_correlation": worst},
        )
    )


def _verify_solid(
    tools: FFmpegTools,
    record: RedactionRecord,
    output: Path,
    samples: list[float],
    report: VerificationReport,
) -> None:
    """A solid fill must leave the region flat, whatever the source contained."""
    worst_spread = 0.0
    worst_at = samples[0]
    for timestamp in samples:
        stats = _region_stats(tools, output, timestamp, record.rect)
        spread = stats.get("YMAX", 255.0) - stats.get("YMIN", 0.0)
        if spread > worst_spread:
            worst_spread, worst_at = spread, timestamp

    if worst_spread <= _FLAT_MAX:
        status, detail = (
            Status.PASS,
            f"region is uniformly filled across the interval "
            f"(worst luma spread {worst_spread:.1f} at {format_timecode(worst_at)})",
        )
    else:
        status, detail = (
            Status.FAIL,
            f"region is NOT uniformly filled: luma spread {worst_spread:.1f} at "
            f"{format_timecode(worst_at)} exceeds {_FLAT_MAX:.0f}. Content is "
            f"visible through the redaction.",
        )
    report.add(
        Finding(
            check="coverage (solid)",
            status=status,
            detail=detail,
            redaction_id=record.id,
            measurements={"worst_luma_spread": worst_spread},
        )
    )


def _verify_boundaries(
    tools: FFmpegTools,
    record: RedactionRecord,
    source: Path,
    output: Path,
    info: MediaInfo,
    report: VerificationReport,
) -> None:
    """Check the region is untouched just outside its interval.

    A violation is reported as a warning, not a failure: it means more was
    covered than asked for, which is the safe direction.
    """
    for timestamp in _boundary_times(record, info):
        difference = _region_difference(tools, source, output, timestamp, record.rect)
        if difference > _CLEAN_MAX:
            report.add(
                Finding(
                    check="interval bleed",
                    status=Status.WARN,
                    detail=(
                        f"region also differs from the source at "
                        f"{format_timecode(timestamp)}, outside the requested "
                        f"interval (mean difference {difference:.1f}). More is "
                        f"covered than requested, which is safe but may be "
                        f"unintended."
                    ),
                    redaction_id=record.id,
                    measurements={"mean_difference": difference},
                )
            )


def _verify_container(
    tools: FFmpegTools,
    source_info: MediaInfo,
    output: Path,
    report: VerificationReport,
    *,
    deep: bool,
) -> MediaInfo:
    """Duration, geometry, streams, synchronisation and decode integrity."""
    output_info = probe_media(tools, output)

    frame_tolerance = max(0.1, 2.0 / max(source_info.fps, 1.0))
    delta = abs(output_info.duration - source_info.duration)
    report.add(
        Finding(
            check="duration",
            status=Status.PASS if delta <= frame_tolerance else Status.FAIL,
            detail=(
                f"source {format_timecode(source_info.duration)}, output "
                f"{format_timecode(output_info.duration)} (difference {delta:.3f}s, "
                f"tolerance {frame_tolerance:.3f}s)"
            ),
            measurements={"delta_seconds": delta},
        )
    )

    same_geometry = (
        output_info.display_width == source_info.display_width
        and output_info.display_height == source_info.display_height
    )
    report.add(
        Finding(
            check="geometry",
            status=Status.PASS if same_geometry else Status.FAIL,
            detail=(
                f"source {source_info.display_width}x{source_info.display_height}, "
                f"output {output_info.display_width}x{output_info.display_height} "
                f"(displayed pixels)"
            ),
        )
    )

    fps_delta = abs(output_info.fps - source_info.fps)
    report.add(
        Finding(
            check="frame rate",
            status=Status.PASS if fps_delta <= 0.02 else Status.WARN,
            detail=f"source {source_info.fps:.3f} fps, output {output_info.fps:.3f} fps",
        )
    )

    if source_info.has_audio:
        if not output_info.has_audio:
            report.add(
                Finding(
                    check="audio preserved",
                    status=Status.FAIL,
                    detail="source has an audio track and the output does not",
                )
            )
        else:
            report.add(
                Finding(
                    check="audio preserved",
                    status=Status.PASS,
                    detail=f"audio stream present ({output_info.audio_codec})",
                )
            )
            _verify_sync(tools, output, report)
    else:
        report.add(
            Finding(
                check="audio preserved",
                status=Status.PASS,
                detail="source has no audio track; none expected",
            )
        )

    if deep:
        _verify_decode(tools, output, report)
    else:
        report.add(
            Finding(
                check="integrity",
                status=Status.WARN,
                detail=(
                    "full decode was skipped, so corruption later in the file "
                    "would not have been detected"
                ),
            )
        )

    return output_info


def _verify_sync(tools: FFmpegTools, output: Path, report: VerificationReport) -> None:
    """Compare audio and video stream durations in the output."""
    durations: dict[str, float] = {}
    for kind, selector in (("video", "v:0"), ("audio", "a:0")):
        argv = [
            str(tools.ffprobe), "-v", "error",
            "-select_streams", selector,
            "-show_entries", "stream=duration,start_time",
            "-of", "default=noprint_wrappers=1:nokey=0",
            str(output),
        ]
        result = run_tool(argv, timeout=60.0, check=False)
        for line in result.stdout.splitlines():
            key, _, raw = line.strip().partition("=")
            try:
                durations[f"{kind}_{key}"] = float(raw)
            except ValueError:
                continue

    video_duration = durations.get("video_duration")
    audio_duration = durations.get("audio_duration")
    if video_duration is None or audio_duration is None:
        report.add(
            Finding(
                check="a/v sync",
                status=Status.WARN,
                detail="stream durations unavailable; synchronisation not measured",
            )
        )
        return

    drift = abs(video_duration - audio_duration)
    start_drift = abs(
        durations.get("video_start_time", 0.0) - durations.get("audio_start_time", 0.0)
    )
    within = drift <= _SYNC_TOLERANCE and start_drift <= _SYNC_TOLERANCE
    report.add(
        Finding(
            check="a/v sync",
            status=Status.PASS if within else Status.WARN,
            detail=(
                f"video {video_duration:.3f}s, audio {audio_duration:.3f}s "
                f"(drift {drift:.3f}s, start offset {start_drift:.3f}s, "
                f"tolerance {_SYNC_TOLERANCE:.2f}s)"
            ),
            measurements={"duration_drift": drift, "start_drift": start_drift},
        )
    )


def _verify_decode(tools: FFmpegTools, output: Path, report: VerificationReport) -> None:
    """Decode every frame and packet, reporting any error ffmpeg emits.

    This is what distinguishes a genuinely intact file from one whose container
    merely parses. A truncated or corrupt file reads its header fine and fails
    here.
    """
    # -xerror is not optional and not obvious. Decoding a truncated file prints
    # "Packet corrupt" and "partial file" warnings and still exits zero; only
    # -xerror turns that into a non-zero status. -map 0 covers every stream.
    argv = [
        str(tools.ffmpeg), "-hide_banner", "-nostdin", "-nostats",
        "-v", "error", "-xerror",
        "-i", str(output),
        "-map", "0",
        "-f", "null", "-",
    ]
    result = run_tool(argv, timeout=3600.0, check=False)
    noise = [line for line in result.stderr.splitlines() if line.strip()]

    if result.ok and not noise:
        report.add(
            Finding(
                check="integrity",
                status=Status.PASS,
                detail="every frame and packet decoded without error",
            )
        )
        return
    report.add(
        Finding(
            check="integrity",
            status=Status.FAIL,
            detail=(
                f"decoding reported {len(noise)} error line(s); the output is "
                f"damaged. First: {noise[0][:160] if noise else 'exit code ' + str(result.returncode)}"
            ),
        )
    )


def verify_output(
    tools: FFmpegTools,
    plan: RedactionPlan,
    source_info: MediaInfo,
    output: Path,
    *,
    deep: bool = True,
) -> VerificationReport:
    """Verify a rendered output against the plan that produced it.

    Args:
        deep: decode the whole output to detect corruption. Slower, and the only
            check that finds damage past the header.

    Returns:
        A report. Inspect :attr:`VerificationReport.ok` before telling the
        operator anything succeeded.
    """
    output = Path(output)
    report = VerificationReport(output=output)

    if not output.is_file() or output.stat().st_size == 0:
        report.add(
            Finding(
                check="output exists",
                status=Status.FAIL,
                detail=f"{output} is missing or empty",
            )
        )
        return report

    output_info = _verify_container(tools, source_info, output, report, deep=deep)

    for record in plan.records:
        try:
            _verify_record(tools, record, source_info.path, output, output_info, report)
        except VerificationError as exc:
            report.add(
                Finding(
                    check="coverage",
                    status=Status.FAIL,
                    detail=f"could not be measured: {exc}",
                    redaction_id=record.id,
                )
            )

    return report


_SHEET_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Redaction verification __NAME__</title>
<style>
  :root { color-scheme: dark light; }
  * { box-sizing: border-box; }
  body { margin: 0; padding: 20px; background: #14161a; color: #e8eaed;
         font: 14px -apple-system, BlinkMacSystemFont, sans-serif; }
  h1 { font-size: 17px; margin: 0 0 6px; }
  .verdict { font-weight: 700; padding: 10px 12px; border-radius: 6px;
             margin: 10px 0 18px; }
  .ok { background: #16301f; border: 1px solid #2c6b41; color: #86e0a5; }
  .bad { background: #34191c; border: 1px solid #7d3038; color: #ff9aa4; }
  .grid { display: grid; gap: 16px;
          grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); }
  figure { margin: 0; background: #1b1e24; border: 1px solid #2c3038;
           border-radius: 6px; overflow: hidden; }
  img { width: 100%; height: auto; display: block; }
  figcaption { padding: 9px 11px; font-size: 13px; }
  .id { font: 13px ui-monospace, SFMono-Regular, Menlo, monospace; font-weight: 700; }
  .desc { color: #cbd0d6; }
  .st { display: inline-block; margin-top: 5px; padding: 2px 7px; border-radius: 4px;
        font-size: 12px; font-weight: 700; }
  .st.pass { background: #1d3d2a; color: #86e0a5; }
  .st.warn { background: #3d3319; color: #ffcf70; }
  .st.uncertain { background: #3d2a19; color: #ffab70; }
  .st.fail { background: #40201f; color: #ff9aa4; }
  ul { margin: 6px 0 0; padding-left: 18px; color: #9aa0a6; font-size: 12.5px; }
  @media (prefers-color-scheme: light) {
    body { background: #fbfbfc; color: #1a1c1f; }
    figure { background: #fff; border-color: #dcdfe3; }
    .desc { color: #33373b; } ul { color: #5c6266; }
    .ok { background: #e8f7ee; border-color: #a8d9bd; color: #1c5c36; }
    .bad { background: #fdecee; border-color: #e8b0b7; color: #8a2a33; }
  }
</style>
</head>
<body>
<h1>Redaction verification</h1>
<div class="__VERDICT_CLASS__ verdict">__VERDICT__</div>
<p class="desc">Each frame below is taken from the <strong>rendered output</strong>
inside the interval of one redaction. The yellow outline marks the region that
was supposed to be covered. Confirm by eye that nothing readable remains inside
each outline.</p>
<div class="grid">
__TILES__
</div>
</body>
</html>
"""


def build_verification_sheet(
    tools: FFmpegTools,
    plan: RedactionPlan,
    output_video: Path,
    report: VerificationReport,
    destination: Path,
    *,
    frames_dir: Path,
    thumb_width: int = 520,
) -> Path:
    """Build a self-contained page of output frames with the regions outlined.

    Frames come from the rendered output only. Source frames are deliberately
    not included: they are unredacted stills of the sensitive material, and this
    file is meant to be safe to look at and to keep.
    """
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    frames_dir = Path(frames_dir)
    frames_dir.mkdir(parents=True, exist_ok=True)

    by_record: dict[str, list[Finding]] = {}
    for finding in report.findings:
        if finding.redaction_id:
            by_record.setdefault(finding.redaction_id, []).append(finding)

    tiles: list[str] = []
    for record in plan.records:
        midpoint = (record.start + record.end) / 2.0
        frame_path = frames_dir / f"verify-{record.id}.png"
        rect = record.rect
        argv = base_ffmpeg_argv(tools, overwrite=True)
        argv += [
            "-ss", f"{midpoint:.6f}",
            "-i", str(output_video),
            "-frames:v", "1", "-an", "-sn", "-dn", "-update", "1",
            "-vf",
            f"drawbox=x={rect.x}:y={rect.y}:w={rect.width}:h={rect.height}:"
            f"color={_OUTLINE_COLOR}:t=3,"
            f"scale={int(thumb_width)}:-2:flags=bicubic",
            "-c:v", "png",
            str(frame_path),
        ]
        try:
            run_tool(argv, timeout=180.0, check=True)
            import base64

            encoded = base64.b64encode(frame_path.read_bytes()).decode("ascii")
            image = f'<img src="data:image/png;base64,{encoded}" alt="redaction {record.id}">'
        except Exception as exc:  # noqa: BLE001 - the sheet is best-effort
            logger.warning("Could not render verification frame for %s: %s", record.id, exc)
            image = '<div style="padding:20px;color:#ff9aa4">frame unavailable</div>'

        statuses = by_record.get(record.id, [])
        worst = _worst_status(statuses)
        notes = "".join(
            f"<li>{_escape(f.check)}: {_escape(f.detail)}</li>" for f in statuses
        )
        tiles.append(
            "<figure>"
            f"{image}"
            "<figcaption>"
            f'<span class="id">{_escape(record.id)}</span> '
            f'<span class="desc">{_escape(record.description)}</span><br>'
            f'<span class="desc">{format_timecode(record.start)} - '
            f"{format_timecode(record.end)} &middot; {record.mode} &middot; {rect}</span><br>"
            f'<span class="st {worst}">{worst.upper()}</span>'
            f"<ul>{notes}</ul>"
            "</figcaption></figure>"
        )

    page = (
        _SHEET_PAGE.replace("__TILES__", "\n".join(tiles))
        .replace("__NAME__", _escape(output_video.name))
        .replace("__VERDICT__", _escape(report.summary()))
        .replace("__VERDICT_CLASS__", "ok" if report.ok else "bad")
    )
    destination.write_text(page, encoding="utf-8")
    logger.info("Verification sheet written: %s", destination)
    return destination


def _worst_status(findings: list[Finding]) -> str:
    for status in (Status.FAIL, Status.UNCERTAIN, Status.WARN, Status.PASS):
        if any(f.status is status for f in findings):
            return str(status)
    return str(Status.PASS)


def _escape(text: str) -> str:
    return (
        text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    )

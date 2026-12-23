"""End-to-end rendering and verification against generated synthetic media.

Marked ``ffmpeg`` and skipped where the binaries are absent. No real footage is
used; the clip is built by ffmpeg's ``testsrc2`` source at test time.

The most important test here is
:func:`test_verification_detects_a_redaction_that_never_applied`. A verification
step that cannot fail is worse than none, so its ability to fail is tested
directly.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from video_redact.ffmpeg import FFmpegTools
from video_redact.geometry import Rect
from video_redact.manifest import build_manifest, write_manifest
from video_redact.paths import sha256_file
from video_redact.plan import RedactionMode, RedactionPlan, RedactionRecord
from video_redact.probe import MediaInfo, probe_media
from video_redact.render import RenderSettings, render
from video_redact.verify import Status, verify_output

from .conftest import requires_ffmpeg

pytestmark = [requires_ffmpeg, pytest.mark.ffmpeg]

FAST = RenderSettings(preset="ultrafast", crf=20)


def plan_for(info: MediaInfo, *records: RedactionRecord) -> RedactionPlan:
    return RedactionPlan(
        source=info.path.name,
        frame_width=info.display_width,
        frame_height=info.display_height,
        duration=info.duration,
        records=records,
    )


def solid_record() -> RedactionRecord:
    return RedactionRecord(
        id="R1",
        description="National ID",
        start=0.8,
        end=2.0,
        rect=Rect(x=40, y=40, width=120, height=48),
        mode=RedactionMode.SOLID,
    )


def test_probe_reads_the_synthetic_clip(tiny_info: MediaInfo) -> None:
    assert tiny_info.display_width == 320
    assert tiny_info.display_height == 240
    assert tiny_info.duration == pytest.approx(3.0, abs=0.2)
    assert tiny_info.has_audio
    assert tiny_info.fps == pytest.approx(15.0, abs=0.5)


def test_render_leaves_the_source_byte_identical(
    tools: FFmpegTools, tiny_info: MediaInfo, tmp_path: Path
) -> None:
    before = sha256_file(tiny_info.path)
    output = tmp_path / "out.mp4"
    render(tools, plan_for(tiny_info, solid_record()), tiny_info, output, settings=FAST)
    assert sha256_file(tiny_info.path) == before
    assert output.is_file() and output.stat().st_size > 0


def test_solid_redaction_verifies(
    tools: FFmpegTools, tiny_info: MediaInfo, tmp_path: Path
) -> None:
    plan = plan_for(tiny_info, solid_record())
    output = tmp_path / "out.mp4"
    render(tools, plan, tiny_info, output, settings=FAST)

    report = verify_output(tools, plan, tiny_info, output, deep=True)
    coverage = [f for f in report.findings if f.check.startswith("coverage")]
    assert coverage and all(f.status is Status.PASS for f in coverage)
    assert report.ok, report.render()


def test_verification_detects_a_redaction_that_never_applied(
    tools: FFmpegTools, tiny_info: MediaInfo, tmp_path: Path
) -> None:
    """The single most important property: verification must be able to fail."""
    rendered = plan_for(tiny_info, solid_record())
    output = tmp_path / "out.mp4"
    render(tools, rendered, tiny_info, output, settings=FAST)

    phantom = RedactionRecord(
        id="R99",
        description="never rendered",
        start=0.8,
        end=2.0,
        rect=Rect(x=180, y=150, width=100, height=60),
        mode=RedactionMode.BLUR,
    )
    claimed = plan_for(tiny_info, solid_record(), phantom)

    report = verify_output(tools, claimed, tiny_info, output, deep=False)
    failures = [f for f in report.failures if f.redaction_id == "R99"]
    assert failures, report.render()
    assert not report.ok


def test_a_blur_does_not_satisfy_a_solid_check(
    tools: FFmpegTools, tiny_info: MediaInfo, tmp_path: Path
) -> None:
    rect = Rect(x=40, y=40, width=120, height=48)
    blurred = plan_for(
        tiny_info,
        RedactionRecord(
            id="R1", description="photo", start=0.8, end=2.0,
            rect=rect, mode=RedactionMode.BLUR,
        ),
    )
    output = tmp_path / "out.mp4"
    render(tools, blurred, tiny_info, output, settings=FAST)

    as_solid = plan_for(tiny_info, replace(blurred.records[0], mode=RedactionMode.SOLID))
    report = verify_output(tools, as_solid, tiny_info, output, deep=False)
    assert not report.ok
    assert any("uniformly filled" in f.detail for f in report.failures)


def test_region_outside_its_interval_is_untouched(
    tools: FFmpegTools, tiny_info: MediaInfo, tmp_path: Path
) -> None:
    plan = plan_for(tiny_info, solid_record())
    output = tmp_path / "out.mp4"
    render(tools, plan, tiny_info, output, settings=FAST)
    report = verify_output(tools, plan, tiny_info, output, deep=False)
    assert not [f for f in report.findings if f.check == "interval bleed"], report.render()


def test_audio_and_geometry_are_preserved(
    tools: FFmpegTools, tiny_info: MediaInfo, tmp_path: Path
) -> None:
    plan = plan_for(tiny_info, solid_record())
    output = tmp_path / "out.mp4"
    render(tools, plan, tiny_info, output, settings=FAST)
    result = probe_media(tools, output)
    assert result.has_audio
    assert (result.display_width, result.display_height) == (
        tiny_info.display_width, tiny_info.display_height,
    )
    assert result.duration == pytest.approx(tiny_info.duration, abs=0.15)


def test_deep_verification_detects_a_truncated_file(
    tools: FFmpegTools, tiny_info: MediaInfo, tmp_path: Path
) -> None:
    plan = plan_for(tiny_info, solid_record())
    output = tmp_path / "out.mp4"
    render(tools, plan, tiny_info, output, settings=FAST)

    damaged = tmp_path / "damaged.mp4"
    payload = output.read_bytes()
    damaged.write_bytes(payload[: int(len(payload) * 0.55)])

    report = verify_output(tools, plan, tiny_info, damaged, deep=True)
    assert not report.ok, report.render()


def test_all_three_modes_render_together(
    tools: FFmpegTools, tiny_info: MediaInfo, tmp_path: Path
) -> None:
    plan = plan_for(
        tiny_info,
        RedactionRecord(id="S", description="id", start=0.5, end=2.5,
                        rect=Rect(x=10, y=10, width=80, height=40),
                        mode=RedactionMode.SOLID),
        RedactionRecord(id="B", description="photo", start=1.0, end=2.8,
                        rect=Rect(x=120, y=60, width=90, height=60),
                        mode=RedactionMode.BLUR),
        RedactionRecord(id="P", description="call overlay", start=0.3, end=2.2,
                        rect=Rect(x=200, y=150, width=100, height=70),
                        mode=RedactionMode.PIXELATE),
    )
    output = tmp_path / "out.mp4"
    render(tools, plan, tiny_info, output, settings=FAST)
    report = verify_output(tools, plan, tiny_info, output, deep=False)
    coverage = [f for f in report.findings if f.check.startswith("coverage")]
    assert len(coverage) == 3
    assert all(f.status is Status.PASS for f in coverage), report.render()


def test_manifest_records_hashes_and_omits_nothing_required(
    tools: FFmpegTools, tiny_info: MediaInfo, tmp_path: Path
) -> None:
    plan = plan_for(tiny_info, solid_record())
    output = tmp_path / "out.mp4"
    result = render(tools, plan, tiny_info, output, settings=FAST)
    report = verify_output(tools, plan, tiny_info, output, deep=False)

    manifest = build_manifest(
        plan=plan, source_info=tiny_info, output=output,
        settings=result.settings, report=report,
        tool_version="0.1.0", ffmpeg_version=tools.ffmpeg_version,
        filter_complex=result.filter_complex,
    )
    path = write_manifest(manifest, output)
    assert path.is_file()

    for key in (
        "source", "output", "render_settings", "redactions",
        "verification", "processed_at", "tool_version",
    ):
        assert key in manifest

    assert manifest["source"]["sha256"] == sha256_file(tiny_info.path)
    assert manifest["output"]["sha256"] == sha256_file(output)
    # Basename only: a full path can itself identify a source.
    assert manifest["source"]["filename"] == tiny_info.path.name
    assert "/" not in manifest["source"]["filename"]


def test_manifest_never_contains_a_full_source_path(
    tools: FFmpegTools, tiny_info: MediaInfo, tmp_path: Path
) -> None:
    plan = plan_for(tiny_info, solid_record())
    output = tmp_path / "out.mp4"
    result = render(tools, plan, tiny_info, output, settings=FAST)
    manifest = build_manifest(
        plan=plan, source_info=tiny_info, output=output,
        settings=result.settings, report=None,
        tool_version="0.1.0", ffmpeg_version=tools.ffmpeg_version,
    )
    import json

    assert str(tiny_info.path.parent) not in json.dumps(manifest)

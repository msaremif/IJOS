"""Filtergraph and command-line generation.

These tests build commands without executing them, so they run anywhere. The
properties asserted here are the ones that were established empirically against
ffmpeg 8.1.2 and which, if they regressed, would silently fail to redact:

* every region is gated with ``between(t, ...)``, or it would cover the whole video
* blur and pixelate gate at the ``overlay``, because ``crop`` has no timeline support
* every rectangle reaching a ``crop`` is inside the frame, because ``crop``
  silently slides an out-of-bounds rectangle elsewhere and exits zero
* the source is only ever an input, never an output
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from video_redact.errors import RenderError
from video_redact.ffmpeg import FFmpegTools
from video_redact.geometry import Rect
from video_redact.plan import (
    Keyframe,
    RedactionMode,
    RedactionPlan,
    RedactionRecord,
    TrackingMode,
)
from video_redact.probe import MediaInfo
from video_redact.render import RenderSettings, build_filter_complex, build_render_argv


def record(**overrides: object) -> RedactionRecord:
    defaults: dict[str, object] = {
        "id": "R1",
        "description": "National ID",
        "start": 2.0,
        "end": 5.0,
        "rect": Rect(x=100, y=100, width=200, height=80),
    }
    defaults.update(overrides)
    return RedactionRecord(**defaults)  # type: ignore[arg-type]


def plan_of(*records: RedactionRecord) -> RedactionPlan:
    return RedactionPlan(
        source="source.mp4",
        frame_width=1280,
        frame_height=720,
        duration=30.0,
        records=records,
    )


# --------------------------------------------------------------------------- #
# filtergraph
# --------------------------------------------------------------------------- #


def test_solid_uses_a_filled_drawbox_gated_by_time(fake_info: MediaInfo) -> None:
    graph, label = build_filter_complex(plan_of(record()), fake_info)
    assert "drawbox=" in graph
    assert "t=fill" in graph
    assert "enable='between(t,2.000000,5.000000)'" in graph
    assert label == "vr0"


def test_blur_gates_at_the_overlay_not_the_crop(fake_info: MediaInfo) -> None:
    graph, _ = build_filter_complex(
        plan_of(record(mode=RedactionMode.BLUR)), fake_info
    )
    assert "gblur=" in graph
    assert "split=2" in graph
    # The gate must sit on the overlay: crop has no timeline support, so gating
    # there would do nothing and the region would be blurred for the whole video.
    overlay_segment = [part for part in graph.split(";") if "overlay=" in part]
    assert overlay_segment and "enable='between(" in overlay_segment[0]
    crop_segment = [part for part in graph.split(";") if "crop=" in part]
    assert crop_segment and "enable=" not in crop_segment[0]


def test_pixelate_uses_pixelize_and_never_scale(fake_info: MediaInfo) -> None:
    """The scale-down/scale-up route is a silent-unredaction hazard.

    A scale dimension of 0 means "keep this input dimension" in ffmpeg, so a
    generator computing floor(dim / block) that reaches 0 emits ``scale=1:0``,
    preserving full vertical resolution and leaving glyphs readable. pixelize
    takes a block size and preserves the crop's exact dimensions instead.
    """
    graph, _ = build_filter_complex(
        plan_of(record(mode=RedactionMode.PIXELATE)), fake_info
    )
    assert "pixelize=" in graph
    assert "mode=avg" in graph
    assert "scale=" not in graph
    assert "enable='between(" in graph


def test_pixelate_block_size_stays_within_filter_limits(fake_info: MediaInfo) -> None:
    # pixelize accepts 1..1024 and errors outside it, so a size-proportional
    # strength must be clamped rather than passed through.
    for strength, rect in (
        (1000, Rect(x=0, y=0, width=40, height=40)),
        (2, Rect(x=0, y=0, width=1200, height=700)),
    ):
        graph, _ = build_filter_complex(
            plan_of(record(mode=RedactionMode.PIXELATE, strength=strength, rect=rect)),
            fake_info,
        )
        match = re.search(r"pixelize=w=(\d+):h=(\d+)", graph)
        assert match is not None
        for value in match.groups():
            assert 1 <= int(value) <= 1024


def test_overlay_sets_format_auto(fake_info: MediaInfo) -> None:
    """overlay defaults to format=yuv420, which snaps placement to even
    coordinates and silently downconverts a 10-bit source to 8-bit."""
    graph, _ = build_filter_complex(
        plan_of(record(mode=RedactionMode.BLUR)), fake_info
    )
    assert "format=auto" in graph
    assert "eof_action=pass" in graph


def test_solid_fill_is_explicitly_opaque(fake_info: MediaInfo) -> None:
    graph, _ = build_filter_complex(plan_of(record()), fake_info)
    assert "color=black@1" in graph


def test_blur_takes_a_margin_of_context_when_the_frame_allows(
    fake_info: MediaInfo,
) -> None:
    """Cropping before blurring clamps the Gaussian at the crop border and
    leaves residual detail in a band around the region edge."""
    graph, _ = build_filter_complex(
        plan_of(record(mode=RedactionMode.BLUR, rect=Rect(x=400, y=300, width=200, height=100))),
        fake_info,
    )
    crops = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", graph)
    assert len(crops) == 2, "expected a padded crop, a blur, then a crop back"
    padded, trimmed = crops
    assert int(padded[0]) > 200 and int(padded[1]) > 100
    assert (int(trimmed[0]), int(trimmed[1])) == (200, 100)


def test_blur_falls_back_to_a_plain_crop_at_the_frame_edge(
    fake_info: MediaInfo,
) -> None:
    # No context is available to pad with, and crop would silently slide an
    # out-of-range rectangle, so the pad must collapse to zero.
    graph, _ = build_filter_complex(
        plan_of(
            record(
                mode=RedactionMode.BLUR,
                rect=Rect(x=1080, y=620, width=200, height=100),
            )
        ),
        fake_info,
    )
    crops = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", graph)
    assert len(crops) == 1
    assert (int(crops[0][2]), int(crops[0][3])) == (1080, 620)


def test_graph_rejects_an_injected_colour_value(fake_info: MediaInfo) -> None:
    """Option injection is the real hazard, not a parse error.

    ``color=black:t=1`` turns a filled box into a one-pixel outline, leaving the
    region unredacted, and ffmpeg exits zero without a warning. Nothing
    operator-supplied reaches a filter, but the guard is asserted because the
    failure it prevents is silent.
    """
    from video_redact import render as render_module

    with pytest.raises(RenderError, match="colour value"):
        render_module._assert_graph_safe(
            "[0:v]drawbox=x=1:y=1:w=2:h=2:color=black:t=1[v]"
        )


def test_graph_rejects_unexpected_characters() -> None:
    from video_redact import render as render_module

    with pytest.raises(RenderError, match="unexpected character"):
        render_module._assert_graph_safe("[0:v]drawbox=w=2:h=2:color=black@1`whoami`[v]")


def test_generated_graph_passes_its_own_safety_check(fake_info: MediaInfo) -> None:
    plan = plan_of(
        record(id="R1"),
        record(id="R2", mode=RedactionMode.BLUR),
        record(id="R3", mode=RedactionMode.PIXELATE),
    )
    graph, _ = build_filter_complex(plan, fake_info)  # raises if unsafe
    assert graph


def test_every_region_is_time_gated(fake_info: MediaInfo) -> None:
    plan = plan_of(
        record(id="R1", mode=RedactionMode.SOLID),
        record(id="R2", mode=RedactionMode.BLUR, start=1.0, end=9.0),
        record(id="R3", mode=RedactionMode.PIXELATE, start=3.0, end=4.0),
    )
    graph, _ = build_filter_complex(plan, fake_info)
    assert graph.count("enable='between(") == 3


def test_multiple_regions_chain_without_reusing_a_label(fake_info: MediaInfo) -> None:
    plan = plan_of(
        record(id="R1"),
        record(id="R2", mode=RedactionMode.BLUR),
        record(id="R3", mode=RedactionMode.PIXELATE),
    )
    graph, label = build_filter_complex(plan, fake_info)
    produced = re.findall(r"\[([a-z]+\d+)\]$", graph, flags=re.MULTILINE)
    outputs = re.findall(r"\]\[?([a-z]+\d+)\]\s*(?:;|$)", graph)
    assert label == "vr2"
    assert len(set(outputs)) == len(outputs), "a label was produced twice"
    assert produced or outputs


def test_crop_rectangles_are_always_inside_the_frame(fake_info: MediaInfo) -> None:
    # An out-of-frame rectangle must be clamped before it reaches crop, because
    # crop would otherwise slide it silently and blur the wrong area.
    plan = plan_of(
        record(mode=RedactionMode.BLUR, rect=Rect(x=1200, y=700, width=400, height=400))
    )
    graph, _ = build_filter_complex(plan, fake_info)
    match = re.search(r"crop=(\d+):(\d+):(\d+):(\d+)", graph)
    assert match is not None
    width, height, x, y = (int(g) for g in match.groups())
    assert x + width <= fake_info.display_width
    assert y + height <= fake_info.display_height


def test_crop_rectangles_use_even_dimensions(fake_info: MediaInfo) -> None:
    plan = plan_of(
        record(mode=RedactionMode.BLUR, rect=Rect(x=101, y=201, width=51, height=33))
    )
    graph, _ = build_filter_complex(plan, fake_info)
    match = re.search(r"crop=(\d+):(\d+):(\d+):(\d+)", graph)
    assert match is not None
    assert all(int(value) % 2 == 0 for value in match.groups())


def test_rotated_source_uses_displayed_dimensions(tmp_path: Path) -> None:
    portrait = MediaInfo(
        path=tmp_path / "phone.mp4",
        duration=30.0,
        coded_width=1920,
        coded_height=1080,
        rotation=90,
        fps=30.0,
        video_codec="h264",
        audio_codec="aac",
        pix_fmt="yuv420p",
        nb_frames=900,
        size_bytes=1,
        container="mp4",
    )
    assert (portrait.display_width, portrait.display_height) == (1080, 1920)
    # A region legal in the displayed frame but not the coded frame must survive.
    plan = plan_of(
        record(mode=RedactionMode.BLUR, rect=Rect(x=100, y=1500, width=200, height=200))
    )
    graph, _ = build_filter_complex(plan, portrait)
    match = re.search(r"crop=(\d+):(\d+):(\d+):(\d+)", graph)
    assert match is not None
    width, height, x, y = (int(g) for g in match.groups())
    assert y + height <= 1920


def test_empty_plan_is_refused(fake_info: MediaInfo) -> None:
    with pytest.raises(RenderError, match="no redactions"):
        build_filter_complex(plan_of(), fake_info)


def test_keyframes_produce_time_varying_expressions(fake_info: MediaInfo) -> None:
    frames = (
        Keyframe(time=2.0, rect=Rect(x=100, y=100, width=200, height=80)),
        Keyframe(time=3.5, rect=Rect(x=300, y=140, width=200, height=80)),
        Keyframe(time=5.0, rect=Rect(x=500, y=100, width=200, height=80)),
    )
    plan = plan_of(record(tracking=TrackingMode.KEYFRAMES, keyframes=frames))
    graph, _ = build_filter_complex(plan, fake_info)
    assert "if(lt(t," in graph
    assert graph.count("if(lt(t,") >= 2


def test_moving_blur_uses_a_constant_crop_size(fake_info: MediaInfo) -> None:
    # A filter's output size cannot vary per frame, so the largest keyframe box
    # is used throughout, which over-covers rather than under-covers.
    frames = (
        Keyframe(time=2.0, rect=Rect(x=100, y=100, width=100, height=60)),
        Keyframe(time=5.0, rect=Rect(x=300, y=100, width=240, height=120)),
    )
    plan = plan_of(
        record(mode=RedactionMode.BLUR, tracking=TrackingMode.KEYFRAMES, keyframes=frames)
    )
    graph, _ = build_filter_complex(plan, fake_info)
    match = re.search(r"crop=(\d+):(\d+):", graph)
    assert match is not None
    assert (int(match.group(1)), int(match.group(2))) == (240, 120)


# --------------------------------------------------------------------------- #
# full command line
# --------------------------------------------------------------------------- #


def test_render_argv_shape(fake_tools: FFmpegTools, fake_info: MediaInfo) -> None:
    output = fake_info.path.with_name("out.mp4")
    argv, _ = build_render_argv(fake_tools, plan_of(record()), fake_info, output)

    assert argv[0] == str(fake_tools.ffmpeg)
    assert argv[-1] == str(output)
    assert "-filter_complex" in argv
    assert "-nostdin" in argv          # or ffmpeg eats the interactive prompts
    assert "-map" in argv
    assert "0:a?" in argv              # optional, so silent footage still renders
    assert "-c:a" in argv and "copy" in argv
    assert "-fps_mode" in argv and "passthrough" in argv


def test_render_argv_defaults_to_never_overwriting(
    fake_tools: FFmpegTools, fake_info: MediaInfo
) -> None:
    argv, _ = build_render_argv(fake_tools, plan_of(record()), fake_info, Path("out.mp4"))
    assert "-n" in argv
    assert "-y" not in argv


def test_render_argv_overwrites_only_when_asked(
    fake_tools: FFmpegTools, fake_info: MediaInfo
) -> None:
    argv, _ = build_render_argv(
        fake_tools, plan_of(record()), fake_info, Path("out.mp4"), overwrite=True
    )
    assert "-y" in argv
    assert "-n" not in argv


def test_source_appears_only_as_an_input(
    fake_tools: FFmpegTools, fake_info: MediaInfo
) -> None:
    output = fake_info.path.with_name("out.mp4")
    argv, _ = build_render_argv(fake_tools, plan_of(record()), fake_info, output)
    positions = [index for index, value in enumerate(argv) if value == str(fake_info.path)]
    assert positions, "source should appear as an input"
    for index in positions:
        assert argv[index - 1] == "-i", "source must only ever follow -i"
    assert argv[-1] != str(fake_info.path)


def test_metadata_is_stripped_by_default(
    fake_tools: FFmpegTools, fake_info: MediaInfo
) -> None:
    argv, _ = build_render_argv(fake_tools, plan_of(record()), fake_info, Path("out.mp4"))
    assert "-map_metadata" in argv
    assert argv[argv.index("-map_metadata") + 1] == "-1"
    assert "-sn" in argv and "-dn" in argv


def test_metadata_can_be_kept_explicitly(
    fake_tools: FFmpegTools, fake_info: MediaInfo
) -> None:
    argv, _ = build_render_argv(
        fake_tools, plan_of(record()), fake_info, Path("out.mp4"),
        settings=RenderSettings(strip_metadata=False),
    )
    assert "-map_metadata" not in argv


def test_settings_are_reflected_in_the_command(
    fake_tools: FFmpegTools, fake_info: MediaInfo
) -> None:
    settings = RenderSettings(crf=12, preset="veryslow")
    argv, _ = build_render_argv(
        fake_tools, plan_of(record()), fake_info, Path("out.mp4"), settings=settings
    )
    assert argv[argv.index("-crf") + 1] == "12"
    assert argv[argv.index("-preset") + 1] == "veryslow"
    assert "crf=12" in settings.describe()


def test_no_argument_is_a_shell_string(
    fake_tools: FFmpegTools, fake_info: MediaInfo
) -> None:
    # Everything is passed as a list with shell=False, so no argument should ever
    # need shell metacharacter quoting.
    argv, _ = build_render_argv(fake_tools, plan_of(record()), fake_info, Path("out.mp4"))
    assert all(isinstance(part, str) for part in argv)
    assert not any(part.startswith("sh ") or " && " in part for part in argv)

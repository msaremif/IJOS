"""Plan validation and serialisation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from video_redact.errors import PlanError
from video_redact.geometry import Rect
from video_redact.plan import (
    Keyframe,
    RedactionMode,
    RedactionPlan,
    RedactionRecord,
    TrackingMode,
    scan_for_probable_sensitive_values,
)


def make_record(**overrides: object) -> RedactionRecord:
    defaults: dict[str, object] = {
        "id": "R1",
        "description": "National ID",
        "start": 14.2,
        "end": 21.5,
        "rect": Rect(x=100, y=100, width=200, height=60),
    }
    defaults.update(overrides)
    return RedactionRecord(**defaults)  # type: ignore[arg-type]


def make_plan(*records: RedactionRecord) -> RedactionPlan:
    return RedactionPlan(
        source="clip.mp4",
        frame_width=1280,
        frame_height=720,
        duration=30.0,
        records=records,
    )


def test_defaults_to_solid_and_static() -> None:
    record = make_record()
    assert record.mode is RedactionMode.SOLID
    assert record.tracking is TrackingMode.STATIC
    assert record.mode.guarantees_unreadable


def test_blur_and_pixelate_do_not_guarantee_unreadability() -> None:
    assert not RedactionMode.BLUR.guarantees_unreadable
    assert not RedactionMode.PIXELATE.guarantees_unreadable


@pytest.mark.parametrize("bad_id", ["", " ", "-leading", "_leading", "a" * 65, "has space", "a/b"])
def test_rejects_bad_ids(bad_id: str) -> None:
    with pytest.raises(PlanError):
        make_record(id=bad_id)


def test_requires_a_description() -> None:
    with pytest.raises(PlanError):
        make_record(description="")
    with pytest.raises(PlanError):
        make_record(description="   ")


def test_rejects_inverted_or_empty_interval() -> None:
    with pytest.raises(Exception):
        make_record(start=10.0, end=10.0)
    with pytest.raises(Exception):
        make_record(start=10.0, end=5.0)


def test_solid_rejects_a_strength_parameter() -> None:
    with pytest.raises(PlanError):
        make_record(mode=RedactionMode.SOLID, strength=20)


@pytest.mark.parametrize("strength", [0, -1, 500, True])
def test_rejects_bad_strength(strength: object) -> None:
    with pytest.raises(PlanError):
        make_record(mode=RedactionMode.BLUR, strength=strength)


def test_effective_strength_defaults_are_nonzero_for_obscuring_modes() -> None:
    assert make_record(mode=RedactionMode.BLUR).effective_strength() > 0
    assert make_record(mode=RedactionMode.PIXELATE).effective_strength() > 0
    assert make_record(mode=RedactionMode.SOLID).effective_strength() == 0
    assert make_record(mode=RedactionMode.BLUR, strength=42).effective_strength() == 42


def test_static_record_may_not_carry_keyframes() -> None:
    frames = (
        Keyframe(time=15.0, rect=Rect(x=0, y=0, width=10, height=10)),
        Keyframe(time=16.0, rect=Rect(x=5, y=0, width=10, height=10)),
    )
    with pytest.raises(PlanError):
        make_record(tracking=TrackingMode.STATIC, keyframes=frames)


def test_keyframe_tracking_needs_at_least_two_ordered_keyframes() -> None:
    one = (Keyframe(time=15.0, rect=Rect(x=0, y=0, width=10, height=10)),)
    with pytest.raises(PlanError):
        make_record(tracking=TrackingMode.KEYFRAMES, keyframes=one)

    unordered = (
        Keyframe(time=17.0, rect=Rect(x=0, y=0, width=10, height=10)),
        Keyframe(time=15.0, rect=Rect(x=5, y=0, width=10, height=10)),
    )
    with pytest.raises(PlanError):
        make_record(tracking=TrackingMode.KEYFRAMES, keyframes=unordered)


def test_keyframes_must_lie_within_the_interval() -> None:
    outside = (
        Keyframe(time=1.0, rect=Rect(x=0, y=0, width=10, height=10)),
        Keyframe(time=2.0, rect=Rect(x=5, y=0, width=10, height=10)),
    )
    with pytest.raises(PlanError):
        make_record(tracking=TrackingMode.KEYFRAMES, keyframes=outside)


def test_duplicate_ids_are_rejected() -> None:
    with pytest.raises(PlanError):
        make_plan(make_record(id="R1"), make_record(id="R1"))


def test_json_round_trip_preserves_everything() -> None:
    plan = make_plan(
        make_record(id="R1"),
        make_record(id="R2", mode=RedactionMode.BLUR, strength=40, notes="left edge"),
    )
    restored = RedactionPlan.from_dict(json.loads(plan.to_json()))
    assert restored.records == plan.records
    assert restored.source == plan.source
    assert restored.duration == pytest.approx(plan.duration)


def test_saved_plan_is_human_readable(tmp_path: Path) -> None:
    plan = make_plan(make_record())
    path = tmp_path / "plan.json"
    plan.save(path)
    text = path.read_text(encoding="utf-8")
    assert "\n" in text and '  "id": "R1"' in text
    assert "00:00:14.200" in text  # timestamps stored readably, not as raw floats
    assert not list(tmp_path.glob("*.partial"))


def test_load_rejects_unknown_record_field(tmp_path: Path) -> None:
    # A misspelled key must fail loudly. Silently falling back to a default is
    # how a plan ends up rendering something other than what was reviewed.
    plan = make_plan(make_record())
    data = json.loads(plan.to_json())
    data["redactions"][0]["moode"] = "blur"
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(PlanError, match="unrecognised"):
        RedactionPlan.load(path)


def test_load_rejects_unknown_plan_field(tmp_path: Path) -> None:
    data = json.loads(make_plan(make_record()).to_json())
    data["surprise"] = 1
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(PlanError):
        RedactionPlan.load(path)


def test_load_rejects_unknown_mode(tmp_path: Path) -> None:
    data = json.loads(make_plan(make_record()).to_json())
    data["redactions"][0]["mode"] = "obliterate"
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(PlanError, match="unknown mode"):
        RedactionPlan.load(path)


def test_load_rejects_a_future_format_version(tmp_path: Path) -> None:
    data = json.loads(make_plan(make_record()).to_json())
    data["plan_format_version"] = "99"
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(PlanError):
        RedactionPlan.load(path)


def test_load_rejects_malformed_json(tmp_path: Path) -> None:
    path = tmp_path / "plan.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(PlanError):
        RedactionPlan.load(path)


def test_load_reports_a_missing_file(tmp_path: Path) -> None:
    with pytest.raises(PlanError):
        RedactionPlan.load(tmp_path / "absent.json")


def test_validate_against_media_clamps_rectangles() -> None:
    plan = make_plan(make_record(rect=Rect(x=1200, y=700, width=400, height=400)))
    checked = plan.validate_against_media(width=1280, height=720, duration=30.0)
    assert checked.records[0].rect == Rect(x=1200, y=700, width=80, height=20)


def test_validate_against_media_rejects_an_interval_past_the_end() -> None:
    plan = make_plan(make_record(start=40.0, end=45.0))
    with pytest.raises(PlanError, match="R1"):
        plan.validate_against_media(width=1280, height=720, duration=30.0)


def test_validate_against_media_rejects_a_region_outside_the_frame() -> None:
    plan = make_plan(make_record(rect=Rect(x=5000, y=0, width=100, height=100)))
    with pytest.raises(PlanError, match="R1"):
        plan.validate_against_media(width=1280, height=720, duration=30.0)


def test_sensitive_value_heuristic_flags_long_digit_runs() -> None:
    flagged = make_plan(make_record(description="ID 1234567890"))
    assert scan_for_probable_sensitive_values(flagged)

    clean = make_plan(make_record(description="National ID"))
    assert not scan_for_probable_sensitive_values(clean)


def test_sensitive_value_heuristic_checks_notes_too() -> None:
    flagged = make_plan(make_record(notes="visible: 555-123-4567"))
    assert scan_for_probable_sensitive_values(flagged)

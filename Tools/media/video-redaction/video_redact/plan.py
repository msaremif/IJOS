"""The redaction plan: the reviewable record of what will be covered, and when.

The plan is the tool's contract with the operator. It is written to disk in
human-readable JSON *before* any rendering happens, so that what was approved
can be compared against what was produced, and so a render can be repeated
non-interactively from an approved file.

Loading is strict. Unknown fields are rejected rather than ignored, because a
misspelled key that is silently dropped -- "mode" written as "moode", falling
back to a default -- is exactly the class of failure that produces a video the
operator believes is redacted and which is not.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, replace
from enum import StrEnum
from pathlib import Path
from typing import Any, Final, Self

from .errors import PlanError
from .geometry import Rect
from .timecode import format_timecode, parse_timecode, validate_interval

__all__ = [
    "RedactionMode",
    "TrackingMode",
    "Keyframe",
    "RedactionRecord",
    "RedactionPlan",
    "PLAN_FORMAT_VERSION",
    "scan_for_probable_sensitive_values",
]

PLAN_FORMAT_VERSION: Final[str] = "1"

_ID_PATTERN: Final[re.Pattern[str]] = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")

_DEFAULT_BLUR_STRENGTH: Final[int] = 30
_DEFAULT_PIXELATE_STRENGTH: Final[int] = 24
_MAX_STRENGTH: Final[int] = 200


class RedactionMode(StrEnum):
    """How a region is obscured."""

    SOLID = "solid"
    """A fully opaque rectangle. Guarantees unreadability."""

    PRIVACY_TEXTURE = "privacy-texture"
    """A generated charcoal texture. Guarantees unreadability, like SOLID.

    The replacement values are synthesised from a constant and a pseudo-random
    generator; the source is not an input to the chain that produces them. See
    :mod:`video_redact.texture` for the argument in full.
    """

    BLUR = "blur"
    """A strong Gaussian blur. Reversibility is not guaranteed for small text."""

    PIXELATE = "pixelate"
    """Block averaging. Reversibility is not guaranteed for small text."""

    @property
    def guarantees_unreadable(self) -> bool:
        """Whether this mode destroys the underlying pixels outright.

        SOLID and PRIVACY_TEXTURE do: both replace every pixel of the region
        with a value computed without reference to the pixel it replaces. Blur
        and pixelation instead transform the original pixels, retaining
        low-frequency information, and published research has repeatedly
        recovered text from both. High-sensitivity identifiers must use one of
        the replacing modes.
        """
        return self in (RedactionMode.SOLID, RedactionMode.PRIVACY_TEXTURE)

    @property
    def replaces_pixels(self) -> bool:
        """Whether the fill is generated rather than derived from the source."""
        return self in (RedactionMode.SOLID, RedactionMode.PRIVACY_TEXTURE)


class TrackingMode(StrEnum):
    """How a region's position is determined over its interval."""

    STATIC = "static"
    """Fixed coordinates for the whole interval. The primary v0.1 case."""

    KEYFRAMES = "keyframes"
    """An operator-defined sequence of positions, interpolated between."""

    TRACKED = "tracked"
    """Positions produced by an automatic tracker. Assistive, not authoritative."""


@dataclass(frozen=True, slots=True)
class Keyframe:
    """A rectangle position at a specific time."""

    time: float
    rect: Rect

    def to_dict(self) -> dict[str, Any]:
        return {"time": format_timecode(self.time), "rect": self.rect.to_dict()}

    @classmethod
    def from_dict(cls, data: Any) -> Self:
        if not isinstance(data, dict):
            raise PlanError(f"Keyframe must be an object, got {type(data).__name__}")
        unexpected = data.keys() - {"time", "rect"}
        if unexpected:
            raise PlanError(
                f"Keyframe has unexpected field(s): {', '.join(sorted(unexpected))}"
            )
        if "time" not in data or "rect" not in data:
            raise PlanError("Keyframe requires both 'time' and 'rect'")
        return cls(time=parse_timecode(data["time"]), rect=Rect.from_dict(data["rect"]))


@dataclass(frozen=True, slots=True)
class RedactionRecord:
    """One redaction: a region, a mode, and the interval it applies to."""

    id: str
    description: str
    start: float
    end: float
    rect: Rect
    mode: RedactionMode = RedactionMode.SOLID
    tracking: TrackingMode = TrackingMode.STATIC
    notes: str = ""
    strength: int | None = None
    keyframes: tuple[Keyframe, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not _ID_PATTERN.match(self.id):
            raise PlanError(
                f"Redaction id {self.id!r} is invalid. Use 1-64 characters: letters, "
                f"digits, underscore, dot or hyphen, starting alphanumeric (e.g. 'R1')."
            )
        if not isinstance(self.description, str) or not self.description.strip():
            raise PlanError(
                f"Redaction {self.id} needs a description. It appears in the audit "
                f"manifest and is how a reviewer understands what was covered."
            )
        if not isinstance(self.mode, RedactionMode):
            raise PlanError(f"Redaction {self.id} has a non-enum mode: {self.mode!r}")
        if not isinstance(self.tracking, TrackingMode):
            raise PlanError(
                f"Redaction {self.id} has a non-enum tracking mode: {self.tracking!r}"
            )

        validate_interval(self.start, self.end)

        if self.strength is not None:
            if isinstance(self.strength, bool) or not isinstance(self.strength, int):
                raise PlanError(
                    f"Redaction {self.id} strength must be an integer, got {self.strength!r}"
                )
            if not (1 <= self.strength <= _MAX_STRENGTH):
                raise PlanError(
                    f"Redaction {self.id} strength {self.strength} is outside 1-{_MAX_STRENGTH}"
                )
            if self.mode.replaces_pixels:
                raise PlanError(
                    f"Redaction {self.id} is mode '{self.mode}', which replaces every "
                    f"pixel outright and has no strength parameter. Remove 'strength' "
                    f"or change the mode."
                )

        if self.tracking is TrackingMode.STATIC:
            if self.keyframes:
                raise PlanError(
                    f"Redaction {self.id} is tracking 'static' but defines keyframes. "
                    f"Use tracking 'keyframes' instead."
                )
        else:
            self._validate_keyframes()

    def _validate_keyframes(self) -> None:
        if len(self.keyframes) < 2:
            raise PlanError(
                f"Redaction {self.id} uses tracking '{self.tracking}' and needs at "
                f"least two keyframes, got {len(self.keyframes)}."
            )
        times = [k.time for k in self.keyframes]
        if times != sorted(times):
            raise PlanError(f"Redaction {self.id} keyframes are not in time order.")
        if len(set(times)) != len(times):
            raise PlanError(f"Redaction {self.id} has duplicate keyframe times.")
        # A tolerance avoids rejecting a plan whose keyframes were rounded when
        # written out at millisecond precision.
        tolerance = 0.002
        if times[0] < self.start - tolerance or times[-1] > self.end + tolerance:
            raise PlanError(
                f"Redaction {self.id} keyframes span "
                f"{format_timecode(times[0])}-{format_timecode(times[-1])}, outside its "
                f"interval {format_timecode(self.start)}-{format_timecode(self.end)}."
            )

    @property
    def duration(self) -> float:
        return self.end - self.start

    def effective_strength(self) -> int:
        """Strength for blur/pixelate, falling back to a deliberately strong default."""
        if self.strength is not None:
            return self.strength
        if self.mode is RedactionMode.BLUR:
            return _DEFAULT_BLUR_STRENGTH
        if self.mode is RedactionMode.PIXELATE:
            return _DEFAULT_PIXELATE_STRENGTH
        return 0

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": self.id,
            "description": self.description,
            "start": format_timecode(self.start),
            "end": format_timecode(self.end),
            "rect": self.rect.to_dict(),
            "mode": str(self.mode),
            "tracking": str(self.tracking),
            "notes": self.notes,
        }
        if self.strength is not None:
            data["strength"] = self.strength
        if self.keyframes:
            data["keyframes"] = [k.to_dict() for k in self.keyframes]
        return data

    @classmethod
    def from_dict(cls, data: Any) -> Self:
        if not isinstance(data, dict):
            raise PlanError(f"Redaction must be an object, got {type(data).__name__}")

        allowed = {
            "id", "description", "start", "end", "rect",
            "mode", "tracking", "notes", "strength", "keyframes",
        }
        unexpected = data.keys() - allowed
        if unexpected:
            raise PlanError(
                f"Redaction {data.get('id', '<no id>')!r} has unrecognised field(s): "
                f"{', '.join(sorted(unexpected))}. Refusing rather than ignoring them, "
                f"since a misspelled key would silently fall back to a default."
            )
        for required in ("id", "description", "start", "end", "rect"):
            if required not in data:
                raise PlanError(
                    f"Redaction {data.get('id', '<no id>')!r} is missing '{required}'"
                )

        return cls(
            id=data["id"],
            description=data["description"],
            start=parse_timecode(data["start"]),
            end=parse_timecode(data["end"]),
            rect=Rect.from_dict(data["rect"]),
            mode=_parse_enum(RedactionMode, data.get("mode", "solid"), "mode", data["id"]),
            tracking=_parse_enum(
                TrackingMode, data.get("tracking", "static"), "tracking", data["id"]
            ),
            notes=_require_str(data.get("notes", ""), "notes", data["id"]),
            strength=data.get("strength"),
            keyframes=tuple(Keyframe.from_dict(k) for k in data.get("keyframes", ())),
        )


def _parse_enum[E: StrEnum](enum_cls: type[E], value: Any, field_name: str, rid: Any) -> E:
    if not isinstance(value, str):
        raise PlanError(
            f"Redaction {rid!r} field '{field_name}' must be a string, "
            f"got {type(value).__name__}"
        )
    try:
        return enum_cls(value)
    except ValueError:
        options = ", ".join(str(m) for m in enum_cls)
        raise PlanError(
            f"Redaction {rid!r} has unknown {field_name} {value!r}. Valid: {options}"
        ) from None


def _require_str(value: Any, field_name: str, rid: Any) -> str:
    if not isinstance(value, str):
        raise PlanError(
            f"Redaction {rid!r} field '{field_name}' must be a string, "
            f"got {type(value).__name__}"
        )
    return value


@dataclass(frozen=True, slots=True)
class RedactionPlan:
    """A complete, reviewable set of redactions for one source video."""

    source: str
    frame_width: int
    frame_height: int
    duration: float
    records: tuple[RedactionRecord, ...] = ()
    source_sha256: str | None = None
    notes: str = ""
    plan_format_version: str = PLAN_FORMAT_VERSION
    extra: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        seen: dict[str, int] = {}
        for index, record in enumerate(self.records):
            if record.id in seen:
                raise PlanError(
                    f"Duplicate redaction id {record.id!r} at positions "
                    f"{seen[record.id]} and {index}. Ids must be unique so the "
                    f"manifest and verification can refer to them unambiguously."
                )
            seen[record.id] = index

    def validate_against_media(self, *, width: int, height: int, duration: float) -> RedactionPlan:
        """Confirm every record fits the actual media, returning a clamped plan.

        Called before rendering. A rectangle extending past the frame is trimmed;
        a rectangle entirely outside it, or an interval starting past the end of
        the video, is an error, since either means nothing would be covered.
        """
        checked: list[RedactionRecord] = []
        for record in self.records:
            try:
                validate_interval(record.start, record.end, duration=duration)
                rect = record.rect.clamped(frame_width=width, frame_height=height)
                keyframes = tuple(
                    Keyframe(time=k.time, rect=k.rect.clamped(frame_width=width, frame_height=height))
                    for k in record.keyframes
                )
            except Exception as exc:
                raise PlanError(f"Redaction {record.id}: {exc}") from exc
            checked.append(replace(record, rect=rect, keyframes=keyframes))
        return replace(self, records=tuple(checked), frame_width=width, frame_height=height, duration=duration)

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "plan_format_version": self.plan_format_version,
            "source": self.source,
            "frame_width": self.frame_width,
            "frame_height": self.frame_height,
            "duration": format_timecode(self.duration),
            "notes": self.notes,
            "redactions": [r.to_dict() for r in self.records],
        }
        if self.source_sha256 is not None:
            data["source_sha256"] = self.source_sha256
        if self.extra:
            data["extra"] = self.extra
        return data

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False) + "\n"

    def save(self, path: Path) -> None:
        """Write the plan atomically, so an interrupted write cannot truncate it."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_name(path.name + ".partial")
        temp.write_text(self.to_json(), encoding="utf-8")
        temp.replace(path)

    @classmethod
    def from_dict(cls, data: Any) -> Self:
        if not isinstance(data, dict):
            raise PlanError(f"Plan must be a JSON object, got {type(data).__name__}")

        allowed = {
            "plan_format_version", "source", "frame_width", "frame_height",
            "duration", "notes", "redactions", "source_sha256", "extra",
        }
        unexpected = data.keys() - allowed
        if unexpected:
            raise PlanError(
                f"Plan has unrecognised field(s): {', '.join(sorted(unexpected))}"
            )

        version = data.get("plan_format_version", PLAN_FORMAT_VERSION)
        if str(version) != PLAN_FORMAT_VERSION:
            raise PlanError(
                f"Plan format version {version!r} is not supported by this tool "
                f"(expected {PLAN_FORMAT_VERSION!r})."
            )
        for required in ("source", "frame_width", "frame_height", "duration"):
            if required not in data:
                raise PlanError(f"Plan is missing required field '{required}'")

        raw_records = data.get("redactions", [])
        if not isinstance(raw_records, list):
            raise PlanError("Plan field 'redactions' must be a list")

        return cls(
            source=_require_str(data["source"], "source", "<plan>"),
            frame_width=_require_int(data["frame_width"], "frame_width"),
            frame_height=_require_int(data["frame_height"], "frame_height"),
            duration=parse_timecode(data["duration"]),
            records=tuple(RedactionRecord.from_dict(r) for r in raw_records),
            source_sha256=data.get("source_sha256"),
            notes=_require_str(data.get("notes", ""), "notes", "<plan>"),
            extra=data.get("extra", {}) or {},
        )

    @classmethod
    def load(cls, path: Path) -> Self:
        path = Path(path)
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise PlanError(f"Cannot read plan {path}: {exc}") from exc
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise PlanError(f"Plan {path} is not valid JSON: {exc}") from exc
        return cls.from_dict(data)


def _require_int(value: Any, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise PlanError(f"Plan field '{field_name}' must be an integer, got {value!r}")
    if value <= 0:
        raise PlanError(f"Plan field '{field_name}' must be positive, got {value}")
    return value


# A run of digits long enough to be an identifier rather than a word.
_DIGIT_RUN: Final[re.Pattern[str]] = re.compile(r"\d[\d\s.\-]{6,}")


def scan_for_probable_sensitive_values(plan: RedactionPlan) -> list[str]:
    """Warn where a description or note may itself contain a sensitive value.

    The audit manifest records descriptions in cleartext, so a description of
    "1234567890" would defeat the point of redacting it. This is a deliberately
    crude heuristic looking for long digit runs; it warns and never blocks, and
    it cannot be relied on to find every case. Judging what is sensitive remains
    the operator's job.
    """
    warnings: list[str] = []
    for record in plan.records:
        for field_name, text in (("description", record.description), ("notes", record.notes)):
            if text and _DIGIT_RUN.search(text):
                warnings.append(
                    f"Redaction {record.id}: {field_name} contains a long digit run and "
                    f"may hold the sensitive value itself. Describe the kind of data "
                    f'("National ID"), not the value.'
                )
    return warnings

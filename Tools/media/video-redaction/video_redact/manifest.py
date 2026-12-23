"""The audit artifact written alongside each output.

The manifest answers, months later: which source produced this file, what was
covered, how, with what encoder, and did verification actually pass. It is a
sidecar file, never embedded in the video.

Two deliberate omissions, both privacy-driven:

* The manifest records only *descriptions* of what was covered, never values.
  "National ID" is recorded; "1234567890" must never be. A crude heuristic warns
  when a description looks like it contains an identifier, but the operator is
  responsible for the wording.
* Only the source's basename is recorded, not its full path. A path such as
  ``/Users/x/Projects/interview-with-<name>/raw.mov`` can itself identify a
  source. The SHA-256 already identifies the file unambiguously.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

from .paths import sha256_file
from .plan import RedactionPlan
from .probe import MediaInfo
from .render import RenderSettings
from .timecode import format_timecode
from .verify import Status, VerificationReport

__all__ = ["build_manifest", "write_manifest", "MANIFEST_SUFFIX", "MANIFEST_VERSION"]

logger = logging.getLogger(__name__)

MANIFEST_SUFFIX: Final[str] = ".manifest.json"
MANIFEST_VERSION: Final[str] = "1"


@dataclass(frozen=True, slots=True)
class ManifestPaths:
    """Where a manifest goes for a given output."""

    output: Path

    @property
    def manifest(self) -> Path:
        return self.output.with_name(self.output.name + MANIFEST_SUFFIX)


def build_manifest(
    *,
    plan: RedactionPlan,
    source_info: MediaInfo,
    output: Path,
    settings: RenderSettings,
    report: VerificationReport | None,
    tool_version: str,
    ffmpeg_version: str,
    filter_complex: str | None = None,
) -> dict[str, Any]:
    """Assemble the manifest as a plain dictionary.

    Hashing the output reads the whole file, so this is called once, after
    verification.
    """
    source_hash = sha256_file(source_info.path)
    output_hash = sha256_file(output) if output.is_file() else None

    redactions: list[dict[str, Any]] = []
    for record in plan.records:
        entry: dict[str, Any] = {
            "id": record.id,
            "description": record.description,
            "start": format_timecode(record.start),
            "end": format_timecode(record.end),
            "duration_seconds": round(record.duration, 3),
            "rect": record.rect.to_dict(),
            "mode": str(record.mode),
            "tracking": str(record.tracking),
            "guarantees_unreadable": record.mode.guarantees_unreadable,
            "notes": record.notes,
        }
        if record.mode is not None and not record.mode.guarantees_unreadable:
            entry["strength"] = record.effective_strength()
        if record.keyframes:
            entry["keyframe_count"] = len(record.keyframes)
        redactions.append(entry)

    verification: dict[str, Any] = {"performed": report is not None}
    if report is not None:
        verification.update(
            {
                "verified": report.ok,
                "summary": report.summary(),
                "failures": len(report.failures),
                "needing_review": len(report.needs_review),
                "warnings": len(report.warnings),
                "findings": [
                    {
                        "check": finding.check,
                        "status": str(finding.status),
                        "redaction_id": finding.redaction_id,
                        "detail": finding.detail,
                        "measurements": {
                            key: round(value, 4)
                            for key, value in finding.measurements.items()
                        },
                    }
                    for finding in report.findings
                    if finding.status is not Status.PASS or finding.redaction_id
                ],
            }
        )

    manifest: dict[str, Any] = {
        "manifest_version": MANIFEST_VERSION,
        "tool": "video-redact",
        "tool_version": tool_version,
        "processed_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "engine": ffmpeg_version,
        "source": {
            # Basename only: a full path can identify a source.
            "filename": source_info.path.name,
            "sha256": source_hash,
            "size_bytes": source_info.size_bytes,
            "duration": format_timecode(source_info.duration),
            "displayed_resolution": f"{source_info.display_width}x{source_info.display_height}",
            "rotation_metadata": source_info.rotation,
            "frame_rate": round(source_info.fps, 4),
            "video_codec": source_info.video_codec,
            "audio_codec": source_info.audio_codec,
        },
        "output": {
            "filename": output.name,
            "sha256": output_hash,
            "size_bytes": output.stat().st_size if output.is_file() else None,
        },
        "render_settings": settings.to_dict(),
        "redaction_count": len(plan.records),
        "redactions": redactions,
        "verification": verification,
        "notice": (
            "Descriptions in this manifest name the kind of information covered, "
            "never its value. Blur and pixelation reduce legibility but do not "
            "destroy the underlying pixels; only mode 'solid' does."
        ),
    }
    if filter_complex is not None:
        manifest["filter_complex"] = filter_complex
    return manifest


def write_manifest(manifest: dict[str, Any], output: Path) -> Path:
    """Write the manifest beside the output video, atomically."""
    destination = ManifestPaths(Path(output)).manifest
    text = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    temp = destination.with_name(destination.name + ".partial")
    temp.write_text(text, encoding="utf-8")
    temp.replace(destination)
    logger.info("Audit manifest written: %s", destination)
    return destination

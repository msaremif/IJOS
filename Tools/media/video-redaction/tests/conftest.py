"""Shared fixtures.

No video fixtures are committed. Test media is generated on demand with
ffmpeg's synthetic sources, which keeps the repository free of binary blobs and
guarantees no real footage is ever used in a test.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from video_redact.ffmpeg import FFmpegTools, discover_tools
from video_redact.probe import MediaInfo, probe_media

FFMPEG_PRESENT = shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None

requires_ffmpeg = pytest.mark.skipif(
    not FFMPEG_PRESENT, reason="ffmpeg and ffprobe are required for this test"
)


@pytest.fixture(scope="session")
def tools() -> FFmpegTools:
    if not FFMPEG_PRESENT:
        pytest.skip("ffmpeg not installed")
    return discover_tools()


@pytest.fixture(scope="session")
def tiny_video(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A 3 second 320x240 clip with audio, built with lavfi sources."""
    if not FFMPEG_PRESENT:
        pytest.skip("ffmpeg not installed")
    directory = tmp_path_factory.mktemp("media")
    target = directory / "tiny.mp4"
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "lavfi", "-i", "testsrc2=size=320x240:rate=15",
            "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
            "-t", "3",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest",
            str(target),
        ],
        check=True,
        capture_output=True,
    )
    return target


@pytest.fixture(scope="session")
def tiny_info(tools: FFmpegTools, tiny_video: Path) -> MediaInfo:
    return probe_media(tools, tiny_video)


@pytest.fixture
def fake_tools(tmp_path: Path) -> FFmpegTools:
    """Tool paths for tests that only build command lines and never execute them."""
    return FFmpegTools(
        ffmpeg=tmp_path / "ffmpeg",
        ffprobe=tmp_path / "ffprobe",
        ffmpeg_version="ffmpeg version test",
    )


@pytest.fixture
def fake_info(tmp_path: Path) -> MediaInfo:
    """A media description for pure command-generation tests."""
    return MediaInfo(
        path=tmp_path / "source.mp4",
        duration=30.0,
        coded_width=1280,
        coded_height=720,
        rotation=0,
        fps=30.0,
        video_codec="h264",
        audio_codec="aac",
        pix_fmt="yuv420p",
        nb_frames=900,
        size_bytes=1_000_000,
        container="mov,mp4",
    )

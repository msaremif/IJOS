"""Output naming and source-overwrite prevention.

The tool's central promise is that the original video survives. These are the
tests for that promise, so they are deliberately exhaustive about the ways two
paths can turn out to be the same file.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from video_redact.errors import SafetyError
from video_redact.paths import (
    OUTPUT_SUFFIX,
    assert_output_safe,
    assert_source_readable,
    default_output_path,
    find_git_root,
    sha256_file,
)


def make_source(directory: Path, name: str = "clip.mp4") -> Path:
    path = directory / name
    path.write_bytes(b"not really a video, but a real file" * 10)
    return path


# --------------------------------------------------------------------------- #
# output naming
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("clip.mp4", "clip.redacted.mp4"),
        ("interview.mov", "interview.redacted.mp4"),
        ("no-extension", "no-extension.redacted.mp4"),
        ("dotted.name.here.mp4", "dotted.name.here.redacted.mp4"),
        ("clip.redacted.mp4", "clip.redacted.redacted.mp4"),
    ],
)
def test_default_output_name(tmp_path: Path, source: str, expected: str) -> None:
    assert default_output_path(tmp_path / source).name == expected


def test_default_output_sits_beside_the_source(tmp_path: Path) -> None:
    source = tmp_path / "sub" / "clip.mp4"
    assert default_output_path(source).parent == source.parent


def test_output_suffix_is_mp4() -> None:
    assert OUTPUT_SUFFIX.endswith(".mp4")


def test_default_output_never_equals_the_source(tmp_path: Path) -> None:
    for name in ("clip.mp4", "clip.redacted.mp4", "x.MP4"):
        source = tmp_path / name
        assert default_output_path(source) != source


# --------------------------------------------------------------------------- #
# source readability
# --------------------------------------------------------------------------- #


def test_rejects_a_missing_source(tmp_path: Path) -> None:
    with pytest.raises(SafetyError):
        assert_source_readable(tmp_path / "absent.mp4")


def test_rejects_a_directory(tmp_path: Path) -> None:
    with pytest.raises(SafetyError):
        assert_source_readable(tmp_path)


def test_rejects_an_empty_file(tmp_path: Path) -> None:
    empty = tmp_path / "empty.mp4"
    empty.touch()
    with pytest.raises(SafetyError):
        assert_source_readable(empty)


def test_resolves_to_an_absolute_path(tmp_path: Path) -> None:
    source = make_source(tmp_path)
    assert assert_source_readable(source).is_absolute()


# --------------------------------------------------------------------------- #
# overwrite prevention
# --------------------------------------------------------------------------- #


def test_refuses_output_identical_to_source(tmp_path: Path) -> None:
    source = make_source(tmp_path)
    with pytest.raises(SafetyError, match="over the source"):
        assert_output_safe(source, source)


def test_refuses_even_with_allow_existing(tmp_path: Path) -> None:
    # --force must never be able to destroy the original.
    source = make_source(tmp_path)
    with pytest.raises(SafetyError, match="over the source"):
        assert_output_safe(source, source, allow_existing=True)


def test_refuses_a_relative_path_that_resolves_to_the_source(tmp_path: Path) -> None:
    source = make_source(tmp_path)
    indirect = tmp_path / "sub" / ".." / "clip.mp4"
    (tmp_path / "sub").mkdir()
    with pytest.raises(SafetyError, match="over the source"):
        assert_output_safe(source, indirect, allow_existing=True)


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX symlinks")
def test_refuses_a_symlink_pointing_at_the_source(tmp_path: Path) -> None:
    source = make_source(tmp_path)
    link = tmp_path / "link.mp4"
    link.symlink_to(source)
    with pytest.raises(SafetyError, match="over the source"):
        assert_output_safe(source, link, allow_existing=True)


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX hardlinks")
def test_refuses_a_hardlink_to_the_source(tmp_path: Path) -> None:
    source = make_source(tmp_path)
    hard = tmp_path / "hard.mp4"
    os.link(source, hard)
    with pytest.raises(SafetyError, match="same file"):
        assert_output_safe(source, hard, allow_existing=True)


def test_refuses_a_case_variant_on_a_case_insensitive_volume(tmp_path: Path) -> None:
    """On APFS and HFS+, CLIP.MP4 is the same file as clip.mp4."""
    source = make_source(tmp_path, "clip.mp4")
    variant = tmp_path / "CLIP.MP4"
    if not variant.exists():
        pytest.skip("filesystem is case-sensitive; the hazard does not arise here")
    with pytest.raises(SafetyError):
        assert_output_safe(source, variant, allow_existing=True)


def test_refuses_an_existing_output_without_force(tmp_path: Path) -> None:
    source = make_source(tmp_path)
    existing = tmp_path / "out.mp4"
    existing.write_bytes(b"previous output")
    with pytest.raises(SafetyError, match="already exists"):
        assert_output_safe(source, existing)


def test_allows_an_existing_output_with_force(tmp_path: Path) -> None:
    source = make_source(tmp_path)
    existing = tmp_path / "out.mp4"
    existing.write_bytes(b"previous output")
    assert assert_output_safe(source, existing, allow_existing=True) == existing.resolve()


def test_refuses_an_output_that_is_a_directory(tmp_path: Path) -> None:
    source = make_source(tmp_path)
    directory = tmp_path / "outdir"
    directory.mkdir()
    with pytest.raises(SafetyError):
        assert_output_safe(source, directory, allow_existing=True)


def test_refuses_a_missing_output_directory(tmp_path: Path) -> None:
    source = make_source(tmp_path)
    with pytest.raises(SafetyError, match="does not exist"):
        assert_output_safe(source, tmp_path / "nope" / "out.mp4")


def test_accepts_a_distinct_output(tmp_path: Path) -> None:
    source = make_source(tmp_path)
    resolved = assert_output_safe(source, default_output_path(source))
    assert resolved.name == "clip.redacted.mp4"
    assert resolved != source.resolve()


# --------------------------------------------------------------------------- #
# repository detection and hashing
# --------------------------------------------------------------------------- #


def test_find_git_root_detects_a_directory_marker(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()
    nested = tmp_path / "a" / "b"
    nested.mkdir(parents=True)
    assert find_git_root(nested) == tmp_path.resolve()


def test_find_git_root_detects_a_file_marker(tmp_path: Path) -> None:
    # Worktrees and submodules use a .git *file*.
    (tmp_path / ".git").write_text("gitdir: /elsewhere", encoding="utf-8")
    assert find_git_root(tmp_path) == tmp_path.resolve()


def test_find_git_root_returns_none_outside_a_repository(tmp_path: Path) -> None:
    assert find_git_root(tmp_path) is None


def test_sha256_matches_hashlib(tmp_path: Path) -> None:
    import hashlib

    source = make_source(tmp_path)
    assert sha256_file(source) == hashlib.sha256(source.read_bytes()).hexdigest()


def test_sha256_streams_a_file_larger_than_one_chunk(tmp_path: Path) -> None:
    import hashlib

    big = tmp_path / "big.bin"
    payload = bytes(range(256)) * 8192  # 2 MiB, larger than the 1 MiB chunk
    big.write_bytes(payload)
    assert sha256_file(big) == hashlib.sha256(payload).hexdigest()

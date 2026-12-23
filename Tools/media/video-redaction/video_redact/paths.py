"""Output naming, source protection, and repository-location checks.

The single most important guarantee this tool makes is that the original video
survives unchanged. Everything in this module exists to enforce that, and the
checks here are deliberately redundant: an operator who loses the only copy of
source footage cannot recover it, so several overlapping cheap checks are worth
more than one clever one.

macOS specifics are handled explicitly. APFS is case-insensitive by default, so
``clip.mp4`` and ``CLIP.MP4`` are the same file even though the strings differ,
and ``Path.resolve()`` will not tell you so.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Final

from .errors import SafetyError

__all__ = [
    "OUTPUT_SUFFIX",
    "default_output_path",
    "assert_source_readable",
    "assert_output_safe",
    "find_git_root",
    "sha256_file",
]

OUTPUT_SUFFIX: Final[str] = ".redacted.mp4"
_HASH_CHUNK: Final[int] = 1024 * 1024


def default_output_path(source: Path) -> Path:
    """Return ``<original-name>.redacted.mp4`` beside the source.

    ``interview.mov`` becomes ``interview.redacted.mp4``. Re-running on an
    already-redacted file yields ``interview.redacted.redacted.mp4``, which is
    ugly but honest, and never collides with the first output.
    """
    source = Path(source)
    return source.with_name(source.stem + OUTPUT_SUFFIX)


def assert_source_readable(source: Path) -> Path:
    """Resolve the source and confirm it is a readable regular file.

    Returns:
        The fully resolved absolute path.

    Raises:
        SafetyError: the path is missing, is a directory, or cannot be read.
    """
    source = Path(source).expanduser()
    try:
        resolved = source.resolve(strict=True)
    except FileNotFoundError as exc:
        raise SafetyError(f"Source video not found: {source}") from exc
    except OSError as exc:
        raise SafetyError(f"Cannot resolve source video {source}: {exc}") from exc

    if resolved.is_dir():
        raise SafetyError(f"Source video is a directory, not a file: {resolved}")
    if not resolved.is_file():
        raise SafetyError(
            f"Source video is not a regular file: {resolved}. Named pipes and "
            f"devices are not supported, since the tool must be able to re-read "
            f"the source during verification."
        )
    if not os.access(resolved, os.R_OK):
        raise SafetyError(f"Source video is not readable: {resolved}")
    if resolved.stat().st_size == 0:
        raise SafetyError(f"Source video is empty (0 bytes): {resolved}")

    return resolved


def assert_output_safe(source: Path, output: Path, *, allow_existing: bool = False) -> Path:
    """Confirm writing to ``output`` cannot damage ``source``.

    Four separate refusals, in increasing subtlety:

    1. The resolved paths are identical.
    2. ``os.path.samefile`` reports the same inode. This is what catches a
       case-different name on a case-insensitive volume, a symlink pointing back
       at the source, and a hardlink to it.
    3. The output already exists and ``allow_existing`` was not requested.
    4. The output's parent is missing or unwritable.

    Returns:
        The resolved absolute output path.

    Raises:
        SafetyError: any of the above.
    """
    source_resolved = Path(source).expanduser().resolve()
    output_expanded = Path(output).expanduser()

    # resolve(strict=False) so a not-yet-created output still normalises.
    output_resolved = output_expanded.resolve()

    if output_resolved == source_resolved:
        raise SafetyError(
            f"Refusing to write the output over the source video:\n  {source_resolved}\n"
            f"The original must always survive unchanged. Choose a different "
            f"output path."
        )

    if output_resolved.exists():
        try:
            if output_resolved.samefile(source_resolved):
                raise SafetyError(
                    f"Refusing to write the output over the source video.\n"
                    f"  source: {source_resolved}\n  output: {output_resolved}\n"
                    f"These are different names for the same file (a symlink, a "
                    f"hardlink, or a case-difference on a case-insensitive volume)."
                )
        except OSError:
            # If identity cannot be established, treat that as unsafe.
            raise SafetyError(
                f"Cannot confirm that the output {output_resolved} is a different "
                f"file from the source {source_resolved}. Refusing to continue."
            ) from None

        if output_resolved.is_dir():
            raise SafetyError(f"Output path is an existing directory: {output_resolved}")
        if not allow_existing:
            raise SafetyError(
                f"Output already exists: {output_resolved}\n"
                f"Refusing to overwrite it. Move it aside, choose another name, or "
                f"pass --force if replacing it is intended."
            )

    parent = output_resolved.parent
    if not parent.is_dir():
        raise SafetyError(f"Output directory does not exist: {parent}")
    if not os.access(parent, os.W_OK):
        raise SafetyError(f"Output directory is not writable: {parent}")

    return output_resolved


def find_git_root(path: Path) -> Path | None:
    """Return the enclosing Git working-tree root, or None.

    Used to keep intermediate frames and proxies out of version-controlled
    directories. Checks for ``.git`` as either a directory or a file, since a
    worktree or submodule uses a file.
    """
    current = Path(path).expanduser().resolve()
    if current.is_file():
        current = current.parent
    for candidate in (current, *current.parents):
        marker = candidate / ".git"
        if marker.is_dir() or marker.is_file():
            return candidate
    return None


def sha256_file(path: Path) -> str:
    """Stream a file's SHA-256, for the audit manifest.

    Streamed in fixed chunks so hashing an hour of 4K footage does not load it
    into memory.
    """
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while chunk := handle.read(_HASH_CHUNK):
            digest.update(chunk)
    return digest.hexdigest()

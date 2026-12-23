"""The scratch directory for frames, proxies and other intermediates.

Intermediate frames are the most dangerous artifacts this tool produces. They
are unredacted stills of exactly the material the operator is trying to protect,
they are small enough to be committed without noticing, and an image sitting in
a working tree is far easier to leak than a large video file.

So the workspace is created outside any Git working tree, refuses to be placed
inside one, and is removed on completion unless preservation is explicitly
requested.
"""

from __future__ import annotations

import logging
import shutil
import tempfile
from pathlib import Path
from types import TracebackType
from typing import Final, Self

from .errors import SafetyError
from .paths import find_git_root

__all__ = ["Workspace"]

logger = logging.getLogger(__name__)

_PREFIX: Final[str] = "video-redact-"


class Workspace:
    """A temporary directory for intermediates, with a guarded location.

    Use as a context manager:

        with Workspace() as ws:
            frame = ws.path("frame-0001.png")

    On exit the directory is deleted unless ``preserve`` was set, in which case
    its location is logged so the operator can inspect and then remove it.
    """

    __slots__ = ("_root", "_preserve", "_base", "_entered")

    def __init__(self, *, base: Path | None = None, preserve: bool = False) -> None:
        self._base = Path(base).expanduser().resolve() if base is not None else None
        self._preserve = preserve
        self._root: Path | None = None
        self._entered = False

        if self._base is not None:
            self._assert_base_safe(self._base)

    @staticmethod
    def _assert_base_safe(base: Path) -> None:
        """Refuse a base directory inside a Git working tree."""
        git_root = find_git_root(base)
        if git_root is not None:
            raise SafetyError(
                f"Refusing to create the working directory inside a Git working "
                f"tree.\n  requested: {base}\n  repository: {git_root}\n"
                f"Intermediate frames are unredacted stills of the sensitive "
                f"material and must not sit in version-controlled directories. "
                f"Choose a location outside the repository, or omit --work-dir to "
                f"use the system temporary directory."
            )
        if not base.is_dir():
            raise SafetyError(f"Working directory base does not exist: {base}")

    @property
    def root(self) -> Path:
        if self._root is None:
            raise SafetyError("Workspace has not been created; use it as a context manager.")
        return self._root

    @property
    def preserved(self) -> bool:
        return self._preserve

    def path(self, *parts: str) -> Path:
        """Return a path inside the workspace, creating parent directories."""
        target = self.root.joinpath(*parts)
        resolved = target.resolve()
        # Defend against a caller passing '..' and escaping the workspace.
        if resolved != self.root and self.root not in resolved.parents:
            raise SafetyError(
                f"Refusing to use a path outside the workspace: {target}"
            )
        resolved.parent.mkdir(parents=True, exist_ok=True)
        return resolved

    def subdir(self, name: str) -> Path:
        target = self.path(name)
        target.mkdir(parents=True, exist_ok=True)
        return target

    def __enter__(self) -> Self:
        if self._entered:
            raise SafetyError("Workspace is not re-entrant")
        self._entered = True
        self._root = Path(
            tempfile.mkdtemp(prefix=_PREFIX, dir=str(self._base) if self._base else None)
        ).resolve()

        # Belt and braces: even the system temporary directory is verified, in
        # case TMPDIR has been pointed somewhere unexpected.
        git_root = find_git_root(self._root)
        if git_root is not None:
            shutil.rmtree(self._root, ignore_errors=True)
            self._root = None
            raise SafetyError(
                f"The temporary directory resolved inside a Git working tree "
                f"({git_root}). Refusing to write intermediate frames there. "
                f"Check the TMPDIR environment variable."
            )

        logger.debug("workspace created at %s", self._root)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if self._root is None:
            return

        if self._preserve:
            logger.warning(
                "Working directory preserved at %s. It contains unredacted frames; "
                "delete it when finished.",
                self._root,
            )
            return

        if exc_type is not None:
            # Keep intermediates on failure so the operator can diagnose, but say
            # so loudly, because they are sensitive.
            logger.warning(
                "Run failed. Working directory kept for diagnosis at %s. It "
                "contains unredacted frames; delete it when finished.",
                self._root,
            )
            return

        shutil.rmtree(self._root, ignore_errors=True)
        logger.debug("workspace removed")
        self._root = None

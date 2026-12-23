"""The scratch workspace, and its refusal to sit inside a Git working tree."""

from __future__ import annotations

from pathlib import Path

import pytest

from video_redact.errors import SafetyError
from video_redact.workspace import Workspace


def test_creates_and_removes_itself(tmp_path: Path) -> None:
    with Workspace(base=tmp_path) as ws:
        root = ws.root
        assert root.is_dir()
        (root / "frame.png").write_bytes(b"x")
    assert not root.exists()


def test_keeps_intermediates_when_preserved(tmp_path: Path) -> None:
    with Workspace(base=tmp_path, preserve=True) as ws:
        root = ws.root
    assert root.is_dir()


def test_keeps_intermediates_after_a_failure(tmp_path: Path) -> None:
    # Kept deliberately, for diagnosis, with a warning that they are sensitive.
    root: Path | None = None
    with pytest.raises(RuntimeError):
        with Workspace(base=tmp_path) as ws:
            root = ws.root
            raise RuntimeError("render blew up")
    assert root is not None and root.is_dir()


def test_refuses_a_base_inside_a_git_working_tree(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()
    nested = tmp_path / "Tools" / "media"
    nested.mkdir(parents=True)
    with pytest.raises(SafetyError, match="Git working tree"):
        Workspace(base=nested)


def test_refuses_a_base_inside_a_git_worktree_file_marker(tmp_path: Path) -> None:
    (tmp_path / ".git").write_text("gitdir: /elsewhere", encoding="utf-8")
    with pytest.raises(SafetyError, match="Git working tree"):
        Workspace(base=tmp_path)


def test_refuses_a_missing_base(tmp_path: Path) -> None:
    with pytest.raises(SafetyError):
        Workspace(base=tmp_path / "absent")


def test_path_creates_parents(tmp_path: Path) -> None:
    with Workspace(base=tmp_path) as ws:
        target = ws.path("a", "b", "c.png")
        assert target.parent.is_dir()
        assert ws.root in target.parents


def test_path_refuses_to_escape_the_workspace(tmp_path: Path) -> None:
    with Workspace(base=tmp_path) as ws:
        with pytest.raises(SafetyError, match="outside the workspace"):
            ws.path("..", "..", "escaped.png")


def test_root_is_unavailable_before_entering(tmp_path: Path) -> None:
    workspace = Workspace(base=tmp_path)
    with pytest.raises(SafetyError):
        _ = workspace.root


def test_is_not_reentrant(tmp_path: Path) -> None:
    workspace = Workspace(base=tmp_path)
    with workspace:
        pass
    with pytest.raises(SafetyError, match="re-entrant"):
        with workspace:
            pass


def test_subdir_is_inside_the_workspace(tmp_path: Path) -> None:
    with Workspace(base=tmp_path) as ws:
        sub = ws.subdir("frames")
        assert sub.is_dir()
        assert ws.root in sub.parents

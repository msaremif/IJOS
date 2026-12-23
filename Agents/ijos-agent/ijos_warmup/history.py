"""The link to a repository that holds IJOS versions older than this repository's history.

The history of the distributed repository begins with 0.7.0. A machine that still holds
the private repository in which earlier versions were developed may link it
(`install.py history PATH`, SPECIFICATION section 5.2). Runs recorded under those
versions then continue from their own commits, read from that repository. Nothing is
copied from it, nothing is written to it, and without the link such a run is refused.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Final

from . import checks
from .checks import Check
from .gitio import Git, ProcessError
from .manifest import (
    LegacyVersion,
    Manifest,
    ManifestError,
    RetiredProduct,
    parse_legacy,
    parse_retired,
)

HISTORY_RELATIVE: Final[tuple[str, str]] = ("local", "history.json")
HISTORY_SCHEMA: Final[int] = 1
HISTORICAL_MANIFEST: Final[str] = "Agents/ijos-agent/manifest.json"
_DECLARED: Final[re.Pattern[str]] = re.compile(
    r"^\*\*Version:\*\* v?(\d+\.\d+(?:\.\d+)?)", re.MULTILINE
)


class HistoryError(RuntimeError):
    """The linked repository, or the link itself, cannot be used."""


@dataclass(frozen=True, slots=True)
class History:
    """A linked repository and the versions it holds."""

    root: Path
    root_commit: str
    versions: tuple[LegacyVersion, ...]
    retired: tuple[RetiredProduct, ...]

    def to_json(self) -> dict[str, Any]:
        return {
            "schema_version": HISTORY_SCHEMA,
            "repository": str(self.root),
            "root_commit": self.root_commit,
            "legacy_versions": {
                item.version: {"commit": item.commit, "source": item.source}
                for item in self.versions
            },
            "retired_products": {
                item.product: {"commit": item.commit, "source": item.source}
                for item in self.retired
            },
        }


def _verified(history: History, git: Git, required: tuple[str, ...]) -> None:
    """Every version of the link is a commit that holds the methodology."""
    if git.root_commits() != [history.root_commit]:
        raise HistoryError(f"{history.root} is not the repository that was linked")
    for item in history.versions:
        if git.resolve_commit(item.commit) != item.commit:
            raise HistoryError(f"{history.root} no longer holds IJOS {item.version}")
        missing = [path for path in required if git.show(item.commit, path) is None]
        if missing:
            raise HistoryError(f"IJOS {item.version} there lacks {', '.join(missing)}")


def _required(manifest: Manifest) -> tuple[str, ...]:
    return (manifest.process.path, *(spec.path for spec in manifest.skills))


def discover(root: Path, git: Git, manifest: Manifest) -> History:
    """Read which versions a historical repository holds. It is only read."""
    try:
        head = git.head()
        roots = git.root_commits()
        if head is None or len(roots) != 1:
            raise HistoryError(f"{root} is not a git repository with one root commit")
        recorded = git.show(head, HISTORICAL_MANIFEST)
        process = git.show(head, manifest.process.path)
        if recorded is None or process is None:
            raise HistoryError(f"{root} is not an IJOS repository")
        if roots[0] == manifest.repository.root_commit:
            raise HistoryError(f"{root} is a copy of this repository, not an earlier one")
        data = json.loads(recorded.decode("utf-8"))
        declared = _DECLARED.search(process.decode("utf-8"))
        if data["repository"]["root_commit"] != roots[0] or declared is None:
            raise HistoryError(f"{root} is not an IJOS repository")
        versions = [
            *parse_legacy(data),
            LegacyVersion(declared.group(1), head, "the linked repository's HEAD"),
        ]
        products = tuple(str(name) for name in data["products"])
        retired = parse_retired(data, products) if "retired_products" in data else ()
        history = History(root, roots[0], tuple(versions), retired)
        _verified(history, git, _required(manifest))
    except (KeyError, TypeError, ValueError, ProcessError) as exc:
        raise HistoryError(f"{root} cannot be read as an IJOS repository ({exc})") from exc
    return history


def load_history(agent_dir: Path, manifest: Manifest) -> History | None:
    """The recorded link, or `None` when there is none."""
    path = agent_dir.joinpath(*HISTORY_RELATIVE)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        raise HistoryError("local/history.json cannot be read") from exc
    try:
        if data["schema_version"] != HISTORY_SCHEMA:
            raise HistoryError("local/history.json has an unknown schema version")
        return History(
            Path(str(data["repository"])),
            str(data["root_commit"]),
            parse_legacy(data),
            parse_retired(data, manifest.products),
        )
    except (KeyError, TypeError, ManifestError) as exc:
        raise HistoryError("local/history.json is not a valid link") from exc


def with_history(
    agent_dir: Path, manifest: Manifest, git: Git | None
) -> tuple[Manifest, Git | None, Check]:
    """Extend the manifest and git with the linked versions.

    R6 never blocks a run: a run that needs a missing version is refused by B1.
    """
    try:
        history = load_history(agent_dir, manifest)
        if history is None:
            return manifest, git, checks.passed("R6", "none linked", mandatory=False)
        if git is None:
            raise HistoryError("git is unavailable (R1)")
        if not history.root.is_dir():
            raise HistoryError(f"{history.root} does not exist")
        earlier = Git(git.executable, history.root)
        _verified(history, earlier, _required(manifest))
    except (HistoryError, ProcessError) as exc:
        return manifest, git, checks.warned("R6", str(exc), mandatory=False)
    extended = replace(
        manifest,
        legacy_versions=(*manifest.legacy_versions, *history.versions),
        retired_products=(*manifest.retired_products, *history.retired),
    )
    names = ", ".join(item.version for item in history.versions)
    detail = f"{history.root} (IJOS {names})"
    return extended, replace(git, earlier=earlier), checks.passed("R6", detail, mandatory=False)

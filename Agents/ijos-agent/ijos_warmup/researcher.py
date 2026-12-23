"""The researcher configuration: one person's own profile and learning log.

It lives outside the installation (`Docs/ijos-process.md` section 9). Without one the
shipped, empty defaults apply. The controller reports which copy applies and checks that
it can be read; it never writes to it and never prints its content.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from . import checks
from .attestation import sha256_hex
from .checks import Check
from .repository import is_inside, same_path

DIRECTORY_VARIABLE: Final[str] = "IJOS_CONFIG_DIR"
DEFAULT_DIRECTORY: Final[tuple[str, str]] = (".config", "ijos")
STYLE_GUIDE: Final[str] = "Knowledge/style-guide-v1.md"


@dataclass(frozen=True, slots=True)
class PersonalFile:
    """A file a researcher may hold a private copy of."""

    name: str
    label: str
    title: str

    @property
    def shipped(self) -> str:
        return f"Knowledge/{self.name}"


PERSONAL_FILES: Final[tuple[PersonalFile, ...]] = (
    PersonalFile("owner-editorial-profile-v1.md", "Profile", "# Owner Editorial Profile"),
    PersonalFile("editorial-learning-log.md", "Learning log", "# Editorial Learning Log"),
)


def configured_directory(environ: Mapping[str, str] | None = None) -> tuple[Path, bool]:
    """The configuration directory, and whether the researcher named it explicitly."""
    source = os.environ if environ is None else environ
    named = source.get(DIRECTORY_VARIABLE, "").strip()
    if named:
        return Path(named).expanduser().absolute(), True
    return Path.home().joinpath(*DEFAULT_DIRECTORY), False


def _file_problem(path: Path, title: str) -> tuple[str | None, str | None]:
    """The hash of a personal file, or why it cannot be used."""
    try:
        data = path.read_bytes()
        text = data.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None, f"{path.name} cannot be read"
    first = next((line.strip() for line in text.lstrip("\ufeff").splitlines() if line.strip()), "")
    if first != title:
        return None, f"the first line of {path.name} is not '{title}'"
    return sha256_hex(data), None


def check_configuration(
    root: Path, environ: Mapping[str, str] | None = None
) -> tuple[Check, dict[str, Any]]:
    """D5: the researcher's own copies, where there are any, can be used.

    Returns the check and, for each personal file, the copy that applies.
    """
    directory, explicit = configured_directory(environ)
    files: dict[str, dict[str, Any]] = {
        spec.name: {"label": spec.label, "path": str(root / spec.shipped), "own": False}
        for spec in PERSONAL_FILES
    }
    facts: dict[str, Any] = {"directory": None, "files": files}
    if not directory.is_dir():
        if explicit:
            detail = f"{DIRECTORY_VARIABLE} names {directory}, which is not a directory"
            return checks.failed("D5", detail), facts
        return checks.passed("D5", "none; the shipped defaults apply"), facts
    if same_path(directory, root) or is_inside(directory.resolve(), root):
        return checks.failed("D5", "the configuration lies inside the installation"), facts
    problems: list[str] = []
    missing: list[str] = []
    for spec in PERSONAL_FILES:
        path = directory / spec.name
        if not path.exists():
            missing.append(spec.name)
            continue
        digest, problem = _file_problem(path, spec.title)
        if problem is not None:
            problems.append(problem)
            continue
        files[spec.name] = {
            "label": spec.label,
            "path": str(path),
            "own": True,
            "sha256": digest,
        }
    if problems:
        return checks.failed("D5", f"{directory}: {'; '.join(problems)}"), facts
    if len(missing) == len(PERSONAL_FILES):
        return checks.passed("D5", "none; the shipped defaults apply"), facts
    facts["directory"] = str(directory)
    if missing:
        detail = f"{directory}: {', '.join(missing)} missing; the shipped default applies"
        return checks.warned("D5", detail), facts
    return checks.passed("D5", str(directory)), facts

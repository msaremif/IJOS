#!/usr/bin/env python3
"""The IJOS installer: one installation, one entry point for each agent platform.

    python3 install.py [install] [--platform NAME ...] [--force]
    python3 install.py check
    python3 install.py version
    python3 install.py update [--to X.Y.Z]
    python3 install.py config [--from FOLDER]
    python3 install.py history FOLDER
    python3 install.py uninstall [--platform NAME ...]

Commands:

- `install`    link the skill for each platform found on this computer, or for the
               platforms named, then check the installation. Safe to run again;
- `check`      report the installation and every entry point; changes nothing;
- `version`    the installed IJOS version, release, exact revision and agent version;
- `update`     without `--to`: fetch the list of releases and show it. With `--to`:
               verify that release, move this installation to it, and return to the
               previous version if its installer fails. A new investigation does this by
               itself for the newest release; this command also installs another one;
- `config`     create the researcher configuration outside the installation;
- `history`    link a repository that holds IJOS versions older than 0.7.0;
- `uninstall`  remove the entry points and the records of this installation.

Exit codes: 0 done; 2 refused or failed; 64 usage error.

The entry points are symbolic links into this folder. Nothing is copied, no package is
installed, no administrator rights are needed, and nothing that this installer did not
create is replaced or removed.

This file must stay importable by old Python versions, so that its version check can
run; the controller package is imported only after that check.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Final, NoReturn

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ijos_warmup.manifest import Manifest
    from ijos_warmup.platforms import Platform
    from ijos_warmup.repository import Repository

MINIMUM_PYTHON: Final[tuple[int, int]] = (3, 12)
AGENT_DIR: Final[Path] = Path(__file__).resolve().parent
SKILL_DIRECTORY: Final[str] = "skill"
ROOT_INSTALLER: Final[str] = "install.py"
EXIT_OK: Final[int] = 0
EXIT_FAILED: Final[int] = 2
EXIT_USAGE: Final[int] = 64
COMMANDS: Final[tuple[str, ...]] = (
    "install",
    "check",
    "version",
    "update",
    "config",
    "history",
    "uninstall",
)
# Commands that only read the installation; every other command holds its lock alone.
READING_COMMANDS: Final[tuple[str, ...]] = ("check", "version")
PLATFORM_KEYS: Final[tuple[str, ...]] = ("claude", "codex", "antigravity")
CHECK_TIMEOUT: Final[float] = 300.0


class _UsageError(Exception):
    """The command line cannot be parsed."""


class _Refused(Exception):
    """The command stops before it changes anything."""


class _Parser(argparse.ArgumentParser):
    """An argument parser that raises instead of exiting with code 2."""

    def error(self, message: str) -> NoReturn:
        raise _UsageError(message + " (" + self.format_usage().strip() + ")")


def _prepare() -> None:
    """Make the controller package importable, without a bytecode cache in the installation."""
    sys.dont_write_bytecode = True
    location = str(AGENT_DIR)
    if location not in sys.path:
        sys.path.insert(0, location)


def _say(good: bool, text: str) -> None:
    print(("[OK]   " if good else "[FAIL] ") + text)


def _load() -> tuple[Manifest, Repository]:
    from ijos_warmup import repository
    from ijos_warmup.manifest import ManifestError, load_manifest

    try:
        return load_manifest(AGENT_DIR), repository.locate(AGENT_DIR)
    except ManifestError as exc:
        raise _Refused("the agent manifest cannot be used: " + str(exc)) from exc


def _verify_clone(manifest: Manifest, located: Repository) -> None:
    """R1 to R3: a complete git clone of the canonical repository, and git itself."""
    from ijos_warmup import checks, repository

    found, _facts = repository.verify_identity(located, manifest)
    problems = [
        check.detail + ". " + checks.REMEDIATION[check.id].removeprefix("Owner action: ")
        for check in (found[check_id] for check_id in ("R1", "R2", "R3"))
        if check.status == checks.FAIL
    ]
    if problems:
        raise _Refused("\n  ".join(problems))


# --------------------------------------------------------------------------- #
# Entry points
# --------------------------------------------------------------------------- #


def _skill() -> Path:
    return AGENT_DIR / SKILL_DIRECTORY


def _leads_here(link: Path) -> bool:
    """True for a link this installation made, also when its target is gone."""
    if not link.is_symlink():
        return False
    target = link.resolve()
    root = AGENT_DIR.parents[1]
    return target == _skill() or root in target.parents


def _platforms(keys: Sequence[str]) -> list[Platform]:
    from ijos_warmup.platforms import PLATFORMS

    return [platform for platform in PLATFORMS if platform.key in keys]


def _detected() -> list[str]:
    from ijos_warmup.platforms import PLATFORMS

    return [platform.key for platform in PLATFORMS if shutil.which(platform.command)]


def _linked() -> list[str]:
    from ijos_warmup.platforms import PLATFORMS

    return [platform.key for platform in PLATFORMS if _leads_here(platform.entry(os.environ))]


def _conflict(entry: Path, force: bool) -> str | None:
    """Why the entry point cannot be created without touching something foreign."""
    if entry.is_symlink():
        if _leads_here(entry) or force:
            return None
        return (
            str(entry) + " is a link to " + str(entry.resolve()) + ". If that installation is "
            "to be replaced, run the installer again with --force"
        )
    if entry.exists():
        return (
            str(entry) + " already holds a skill that this installer did not create. It is "
            "not touched. Move it away yourself, then run the installer again"
        )
    return None


def _link(entry: Path) -> str:
    if entry.is_symlink():
        if entry.resolve() == _skill():
            return "already linked"
        entry.unlink()
    entry.parent.mkdir(parents=True, exist_ok=True)
    entry.symlink_to(_skill(), target_is_directory=True)
    return "linked"


def _python() -> str:
    """The Python that runs now, outside any virtual environment, for the launcher."""
    name = f"python{sys.version_info[0]}.{sys.version_info[1]}"
    installed = Path(sys.base_prefix) / "bin" / name
    return str(installed) if installed.is_file() else sys.executable


def _register(manifest: Manifest, located: Repository) -> None:
    """Record this folder as the installation (`local/registration.json`, R4)."""
    from ijos_warmup import checks, repository
    from ijos_warmup import state as state_io

    python = _python()
    if repository.check_registration(located, manifest).status == checks.PASS:
        recorded = json.loads(located.registration_path.read_text(encoding="utf-8"))
        if recorded.get("python") == python:
            return
    record = {
        "schema_version": repository.REGISTRATION_SCHEMA,
        "repository_id": manifest.repository.id,
        "canonical_root": str(located.root),
        "python": python,
        "registered_at": state_io.timestamp(),
    }
    located.registration_path.parent.mkdir(parents=True, exist_ok=True)
    state_io.write_json_atomic(located.registration_path, record)


def install(keys: Sequence[str], *, force: bool) -> int:
    """Link every selected platform, after all of them were found free of conflicts."""
    manifest, located = _load()
    _verify_clone(manifest, located)
    selected = _platforms(keys or _detected())
    if not selected:
        raise _Refused(
            "no supported agent platform was found on PATH. Install one, or name the "
            "platform: --platform " + " | ".join(PLATFORM_KEYS)
        )
    entries: dict[Path, list[Platform]] = {}
    for platform in selected:
        entries.setdefault(platform.entry(os.environ), []).append(platform)
    conflicts = [text for entry in entries if (text := _conflict(entry, force)) is not None]
    if conflicts:
        raise _Refused("nothing was changed.\n  " + "\n  ".join(conflicts))
    _register(manifest, located)
    for entry, served in entries.items():
        names = " and ".join(platform.title for platform in served)
        print(_link(entry) + ": " + str(entry) + " (" + names + ")")
    code = check()
    if code == EXIT_OK:
        print("\nStart a new session in your research folder and type:")
        for platform in selected:
            print("  " + platform.title + ": " + platform.invocation)
    return code


def check() -> int:
    """Report the installation and every entry point. Changes nothing."""
    from ijos_warmup import checks, engine
    from ijos_warmup.platforms import PLATFORMS

    results: list[bool] = []

    def add(good: bool, text: str) -> None:
        results.append(good)
        _say(good, text)

    outcome = engine.run_selfcheck(AGENT_DIR)
    record = outcome.payload.get("record") or {}
    failed = [item for item in record.get("checks", []) if item["status"] == checks.FAIL]
    declared = (record.get("ijos_version") or {}).get("declared") or "?"
    verified = outcome.status == checks.VERIFIED
    add(verified, "IJOS " + str(declared) + " in " + str(AGENT_DIR.parents[1]))
    for item in failed:
        print("       " + item["id"] + " " + item["title"] + ": " + item["detail"])
    if not record:
        print("       " + str(outcome.payload.get("message")))
    linked = _linked()
    for platform in PLATFORMS:
        entry = platform.entry(os.environ)
        available = shutil.which(platform.command) is not None
        if platform.key in linked:
            good = entry.resolve() == _skill() and (entry / "SKILL.md").is_file()
            note = "" if available else "; the command '" + platform.command + "' is not on PATH"
            add(good, platform.title + ": " + str(entry) + note)
            hiding = platform.hiding_entry()
            if hiding is not None and (hiding.exists() or hiding.is_symlink()):
                add(False, str(hiding) + " takes precedence over this entry point")
        elif entry.is_symlink() or entry.exists():
            print("[--]   " + platform.title + ": " + str(entry) + " belongs to something else")
        else:
            state = "available, not linked" if available else "not found on PATH, not linked"
            print("[--]   " + platform.title + ": " + state)
    if not linked:
        add(False, "no platform is linked to this installation")
    for item in record.get("checks", []):
        if item["id"] in ("R6", "D5"):
            print("[--]   " + item["title"] + ": " + item["detail"])
    return EXIT_OK if all(results) else EXIT_FAILED


def version() -> int:
    from ijos_warmup import engine

    outcome = engine.run_version(AGENT_DIR)
    print(outcome.text)
    return outcome.exit_code


def uninstall(keys: Sequence[str]) -> int:
    """Remove the links that lead here and, with the last of them, the local records."""
    from ijos_warmup.history import HISTORY_RELATIVE
    from ijos_warmup.repository import REGISTRATION_RELATIVE

    for platform in _platforms(keys or PLATFORM_KEYS):
        entry = platform.entry(os.environ)
        if _leads_here(entry):
            entry.unlink()
            print("removed: " + str(entry))
        elif entry.is_symlink() or entry.exists():
            print("not removed: " + str(entry) + " does not lead to this installation")
    if _linked():
        print("other platforms still use this installation; it stays registered")
        return EXIT_OK
    for relative in (REGISTRATION_RELATIVE, HISTORY_RELATIVE):
        record = AGENT_DIR.joinpath(*relative)
        if record.is_file():
            record.unlink()
            print("removed: " + str(record))
    print("No entry point of this installation is left. Your research workspaces and your")
    print("researcher configuration are untouched. To remove IJOS itself, delete the folder")
    print("  " + str(AGENT_DIR.parents[1]))
    return EXIT_OK


# --------------------------------------------------------------------------- #
# Update
# --------------------------------------------------------------------------- #


def _run_new(arguments: Sequence[str], lock: int) -> bool:
    """Run the installer that is now on disk, under the lock this command holds."""
    from ijos_warmup import startup
    from ijos_warmup.gitio import ProcessError, run_process

    options = startup.held_option(startup.EXCLUSIVE, lock)
    command = [sys.executable, *options, str(AGENT_DIR / "install.py"), *arguments]
    try:
        done = run_process(command, cwd=AGENT_DIR, timeout=CHECK_TIMEOUT, pass_fds=(lock,))
    except ProcessError as exc:
        print("the new release could not be checked: " + str(exc))
        return False
    print((done.text + done.error_text).rstrip())
    return done.returncode == EXIT_OK


def update(target: str | None) -> int:
    """Show the releases, or move this installation to one of them."""
    from ijos_warmup import release, startup

    manifest, located = _load()
    _verify_clone(manifest, located)
    git = located.git
    lock = startup.exclusive_descriptor()
    assert git is not None
    assert lock is not None
    try:
        current = release.installed_release(git)
        if target is None:
            release.fetch(git)
            known = release.releases(git)
            print("installed: " + (current or "no release (a commit between releases)"))
            print("available: " + (", ".join(known) or "none"))
            if known and known[-1] != current:
                command = 'python3 "' + str(located.root / ROOT_INSTALLER) + '"'
                print("to change: " + command + " update --to " + known[-1].removeprefix("v"))
            return EXIT_OK
        tag = release.tag_of(target)
        changed = release.local_changes(git)
        if changed:
            raise _Refused("files of the installation were changed: " + ", ".join(changed))
        if tag not in release.releases(git):
            release.fetch(git)
        commit = release.verify_tag(git, tag, manifest.repository.root_commit)
        if tag == current:
            print("already installed: " + tag)
            return check()
        previous = release.position(git)
        print("checking " + tag + " before anything changes ...", flush=True)
        release.try_out(git, tag, commit)
        release.activate(git, AGENT_DIR, tag, commit, lock)
    except release.UpdateError as exc:
        raise _Refused(str(exc) + ". The installation is unchanged") from exc
    except release.BrokenInstallationError as exc:
        raise _Refused(str(exc)) from exc
    linked = _linked()
    if _run_new(["install", "--platform", *linked] if linked else ["check"], lock):
        print("updated to " + tag + ". A run in progress stays on the version it is bound to.")
        return EXIT_OK
    try:
        release.restore(git, previous)
    except release.UpdateError as exc:
        print("The new release failed its check and the previous one was not restored: " + str(exc))
        return EXIT_FAILED
    print("The new release failed its check. The previous version was restored.")
    return EXIT_FAILED


# --------------------------------------------------------------------------- #
# Researcher configuration and earlier versions
# --------------------------------------------------------------------------- #


def configure(source: str | None) -> int:
    """Create the researcher configuration; an existing file is never overwritten."""
    from ijos_warmup import checks
    from ijos_warmup.researcher import PERSONAL_FILES, check_configuration, configured_directory

    directory, _explicit = configured_directory()
    root = AGENT_DIR.parents[1]
    origin = Path(source).expanduser().absolute() if source else root / "Knowledge"
    missing = [spec.name for spec in PERSONAL_FILES if not (origin / spec.name).is_file()]
    if missing:
        raise _Refused(str(origin) + " does not hold " + " and ".join(missing))
    if root == directory.resolve() or root in directory.resolve().parents:
        raise _Refused("the researcher configuration must lie outside the installation")
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    for spec in PERSONAL_FILES:
        path = directory / spec.name
        if path.exists() or path.is_symlink():
            print("kept: " + str(path) + " (it already exists)")
            continue
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as handle:
            handle.write((origin / spec.name).read_bytes())
        print("created: " + str(path))
    result, _facts = check_configuration(root)
    _say(result.status == checks.PASS, result.title + ": " + result.detail)
    return EXIT_OK if result.status == checks.PASS else EXIT_FAILED


def link_history(folder: str) -> int:
    """Link a repository that holds earlier versions. That repository is only read."""
    from ijos_warmup import state as state_io
    from ijos_warmup.gitio import Git
    from ijos_warmup.history import HISTORY_RELATIVE, HistoryError, discover

    manifest, located = _load()
    _verify_clone(manifest, located)
    assert located.git is not None
    root = Path(folder).expanduser().resolve()
    if not root.is_dir():
        raise _Refused(str(root) + " is not a folder")
    try:
        found = discover(root, Git(located.git.executable, root), manifest)
    except HistoryError as exc:
        raise _Refused(str(exc)) from exc
    path = AGENT_DIR.joinpath(*HISTORY_RELATIVE)
    path.parent.mkdir(parents=True, exist_ok=True)
    state_io.write_json_atomic(path, found.to_json())
    print("linked: " + str(root))
    for item in found.versions:
        print("  IJOS " + item.version + ": commit " + item.commit[:7])
    return EXIT_OK


# --------------------------------------------------------------------------- #
# Command line
# --------------------------------------------------------------------------- #


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="install.py", description="Install, check, update or remove IJOS.")
    commands = parser.add_subparsers(dest="command", metavar="|".join(COMMANDS))
    for name in ("install", "uninstall"):
        command = commands.add_parser(name)
        command.add_argument("--platform", nargs="+", choices=PLATFORM_KEYS, default=[])
        if name == "install":
            command.add_argument(
                "--force", action="store_true", help="replace a link to another installation"
            )
    commands.add_parser("check")
    commands.add_parser("version")
    commands.add_parser("update").add_argument("--to", metavar="X.Y.Z")
    commands.add_parser("config").add_argument("--from", dest="source", metavar="FOLDER")
    commands.add_parser("history").add_argument("folder", metavar="FOLDER")
    return parser


def _dispatch(arguments: argparse.Namespace) -> int:
    command = arguments.command
    if command == "check":
        return check()
    if command == "version":
        return version()
    if command == "update":
        return update(arguments.to)
    if command == "config":
        return configure(arguments.source)
    if command == "history":
        return link_history(arguments.folder)
    if command == "uninstall":
        return uninstall(arguments.platform)
    return install(arguments.platform, force=arguments.force)


def main(argv: list[str] | None = None) -> int:
    if sys.version_info < MINIMUM_PYTHON:
        found = str(sys.version_info[0]) + "." + str(sys.version_info[1])
        print("IJOS needs Python 3.12 or later; this is Python " + found)
        return EXIT_FAILED
    given = sys.argv[1:] if argv is None else argv
    if not given or (given[0].startswith("-") and given[0] not in ("-h", "--help")):
        given = ["install", *given]
    try:
        arguments = build_parser().parse_args(given)
    except _UsageError as exc:
        print("usage error: " + str(exc))
        return EXIT_USAGE
    except SystemExit as exc:
        return EXIT_OK if exc.code in (0, None) else EXIT_USAGE
    _prepare()
    from ijos_warmup import startup

    command = [str(AGENT_DIR / ROOT_INSTALLER), *given]
    alone = arguments.command not in READING_COMMANDS
    problem = startup.enter(command, AGENT_DIR, python=sys.executable, exclusive=alone)
    if problem is not None:
        print(arguments.command + " refused: " + problem)
        return EXIT_FAILED
    try:
        return _dispatch(arguments)
    except _Refused as exc:
        print(arguments.command + " refused: " + str(exc))
    except OSError as exc:
        print(arguments.command + " failed: " + str(exc))
    return EXIT_FAILED


if __name__ == "__main__":
    sys.exit(main())

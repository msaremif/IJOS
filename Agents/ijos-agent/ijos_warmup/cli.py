"""Command line of the Warm-up controller: `main(argv, agent_dir) -> int`.

Exit codes: 0 the command succeeded (the status line says whether reads are still
required); 2 blocked; 64 usage error.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import sys
import threading
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Final, NoReturn, override

from . import engine
from .engine import Outcome
from .project import MODES

PROGRAM: Final[str] = "ijos.py"
JSON_FLAG: Final[str] = "--json"
# Standard input is read without ever waiting on an idle pipe: answers arrive at once
# (a here-document or a file), so a pipe that stays silent this long carries none.
FIRST_BYTE_SECONDS: Final[float] = 3.0
STREAM_SECONDS: Final[float] = 30.0
READ_CHUNK: Final[int] = 65536


class _UsageError(Exception):
    """The command line cannot be parsed."""


class _Parser(argparse.ArgumentParser):
    """An argument parser that reports errors instead of exiting with code 2.

    Exit code 2 means `BLOCKED` for this controller, so a usage error must not use it.
    """

    @override
    def error(self, message: str) -> NoReturn:
        raise _UsageError(f"{message} ({self.format_usage().strip()})")


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(
        prog=PROGRAM,
        description="IJOS Agent Warm-up controller. See Agents/ijos-agent/SPECIFICATION.md.",
    )
    parser.add_argument("--version", action="store_true", help="what is installed here")
    commands = parser.add_subparsers(dest="command", metavar="command")

    warmup = commands.add_parser("warmup", help="run every check and issue the read challenge")
    warmup.add_argument("--project", required=True, metavar="PATH")
    warmup.add_argument("--mode", required=True, choices=MODES)
    warmup.add_argument("--workspace", metavar="NAME_OR_PATH")
    warmup.add_argument("--source-folder", action="append", default=[], metavar="PATH")
    warmup.add_argument("--stage", metavar="STAGE")
    warmup.add_argument("--session", metavar="ID")
    warmup.add_argument("--protocol", metavar="X.Y.Z")
    warmup.add_argument(JSON_FLAG, action="store_true", dest="as_json")

    attest = commands.add_parser("attest", help="submit the quoted lines; answers on stdin")
    attest.add_argument("--workspace", required=True, metavar="PATH")
    attest.add_argument("--product", metavar="PRODUCT")
    attest.add_argument("--depth", metavar="PRESET")
    attest.add_argument("--answers-file", metavar="PATH")
    attest.add_argument(JSON_FLAG, action="store_true", dest="as_json")

    gate = commands.add_parser("gate", help="automatic check before a stage")
    gate.add_argument("--workspace", required=True, metavar="PATH")
    gate.add_argument("--stage", required=True, metavar="STAGE")
    gate.add_argument("--product", metavar="PRODUCT")
    gate.add_argument("--depth", metavar="PRESET")
    gate.add_argument("--session", metavar="ID")
    gate.add_argument(JSON_FLAG, action="store_true", dest="as_json")

    status = commands.add_parser("status", help="read-only state and live validity")
    status.add_argument("--workspace", required=True, metavar="PATH")
    status.add_argument(JSON_FLAG, action="store_true", dest="as_json")

    rebind = commands.add_parser("rebind", help="switch the binding by owner decision")
    rebind.add_argument("--workspace", required=True, metavar="PATH")
    rebind.add_argument("--owner-decision", required=True, metavar="ID")
    rebind.add_argument("--register", metavar="PATH")
    rebind.add_argument(JSON_FLAG, action="store_true", dest="as_json")

    selfcheck = commands.add_parser("selfcheck", help="repository, version, Skills, dependencies")
    selfcheck.add_argument(JSON_FLAG, action="store_true", dest="as_json")
    return parser


def read_stdin() -> str:
    """The text on standard input; empty for a terminal or a pipe that stays silent.

    The controller never waits for the owner: a terminal is not read, and an open pipe
    that delivers nothing within `FIRST_BYTE_SECONDS` counts as no input.
    """
    stream = sys.stdin
    if stream is None or stream.closed or stream.isatty():
        return ""
    try:
        descriptor = stream.fileno()
    except (OSError, ValueError):
        return stream.read()
    chunks: list[bytes] = []
    arrived = threading.Event()
    finished = threading.Event()

    def pump() -> None:
        # A read error ends the input; whatever is missing then fails the attestation.
        with contextlib.suppress(OSError):
            while chunk := os.read(descriptor, READ_CHUNK):
                chunks.append(chunk)
                arrived.set()
        finished.set()

    threading.Thread(target=pump, name="ijos-standard-input", daemon=True).start()
    if not finished.wait(FIRST_BYTE_SECONDS) and not arrived.is_set():
        return ""
    finished.wait(STREAM_SECONDS)
    return b"".join(list(chunks)).decode("utf-8", errors="replace")


def _answers_reader(answers_file: str | None) -> Callable[[], str]:
    """The submitted answers, read only when a challenge is open."""

    def read() -> str:
        if answers_file is None:
            return read_stdin()
        try:
            return Path(answers_file).expanduser().read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise engine.UsageError(f"--answers-file cannot be read: {answers_file}") from exc

    return read


def _dispatch(arguments: argparse.Namespace, agent_dir: Path) -> Outcome:
    command = arguments.command
    if command == "warmup":
        return engine.run_warmup(
            agent_dir,
            project=arguments.project,
            mode=arguments.mode,
            workspace=arguments.workspace,
            source_folders=arguments.source_folder,
            stage=arguments.stage,
            session=arguments.session,
            protocol=arguments.protocol,
        )
    if command == "attest":
        return engine.run_attest(
            agent_dir,
            workspace=arguments.workspace,
            product=arguments.product,
            depth=arguments.depth,
            answers=_answers_reader(arguments.answers_file),
        )
    if command == "gate":
        return engine.run_gate(
            agent_dir,
            workspace=arguments.workspace,
            stage=arguments.stage,
            product=arguments.product,
            depth=arguments.depth,
            session=arguments.session,
        )
    if command == "status":
        return engine.run_status(agent_dir, workspace=arguments.workspace)
    if command == "rebind":
        return engine.run_rebind(
            agent_dir,
            workspace=arguments.workspace,
            owner_decision=arguments.owner_decision,
            register=arguments.register,
        )
    return engine.run_selfcheck(agent_dir)


def _configure_streams() -> None:
    """Print UTF-8 whatever the locale says, so that a path can never abort a command."""
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8", errors="replace")


def _emit(outcome: Outcome, as_json: bool) -> int:
    """Print the outcome and return its exit code, also when the reader stopped reading."""
    text = json.dumps(outcome.payload, ensure_ascii=False, indent=2) if as_json else outcome.text
    try:
        print(text)
        sys.stdout.flush()
    except BrokenPipeError:
        # The reader closed the pipe early. Point stdout at the null device so that
        # the interpreter does not fail again at exit; the exit code still stands.
        with contextlib.suppress(OSError, ValueError):
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    return outcome.exit_code


def _command(arguments_list: list[str], agent_dir: Path) -> Outcome | None:
    """Parse and run one command; `None` when argparse already printed help."""
    parser = build_parser()
    try:
        arguments = parser.parse_args(arguments_list)
    except _UsageError as exc:
        return engine.usage_outcome(str(exc))
    except SystemExit as exc:
        if exc.code in (0, None):
            return None
        return engine.usage_outcome("the command line could not be read")
    if arguments.version:
        return engine.run_version(agent_dir)
    if arguments.command is None:
        return engine.usage_outcome(f"a command is required ({parser.format_usage().strip()})")
    return _dispatch(arguments, agent_dir)


def main(argv: Sequence[str], agent_dir: Path) -> int:
    """Run one controller command and return its exit code.

    An unexpected error is never a traceback: it is status `BLOCKED`, exit code 2.
    """
    _configure_streams()
    arguments_list = list(argv)
    try:
        outcome = _command(arguments_list, agent_dir)
    except Exception as exc:
        outcome = engine.blocked_outcome(f"unexpected error: {type(exc).__name__}: {exc}")
    if outcome is None:
        return engine.EXIT_OK
    return _emit(outcome, JSON_FLAG in arguments_list)

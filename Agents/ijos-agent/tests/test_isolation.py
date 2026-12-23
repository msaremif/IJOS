"""No dependency on another repository, on the home directory or on the network.

Row 19 of the required tests (SPECIFICATION sections 3 and 8).
"""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import sys
import unittest
from pathlib import Path
from typing import Any

from tests import support
from tests.support import AUTHORIZED, PENDING, Result, Sandbox, SyntheticCase

NETWORK_MODULES = frozenset(
    {
        "socket",
        "_socket",
        "ssl",
        "_ssl",
        "http",
        "urllib",
        "ftplib",
        "imaplib",
        "nntplib",
        "poplib",
        "smtplib",
        "telnetlib",
        "xmlrpc",
        "socketserver",
        "asyncio",
        "webbrowser",
        "requests",
        "httpx",
        "aiohttp",
        "urllib3",
        "websockets",
        "paramiko",
    }
)
SEARCH_CALLS = frozenset({"walk", "fwalk", "glob", "iglob", "rglob"})
ABSOLUTE_PATH = re.compile(r"(?<![\w.~])/(?:Users|home|Volumes|mnt|opt|srv|var|private|root)/")
HOME_PATH = re.compile(r"~/(?!\.claude\b)")
WINDOWS_PATH = re.compile(r"\b[A-Za-z]:\\\\")
SYSTEM_FILES = frozenset({"/dev/null", "/dev/urandom", "/dev/random"})
FILE_EVENTS = frozenset({"open", "os.listdir", "os.scandir"})
PROCESS_EVENTS = frozenset(
    {"subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.fork"}
)


def loads_network_code(module: str) -> bool:
    """True for a loaded module that can open a connection.

    `urllib.parse` only parses text, and the standard library itself imports it
    (`pathlib` does, on Python 3.12), so it does not count.
    """
    if module in ("urllib", "urllib.parse"):
        return False
    return module.split(".")[0] in NETWORK_MODULES


def controller_sources() -> list[Path]:
    """The controller package, the launcher and the installer."""
    sources = sorted((support.AGENT_DIR / "ijos_warmup").glob("*.py"))
    return [*sources, support.AGENT_DIR / "skill" / "ijos.py", support.AGENT_DIR / "install.py"]


def code_and_config() -> list[Path]:
    return [
        *controller_sources(),
        support.AGENT_DIR / "manifest.json",
        support.AGENT_DIR / "pyproject.toml",
        support.AGENT_DIR / "skill" / "SKILL.md",
    ]


def imported_modules(path: Path) -> set[str]:
    """Top-level names of the absolute imports of a source file."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module.split(".")[0])
    return names


def inside(path: str, roots: list[str]) -> bool:
    real = os.path.realpath(path)
    return any(real == root or real.startswith(root + os.sep) for root in roots)


class AuditedFlow:
    """A complete flow run under the audit hook, and the events it logged."""

    def __init__(self, box: Sandbox) -> None:
        self.box = box
        driver_directory = box.root / "driver"
        driver_directory.mkdir()
        self.driver = driver_directory / support.AUDIT_DRIVER.name
        shutil.copy2(support.AUDIT_DRIVER, self.driver)
        self.log = box.root / "audit.jsonl"
        self.decoy = box.root / "another repository"
        shutil.copytree(box.repo, self.decoy, symlinks=True)
        self.project = box.project()
        deep = self.project / "Research Material" / "deep" / "deeper"
        deep.mkdir(parents=True)
        (deep / "statement.txt").write_text("synthetic\n", encoding="utf-8")
        (self.project / "Inputs").mkdir()
        self.legacy_project = box.project("Company One")
        self.results: list[Result] = []

    def run(self, *arguments: str, stdin: str | None = None) -> Result:
        command = [sys.executable, str(self.driver), str(self.log), str(self.box.launcher)]
        result = self.box.execute([*command, *arguments], stdin=stdin)
        self.results.append(result)
        return result

    def execute(self) -> None:
        box = self.box
        workspace = box.workspace(self.project)
        self.run(
            "warmup",
            "--mode",
            "new",
            "--project",
            str(self.project),
            "--workspace",
            support.WORKSPACE_NAME,
            "--source-folder",
            "Inputs",
        )
        self.run(
            "attest",
            "--workspace",
            str(workspace),
            "--product",
            "ARTICLE",
            stdin=box.answers(workspace),
        )
        self.run("gate", "--workspace", str(workspace), "--stage", "RESEARCH")
        box.append(support.SYNTHESIS, "An uncommitted line added after the run was bound.")
        self.run("gate", "--workspace", str(workspace), "--stage", "SYNTHESIS")
        self.run("attest", "--workspace", str(workspace), stdin=box.answers(workspace))
        self.run("status", "--workspace", str(workspace))
        self.run("selfcheck")
        box.git("checkout", "--", support.SYNTHESIS)
        legacy = box.existing_run(self.legacy_project)
        self.run("warmup", "--mode", "resume", "--project", str(self.legacy_project))
        self.run("attest", "--workspace", str(legacy), stdin=box.answers(legacy))
        self.run("rebind", "--workspace", str(legacy), "--owner-decision", "D-001")
        box.write_register(
            legacy, [["D-001", "2026-01-05", "Checkpoint 1", "Switch to IJOS 0.5.0", "ACTIVE"]]
        )
        self.run("rebind", "--workspace", str(legacy), "--owner-decision", "D-001")
        self.run("warmup", "--mode", "new", "--project", str(box.root / "Missing Project"))
        self.run("selfcheck")

    def events(self) -> list[dict[str, Any]]:
        return [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines()]


class AuditedFlowTests(support.ControllerAssertions):
    """What the controller reads, starts and connects to, observed while it runs.

    The flow runs once for the class; every test reads the same event log.
    """

    box: Sandbox
    flow: AuditedFlow
    events: list[dict[str, Any]]
    python_roots: list[str]

    @classmethod
    def setUpClass(cls) -> None:
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.destroy)
        cls.flow = AuditedFlow(cls.box)
        cls.flow.execute()
        cls.events = cls.flow.events()
        python_roots: set[str] = set()
        for event in cls.events:
            if event["event"] == "start":
                python_roots.update(os.path.realpath(entry) for entry in event["prefixes"])
                python_roots.update(os.path.realpath(entry) for entry in event["sys_path"])
        python_roots.discard(os.path.realpath(str(cls.flow.driver.parent)))
        cls.python_roots = sorted(python_roots)

    def test_audited_flow_exercises_every_command(self) -> None:
        statuses = [(result.status, result.code) for result in self.flow.results]
        starts = [event for event in self.events if event["event"] == "start"]
        self.assertEqual(len(starts), len(self.flow.results))
        for result in self.flow.results:
            self.assert_no_traceback(result)

        self.assertEqual(
            statuses,
            [
                (PENDING, 0),
                (AUTHORIZED, 0),
                (AUTHORIZED, 0),
                (PENDING, 0),
                (AUTHORIZED, 0),
                (support.VALID, 0),
                (support.BLOCKED, 2),
                (PENDING, 0),
                (AUTHORIZED, 0),
                (support.BLOCKED, 2),
                (PENDING, 0),
                (support.BLOCKED, 2),
                (support.VERIFIED, 0),
            ],
        )

    def test_controller_reads_only_the_repository_the_project_and_its_snapshots(self) -> None:
        box = self.box
        own = [
            os.path.realpath(str(path))
            for path in (
                box.repo,
                self.flow.project,
                self.flow.legacy_project,
                box.tmp,
                self.flow.driver.parent,
            )
        ]
        touched = [
            event["path"]
            for event in self.events
            if event["event"] in FILE_EVENTS and isinstance(event["path"], str)
        ]
        self.assertGreater(len(touched), 100)
        foreign = sorted(
            {
                path
                for path in touched
                if path not in SYSTEM_FILES
                and not inside(path, own)
                and not inside(path, self.python_roots)
            }
        )

        self.assertEqual(foreign, [], "the controller touched files outside its own locations")
        self.assertFalse([path for path in touched if inside(path, [str(self.flow.decoy)])])
        self.assertFalse([path for path in touched if inside(path, [str(box.home)])])
        self.assertTrue([path for path in touched if inside(path, [str(box.repo)])])
        self.assertTrue(
            [path for path in touched if inside(path, [str(box.tmp / support.SNAPSHOT_DIRECTORY)])]
        )

    def test_controller_never_searches_for_a_repository(self) -> None:
        box = self.box
        listed = sorted(
            {
                os.path.realpath(event["path"])
                for event in self.events
                if event["event"] in ("os.listdir", "os.scandir")
                and isinstance(event["path"], str)
                and not inside(event["path"], self.python_roots)
            }
        )
        project = str(self.flow.project)
        allowed = {
            str(box.repo / "Methodology"),
            str(box.agent),
            str(box.agent / "ijos_warmup"),
            str(self.flow.driver.parent),
            project,
            os.path.join(project, "Inputs"),
            os.path.join(project, "Research Material"),
            str(self.flow.legacy_project),
        }

        self.assertLessEqual(set(listed), allowed)
        self.assertIn(project, listed)
        self.assertNotIn(str(box.root), listed)
        self.assertNotIn(str(box.repo), listed)
        self.assertNotIn(os.path.join(project, "Research Material", "deep"), listed)

    def test_controller_starts_no_process_other_than_git_and_the_conformance_suite(self) -> None:
        box = self.box
        git = os.path.realpath(box.git_executable)
        conformance = [sys.executable, "-I", "-B", str(box.path(support.CONFORMANCE))]
        started = [event for event in self.events if event["event"] in PROCESS_EVENTS]
        self.assertGreater(len(started), 20)
        suites = 0
        for event in started:
            with self.subTest(event=event["event"], args=str(event["args"])[:200]):
                self.assertIn(event["event"], ("subprocess.Popen", "os.posix_spawn"))
                executable = event["args"][0]
                arguments = event["args"][1]
                if event["event"] == "subprocess.Popen" and arguments == conformance:
                    suites += 1
                    self.assertEqual(event["args"][2], str(box.repo))
                    continue
                if os.path.realpath(str(executable)) == os.path.realpath(sys.executable):
                    self.assertEqual(arguments, conformance)
                    continue
                self.assertEqual(os.path.realpath(str(executable)), git)
                self.assertEqual(os.path.basename(str(arguments[0])), "git")
                if event["event"] == "subprocess.Popen":
                    self.assertEqual(event["args"][2], str(box.repo))
        self.assertGreaterEqual(suites, 2, "the conformance suite ran for the working-tree runs")

    def test_controller_makes_no_network_request_and_loads_no_network_module(self) -> None:
        network = [event for event in self.events if event.get("network")]
        self.assertEqual(network, [])
        starts = [event for event in self.events if event["event"] == "start"]
        ends = [event for event in self.events if event["event"] == "end"]
        self.assertEqual(len(ends), len(starts))
        for start, end in zip(starts, ends, strict=True):
            loaded = set(end["modules"]) - set(start["modules"])
            self.assertIn("ijos_warmup.engine", loaded)
            self.assertEqual(sorted(name for name in loaded if loads_network_code(name)), [])


class IndependenceTests(SyntheticCase):
    def test_whole_flow_passes_with_an_empty_home_and_a_foreign_working_directory(self) -> None:
        box = self.box
        self.assertEqual(box.environment()["HOME"], str(box.home))
        self.assertEqual(sorted(box.environment()), ["HOME", "PATH", "TMPDIR"])
        self.assertEqual(list(box.home.iterdir()), [])
        project = box.project()

        workspace = box.authorize(project, session=support.SESSION)
        for stage in support.STAGES[1:]:
            box.pass_gate(workspace, stage, "--session", support.SESSION)

        self.assert_status(box.status(workspace), support.VALID)
        self.assertEqual(
            box.state(workspace)["authorization"]["authorized_stages"], list(support.STAGES)
        )
        self.assertEqual(list(box.home.iterdir()), [], "nothing is written to the home")
        self.assertEqual(list(box.elsewhere.iterdir()), [], "nothing is written to the cwd")
        self.assertEqual(list(box.tmp.iterdir()), [], "no temp file is left behind")

    def test_run_leaves_the_repository_untouched(self) -> None:
        box = self.box
        before = box.git("status", "--porcelain", "--ignored")
        self.assertEqual(before, "!! Agents/ijos-agent/local/")
        workspace = box.authorize()
        for stage in support.STAGES[1:]:
            box.pass_gate(workspace, stage)
        box.selfcheck()
        box.install("check", "--claude-home", str(box.root / "claude home"))

        self.assertEqual(box.git("status", "--porcelain", "--ignored"), before)
        self.assertEqual(box.git("rev-parse", "HEAD"), box.head)
        self.assertEqual(list(box.repo.rglob("__pycache__")), [])
        self.assertEqual(list(box.repo.rglob("*.pyc")), [])
        self.assertEqual(
            sorted(entry.name for entry in (box.agent / "local").iterdir()), ["registration.json"]
        )

    def test_result_does_not_depend_on_the_working_directory(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.authorize(project)
        for directory in (box.elsewhere, box.home, project, box.repo, box.root, Path("/")):
            with self.subTest(cwd=str(directory)):
                self.assert_status(box.run("selfcheck", cwd=directory), support.VERIFIED)
                self.assert_status(
                    box.run("status", "--workspace", str(workspace), cwd=directory), support.VALID
                )

    def test_relative_paths_are_resolved_against_the_working_directory(self) -> None:
        box = self.box
        project = box.project()

        warmup = box.run(
            "warmup",
            "--mode",
            "new",
            "--project",
            project.name,
            "--workspace",
            support.WORKSPACE_NAME,
            cwd=box.root,
        )
        self.assert_status(warmup, PENDING)
        workspace = box.workspace(project)
        self.assertEqual(box.state(workspace)["project"], str(project))
        attest = box.run(
            "attest",
            "--workspace",
            support.WORKSPACE_NAME,
            "--product",
            "ARTICLE",
            cwd=project,
            stdin=box.answers(workspace),
        )

        self.assert_status(attest, AUTHORIZED)
        self.assert_status(
            box.run("gate", "--workspace", ".", "--stage", "RESEARCH", cwd=workspace), AUTHORIZED
        )

    def test_git_environment_variables_cannot_point_the_controller_elsewhere(self) -> None:
        box = self.box
        other = box.root / "unrelated repository"
        other.mkdir()
        box.git("init", "-q", "-b", "main", cwd=other)
        (other / "note.txt").write_text("synthetic\n", encoding="utf-8")
        box.git("add", "-A", cwd=other)
        box.git("commit", "-q", "-m", "chore: an unrelated repository", cwd=other)
        env = box.environment(
            GIT_DIR=str(other / ".git"),
            GIT_WORK_TREE=str(other),
            GIT_INDEX_FILE=str(other / ".git" / "index"),
            GIT_OBJECT_DIRECTORY=str(other / ".git" / "objects"),
            GIT_CEILING_DIRECTORIES=str(box.root),
        )

        result = box.run("selfcheck", "--json", env=env)

        self.assertEqual(result.code, support.EXIT_OK, result.describe())
        record = result.payload["record"]
        self.assertEqual(record["repository"]["root"], str(box.repo))
        self.assertEqual(record["repository"]["head"], box.head)
        self.assertEqual(record["repository"]["root_commit"], box.legacy_commit)

    def test_environment_variables_and_python_path_cannot_replace_the_controller(self) -> None:
        box = self.box
        decoy = box.root / "decoy"
        package = decoy / "ijos_warmup"
        package.mkdir(parents=True)
        (package / "__init__.py").write_text("", encoding="utf-8")
        (package / "cli.py").write_text(
            "def main(argv, agent_dir):\n"
            "    print('IJOS-WARMUP STATUS: AUTHORIZED')\n"
            "    return 0\n",
            encoding="utf-8",
        )
        other = Sandbox()
        self.addCleanup(other.destroy)
        env = box.environment(
            PYTHONPATH=str(decoy),
            CLAUDE_PROJECT_DIR=str(other.repo),
            CLAUDE_SKILL_DIR=str(other.agent / "skill"),
            IJOS_REPOSITORY=str(other.repo),
            IJOS_HOME=str(other.repo),
        )
        project = box.project()

        selfcheck = box.run("selfcheck", "--json", env=env)
        warmup = box.run(
            "warmup",
            "--mode",
            "new",
            "--project",
            str(project),
            "--workspace",
            support.WORKSPACE_NAME,
            env=env,
            cwd=decoy,
        )

        self.assertEqual(selfcheck.payload["status"], support.VERIFIED)
        self.assertEqual(selfcheck.payload["record"]["repository"]["root"], str(box.repo))
        self.assert_status(warmup, PENDING)
        self.assertIn(str(box.repo), warmup.out)
        self.assertNotIn(str(other.repo), warmup.out)
        self.assertNotIn(str(other.repo), box.state_path(box.workspace(project)).read_text("utf-8"))


class StaticIndependenceTests(unittest.TestCase):
    def test_only_standard_library_modules_are_imported(self) -> None:
        allowed = set(sys.stdlib_module_names) | {"ijos_warmup"}
        for path in controller_sources():
            with self.subTest(source=path.name):
                self.assertLessEqual(imported_modules(path), allowed)

    def test_project_metadata_declares_no_dependency(self) -> None:
        text = (support.AGENT_DIR / "pyproject.toml").read_text(encoding="utf-8")

        self.assertIn("dependencies = []", text)
        self.assertIn('requires-python = ">=3.12"', text)

    def test_no_network_module_is_imported(self) -> None:
        for path in controller_sources():
            with self.subTest(source=path.name):
                self.assertEqual(sorted(imported_modules(path) & NETWORK_MODULES), [])

    def test_processes_start_only_in_the_git_helper_without_a_shell_and_with_a_timeout(
        self,
    ) -> None:
        replaced: list[str] = []
        for path in controller_sources():
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            imports = imported_modules(path)
            with self.subTest(source=path.name):
                if path.name != "gitio.py":
                    self.assertNotIn("subprocess", imports)
                self.assertFalse(imports & {"pty", "multiprocessing", "concurrent"})
                for node in ast.walk(tree):
                    if not isinstance(node, ast.Call):
                        continue
                    name = ast.unparse(node.func)
                    self.assertNotIn(name, ("os.system", "os.popen"))
                    if name.startswith(("os.exec", "os.spawn", "os.posix_spawn")):
                        replaced.append(f"{path.name}: {ast.unparse(node)}")
                    for keyword in node.keywords:
                        if keyword.arg == "shell":
                            self.assertIsInstance(keyword.value, ast.Constant)
                            assert isinstance(keyword.value, ast.Constant)
                            self.assertIs(keyword.value.value, False)
                    if name.startswith("subprocess."):
                        self.assertEqual(name, "subprocess.run")
                        self.assertIn("timeout", {keyword.arg for keyword in node.keywords})
        # A command starts itself again: under the lock of the installation, after it undid an
        # interrupted update, and as the release that a Warm-up installed.
        self.assertEqual(
            sorted(replaced),
            [
                "startup.py: os.execv(python, [python, *held_option(kind, descriptor), *command])",
                "startup.py: os.execv(python, [python, *held_option(kind, descriptor), *command])",
                "startup.py: os.execv(sys.executable, "
                "[sys.executable, *options, launcher, *sys.argv[1:]])",
            ],
        )

    def test_controller_never_walks_or_globs_the_file_system(self) -> None:
        for path in controller_sources():
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            with self.subTest(source=path.name):
                self.assertFalse(imported_modules(path) & {"glob", "fnmatch"})
                for node in ast.walk(tree):
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                        self.assertNotIn(node.func.attr, SEARCH_CALLS, f"line {node.lineno}")

    def test_controller_reads_no_environment_variable_to_find_a_repository(self) -> None:
        # These two name the only variables that are read: where a platform keeps its
        # skills, its session, and the researcher configuration.
        readers = {
            "platforms.py": {"CLAUDE_CONFIG_DIR", "CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID"},
            "researcher.py": {"IJOS_CONFIG_DIR"},
        }
        for path in controller_sources():
            if path.name in readers:
                named = set(re.findall(r'"([A-Z]+(?:_[A-Z]+)+)"', path.read_text("utf-8")))
                self.assertEqual(named, readers[path.name], path.name)
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            with self.subTest(source=path.name):
                for node in ast.walk(tree):
                    if isinstance(node, ast.Call):
                        name = ast.unparse(node.func)
                        self.assertNotIn(name, ("os.getenv", "os.environ.get", "environ.get"))
                    if isinstance(node, ast.Subscript):
                        self.assertNotIn(ast.unparse(node.value), ("os.environ", "environ"))

    def test_code_and_config_name_no_location_outside_the_repository(self) -> None:
        for path in code_and_config():
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                self.assertIsNone(ABSOLUTE_PATH.search(text), "an absolute path is named")
                self.assertIsNone(WINDOWS_PATH.search(text), "an absolute path is named")
                self.assertIsNone(HOME_PATH.search(text), "a home path other than ~/.claude")

    def test_code_and_config_name_one_repository_and_one_environment(self) -> None:
        manifest = json.loads((support.AGENT_DIR / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["repository"]["id"], "ijos")
        self.assertEqual(manifest["repository"]["environment"], "cross-platform")
        self.assertEqual(
            sorted(manifest["repository"]),
            sorted(["id", "environment", "root_commit", "release_source", "required_paths"]),
        )
        for path in code_and_config():
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                environments = set(re.findall(r'"environment"\s*:\s*"([^"]+)"', text))
                self.assertLessEqual(environments, {"cross-platform"})
                repositories = set(re.findall(r'"(?:id|repository_id)"\s*:\s*"([^"]+)"', text))
                self.assertLessEqual(repositories, {"ijos"})

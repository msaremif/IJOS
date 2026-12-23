"""Fail-closed behavior and the absence of any generic-research fallback.

Rows 10 and 17 of the required tests. Every other module checks its blocked scenarios
with `SyntheticCase.assert_blocked`, which asserts the same four properties.
"""

from __future__ import annotations

import shutil
import sys
from collections.abc import Callable
from pathlib import Path

from tests import support
from tests.support import (
    AUTHORIZED,
    BLOCKED,
    PENDING,
    ControllerAssertions,
    Result,
    Sandbox,
    SyntheticCase,
)

# The driver takes the lock of the installation itself: the launcher would otherwise start
# again as a new process, without the injected fault.
FAULT_DRIVER = """
import fcntl
import os
import runpy
import sys
from pathlib import Path

target, launcher = sys.argv[1], sys.argv[2]
held = os.open(Path(launcher).resolve().parents[3], os.O_RDONLY)
fcntl.flock(held, fcntl.LOCK_EX)
sys._xoptions["ijos-held"] = f"exclusive:{held}"
module_name, _, attribute = target.rpartition(".")
module = __import__(module_name, fromlist=[attribute])


def fault(*args, **kwargs):
    raise RuntimeError("injected fault")


setattr(module, attribute, fault)
sys.argv = [launcher, *sys.argv[3:]]
runpy.run_path(launcher, run_name="__main__")
"""


def _not_a_repository(box: Sandbox) -> None:
    shutil.rmtree(box.repo / ".git")


def _another_root_commit(box: Sandbox) -> None:
    manifest = box.manifest()
    manifest["repository"]["root_commit"] = "1" * 40
    box.write_manifest(manifest)


def _unregistered(box: Sandbox) -> None:
    box.remove(support.REGISTRATION)


def _versions_disagree(box: Sandbox) -> None:
    box.replace(support.CHANGELOG, "## [0.5.0]", "## [0.5.1]")


def _uncommitted_skill(box: Sandbox) -> None:
    box.append(support.WRITING, "An uncommitted line added to the working tree, for the test only.")


def _fourth_checkpoint(box: Sandbox) -> None:
    box.replace(
        support.PROCESS,
        support.CHECKPOINT_ROW,
        support.CHECKPOINT_ROW + " Checkpoint 4 - Placeholder Four |",
    )
    box.commit("test: a fourth checkpoint")


def _missing_skill(box: Sandbox) -> None:
    box.git("rm", "-q", support.DISCOVERY)
    box.commit("test: remove a Skill")


def _unknown_methodology_file(box: Sandbox) -> None:
    box.write("Methodology/extra-skill-v1.md", "# An unknown methodology file\n")


def _missing_template(box: Sandbox) -> None:
    box.remove("Templates/synthesis-ledger.md")


def _failing_conformance(box: Sandbox) -> None:
    box.fail_conformance()


def _unusable_manifest(box: Sandbox) -> None:
    box.write(support.MANIFEST, "{not json")


REPOSITORY_DEFECTS: dict[str, Callable[[Sandbox], None]] = {
    "not a git repository": _not_a_repository,
    "another root commit": _another_root_commit,
    "no registration": _unregistered,
    "version sources disagree": _versions_disagree,
    "uncommitted Skill": _uncommitted_skill,
    "fourth checkpoint": _fourth_checkpoint,
    "missing Skill": _missing_skill,
    "unknown methodology file": _unknown_methodology_file,
    "missing template": _missing_template,
    "failing conformance suite": _failing_conformance,
    "unusable manifest": _unusable_manifest,
}


class BlockedScenarioTests(ControllerAssertions):
    """Row 10: every blocked scenario fails closed, in text and in JSON."""

    def _assert_fails_closed(self, box: Sandbox, arguments: list[str]) -> None:
        text = box.run(*arguments)
        self.assert_blocked(text)
        as_json = box.run(*arguments, "--json")
        self.assertEqual(as_json.code, support.EXIT_BLOCKED, as_json.describe())
        payload = as_json.payload
        self.assertEqual(payload["status"], BLOCKED)
        self.assertEqual(payload["exit_code"], support.EXIT_BLOCKED)
        self.assertNotIn(AUTHORIZED, as_json.out)
        self.assertNotIn(PENDING, as_json.out)

    def test_every_repository_defect_blocks_warmup_and_selfcheck(self) -> None:
        for label, defect in REPOSITORY_DEFECTS.items():
            with self.subTest(defect=label):
                box = Sandbox()
                try:
                    project = box.project()
                    defect(box)
                    warmup = ["warmup", "--mode", "new", "--project", str(project)]
                    warmup.extend(["--workspace", support.WORKSPACE_NAME])

                    self._assert_fails_closed(box, warmup)
                    self._assert_fails_closed(box, ["selfcheck"])

                    self.assertEqual(list(project.iterdir()), [], "nothing enters the project")
                    workspace = box.workspace(project)
                    for command in (
                        box.attest(workspace, "--product", "ARTICLE", answers=""),
                        box.gate(workspace, "RESEARCH"),
                        box.status(workspace),
                    ):
                        self.assert_blocked(command)
                finally:
                    box.destroy()

    def test_every_project_defect_blocks_warmup(self) -> None:
        box = Sandbox()
        self.addCleanup(box.destroy)
        project = box.project()
        a_file = box.root / "notes.txt"
        a_file.write_text("synthetic\n", encoding="utf-8")
        scenarios = {
            "unavailable project": [
                "--project",
                str(box.root / "Missing"),
                "--workspace",
                "IJOS-A",
            ],
            "project is a file": ["--project", str(a_file), "--workspace", "IJOS-A"],
            "project inside the repository": [
                "--project",
                str(box.repo / "Templates"),
                "--workspace",
                "IJOS-A",
            ],
            "no workspace": ["--project", str(project)],
            "workspace name": ["--project", str(project), "--workspace", "Notes"],
            "missing source folder": [
                "--project",
                str(project),
                "--workspace",
                "IJOS-A",
                "--source-folder",
                "Missing",
            ],
        }
        for label, options in scenarios.items():
            with self.subTest(defect=label):
                self._assert_fails_closed(box, ["warmup", "--mode", "new", *options])
        self.assertEqual(list(project.iterdir()), [])
        self.assertEqual(
            sorted(entry.name for entry in (box.repo / "Templates").iterdir()),
            sorted(
                [
                    "README.md",
                    "loopback-record.md",
                    "owner-decision-register.md",
                    "run-state.json",
                    "synthesis-ledger.md",
                    "visual-evidence-register.md",
                ]
            ),
        )


class AfterABlockedWarmupTests(SyntheticCase):
    """Rows 10 and 17: nothing authorizes after a failed mandatory check."""

    def _assert_everything_refuses(self, workspace: Path) -> None:
        box = self.box
        commands = [
            box.attest(workspace, "--product", "ARTICLE", answers=""),
            box.attest(workspace, "--product", "ARTICLE", answers="@@ AGENTS.md:1\n# AGENTS.md\n"),
            *(box.gate(workspace, stage) for stage in support.STAGES),
            box.status(workspace),
        ]
        for result in commands:
            self.assert_blocked(result)
            self.assertNotIn(support.VALID, result.out)

    def test_attest_gate_and_status_refuse_when_the_block_left_no_workspace(self) -> None:
        box = self.box
        project = box.project()
        box.fail_conformance()

        self.assert_blocked(box.warmup(project), failed=["D4"])

        self.assertFalse(box.workspace(project).exists())
        self._assert_everything_refuses(box.workspace(project))
        self.assertFalse(box.workspace(project).exists())

    def test_attest_gate_and_status_refuse_when_the_block_is_recorded_in_the_workspace(
        self,
    ) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        workspace.mkdir()
        box.fail_conformance()

        self.assert_blocked(box.warmup(project), failed=["D4"])

        self.assertEqual(box.state(workspace)["authorization"]["status"], BLOCKED)
        self._assert_everything_refuses(workspace)
        state = box.state(workspace)
        self.assertEqual(state["authorization"]["status"], BLOCKED)
        self.assertEqual(state["authorization"]["authorized_stages"], [])
        self.assertIsNone(state["binding"])

    def test_blocked_warmup_cancels_an_earlier_authorization(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.authorize(project)
        self.assert_status(box.gate(workspace, "RESEARCH"), AUTHORIZED)
        box.fail_conformance()

        self.assert_blocked(box.resume(project), failed=["D4"])

        state = box.state(workspace)
        self.assertEqual(state["authorization"]["status"], BLOCKED)
        self.assertEqual(state["authorization"]["authorized_stages"], [])
        self.assertEqual(state["attested"], {})
        self.assertEqual(box.events(workspace)[-1], "WARMUP_BLOCKED")
        self._assert_everything_refuses(workspace)

        box.remove(support.CONFORMANCE_FAIL_MARKER)
        self._assert_everything_refuses(workspace)
        self.assert_status(box.resume(project), PENDING)
        self.assert_blocked(box.gate(workspace, "RESEARCH"))
        self.assert_status(box.attest(workspace), AUTHORIZED)

    def test_identity_failure_between_warmup_and_attest_blocks_the_cycle(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        self.assert_status(box.warmup(project), PENDING)
        answers = box.answers(workspace)
        registration = box.read(support.REGISTRATION)
        box.remove(support.REGISTRATION)

        result = box.attest(workspace, "--product", "ARTICLE", answers=answers)

        self.assert_blocked(result)
        self.assertIn("R4", result.out)
        self.assertEqual(box.state(workspace)["authorization"]["status"], BLOCKED)

        box.write(support.REGISTRATION, registration)
        again = box.attest(workspace, "--product", "ARTICLE", answers=answers)

        self.assert_blocked(again)
        self.assertEqual(box.state(workspace)["authorization"]["authorized_stages"], [])

    def test_identity_failure_after_authorization_blocks_gate_and_status(self) -> None:
        box = self.box
        workspace = box.authorize()
        registration = box.read(support.REGISTRATION)
        box.remove(support.REGISTRATION)

        status = box.status(workspace)
        self.assert_blocked(status)
        self.assertEqual(
            box.state(workspace)["authorization"]["status"], AUTHORIZED, "status never writes"
        )
        gate = box.gate(workspace, "RESEARCH")

        self.assert_blocked(gate)
        self.assertIn("R4", gate.out)
        state = box.state(workspace)
        self.assertEqual(state["authorization"]["status"], BLOCKED)
        self.assertEqual(box.events(workspace)[-1], "GATE_BLOCKED")
        self.assertIn(BLOCKED, box.report(workspace))

        box.write(support.REGISTRATION, registration)
        self.assert_blocked(box.gate(workspace, "RESEARCH"))
        self.assert_blocked(box.status(workspace))

    def test_usage_error_authorizes_nothing_and_changes_nothing(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        self.assert_status(box.warmup(project), PENDING)
        before = box.state_path(workspace).read_bytes()
        attempts = (
            ("attest", "--workspace", str(workspace), "--approve"),
            ("attest", "--workspace", str(workspace), "--product", "ARTICLE", "--force"),
            ("gate", "--workspace", str(workspace)),
            ("gate", "--workspace", str(workspace), "--stage", "RESEARCH", "--skip-checks"),
            ("authorize", "--workspace", str(workspace)),
            ("status",),
            (),
        )
        for arguments in attempts:
            with self.subTest(arguments=arguments):
                result = box.run(*arguments)

                self.assert_usage_error(result)
                self.assertNotIn(AUTHORIZED, result.out)
                self.assertEqual(box.state_path(workspace).read_bytes(), before)


class UnexpectedErrorTests(SyntheticCase):
    """An unexpected error is `BLOCKED` with exit code 2: never a traceback or a pass."""

    def _run_with_fault(self, target: str, *arguments: str, stdin: str | None = None) -> Result:
        box = self.box
        command = [sys.executable, "-c", FAULT_DRIVER, target, str(box.launcher), *arguments]
        return box.execute(command, stdin=stdin)

    def test_fault_in_a_library_call_blocks_every_command(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.authorize(project)
        commands: dict[str, tuple[str, ...]] = {
            "selfcheck": ("selfcheck",),
            "warmup": ("warmup", "--mode", "resume", "--project", str(project)),
            "gate": ("gate", "--workspace", str(workspace), "--stage", "RESEARCH"),
            "status": ("status", "--workspace", str(workspace)),
        }
        for target in ("hashlib.sha256", "subprocess.run", "json.loads"):
            for name, arguments in commands.items():
                with self.subTest(fault=target, command=name):
                    result = self._run_with_fault(target, *arguments)

                    self.assert_blocked(result)
                    self.assertNotIn(support.VALID, result.out)
                    self.assertNotIn(support.VERIFIED, result.out)

    def test_authorization_that_cannot_be_recorded_is_not_reported(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        self.assert_status(box.warmup(project), PENDING)
        answers = box.answers(workspace)

        result = self._run_with_fault(
            "os.replace",
            "attest",
            "--workspace",
            str(workspace),
            "--product",
            "ARTICLE",
            stdin=answers,
        )

        self.assert_blocked(result)
        state = box.state(workspace)
        self.assertEqual(state["authorization"]["status"], PENDING)
        self.assertEqual(state["authorization"]["authorized_stages"], [])
        self.assert_blocked(box.gate(workspace, "RESEARCH"))
        self.assertEqual(
            sorted(entry.name for entry in workspace.iterdir()),
            [support.REPORT_FILE, support.STATE_FILE],
            "no temporary file is left behind",
        )

    def test_controller_that_cannot_be_loaded_is_blocked(self) -> None:
        box = self.box
        box.write("Agents/ijos-agent/ijos_warmup/report.py", "def broken(:\n")

        for arguments in (("selfcheck",), ("warmup", "--mode", "new", "--project", str(box.root))):
            with self.subTest(arguments=arguments):
                self.assert_blocked(box.run(*arguments))


class NoGenericResearchFallbackTests(SyntheticCase):
    """Row 17: the entry protocol and the output leave no fallback."""

    def test_blocked_output_ends_with_the_stop_directive_and_the_remediation(self) -> None:
        box = self.box
        box.fail_conformance()
        box.remove("Templates/synthesis-ledger.md")
        box.commit()

        result = box.warmup(box.project())

        self.assert_blocked(result, failed=["D1", "D4"])
        self.assertEqual(tuple(result.lines[-6:-2]), support.STOP_DIRECTIVE)
        remediation = result.lines[-2:]
        self.assertIn("D1", remediation[0])
        self.assertIn("D4", remediation[1])

    def test_stop_directive_forbids_proceeding_and_generic_research(self) -> None:
        directive = " ".join(support.STOP_DIRECTIVE)

        self.assertIn("is not authorized and must not proceed", directive)
        self.assertIn("Do not start or continue Discovery, Synthesis or Writing", directive)
        self.assertIn("do not research the subject by other means", directive)
        self.assertIn("do not substitute generic research", directive)

    def test_skill_protocol_carries_the_fail_closed_rule(self) -> None:
        text = (support.AGENT_DIR / "skill" / "SKILL.md").read_text(encoding="utf-8")
        flat = " ".join(text.split())

        self.assertIn("Fail closed.", flat)
        self.assertIn("If the status is `BLOCKED`, or the launcher cannot run, stop.", flat)
        self.assertIn("do not substitute generic research", flat)
        self.assertIn("do not research the subject by other means", flat)
        self.assertIn("Do not look for another copy of IJOS.", flat)
        self.assertIn("Never answer such a request with generic research.", flat)
        self.assertIn("Never skip it, simulate it or report it as passed without running it.", flat)
        self.assertIn("Never work from memory of the methodology", flat)
        step_three = flat[flat.index("## Step 3.") : flat.index("## Step 4.")]
        step_five = flat[flat.index("## Step 5.") : flat.index("## Step 6.")]
        self.assertIn("**`BLOCKED`**: apply rule 2.", step_three)
        self.assertIn("`BLOCKED`: apply rule 2.", step_five)

    def test_no_option_skips_a_check_or_forces_an_authorization(self) -> None:
        box = self.box
        box.fail_conformance()
        project = box.project()
        options = ("--force", "--skip-checks", "--no-verify", "--ignore", "--yes", "--approve")
        for option in options:
            with self.subTest(option=option):
                result = box.warmup(project, option)

                self.assert_usage_error(result)
        self.assert_blocked(box.warmup(project), failed=["D4"])

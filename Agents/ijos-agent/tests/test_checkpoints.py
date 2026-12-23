"""The three checkpoints are preserved: the Warm-up and the gates add none.

Row 16 of the required tests (SPECIFICATION sections 4.1 and 6).
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
import time
import unittest
from pathlib import Path

from tests import support
from tests.support import AUTHORIZED, PENDING, SyntheticCase

CHECKPOINT_NUMBER = re.compile(r"\b(?:Checkpoint|CP)[\s-]*(\d+)", re.IGNORECASE)
ALLOWED_CHECKPOINTS = {"1", "2", "3"}
WAITING_CALLS = {"input", "getpass", "raw_input"}


def agent_documents() -> list[Path]:
    """`SKILL.md`, the specification and every README under `Agents/`."""
    agents = support.AGENT_DIR.parent
    documents = [support.AGENT_DIR / "skill" / "SKILL.md", support.AGENT_DIR / "SPECIFICATION.md"]
    documents.extend(sorted(agents.rglob("README.md")))
    return documents


def agent_sources() -> list[Path]:
    """The controller package, the launcher and the installer."""
    sources = sorted((support.AGENT_DIR / "ijos_warmup").glob("*.py"))
    return [*sources, support.AGENT_DIR / "skill" / "ijos.py", support.AGENT_DIR / "install.py"]


class CheckpointTableTests(SyntheticCase):
    def _assert_blocked_by_the_checkpoint_table(self, old: str, new: str) -> None:
        box = self.box
        box.replace(support.PROCESS, old, new)
        box.commit("test: change the checkpoint table")

        warmup = box.warmup(box.project())
        selfcheck = box.selfcheck()

        self.assert_blocked(warmup, failed=["G2"])
        self.assert_blocked(selfcheck, failed=["G2"])

    def test_process_document_with_a_fourth_checkpoint_column_is_blocked(self) -> None:
        self._assert_blocked_by_the_checkpoint_table(
            support.CHECKPOINT_ROW, support.CHECKPOINT_ROW + " Checkpoint 4 - Placeholder Four |"
        )

    def test_process_document_with_two_checkpoints_is_blocked(self) -> None:
        self._assert_blocked_by_the_checkpoint_table("| Checkpoint 3 - Placeholder Three |", "|")

    def test_process_document_with_renumbered_checkpoints_is_blocked(self) -> None:
        self._assert_blocked_by_the_checkpoint_table(
            "Checkpoint 3 - Placeholder Three", "Checkpoint 4 - Placeholder Four"
        )

    def test_process_document_with_a_repeated_checkpoint_is_blocked(self) -> None:
        self._assert_blocked_by_the_checkpoint_table(
            "Checkpoint 3 - Placeholder Three", "Checkpoint 2 - Placeholder Three"
        )

    def test_process_document_without_the_checkpoint_table_is_blocked(self) -> None:
        self._assert_blocked_by_the_checkpoint_table(
            support.CHECKPOINT_ROW + "\n" + support.CHECKPOINT_DIVIDER, "No table here."
        )

    def test_process_document_without_the_checkpoints_heading_is_blocked(self) -> None:
        self._assert_blocked_by_the_checkpoint_table(
            "## 3. The three human checkpoints", "## 3. Owner intervention points"
        )

    def test_three_checkpoints_are_accepted_and_reported(self) -> None:
        box = self.box

        result = box.selfcheck("--json")

        checks = {check["id"]: check for check in result.payload["record"]["checks"]}
        self.assertEqual(checks["G2"]["status"], "PASS")
        self.assertIs(checks["G2"]["mandatory"], True)

    def test_checkpoint_numbers_outside_the_table_header_are_not_counted(self) -> None:
        box = self.box
        box.replace(
            support.PROCESS,
            "| **Skill** | 01 | 02 | 03 |",
            "| **Skill** | 01 | 02 | 03 |\n| **Rounds** | Checkpoint 3 round 1 | none | none |",
        )
        box.append(support.PROCESS, "After Checkpoint 3 the synthetic pipeline ends.")
        box.commit("test: mention checkpoints below the table header")

        self.assert_status(box.selfcheck(), support.VERIFIED)


class GatesAreNotCheckpointsTests(SyntheticCase):
    def test_gate_returns_at_once_while_standard_input_stays_open(self) -> None:
        box = self.box
        workspace = box.authorize()
        commands = {
            "gate that authorizes": ["gate", "--workspace", str(workspace), "--stage", "RESEARCH"],
            "gate that asks for a read": [
                "gate",
                "--workspace",
                str(workspace),
                "--stage",
                "SYNTHESIS",
            ],
            "status": ["status", "--workspace", str(workspace)],
            "warmup": ["warmup", "--mode", "resume", "--project", str(workspace)],
        }
        expected = {
            "gate that authorizes": AUTHORIZED,
            "gate that asks for a read": PENDING,
            "status": PENDING,
            "warmup": PENDING,
        }
        for label, arguments in commands.items():
            with self.subTest(command=label):
                started = time.monotonic()
                process = subprocess.Popen(
                    [sys.executable, str(box.launcher), *arguments],
                    cwd=box.elsewhere,
                    env=box.environment(),
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                try:
                    process.wait(timeout=60)
                    elapsed = time.monotonic() - started
                    assert process.stdout is not None
                    output = process.stdout.read().decode("utf-8")
                finally:
                    if process.poll() is None:
                        process.kill()
                    for stream in (process.stdin, process.stdout, process.stderr):
                        if stream is not None:
                            stream.close()
                    process.wait()

                self.assertLess(elapsed, 30, "the command waited for input")
                self.assertTrue(
                    output.startswith(support.STATUS_PREFIX + expected[label]), output[:300]
                )

    def test_warmup_and_gates_authorize_without_any_owner_step(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)

        outputs = [box.warmup(project), box.attest(workspace, "--product", "ARTICLE")]
        for stage in support.STAGES[1:]:
            gate = box.gate(workspace, stage)
            outputs.append(gate)
            if gate.status == PENDING:
                outputs.append(box.attest(workspace))

        self.assertEqual(
            box.state(workspace)["authorization"]["authorized_stages"], list(support.STAGES)
        )
        for result in outputs:
            self.assertEqual(result.code, support.EXIT_OK, result.describe())
            numbers = set(CHECKPOINT_NUMBER.findall(result.out))
            self.assertLessEqual(numbers, ALLOWED_CHECKPOINTS, result.describe())
            for phrase in ("approve", "approval", "confirm", "wait for the owner"):
                self.assertNotIn(phrase, result.out.lower(), result.describe())


class StaticCheckpointTests(unittest.TestCase):
    def test_controller_never_waits_for_typed_input(self) -> None:
        for path in agent_sources():
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                function = node.func
                name = function.id if isinstance(function, ast.Name) else None
                attribute = function.attr if isinstance(function, ast.Attribute) else None
                with self.subTest(path=path.name, line=node.lineno):
                    self.assertNotIn(name, WAITING_CALLS)
                    self.assertNotIn(attribute, WAITING_CALLS)
            self.assertIsNone(
                re.search(r"\binput\s*\(", path.read_text(encoding="utf-8")), path.name
            )

    def test_agent_documents_define_no_further_checkpoint(self) -> None:
        documents = agent_documents()
        names = {path.name for path in documents}
        self.assertLessEqual({"SKILL.md", "SPECIFICATION.md", "README.md"}, names)
        self.assertGreaterEqual(len(documents), 4)
        for path in documents:
            with self.subTest(document=str(path.relative_to(support.AGENT_DIR.parent))):
                numbers = set(CHECKPOINT_NUMBER.findall(path.read_text(encoding="utf-8")))
                self.assertLessEqual(numbers, ALLOWED_CHECKPOINTS)

    def test_agent_sources_define_no_further_checkpoint(self) -> None:
        for path in [*agent_sources(), support.AGENT_DIR / "manifest.json"]:
            with self.subTest(source=path.name):
                numbers = set(CHECKPOINT_NUMBER.findall(path.read_text(encoding="utf-8")))
                self.assertLessEqual(numbers, ALLOWED_CHECKPOINTS)

    def test_skill_protocol_keeps_exactly_three_checkpoints(self) -> None:
        text = (support.AGENT_DIR / "skill" / "SKILL.md").read_text(encoding="utf-8")
        flat = " ".join(text.split())

        self.assertIn("**Exactly three checkpoints**", flat)
        self.assertIn("`Docs/ijos-process.md` section 3", flat)
        self.assertIn(
            "The Warm-up and the stage gates are automatic checks, not checkpoints: "
            "never ask the owner to approve them.",
            flat,
        )
        self.assertIn("continue without waiting", flat)
        self.assertIn("`AUTHORIZED`: continue at once.", flat)

    def test_manifest_declares_exactly_three_checkpoints(self) -> None:
        manifest = json.loads((support.AGENT_DIR / "manifest.json").read_text(encoding="utf-8"))

        self.assertEqual(manifest["process"]["checkpoints"], [1, 2, 3])

"""Successful invocation, Skill discovery, products and the Warm-up report.

Rows 1, 2, 9, 14 and 15 of the required tests (see `README.md`).
"""

from __future__ import annotations

import re
import shlex
import sys
from pathlib import Path

from tests import support
from tests.support import AUTHORIZED, PENDING, SyntheticCase

SUBJECT_MARKER = "Subject-A-Marker-7F3A9"
STATE_KEYS = {
    "schema_version",
    "kind",
    "integrity",
    "project",
    "workspace",
    "binding",
    "output",
    "authorization",
    "attested",
    "pending",
    "warmups",
    "history",
}
BINDING_KEYS = {
    "ijos_version",
    "commit",
    "source",
    "bound_by",
    "owner_decision",
    "bound_at",
    "files",
    "newer_local_version",
}
AUTHORIZATION_KEYS = {
    "status",
    "warmup_id",
    "session",
    "stage",
    "authorized_stages",
    "authorized_at",
    "reason",
    "failed_attestations",
    "protocol",
}
PAYLOAD_KEYS = {
    "status",
    "exit_code",
    "message",
    "warmup_id",
    "workspace",
    "state_path",
    "record",
    "pending",
    "binding",
    "authorization",
    "output",
}
RECORD_KEYS = {
    "warmup_id",
    "timestamp",
    "mode",
    "session",
    "agent",
    "repository",
    "release_check",
    "ijos_version",
    "methodology",
    "skills",
    "dependencies",
    "conformance",
    "researcher",
    "project",
    "stage",
    "checks",
    "result",
    "failed",
}
CHECK_IDS = [
    *("R1", "R2", "R3", "R4", "R5", "R6", "R7"),
    *("V1", "V2", "V3"),
    *("G1", "G2", "G3"),
    *("S0", "S1", "S2", "S3", "S4"),
    *("D1", "D2", "D3", "D4", "D5"),
    *("P1", "P2", "P3", "P4", "P5", "P6"),
    "B1",
]
PRODUCT_PLACEHOLDER = "<ARTICLE|DOSSIER|LITE|CORPUS|UNCERTAIN>"
PRODUCT_LINE = "Declare the product as Docs/ijos-process.md section 0 defines it."


def printed_attest_script(box: support.Sandbox, result: support.Result, workspace: Path) -> str:
    """The attest command a pending output prints, with the quoted lines filled in.

    Only three things change: `python3` becomes the interpreter of the tests, the
    product placeholder becomes `ARTICLE`, and each `<text of line n>` placeholder
    becomes the line the session would have read.
    """
    block = result.next_action()
    printed = block[block.index("3. Run:") + 1 :]
    texts = {f"@@ {file}:{number}": text for file, number, text in box.challenged_lines(workspace)}
    script = [
        printed[0]
        .replace("python3 ", f"{shlex.quote(sys.executable)} ", 1)
        .replace(PRODUCT_PLACEHOLDER, "ARTICLE")
    ]
    for line in printed[1:]:
        header = script[-1]
        script.append(texts.get(header, line))
    return "\n".join(script) + "\n"


def printed_gate_command(result: support.Result) -> str:
    """The gate command an authorized output prints, run with the tests' interpreter."""
    prefix = "Before the next stage, run: python3 "
    line = next(line for line in result.next_action() if line.startswith(prefix))
    return f"{shlex.quote(sys.executable)} {line.removeprefix(prefix)}"


class SuccessfulInvocationTests(SyntheticCase):
    """Row 1: `warmup` then `attest` authorizes a new ARTICLE run."""

    def test_warmup_then_attest_authorizes_a_new_article_run(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)

        warmup = box.warmup(project, session=support.SESSION)

        self.assert_status(warmup, PENDING)
        self.assertTrue(workspace.is_dir(), "the Warm-up creates the workspace")
        self.assertEqual(box.state(workspace)["authorization"]["status"], PENDING)

        attest = box.attest(workspace, "--product", "ARTICLE")

        self.assert_status(attest, AUTHORIZED)
        state = box.state(workspace)
        self.assertEqual(state["authorization"]["status"], AUTHORIZED)
        self.assertEqual(state["authorization"]["authorized_stages"], ["DISCOVERY"])
        self.assertEqual(state["output"], {"product_type": "ARTICLE", "depth_preset": None})
        self.assertIsNone(state["pending"])
        self.assert_status(box.status(workspace), support.VALID)

    def test_evidence_files_exist_in_the_workspace_and_nowhere_else(self) -> None:
        box = self.box
        project = box.project()

        workspace = box.authorize(project)

        names = sorted(entry.name for entry in workspace.iterdir())
        self.assertEqual(names, [support.REPORT_FILE, support.STATE_FILE])
        self.assertEqual([entry.name for entry in project.iterdir()], [support.WORKSPACE_NAME])
        self.assertEqual(box.blocked_records(), [], "a verified Warm-up leaves no temp record")

    def test_warmup_alone_authorizes_nothing(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)

        warmup = box.warmup(project)

        self.assert_status(warmup, PENDING)
        self.assertNotIn(AUTHORIZED, warmup.out)
        state = box.state(workspace)
        self.assertEqual(state["authorization"]["authorized_stages"], [])
        self.assertIsNone(state["authorization"]["authorized_at"])
        self.assertEqual(state["attested"], {})
        self.assert_blocked(box.gate(workspace, "RESEARCH"))
        self.assertEqual(box.status(workspace).code, support.EXIT_BLOCKED)

    def test_state_file_follows_the_documented_structure(self) -> None:
        box = self.box
        project = box.project()

        workspace = box.authorize(project, session=support.SESSION)

        state = box.state(workspace)
        self.assertEqual(set(state), STATE_KEYS)
        self.assertEqual(state["schema_version"], 1)
        self.assertEqual(state["kind"], "ijos-warmup-state")
        self.assertEqual(state["project"], str(project))
        self.assertEqual(state["workspace"], str(workspace))

        binding = state["binding"]
        self.assertEqual(set(binding), BINDING_KEYS)
        self.assertEqual(binding["ijos_version"], support.CURRENT_VERSION)
        self.assertEqual(binding["commit"], box.head)
        self.assertEqual(binding["source"], "worktree")
        self.assertEqual(binding["bound_by"], "new-run")
        self.assertIsNone(binding["owner_decision"])
        self.assertIsNone(binding["newer_local_version"])
        self.assertRegex(binding["bound_at"], support.TIMESTAMP_PATTERN)
        self.assertEqual(sorted(binding["files"]), list(support.WIDEST_SET))
        self.assertNotIn(support.GOVERNING, binding["files"], "AGENTS.md is never bound")
        roles = {
            support.PROCESS: "process",
            support.PROFILE: "profile",
            support.LITE_PROFILE: "profile",
            support.CORPUS_PROFILE: "profile",
        }
        for path, meta in binding["files"].items():
            target = box.path(path)
            self.assertEqual(meta["sha256"], support.file_sha256(target), path)
            self.assertEqual(meta["bytes"], target.stat().st_size, path)
            self.assertEqual(meta["lines"], len(support.read_lines(target)), path)
            self.assertEqual(meta["role"], roles.get(path, "skill"), path)

        authorization = state["authorization"]
        self.assertEqual(set(authorization), AUTHORIZATION_KEYS)
        self.assertRegex(authorization["warmup_id"], support.WARMUP_ID_PATTERN)
        self.assertEqual(authorization["session"], support.SESSION)
        self.assertEqual(authorization["stage"], "DISCOVERY")
        self.assertRegex(authorization["authorized_at"], support.TIMESTAMP_PATTERN)
        self.assertIsNone(authorization["reason"])
        self.assertEqual(authorization["failed_attestations"], 0)

        required = [support.GOVERNING, support.PROCESS, support.DISCOVERY]
        self.assertEqual(sorted(state["attested"]), sorted(required))
        for path, entry in state["attested"].items():
            self.assertEqual(entry["sha256"], support.file_sha256(box.path(path)), path)
            self.assertRegex(entry["at"], support.TIMESTAMP_PATTERN)
            self.assertTrue(entry["lines"], path)
        for entry in state["history"]:
            self.assertEqual(set(entry), {"at", "event", "detail"})
            self.assertRegex(entry["at"], support.TIMESTAMP_PATTERN)

    def test_state_file_integrity_is_the_hash_of_its_canonical_json(self) -> None:
        box = self.box

        workspace = box.authorize()

        state = box.state(workspace)
        self.assertRegex(state["integrity"], support.SHA256_PATTERN)
        self.assertEqual(state["integrity"], support.spec_integrity(state))

    def test_history_is_append_only_and_every_cycle_keeps_its_record(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.authorize(project)
        first_history = box.state(workspace)["history"]
        first_record = box.record(workspace)
        events = [entry["event"] for entry in first_history]
        self.assertEqual(events[0], "WARMUP_VERIFIED")
        self.assertEqual(events[-1], "AUTHORIZED")
        self.assertEqual(
            sorted(events),
            sorted(["WARMUP_VERIFIED", "ATTESTATION_PASSED", "PRODUCT_DECLARED", "AUTHORIZED"]),
        )

        self.assert_status(box.resume(project), PENDING)
        box.attest_until_authorized(workspace)
        box.pass_gate(workspace, "RESEARCH")

        state = box.state(workspace)
        self.assertEqual(state["history"][: len(first_history)], first_history)
        self.assertEqual(len(state["warmups"]), 2)
        self.assertEqual(state["warmups"][0]["warmup_id"], first_record["warmup_id"])
        self.assertNotEqual(state["warmups"][1]["warmup_id"], first_record["warmup_id"])
        self.assertEqual(state["warmups"][1]["mode"], "resume")
        self.assertEqual(box.events(workspace)[-1], "GATE_AUTHORIZED")

    def test_challenge_covers_the_governing_file_the_process_and_the_entry_skill(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)

        self.assert_status(box.warmup(project), PENDING)

        pending = box.state(workspace)["pending"]
        self.assertEqual(pending["purpose"], "warmup")
        self.assertEqual(pending["stage"], "DISCOVERY")
        self.assertRegex(pending["issued_at"], support.TIMESTAMP_PATTERN)
        files = [item["file"] for item in pending["items"]]
        self.assertEqual(files, [support.GOVERNING, support.PROCESS, support.DISCOVERY])
        for item in pending["items"]:
            self.assertEqual(item["read_path"], str(box.path(item["file"])))
            self.assertEqual(item["sha256"], support.file_sha256(box.path(item["file"])))

    def test_stage_option_selects_the_skill_of_the_entry_stage(self) -> None:
        box = self.box
        expected = {"SYNTHESIS": support.SYNTHESIS, "WRITING": support.WRITING}
        for stage, skill in expected.items():
            with self.subTest(stage=stage):
                project = box.project(f"Subject {stage}")
                workspace = box.workspace(project)

                self.assert_status(box.warmup(project, "--stage", stage), PENDING)

                self.assertEqual(
                    box.pending_files(workspace), [support.GOVERNING, support.PROCESS, skill]
                )
                box.attest_until_authorized(workspace, "--product", "ARTICLE")
                authorization = box.state(workspace)["authorization"]
                self.assertEqual(authorization["stage"], stage)
                self.assertEqual(authorization["authorized_stages"], [stage])

    def test_unknown_stage_is_a_usage_error(self) -> None:
        box = self.box
        project = box.project()

        result = box.warmup(project, "--stage", "PUBLICATION")

        self.assert_usage_error(result)
        self.assertFalse(box.workspace(project).exists())

    def test_empty_session_value_is_a_usage_error(self) -> None:
        box = self.box
        project = box.project()

        result = box.warmup(project, session="")

        self.assert_usage_error(result)
        self.assertIn("--session is empty", result.out)
        self.assertFalse(box.workspace(project).exists())

    def test_warmup_without_a_session_records_none(self) -> None:
        box = self.box
        project = box.project()

        self.assert_status(box.warmup(project), PENDING)

        self.assertIsNone(box.state(box.workspace(project))["authorization"]["session"])


class NextActionTests(SyntheticCase):
    """The NEXT ACTION blocks name the exact files, lines and commands (brief A.8)."""

    def test_pending_output_names_the_files_the_lines_and_the_attest_command(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)

        result = box.warmup(project)

        self.assert_status(result, PENDING)
        lines = result.lines
        self.assertIn(support.NEXT_ACTION, lines)
        block = result.next_action()
        self.assertEqual(
            block[0],
            "1. Read each file in full, from its first line to its last. Where the reading tool "
            "returns only part of a file, continue until the last line:",
        )
        items = box.pending_items(workspace)
        for item in items:
            count = len(support.read_lines(box.path(item["file"])))
            self.assertIn(f"   - {item['read_path']}  ({item['file']}, {count} lines)", block)
            numbers = ", ".join(str(entry["line"]) for entry in item["lines"])
            self.assertIn(f"   - {item['file']}: lines {numbers}", block)
        self.assertIn("2. Quote these lines exactly:", block)
        self.assertIn(PRODUCT_LINE, block)
        command = block[block.index("3. Run:") + 1]
        self.assertEqual(
            command,
            f'python3 "{box.launcher}" attest --workspace "{workspace}" '
            f"--product {PRODUCT_PLACEHOLDER} <<'IJOS_ATTEST'",
        )
        self.assertEqual(block[-1], "IJOS_ATTEST")
        headers = [line for line in block if line.startswith("@@ ")]
        expected = [
            f"@@ {file}:{number}" for file, number, _text in box.challenged_lines(workspace)
        ]
        self.assertEqual(headers, expected)

    def test_output_and_state_never_carry_the_text_of_a_challenged_line(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)

        result = box.warmup(project)

        challenged = box.challenged_lines(workspace)
        self.assertTrue(challenged)
        state_text = box.state_path(workspace).read_text(encoding="utf-8")
        report_text = box.report(workspace)
        for file, number, text in challenged:
            for label, haystack in (
                ("output", result.out),
                ("state", state_text),
                ("report", report_text),
            ):
                self.assertNotIn(text, haystack, f"{label} carries line {number} of {file}")

    def test_stored_digest_is_the_sha256_of_the_normalized_line(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        box.warmup(project)

        for item in box.pending_items(workspace):
            lines = support.read_lines(box.path(item["file"]))
            for entry in item["lines"]:
                self.assertEqual(set(entry), {"line", "digest"})
                expected = support.spec_line_digest(lines[entry["line"] - 1])
                self.assertEqual(entry["digest"], expected, item["file"])

    def test_product_option_is_offered_only_while_the_product_is_undeclared(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        box.warmup(project)

        first = box.attest(workspace, "--product", "DOSSIER")

        self.assert_status(first, PENDING)
        self.assertNotIn(PRODUCT_PLACEHOLDER, first.out)
        self.assertNotIn(PRODUCT_LINE, first.out)
        command = first.next_action()[first.next_action().index("3. Run:") + 1]
        self.assertEqual(
            command, f'python3 "{box.launcher}" attest --workspace "{workspace}" <<\'IJOS_ATTEST\''
        )

    def test_authorized_output_names_the_stage_the_version_and_the_next_gate(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        box.warmup(project, session=support.SESSION)

        result = box.attest(workspace, "--product", "ARTICLE")

        self.assert_status(result, AUTHORIZED)
        block = result.next_action()
        match = re.fullmatch(
            r"Proceed with stage DISCOVERY under IJOS 0\.5\.0 \(commit ([0-9a-f]{7,40})\)\.",
            block[0],
        )
        self.assertIsNotNone(match, block[0])
        assert match is not None
        self.assertTrue(box.head.startswith(match.group(1)))
        self.assertEqual(
            block[1],
            'Record ijos_version "0.5.0" in run-state.json (Docs/ijos-process.md section 4c).',
        )
        self.assertEqual(
            block[2],
            f'Before the next stage, run: python3 "{box.launcher}" gate '
            f'--workspace "{workspace}" --stage RESEARCH --session "{support.SESSION}"',
        )

    def test_gate_line_has_no_session_when_none_was_recorded(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        box.warmup(project)

        result = box.attest(workspace, "--product", "ARTICLE")

        gate_line = result.next_action()[2]
        self.assertTrue(gate_line.endswith("--stage RESEARCH"), gate_line)
        self.assertNotIn("--session", gate_line)

    def test_no_gate_line_follows_machine_complete(self) -> None:
        box = self.box
        workspace = box.authorize()
        box.pass_gate(workspace, "WRITING")

        result = box.gate(workspace, "MACHINE_COMPLETE")

        self.assert_status(result, AUTHORIZED)
        block = result.next_action()
        self.assertTrue(block[0].startswith("Proceed with stage MACHINE_COMPLETE under IJOS 0.5.0"))
        self.assertFalse([line for line in block if "gate --workspace" in line], block)

    def test_printed_attest_and_gate_commands_run_as_printed(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        warmup = box.warmup(project, session=support.SESSION)

        attest = box.execute(["/bin/sh", "-c", printed_attest_script(box, warmup, workspace)])

        self.assert_status(attest, AUTHORIZED)

        gate = box.execute(["/bin/sh", "-c", printed_gate_command(attest)])

        self.assert_status(gate, AUTHORIZED)
        self.assertEqual(
            box.state(workspace)["authorization"]["authorized_stages"], ["DISCOVERY", "RESEARCH"]
        )

    def test_printed_commands_are_safe_for_paths_with_shell_and_non_ascii_characters(
        self,
    ) -> None:
        box = self.box
        name = (
            "Subject \"A\" $(touch injected) `touch injected` 'B' \\ & ; \u0633\u0648\u0698\u0647"
        )
        project = box.project(name)
        workspace = box.workspace(project)

        warmup = box.warmup(project, session=support.SESSION)

        self.assert_status(warmup, PENDING)
        self.assertEqual(box.state(workspace)["project"], str(project))

        attest = box.execute(["/bin/sh", "-c", printed_attest_script(box, warmup, workspace)])
        self.assert_status(attest, AUTHORIZED)
        gate = box.execute(["/bin/sh", "-c", printed_gate_command(attest)])
        self.assert_status(gate, AUTHORIZED)

        other = box.gate(workspace, "SYNTHESIS", "--session", "session-two")
        self.assert_blocked(other)
        remedy = (other.after_stop_directive() or [""])[-1]
        command = remedy[remedy.index("python3 ") :]
        interpreter = shlex.quote(sys.executable)
        resumed = box.execute(["/bin/sh", "-c", command.replace("python3 ", f"{interpreter} ", 1)])

        self.assert_status(resumed, PENDING)
        self.assertEqual(box.state(workspace)["workspace"], str(workspace))
        self.assertEqual(list(box.root.rglob("injected")), [], "a path was executed by the shell")
        self.assertEqual(list(box.elsewhere.iterdir()), [])

    def test_json_output_is_one_object_with_the_same_keys_for_every_command(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        commands = {
            "selfcheck": lambda: box.selfcheck("--json"),
            "warmup": lambda: box.warmup(project, "--json"),
            "attest": lambda: box.attest(workspace, "--product", "ARTICLE", "--json"),
            "gate": lambda: box.gate(workspace, "RESEARCH", "--json"),
            "status": lambda: box.status(workspace, "--json"),
            "rebind": lambda: box.rebind(workspace, "D-001", "--json"),
            "usage error": lambda: box.run("gate", "--json"),
        }
        expected = {
            "selfcheck": (support.VERIFIED, support.EXIT_OK),
            "warmup": (PENDING, support.EXIT_OK),
            "attest": (AUTHORIZED, support.EXIT_OK),
            "gate": (AUTHORIZED, support.EXIT_OK),
            "status": (support.VALID, support.EXIT_OK),
            "rebind": (support.BLOCKED, support.EXIT_BLOCKED),
        }
        for name, command in commands.items():
            with self.subTest(command=name):
                result = command()
                self.assert_no_traceback(result)
                payload = result.payload
                self.assertEqual(set(payload), PAYLOAD_KEYS)
                self.assertEqual(payload["exit_code"], result.code)
                self.assertIsInstance(payload["message"], str)
                if name in expected:
                    status, code = expected[name]
                    self.assertEqual((payload["status"], result.code), (status, code))
                else:
                    self.assertEqual(result.code, support.EXIT_USAGE)
        payload = box.status(workspace, "--json").payload
        self.assertEqual(payload["workspace"], str(workspace))
        self.assertEqual(payload["state_path"], str(box.state_path(workspace)))
        self.assertEqual(payload["binding"], box.state(workspace)["binding"])
        self.assertEqual(payload["authorization"], box.state(workspace)["authorization"])
        self.assertEqual(payload["output"], box.state(workspace)["output"])
        self.assertEqual(payload["record"]["warmup_id"], payload["warmup_id"])


class SkillDiscoveryTests(SyntheticCase):
    """Row 2: the record lists the three Skills of the canonical table."""

    def test_record_lists_the_three_skills_with_paths_and_hashes_of_the_canonical_table(
        self,
    ) -> None:
        box = self.box
        row = re.compile(
            r"^\|\s*Skill\s+(\d{2})\s*\|\s*\*\*(.+?)\*\*\s*\|\s*(.+?)\s*\|\s*`(.+?)`\s*\|"
        )
        table = [
            match.groups()
            for match in map(row.match, box.read(support.PROCESS).splitlines())
            if match is not None
        ]
        self.assertEqual(len(table), 3, "the synthetic process document declares three Skills")

        workspace = box.authorize()

        skills = box.record(workspace)["skills"]
        self.assertEqual(len(skills), 3)
        listed = {entry["number"]: entry for entry in skills.values()}
        for number, _short_name, _english, path in table:
            entry = listed[number]
            self.assertEqual(entry["path"], path)
            self.assertEqual(entry["sha256"], support.file_sha256(box.path(path)))
            self.assertIs(entry["verified"], True)
        self.assertEqual(sorted(skills), ["discovery", "synthesis", "writing"])

    def test_report_names_every_skill_with_number_name_path_and_hash(self) -> None:
        box = self.box
        project = box.project()

        result = box.warmup(project)

        for skill in support.SKILLS:
            digest = support.file_sha256(box.path(skill.path))[:12]
            matching = [
                line
                for line in result.lines
                if skill.path in line and digest in line and skill.english in line
            ]
            self.assertEqual(len(matching), 1, f"Skill {skill.number} in the report")
            self.assertIn(f"Skill {skill.number}", matching[0])
            self.assertIn("verified", matching[0])

    def test_selfcheck_verifies_repository_version_skills_and_dependencies_only(self) -> None:
        box = self.box

        result = box.selfcheck("--json")

        self.assertEqual(result.code, support.EXIT_OK, result.describe())
        payload = result.payload
        self.assertEqual(payload["status"], support.VERIFIED)
        record = payload["record"]
        ids = [check["id"] for check in record["checks"]]
        # R7 asks for newer releases, which only a new investigation does.
        self.assertEqual(
            ids, [check for check in CHECK_IDS if check[0] in "RVGSD" and check != "R7"]
        )
        self.assertTrue(all(check["status"] == "PASS" for check in record["checks"]))
        self.assertIsNone(payload["workspace"])
        self.assertIsNone(payload["state_path"])
        self.assertEqual(
            sorted(entry.name for entry in box.root.iterdir()),
            sorted(
                path.name for path in (box.repo, box.releases, box.home, box.tmp, box.elsewhere)
            ),
        )


class ArticleInvocationTests(SyntheticCase):
    """Row 14: an ARTICLE run never reads or binds the profile into its effective set."""

    def test_article_reads_exclude_the_profile(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)

        self.assert_status(box.warmup(project), PENDING)
        self.assertNotIn(support.PROFILE, box.pending_files(workspace))
        result = box.attest(workspace, "--product", "ARTICLE")

        self.assert_status(result, AUTHORIZED)
        state = box.state(workspace)
        self.assertNotIn(support.PROFILE, state["attested"])
        self.assertEqual(
            sorted(state["attested"]),
            sorted([support.GOVERNING, support.PROCESS, support.DISCOVERY]),
        )

    def test_article_effective_set_and_fingerprint_exclude_the_profile(self) -> None:
        box = self.box

        workspace = box.authorize(product="ARTICLE")

        record = box.record(workspace)
        self.assertEqual(record["output"], {"product_type": "ARTICLE", "depth_preset": None})
        self.assertEqual(record["methodology"]["effective"], list(support.ARTICLE_SET))
        self.assertEqual(record["methodology"]["fingerprint"], box.fingerprint(support.ARTICLE_SET))

    def test_article_gates_never_ask_for_the_profile(self) -> None:
        box = self.box
        workspace = box.authorize(product="ARTICLE")

        for stage in support.STAGES[1:]:
            result = box.gate(workspace, stage)
            self.assertNotIn(support.PROFILE, box.pending_files(workspace), stage)
            if result.status == PENDING:
                box.attest_until_authorized(workspace)

        self.assertNotIn(support.PROFILE, box.state(workspace)["attested"])
        self.assertEqual(
            box.state(workspace)["authorization"]["authorized_stages"], list(support.STAGES)
        )


class DossierInvocationTests(SyntheticCase):
    """Row 15: DOSSIER and UNCERTAIN require the profile; depth is DOSSIER-only."""

    def test_dossier_requires_the_profile_to_be_read_before_authorization(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        box.warmup(project)

        first = box.attest(workspace, "--product", "DOSSIER", "--depth", "COMPACT")

        self.assert_status(first, PENDING)
        self.assertNotIn(AUTHORIZED, first.out)
        self.assertEqual(box.pending_files(workspace), [support.PROFILE])
        state = box.state(workspace)
        self.assertEqual(state["authorization"]["authorized_stages"], [])
        self.assertEqual(state["output"], {"product_type": "DOSSIER", "depth_preset": "COMPACT"})
        self.assert_blocked(box.gate(workspace, "RESEARCH"))

        second = box.attest(workspace)

        self.assert_status(second, AUTHORIZED)
        state = box.state(workspace)
        self.assertIn(support.PROFILE, state["attested"])
        self.assertEqual(state["output"], {"product_type": "DOSSIER", "depth_preset": "COMPACT"})
        record = box.record(workspace)
        self.assertEqual(record["output"], {"product_type": "DOSSIER", "depth_preset": "COMPACT"})
        self.assertEqual(record["methodology"]["effective"], list(support.DOSSIER_SET))
        self.assertEqual(record["methodology"]["fingerprint"], box.fingerprint(support.DOSSIER_SET))
        self.assertNotIn(support.LITE_PROFILE, state["attested"])
        self.assertIn("DOSSIER (COMPACT)", second.out)

    def test_uncertain_requires_every_profile(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        box.warmup(project)

        first = box.attest(workspace, "--product", "UNCERTAIN")

        self.assert_status(first, PENDING)
        self.assertEqual(
            box.pending_files(workspace),
            [support.PROFILE, support.LITE_PROFILE, support.CORPUS_PROFILE],
        )

        second = box.attest(workspace)

        self.assert_status(second, AUTHORIZED)
        state = box.state(workspace)
        self.assertIn(support.PROFILE, state["attested"])
        self.assertIn(support.LITE_PROFILE, state["attested"])
        self.assertIn(support.CORPUS_PROFILE, state["attested"])
        record = box.record(workspace)
        self.assertEqual(record["output"]["product_type"], "UNCERTAIN")
        self.assertEqual(record["methodology"]["effective"], list(support.WIDEST_SET))
        self.assertEqual(record["methodology"]["fingerprint"], box.fingerprint(support.WIDEST_SET))

    def test_profile_challenge_cannot_be_skipped_with_a_wrong_answer(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        box.warmup(project)
        box.attest(workspace, "--product", "DOSSIER")

        result = box.attest(workspace, answers=box.answers(workspace, wrong=[support.PROFILE]))

        self.assert_status(result, PENDING)
        self.assertNotIn(support.PROFILE, box.state(workspace)["attested"])
        self.assertEqual(box.state(workspace)["authorization"]["authorized_stages"], [])

    def test_depth_without_dossier_is_a_usage_error(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        box.warmup(project)
        before = box.state_path(workspace).read_bytes()
        attempts = (
            ("--product", "ARTICLE", "--depth", "COMPACT"),
            ("--product", "UNCERTAIN", "--depth", "COMPREHENSIVE"),
            ("--depth", "COMPACT"),
        )
        for options in attempts:
            with self.subTest(options=options):
                result = box.attest(workspace, *options)

                self.assert_usage_error(result)
                self.assertEqual(box.state_path(workspace).read_bytes(), before)

    def test_depth_and_product_outside_the_vocabulary_are_usage_errors(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        box.warmup(project)
        before = box.state_path(workspace).read_bytes()
        attempts = (
            ("--product", "REPORT"),
            ("--product", "article"),
            ("--product", "DOSSIER", "--depth", "FULL"),
        )
        for options in attempts:
            with self.subTest(options=options):
                result = box.attest(workspace, *options)

                self.assert_usage_error(result)
                self.assertEqual(box.state_path(workspace).read_bytes(), before)

    def test_new_run_without_a_declared_product_stays_pending(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        box.warmup(project)

        result = box.attest(workspace)

        self.assertEqual(result.status, PENDING, result.describe())
        self.assertEqual(result.code, support.EXIT_USAGE, result.describe())
        self.assertIn("declare the product with --product", result.out)
        self.assertIn(PRODUCT_PLACEHOLDER, result.out)
        state = box.state(workspace)
        self.assertEqual(state["authorization"]["status"], PENDING)
        self.assertEqual(state["authorization"]["authorized_stages"], [])
        self.assertIsNone(state["output"]["product_type"])
        self.assert_blocked(box.gate(workspace, "RESEARCH"))

        declared = box.attest(workspace, "--product", "ARTICLE", answers="")

        self.assert_status(declared, AUTHORIZED)

    def test_dossier_gates_do_not_ask_again_for_a_profile_attested_in_the_cycle(self) -> None:
        box = self.box
        workspace = box.authorize(product="DOSSIER", depth="COMPREHENSIVE")

        result = box.gate(workspace, "SYNTHESIS")

        self.assert_status(result, PENDING)
        self.assertEqual(box.pending_files(workspace), [support.SYNTHESIS])

    def test_resumed_dossier_run_reads_the_profile_from_the_start(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.existing_run(
            project, ijos_version=support.CURRENT_VERSION, product_type="DOSSIER"
        )

        result = box.resume(project)

        self.assert_status(result, PENDING)
        self.assertEqual(
            box.pending_files(workspace),
            [support.GOVERNING, support.PROCESS, support.DISCOVERY, support.PROFILE],
        )
        self.assertNotIn(PRODUCT_PLACEHOLDER, result.out)
        self.assertEqual(box.state(workspace)["output"]["product_type"], "DOSSIER")

    def test_resumed_run_without_a_recorded_product_is_an_article(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.existing_run(project, ijos_version=support.CURRENT_VERSION)

        self.assert_status(box.resume(project), PENDING)
        result = box.attest(workspace)

        self.assert_status(result, AUTHORIZED)
        self.assertEqual(box.state(workspace)["output"]["product_type"], "ARTICLE")
        self.assertNotIn(support.PROFILE, box.state(workspace)["attested"])


class LiteInvocationTests(SyntheticCase):
    """Row 23: a LITE run requires the Lite profile and nothing of the dossier profile."""

    def test_lite_requires_the_lite_profile_to_be_read_before_authorization(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        box.warmup(project)

        first = box.attest(workspace, "--product", "LITE")

        self.assert_status(first, PENDING)
        self.assertNotIn(AUTHORIZED, first.out)
        self.assertEqual(box.pending_files(workspace), [support.LITE_PROFILE])
        state = box.state(workspace)
        self.assertEqual(state["authorization"]["authorized_stages"], [])
        self.assertEqual(state["output"], {"product_type": "LITE", "depth_preset": None})
        self.assert_blocked(box.gate(workspace, "RESEARCH"))

        second = box.attest(workspace)

        self.assert_status(second, AUTHORIZED)
        state = box.state(workspace)
        self.assertIn(support.LITE_PROFILE, state["attested"])
        self.assertNotIn(support.PROFILE, state["attested"])
        record = box.record(workspace)
        self.assertEqual(record["output"], {"product_type": "LITE", "depth_preset": None})
        self.assertEqual(record["methodology"]["effective"], list(support.LITE_SET))
        self.assertEqual(record["methodology"]["fingerprint"], box.fingerprint(support.LITE_SET))
        self.assertNotIn(support.PROFILE, record["methodology"]["effective"])
        self.assertIn("LITE", second.out)

    def test_lite_profile_challenge_cannot_be_skipped_with_a_wrong_answer(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        box.warmup(project)
        box.attest(workspace, "--product", "LITE")

        result = box.attest(workspace, answers=box.answers(workspace, wrong=[support.LITE_PROFILE]))

        self.assert_status(result, PENDING)
        self.assertNotIn(support.LITE_PROFILE, box.state(workspace)["attested"])
        self.assertEqual(box.state(workspace)["authorization"]["authorized_stages"], [])

    def test_depth_with_lite_is_a_usage_error(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        box.warmup(project)
        before = box.state_path(workspace).read_bytes()
        for depth in ("COMPACT", "COMPREHENSIVE"):
            with self.subTest(depth=depth):
                result = box.attest(workspace, "--product", "LITE", "--depth", depth)

                self.assert_usage_error(result)
                self.assertEqual(box.state_path(workspace).read_bytes(), before)

    def test_lite_gates_ask_for_the_stage_skill_and_never_for_the_dossier_profile(self) -> None:
        box = self.box
        workspace = box.authorize(product="LITE")

        for stage in support.STAGES[1:]:
            result = box.gate(workspace, stage)
            pending = box.pending_files(workspace)
            self.assertNotIn(support.PROFILE, pending, stage)
            self.assertNotIn(support.LITE_PROFILE, pending, stage)
            if result.status == PENDING:
                box.attest_until_authorized(workspace)

        state = box.state(workspace)
        self.assertNotIn(support.PROFILE, state["attested"])
        self.assertEqual(state["authorization"]["authorized_stages"], list(support.STAGES))
        self.assertEqual(state["output"], {"product_type": "LITE", "depth_preset": None})

    def test_resumed_lite_run_reads_the_lite_profile_from_the_start(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.existing_run(
            project, ijos_version=support.CURRENT_VERSION, product_type="LITE"
        )

        result = box.resume(project)

        self.assert_status(result, PENDING)
        self.assertEqual(
            box.pending_files(workspace),
            [support.GOVERNING, support.PROCESS, support.DISCOVERY, support.LITE_PROFILE],
        )
        self.assertNotIn(PRODUCT_PLACEHOLDER, result.out)
        self.assertEqual(box.state(workspace)["output"]["product_type"], "LITE")
        self.assert_status(box.attest(workspace), AUTHORIZED)

    def test_article_and_dossier_runs_never_read_the_lite_profile(self) -> None:
        box = self.box
        article = box.authorize(box.project("Subject A"), product="ARTICLE")
        dossier = box.authorize(box.project("Company One"), product="DOSSIER", depth="COMPACT")

        for workspace, effective in (
            (article, support.ARTICLE_SET),
            (dossier, support.DOSSIER_SET),
        ):
            with self.subTest(workspace=workspace.parent.name):
                for stage in support.STAGES[1:]:
                    result = box.gate(workspace, stage)
                    self.assertNotIn(support.LITE_PROFILE, box.pending_files(workspace), stage)
                    if result.status == PENDING:
                        box.attest_until_authorized(workspace)

                self.assertNotIn(support.LITE_PROFILE, box.state(workspace)["attested"])
                self.assertEqual(box.record(workspace)["methodology"]["effective"], list(effective))


class CorpusInvocationTests(SyntheticCase):
    """Row 25: a CORPUS run requires its own profile and no other profile."""

    def test_corpus_requires_its_profile_to_be_read_before_authorization(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        box.warmup(project)

        first = box.attest(workspace, "--product", "CORPUS")

        self.assert_status(first, PENDING)
        self.assertNotIn(AUTHORIZED, first.out)
        self.assertEqual(box.pending_files(workspace), [support.CORPUS_PROFILE])
        state = box.state(workspace)
        self.assertEqual(state["authorization"]["authorized_stages"], [])
        self.assertEqual(state["output"], {"product_type": "CORPUS", "depth_preset": None})
        self.assert_blocked(box.gate(workspace, "RESEARCH"))

        second = box.attest(workspace)

        self.assert_status(second, AUTHORIZED)
        state = box.state(workspace)
        self.assertIn(support.CORPUS_PROFILE, state["attested"])
        self.assertNotIn(support.PROFILE, state["attested"])
        self.assertNotIn(support.LITE_PROFILE, state["attested"])
        record = box.record(workspace)
        self.assertEqual(record["output"], {"product_type": "CORPUS", "depth_preset": None})
        self.assertEqual(record["methodology"]["effective"], list(support.CORPUS_SET))
        self.assertEqual(record["methodology"]["fingerprint"], box.fingerprint(support.CORPUS_SET))
        self.assertIn("CORPUS", second.out)

    def test_depth_with_corpus_is_a_usage_error(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        box.warmup(project)
        before = box.state_path(workspace).read_bytes()
        for depth in ("COMPACT", "COMPREHENSIVE"):
            with self.subTest(depth=depth):
                result = box.attest(workspace, "--product", "CORPUS", "--depth", depth)

                self.assert_usage_error(result)
                self.assertEqual(box.state_path(workspace).read_bytes(), before)

    def test_resumed_corpus_run_reads_its_profile_from_the_start(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.existing_run(
            project, ijos_version=support.CURRENT_VERSION, product_type="CORPUS"
        )

        result = box.resume(project)

        self.assert_status(result, PENDING)
        self.assertEqual(
            box.pending_files(workspace),
            [support.GOVERNING, support.PROCESS, support.DISCOVERY, support.CORPUS_PROFILE],
        )
        self.assertEqual(box.state(workspace)["output"]["product_type"], "CORPUS")
        self.assert_status(box.attest(workspace), AUTHORIZED)

    def test_other_products_never_read_the_corpus_profile(self) -> None:
        box = self.box
        runs: dict[str, tuple[str, str | None, tuple[str, ...]]] = {
            "ARTICLE": ("Subject A", None, support.ARTICLE_SET),
            "DOSSIER": ("Company One", "COMPACT", support.DOSSIER_SET),
            "LITE": ("Company Two", None, support.LITE_SET),
        }
        for product, (name, depth, effective) in runs.items():
            with self.subTest(product=product):
                workspace = box.authorize(box.project(name), product=product, depth=depth)
                for stage in support.STAGES[1:]:
                    result = box.gate(workspace, stage)
                    self.assertNotIn(support.CORPUS_PROFILE, box.pending_files(workspace), stage)
                    if result.status == PENDING:
                        box.attest_until_authorized(workspace)

                self.assertNotIn(support.CORPUS_PROFILE, box.state(workspace)["attested"])
                self.assertEqual(box.record(workspace)["methodology"]["effective"], list(effective))


class SessionToolsTests(SyntheticCase):
    """Row 26: no product changes the tools of the session, CORPUS included."""

    def test_the_skill_registers_no_hook_and_names_no_tool_restriction(self) -> None:
        text = (self.box.agent / "skill" / "SKILL.md").read_text(encoding="utf-8")
        frontmatter = text[: text.index("\n---\n", 4)]

        self.assertNotIn("hooks:", frontmatter)
        self.assertNotIn("allowed-tools", frontmatter)
        self.assertIn("not a closed execution environment", " ".join(text.split()))

    def test_the_controller_has_no_command_that_decides_on_tool_calls(self) -> None:
        result = self.box.run("guard")

        self.assertEqual(result.code, support.EXIT_USAGE)
        self.assertNotIn("permissionDecision", result.out)

    def test_a_corpus_run_is_authorized_in_the_same_words_as_any_other(self) -> None:
        box = self.box
        actions: dict[str, str] = {}
        for product in ("ARTICLE", "CORPUS"):
            project = box.project(f"Company {product}")
            workspace = box.workspace(project)
            box.warmup(project)
            result = box.attest_until_authorized(workspace, "--product", product)
            self.assert_status(result, AUTHORIZED)
            action = result.out[result.out.index("NEXT ACTION") :]
            actions[product] = action.replace(str(project), "PROJECT")
            event = box.state(workspace)["history"][-1]
            self.assertEqual(set(event["detail"]), {"purpose", "stage"}, product)

        self.assertEqual(actions["CORPUS"], actions["ARTICLE"])


class RetiredProductTests(SyntheticCase):
    """A run of the first local 0.6.0 build is named as such and never translated."""

    def test_a_retired_product_is_refused_with_its_own_message(self) -> None:
        box = self.box
        project = box.project()
        box.existing_run(project, ijos_version=support.CURRENT_VERSION, product_type="DATA_DRIVEN")

        result = box.warmup(project, mode="resume", workspace=None)

        self.assertEqual(result.status, support.BLOCKED)
        self.assertIn("P6", result.failed_checks())
        self.assertIn("DATA_DRIVEN is a retired product type", result.out)
        self.assertIn("the run is not migrated", " ".join(result.out.split()))

    def test_a_retired_product_cannot_be_declared(self) -> None:
        box = self.box
        project = box.project()
        box.warmup(project)

        result = box.attest(box.workspace(project), "--product", "DATA_DRIVEN")

        self.assertEqual(result.code, support.EXIT_USAGE)
        self.assertIn("retired", result.out)


class WarmupReportTests(SyntheticCase):
    """Row 9: the record and the report are complete and carry no subject material."""

    def test_record_holds_every_field_of_the_evidence_specification(self) -> None:
        box = self.box
        project = box.project()
        inputs = project / "Inputs"
        inputs.mkdir()
        (inputs / "statement.txt").write_text("synthetic\n", encoding="utf-8")

        workspace = box.authorize(project, session=support.SESSION)
        box.pass_gate(workspace, "RESEARCH", "--session", support.SESSION)
        state = box.state(workspace)
        record = box.record(workspace)

        self.assertLessEqual(RECORD_KEYS, set(record))
        self.assertRegex(record["warmup_id"], support.WARMUP_ID_PATTERN)
        self.assertEqual(record["warmup_id"], state["authorization"]["warmup_id"])
        self.assertRegex(record["timestamp"], support.TIMESTAMP_PATTERN)
        self.assertEqual(record["mode"], "new")
        self.assertEqual(record["session"], support.SESSION)
        self.assertEqual(record["agent"], {"name": "ijos-agent", "version": "2.1.0"})
        self.assertEqual(
            record["repository"],
            {
                "root": str(box.repo),
                "id": "ijos",
                "environment": "cross-platform",
                "head": box.head,
                "root_commit": box.legacy_commit,
                "registered": True,
                "release": f"v{support.CURRENT_VERSION}",
            },
        )
        version = record["ijos_version"]
        self.assertEqual(version["declared"], support.CURRENT_VERSION)
        self.assertIs(version["supported"], True)
        self.assertEqual(
            version["sources"],
            {
                support.GOVERNING: support.CURRENT_VERSION,
                support.PROCESS: support.CURRENT_VERSION,
                support.CHANGELOG: support.CURRENT_VERSION,
                support.RUN_STATE_TEMPLATE: support.CURRENT_VERSION,
                support.PROTOCOL: support.CURRENT_VERSION,
            },
        )
        methodology = record["methodology"]
        self.assertEqual(methodology["source"], "worktree")
        self.assertEqual(methodology["commit"], box.head)
        self.assertRegex(methodology["fingerprint"], support.SHA256_PATTERN)
        self.assertEqual(methodology["effective"], list(support.ARTICLE_SET))
        for path in (support.GOVERNING, *support.WIDEST_SET):
            meta = methodology["files"][path]
            target = box.path(path)
            self.assertEqual(meta["sha256"], support.file_sha256(target), path)
            self.assertEqual(meta["bytes"], target.stat().st_size, path)
            self.assertEqual(meta["lines"], len(support.read_lines(target)), path)
        for skill in support.SKILLS:
            entry = record["skills"][skill.key]
            self.assertEqual(entry["number"], skill.number)
            self.assertEqual(entry["path"], skill.path)
            self.assertEqual(entry["sha256"], support.file_sha256(box.path(skill.path)))
            self.assertIs(entry["verified"], True)
        dependencies = {entry["path"]: entry for entry in record["dependencies"]}
        manifest = box.manifest()["dependencies"]
        for path in (*manifest["templates"], *manifest["knowledge"]):
            self.assertEqual(dependencies[path], {"path": path, "mandatory": True, "present": True})
        self.assertEqual(
            record["conformance"],
            {"ran": True, "exit_code": 0, "summary": support.CONFORMANCE_SUMMARY},
        )
        self.assertEqual(record["project"]["path"], str(project))
        self.assertEqual(record["project"]["workspace"], str(workspace))
        self.assertEqual(
            record["project"]["run_state"], {"present": False, "ijos_version": None, "stage": None}
        )
        self.assertEqual(record["project"]["source_folders"], [])
        self.assertEqual(record["output"], {"product_type": "ARTICLE", "depth_preset": None})
        self.assertEqual(record["stage"], "DISCOVERY")
        self.assertEqual([check["id"] for check in record["checks"]], CHECK_IDS)
        for check in record["checks"]:
            self.assertEqual(set(check), {"id", "title", "mandatory", "status", "detail"})
            self.assertIn(check["status"], {"PASS", "FAIL", "WARN", "SKIP"})
            self.assertTrue(check["title"])
        self.assertEqual(record["result"], support.VERIFIED)
        self.assertEqual(record["failed"], [])

    def test_mandatory_flags_of_the_checks_follow_the_specification(self) -> None:
        box = self.box
        conditional = ("R6", "V3", "D3", "D4", "P5", "P6")
        always = [check for check in CHECK_IDS if check not in conditional]
        for index, (product, profile_mandatory) in enumerate(
            (("ARTICLE", False), ("DOSSIER", True), ("UNCERTAIN", True)), start=1
        ):
            with self.subTest(product=product):
                workspace = box.authorize(box.project(f"Subject {index}"), product=product)

                flags = {
                    check["id"]: check["mandatory"] for check in box.record(workspace)["checks"]
                }

                self.assertEqual(
                    {check: flags[check] for check in always}, dict.fromkeys(always, True)
                )
                self.assertIs(flags["V3"], True, "a run that reads the working tree needs V3")
                self.assertIs(flags["D4"], True, "a run that reads the working tree needs D4")
                self.assertIs(flags["D3"], profile_mandatory)
                self.assertIs(flags["R6"], False, "a broken history link stops older runs only")

    def test_snapshot_bound_run_keeps_repository_governing_and_project_checks_mandatory(
        self,
    ) -> None:
        box = self.box
        project = box.project()
        workspace = box.existing_run(project)

        self.assert_status(box.resume(project), PENDING)

        checks = {check["id"]: check for check in box.record(workspace)["checks"]}
        for check in ("R1", "R2", "R3", "R4", "R5", "G1", "P1", "P2", "P3", "P4", "P6", "B1"):
            self.assertIs(checks[check]["mandatory"], True, check)
            self.assertEqual(checks[check]["status"], "PASS", check)
        for check in ("V1", "V2", "S0", "S1", "S2", "S3", "S4", "D1", "D2", "D3"):
            self.assertIs(checks[check]["mandatory"], False, check)
        for check in ("V3", "D4"):
            self.assertEqual(checks[check]["status"], "SKIP", check)

    def test_report_shows_status_version_revision_fingerprint_skills_project_and_checks(
        self,
    ) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        box.warmup(project)

        result = box.attest(workspace, "--product", "ARTICLE")

        record = box.record(workspace)
        text = result.out
        self.assertEqual(result.lines[0], support.STATUS_PREFIX + AUTHORIZED)
        self.assertIn(record["warmup_id"], text)
        self.assertIn(record["timestamp"], text)
        self.assertIn(support.CURRENT_VERSION, text)
        self.assertIn(box.head[:7], text)
        self.assertIn(record["methodology"]["fingerprint"][:16], text)
        self.assertNotIn(record["methodology"]["fingerprint"], text, "only 16 hex are printed")
        self.assertIn(str(box.repo), text)
        self.assertIn(f"Identity: ijos; registered: yes; release v{support.CURRENT_VERSION}", text)
        self.assertIn("ijos-agent 2.1.0", text)
        self.assertIn(support.CONFORMANCE_SUMMARY, text)
        self.assertIn(str(project), text)
        self.assertIn(str(workspace), text)
        self.assertIn("ARTICLE", text)
        self.assertIn("DISCOVERY", text)
        for skill in support.SKILLS:
            self.assertIn(skill.path, text)
            self.assertIn(support.file_sha256(box.path(skill.path))[:12], text)
        totals = [line for line in result.lines if line.startswith("Checks:")]
        self.assertEqual(len(totals), 1)
        self.assertIn(str(len(CHECK_IDS)), totals[0])
        not_passed = {
            check["id"]: check["status"] for check in record["checks"] if check["status"] != "PASS"
        }
        self.assertEqual(result.check_statuses(), not_passed)

    def test_report_file_holds_the_same_content_in_markdown(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        box.warmup(project)
        pending_report = box.report(workspace)
        self.assertIn(PENDING, pending_report)

        box.attest(workspace, "--product", "ARTICLE")

        report = box.report(workspace)
        record = box.record(workspace)
        self.assertTrue(report.startswith("# "), "the report file is Markdown")
        self.assertIn(AUTHORIZED, report)
        self.assertNotIn(PENDING, report)
        for value in (
            record["warmup_id"],
            support.CURRENT_VERSION,
            box.head[:7],
            record["methodology"]["fingerprint"][:16],
            str(box.repo),
            str(project),
            str(workspace),
            support.CONFORMANCE_SUMMARY,
            *(skill.path for skill in support.SKILLS),
        ):
            self.assertIn(value, report)

    def test_source_file_names_and_bodies_never_reach_the_record_or_the_report(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        inputs = project / "Inputs"
        conventional = project / "Research Material"
        for folder in (inputs, conventional):
            folder.mkdir()
            (folder / f"{SUBJECT_MARKER} statement.txt").write_text(
                f"{SUBJECT_MARKER} appears in this body.\n", encoding="utf-8"
            )
        (project / f"{SUBJECT_MARKER}.md").write_text(f"{SUBJECT_MARKER}\n", encoding="utf-8")

        outputs = [
            box.warmup(project, "--source-folder", "Missing Folder"),
            box.warmup(project, "--source-folder", "Inputs", "--json"),
            box.warmup(project, "--source-folder", "Inputs", mode="resume", workspace=None),
            box.attest(workspace, "--product", "DOSSIER"),
            box.attest(workspace),
            box.gate(workspace, "SYNTHESIS"),
            box.attest(workspace, "--json"),
            box.status(workspace),
            box.status(workspace, "--json"),
        ]

        self.assertEqual(outputs[0].code, support.EXIT_BLOCKED)
        self.assertEqual(outputs[-2].code, support.EXIT_OK)
        written = [
            box.state_path(workspace).read_text(encoding="utf-8"),
            box.report(workspace),
            *(path.read_text(encoding="utf-8") for path in box.blocked_records()),
        ]
        self.assertEqual(len(box.blocked_records()), 1)
        for text in (*written, *(result.out for result in outputs), *(r.err for r in outputs)):
            self.assertNotIn(SUBJECT_MARKER, text)
        folders = box.record(workspace)["project"]["source_folders"]
        self.assertEqual({entry["entries"] for entry in folders}, {1})

    def test_controller_has_no_parameter_for_a_subject_or_an_instruction(self) -> None:
        box = self.box
        project = box.project()
        for option in ("--subject", "--instruction", "--request", "--topic"):
            with self.subTest(option=option):
                result = box.warmup(project, option, "Subject A")

                self.assert_usage_error(result)
        self.assertEqual(list(project.iterdir()), [], "nothing is written for a usage error")
        self.assertEqual(box.blocked_records(), [])

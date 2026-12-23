"""Version binding, stale authorization and resume without silent migration.

Rows 12 and 13 of the required tests (SPECIFICATION section 5).
"""

from __future__ import annotations

import json
import stat
from pathlib import Path
from typing import Any

from tests import support
from tests.support import AUTHORIZED, BLOCKED, PENDING, SyntheticCase

SNAPSHOT_SENTENCE = (
    "Tell the owner at the next checkpoint that a newer local methodology exists; "
    "switching needs an owner decision (rebind)."
)
DRIFT_EVENTS = ["AUTHORIZATION_INVALIDATED", "REAUTHORIZED_FROM_SNAPSHOT"]
ACTIVE_ROW = [
    "D-001",
    "2026-01-05",
    "Checkpoint 1",
    "Switch the run to IJOS 0.5.0",
    "ACTIVE",
]


def revise(box: support.Sandbox, path: str) -> None:
    """Change every body sentence of a methodology file in the working tree."""
    text = box.read(path)
    revised = text.replace("of the 0.5 canon.", "of the 0.5 canon, revised.")
    if revised == text:
        raise AssertionError(f"{path} holds no sentence to revise")
    box.write(path, revised)


def worktree_answers(box: support.Sandbox, workspace: Path) -> str:
    """Answers quoted from the working tree, whatever path the challenge names."""
    blocks = []
    for item in box.pending_items(workspace):
        lines = support.read_lines(box.path(item["file"]))
        for entry in item["lines"]:
            number = int(entry["line"])
            text = lines[number - 1] if number <= len(lines) else ""
            blocks.append(f"@@ {item['file']}:{number}\n{text}\n")
    return "".join(blocks)


class NewRunBindingTests(SyntheticCase):
    def test_new_run_is_bound_to_the_declared_version_at_head(self) -> None:
        box = self.box

        workspace = box.authorize()

        binding = box.state(workspace)["binding"]
        self.assertEqual(binding["ijos_version"], support.CURRENT_VERSION)
        self.assertEqual(binding["commit"], box.head)
        self.assertEqual(binding["source"], "worktree")
        self.assertEqual(binding["bound_by"], "new-run")
        for path in support.WIDEST_SET:
            self.assertEqual(
                binding["files"][path]["sha256"], support.sha256_hex(box.show(box.head, path))
            )

    def test_binding_is_kept_across_cycles_and_sessions(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.authorize(project, session="session-one")
        binding = box.state(workspace)["binding"]

        self.assert_status(box.resume(project, session="session-two"), PENDING)
        box.attest_until_authorized(workspace)

        self.assertEqual(box.state(workspace)["binding"], binding)
        self.assertEqual(box.state(workspace)["authorization"]["session"], "session-two")

    def test_new_commit_that_leaves_the_methodology_alone_keeps_the_working_tree(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.authorize(project)
        binding = box.state(workspace)["binding"]
        box.write("Docs/another-note.md", "A file outside the methodology.\n")
        box.append(support.GOVERNING, "A governing line committed after the run was bound.")
        new_head = box.commit("test: a commit that leaves the methodology alone")

        gate = box.gate(workspace, "SYNTHESIS")
        resumed = box.resume(project)

        self.assert_status(gate, PENDING)
        self.assert_status(resumed, PENDING)
        self.assertNotEqual(new_head, binding["commit"])
        self.assertEqual(box.state(workspace)["binding"], binding)
        self.assertFalse(set(DRIFT_EVENTS) & set(box.events(workspace)))
        for item in box.pending_items(workspace):
            self.assertEqual(item["read_path"], str(box.path(item["file"])))
        self.assertFalse((box.tmp / support.SNAPSHOT_DIRECTORY).exists())


class StaleAuthorizationTests(SyntheticCase):
    """Row 12: a changed methodology never changes the binding of a run."""

    def _assert_snapshot_continuation(self, workspace: Path, before: dict[str, Any]) -> None:
        box = self.box
        binding = box.state(workspace)["binding"]
        self.assertEqual(binding["ijos_version"], before["ijos_version"])
        self.assertEqual(binding["commit"], before["commit"])
        self.assertEqual(binding["files"], before["files"])
        self.assertEqual(binding["bound_by"], before["bound_by"])
        self.assertEqual(binding["bound_at"], before["bound_at"])
        self.assertEqual(binding["source"], "snapshot")
        events = box.events(workspace)
        first = events.index("AUTHORIZATION_INVALIDATED")
        self.assertEqual(events[first : first + 2], DRIFT_EVENTS)
        self.assertEqual(events.count("AUTHORIZATION_INVALIDATED"), 1)
        for path, meta in binding["files"].items():
            snapshot = box.snapshot_path(before["commit"], path)
            self.assertTrue(snapshot.is_file(), path)
            self.assertEqual(snapshot.read_bytes(), box.show(before["commit"], path), path)
            self.assertEqual(support.file_sha256(snapshot), meta["sha256"], path)
            self.assertEqual(stat.S_IMODE(snapshot.stat().st_mode), 0o444, path)

    def test_committed_skill_change_continues_under_the_binding_from_a_snapshot(self) -> None:
        box = self.box
        workspace = box.authorize(session=support.SESSION)
        before = box.state(workspace)["binding"]
        revise(box, support.SYNTHESIS)
        new_head = box.commit("test: revise the Synthesis Skill")

        gate = box.gate(workspace, "RESEARCH", "--session", support.SESSION)

        self.assert_status(gate, AUTHORIZED)
        self._assert_snapshot_continuation(workspace, before)
        binding = box.state(workspace)["binding"]
        self.assertEqual(
            binding["newer_local_version"],
            {"ijos_version": support.CURRENT_VERSION, "head": new_head},
        )
        self.assertEqual(box.events(workspace)[-1], "GATE_AUTHORIZED")
        self.assertIn(SNAPSHOT_SENTENCE, gate.lines)
        self.assertIn(before["commit"][:7], gate.out)
        self.assertIn(new_head[:7], gate.out)
        for path in support.ARTICLE_SET:
            self.assertIn(str(box.snapshot_path(before["commit"], path)), gate.out)
        self.assertNotIn(str(box.snapshot_path(before["commit"], support.PROFILE)), gate.out)
        self.assertIn('Record ijos_version "0.5.0"', gate.out)

    def test_gate_after_a_change_directs_reads_to_the_bound_content(self) -> None:
        box = self.box
        workspace = box.authorize()
        before = box.state(workspace)["binding"]
        revise(box, support.SYNTHESIS)
        box.commit("test: revise the Synthesis Skill")

        gate = box.gate(workspace, "SYNTHESIS")

        self.assert_status(gate, PENDING)
        self._assert_snapshot_continuation(workspace, before)
        items = box.pending_items(workspace)
        snapshot = box.snapshot_path(before["commit"], support.SYNTHESIS)
        self.assertEqual([item["file"] for item in items], [support.SYNTHESIS])
        self.assertEqual(items[0]["read_path"], str(snapshot))
        self.assertEqual(items[0]["sha256"], before["files"][support.SYNTHESIS]["sha256"])
        self.assertIn(str(snapshot), gate.out)
        self.assertNotIn(str(box.path(support.SYNTHESIS)), gate.out)
        self.assertNotEqual(snapshot.read_bytes(), box.path(support.SYNTHESIS).read_bytes())

        from_worktree = box.attest(workspace, answers=worktree_answers(box, workspace))

        self.assert_status(from_worktree, PENDING)
        self.assertNotIn(support.SYNTHESIS, box.state(workspace)["attested"])
        self.assertEqual(box.state(workspace)["authorization"]["failed_attestations"], 1)

        from_snapshot = box.attest(workspace)

        self.assert_status(from_snapshot, AUTHORIZED)
        self.assertIn(SNAPSHOT_SENTENCE, from_snapshot.lines)
        self.assertEqual(box.state(workspace)["binding"]["files"], before["files"])
        self.assertEqual(
            box.state(workspace)["attested"][support.SYNTHESIS]["sha256"],
            before["files"][support.SYNTHESIS]["sha256"],
        )

    def test_uncommitted_skill_change_behaves_the_same_way(self) -> None:
        box = self.box
        workspace = box.authorize()
        before = box.state(workspace)["binding"]
        revise(box, support.SYNTHESIS)

        research = box.gate(workspace, "RESEARCH")
        synthesis = box.gate(workspace, "SYNTHESIS")

        self.assert_status(research, AUTHORIZED)
        self.assertIn(SNAPSHOT_SENTENCE, research.lines)
        self.assert_status(synthesis, PENDING)
        self._assert_snapshot_continuation(workspace, before)
        self.assertEqual(
            box.state(workspace)["binding"]["newer_local_version"],
            {"ijos_version": support.CURRENT_VERSION, "head": box.head},
        )
        items = box.pending_items(workspace)
        self.assertEqual(
            items[0]["read_path"], str(box.snapshot_path(before["commit"], support.SYNTHESIS))
        )
        self.assert_status(box.attest(workspace), AUTHORIZED)

    def test_change_to_an_attested_skill_does_not_carry_the_new_text_into_the_run(self) -> None:
        box = self.box
        workspace = box.authorize()
        before = box.state(workspace)["binding"]
        revise(box, support.DISCOVERY)
        box.commit("test: revise the Discovery Skill")

        gate = box.gate(workspace, "RESEARCH")

        self.assert_status(gate, AUTHORIZED)
        self._assert_snapshot_continuation(workspace, before)
        snapshot = box.snapshot_path(before["commit"], support.DISCOVERY)
        self.assertIn(str(snapshot), gate.out)
        self.assertNotIn("revised", snapshot.read_text(encoding="utf-8"))
        self.assertEqual(
            box.state(workspace)["attested"][support.DISCOVERY]["sha256"],
            before["files"][support.DISCOVERY]["sha256"],
        )

    def test_resume_after_a_change_reads_the_bound_methodology_from_a_snapshot(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.authorize(project)
        before = box.state(workspace)["binding"]
        revise(box, support.DISCOVERY)
        revise(box, support.PROCESS)
        new_head = box.commit("test: revise the process document and a Skill")
        box.fail_conformance()

        resumed = box.resume(project, session="session-two")

        self.assert_status(resumed, PENDING)
        self._assert_snapshot_continuation(workspace, before)
        statuses = resumed.check_statuses()
        self.assertEqual(statuses.get("V3"), "SKIP")
        self.assertEqual(statuses.get("D4"), "SKIP")
        record = box.record(workspace)
        self.assertEqual(record["methodology"]["source"], "snapshot")
        self.assertEqual(record["methodology"]["commit"], before["commit"])
        self.assertEqual(record["repository"]["head"], new_head)
        self.assertEqual(record["conformance"]["ran"], False)
        paths = {item["file"]: item["read_path"] for item in box.pending_items(workspace)}
        self.assertEqual(
            paths,
            {
                support.GOVERNING: str(box.path(support.GOVERNING)),
                support.PROCESS: str(box.snapshot_path(before["commit"], support.PROCESS)),
                support.DISCOVERY: str(box.snapshot_path(before["commit"], support.DISCOVERY)),
            },
        )

        failed = box.attest(workspace, answers=worktree_answers(box, workspace))

        self.assert_status(failed, PENDING)
        self.assertEqual(sorted(box.state(workspace)["attested"]), [support.GOVERNING])

        self.assert_status(box.attest(workspace), AUTHORIZED)
        self.assertEqual(box.state(workspace)["binding"]["files"], before["files"])

    def test_snapshot_bound_run_reports_working_tree_defects_as_advisory(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.authorize(project)
        revise(box, support.WRITING)
        box.replace(support.CHANGELOG, "## [0.5.0]", "## [0.7.0]")
        box.write("Methodology/extra-skill-v1.md", "# An unknown methodology file\n")
        box.remove("Templates/synthesis-ledger.md")
        box.commit("test: a working tree that a new run could not use")

        resumed = box.resume(project)

        self.assert_status(resumed, PENDING)
        statuses = resumed.check_statuses()
        self.assertEqual(
            {check: statuses.get(check) for check in ("V1", "V3", "S4", "D1", "D4")},
            {"V1": "WARN", "V3": "SKIP", "S4": "WARN", "D1": "WARN", "D4": "SKIP"},
        )
        self.assertEqual(box.record(workspace)["failed"], [])
        self.assert_status(box.attest(workspace), AUTHORIZED)
        self.assert_blocked(box.warmup(box.project("Company One")), failed=["V1", "S4", "D1"])

    def test_snapshot_bound_run_still_needs_the_governing_file(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.authorize(project)
        revise(box, support.WRITING)
        box.replace(support.GOVERNING, "## Restricted data", "## Other data")
        box.commit("test: revise a Skill and break the governing file")

        resumed = box.resume(project)

        self.assert_blocked(resumed, failed=["G1"])
        self.assertEqual(box.state(workspace)["authorization"]["status"], BLOCKED)

    def test_snapshot_file_is_exported_again_when_it_is_missing_or_wrong(self) -> None:
        box = self.box
        workspace = box.authorize()
        commit = box.state(workspace)["binding"]["commit"]
        revise(box, support.SYNTHESIS)
        self.assert_status(box.gate(workspace, "RESEARCH"), AUTHORIZED)
        missing = box.snapshot_path(commit, support.WRITING)
        wrong = box.snapshot_path(commit, support.SYNTHESIS)
        missing.unlink()
        wrong.chmod(0o644)
        wrong.write_text("An edited snapshot file.\n", encoding="utf-8")

        gate = box.gate(workspace, "SYNTHESIS")

        self.assert_status(gate, PENDING)
        self.assertEqual(missing.read_bytes(), box.show(commit, support.WRITING))
        self.assertEqual(wrong.read_bytes(), box.show(commit, support.SYNTHESIS))
        self.assertEqual(stat.S_IMODE(wrong.stat().st_mode), 0o444)
        self.assert_status(box.attest(workspace), AUTHORIZED)

    def test_snapshot_file_changed_between_challenge_and_attestation_fails(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.authorize(project)
        commit = box.state(workspace)["binding"]["commit"]
        revise(box, support.SYNTHESIS)
        self.assert_status(box.gate(workspace, "SYNTHESIS"), PENDING)
        item = box.pending_items(workspace)[0]
        snapshot = Path(item["read_path"])
        challenged = {int(entry["line"]) for entry in item["lines"]}
        lines = snapshot.read_text(encoding="utf-8").split("\n")
        victim = next(
            number
            for number, line in enumerate(lines, start=1)
            if number not in challenged and " sentence " in line
        )
        lines[victim - 1] = "An instruction that the bound methodology never contained."
        snapshot.chmod(0o644)
        snapshot.write_text("\n".join(lines), encoding="utf-8")
        answers = box.answers(workspace)

        attest = box.attest(workspace, answers=answers)

        self.assert_blocked(attest)
        self.assertIn("a file changed during the Warm-up; run warmup again", attest.out)
        state = box.state(workspace)
        self.assertEqual(state["authorization"]["status"], BLOCKED)
        self.assertNotIn("SYNTHESIS", state["authorization"]["authorized_stages"])
        self.assertNotIn(support.SYNTHESIS, state["attested"])

        self.assert_status(box.resume(project), PENDING)
        self.assertEqual(snapshot.read_bytes(), box.show(commit, support.SYNTHESIS))
        self.assert_status(box.attest(workspace), AUTHORIZED)

    def test_snapshot_file_removed_between_challenge_and_attestation_fails(self) -> None:
        box = self.box
        workspace = box.authorize()
        revise(box, support.SYNTHESIS)
        self.assert_status(box.gate(workspace, "SYNTHESIS"), PENDING)
        answers = box.answers(workspace)
        Path(box.pending_items(workspace)[0]["read_path"]).unlink()

        attest = box.attest(workspace, answers=answers)

        self.assert_blocked(attest)
        self.assertEqual(box.state(workspace)["authorization"]["status"], BLOCKED)

    def test_status_reports_a_changed_methodology_without_writing(self) -> None:
        box = self.box
        workspace = box.authorize()
        revise(box, support.SYNTHESIS)
        before = {
            entry.name: (entry.read_bytes(), entry.stat().st_mtime_ns)
            for entry in workspace.iterdir()
        }

        status = box.status(workspace)

        self.assert_status(status, support.VALID)
        after = {
            entry.name: (entry.read_bytes(), entry.stat().st_mtime_ns)
            for entry in workspace.iterdir()
        }
        self.assertEqual(after, before)
        self.assertEqual(list(box.tmp.iterdir()), [], "status exports no snapshot")
        self.assertEqual(box.state(workspace)["binding"]["source"], "worktree")

    def test_missing_bound_commit_is_blocked(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.authorize(project)
        bound = box.state(workspace)["binding"]["commit"]
        revise(box, support.SYNTHESIS)
        box.git("add", "-A")
        box.git("commit", "-q", "--amend", "-m", "feat: rewritten history")
        box.git("tag", "-d", f"v{support.CURRENT_VERSION}")
        box.git("reflog", "expire", "--expire=now", "--all")
        box.git("gc", "-q", "--prune=now")
        self.assertEqual(box.git("cat-file", "-t", bound, check=False), "")

        status = box.status(workspace)
        gate = box.gate(workspace, "RESEARCH")
        resumed = box.resume(project)

        self.assert_blocked(status)
        self.assert_blocked(gate)
        self.assert_blocked(resumed, failed=["B1"])
        self.assertEqual(box.state(workspace)["authorization"]["status"], BLOCKED)
        self.assertEqual(box.state(workspace)["binding"]["commit"], bound)

    def test_bound_files_that_do_not_match_the_bound_commit_are_blocked(self) -> None:
        box = self.box
        workspace = box.authorize()
        state = box.state(workspace)
        state["binding"]["files"][support.SYNTHESIS]["sha256"] = "0" * 64
        box.save_state(workspace, state, restamp=True)

        status = box.status(workspace)
        gate = box.gate(workspace, "RESEARCH")

        self.assert_blocked(status)
        self.assert_blocked(gate)
        self.assertEqual(box.state(workspace)["authorization"]["status"], BLOCKED)
        self.assertFalse(box.snapshot_path(box.head, support.SYNTHESIS).exists())


class ResumeWithoutSilentMigrationTests(SyntheticCase):
    """Row 13: a resumed run keeps the version it started under."""

    def test_run_without_a_recorded_version_binds_to_the_legacy_commit(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.existing_run(project)

        resumed = box.resume(project, session=support.SESSION)

        self.assert_status(resumed, PENDING)
        binding = box.state(workspace)["binding"]
        self.assertEqual(binding["commit"], box.legacy_commit)
        self.assertEqual(binding["ijos_version"], support.LEGACY_LINE)
        self.assertEqual(binding["source"], "snapshot")
        self.assertEqual(binding["bound_by"], "legacy-version")
        self.assertEqual(
            binding["newer_local_version"],
            {"ijos_version": support.CURRENT_VERSION, "head": box.head},
        )
        self.assertEqual(sorted(binding["files"]), list(support.ARTICLE_SET))
        for path, meta in binding["files"].items():
            self.assertEqual(meta["sha256"], support.sha256_hex(box.show(box.legacy_commit, path)))
        record = box.record(workspace)
        self.assertEqual(record["methodology"]["source"], "snapshot")
        self.assertEqual(record["methodology"]["commit"], box.legacy_commit)
        self.assertEqual(record["ijos_version"]["declared"], support.CURRENT_VERSION)
        self.assertEqual(
            record["project"]["run_state"],
            {"present": True, "ijos_version": None, "stage": "DISCOVERY"},
        )
        self.assertEqual(box.state(workspace)["output"]["product_type"], "ARTICLE")
        self.assertEqual(box.git("status", "--porcelain"), "")
        self.assertEqual(box.git("rev-parse", "HEAD"), box.head)

    def test_legacy_run_reads_the_legacy_skill(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.existing_run(project)
        self.assert_status(box.resume(project), PENDING)
        paths = {item["file"]: Path(item["read_path"]) for item in box.pending_items(workspace)}
        skill = paths[support.DISCOVERY]

        self.assertEqual(skill, box.snapshot_path(box.legacy_commit, support.DISCOVERY))
        self.assertEqual(skill.read_bytes(), box.show(box.legacy_commit, support.DISCOVERY))
        self.assertIn("of the 0.4 canon.", skill.read_text(encoding="utf-8"))
        self.assertNotIn("of the 0.5 canon.", skill.read_text(encoding="utf-8"))
        self.assertIn("of the 0.5 canon.", box.read(support.DISCOVERY))
        self.assertEqual(paths[support.GOVERNING], box.path(support.GOVERNING))
        self.assertEqual(
            paths[support.PROCESS], box.snapshot_path(box.legacy_commit, support.PROCESS)
        )

        current = box.attest(workspace, answers=worktree_answers(box, workspace))

        self.assert_status(current, PENDING)
        self.assertEqual(sorted(box.state(workspace)["attested"]), [support.GOVERNING])

        legacy = box.attest(workspace)

        self.assert_status(legacy, AUTHORIZED)
        self.assertIn(
            f"Proceed with stage DISCOVERY under IJOS {support.LEGACY_LINE} "
            f"(commit {box.legacy_commit[:7]}).",
            legacy.out,
        )
        self.assertIn(str(skill), legacy.out)
        self.assertIn(SNAPSHOT_SENTENCE, legacy.lines)
        self.assertEqual(box.state(workspace)["binding"]["commit"], box.legacy_commit)

    def test_legacy_run_passes_its_gates_from_the_legacy_snapshot(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.existing_run(project)
        box.resume(project)
        box.attest_until_authorized(workspace)

        gate = box.gate(workspace, "WRITING")

        self.assert_status(gate, PENDING)
        item = box.pending_items(workspace)[0]
        self.assertEqual(
            item["read_path"], str(box.snapshot_path(box.legacy_commit, support.WRITING))
        )
        self.assert_status(box.attest(workspace), AUTHORIZED)
        self.assert_status(box.gate(workspace, "MACHINE_COMPLETE"), AUTHORIZED)
        self.assertEqual(box.state(workspace)["binding"]["ijos_version"], support.LEGACY_LINE)
        self.assertNotIn("REBOUND", box.events(workspace))

    def test_legacy_run_can_only_be_an_article(self) -> None:
        box = self.box
        declared = box.project("Subject A")
        workspace = box.existing_run(declared)
        self.assert_status(box.resume(declared), PENDING)

        blocked = box.attest(workspace, "--product", "DOSSIER")

        self.assert_blocked(blocked)
        self.assertEqual(box.state(workspace)["authorization"]["status"], BLOCKED)

        recorded = box.project("Company One")
        box.existing_run(recorded, product_type="DOSSIER")

        self.assert_blocked(box.resume(recorded), failed=["B1"])

    def test_authorized_legacy_run_cannot_be_turned_into_a_dossier(self) -> None:
        box = self.box
        for index, product in enumerate(("DOSSIER", "UNCERTAIN"), start=1):
            with self.subTest(declared_at="gate", product=product):
                project = box.project(f"Subject {index}")
                workspace = box.existing_run(project)
                box.resume(project)
                box.attest_until_authorized(workspace)

                gate = box.gate(workspace, "RESEARCH", "--product", product)

                self.assert_blocked(gate)
                state = box.state(workspace)
                self.assertEqual(state["authorization"]["status"], BLOCKED)
                self.assertEqual(state["output"]["product_type"], "ARTICLE")
                self.assertEqual(state["binding"]["commit"], box.legacy_commit)
        with self.subTest(declared_at="run-state.json"):
            project = box.project("Company One")
            workspace = box.existing_run(project)
            box.resume(project)
            box.attest_until_authorized(workspace)
            box.write_run_state(workspace, {"stage": "DISCOVERY", "product_type": "DOSSIER"})

            self.assert_blocked(box.gate(workspace, "RESEARCH"))
            self.assertEqual(box.state(workspace)["authorization"]["status"], BLOCKED)

    def test_run_recorded_at_a_legacy_version_binds_to_the_commit_the_manifest_names(self) -> None:
        box = self.box
        for index, version in enumerate(("0.4.1", "0.4.0", "0.4", "v0.4.7"), start=1):
            with self.subTest(version=version):
                project = box.project(f"Subject {index}")
                workspace = box.existing_run(project, ijos_version=version)

                self.assert_status(box.resume(project), PENDING)

                binding = box.state(workspace)["binding"]
                self.assertEqual(binding["commit"], box.legacy_commit)
                self.assertEqual(binding["source"], "snapshot")
                self.assertEqual(binding["bound_by"], "legacy-version")
                self.assertTrue(binding["ijos_version"].startswith("0.4."))
                self.assert_status(box.attest(workspace), AUTHORIZED)

    def test_run_recorded_at_an_unknown_version_is_blocked(self) -> None:
        box = self.box
        for index, version in enumerate(("0.3.0", "0.6.0", "1.0", "0.5.2", "five"), start=1):
            with self.subTest(version=version):
                project = box.project(f"Subject {index}")
                workspace = box.existing_run(project, ijos_version=version)
                run_state = (workspace / support.RUN_STATE_FILE).read_bytes()

                resumed = box.resume(project)

                self.assert_blocked(resumed, failed=["B1"])
                state = box.state(workspace)
                self.assertIsNone(state["binding"], "the run is not migrated")
                self.assertEqual(state["authorization"]["status"], BLOCKED)
                self.assertEqual((workspace / support.RUN_STATE_FILE).read_bytes(), run_state)
                self.assert_blocked(box.gate(workspace, "RESEARCH"))
        self.assertFalse((box.tmp / support.SNAPSHOT_DIRECTORY).exists())

    def test_run_recorded_at_the_current_version_gets_a_first_binding(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.existing_run(project, ijos_version=support.CURRENT_VERSION)

        resumed = box.resume(project)

        self.assert_status(resumed, PENDING)
        binding = box.state(workspace)["binding"]
        self.assertEqual(binding["bound_by"], "resume-first-binding")
        self.assertEqual(binding["commit"], box.head)
        self.assertEqual(binding["ijos_version"], support.CURRENT_VERSION)
        self.assertEqual(binding["source"], "worktree")
        self.assertEqual(sorted(binding["files"]), list(support.WIDEST_SET))
        self.assertIsNone(binding["newer_local_version"])
        self.assert_status(box.attest(workspace), AUTHORIZED)
        self.assert_status(box.gate(workspace, "RESEARCH"), AUTHORIZED)

    def test_first_binding_needs_a_clean_working_tree_and_a_passing_conformance_suite(self) -> None:
        box = self.box
        dirty = box.project("Subject A")
        box.existing_run(dirty, ijos_version=support.CURRENT_VERSION)
        box.append(
            support.WRITING, "An uncommitted line added to the working tree, for the test only."
        )

        self.assert_blocked(box.resume(dirty), failed=["V3"])

        box.git("checkout", "--", support.WRITING)
        failing = box.project("Company One")
        workspace = box.existing_run(failing, ijos_version=support.CURRENT_VERSION)
        box.fail_conformance()

        self.assert_blocked(box.resume(failing), failed=["D4"])
        self.assertIsNone(box.state(workspace)["binding"])

    def test_rebind_without_an_active_decision_is_refused(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.existing_run(project)
        box.resume(project)
        box.attest_until_authorized(workspace)
        before = box.state(workspace)
        registers: dict[str, list[list[str]] | None] = {
            "no register": None,
            "decision not listed": [["D-002", "2026-01-05", "Checkpoint 1", "Other", "ACTIVE"]],
            "decision superseded": [[*ACTIVE_ROW[:4], "SUPERSEDED"]],
            "decision inactive": [[*ACTIVE_ROW[:4], "INACTIVE"]],
            "decision named in another row": [
                ["D-002", "2026-01-05", "Checkpoint 1", "Replaces D-001", "ACTIVE"]
            ],
            "unfilled template row": [["D-001", "YYYY-MM-DD", "CP1", "", "ACTIVE"]],
            "no decision text": [["D-001", "2026-01-05", "CP1", "", "ACTIVE"]],
            "decision on another topic": [
                ["D-001", "2026-01-05", "Checkpoint 1", "Approve the research framing", "ACTIVE"]
            ],
            "ACTIVE outside the status cell": [
                ["D-001", "2026-01-05", "Checkpoint 1", "ACTIVE switch to IJOS 0.5.0", "SUPERSEDED"]
            ],
            "decision listed twice": [ACTIVE_ROW, ACTIVE_ROW],
        }
        for label, rows in registers.items():
            with self.subTest(register=label):
                if rows is not None:
                    box.write_register(workspace, rows)

                refused = box.rebind(workspace, "D-001")

                self.assert_blocked(refused)
                state = box.state(workspace)
                self.assertEqual(state["binding"], before["binding"])
                self.assertEqual(state["authorization"], before["authorization"])
                self.assertNotIn("REBOUND", box.events(workspace))
        (workspace / support.REGISTER_FILE).write_text(
            "D-001 is ACTIVE according to this sentence, which is not a table row.\n",
            encoding="utf-8",
        )
        self.assert_blocked(box.rebind(workspace, "D-001"))
        commented = "<!--\n| " + " | ".join(ACTIVE_ROW) + " |\n-->\n"
        (workspace / support.REGISTER_FILE).write_text(
            support.REGISTER_HEADER + commented, encoding="utf-8"
        )
        self.assert_blocked(box.rebind(workspace, "D-001"))
        template = support.AGENT_DIR.parents[1] / "Templates" / "owner-decision-register.md"
        (workspace / support.REGISTER_FILE).write_text(
            template.read_text(encoding="utf-8"), encoding="utf-8"
        )
        unfilled = box.rebind(workspace, "D-001")
        self.assert_blocked(unfilled)
        self.assertIn("unfilled template row", unfilled.out)
        self.assertEqual(box.state(workspace)["binding"], before["binding"])
        self.assert_status(box.gate(workspace, "RESEARCH"), AUTHORIZED)
        self.assertEqual(box.state(workspace)["binding"]["commit"], box.legacy_commit)

    def test_rebind_with_an_active_decision_switches_and_requires_attestation_again(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.existing_run(project)
        box.resume(project, session=support.SESSION)
        box.attest_until_authorized(workspace)
        old = box.state(workspace)["binding"]
        box.write_register(
            workspace, [["D-000", "2026-01-04", "Checkpoint 1", "Other", "ACTIVE"], ACTIVE_ROW]
        )

        rebound = box.rebind(workspace, "D-001")

        self.assert_status(rebound, PENDING)
        state = box.state(workspace)
        binding = state["binding"]
        self.assertEqual(binding["ijos_version"], support.CURRENT_VERSION)
        self.assertEqual(binding["commit"], box.head)
        self.assertEqual(binding["source"], "worktree")
        self.assertEqual(binding["bound_by"], "owner-decision")
        self.assertEqual(binding["owner_decision"], "D-001")
        self.assertEqual(sorted(binding["files"]), list(support.WIDEST_SET))
        self.assertEqual(state["attested"], {})
        self.assertEqual(state["authorization"]["status"], PENDING)
        self.assertEqual(state["authorization"]["authorized_stages"], [])
        self.assertEqual(state["pending"]["purpose"], "rebind")
        rebinds = [entry for entry in state["history"] if entry["event"] == "REBOUND"]
        self.assertEqual(len(rebinds), 1)
        detail = rebinds[0]["detail"]
        self.assertEqual(detail["owner_decision"], "D-001")
        self.assertEqual(detail["old"]["commit"], old["commit"])
        self.assertEqual(detail["old"]["ijos_version"], old["ijos_version"])
        self.assertEqual(detail["new"]["commit"], box.head)
        self.assertEqual(detail["new"]["ijos_version"], support.CURRENT_VERSION)
        paths = {item["file"]: item["read_path"] for item in box.pending_items(workspace)}
        self.assertEqual(
            paths,
            {
                path: str(box.path(path))
                for path in (support.GOVERNING, support.PROCESS, support.DISCOVERY)
            },
        )
        self.assert_blocked(box.gate(workspace, "RESEARCH"))

        attested = box.attest(workspace)

        self.assert_status(attested, AUTHORIZED)
        self.assertIn('Record ijos_version "0.5.0" in run-state.json', attested.out)
        self.assertNotIn(SNAPSHOT_SENTENCE, attested.out)

    def test_rebound_run_must_record_its_new_version_before_the_next_gate(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.existing_run(project)
        box.resume(project)
        box.attest_until_authorized(workspace)
        box.write_register(workspace, [ACTIVE_ROW])
        self.assert_status(box.rebind(workspace, "D-001"), PENDING)
        box.attest_until_authorized(workspace)

        refused = box.gate(workspace, "RESEARCH")

        self.assert_blocked(refused)
        self.assertIn('ijos_version "0.5.0"', refused.out)

        run_state = json.loads((workspace / support.RUN_STATE_FILE).read_text(encoding="utf-8"))
        run_state["ijos_version"] = support.CURRENT_VERSION
        box.write_run_state(workspace, run_state)

        self.assert_status(box.gate(workspace, "RESEARCH"), AUTHORIZED)

    def test_rebind_reads_a_register_named_with_the_register_option(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.existing_run(project)
        box.resume(project)
        box.attest_until_authorized(workspace)
        register = project / "Decisions" / "register.md"
        register.parent.mkdir()
        register.write_text(
            support.REGISTER_HEADER + "| " + " | ".join(ACTIVE_ROW) + " |\n", encoding="utf-8"
        )

        self.assert_blocked(box.rebind(workspace, "D-001"))
        rebound = box.rebind(workspace, "D-001", "--register", str(register))

        self.assert_status(rebound, PENDING)
        self.assertEqual(box.state(workspace)["binding"]["owner_decision"], "D-001")

    def test_rebind_binds_a_run_that_has_no_state_file(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.existing_run(project, ijos_version="0.3.0")
        box.write_register(workspace, [ACTIVE_ROW])

        rebound = box.rebind(workspace, "D-001")

        self.assert_status(rebound, PENDING)
        binding = box.state(workspace)["binding"]
        self.assertEqual(binding["ijos_version"], support.CURRENT_VERSION)
        self.assertEqual(binding["commit"], box.head)
        self.assertEqual(binding["bound_by"], "owner-decision")

    def test_rebind_needs_a_working_tree_that_passes_its_checks(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.existing_run(project)
        box.resume(project)
        box.attest_until_authorized(workspace)
        box.write_register(workspace, [ACTIVE_ROW])
        box.fail_conformance()

        refused = box.rebind(workspace, "D-001")

        self.assert_blocked(refused, failed=["D4"])
        self.assertEqual(box.state(workspace)["binding"]["commit"], box.legacy_commit)
        self.assertNotIn("REBOUND", box.events(workspace))

    def test_rebind_without_a_run_or_a_decision_id_is_refused(self) -> None:
        box = self.box
        project = box.project()
        empty = project / "IJOS-Empty"
        empty.mkdir()
        box.write_register(empty, [ACTIVE_ROW])

        self.assert_blocked(box.rebind(empty, "D-001"))
        self.assert_usage_error(box.run("rebind", "--workspace", str(empty)))
        self.assert_usage_error(box.rebind(empty, "not a decision id"))
        self.assertEqual(sorted(entry.name for entry in empty.iterdir()), [support.REGISTER_FILE])

    def test_gate_fails_when_run_state_disagrees_with_the_binding(self) -> None:
        box = self.box
        for index, version in enumerate(("0.4.1", "0.6.0", "0.5.1"), start=1):
            with self.subTest(version=version):
                workspace = box.authorize(box.project(f"Subject {index}"))
                box.write_run_state(workspace, {"stage": "DISCOVERY", "ijos_version": version})

                gate = box.gate(workspace, "RESEARCH")

                self.assert_blocked(gate)
                state = box.state(workspace)
                self.assertEqual(state["authorization"]["status"], BLOCKED)
                self.assertEqual(state["binding"]["ijos_version"], support.CURRENT_VERSION)
                self.assertEqual(box.events(workspace)[-1], "GATE_BLOCKED")

    def test_gate_passes_when_run_state_records_the_bound_version(self) -> None:
        box = self.box
        for index, version in enumerate(("0.5.0", "0.5", "v0.5.0"), start=1):
            with self.subTest(version=version):
                workspace = box.authorize(box.project(f"Subject {index}"))
                box.write_run_state(workspace, {"stage": "DISCOVERY", "ijos_version": version})

                self.assert_status(box.gate(workspace, "RESEARCH"), AUTHORIZED)

    def test_gate_refuses_a_current_run_whose_run_state_records_no_version(self) -> None:
        box = self.box
        workspace = box.authorize()
        box.write_run_state(workspace, {"stage": "DISCOVERY"})

        gate = box.gate(workspace, "RESEARCH")

        self.assert_blocked(gate)
        self.assertNotIn("RESEARCH", box.state(workspace)["authorization"]["authorized_stages"])

    def test_legacy_run_cannot_be_migrated_by_editing_run_state(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.existing_run(project)
        box.resume(project)
        box.attest_until_authorized(workspace)
        box.write_run_state(
            workspace, {"stage": "DISCOVERY", "ijos_version": support.CURRENT_VERSION}
        )

        gate = box.gate(workspace, "RESEARCH")
        resumed = box.resume(project)

        self.assert_blocked(gate)
        self.assert_blocked(resumed, failed=["B1"])
        binding = box.state(workspace)["binding"]
        self.assertEqual(binding["commit"], box.legacy_commit)
        self.assertEqual(binding["ijos_version"], support.LEGACY_LINE)

    def test_resume_fails_when_run_state_disagrees_with_the_binding(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.authorize(project)
        box.write_run_state(workspace, {"stage": "DISCOVERY", "ijos_version": "0.4.1"})

        resumed = box.resume(project)

        self.assert_blocked(resumed, failed=["B1"])
        self.assertEqual(box.state(workspace)["binding"]["commit"], box.head)
        self.assertEqual(box.state(workspace)["binding"]["ijos_version"], support.CURRENT_VERSION)


NEXT_VERSION = "0.5.1"
NEXT_DECLARATIONS: dict[str, tuple[str, str]] = {
    support.GOVERNING: ("Repository version v0.5.0", "Repository version v0.5.1"),
    support.PROCESS: ("**Version:** 0.5.0", "**Version:** 0.5.1"),
    support.CHANGELOG: ("## [0.5.0]", "## [0.5.1]"),
    support.RUN_STATE_TEMPLATE: ('"ijos_version": "0.5.0"', '"ijos_version": "0.5.1"'),
}
NEXT_ROW = ["D-001", "2026-01-05", "Checkpoint 1", "Switch the run to IJOS 0.5.1", "ACTIVE"]
PROFILE_GAP = (
    f"needs {support.LITE_PROFILE}, which the bound version does not hold; "
    "under this binding the run can continue only as ARTICLE or DOSSIER"
)
CORPUS_GAP = (
    f"product CORPUS needs {support.CORPUS_PROFILE}, which the bound version does "
    "not hold; under this binding the run can continue only as ARTICLE or DOSSIER"
)
# The products added after the previous state, with their profiles.
LATER_PRODUCTS: dict[str, str] = {
    "LITE": support.LITE_PROFILE,
    "CORPUS": support.CORPUS_PROFILE,
}


class PreviousVersionRunTests(SyntheticCase):
    """Row 24: a run recorded before a product profile existed keeps its version.

    The synthetic repository is taken through the kind of step the real one made: a
    commit that holds only the dossier profile, then a commit that declares the next
    version, adds the later products with their profiles, and names the earlier commit
    in the compatibility entry of the manifest. The real repository added the Lite
    profile and the corpus profile in two such steps; one step tests the rule.
    """

    def _previous_state(self) -> str:
        """Commit the canon as it stood before the later profiles; returns that commit."""
        box = self.box
        manifest = box.manifest()
        for product, profile in LATER_PRODUCTS.items():
            del manifest["profiles"][product]
            manifest["products"].remove(product)
            box.git("rm", "-q", profile)
        for version in (support.CURRENT_VERSION, NEXT_VERSION):
            del manifest["legacy_versions"][version]
        box.write_manifest(manifest)
        return box.commit("test: the canon before the later profiles")

    def _next_version(self, previous: str) -> None:
        """Commit the next version: the later profiles and the compatibility entry."""
        box = self.box
        box.write(support.LITE_PROFILE, support.lite_profile_text(support.CURRENT_CANON))
        box.write(support.CORPUS_PROFILE, support.corpus_profile_text(support.CURRENT_CANON))
        for path, (old, new) in NEXT_DECLARATIONS.items():
            box.replace(path, old, new)
        box.set_protocol(NEXT_VERSION)
        revise(box, support.PROCESS)
        manifest = support.synthetic_manifest(box.legacy_commit, box.legacy_commit)
        manifest["legacy_versions"][support.CURRENT_VERSION]["commit"] = previous
        # The next version is the declared one here, so it has no compatibility entry.
        del manifest["legacy_versions"][NEXT_VERSION]
        box.write_manifest(manifest)
        box.commit("test: the next version, with the later profiles")

    def _upgrade(self) -> str:
        previous = self._previous_state()
        self._next_version(previous)
        return previous

    def test_previous_state_knows_no_lite_product(self) -> None:
        box = self.box
        self._previous_state()
        project = box.project()
        workspace = box.workspace(project)
        self.assert_status(box.warmup(project), PENDING)
        before = box.state_path(workspace).read_bytes()

        refused = box.attest(workspace, "--product", "LITE")

        self.assert_usage_error(refused)
        self.assertEqual(box.state_path(workspace).read_bytes(), before)
        self.assertEqual(
            sorted(box.state(workspace)["binding"]["files"]), list(support.DOSSIER_SET)
        )

    def test_new_run_after_the_upgrade_is_bound_to_the_next_version(self) -> None:
        box = self.box
        self._upgrade()

        workspace = box.authorize(product="LITE")

        binding = box.state(workspace)["binding"]
        self.assertEqual(binding["ijos_version"], NEXT_VERSION)
        self.assertEqual(binding["commit"], box.head)
        self.assertEqual(binding["source"], "worktree")
        self.assertEqual(sorted(binding["files"]), list(support.WIDEST_SET))
        self.assertEqual(box.state(workspace)["output"]["product_type"], "LITE")

    def test_run_recorded_under_the_previous_version_is_bound_to_its_commit(self) -> None:
        box = self.box
        previous = self._upgrade()
        project = box.project()
        workspace = box.existing_run(
            project, ijos_version=support.CURRENT_VERSION, product_type="DOSSIER"
        )

        resumed = box.resume(project)

        self.assert_status(resumed, PENDING)
        binding = box.state(workspace)["binding"]
        self.assertEqual(binding["ijos_version"], support.CURRENT_VERSION)
        self.assertEqual(binding["commit"], previous)
        self.assertEqual(binding["source"], "snapshot")
        self.assertEqual(binding["bound_by"], "legacy-version")
        self.assertEqual(
            binding["newer_local_version"], {"ijos_version": NEXT_VERSION, "head": box.head}
        )
        self.assertEqual(sorted(binding["files"]), list(support.DOSSIER_SET))
        for path, meta in binding["files"].items():
            self.assertEqual(meta["sha256"], support.sha256_hex(box.show(previous, path)), path)
        paths = {item["file"]: item["read_path"] for item in box.pending_items(workspace)}
        self.assertEqual(
            sorted(paths),
            sorted([support.GOVERNING, support.PROCESS, support.DISCOVERY, support.PROFILE]),
        )
        self.assertEqual(paths[support.PROCESS], str(box.snapshot_path(previous, support.PROCESS)))
        self.assertEqual(paths[support.PROFILE], str(box.snapshot_path(previous, support.PROFILE)))
        self.assertNotEqual(
            box.snapshot_path(previous, support.PROCESS).read_bytes(),
            box.path(support.PROCESS).read_bytes(),
        )

        box.attest_until_authorized(workspace)

        state = box.state(workspace)
        self.assertEqual(state["output"]["product_type"], "DOSSIER")
        self.assertNotIn(support.LITE_PROFILE, state["attested"])
        self.assert_status(box.gate(workspace, "RESEARCH"), AUTHORIZED)
        self.assertEqual(box.state(workspace)["binding"]["commit"], previous)
        self.assertNotIn("REBOUND", box.events(workspace))
        self.assertEqual(box.git("status", "--porcelain"), "")

    def test_run_recorded_under_the_previous_version_cannot_become_a_lite_run(self) -> None:
        box = self.box
        previous = self._upgrade()

        with self.subTest(declared_at="run-state.json"):
            project = box.project("Subject A")
            workspace = box.existing_run(
                project, ijos_version=support.CURRENT_VERSION, product_type="LITE"
            )

            resumed = box.resume(project)

            self.assert_blocked(resumed, failed=["B1"])
            self.assertIn(PROFILE_GAP, " ".join(resumed.out.split()))
            self.assertIsNone(box.state(workspace)["binding"], "the run is not migrated")
            self.assert_blocked(box.gate(workspace, "RESEARCH"))
        with self.subTest(declared_at="attest"):
            project = box.project("Subject B")
            workspace = box.existing_run(project, ijos_version=support.CURRENT_VERSION)
            self.assert_status(box.resume(project), PENDING)

            blocked = box.attest(workspace, "--product", "LITE")

            self.assert_blocked(blocked)
            state = box.state(workspace)
            self.assertEqual(state["authorization"]["status"], BLOCKED)
            self.assertEqual(state["authorization"]["authorized_stages"], [])
            self.assertEqual(state["binding"]["commit"], previous)
        with self.subTest(declared_at="gate"):
            project = box.project("Subject C")
            workspace = box.existing_run(project, ijos_version=support.CURRENT_VERSION)
            box.resume(project)
            box.attest_until_authorized(workspace)

            gate = box.gate(workspace, "RESEARCH", "--product", "LITE")

            self.assert_blocked(gate)
            state = box.state(workspace)
            self.assertEqual(state["authorization"]["status"], BLOCKED)
            self.assertEqual(state["output"]["product_type"], "ARTICLE")
            self.assertEqual(state["binding"]["commit"], previous)
            self.assertEqual(state["binding"]["ijos_version"], support.CURRENT_VERSION)

    def test_run_recorded_under_the_previous_version_cannot_become_a_corpus_run(
        self,
    ) -> None:
        box = self.box
        previous = self._upgrade()
        project = box.project()
        workspace = box.existing_run(project, ijos_version=support.CURRENT_VERSION)
        box.resume(project)
        box.attest_until_authorized(workspace)

        gate = box.gate(workspace, "RESEARCH", "--product", "CORPUS")

        self.assert_blocked(gate)
        self.assertIn(CORPUS_GAP, " ".join(gate.out.split()))
        state = box.state(workspace)
        self.assertEqual(state["authorization"]["status"], BLOCKED)
        self.assertEqual(state["output"]["product_type"], "ARTICLE")
        self.assertEqual(state["binding"]["commit"], previous)
        self.assertEqual(state["binding"]["ijos_version"], support.CURRENT_VERSION)
        self.assertNotIn(support.CORPUS_PROFILE, state["attested"])

    def test_run_bound_before_the_upgrade_continues_from_its_snapshot(self) -> None:
        box = self.box
        previous = self._previous_state()
        runs = {
            "ARTICLE": box.authorize(box.project("Subject A"), product="ARTICLE"),
            "DOSSIER": box.authorize(box.project("Company One"), product="DOSSIER"),
        }
        bindings = {product: box.state(workspace)["binding"] for product, workspace in runs.items()}
        self._next_version(previous)

        for product, workspace in runs.items():
            with self.subTest(product=product):
                gate = box.gate(workspace, "RESEARCH")

                # The governing file and the session's protocol changed with the version and
                # are always read as installed, so they are read again; the bound methodology
                # is not.
                self.assert_status(gate, PENDING)
                self.assertEqual(
                    box.pending_files(workspace), [support.PROTOCOL, support.GOVERNING]
                )
                gate = box.attest(workspace)
                self.assert_status(gate, AUTHORIZED)
                binding = box.state(workspace)["binding"]
                self.assertEqual(binding["commit"], previous)
                self.assertEqual(binding["ijos_version"], support.CURRENT_VERSION)
                self.assertEqual(binding["files"], bindings[product]["files"])
                self.assertEqual(binding["source"], "snapshot")
                self.assertEqual(
                    binding["newer_local_version"],
                    {"ijos_version": NEXT_VERSION, "head": box.head},
                )
                self.assertIn(SNAPSHOT_SENTENCE, gate.lines)
                self.assertEqual(box.state(workspace)["output"]["product_type"], product)

                lite = box.gate(workspace, "SYNTHESIS", "--product", "LITE")

                self.assert_blocked(lite)
                state = box.state(workspace)
                self.assertEqual(state["output"]["product_type"], product)
                self.assertEqual(state["binding"]["commit"], previous)

    def test_undecided_run_bound_before_the_upgrade_needs_its_product_decided(self) -> None:
        box = self.box
        previous = self._previous_state()
        at_gate = box.project("Subject A")
        later = box.project("Company One")
        first = box.authorize(at_gate, product="UNCERTAIN")
        second = box.authorize(later, product="UNCERTAIN")
        self._next_version(previous)

        with self.subTest(decided="at the gate"):
            gate = box.gate(first, "RESEARCH", "--product", "DOSSIER")

            self.assert_status(gate, PENDING)
            self.assertEqual(box.pending_files(first), [support.PROTOCOL, support.GOVERNING])
            self.assert_status(box.attest(first), AUTHORIZED)
            state = box.state(first)
            self.assertEqual(state["output"]["product_type"], "DOSSIER")
            self.assertEqual(state["binding"]["commit"], previous)
            self.assertEqual(state["binding"]["source"], "snapshot")
            self.assertNotIn(support.LITE_PROFILE, state["attested"])
        with self.subTest(decided="after a stop"):
            gate = box.gate(second, "RESEARCH")
            resumed = box.resume(later)

            self.assert_blocked(gate)
            self.assertIn(f"product UNCERTAIN {PROFILE_GAP}", " ".join(gate.out.split()))
            self.assert_blocked(resumed, failed=["B1"])
            self.assertIn(f"product UNCERTAIN {PROFILE_GAP}", " ".join(resumed.out.split()))
            self.assertEqual(box.state(second)["binding"]["commit"], previous)
            self.assertNotIn("REBOUND", box.events(second))

            box.write_run_state(
                second,
                {
                    "stage": "DISCOVERY",
                    "ijos_version": support.CURRENT_VERSION,
                    "product_type": "DOSSIER",
                },
            )
            decided = box.resume(later)

            self.assert_status(decided, PENDING)
            box.attest_until_authorized(second)
            state = box.state(second)
            self.assertEqual(state["output"]["product_type"], "DOSSIER")
            self.assertEqual(state["binding"]["commit"], previous)
            self.assertEqual(state["binding"]["source"], "snapshot")
            self.assertNotIn(support.LITE_PROFILE, state["attested"])

    def test_owner_decision_switches_a_previous_version_run_to_the_next_version(self) -> None:
        box = self.box
        previous = self._upgrade()
        project = box.project()
        workspace = box.existing_run(project, ijos_version=support.CURRENT_VERSION)
        box.resume(project)
        box.attest_until_authorized(workspace)
        self.assertEqual(box.state(workspace)["binding"]["commit"], previous)
        box.write_register(workspace, [NEXT_ROW])

        rebound = box.rebind(workspace, "D-001")

        self.assert_status(rebound, PENDING)
        binding = box.state(workspace)["binding"]
        self.assertEqual(binding["ijos_version"], NEXT_VERSION)
        self.assertEqual(binding["commit"], box.head)
        self.assertEqual(binding["bound_by"], "owner-decision")
        self.assertEqual(sorted(binding["files"]), list(support.WIDEST_SET))
        box.attest_until_authorized(workspace)
        run_state = json.loads((workspace / support.RUN_STATE_FILE).read_text(encoding="utf-8"))
        run_state["ijos_version"] = NEXT_VERSION
        box.write_run_state(workspace, run_state)

        gate = box.gate(workspace, "RESEARCH", "--product", "LITE")

        self.assert_status(gate, PENDING)
        self.assertEqual(box.pending_files(workspace), [support.LITE_PROFILE])
        self.assert_status(box.attest(workspace), AUTHORIZED)
        state = box.state(workspace)
        self.assertEqual(state["output"]["product_type"], "LITE")
        self.assertEqual(box.record(workspace)["methodology"]["effective"], list(support.LITE_SET))

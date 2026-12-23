"""Project path, workspace and source folders.

Rows 7 and 8 of the required tests (SPECIFICATION section 4.2, checks P1 to P6).
"""

from __future__ import annotations

import json
import os
import unittest
from pathlib import Path

from tests import support
from tests.support import PENDING, SyntheticCase


class ProjectPathTests(SyntheticCase):
    """Row 7: the project path must exist, be a directory and lie outside the repository."""

    def test_unavailable_project_path_is_blocked(self) -> None:
        box = self.box
        missing = box.root / "No Such Project"

        result = box.warmup(missing)

        self.assert_blocked(result, failed=["P1"])
        self.assertFalse(missing.exists(), "the controller never creates a project")

    def test_project_that_is_a_file_is_blocked(self) -> None:
        box = self.box
        target = box.root / "subject-a-notes.txt"
        target.write_text("synthetic\n", encoding="utf-8")

        result = box.warmup(target)

        self.assert_blocked(result, failed=["P1"])
        self.assertEqual(target.read_text(encoding="utf-8"), "synthetic\n")

    @unittest.skipIf(os.geteuid() == 0, "the superuser can read any directory")
    def test_unreadable_project_is_blocked(self) -> None:
        box = self.box
        project = box.project()
        project.chmod(0o000)
        self.addCleanup(project.chmod, 0o700)

        self.assert_blocked(box.warmup(project), failed=["P1"])

    def test_project_inside_the_repository_is_blocked(self) -> None:
        box = self.box
        inside = box.repo / "Docs"

        result = box.warmup(inside)

        self.assert_blocked(result, failed=["P2"])
        self.assertEqual(sorted(entry.name for entry in inside.iterdir()), ["ijos-process.md"])

    def test_project_that_is_the_repository_or_contains_it_is_blocked(self) -> None:
        box = self.box
        for label, path in (("the repository", box.repo), ("its parent", box.root)):
            with self.subTest(project=label):
                result = box.warmup(path)

                self.assert_blocked(result, failed=["P2"])
        self.assertFalse((box.repo / support.WORKSPACE_NAME).exists())
        self.assertFalse((box.root / support.WORKSPACE_NAME).exists())

    def test_project_reached_through_a_link_into_the_repository_is_blocked(self) -> None:
        box = self.box
        link = box.root / "link into the repository"
        link.symlink_to(box.repo / "Docs", target_is_directory=True)

        result = box.warmup(link)

        self.assert_blocked(result, failed=["P2"])
        self.assertEqual(
            sorted(entry.name for entry in (box.repo / "Docs").iterdir()), ["ijos-process.md"]
        )

    def test_project_named_in_another_letter_case_is_still_inside_the_repository(self) -> None:
        box = self.box
        variant = Path(str(box.repo).replace(box.repo.name, box.repo.name.upper()))
        if not variant.exists():
            self.skipTest("this file system distinguishes letter case")

        result = box.warmup(variant / "Docs")

        self.assert_blocked(result, failed=["P2"])

    def test_project_reached_through_a_link_is_recorded_by_its_real_path(self) -> None:
        box = self.box
        project = box.project()
        link = box.root / "link to the project"
        link.symlink_to(project, target_is_directory=True)

        result = box.warmup(link)

        self.assert_status(result, PENDING)
        state = box.state(box.workspace(project))
        self.assertEqual(state["project"], str(project))
        self.assertEqual(state["workspace"], str(box.workspace(project)))

    def test_no_folder_inside_the_repository_is_accepted_as_a_project(self) -> None:
        box = self.box
        project = box.repo / "Projects" / "Subject A"
        project.mkdir(parents=True)

        result = box.warmup(project)

        self.assert_blocked(result, failed=["P2"])
        self.assertEqual(list(project.iterdir()), [])

    def test_blocked_warmup_without_a_workspace_writes_nothing_into_the_project(self) -> None:
        box = self.box
        project = box.project()
        (project / "notes.txt").write_text("synthetic\n", encoding="utf-8")

        result = box.warmup(project, "--source-folder", "Missing Folder")

        self.assert_blocked(result, failed=["P5"])
        self.assertEqual([entry.name for entry in project.iterdir()], ["notes.txt"])
        records = box.blocked_records()
        self.assertEqual(len(records), 1)
        record = json.loads(records[0].read_text(encoding="utf-8"))
        self.assertEqual(records[0].name, f"{record['warmup_id']}.json")
        self.assertRegex(record["warmup_id"], support.WARMUP_ID_PATTERN)
        self.assertEqual(record["result"], support.BLOCKED)
        self.assertEqual(record["failed"], ["P5"])
        self.assertEqual(record["project"]["path"], str(project))

    def test_blocked_warmup_with_an_existing_workspace_records_the_block_there(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        workspace.mkdir()

        result = box.warmup(project, "--source-folder", "Missing Folder")

        self.assert_blocked(result, failed=["P5"])
        self.assertEqual(box.blocked_records(), [], "the record goes to the existing workspace")
        state = box.state(workspace)
        self.assertEqual(state["authorization"]["status"], support.BLOCKED)
        self.assertEqual(state["authorization"]["authorized_stages"], [])
        self.assertIsNone(state["pending"])
        self.assertEqual(state["warmups"][-1]["result"], support.BLOCKED)
        self.assertEqual(state["warmups"][-1]["failed"], ["P5"])
        self.assertEqual(box.events(workspace), ["WARMUP_BLOCKED"])
        self.assertIn(support.BLOCKED, box.report(workspace))
        self.assertNotIn(support.AUTHORIZED, box.report(workspace))


class WorkspaceTests(SyntheticCase):
    """SPECIFICATION section 4.2: how the workspace is identified (P3, P4, P6)."""

    def test_new_run_needs_a_workspace_named_ijos_slug_directly_inside_the_project(self) -> None:
        box = self.box
        project = box.project()
        (project / "nested").mkdir()
        attempts: dict[str, str | None] = {
            "no workspace": None,
            "another name": "Notes",
            "lower case prefix": "ijos-topic-one",
            "prefix only": "IJOS-",
            "space in the slug": "IJOS-Topic One",
            "nested": "nested/IJOS-Topic-One",
            "outside the project": str(box.root / "IJOS-Topic-One"),
        }
        for label, name in attempts.items():
            with self.subTest(workspace=label):
                result = box.warmup(project, workspace=name)

                self.assert_blocked(result, failed=["P3"])
        self.assertEqual([entry.name for entry in project.iterdir()], ["nested"])
        self.assertFalse((box.root / "IJOS-Topic-One").exists())

    def test_new_run_accepts_an_absolute_workspace_path_inside_the_project(self) -> None:
        box = self.box
        project = box.project()

        result = box.warmup(project, workspace=str(project / "IJOS-Topic.Two_3"))

        self.assert_status(result, PENDING)
        self.assertTrue((project / "IJOS-Topic.Two_3" / support.STATE_FILE).is_file())

    def test_new_run_on_a_workspace_that_holds_a_run_must_be_resumed(self) -> None:
        box = self.box
        with_state = box.project("Subject A")
        box.authorize(with_state)
        with_run_state = box.project("Company One")
        box.existing_run(with_run_state, ijos_version=support.CURRENT_VERSION)
        for project in (with_state, with_run_state):
            with self.subTest(project=project.name):
                before = sorted(entry.name for entry in box.workspace(project).iterdir())

                result = box.warmup(project)

                self.assert_blocked(result, failed=["P3"])
                self.assertIn("resume", result.out)
                after = sorted(entry.name for entry in box.workspace(project).iterdir())
                self.assertEqual(after, before)
        self.assert_status(box.status(box.workspace(with_state)), support.VALID)

    def test_resume_uses_the_single_workspace_that_holds_a_run(self) -> None:
        box = self.box
        project = box.project()
        (project / "Research Material").mkdir()
        (project / "IJOS-Empty").mkdir()
        workspace = box.existing_run(project, ijos_version=support.CURRENT_VERSION)

        result = box.resume(project)

        self.assert_status(result, PENDING)
        self.assertTrue(box.state_path(workspace).is_file())
        self.assertEqual(sorted(entry.name for entry in (project / "IJOS-Empty").iterdir()), [])

    def test_resume_without_a_run_is_blocked(self) -> None:
        box = self.box
        project = box.project()
        (project / "IJOS-Empty").mkdir()

        result = box.resume(project)

        self.assert_blocked(result, failed=["P3"])

    def test_resume_with_several_runs_names_the_candidates(self) -> None:
        box = self.box
        project = box.project()
        box.existing_run(project, name="IJOS-Topic-One", ijos_version=support.CURRENT_VERSION)
        box.existing_run(project, name="IJOS-Topic-Two", ijos_version=support.CURRENT_VERSION)

        result = box.resume(project)

        self.assert_blocked(result, failed=["P3"])
        self.assertIn("IJOS-Topic-One", result.out)
        self.assertIn("IJOS-Topic-Two", result.out)

        named = box.warmup(project, mode="resume", workspace="IJOS-Topic-Two")

        self.assert_status(named, PENDING)
        self.assertTrue((project / "IJOS-Topic-Two" / support.STATE_FILE).is_file())
        self.assertFalse((project / "IJOS-Topic-One" / support.STATE_FILE).exists())

    def test_resume_of_a_named_workspace_without_a_run_is_blocked(self) -> None:
        box = self.box
        project = box.project()
        (project / "IJOS-Empty").mkdir()
        for name in ("IJOS-Empty", "IJOS-Missing"):
            with self.subTest(workspace=name):
                self.assert_blocked(
                    box.warmup(project, mode="resume", workspace=name), failed=["P3"]
                )

    def test_path_that_holds_a_run_is_the_workspace_and_its_parent_the_project(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.existing_run(project, ijos_version=support.CURRENT_VERSION)

        result = box.resume(workspace)

        self.assert_status(result, PENDING)
        state = box.state(workspace)
        self.assertEqual(state["project"], str(project))
        self.assertEqual(state["workspace"], str(workspace))

    def test_resume_never_looks_below_the_immediate_children_of_the_project(self) -> None:
        box = self.box
        project = box.project()
        nested = project / "Archive"
        nested.mkdir()
        box.existing_run(nested, ijos_version=support.CURRENT_VERSION)

        result = box.resume(project)

        self.assert_blocked(result, failed=["P3"])

    @unittest.skipIf(os.geteuid() == 0, "the superuser can write to any directory")
    def test_workspace_location_that_is_not_writable_is_blocked(self) -> None:
        box = self.box
        project = box.project()
        project.chmod(0o555)
        self.addCleanup(project.chmod, 0o700)

        result = box.warmup(project)

        self.assert_blocked(result, failed=["P4"])
        self.assertEqual(list(project.iterdir()), [])

    def test_resume_with_an_unusable_run_state_is_blocked(self) -> None:
        box = self.box
        contents = {
            "not JSON": "{not json",
            "not an object": "[]",
            "product outside the vocabulary": json.dumps({"product_type": "REPORT"}),
            "stage that is not a string": json.dumps({"stage": 3}),
        }
        for label, content in contents.items():
            with self.subTest(run_state=label):
                project = box.project(f"Subject {label}")
                workspace = box.existing_run(project)
                (workspace / support.RUN_STATE_FILE).write_text(content, encoding="utf-8")

                self.assert_blocked(box.resume(project), failed=["P6"])

    def test_resume_reads_the_recorded_version_and_stage(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.existing_run(
            project, ijos_version=support.CURRENT_VERSION, stage="SYNTHESIS"
        )

        result = box.resume(project)

        self.assert_status(result, PENDING)
        record = box.record(workspace)
        self.assertEqual(
            record["project"]["run_state"],
            {"present": True, "ijos_version": support.CURRENT_VERSION, "stage": "SYNTHESIS"},
        )
        self.assertEqual(record["stage"], "SYNTHESIS")
        self.assertEqual(
            box.pending_files(workspace), [support.GOVERNING, support.PROCESS, support.SYNTHESIS]
        )

    def test_recorded_stage_outside_the_vocabulary_falls_back_to_discovery(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.existing_run(
            project, ijos_version=support.CURRENT_VERSION, stage="PUBLICATION"
        )

        self.assert_status(box.resume(project), PENDING)

        self.assertEqual(box.state(workspace)["authorization"]["stage"], "DISCOVERY")


class SourceFolderTests(SyntheticCase):
    """Row 8: required and conventional source folders (P5)."""

    def test_missing_required_source_folder_is_blocked(self) -> None:
        box = self.box
        project = box.project()
        (project / "Present").mkdir()
        attempts = (
            ("--source-folder", "Missing Folder"),
            ("--source-folder", str(box.root / "Elsewhere Missing")),
            ("--source-folder", "Present", "--source-folder", "Missing Folder"),
        )
        for options in attempts:
            with self.subTest(options=options):
                self.assert_blocked(box.warmup(project, *options), failed=["P5"])

    def test_required_source_folder_that_is_a_file_is_blocked(self) -> None:
        box = self.box
        project = box.project()
        (project / "Inputs").write_text("synthetic\n", encoding="utf-8")

        self.assert_blocked(box.warmup(project, "--source-folder", "Inputs"), failed=["P5"])

    def test_present_source_folder_is_reported_with_its_entry_count_and_no_file_names(
        self,
    ) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        inputs = project / "Inputs"
        inputs.mkdir()
        names = ("first-statement.txt", "second-filing.pdf", "third-register.csv")
        for name in names:
            (inputs / name).write_text("synthetic\n", encoding="utf-8")
        (inputs / "subfolder-of-scans").mkdir()
        (inputs / ".hidden-index").write_text("synthetic\n", encoding="utf-8")

        result = box.warmup(project, "--source-folder", "Inputs")

        self.assert_status(result, PENDING)
        folders = box.record(workspace)["project"]["source_folders"]
        self.assertEqual(
            folders, [{"path": str(inputs), "required": True, "present": True, "entries": 4}]
        )
        written = box.state_path(workspace).read_text(encoding="utf-8") + box.report(workspace)
        for name in (*names, "subfolder-of-scans", ".hidden-index"):
            self.assertNotIn(name, result.out)
            self.assertNotIn(name, written)
        self.assertIn(str(inputs), result.out)
        self.assertIn("4 entries", result.out)

    def test_absolute_and_relative_source_folders_name_the_same_folder_once(self) -> None:
        box = self.box
        project = box.project()
        inputs = project / "Inputs"
        inputs.mkdir()

        result = box.warmup(project, "--source-folder", "Inputs", "--source-folder", str(inputs))

        self.assert_status(result, PENDING)
        folders = box.record(box.workspace(project))["project"]["source_folders"]
        self.assertEqual(
            folders, [{"path": str(inputs), "required": True, "present": True, "entries": 0}]
        )

    def test_conventional_source_folder_is_detected_case_insensitively(self) -> None:
        box = self.box
        names = ("Research Material", "research materials", "RESEARCH MATERIAL")
        for index, name in enumerate(names, start=1):
            with self.subTest(folder=name):
                project = box.project(f"Subject {index}")
                folder = project / name
                folder.mkdir()
                (folder / "first.txt").write_text("synthetic\n", encoding="utf-8")
                (folder / "second.txt").write_text("synthetic\n", encoding="utf-8")
                (project / "Other Folder").mkdir()

                result = box.warmup(project)

                self.assert_status(result, PENDING)
                folders = box.record(box.workspace(project))["project"]["source_folders"]
                self.assertEqual(
                    folders,
                    [{"path": str(folder), "required": False, "present": True, "entries": 2}],
                )
                self.assertIn(str(folder), result.out)

    def test_required_and_conventional_folders_are_listed_together(self) -> None:
        box = self.box
        project = box.project()
        (project / "Inputs").mkdir()
        (project / "Research Material").mkdir()

        self.assert_status(box.warmup(project, "--source-folder", "Inputs"), PENDING)

        folders = box.record(box.workspace(project))["project"]["source_folders"]
        self.assertEqual(
            [(entry["path"], entry["required"]) for entry in folders],
            [(str(project / "Inputs"), True), (str(project / "Research Material"), False)],
        )

    def test_conventional_folder_named_as_required_is_listed_once_as_required(self) -> None:
        box = self.box
        project = box.project()
        (project / "Research Material").mkdir()

        self.assert_status(box.warmup(project, "--source-folder", "Research Material"), PENDING)

        folders = box.record(box.workspace(project))["project"]["source_folders"]
        self.assertEqual(len(folders), 1)
        self.assertIs(folders[0]["required"], True)

    def test_project_without_any_source_folder_is_not_a_failure(self) -> None:
        box = self.box
        project = box.project()

        result = box.warmup(project)

        self.assert_status(result, PENDING)
        record = box.record(box.workspace(project))
        self.assertEqual(record["project"]["source_folders"], [])
        self.assertNotIn("P5", record["failed"])

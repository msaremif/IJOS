"""What belongs to one researcher or one machine, and never to the installation.

The researcher configuration (`Docs/ijos-process.md` section 9), the session the host
platform names, and the link to a repository of earlier versions (SPECIFICATION
section 5.2).
"""

from __future__ import annotations

import json
import shutil
from collections.abc import Mapping
from pathlib import Path

from tests import support
from tests.support import AUTHORIZED, PENDING, Sandbox, SyntheticCase

PROFILE_FILE = "owner-editorial-profile-v1.md"
LOG_FILE = "editorial-learning-log.md"
PRIVATE_LINE = "Synthetic private preference of Subject A."


class ResearcherConfigurationTests(SyntheticCase):
    def configure(
        self, directory: Path | None = None, files: Mapping[str, str] | None = None
    ) -> Path:
        target = directory or self.box.home / ".config" / "ijos"
        target.mkdir(parents=True, exist_ok=True)
        texts = {
            PROFILE_FILE: f"# Owner Editorial Profile\n\n{PRIVATE_LINE}\n",
            LOG_FILE: "# Editorial Learning Log\n",
            **(files or {}),
        }
        for name, text in texts.items():
            if text:
                (target / name).write_text(text, encoding="utf-8")
        return target

    def test_without_a_configuration_the_shipped_defaults_apply(self) -> None:
        result = self.box.selfcheck()

        self.assert_status(result, support.VERIFIED)
        self.assertIn("Researcher configuration: none; the shipped defaults apply", result.out)
        self.assertNotIn("D5", result.check_statuses())

    def test_the_researchers_own_copies_are_reported_and_never_quoted(self) -> None:
        box = self.box
        directory = self.configure()
        workspace = box.authorize(box.project())

        writing = box.pass_gate(workspace, "WRITING")

        self.assertIn(f"Researcher configuration: {directory}", writing.out)
        action = "\n".join(writing.next_action())
        self.assertIn(f"{directory / PROFILE_FILE}  (the researcher's own copy)", action)
        self.assertIn(f"{directory / LOG_FILE}  (the researcher's own copy)", action)
        self.assertIn(f"{box.repo / 'Knowledge/style-guide-v1.md'}  (shared, read-only)", action)
        for path in workspace.iterdir():
            self.assertNotIn(PRIVATE_LINE, path.read_text(encoding="utf-8"), path.name)
        self.assertNotIn(PRIVATE_LINE, writing.out)

    def test_editorial_files_are_named_only_for_the_stages_that_write(self) -> None:
        box = self.box
        workspace = box.authorize(box.project())

        research = box.pass_gate(workspace, "RESEARCH")
        writing = box.pass_gate(workspace, "WRITING")

        self.assertNotIn("Editorial files of this run", research.out)
        self.assertIn("Editorial files of this run", writing.out)
        self.assertIn("(shipped default, read-only)", writing.out)

    def test_a_named_directory_replaces_the_default_one(self) -> None:
        box = self.box
        self.configure()
        named = self.configure(box.root / "تنظیمات من")

        result = box.run("selfcheck", env=box.environment(IJOS_CONFIG_DIR=str(named)))

        self.assert_status(result, support.VERIFIED)
        self.assertIn(f"Researcher configuration: {named}", result.out)

    def test_a_missing_file_falls_back_to_the_shipped_one_with_a_warning(self) -> None:
        self.configure(files={LOG_FILE: ""})

        result = self.box.selfcheck()

        self.assert_status(result, support.VERIFIED)
        self.assertEqual(result.check_statuses()["D5"], "WARN")

    def test_a_configuration_that_cannot_be_used_blocks(self) -> None:
        box = self.box
        inside = self.configure(box.repo / "my-config")
        broken = self.configure(box.root / "broken", {PROFILE_FILE: "Something else\n"})
        for label, directory in {
            "missing": box.root / "missing",
            "inside the installation": inside,
            "another file": broken,
        }.items():
            with self.subTest(defect=label):
                env = box.environment(IJOS_CONFIG_DIR=str(directory))

                result = box.run("selfcheck", env=env)

                self.assert_blocked(result, failed=["D5"])
                self.assertNotIn(PRIVATE_LINE, result.out)

    def test_the_installer_creates_a_private_copy_and_never_overwrites_one(self) -> None:
        box = self.box
        directory = box.home / ".config" / "ijos"

        created = box.install("config")

        self.assertEqual(created.code, support.EXIT_OK, created.describe())
        self.assertEqual(directory.stat().st_mode & 0o777, 0o700)
        for name in (PROFILE_FILE, LOG_FILE):
            self.assertEqual((directory / name).stat().st_mode & 0o777, 0o600)
            self.assertEqual((directory / name).read_text("utf-8"), box.read(f"Knowledge/{name}"))
        self.configure()
        source = self.configure(box.root / "earlier", {LOG_FILE: "# Another title\n"})

        again = box.install("config", "--from", str(source))

        self.assertEqual(again.code, support.EXIT_OK, again.describe())
        self.assertIn("kept", again.out)
        self.assertEqual((directory / LOG_FILE).read_text("utf-8"), "# Editorial Learning Log\n")

    def test_the_installer_takes_over_an_existing_profile(self) -> None:
        box = self.box
        source = self.configure(box.root / "earlier")
        before = {path.name: path.read_bytes() for path in source.iterdir()}

        result = box.install("config", "--from", str(source))

        self.assertEqual(result.code, support.EXIT_OK, result.describe())
        directory = box.home / ".config" / "ijos"
        self.assertEqual({path.name: path.read_bytes() for path in directory.iterdir()}, before)
        self.assertNotIn(PRIVATE_LINE, result.out)

    def test_the_installer_refuses_an_unusable_place_or_source(self) -> None:
        box = self.box
        inside = box.environment(IJOS_CONFIG_DIR=str(box.repo / "my-config"))

        self.assertEqual(box.install("config", env=inside).code, support.EXIT_BLOCKED)
        self.assertFalse((box.repo / "my-config").exists())
        missing = box.install("config", "--from", str(box.root / "nowhere"))
        self.assertEqual(missing.code, support.EXIT_BLOCKED)
        self.assertFalse((box.home / ".config").exists())


class SessionTests(SyntheticCase):
    def test_the_session_is_taken_from_the_platform_that_names_one(self) -> None:
        for number, variable in enumerate(("CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID")):
            with self.subTest(variable=variable):
                box = self.box
                project = box.project(f"Company {number}")
                workspace = box.workspace(project)
                first = box.environment(**{variable: "session-one"})
                arguments = ("warmup", "--mode", "new", "--project", str(project), "--workspace")
                box.run(*arguments, support.WORKSPACE_NAME, env=first)
                box.attest_until_authorized(workspace, "--product", "ARTICLE")
                gate = ("gate", "--workspace", str(workspace), "--stage", "RESEARCH")

                same = box.run(*gate, env=first)
                other = box.run(*gate, env=box.environment(**{variable: "session-two"}))

                self.assertEqual(box.state(workspace)["authorization"]["session"], "session-one")
                self.assert_status(same, AUTHORIZED)
                self.assert_blocked(other)
                self.assertIn("new session", other.out)

    def test_an_explicit_session_wins_and_two_platforms_leave_it_open(self) -> None:
        box = self.box
        both = box.environment(CLAUDE_CODE_SESSION_ID="outer", CODEX_THREAD_ID="inner")
        for name, options, expected in (
            ("Company One", ("--session", "named"), "named"),
            ("Company Two", (), None),
        ):
            project = box.project(name)
            arguments = ("warmup", "--mode", "new", "--project", str(project), "--workspace")

            box.run(*arguments, support.WORKSPACE_NAME, *options, env=both)

            state = box.state(box.workspace(project))
            self.assertEqual(state["authorization"]["session"], expected)


class HistoryLinkTests(SyntheticCase):
    """A distributed repository without earlier versions, and the one that holds them."""

    def setUp(self) -> None:
        super().setUp()
        # `self.box` is the historical repository: it holds 0.4 and declares 0.5.0.
        self.earlier = self.box
        manifest = self.earlier.manifest()
        manifest["legacy_versions"] = {
            "0.4": {"commit": self.earlier.legacy_commit, "source": "synthetic"}
        }
        self.earlier.write_manifest(manifest)
        self.earlier.commit("chore: name the earlier version")

        self.box = Sandbox(register=False)
        self.addCleanup(self.box.destroy)
        box = self.box
        shutil.rmtree(box.repo / ".git")
        box.git("init", "-q", "-b", "main")
        box.git("add", ".gitignore")
        box.git("commit", "-q", "-m", "chore: begin a history of its own")
        root = box.git("rev-parse", "HEAD")
        for relative, old, new in (
            (support.GOVERNING, "Repository version v0.5.0", "Repository version v0.6.0"),
            (support.PROCESS, "**Version:** 0.5.0", "**Version:** 0.6.0"),
            (support.CHANGELOG, "## [0.5.0]", "## [0.6.0]"),
            (support.RUN_STATE_TEMPLATE, '"ijos_version": "0.5.0"', '"ijos_version": "0.6.0"'),
        ):
            box.replace(relative, old, new)
        box.set_protocol("0.6.0")
        box.append(support.DISCOVERY, "A rule of the distributed release.")
        manifest = box.manifest()
        manifest["repository"]["root_commit"] = root
        manifest["legacy_versions"] = {}
        manifest["retired_products"] = {}
        box.write_manifest(manifest)
        box.commit("feat: the distributed release")
        box.register()

    def link(self, folder: Path | None = None) -> support.Result:
        result = self.box.install("history", str(folder or self.earlier.repo))
        self.assert_no_traceback(result)
        return result

    def resume(self, name: str, version: str | None, product: str | None = None) -> support.Result:
        project = self.box.project(name)
        self.box.existing_run(project, ijos_version=version, product_type=product)
        return self.box.warmup(project, mode="resume", workspace=None)

    def test_an_earlier_version_is_refused_without_the_link(self) -> None:
        self.assert_status(self.box.selfcheck(), support.VERIFIED)
        for number, version in enumerate(("0.4.1", "0.5.0", None)):
            with self.subTest(version=version):
                result = self.resume(f"Company {number}", version)

                self.assert_blocked(result, failed=["B1"])
                text = " ".join(result.out.split())
                self.assertIn("install.py history PATH", text)
                self.assertIn("the run is not migrated", text)
                self.assertIn("this run is not bound to a version (B1)", text)
                self.assertNotIn("bound commit", text)

    def test_with_the_link_a_run_continues_from_its_own_commit(self) -> None:
        self.assertEqual(self.link().code, support.EXIT_OK)
        commits = {
            "0.4.1": self.earlier.legacy_commit,
            "0.5.0": self.earlier.head,
            None: self.earlier.legacy_commit,
        }
        for number, (version, commit) in enumerate(commits.items()):
            with self.subTest(version=version):
                result = self.resume(f"Company {number}", version)

                self.assert_status(result, PENDING)
                workspace = self.box.workspace(self.box.project(f"Company {number}"))
                binding = self.box.state(workspace)["binding"]
                self.assertEqual((binding["commit"], binding["source"]), (commit, "snapshot"))
                for item in self.box.state(workspace)["pending"]["items"]:
                    if item["file"] == support.GOVERNING:
                        continue
                    read = Path(item["read_path"]).read_bytes()
                    self.assertEqual(read, self.earlier.show(commit, item["file"]))
                answered = self.box.attest_until_authorized(workspace)
                self.assert_status(answered, AUTHORIZED)
                gate = self.box.run("gate", "--workspace", str(workspace), "--stage", "RESEARCH")
                if version is not None:
                    self.assert_status(gate, AUTHORIZED)
        new = self.box.warmup(self.box.project("A new subject"))
        self.assert_status(new, PENDING)
        self.assertIn("IJOS version: 0.6.0 (supported)", new.out)

    def test_a_run_bound_in_the_earlier_repository_keeps_its_binding(self) -> None:
        earlier = self.earlier
        workspace = earlier.authorize(earlier.project())
        bound = earlier.state(workspace)["binding"]
        target = self.box.project("Company One") / workspace.name
        shutil.copytree(workspace, target)

        refused = self.box.warmup(target.parent, mode="resume", workspace=None)
        self.assert_blocked(refused, failed=["B1"])
        self.link()
        resumed = self.box.warmup(target.parent, mode="resume", workspace=None)

        self.assert_status(resumed, PENDING)
        self.assert_status(self.box.attest_until_authorized(target), AUTHORIZED)
        binding = self.box.state(target)["binding"]
        for field in ("commit", "ijos_version", "files"):
            self.assertEqual(binding[field], bound[field], field)
        self.assertEqual(binding["source"], "snapshot")

    def test_a_retired_product_is_recognized_through_the_link(self) -> None:
        self.link()

        result = self.resume("Company One", "0.5.0", "DATA_DRIVEN")

        self.assert_blocked(result, failed=["P6"])
        self.assertIn("DATA_DRIVEN is a retired product type", result.out)

    def test_the_linked_repository_is_only_read(self) -> None:
        def content() -> dict[str, str]:
            return {
                str(path.relative_to(self.earlier.repo)): support.file_sha256(path)
                for path in sorted(self.earlier.repo.rglob("*"))
                if path.is_file()
            }

        before = content()
        self.link()
        self.resume("Company One", "0.4.1")

        self.assertEqual(content(), before)
        self.assertEqual(self.box.git("status", "--porcelain"), "", "the link is not tracked")

    def test_a_link_that_broke_stops_earlier_runs_and_no_others(self) -> None:
        self.link()
        self.earlier.repo.rename(self.earlier.root / "moved")

        check = self.box.selfcheck()

        self.assert_status(check, support.VERIFIED)
        self.assertEqual(check.check_statuses()["R6"], "WARN")
        self.assert_blocked(self.resume("Company One", "0.4.1"), failed=["B1"])
        self.assert_status(self.box.warmup(self.box.project("A new subject")), PENDING)

    def test_a_link_file_that_cannot_be_read_authorizes_nothing_older(self) -> None:
        self.link()
        path = self.box.agent / "local" / "history.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["legacy_versions"]["0.4"]["commit"] = "1" * 40
        for text in ("{", json.dumps(data), json.dumps({"schema_version": 1})):
            with self.subTest(text=text[:20]):
                path.write_text(text, encoding="utf-8")

                check = self.box.selfcheck()

                self.assert_status(check, support.VERIFIED)
                self.assertEqual(check.check_statuses()["R6"], "WARN")

    def test_only_an_earlier_ijos_repository_can_be_linked(self) -> None:
        plain = self.box.root / "plain"
        plain.mkdir()
        clone = self.box.root / "clone"
        self.box.git("clone", "-q", str(self.box.repo), str(clone), cwd=self.box.root)
        for label, folder in {
            "no repository": plain,
            "a copy of this one": clone,
            "no folder": self.box.root / "nowhere",
        }.items():
            with self.subTest(folder=label):
                self.assertEqual(self.link(folder).code, support.EXIT_BLOCKED)
        self.assertFalse((self.box.agent / "local" / "history.json").exists())

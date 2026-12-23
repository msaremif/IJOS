"""The installer: entry points, prerequisites, conflicts, update and removal.

Every test runs the installer of a synthetic repository with an empty home and a `PATH`
that holds only the platform commands the test puts there. No platform is started.
"""

from __future__ import annotations

import json
import os
import shutil
from collections.abc import Callable
from pathlib import Path

from tests import support
from tests.support import AUTHORIZED, PENDING, Sandbox, SyntheticCase

CLAUDE_ENTRY = Path(".claude") / "skills" / "ijos"
SHARED_ENTRY = Path(".agents") / "skills" / "ijos"
RELEASE = "v0.5.0"
NEXT_RELEASE = "v0.5.2"
FAILING_RELEASE = "v0.5.3"


def tree(directory: Path) -> dict[str, str]:
    """Every entry below a directory: a link's target, a file's hash, or `dir`."""
    found: dict[str, str] = {}
    for path in sorted(directory.rglob("*")):
        name = str(path.relative_to(directory))
        if path.is_symlink():
            found[name] = f"link {os.readlink(path)}"
        else:
            found[name] = "dir" if path.is_dir() else support.file_sha256(path)
    return found


class InstallerCase(SyntheticCase):
    """A synthetic installation that is not installed yet."""

    def setUp(self) -> None:
        self.box = Sandbox(register=False)
        self.addCleanup(self.box.destroy)
        self.skill = self.box.agent / "skill"
        self.claude = self.box.home / CLAUDE_ENTRY
        self.shared = self.box.home / SHARED_ENTRY

    def env(self, *commands: str, **extra: str) -> dict[str, str]:
        """An environment in which only the given platform commands are installed."""
        directory = self.box.root / ("bin " + " ".join(commands))
        directory.mkdir(exist_ok=True)
        for command in commands:
            stub = directory / command
            stub.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
            stub.chmod(0o755)
        git = directory / "git"
        if not git.is_symlink():
            git.symlink_to(self.box.git_executable)
        return {**self.box.environment(), "PATH": f"{directory}:/usr/bin:/bin", **extra}

    def do(
        self, *arguments: str, env: dict[str, str] | None = None, root: Path | None = None
    ) -> support.Result:
        installer = (root or self.box.repo) / "install.py"
        used = env if env is not None else self.env("claude", "codex")
        result = self.box.install(*arguments, env=used, installer=installer)
        self.assert_no_traceback(result)
        return result

    def assert_done(self, result: support.Result) -> None:
        self.assertEqual(result.code, support.EXIT_OK, result.describe())

    def assert_refused(self, result: support.Result, *texts: str) -> None:
        self.assertEqual(result.code, support.EXIT_BLOCKED, result.describe())
        for text in texts:
            self.assertIn(text, " ".join(result.out.split()))


class InstallTests(InstallerCase):
    def test_install_links_every_detected_platform_and_checks_the_result(self) -> None:
        result = self.do()

        self.assert_done(result)
        for entry in (self.claude, self.shared):
            self.assertTrue(entry.is_symlink())
            self.assertEqual(entry.resolve(), self.skill)
            launched = self.box.run("selfcheck", launcher=entry / "ijos.py")
            self.assert_status(launched, support.VERIFIED)
        self.assertIn("Claude Code: /ijos", result.out)
        self.assertIn("OpenAI Codex CLI: $ijos", result.out)
        registration = json.loads(self.box.read(support.REGISTRATION))
        self.assertEqual(registration["canonical_root"], str(self.box.repo))
        self.assertEqual(registration["repository_id"], "ijos")
        self.assertTrue(Path(registration["python"]).is_file())
        self.assertEqual(self.box.git("status", "--porcelain"), "", "nothing tracked changed")

    def test_install_is_idempotent(self) -> None:
        self.assert_done(self.do())
        home, registration = tree(self.box.home), self.box.read(support.REGISTRATION)

        again = self.do("install")

        self.assert_done(again)
        self.assertIn("already linked", again.out)
        self.assertEqual(tree(self.box.home), home)
        self.assertEqual(self.box.read(support.REGISTRATION), registration)

    def test_one_entry_point_serves_codex_and_antigravity(self) -> None:
        self.assert_done(self.do(env=self.env("codex", "agy")))

        self.assertEqual(
            sorted(tree(self.box.home)), [".agents", ".agents/skills", str(SHARED_ENTRY)]
        )

    def test_only_the_named_platform_is_linked(self) -> None:
        self.assert_done(self.do("--platform", "claude"))

        self.assertTrue(self.claude.is_symlink())
        self.assertFalse(self.shared.is_symlink())

    def test_a_named_platform_needs_no_command_on_the_path(self) -> None:
        result = self.do("--platform", "antigravity", env=self.env())

        self.assert_done(result)
        self.assertEqual(self.shared.resolve(), self.skill)
        self.assertIn("'agy' is not on PATH", result.out)

    def test_without_any_platform_nothing_is_changed(self) -> None:
        self.assert_refused(self.do(env=self.env()), "no supported agent platform", "--platform")

        self.assertEqual(tree(self.box.home), {})
        self.assertFalse(self.box.path(support.REGISTRATION).exists())

    def test_a_relocated_claude_directory_is_respected(self) -> None:
        moved = self.box.root / "moved claude"

        self.assert_done(
            self.do("--platform", "claude", env=self.env("claude", CLAUDE_CONFIG_DIR=str(moved)))
        )

        self.assertEqual((moved / "skills" / "ijos").resolve(), self.skill)
        self.assertEqual(tree(self.box.home), {})

    def test_another_skill_of_the_same_name_stops_the_installation_before_any_change(self) -> None:
        self.shared.mkdir(parents=True)
        (self.shared / "SKILL.md").write_text("another skill\n", encoding="utf-8")
        before = tree(self.box.home)
        for options in ((), ("--force",)):
            with self.subTest(options=options):
                result = self.do(*options)

                self.assert_refused(result, "nothing was changed", str(SHARED_ENTRY))
                self.assertEqual(tree(self.box.home), before)
                self.assertFalse(self.box.path(support.REGISTRATION).exists())

    def test_a_link_to_another_installation_is_replaced_only_with_force(self) -> None:
        other = self.box.root / "another installation"
        other.mkdir()
        self.claude.parent.mkdir(parents=True)
        self.claude.symlink_to(other, target_is_directory=True)

        self.assert_refused(self.do("--platform", "claude"), str(other), "--force")
        self.assertEqual(self.claude.resolve(), other)

        self.assert_done(self.do("--platform", "claude", "--force"))
        self.assertEqual(self.claude.resolve(), self.skill)
        self.assertTrue(other.is_dir(), "the other installation is left alone")

    def test_unrelated_skills_are_untouched(self) -> None:
        for entry in (self.claude, self.shared):
            other = entry.parent / "another-skill"
            other.mkdir(parents=True)
            (other / "SKILL.md").write_text("unrelated\n", encoding="utf-8")
        before = tree(self.box.home)

        self.assert_done(self.do())
        self.assert_done(self.do("uninstall"))

        self.assertEqual(tree(self.box.home), before)

    def test_what_is_not_a_complete_clone_is_refused(self) -> None:
        box = self.box

        def another_history() -> None:
            shutil.rmtree(box.repo / ".git")
            box.git("init", "-q", "-b", "main")
            box.commit("chore: a re-created history")

        def another_identity() -> None:
            manifest = box.manifest()
            manifest["repository"]["id"] = "another-project"
            box.write_manifest(manifest)

        defects: tuple[tuple[str, Callable[[], None], str], ...] = (
            ("another identity", another_identity, "another-project"),
            ("another history", another_history, "root commit"),
            ("a downloaded archive", lambda: shutil.rmtree(box.repo / ".git"), "git clone"),
        )
        for label, defect, text in defects:
            with self.subTest(defect=label):
                defect()

                self.assert_refused(self.do(), text)
                self.assertEqual(tree(box.home), {})
                self.assertFalse(box.path(support.REGISTRATION).exists())

    def test_a_shallow_clone_is_refused_with_the_remedy(self) -> None:
        clone = self.box.root / "shallow"
        source = self.box.repo.as_uri()
        self.box.git("clone", "-q", "--depth", "1", source, str(clone), cwd=self.box.root)

        self.assert_refused(self.do(root=clone), "shallow clone", "git fetch --unshallow")

        self.box.git("fetch", "-q", "--unshallow", cwd=clone)
        self.assert_done(self.do(root=clone))

    def test_a_computer_without_git_is_told_so_and_nothing_is_changed(self) -> None:
        empty = self.box.root / "empty bin"
        empty.mkdir()

        result = self.do("--platform", "claude", env={**self.env(), "PATH": str(empty)})

        self.assert_refused(result, "git is not installed", "Install git")
        self.assertEqual(tree(self.box.home), {})
        self.assertFalse(self.box.path(support.REGISTRATION).exists())

    def test_a_clone_at_a_path_with_spaces_and_non_latin_letters_works(self) -> None:
        box = self.box
        clone = box.root / "پژوهش و ابزار" / "IJOS copy"
        clone.parent.mkdir()
        box.git("clone", "-q", str(box.repo), str(clone), cwd=box.root)

        self.assert_done(self.do(root=clone))

        project = box.root / "پرونده الف"
        project.mkdir()
        launcher = self.claude / "ijos.py"
        result = box.run(
            *("warmup", "--mode", "new", "--project", str(project)),
            *("--workspace", support.WORKSPACE_NAME),
            launcher=launcher,
        )
        self.assert_status(result, PENDING)
        self.assertIn(str(clone / support.PROCESS), result.out)
        self.assertNotIn(str(box.repo) + "/", result.out, "the other copy is not used")

    def test_an_installation_that_was_moved_is_repaired_by_installing_again(self) -> None:
        self.assert_done(self.do())
        moved = self.box.root / "moved installation"
        self.box.repo.rename(moved)
        self.box.repo.mkdir()
        launcher = moved / "Agents" / "ijos-agent" / "skill" / "ijos.py"
        self.assert_blocked(self.box.run("selfcheck", launcher=launcher), failed=["R4"])

        self.assert_refused(self.do(root=moved), "--force")
        self.assert_done(self.do("--force", root=moved))

        self.assertEqual(self.claude.resolve(), moved / "Agents" / "ijos-agent" / "skill")

    def test_usage_errors_change_nothing(self) -> None:
        for arguments in (
            ("frobnicate",),
            ("--platform", "another"),
            ("check", "--force"),
            ("history",),
        ):
            with self.subTest(arguments=arguments):
                self.assertEqual(self.do(*arguments).code, support.EXIT_USAGE)
        self.assertEqual(tree(self.box.home), {})


class CheckAndRemovalTests(InstallerCase):
    def test_check_reports_each_defect_and_changes_nothing(self) -> None:
        box = self.box
        self.assert_refused(self.do("check"), "R4", "no platform is linked")
        self.assertFalse(box.path(support.REGISTRATION).exists())
        self.assert_done(self.do())
        self.assert_done(self.do("check"))

        box.fail_conformance()
        self.assert_refused(self.do("check"), "D4")
        box.remove(support.CONFORMANCE_FAIL_MARKER)

        hiding = box.home / ".gemini" / "config" / "skills" / "ijos"
        hiding.mkdir(parents=True)
        self.assert_refused(self.do("check"), "takes precedence")
        hiding.rmdir()

        before = tree(box.home)
        self.assert_done(self.do("check"))
        self.assertEqual(tree(box.home), before)

    def test_version_names_the_release_the_revision_and_the_agent(self) -> None:
        box = self.box

        box.git("tag", "-d", RELEASE)
        between = self.do("version")
        box.git("tag", RELEASE)
        released = self.do("version")
        launched = box.run("--version")
        box.append(support.CHANGELOG, "A local change.")
        changed = self.do("version")

        self.assertIn("Release: none", between.out)
        for text in ("IJOS 0.5.0", f"Release: {RELEASE}", f"Revision: {box.head}"):
            self.assertIn(text, released.out)
        self.assertIn("Agent: ijos-agent 2.1.0", released.out)
        self.assertIn(str(box.repo), released.out)
        self.assertEqual(launched.out, released.out)
        self.assertIn("with local changes", changed.out)

    def test_uninstall_removes_only_what_the_installer_made(self) -> None:
        box = self.box
        self.assert_done(self.do())
        self.assert_done(self.do("config"))
        configuration = tree(box.home / ".config")

        self.assert_done(self.do("uninstall", "--platform", "claude"))
        self.assertFalse(self.claude.is_symlink())
        self.assertTrue(self.shared.is_symlink())
        self.assertTrue(box.path(support.REGISTRATION).is_file(), "still used by a platform")

        self.assert_done(self.do("uninstall"))
        self.assertFalse(self.shared.is_symlink())
        self.assertFalse(box.path(support.REGISTRATION).exists())
        self.assertEqual(tree(box.home / ".config"), configuration)
        self.assertEqual(box.git("status", "--porcelain"), "")
        self.assertTrue(self.skill.is_dir(), "the installation folder is the user's to delete")
        self.assert_done(self.do("uninstall"))

    def test_uninstall_leaves_foreign_entries_alone(self) -> None:
        other = self.box.root / "another installation"
        other.mkdir()
        self.claude.parent.mkdir(parents=True)
        self.claude.symlink_to(other, target_is_directory=True)
        self.shared.mkdir(parents=True)
        (self.shared / "SKILL.md").write_text("another skill\n", encoding="utf-8")
        before = tree(self.box.home)

        self.assert_done(self.do("uninstall"))

        self.assertEqual(tree(self.box.home), before)


class UpdateTests(InstallerCase):
    """Updates move between releases, on request, and undo themselves on failure."""

    def setUp(self) -> None:
        super().setUp()
        box = self.box
        self.clone = box.root / "installation"
        box.git("clone", "-q", "--branch", RELEASE, str(box.repo), str(self.clone), cwd=box.root)
        self.assert_done(self.do(root=self.clone))
        self.installed = self.revision()

    def revision(self) -> str:
        return self.box.git("rev-parse", "HEAD", cwd=self.clone)

    def publish(self, tag: str, *, failing: bool = False) -> str:
        """A new release upstream, with a changed Skill."""
        box = self.box
        version, previous = tag.removeprefix("v"), box.declared_version()
        for relative, form in (
            (support.GOVERNING, "Repository version v{}"),
            (support.PROCESS, "**Version:** {}"),
            (support.CHANGELOG, "## [{}]"),
            (support.RUN_STATE_TEMPLATE, '"ijos_version": "{}"'),
        ):
            box.replace(relative, form.format(previous), form.format(version))
        box.set_protocol(version)
        box.append(support.DISCOVERY, f"A rule of release {version}.")
        if failing:
            box.fail_conformance()
        return box.commit(f"feat: release {version}")

    def test_update_without_a_target_only_lists_the_releases(self) -> None:
        self.publish(NEXT_RELEASE)

        result = self.do("update", root=self.clone)

        self.assert_done(result)
        self.assertIn(f"installed: {RELEASE}", result.out)
        self.assertIn(f"available: {RELEASE}, {NEXT_RELEASE}", result.out)
        self.assertIn("update --to 0.5.2", result.out)
        self.assertEqual(self.revision(), self.installed)

    def test_update_moves_the_installation_and_keeps_runs_and_configuration(self) -> None:
        box = self.box
        self.assert_done(self.do("config", root=self.clone))
        configuration = tree(box.home / ".config")
        launcher = self.claude / "ijos.py"
        project = box.project()
        workspace = box.workspace(project)
        warmup = ("warmup", "--mode", "new", "--project", str(project), "--workspace")
        self.assert_status(box.run(*warmup, support.WORKSPACE_NAME, launcher=launcher), PENDING)
        attest = ("attest", "--workspace", str(workspace), "--product", "ARTICLE")
        self.assert_status(
            box.run(*attest, launcher=launcher, stdin=box.answers(workspace)), AUTHORIZED
        )
        commit = self.publish(NEXT_RELEASE)

        result = self.do("update", "--to", "0.5.2", root=self.clone)

        self.assert_done(result)
        self.assertEqual(self.revision(), commit)
        self.assertIn("IJOS 0.5.2", box.run("--version", launcher=launcher).out)
        self.assertEqual(tree(box.home / ".config"), configuration)
        gate = ("gate", "--workspace", str(workspace), "--stage", "RESEARCH")
        continued = box.run(*gate, launcher=launcher)
        # The governing file and the protocol always apply as they are installed, so only they
        # are read again.
        self.assert_status(continued, PENDING)
        self.assertEqual(
            {file for file, *_rest in box.challenged_lines(workspace)},
            {support.GOVERNING, support.PROTOCOL},
        )
        answered = box.run(
            *("attest", "--workspace", str(workspace)),
            launcher=launcher,
            stdin=box.answers(workspace),
        )
        self.assert_status(answered, AUTHORIZED)
        self.assertIn("under IJOS 0.5.0", answered.out)
        binding = box.state(workspace)["binding"]
        self.assertEqual((binding["commit"], binding["source"]), (self.installed, "snapshot"))

        self.assert_done(self.do("update", "--to", "v0.5.0", root=self.clone))
        self.assertEqual(self.revision(), self.installed)

    def test_a_release_that_fails_its_check_is_undone(self) -> None:
        self.publish(FAILING_RELEASE, failing=True)

        result = self.do("update", "--to", "0.5.3", root=self.clone)

        self.assert_refused(result, "D4", "The installation is unchanged")
        self.assertEqual(self.revision(), self.installed)
        self.assert_done(self.do("check", root=self.clone))

    def test_an_installation_on_a_branch_returns_to_it(self) -> None:
        self.box.git("checkout", "-q", "-b", "local", cwd=self.clone)
        self.publish(FAILING_RELEASE, failing=True)

        self.do("update", "--to", "0.5.3", root=self.clone)

        self.assertEqual(self.box.git("branch", "--show-current", cwd=self.clone), "local")

    def test_updates_that_cannot_be_trusted_are_refused(self) -> None:
        box = self.box
        foreign = box.root / "foreign"
        foreign.mkdir()
        box.git("init", "-q", "-b", "main", cwd=foreign)
        box.git("commit", "-q", "--allow-empty", "-m", "chore: another history", cwd=foreign)
        box.git("fetch", "-q", str(foreign), "main:refs/tags/v0.5.9", cwd=self.clone)

        for target, text in (
            ("0.5.9", "does not belong to the canonical history"),
            ("0.9.0", "there is no release v0.9.0"),
            ("main", "is not a release number"),
        ):
            with self.subTest(target=target):
                self.assert_refused(self.do("update", "--to", target, root=self.clone), text)
                self.assertEqual(self.revision(), self.installed)

        self.publish(NEXT_RELEASE)
        changed = self.clone / support.WRITING
        changed.write_text(changed.read_text("utf-8") + "A local edit.\n", encoding="utf-8")
        self.assert_refused(self.do("update", "--to", "0.5.2", root=self.clone), "were changed")
        self.assertEqual(self.revision(), self.installed)
        self.assertIn("A local edit.", changed.read_text("utf-8"))

    def test_an_unreachable_remote_leaves_the_installation_unchanged(self) -> None:
        gone = str(self.box.root / "gone")
        self.box.git("remote", "set-url", "origin", gone, cwd=self.clone)

        result = self.do("update", root=self.clone)

        self.assert_refused(result, "fetching the releases failed", "unchanged")
        self.assertEqual(self.revision(), self.installed)

"""Automatic release synchronization at Warm-up (SPECIFICATION section 7).

A new investigation asks the release source for the newest approved release, installs it
after verifying it, and starts as that release. Every test uses an installation cloned from
a synthetic release source in a temporary folder. `git` is a wrapper that logs each call and
can act out one failure; everything else is the real program.
"""

from __future__ import annotations

import fcntl
import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from tests import support
from tests.support import AUTHORIZED, BLOCKED, PENDING, VERIFIED, Result, Sandbox, SyntheticCase
from tests.test_installer import tree

INSTALLED = "v0.5.0"
NEXT = "0.5.2"
REPORT_MODULE = "Agents/ijos-agent/ijos_warmup/report.py"
REPORT_TITLE = "IJOS Warm-up report"
REMOTE_COMMANDS = frozenset({"ls-remote", "fetch"})
READING_COMMANDS = frozenset(
    {
        *("rev-parse", "rev-list", "ls-files", "status", "show", "tag", "remote", "diff"),
        *("merge-base", "symbolic-ref"),
    }
)
CHANGING_COMMANDS = frozenset({"clone", "checkout", "reset"})
# Acts out what the file `act` says before it hands over to the real git.
GIT_WRAPPER = """\
#!/bin/sh
{{ printf '%s\\t' "$PWD" "$@"; echo; }} >> "{log}"
skip=
for word in "$@"; do
  if [ -n "$skip" ]; then skip=; continue; fi
  case "$word" in -c) skip=1 ;; *) command=$word; break ;; esac
done
target=
for word in "$@"; do target=$word; done
real="{git}"
[ -f "{act}" ] && . "{act}"
exec "$real" "$@"
"""


class SynchronizationCase(SyntheticCase):
    """An installation of release 0.5.0 whose release source can publish newer ones."""

    def setUp(self) -> None:
        self.box = Sandbox(register=False)
        self.addCleanup(self.box.destroy)
        self.log = self.box.root / "git.log"
        self.act = self.box.root / "act"
        programs = self.box.root / "programs"
        programs.mkdir()
        for name, text in (
            (
                "git",
                GIT_WRAPPER.format(log=self.log, act=self.act, git=self.box.git_executable),
            ),
            ("claude", "#!/bin/sh\nexit 1\n"),
        ):
            (programs / name).write_text(text, encoding="utf-8")
            (programs / name).chmod(0o755)
        self.environment = self.box.environment(PATH=f"{programs}:/usr/bin:/bin")
        self.home = self.install(self.box.root / "installation")
        self.first = self.revision()
        self.launcher = self.box.home / ".claude" / "skills" / "ijos" / "ijos.py"

    # -- the release source --------------------------------------------------- #

    def install(self, folder: Path) -> Path:
        box = self.box
        box.git("clone", "-q", "--branch", INSTALLED, str(box.releases), str(folder), cwd=box.root)
        box.git("remote", "set-url", "origin", support.RELEASE_SOURCE, cwd=folder)
        done = box.install(env=self.environment, installer=folder / "install.py")
        self.assertEqual(done.code, support.EXIT_OK, done.describe())
        return folder

    def declare(self, version: str) -> None:
        """Change every version statement, a rule of Skill 01, the protocol and the program."""
        box = self.box
        previous = box.declared_version()
        for relative, form in (
            (support.GOVERNING, "Repository version v{}"),
            (support.PROCESS, "**Version:** {}"),
            (support.CHANGELOG, "## [{}]"),
            (support.RUN_STATE_TEMPLATE, '"ijos_version": "{}"'),
        ):
            box.replace(relative, form.format(previous), form.format(version))
        box.set_protocol(version)
        box.append(support.PROTOCOL, f"A protocol rule of release {version}.")
        box.append(support.DISCOVERY, f"A rule of release {version}.")
        module = re.sub(
            rf'"{REPORT_TITLE}[^"]*"', f'"{REPORT_TITLE} ({version})"', box.read(REPORT_MODULE)
        )
        box.write(REPORT_MODULE, module)

    def release(self, version: str) -> str:
        self.declare(version)
        return self.box.commit(f"feat: release {version}")

    def failing_release(self, version: str) -> str:
        """A published release whose conformance suite fails."""
        self.declare(version)
        self.box.fail_conformance()
        commit = self.box.commit(f"feat: broken release {version}")
        self.box.remove(support.CONFORMANCE_FAIL_MARKER)
        return commit

    # -- the installation ----------------------------------------------------- #

    def revision(self) -> str:
        return self.box.git("rev-parse", "HEAD", cwd=self.home)

    def status(self) -> str:
        return self.box.git("status", "--porcelain", cwd=self.home)

    def run_ijos(self, *arguments: str, stdin: str | None = None, **extra: str) -> Result:
        """Run the launcher through the entry point of the platform."""
        env = {**self.environment, **extra}
        return self.box.run(*arguments, stdin=stdin, env=env, launcher=self.launcher)

    def new_arguments(self, name: str, *extra: str, protocol: str | None = "0.5.0") -> list[str]:
        """The command of a session that was started with the protocol of a release."""
        named = ["--protocol", protocol] if protocol is not None else []
        project = str(self.box.project(name))
        place = ["--project", project, "--workspace", support.WORKSPACE_NAME]
        return ["warmup", "--mode", "new", *named, *place, *extra]

    def new(self, name: str, *extra: str, **options: Any) -> Result:
        return self.run_ijos(*self.new_arguments(name, *extra, **options))

    def workspace(self, name: str) -> Path:
        return self.box.root / name / support.WORKSPACE_NAME

    def resume(self, name: str, protocol: str = "0.5.0") -> Result:
        project = str(self.box.root / name)
        return self.run_ijos(
            *("warmup", "--mode", "resume", "--protocol", protocol, "--project", project)
        )

    def authorize(self, workspace: Path) -> Result:
        """Answer the open challenge; a new run declares its product with the answers."""
        undecided = self.box.state(workspace)["output"]["product_type"] is None
        product = ["--product", "ARTICLE"] if undecided else []
        result = self.run_ijos(
            *("attest", "--workspace", str(workspace), *product),
            stdin=self.box.answers(workspace),
        )
        self.assert_status(result, AUTHORIZED)
        return result

    def gate(self, workspace: Path, stage: str = "RESEARCH") -> Result:
        return self.run_ijos("gate", "--workspace", str(workspace), "--stage", stage)

    def found(self, name: str) -> dict[str, Any]:
        """The release check in the record of the latest Warm-up."""
        return self.box.record(self.workspace(name))["release_check"]

    # -- the calls of git ----------------------------------------------------- #

    def forget_calls(self) -> None:
        self.log.unlink(missing_ok=True)

    def calls(self) -> list[list[str]]:
        """Every git call since the last `forget_calls`, without the folder and `-c` options."""
        found: list[list[str]] = []
        lines = self.log.read_text(encoding="utf-8").splitlines() if self.log.exists() else []
        for line in lines:
            words = line.split("\t")[1:-1]
            while words[:1] == ["-c"]:
                words = words[2:]
            found.append(words)
        return found

    def remote_calls(self) -> list[list[str]]:
        return [words for words in self.calls() if words[0] in REMOTE_COMMANDS]

    def pretend(self, script: str) -> None:
        self.act.write_text(script, encoding="utf-8")

    def pretend_failure(self, command: str, message: str) -> None:
        self.pretend(f'[ "$command" = {command} ] && {{ echo "{message}" >&2; exit 128; }}\n')

    # -- assertions ----------------------------------------------------------- #

    def assert_started_as(self, name: str, version: str, commit: str) -> None:
        """The run, the record, the files and the installation are of one release."""
        workspace = self.workspace(name)
        state, record = self.box.state(workspace), self.box.record(workspace)
        self.assertEqual(self.revision(), commit)
        self.assertEqual(self.status(), "")
        binding = state["binding"]
        self.assertEqual((binding["ijos_version"], binding["commit"]), (version, commit))
        self.assertEqual(binding["source"], "worktree")
        for path, meta in binding["files"].items():
            self.assertEqual(meta["sha256"], support.file_sha256(self.home / path), path)
        self.assertEqual(record["repository"]["head"], commit)
        self.assertEqual(record["repository"]["release"], f"v{version}")
        self.assertEqual(record["ijos_version"]["declared"], version)
        self.assertEqual(record["release_check"]["installed"], f"v{version}")
        self.assertEqual(record["release_check"]["commit"], commit)

    def assert_kept(self, result: Result, name: str, outcome: str, *texts: str) -> None:
        """The run starts with the installed release, and nobody is told it is the newest."""
        self.assert_status(result, PENDING)
        self.assert_started_as(name, "0.5.0", self.first)
        self.assertEqual(result.check_statuses().get("R7"), "WARN")
        found = self.found(name)
        self.assertEqual(found["result"], outcome)
        self.assertIn("the last verified installation", found["notice"])
        for text in texts:
            self.assertIn(text, found["notice"])
        self.assertNotIn("is the newest release", result.out)
        authorized = self.authorize(self.workspace(name))
        self.assertIn(f"Tell the owner now: {found['notice']}", authorized.lines)


class NewestReleaseTests(SynchronizationCase):
    """Which release a new investigation starts from."""

    def test_the_installed_release_stays_when_there_is_no_newer_one(self) -> None:
        self.forget_calls()

        result = self.new("Subject A")

        self.assert_status(result, PENDING)
        self.assert_started_as("Subject A", "0.5.0", self.first)
        found = self.found("Subject A")
        self.assertEqual((found["result"], found["newest"]), ("NEWEST", INSTALLED))
        self.assertEqual(found["notice"], "")
        self.assertIn("Release check: this is the newest release", result.out)
        asked = ["ls-remote", "origin", "refs/heads/main", "refs/tags/v*"]
        self.assertEqual(self.remote_calls(), [asked], "nothing is downloaded")
        self.assertNotIn("Tell the owner now", self.authorize(self.workspace("Subject A")).out)

    def test_a_newer_release_is_installed_and_runs_the_new_investigation(self) -> None:
        commit = self.release(NEXT)

        result = self.new("Subject A")

        self.assert_status(result, PENDING)
        self.assert_started_as("Subject A", NEXT, commit)
        found = self.found("Subject A")
        self.assertEqual((found["result"], found["updated_from"]), ("UPDATED", INSTALLED))
        self.assertIn(f"{REPORT_TITLE} ({NEXT})", result.lines, "the new program wrote this")
        authorized = self.authorize(self.workspace("Subject A"))
        self.assertIn(f"IJOS was updated from {INSTALLED} to v{NEXT}", authorized.out)
        self.assertIn(f"under IJOS {NEXT} (commit {commit[:7]})", authorized.out)
        self.assertFalse((self.home / "Agents/ijos-agent/local/update.json").exists())
        self.assert_status(self.run_ijos("selfcheck"), VERIFIED)

        again = self.new("Company One", protocol=NEXT)
        self.assert_status(again, PENDING)
        self.assertEqual(self.found("Company One")["result"], "NEWEST")

    def test_versions_are_compared_as_numbers(self) -> None:
        self.release("0.5.9")
        commit = self.release("0.5.10")

        self.assert_status(self.new("Subject A"), PENDING)

        self.assert_started_as("Subject A", "0.5.10", commit)

    def test_only_a_release_tag_on_the_main_branch_is_approved(self) -> None:
        box = self.box
        box.git("checkout", "-q", "-b", "experiment")
        self.declare("0.5.9")
        box.commit("feat: an experiment", publish=False)
        box.git("tag", "v0.5.9")
        box.git("checkout", "-q", "main")
        self.declare("0.5.4")
        box.commit("feat: a development commit without a release tag", publish=False)
        for name in ("v0.5.4-rc.1", "v0.5.4rc1", "v0.5.04", "0.5.4", "nightly"):
            box.git("tag", name)
        refs = ("+main:refs/heads/main", "+experiment:refs/heads/experiment")
        box.git("fetch", "-q", str(box.repo), *refs, "+refs/tags/*:refs/tags/*", cwd=box.releases)

        result = self.new("Subject A")

        self.assert_status(result, PENDING)
        self.assert_started_as("Subject A", "0.5.0", self.first)
        found = self.found("Subject A")
        self.assertEqual(found["result"], "NEWEST")
        self.assertEqual([entry["release"] for entry in found["rejected"]], ["v0.5.9"])

    def test_an_installation_on_a_branch_is_updated_as_well(self) -> None:
        self.box.git("checkout", "-q", "main", cwd=self.home)
        commit = self.release(NEXT)

        self.assert_status(self.new("Subject A"), PENDING)

        self.assert_started_as("Subject A", NEXT, commit)
        self.assertEqual(self.box.git("rev-parse", "main", cwd=self.home), self.first)


class VerificationTests(SynchronizationCase):
    """A release that cannot be verified is never activated."""

    def test_a_release_that_fails_its_own_checks_is_not_installed(self) -> None:
        self.failing_release("0.5.3")
        before = tree(self.home / "Agents")

        result = self.new("Subject A")

        self.assert_kept(result, "Subject A", "NOT_UPDATED", "v0.5.3 failed its check", "D4")
        self.assertEqual(tree(self.home / "Agents"), before)
        self.assertNotIn("0.5.3", self.run_ijos("--version").out)

    def test_the_newest_release_that_can_be_verified_is_used(self) -> None:
        commit = self.release(NEXT)
        self.failing_release("0.5.3")

        result = self.new("Subject A")

        self.assert_status(result, PENDING)
        self.assert_started_as("Subject A", NEXT, commit)
        found = self.found("Subject A")
        self.assertEqual((found["result"], found["newest"]), ("NOT_UPDATED", "v0.5.3"))
        self.assertIn(f"This investigation uses v{NEXT}", found["notice"])
        self.assertIn(f"IJOS was updated to it from {INSTALLED}", found["notice"])

    def test_a_release_that_is_not_what_it_says_is_refused(self) -> None:
        box = self.box
        cases = {
            "declares version 0.5.0": lambda: None,
            "names another release source": self._another_source,
            "lacks Agents/ijos-agent/skill/ijos.py": self._no_launcher,
        }
        start = box.head
        for number, (reason, change) in enumerate(cases.items(), start=4):
            with self.subTest(reason=reason):
                name = f"Subject {number}"
                box.git("reset", "-q", "--hard", start)
                change()
                box.git("add", "-A")
                box.git("commit", "-q", "--allow-empty", "-m", "feat: an invalid release")
                box.git("tag", f"v0.5.{number}")
                refs = (
                    "+HEAD:refs/heads/main",
                    f"+refs/tags/v0.5.{number}:refs/tags/v0.5.{number}",
                )
                box.git("fetch", "-q", str(box.repo), *refs, cwd=box.releases)

                self.assert_kept(self.new(name), name, "NOT_UPDATED", reason)

                box.git("tag", "-d", f"v0.5.{number}", cwd=box.releases)

    def _another_source(self) -> None:
        self.declare("0.5.5")
        manifest = self.box.manifest()
        manifest["repository"]["release_source"] = "../elsewhere.git"
        self.box.write_manifest(manifest)

    def _no_launcher(self) -> None:
        self.declare("0.5.6")
        self.box.remove("Agents/ijos-agent/skill/ijos.py")

    def test_a_release_of_another_history_is_refused(self) -> None:
        box = self.box
        self.declare("0.5.7")
        box.git("checkout", "-q", "--orphan", "other")
        box.git("add", "-A")
        box.git("commit", "-q", "-m", "chore: another history")
        box.git("tag", "v0.5.7")
        refs = ("+HEAD:refs/heads/main", "+refs/tags/v0.5.7:refs/tags/v0.5.7")
        box.git("fetch", "-q", str(box.repo), *refs, cwd=box.releases)

        result = self.new("Subject A")

        self.assert_kept(
            result, "Subject A", "NOT_UPDATED", "does not belong to the canonical history"
        )

    def test_a_local_tag_never_stands_for_a_release_of_the_source(self) -> None:
        self.release(NEXT)
        self.box.git("tag", f"v{NEXT}", self.first, cwd=self.home)

        result = self.new("Subject A")

        self.assert_blocked(result, failed=["R7"])
        self.assertIn(f"v{NEXT} of this installation is not a release on GitHub", result.out)
        self.assertEqual(self.revision(), self.first)


class FailureTests(SynchronizationCase):
    """What happens when the release source or the update fails."""

    def test_an_unreachable_or_refusing_source_is_reported_and_never_called_up_to_date(
        self,
    ) -> None:
        self.release(NEXT)
        address = "https://user:synthetic-word@github.com/example/IJOS.git/"
        cases = {
            f"fatal: unable to access '{address}': Could not resolve host: github.com": (
                "GitHub could not be reached"
            ),
            f"fatal: unable to access '{address}': Operation timed out": (
                "GitHub could not be reached"
            ),
            f"fatal: Authentication failed for '{address}'": "did not accept git's sign-in",
            "fatal: could not read Username for 'https://github.com': terminal prompts disabled": (
                "did not accept git's sign-in"
            ),
            f"remote: Repository not found.\nfatal: repository '{address}' not found": (
                "was not found with git's GitHub account, or access was denied"
            ),
            "fatal: Could not read from remote repository.\n\nPlease make sure you have the "
            "correct access rights\nand the repository exists.": (
                "failed: fatal: Could not read from remote repository. This investigation"
            ),
            f"fatal: unexpected answer from '{address}'": "unexpected answer from",
        }
        for number, (message, meaning) in enumerate(cases.items()):
            with self.subTest(message=message):
                self.pretend_failure("ls-remote", message)
                name = f"Subject {number}"

                result = self.new(name)

                self.assert_kept(result, name, "NOT_CHECKED", "no release check was made", meaning)
                self.assertIn("Release check: NOT DONE; a newer release may exist", result.out)
                self.assertNotIn("synthetic-word", result.out)

    def test_an_installation_without_the_authoritative_source_is_not_checked(self) -> None:
        self.release(NEXT)
        for number, change in enumerate(
            (("set-url", "origin", str(self.box.root / "other.git")), ("remove", "origin"))
        ):
            with self.subTest(change=change[0]):
                self.box.git("remote", *change, cwd=self.home)
                self.forget_calls()
                name = f"Subject {number}"

                result = self.new(name)

                self.assert_kept(
                    result, name, "NOT_CHECKED", f"releases come only from {support.RELEASE_SOURCE}"
                )
                self.assertEqual(self.remote_calls(), [])

    def test_a_failed_download_keeps_the_installed_release(self) -> None:
        self.release(NEXT)
        self.pretend_failure("fetch", "fatal: early EOF")

        result = self.new("Subject A")

        self.assert_kept(result, "Subject A", "NOT_UPDATED", f"v{NEXT}", "early EOF")

    def test_a_checkout_that_fails_is_undone(self) -> None:
        self.release(NEXT)
        half = self._half_checkout("exit 1")
        self.pretend(half)

        result = self.new("Subject A")

        self.assert_kept(result, "Subject A", "NOT_UPDATED", f"installing v{NEXT} failed")

    def _half_checkout(self, end: str) -> str:
        """The installation gets a part of the new files and git's lock, then `end` happens."""
        return (
            f'if [ "$command" = checkout ] && [ "$PWD" = "{self.home}" ]; then\n'
            f'  "$real" show "$target:{support.DISCOVERY}" > "{support.DISCOVERY}"\n'
            f'  "$real" show "$target:{REPORT_MODULE}" | head -c 700 > "{REPORT_MODULE}"\n'
            f'  "$real" show "$target:{support.GOVERNING}" > /dev/null; rm "{support.GOVERNING}"\n'
            f"  : > .git/index.lock\n  {end}\nfi\n"
        )

    def test_an_interrupted_update_is_undone_by_the_next_command(self) -> None:
        workspace = self.workspace("Company One")
        self.assert_status(self.new("Company One"), PENDING)
        self.authorize(workspace)
        commit = self.release(NEXT)
        late = (
            f'if [ "$command" = checkout ] && [ "$PWD" = "{self.home}" ]; then\n'
            '  "$real" read-tree -u --reset "$target"; kill -9 $PPID; exit 1\nfi\n'
        )
        journal = self.home / "Agents/ijos-agent/local/update.json"
        for moment, script in (("early", self._half_checkout("kill -9 $PPID")), ("late", late)):
            for number, command in enumerate(
                (
                    ("--version",),
                    ("gate", "--workspace", str(workspace), "--stage", "RESEARCH"),
                )
            ):
                with self.subTest(moment=moment, command=command[0]):
                    self.pretend(script)
                    killed = self.new(f"Subject {moment} {number}")
                    self.assertNotIn(killed.code, (0, 2, 64), "the command was killed")
                    self.assertFalse(self.workspace(f"Subject {moment} {number}").exists())
                    self.assertTrue(journal.exists())
                    self.assertNotEqual(self.status(), "")
                    self.act.unlink()

                    result = self.run_ijos(*command)

                    self.assertEqual(result.code, support.EXIT_OK, result.describe())
                    self.assertFalse(journal.exists())
                    self.assertEqual((self.revision(), self.status()), (self.first, ""))

        self.assert_status(self.new("Subject A"), PENDING)
        self.assert_started_as("Subject A", NEXT, commit)

    def test_an_interrupted_update_never_overwrites_a_change_of_the_user(self) -> None:
        self.release(NEXT)
        self.pretend(self._half_checkout("kill -9 $PPID"))
        self.new("Subject A")
        self.act.unlink()
        changed = self.home / support.WRITING
        changed.write_text("A text of the user.\n", encoding="utf-8")

        for command in (["selfcheck"], self.new_arguments("Subject A")):
            with self.subTest(command=command[0]):
                result = self.run_ijos(*command)

                self.assert_blocked(result)
                self.assertIn(support.WRITING, result.out)
                self.assertEqual(changed.read_text(encoding="utf-8"), "A text of the user.\n")
        self.assertFalse(self.workspace("Subject A").exists())


class LocalChangeTests(SynchronizationCase):
    """An installation that is not an unchanged release starts no new investigation."""

    def test_changed_files_block_a_new_investigation_and_are_kept(self) -> None:
        self.release(NEXT)
        for path, failed in ((REPORT_MODULE, "R7"), (support.DISCOVERY, "V3")):
            with self.subTest(path=path):
                target = self.home / path
                original = target.read_text(encoding="utf-8")
                target.write_text(original + "# a local change\n", encoding="utf-8")
                self.forget_calls()

                result = self.new("Subject A")

                self.assert_blocked(result, failed=[failed])
                self.assertIn(path, result.out)
                self.assertEqual(self.remote_calls(), [])
                self.assertTrue(target.read_text(encoding="utf-8").endswith("# a local change\n"))
                self.assertEqual(self.revision(), self.first)
                target.write_text(original, encoding="utf-8")

    def test_a_local_commit_blocks_a_new_investigation_and_is_kept(self) -> None:
        self.release(NEXT)
        box = self.box
        box.git("checkout", "-q", "-b", "mine", cwd=self.home)
        (self.home / "note.txt").write_text("synthetic\n", encoding="utf-8")
        box.git("add", "-A", cwd=self.home)
        box.git("commit", "-q", "-m", "chore: a local commit", cwd=self.home)
        mine = self.revision()

        result = self.new("Subject A")

        self.assert_blocked(result, failed=["R7"])
        self.assertIn("does not stand on a release", result.out)
        self.assertEqual(self.revision(), mine)

        box.git("tag", "v0.5.8", cwd=self.home)
        tagged = self.new("Subject A")

        self.assert_blocked(tagged, failed=["R7"])
        self.assertIn("v0.5.8 of this installation is not a release on GitHub", tagged.out)
        self.assertEqual(self.revision(), mine)

    def test_an_untracked_file_in_the_way_is_kept(self) -> None:
        self.declare(NEXT)
        self.box.write("Docs/new-document.md", "A document of the new release.\n")
        self.box.commit()
        own = self.home / "Docs/new-document.md"
        own.write_text("A text of the user.\n", encoding="utf-8")

        result = self.new("Subject A")

        self.assertEqual(own.read_text(encoding="utf-8"), "A text of the user.\n")
        self.assertEqual(self.revision(), self.first)
        self.assertNotIn("is the newest release", result.out)
        self.assertNotIn(AUTHORIZED, result.out)


class BindingTests(SynchronizationCase):
    """An investigation keeps the release it was started with."""

    def test_an_existing_investigation_keeps_its_version_after_an_update(self) -> None:
        first = self.workspace("Company One")
        self.assert_status(self.new("Company One"), PENDING)
        self.authorize(first)
        bound = self.box.state(first)["binding"]
        commit = self.release(NEXT)
        self.assert_status(self.new("Subject A"), PENDING)
        self.authorize(self.workspace("Subject A"))
        self.assert_started_as("Subject A", NEXT, commit)
        self.forget_calls()

        gate = self.gate(first)
        self.assert_status(gate, PENDING)
        self.assertEqual(
            self.box.pending_files(first),
            [support.PROTOCOL, support.GOVERNING],
            "the session of this run still follows the earlier protocol",
        )
        self.assertIn("under IJOS 0.5.0", self.authorize(first).out)
        resumed = self.resume("Company One", protocol=NEXT)
        self.assert_status(resumed, PENDING)
        authorized = self.authorize(first)

        self.assertIn(f"under IJOS 0.5.0 (commit {self.first[:7]})", authorized.out)
        state = self.box.state(first)
        self.assertEqual(state["binding"]["files"], bound["files"])
        self.assertEqual(
            (state["binding"]["commit"], state["binding"]["source"]), (self.first, "snapshot")
        )
        self.assertEqual(resumed.check_statuses()["R7"], "SKIP")
        self.assertIsNone(self.box.record(first)["release_check"])
        self.assertEqual(self.remote_calls(), [], "an existing investigation asks nobody")
        rule = f"A rule of release {NEXT}."
        snapshot = self.box.snapshot_path(self.first, support.DISCOVERY)
        self.assertNotIn(rule, snapshot.read_text(encoding="utf-8"))
        self.assertIn(rule, (self.home / support.DISCOVERY).read_text(encoding="utf-8"))

    def test_a_run_that_records_its_version_without_a_binding_is_not_new(self) -> None:
        project = self.box.project("Company One")
        workspace = self.box.existing_run(project, ijos_version="0.5.0")
        self.release(NEXT)
        self.forget_calls()

        result = self.resume("Company One")

        self.assert_status(result, PENDING)
        self.assertEqual(self.box.state(workspace)["binding"]["ijos_version"], "0.5.0")
        self.assertEqual((self.revision(), self.remote_calls()), (self.first, []))

    def test_an_investigation_that_was_never_bound_is_still_new(self) -> None:
        workspace = self.workspace("Subject A")
        workspace.mkdir(parents=True)
        blocked = self.new("Subject A", "--source-folder", "Missing Folder")
        self.assert_blocked(blocked, failed=["P5"])
        commit = self.release(NEXT)

        result = self.resume("Subject A")

        self.assert_status(result, PENDING)
        self.assert_started_as("Subject A", NEXT, commit)

    def test_a_command_that_starts_no_investigation_asks_nobody(self) -> None:
        self.release(NEXT)
        workspace = self.workspace("Company One")
        self.pretend_failure("ls-remote", "fatal: early EOF")
        self.assert_status(self.new("Company One"), PENDING)
        self.authorize(workspace)
        self.act.unlink()
        self.forget_calls()

        self.assert_status(self.gate(workspace), AUTHORIZED)
        self.assert_status(self.resume("Company One"), PENDING)
        self.assert_status(self.run_ijos("selfcheck"), VERIFIED)
        self.run_ijos("--version")
        self.run_ijos("status", "--workspace", str(workspace))
        self.assert_blocked(self.new("Company One"), failed=["P3"])
        self.assert_blocked(self.run_ijos("warmup", "--mode", "new", "--project", "/missing"))

        self.assertEqual(self.remote_calls(), [])
        self.assertEqual(self.revision(), self.first)


class OneReleaseTests(SynchronizationCase):
    """No investigation runs with parts of two releases."""

    def test_a_session_with_an_earlier_protocol_must_read_the_installed_one(self) -> None:
        self.release(NEXT)

        result = self.new("Subject A")

        workspace = self.workspace("Subject A")
        self.assertEqual(self.box.pending_files(workspace)[0], support.PROTOCOL)
        item = self.box.pending_items(workspace)[0]
        self.assertEqual(Path(item["read_path"]), self.home / support.PROTOCOL)
        self.assertIn("belongs to another release of IJOS", result.out)
        others = [
            block
            for block in re.split(r"(?=^@@ )", self.box.answers(workspace), flags=re.MULTILINE)
            if block and support.PROTOCOL not in block
        ]
        partial = self.run_ijos(
            *("attest", "--workspace", str(workspace), "--product", "ARTICLE"),
            stdin="".join(others),
        )
        self.assert_status(partial, PENDING)
        self.assertEqual(self.box.pending_files(workspace), [support.PROTOCOL])
        self.assert_status(self.authorize(workspace), AUTHORIZED)

    def test_only_a_session_with_the_installed_protocol_skips_that_read(self) -> None:
        for number, (protocol, reads) in enumerate(
            (("0.5.0", False), ("0.4.1", True), (None, True), ("the newest", True))
        ):
            with self.subTest(protocol=protocol):
                name = f"Subject {number}"

                self.assert_status(self.new(name, protocol=protocol), PENDING)

                files = self.box.pending_files(self.workspace(name))
                self.assertEqual(support.PROTOCOL in files, reads)

    def test_a_command_never_works_with_files_that_are_being_replaced(self) -> None:
        box = self.box
        box.replace(
            "Agents/ijos-agent/ijos_warmup/startup.py",
            "WAIT_SECONDS: Final[float] = 100.0",
            "WAIT_SECONDS: Final[float] = 0.3",
        )
        box.commit()
        self.home = self.box.root / "second installation"
        (box.home / ".claude" / "skills" / "ijos").unlink()
        self.install(self.home)
        installation = os.open(self.home, os.O_RDONLY)
        self.addCleanup(os.close, installation)
        for kind, refused in (
            (fcntl.LOCK_EX, {"selfcheck", "warmup"}),
            (fcntl.LOCK_SH, {"warmup"}),
        ):
            fcntl.flock(installation, kind)
            for command in (["selfcheck"], self.new_arguments("Subject A")):
                with self.subTest(kind=kind, command=command[0]):
                    result = self.run_ijos(*command)

                    if command[0] in refused:
                        self.assert_usage_error(result)
                        self.assertIn("another IJOS command is still working", result.out)
                        self.assertFalse(self.workspace("Subject A").exists())
                    else:
                        self.assert_status(result, VERIFIED)
        fcntl.flock(installation, fcntl.LOCK_UN)
        self.assert_status(self.new("Subject A"), PENDING)

    def test_warm_ups_at_the_same_time_install_a_release_once(self) -> None:
        running = self.workspace("Company One")
        self.assert_status(self.new("Company One"), PENDING)
        self.authorize(running)
        commit = self.release(NEXT)
        self.forget_calls()
        names = [f"Subject {number}" for number in range(4)]
        gate = ["gate", "--workspace", str(running), "--stage", "RESEARCH"]
        commands = [*(self.new_arguments(name) for name in names), gate]

        started = [self._start(command) for command in commands]
        results = [process.communicate(timeout=170) for process in started]

        for process, (out, err) in zip(started, results, strict=True):
            self.assertEqual(process.returncode, support.EXIT_OK, out + err)
            self.assertNotIn("Traceback", err)
        for name in names:
            self.assert_started_as(name, NEXT, commit)
            self.assertIn(self.found(name)["result"], ("UPDATED", "NEWEST"))
        moved = [words for words in self.calls() if words[0] == "checkout"]
        self.assertEqual(len(moved), 2, "one in the trial copy and one in the installation")
        self.assertEqual(self.box.state(running)["binding"]["commit"], self.first)

    def _start(self, command: Sequence[str]) -> subprocess.Popen[str]:
        return subprocess.Popen(
            [sys.executable, str(self.launcher), *command],
            cwd=self.box.elsewhere,
            env=self.environment,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )


class IndependenceTests(SynchronizationCase):
    """The update needs the installation and its release source, and touches nothing else."""

    def test_the_researcher_configuration_plays_no_part(self) -> None:
        configured = self.box.root / "configuration"
        configured.mkdir()
        for name, title in (
            ("owner-editorial-profile-v1.md", "# Owner Editorial Profile"),
            ("editorial-learning-log.md", "# Editorial Learning Log"),
        ):
            (configured / name).write_text(f"{title}\n\nSynthetic.\n", encoding="utf-8")
        before = tree(configured)
        commit = self.release(NEXT)
        missing = str(self.box.root / "no such folder")

        broken = self.run_ijos(*self.new_arguments("Subject A"), IJOS_CONFIG_DIR=missing)

        # A configuration that cannot be used stops the run, not the update.
        self.assert_blocked(broken, failed=["D5"])
        self.assertEqual(self.revision(), commit)
        good = self.run_ijos(*self.new_arguments("Company One"), IJOS_CONFIG_DIR=str(configured))
        self.assert_status(good, PENDING)
        self.assertEqual(tree(configured), before)

    def test_another_installation_plays_no_part(self) -> None:
        box = self.box
        entry = box.home / ".claude" / "skills" / "ijos"
        entry.unlink()
        older = self.install(box.root / "older installation")
        entry.unlink()
        entry.symlink_to(self.home / "Agents" / "ijos-agent" / "skill", target_is_directory=True)
        before = tree(older)
        commit = self.release(NEXT)

        self.assert_status(self.new("Subject A"), PENDING)

        self.assert_started_as("Subject A", NEXT, commit)
        self.assertEqual(tree(older), before)

    def test_the_source_learns_nothing_and_receives_nothing(self) -> None:
        box = self.box
        commit = self.release(NEXT)
        source = tree(box.releases)
        project = box.project("Subject A")
        folder = project / "Research Material"
        folder.mkdir()
        (folder / "statement.txt").write_text("synthetic\n", encoding="utf-8")
        self.forget_calls()

        self.assert_status(self.new("Subject A"), PENDING)
        self.authorize(self.workspace("Subject A"))
        self.gate(self.workspace("Subject A"))

        self.assertEqual(self.revision(), commit)
        self.assertEqual(tree(box.releases), source, "the release source is only read")
        fetch = ["fetch", "--quiet", "--no-tags", "origin"]
        tag = f"refs/tags/v{NEXT}"
        asked = ["ls-remote", "origin", "refs/heads/main", "refs/tags/v*"]
        self.assertEqual(
            self.remote_calls(),
            [
                asked,
                [*fetch, "+refs/heads/main:refs/remotes/origin/main"],
                [*fetch, f"{tag}:{tag}"],
                asked,
            ],
        )
        known = REMOTE_COMMANDS | READING_COMMANDS | CHANGING_COMMANDS
        self.assertLessEqual({words[0] for words in self.calls()}, known)
        text = self.log.read_text(encoding="utf-8")
        for word in ("Subject A", support.WORKSPACE_NAME, "Research Material", "statement"):
            self.assertNotIn(word, text)

    def test_no_program_can_send_a_commit(self) -> None:
        sources = [
            *sorted((support.AGENT_DIR / "ijos_warmup").glob("*.py")),
            support.AGENT_DIR / "install.py",
            support.AGENT_DIR / "skill" / "ijos.py",
        ]
        for path in sources:
            with self.subTest(source=path.name):
                self.assertNotRegex(path.read_text(encoding="utf-8"), r"\bpush\b|send-pack")


class ManualCommandTests(SynchronizationCase):
    """The documented manual commands work beside the automatic update."""

    def do(self, *arguments: str) -> Result:
        return self.box.install(
            *arguments, env=self.environment, installer=self.home / "install.py"
        )

    def test_manual_update_check_and_removal_after_an_automatic_update(self) -> None:
        commit = self.release(NEXT)
        self.assert_status(self.new("Subject A"), PENDING)
        workspace = self.workspace("Subject A")
        self.authorize(workspace)

        self.assertEqual(self.do("check").code, support.EXIT_OK)
        listed = self.do("update")
        self.assertIn(f"installed: v{NEXT}", listed.out)
        back = self.do("update", "--to", "0.5.0")
        self.assertEqual(back.code, support.EXIT_OK, back.describe())
        self.assertEqual(self.revision(), self.first)
        self.assertEqual(self.gate(workspace).status, PENDING)
        self.assertEqual(self.box.state(workspace)["binding"]["commit"], commit)
        forward = self.do("update", "--to", NEXT)
        self.assertEqual(forward.code, support.EXIT_OK, forward.describe())
        self.assertEqual(self.revision(), commit)

        removed = self.do("uninstall")
        self.assertEqual(removed.code, support.EXIT_OK, removed.describe())
        self.assertFalse(self.launcher.exists())
        self.assertEqual(self.status(), "")
        self.assertEqual(
            list((self.home / "Agents/ijos-agent/local").iterdir()), [], "no record is left"
        )
        self.assertTrue(self.box.state_path(workspace).is_file())

    def test_an_older_release_chosen_by_hand_lasts_until_the_next_new_investigation(self) -> None:
        commit = self.release(NEXT)
        self.assertEqual(self.do("update", "--to", NEXT).code, support.EXIT_OK)
        self.assertEqual(self.do("update", "--to", "0.5.0").code, support.EXIT_OK)

        self.assert_status(self.new("Subject A"), PENDING)

        self.assert_started_as("Subject A", NEXT, commit)


class SlowSourceTests(SynchronizationCase):
    def test_a_source_that_does_not_answer_is_not_waited_for(self) -> None:
        box = self.box
        box.replace(
            "Agents/ijos-agent/ijos_warmup/release.py",
            "ASK_TIMEOUT: Final[float] = 30.0",
            "ASK_TIMEOUT: Final[float] = 0.5",
        )
        self.first = box.commit()
        self.home = box.root / "second installation"
        (box.home / ".claude" / "skills" / "ijos").unlink()
        self.install(self.home)
        self.pretend('[ "$command" = ls-remote ] && { sleep 20 >/dev/null 2>&1; exit 1; }\n')
        started = time.monotonic()

        result = self.new("Subject A")

        self.assertLess(time.monotonic() - started, 15)
        self.assert_kept(result, "Subject A", "NOT_CHECKED", "GitHub did not answer in time")


class RecordTests(SynchronizationCase):
    def test_the_release_check_is_recorded_with_every_field(self) -> None:
        result = self.new("Subject A", "--json")

        found = json.loads(result.out)["record"]["release_check"]

        self.assertEqual(
            found,
            {
                "result": "NEWEST",
                "source": support.RELEASE_SOURCE,
                "installed": INSTALLED,
                "commit": self.first,
                "newest": INSTALLED,
                "updated_from": None,
                "rejected": [],
                "notice": "",
            },
        )
        self.assertNotIn(BLOCKED, result.out)

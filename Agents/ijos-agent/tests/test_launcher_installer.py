"""The launcher and the commands of the entry protocol.

Row 20 of the required tests (SPECIFICATION sections 2, 3 and 7; brief A.2 and A.10).
"""

from __future__ import annotations

import ast
import json
import re
import shlex
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from tests import support
from tests.support import AUTHORIZED, BLOCKED, PENDING, SyntheticCase

NOT_LINKED = "the IJOS launcher is not linked to an IJOS repository"
SKILL_COMMAND = re.compile(r'^python3 "<SKILL_DIR>/ijos\.py" (.+)$', re.MULTILINE)
OLD_PYTHONS = ("python3.11", "python3.10", "python3.9", "python3.8", "/usr/bin/python3")


def old_python() -> str | None:
    """An interpreter older than Python 3.12, when this machine has one."""
    for name in OLD_PYTHONS:
        executable = shutil.which(name)
        if executable is None:
            continue
        probe = subprocess.run(
            [executable, "-c", "import sys; print(sys.version_info[:2] < (3, 12))"],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if probe.returncode == 0 and probe.stdout.strip() == "True":
            return executable
    return None


class LauncherTests(SyntheticCase):
    def _user_link(self) -> Path:
        """A user-level skill directory that is a symbolic link into the repository."""
        link = self.box.root / "claude home" / "skills" / "ijos"
        link.parent.mkdir(parents=True)
        link.symlink_to(self.box.agent / "skill", target_is_directory=True)
        return link

    def test_launcher_works_through_a_symlinked_skill_directory_from_another_directory(
        self,
    ) -> None:
        box = self.box
        link = self._user_link()
        project = box.project()
        workspace = box.workspace(project)
        launcher = link / "ijos.py"
        self.assertNotEqual(launcher, box.launcher)
        self.assertEqual(launcher.resolve(), box.launcher)

        selfcheck = box.run("selfcheck", "--json", launcher=launcher, cwd=box.elsewhere)
        warmup = box.run(
            "warmup",
            "--mode",
            "new",
            "--project",
            str(project),
            "--workspace",
            support.WORKSPACE_NAME,
            launcher=launcher,
            cwd=project,
        )

        self.assertEqual(selfcheck.payload["status"], support.VERIFIED)
        self.assertEqual(selfcheck.payload["record"]["repository"]["root"], str(box.repo))
        self.assert_status(warmup, PENDING)
        self.assertIn(f'python3 "{box.launcher}" attest', warmup.out)
        self.assertNotIn(str(link), warmup.out, "the output names the real launcher path")
        attest = box.run(
            "attest",
            "--workspace",
            str(workspace),
            "--product",
            "ARTICLE",
            launcher=launcher,
            stdin=box.answers(workspace),
        )
        self.assert_status(attest, AUTHORIZED)
        self.assert_status(
            box.run(
                "gate", "--workspace", str(workspace), "--stage", "RESEARCH", launcher=launcher
            ),
            AUTHORIZED,
        )

    def test_launcher_works_through_a_chain_of_links(self) -> None:
        box = self.box
        first = self._user_link()
        second = box.root / "second home" / "skills" / "ijos"
        second.parent.mkdir(parents=True)
        second.symlink_to(first, target_is_directory=True)

        result = box.run("selfcheck", launcher=second / "ijos.py")

        self.assert_status(result, support.VERIFIED)
        self.assertIn(str(box.repo), result.out)

    def test_copied_skill_directory_fails_closed(self) -> None:
        box = self.box
        copied = box.root / "copied home" / "skills" / "ijos"
        shutil.copytree(box.agent / "skill", copied)
        project = box.project()
        commands = (
            ("selfcheck",),
            ("warmup", "--mode", "new", "--project", str(project), "--workspace", "IJOS-A"),
            ("gate", "--workspace", str(project / "IJOS-A"), "--stage", "RESEARCH"),
            ("status", "--workspace", str(project / "IJOS-A")),
            ("selfcheck", "--json"),
        )
        for arguments in commands:
            for cwd in (box.elsewhere, box.repo, box.agent):
                with self.subTest(arguments=arguments, cwd=cwd.name):
                    result = box.run(*arguments, launcher=copied / "ijos.py", cwd=cwd)

                    self.assert_blocked(result)
                    self.assertIn(NOT_LINKED, result.out)
        self.assertEqual(list(project.iterdir()), [])

    def test_launcher_without_its_manifest_or_its_package_fails_closed(self) -> None:
        box = self.box
        targets = ("Agents/ijos-agent/manifest.json", "Agents/ijos-agent/ijos_warmup/cli.py")
        for relative in targets:
            with self.subTest(missing=relative):
                content = box.read(relative)
                box.remove(relative)

                result = box.selfcheck()

                self.assert_blocked(result)
                self.assertIn(NOT_LINKED, result.out)
                box.write(relative, content)
        self.assert_status(box.selfcheck(), support.VERIFIED)

    def test_copied_agent_directory_outside_a_repository_fails_closed(self) -> None:
        box = self.box
        stray = box.root / "stray" / "Agents" / "ijos-agent"
        shutil.copytree(box.agent, stray, symlinks=True)

        result = box.run("selfcheck", launcher=stray / "skill" / "ijos.py")

        self.assert_blocked(result)
        self.assertLessEqual({"R2", "R4", "R5"}, set(result.failed_checks()))
        self.assertNotIn(str(box.repo / "Methodology"), result.out, "no other copy is read")

    def test_launcher_and_installer_stay_parsable_by_an_old_python(self) -> None:
        for relative in ("skill/ijos.py", "install.py", "ijos_warmup/startup.py"):
            with self.subTest(source=relative):
                source = (support.AGENT_DIR / relative).read_text(encoding="utf-8")

                ast.parse(source, filename=relative, feature_version=(3, 8))

    def test_old_python_fails_closed(self) -> None:
        executable = old_python()
        if executable is None:
            self.skipTest("this machine has no Python older than 3.12")
        box = self.box

        launcher = box.execute([executable, str(box.launcher), "selfcheck"])
        installer = box.execute([executable, str(box.installer), "check"])

        self.assert_blocked(launcher)
        self.assertIn("3.12", launcher.out)
        self.assertIn("run install.py again", launcher.out)
        self.assertEqual(installer.code, support.EXIT_BLOCKED, installer.describe())
        self.assert_no_traceback(installer)

    def test_old_python_continues_with_the_python_that_installed_ijos(self) -> None:
        executable = old_python()
        if executable is None:
            self.skipTest("this machine has no Python older than 3.12")
        box = self.box
        record = json.loads(box.read(support.REGISTRATION))
        for label, python, good in (
            ("the recorded one", sys.executable, True),
            ("one that is gone", str(box.root / "gone" / "python3"), False),
            ("another old one", executable, False),
            ("no path", "python3", False),
        ):
            with self.subTest(python=label):
                box.write(support.REGISTRATION, json.dumps({**record, "python": python}))

                result = box.execute([executable, str(box.launcher), "selfcheck"])

                if good:
                    self.assert_status(result, support.VERIFIED)
                else:
                    self.assert_blocked(result)


class SkillProtocolTests(SyntheticCase):
    """The commands `SKILL.md` shows are the commands the controller accepts."""

    def _shell(self, command: str, skill_directory: Path) -> support.Result:
        box = self.box
        script = command.replace("python3 ", f"{shlex.quote(sys.executable)} ", 1)
        script = script.replace("<SKILL_DIR>", str(skill_directory))
        env = box.environment(CLAUDE_CODE_SESSION_ID=support.SESSION)
        return box.execute(["/bin/sh", "-c", script], env=env)

    def test_every_command_of_the_skill_protocol_runs_as_written(self) -> None:
        box = self.box
        link = box.root / "claude home" / "skills" / "ijos"
        link.parent.mkdir(parents=True)
        link.symlink_to(box.agent / "skill", target_is_directory=True)
        text = (link / "SKILL.md").read_text(encoding="utf-8")
        project = box.project()
        workspace = box.workspace(project)
        commands: dict[str, str] = {}
        for match in SKILL_COMMAND.finditer(text):
            line = match.group(0)
            name = match.group(1).split()[0]
            if name == "warmup":
                name = "warmup new" if "--mode new" in line else "warmup resume"
            commands[name] = (
                line.replace("<project path>", str(project))
                .replace("IJOS-<slug>", support.WORKSPACE_NAME)
                .replace("<workspace path>", str(workspace))
                .replace("<STAGE>", "RESEARCH")
                .replace("<ID>", "D-001")
            )
        self.assertEqual(
            sorted(commands), ["gate", "rebind", "selfcheck", "warmup new", "warmup resume"]
        )
        for command in commands.values():
            self.assertEqual(re.findall(r"<[^>]+>", command), ["<SKILL_DIR>"])

        new = self._shell(commands["warmup new"], link)
        self.assert_status(new, PENDING)
        self.assertEqual(box.state(workspace)["authorization"]["session"], support.SESSION)
        self.assert_status(box.attest(workspace, "--product", "ARTICLE"), AUTHORIZED)

        self.assert_status(self._shell(commands["gate"], link), AUTHORIZED)
        rebind = self._shell(commands["rebind"], link)
        self.assert_blocked(rebind)
        self.assertIn("rebind refused", rebind.out)
        self.assert_status(self._shell(commands["warmup resume"], link), PENDING)
        self.assert_status(self._shell(commands["selfcheck"], link), support.VERIFIED)

    def test_options_named_by_the_skill_protocol_exist(self) -> None:
        box = self.box
        text = (box.agent / "skill" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn('--source-folder "<path>"', text)
        self.assertIn("--stage <STAGE>", text)
        project = box.project()
        (project / "Inputs").mkdir()

        result = box.warmup(project, "--source-folder", "Inputs", "--stage", "SYNTHESIS")

        self.assert_status(result, PENDING)

    def test_statuses_named_by_the_skill_protocol_are_the_statuses_of_the_controller(self) -> None:
        text = (support.AGENT_DIR / "skill" / "SKILL.md").read_text(encoding="utf-8")

        self.assertIn("IJOS-WARMUP STATUS: <status>", text)
        for status in (BLOCKED, PENDING, AUTHORIZED):
            self.assertIn(f"`{status}`", text)
        named = set(re.findall(r"`([A-Z_]{6,})`", text))
        self.assertLessEqual(
            named,
            {
                BLOCKED,
                PENDING,
                AUTHORIZED,
                "ARTICLE",
                "DOSSIER",
                "CORPUS",
                "UNCERTAIN",
                "ACTIVE",
                "USAGE_ERROR",
                *support.STAGES,
            },
        )


class LauncherSourceTests(unittest.TestCase):
    def test_launcher_resolves_the_agent_directory_from_its_own_real_path(self) -> None:
        source = (support.AGENT_DIR / "skill" / "ijos.py").read_text(encoding="utf-8")

        self.assertIn("Path(__file__).resolve()", source)
        self.assertIn("parents[1]", source)
        self.assertNotIn("os.getcwd", source)
        self.assertNotIn("Path.cwd", source)
        self.assertNotIn("environ", source)

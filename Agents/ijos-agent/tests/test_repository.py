"""Invalid repositories: the controller accepts only the registered canonical checkout.

Row 3 of the required tests (SPECIFICATION section 3, checks R1 to R5).
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from tests import support
from tests.support import PENDING, SyntheticCase

OTHER_COMMIT = "1" * 40


class InvalidRepositoryTests(SyntheticCase):
    def _launcher_of(self, repository: Path) -> Path:
        return repository / "Agents" / "ijos-agent" / "skill" / "ijos.py"

    def test_directory_that_is_not_a_git_repository_is_blocked(self) -> None:
        box = self.box
        shutil.rmtree(box.repo / ".git")

        warmup = box.warmup(box.project())
        selfcheck = box.selfcheck()

        self.assert_blocked(warmup, failed=["R2"])
        self.assert_blocked(selfcheck, failed=["R2"])

    def test_repository_with_another_root_commit_is_blocked(self) -> None:
        box = self.box
        shutil.rmtree(box.repo / ".git")
        box.git("init", "-q", "-b", "main")
        box.commit("chore: the same files in a re-created history")

        warmup = box.warmup(box.project())
        selfcheck = box.selfcheck()

        self.assert_blocked(warmup, failed=["R3"])
        self.assert_blocked(selfcheck, failed=["R3"])

    def test_manifest_naming_another_root_commit_is_blocked(self) -> None:
        box = self.box
        manifest = box.manifest()
        manifest["repository"]["root_commit"] = OTHER_COMMIT
        box.write_manifest(manifest)

        self.assert_blocked(box.warmup(box.project()), failed=["R3"])

    def test_repository_without_a_registration_is_blocked(self) -> None:
        box = self.box
        box.remove(support.REGISTRATION)

        warmup = box.warmup(box.project())
        selfcheck = box.selfcheck()

        self.assert_blocked(warmup, failed=["R4"])
        self.assert_blocked(selfcheck, failed=["R4"])

    def test_clone_at_another_path_has_no_registration_and_is_blocked(self) -> None:
        box = self.box
        clone = box.root / "cloned repository"
        box.git("clone", "-q", str(box.repo), str(clone), cwd=box.root)
        self.assertFalse((clone / support.REGISTRATION).exists(), "a clone carries no registration")

        result = box.run("selfcheck", launcher=self._launcher_of(clone))

        self.assert_blocked(result, failed=["R4"])

    def test_copied_repository_carries_a_registration_for_another_path_and_is_blocked(
        self,
    ) -> None:
        box = self.box
        project = box.project()
        copy = box.root / "copied repository"
        shutil.copytree(box.repo, copy, symlinks=True)
        registration = json.loads((copy / support.REGISTRATION).read_text(encoding="utf-8"))
        self.assertEqual(registration["canonical_root"], str(box.repo))

        warmup = box.run(
            "warmup",
            "--mode",
            "new",
            "--project",
            str(project),
            "--workspace",
            support.WORKSPACE_NAME,
            launcher=self._launcher_of(copy),
        )
        selfcheck = box.run("selfcheck", launcher=self._launcher_of(copy))

        self.assert_blocked(warmup, failed=["R4"])
        self.assert_blocked(selfcheck, failed=["R4"])
        self.assertEqual(list(project.iterdir()), [])
        self.assert_status(box.warmup(project), PENDING)

    def test_registration_naming_another_path_is_blocked(self) -> None:
        box = self.box
        path = box.path(support.REGISTRATION)
        registration = json.loads(path.read_text(encoding="utf-8"))
        registration["canonical_root"] = str(box.root / "another repository")
        path.write_text(json.dumps(registration), encoding="utf-8")

        self.assert_blocked(box.warmup(box.project()), failed=["R4"])

    def test_unreadable_registration_is_blocked(self) -> None:
        box = self.box
        for content in ("{not json", "[]", '{"schema_version": 1}'):
            with self.subTest(content=content):
                box.write(support.REGISTRATION, content)

                self.assert_blocked(box.selfcheck(), failed=["R4"])

    def test_altered_manifest_identity_is_blocked(self) -> None:
        box = self.box
        for key, value in (("id", "other-ijos"), ("environment", "other-engine")):
            with self.subTest(key=key):
                manifest = support.synthetic_manifest(box.legacy_commit, box.legacy_commit)
                manifest["repository"][key] = value
                box.write_manifest(manifest)

                warmup = box.warmup(box.project(f"Subject {key}"))
                selfcheck = box.selfcheck()

                self.assert_blocked(warmup, failed=["R3"], also=["R4"])
                self.assert_blocked(selfcheck, failed=["R3"], also=["R4"])

    def test_copy_nested_in_another_working_tree_is_blocked(self) -> None:
        box = self.box
        outer = box.root / "outer repository"
        nested = outer / "nested copy"
        shutil.copytree(box.repo, nested, symlinks=True, ignore=shutil.ignore_patterns(".git"))
        box.git("init", "-q", "-b", "main", cwd=outer)
        box.git("add", "-A", cwd=outer)
        box.git("commit", "-q", "-m", "chore: an outer repository", cwd=outer)

        result = box.run("selfcheck", launcher=self._launcher_of(nested))

        self.assert_blocked(result, failed=["R2"], also=["R3", "R4"])

    def test_missing_required_repository_path_is_blocked(self) -> None:
        box = self.box
        shutil.rmtree(box.repo / "Knowledge")

        result = box.selfcheck()

        self.assert_blocked(result, failed=["R5"], also=["D1", "D2"])

    def test_unusable_manifest_blocks_every_command(self) -> None:
        box = self.box
        workspace = box.authorize()
        broken = {
            "not JSON": "{not json",
            "missing key": json.dumps(
                {
                    key: value
                    for key, value in support.synthetic_manifest(
                        box.legacy_commit, box.legacy_commit
                    ).items()
                    if key != "stages"
                }
            ),
            "mistyped key": json.dumps(
                {
                    **support.synthetic_manifest(box.legacy_commit, box.legacy_commit),
                    "products": "ARTICLE",
                }
            ),
        }
        for label, content in broken.items():
            box.write(support.MANIFEST, content)
            commands = {
                "selfcheck": box.selfcheck(),
                "warmup": box.resume(workspace.parent),
                "gate": box.gate(workspace, "RESEARCH"),
                "status": box.status(workspace),
                "attest": box.attest(workspace, answers=""),
            }
            for name, result in commands.items():
                with self.subTest(manifest=label, command=name):
                    self.assert_blocked(result)

    def test_registered_canonical_repository_is_verified(self) -> None:
        box = self.box

        result = box.selfcheck()

        self.assert_status(result, support.VERIFIED)
        self.assertIn(str(box.repo), result.out)
        registration = json.loads(box.read(support.REGISTRATION))
        self.assertEqual(registration["canonical_root"], str(box.repo))

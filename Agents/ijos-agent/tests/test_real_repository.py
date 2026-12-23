"""The real repository, read-only: the manifest agrees with canon.

Row 22 of the required tests. Nothing here writes into the repository: git runs
without optional locks, and the launcher and the conformance suite write no cache.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType
from typing import Any

from tests import support

REPOSITORY = support.REAL_REPOSITORY
AGENT = support.AGENT_DIR
SKILL_DIRECTORY = AGENT / "skill"
SKILL_FILE = SKILL_DIRECTORY / "SKILL.md"
CONFORMANCE = REPOSITORY / "Tests" / "ijos-conformance" / "check.py"
# Antigravity accepts less than 24,000 bytes, the smallest limit of the platforms.
SKILL_FILE_LIMIT = 14_000
SKILLS_ROW = re.compile(
    r"^\|\s*Skill\s+(\d{2})\s*\|\s*\*\*(.+?)\*\*\s*\|\s*(.+?)\s*\|\s*`(.+?)`\s*\|"
)
VERSION = re.compile(r"^v?(\d+)\.(\d+)(?:\.(\d+))?$")
TEXT_SUFFIXES = {".md", ".py", ".json", ".toml", ".txt"}
SKIPPED_DIRECTORIES = {"__pycache__", "local"}


def git(*arguments: str) -> subprocess.CompletedProcess[str]:
    """Run a read-only git query in the real repository."""
    executable = shutil.which("git")
    if executable is None:
        raise RuntimeError("git is required to run the IJOS Agent tests")
    return subprocess.run(
        [executable, "--no-optional-locks", *arguments],
        cwd=REPOSITORY,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        check=False,
    )


def version_triple(text: str) -> tuple[int, int, int]:
    match = VERSION.match(text.strip())
    if match is None:
        raise AssertionError(f"not a version: {text!r}")
    return int(match.group(1)), int(match.group(2)), int(match.group(3) or 0)


def load_manifest() -> dict[str, Any]:
    value = json.loads((AGENT / "manifest.json").read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise AssertionError("manifest.json is not an object")
    return value


def section(text: str, heading: str) -> str:
    """The body of a `## ` section of a Markdown document."""
    lines = text.split("\n")
    start = next(index for index, line in enumerate(lines) if line.strip() == heading)
    end = next(
        (index for index in range(start + 1, len(lines)) if lines[index].startswith("## ")),
        len(lines),
    )
    return "\n".join(lines[start + 1 : end])


def load_conformance_module() -> ModuleType:
    """Load the canonical conformance suite as a module, without running it."""
    name = "ijos_conformance_check_for_agent_tests"
    spec = importlib.util.spec_from_file_location(name, CONFORMANCE)
    if spec is None or spec.loader is None:
        raise AssertionError(f"{CONFORMANCE} cannot be loaded")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(name, None)
        sys.dont_write_bytecode = previous
    return module


class ManifestAgreesWithCanonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = load_manifest()
        cls.process = (REPOSITORY / cls.manifest["process"]["path"]).read_text(encoding="utf-8")

    def test_skills_table_of_the_process_document_agrees_with_the_manifest(self) -> None:
        body = section(self.process, self.manifest["process"]["skills_heading"])
        rows = {
            match.group(1): tuple(group.strip() for group in match.groups()[1:])
            for match in map(SKILLS_ROW.match, body.split("\n"))
            if match is not None
        }
        declared = {
            skill["number"]: (skill["short_name"], skill["english"], skill["path"])
            for skill in self.manifest["skills"].values()
        }

        self.assertEqual(rows, declared)
        self.assertEqual(sorted(declared), ["01", "02", "03"])
        self.assertEqual(sorted(self.manifest["skills"]), ["discovery", "synthesis", "writing"])
        for skill in self.manifest["skills"].values():
            self.assertTrue((REPOSITORY / skill["path"]).is_file(), skill["path"])

    def test_skill_and_profile_files_carry_the_identity_the_manifest_declares(self) -> None:
        for skill in self.manifest["skills"].values():
            with self.subTest(skill=skill["number"]):
                lines = (REPOSITORY / skill["path"]).read_text(encoding="utf-8").split("\n")
                first = next(line for line in lines if line.strip())
                self.assertTrue(first.startswith(f"# Skill {skill['number']}"), first)
                header = [line.strip() for line in lines[:40]]
                expected = f"**Short name:** {skill['short_name']} ({skill['english']})"
                self.assertTrue(any(line.startswith(expected) for line in header))
                self.assertTrue(any(line.startswith("**Version:**") for line in header))
                self.assertGreaterEqual(len(lines), skill["min_lines"])
        for product, profile in self.manifest["profiles"].items():
            with self.subTest(profile=product):
                lines = (REPOSITORY / profile["path"]).read_text(encoding="utf-8").split("\n")
                self.assertEqual(next(line for line in lines if line.strip()), profile["title"])
                self.assertTrue(any(line.startswith("**Version:**") for line in lines[:40]))
                self.assertGreaterEqual(len(lines), profile["min_lines"])

    def test_checkpoint_table_declares_the_checkpoints_of_the_manifest(self) -> None:
        body = section(self.process, self.manifest["process"]["checkpoints_heading"])
        row = next(line for line in body.split("\n") if line.strip().startswith("|"))
        numbers = [int(number) for number in re.findall(r"Checkpoint\s+(\d+)", row)]

        self.assertEqual(numbers, self.manifest["process"]["checkpoints"])
        self.assertEqual(numbers, [1, 2, 3])

    def test_stage_vocabulary_of_the_run_state_template_equals_the_manifest_stages(self) -> None:
        template_path = REPOSITORY / self.manifest["dependencies"]["run_state_template"]
        template = json.loads(template_path.read_text(encoding="utf-8"))

        self.assertEqual(template["_vocabulary"]["stage"], list(self.manifest["stages"]))
        self.assertLessEqual(
            set(self.manifest["stages"].values()), set(self.manifest["skills"]), "stage Skills"
        )
        self.assertLessEqual(
            set(template["_vocabulary"]["product_type"]), set(self.manifest["products"])
        )
        self.assertEqual(template["_vocabulary"]["depth_preset"], self.manifest["depth_presets"])

    def test_version_sources_parse_agree_and_are_supported(self) -> None:
        found: dict[str, tuple[int, int, int]] = {}
        for source in self.manifest["version_sources"]:
            text = (REPOSITORY / source["path"]).read_text(encoding="utf-8")
            if source["kind"] == "regex":
                match = re.search(source["pattern"], text, re.MULTILINE)
                self.assertIsNotNone(match, source["path"])
                assert match is not None
                found[source["path"]] = version_triple(match.group(1))
            else:
                found[source["path"]] = version_triple(json.loads(text)[source["key"]])
        supported = self.manifest["supported_ijos_versions"]

        self.assertEqual(len(found), 5)
        self.assertEqual(len(set(found.values())), 1, found)
        declared = next(iter(found.values()))
        self.assertLessEqual(version_triple(supported["minimum"]), declared)
        self.assertLess(declared, version_triple(supported["below"]))

    def test_root_commit_of_the_repository_is_the_one_the_manifest_names(self) -> None:
        result = git("rev-list", "--max-parents=0", "HEAD")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.split(), [self.manifest["repository"]["root_commit"]])

    def test_the_shared_manifest_names_no_version_outside_this_history(self) -> None:
        for version, entry in self.manifest["legacy_versions"].items():
            with self.subTest(version=version):
                self.assertEqual(
                    git("merge-base", "--is-ancestor", entry["commit"], "HEAD").returncode, 0
                )
                tagged = git("rev-parse", "--verify", f"refs/tags/v{version}^{{commit}}").stdout
                self.assertEqual(tagged.strip(), entry["commit"])
        self.assertEqual(self.manifest["retired_products"], {})
        self.assertEqual(self.manifest["supported_ijos_versions"]["minimum"], "0.7.0")
        body = " ".join(section(self.process, "## 4c. Run state and resumption").split())
        self.assertIn("history begins with 0.7.0", body)
        self.assertIsNone(re.search(r"commit `[0-9a-f]{7,40}`", body))

    def test_every_product_but_the_default_has_one_profile(self) -> None:
        products = self.manifest["products"]

        self.assertEqual(products, ["ARTICLE", "DOSSIER", "LITE", "CORPUS", "UNCERTAIN"])
        self.assertEqual(sorted(self.manifest["profiles"]), ["CORPUS", "DOSSIER", "LITE"])
        paths = [profile["path"] for profile in self.manifest["profiles"].values()]
        self.assertEqual(len(set(paths)), len(paths), "one file per profile")
        self.assertEqual(self.manifest["depth_presets"], ["COMPACT", "COMPREHENSIVE"])

    def test_process_document_names_the_products_and_their_profiles(self) -> None:
        body = " ".join(self.process.split())
        for product, profile in self.manifest["profiles"].items():
            with self.subTest(product=product):
                self.assertIn(f"`{profile['path']}`", body)
                self.assertIn(f"**{product}**", body)
        self.assertIn("**ARTICLE**", body)

    def test_paths_named_by_the_manifest_exist(self) -> None:
        manifest = self.manifest
        paths = [
            *manifest["repository"]["required_paths"],
            manifest["governing"]["path"],
            manifest["process"]["path"],
            *manifest["dependencies"]["templates"],
            *manifest["dependencies"]["knowledge"],
            manifest["dependencies"]["conformance"],
            *(profile["path"] for profile in manifest["profiles"].values()),
        ]
        for path in paths:
            with self.subTest(path=path):
                self.assertTrue((REPOSITORY / path).exists())
        governing = (REPOSITORY / manifest["governing"]["path"]).read_text(encoding="utf-8")
        for anchor in manifest["governing"]["anchors"]:
            self.assertIn(anchor, governing)
        self.assertIn(manifest["process"]["skills_heading"], self.process.split("\n"))
        self.assertIn(manifest["process"]["checkpoints_heading"], self.process.split("\n"))

    def test_methodology_directory_holds_only_what_the_manifest_knows(self) -> None:
        manifest = self.manifest
        known = {
            *(skill["path"] for skill in manifest["skills"].values()),
            *(profile["path"] for profile in manifest["profiles"].values()),
            *manifest["methodology_ignore"],
        }
        present = {
            f"Methodology/{entry.name}"
            for entry in (REPOSITORY / "Methodology").iterdir()
            if not entry.name.startswith(".")
        }

        self.assertLessEqual(present, known)

    def test_synthetic_manifest_has_the_schema_and_the_values_of_the_real_manifest(self) -> None:
        placeholder = "0" * 40

        def neutral(value: Any) -> Any:
            if isinstance(value, dict):
                return {
                    key: 0 if key == "min_lines" else neutral(item) for key, item in value.items()
                }
            if isinstance(value, list):
                return [neutral(item) for item in value]
            return value

        real = neutral(self.manifest)
        real["repository"]["root_commit"] = placeholder
        self.assertTrue(real["repository"]["release_source"].startswith("https://github.com/"))
        real["repository"]["release_source"] = support.RELEASE_SOURCE
        synthetic = neutral(support.synthetic_manifest(placeholder, placeholder))
        # The synthetic repository holds an earlier version, to test how one is bound.
        for key in ("supported_ijos_versions", "legacy_versions", "retired_products"):
            self.assertEqual(type(real.pop(key)), type(synthetic.pop(key)))

        self.assertEqual(real, synthetic)

    def test_agent_version_is_the_same_everywhere(self) -> None:
        version = self.manifest["agent"]["version"]
        package = (AGENT / "ijos_warmup" / "__init__.py").read_text(encoding="utf-8")
        project = (AGENT / "pyproject.toml").read_text(encoding="utf-8")
        specification = (AGENT / "SPECIFICATION.md").read_text(encoding="utf-8")

        self.assertEqual(self.manifest["agent"]["name"], "ijos-agent")
        self.assertIn(f'__version__: Final[str] = "{version}"', package)
        self.assertIn(f'version = "{version}"', project)
        self.assertIn(f"**Version:** {version}", specification)


class NativeIntegrationTests(unittest.TestCase):
    def test_skill_file_has_valid_frontmatter_and_fits_the_size_limit(self) -> None:
        text = SKILL_FILE.read_text(encoding="utf-8")

        self.assertLess(len(text.encode("utf-8")), SKILL_FILE_LIMIT)
        self.assertTrue(text.startswith("---\n"))
        end = text.index("\n---\n", 4)
        fields: dict[str, str] = {}
        for line in text[4:end].split("\n"):
            key, separator, value = line.partition(":")
            self.assertEqual(separator, ":", f"not a frontmatter field: {line!r}")
            self.assertRegex(key, r"^[a-z][a-z-]*$")
            self.assertNotIn(key, fields)
            fields[key] = value.strip()
        self.assertEqual(fields["name"], "ijos")
        self.assertGreater(len(fields["description"]), 80)
        self.assertLessEqual(len(fields["description"]), 1024)
        self.assertEqual(set(fields), {"name", "description"}, "the fields every platform reads")
        body = text[end + 5 :]
        self.assertTrue(body.lstrip().startswith("# IJOS Agent"))
        self.assertIn('python3 "<SKILL_DIR>/ijos.py"', body)
        self.assertNotRegex(body, r"\$\{?[A-Z]", "no placeholder that one platform substitutes")

    def test_skill_directory_holds_the_protocol_and_the_launcher_only(self) -> None:
        names = sorted(
            entry.name for entry in SKILL_DIRECTORY.iterdir() if entry.name != "__pycache__"
        )

        self.assertEqual(names, ["SKILL.md", "agents", "ijos.py"])
        self.assertEqual(
            [entry.name for entry in (SKILL_DIRECTORY / "agents").iterdir()], ["openai.yaml"]
        )

    def test_registration_is_ignored_by_git(self) -> None:
        ignored = git("check-ignore", "-q", "Agents/ijos-agent/local/registration.json")
        tracked = git("ls-files", "--", "Agents/ijos-agent/local")

        self.assertEqual(ignored.returncode, 0, "local/registration.json must be git-ignored")
        self.assertEqual(tracked.stdout.strip(), "")

    def test_no_banned_case_term_appears_under_agents(self) -> None:
        conformance = load_conformance_module()
        terms: tuple[str, ...] = conformance.SCAN_TERMS
        self.assertGreater(len(terms), 0)
        scanned = 0
        for path in sorted((REPOSITORY / "Agents").rglob("*")):
            relative = path.relative_to(REPOSITORY)
            if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
                continue
            if any(part in SKIPPED_DIRECTORIES or part.startswith(".") for part in relative.parts):
                continue
            text = path.read_text(encoding="utf-8")
            scanned += 1
            with self.subTest(file=str(relative)):
                hits = conformance.neutrality_hits(text, exempt=False)
                self.assertEqual(
                    len(hits),
                    0,
                    f"{len(hits)} banned terms; first at line "
                    f"{hits[0].split(':')[0] if hits else ''}",
                )
        self.assertGreater(scanned, 30)


class RealSelfcheckTests(support.ControllerAssertions):
    def test_selfcheck_on_the_real_repository_is_verified_or_blocked_by_uncommitted_canon_only(
        self,
    ) -> None:
        manifest = load_manifest()
        canon = [
            manifest["governing"]["path"],
            manifest["process"]["path"],
            *(skill["path"] for skill in manifest["skills"].values()),
            *(profile["path"] for profile in manifest["profiles"].values()),
        ]
        dirty = git("status", "--porcelain", "--", *canon).stdout.strip()
        with tempfile.TemporaryDirectory(prefix="ijos-agent-tests-") as scratch:
            home = Path(scratch) / "home"
            temporary = Path(scratch) / "tmp"
            home.mkdir()
            temporary.mkdir()
            env = {
                "PATH": os.environ.get("PATH", os.defpath),
                "HOME": str(home),
                "TMPDIR": str(temporary),
            }
            completed = subprocess.run(
                [sys.executable, str(SKILL_DIRECTORY / "ijos.py"), "selfcheck", "--json"],
                cwd=scratch,
                env=env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=600,
                check=False,
            )
            leftovers = sorted(entry.name for entry in (*home.iterdir(), *temporary.iterdir()))
        result = support.Result(
            ("selfcheck",), completed.returncode, completed.stdout, completed.stderr
        )
        self.assert_no_traceback(result)
        payload = result.payload
        record = payload["record"]

        self.assertEqual(record["repository"]["root"], str(REPOSITORY))
        self.assertEqual(record["repository"]["id"], "ijos")
        self.assertEqual(leftovers, [], "selfcheck writes nothing")
        registered = (REPOSITORY / support.REGISTRATION).is_file()
        expected = [*([] if registered else ["R4"]), *(["V3"] if dirty else [])]
        if expected:
            self.assertEqual(payload["status"], support.BLOCKED, result.describe())
            self.assertEqual(record["failed"], expected, "no other check may fail")
            self.assertEqual(result.code, support.EXIT_BLOCKED)
        else:
            self.assertEqual(
                payload["status"],
                support.VERIFIED,
                f"failed checks: {record['failed']}",
            )
            self.assertEqual(result.code, support.EXIT_OK)
            self.assertEqual(record["failed"], [])
        self.assertEqual(record["conformance"]["exit_code"], 0, record["conformance"])
        self.assertRegex(record["conformance"]["summary"], r"^(\d+)/\1 checks passed$")

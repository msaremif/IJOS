"""Skills, versions and dependencies of the working tree.

Rows 4, 5 and 6 of the required tests (checks V, G, S and D of SPECIFICATION 4.1).
"""

from __future__ import annotations

import json

from tests import support
from tests.support import AUTHORIZED, PENDING, SyntheticCase

SKILL_CHECK = {"discovery": "S1", "synthesis": "S2", "writing": "S3"}
# A missing Skill is also untracked or changed against HEAD (V3) and a dangling
# reference of the Skills table (D2); both follow from the same cause.
MISSING_SKILL_CONSEQUENCES = ("V3", "D2")


class SkillTests(SyntheticCase):
    """Row 4: every Skill is required, complete and identified."""

    def _assert_missing(self, key: str) -> None:
        box = self.box
        skill = next(row for row in support.SKILLS if row.key == key)
        box.git("rm", "-q", skill.path)
        box.commit("test: remove a Skill")
        project = box.project()

        warmup = box.warmup(project, "--json")
        selfcheck = box.selfcheck()

        self.assertEqual(warmup.code, support.EXIT_BLOCKED)
        payload = warmup.payload
        self.assertEqual(payload["status"], support.BLOCKED)
        self.assertIn(SKILL_CHECK[key], payload["record"]["failed"])
        self.assertIs(payload["record"]["skills"][key]["verified"], False)
        self.assertIsNone(payload["record"]["skills"][key]["sha256"])
        self.assert_blocked(selfcheck, failed=[SKILL_CHECK[key]], also=MISSING_SKILL_CONSEQUENCES)
        self.assert_blocked(
            box.warmup(project), failed=[SKILL_CHECK[key]], also=MISSING_SKILL_CONSEQUENCES
        )
        self.assertFalse(box.workspace(project).exists())

    def test_missing_discovery_skill_is_blocked(self) -> None:
        self._assert_missing("discovery")

    def test_missing_synthesis_skill_is_blocked(self) -> None:
        self._assert_missing("synthesis")

    def test_missing_writing_skill_is_blocked(self) -> None:
        self._assert_missing("writing")

    def test_skill_deleted_from_the_working_tree_only_is_blocked(self) -> None:
        box = self.box
        box.remove(support.SYNTHESIS)

        result = box.warmup(box.project())

        self.assert_blocked(result, failed=["S2"], also=MISSING_SKILL_CONSEQUENCES)

    def test_truncated_skill_is_blocked(self) -> None:
        box = self.box
        lines = box.read(support.WRITING).split("\n")
        box.write(support.WRITING, "\n".join(lines[:12]) + "\n")
        box.commit("test: truncate a Skill")

        result = box.warmup(box.project())

        self.assert_blocked(result, failed=["S3"])

    def test_empty_skill_is_blocked(self) -> None:
        box = self.box
        box.write(support.DISCOVERY, "")
        box.commit("test: empty a Skill")

        self.assert_blocked(box.warmup(box.project()), failed=["S1"])

    def test_skill_without_its_identity_header_is_blocked(self) -> None:
        box = self.box
        discovery, synthesis = support.SKILLS[0], support.SKILLS[1]
        changes = {
            "no short name line": ("**Short name:** ", "**Name:** "),
            "short name of another Skill": (
                f"**Short name:** {discovery.short_name} ({discovery.english})",
                f"**Short name:** {synthesis.short_name} ({synthesis.english})",
            ),
            "no version line": ("**Version:** ", "**Revision:** "),
            "another Skill number": ("# Skill 01 ", "# Skill 02 "),
            "no Skill heading": ("# Skill 01 ", "# Placeholder 01 "),
        }
        original = box.read(support.DISCOVERY)
        for label, (old, new) in changes.items():
            with self.subTest(change=label):
                box.write(support.DISCOVERY, original)
                box.replace(support.DISCOVERY, old, new)
                box.commit(f"test: {label}")

                result = box.warmup(box.project(f"Subject {label}"))

                self.assert_blocked(result, failed=["S1"])

    def test_identity_header_below_the_header_window_is_not_accepted(self) -> None:
        box = self.box
        lines = box.read(support.DISCOVERY).split("\n")
        header = [line for line in lines if line.startswith(("**Short name:**", "**Version:**"))]
        body = [line for line in lines if line not in header]
        box.write(support.DISCOVERY, "\n".join([*body[:60], *header, *body[60:]]))
        box.commit("test: move the identity header down")

        self.assert_blocked(box.warmup(box.project()), failed=["S1"])

    def test_skills_table_disagreeing_with_the_manifest_is_blocked(self) -> None:
        box = self.box
        synthesis = support.SKILLS[1]
        row = support.skills_table_row(synthesis)
        changes = {
            "another English name": row.replace("| Synthesis |", "| Refinement |"),
            "another number": row.replace("| Skill 02 |", "| Skill 04 |"),
            "another short name": row.replace(synthesis.short_name, "Placeholder"),
            "another path": row.replace(synthesis.path, support.WRITING),
            "row removed": "",
            "row added": row + "\n" + row.replace("| Skill 02 |", "| Skill 04 |"),
        }
        original = box.read(support.PROCESS)
        for label, replacement in changes.items():
            with self.subTest(change=label):
                box.write(support.PROCESS, original)
                box.replace(support.PROCESS, row, replacement)
                box.commit(f"test: Skills table, {label}")

                result = box.warmup(box.project(f"Subject {label}"))

                self.assert_blocked(result, failed=["S0"])

    def test_manifest_naming_another_skill_path_is_blocked(self) -> None:
        box = self.box
        manifest = box.manifest()
        manifest["skills"]["writing"]["path"] = "Methodology/another-writing-skill-v1.md"
        box.write_manifest(manifest)

        result = box.selfcheck()

        self.assert_blocked(result, failed=["S0", "S3"], also=["V3", "S4", "D2"])

    def test_unknown_file_in_the_methodology_directory_is_blocked(self) -> None:
        box = self.box
        box.write("Methodology/extra-skill-v1.md", "# An unknown methodology file\n")

        warmup = box.warmup(box.project())
        selfcheck = box.selfcheck()

        self.assert_blocked(warmup, failed=["S4"])
        self.assert_blocked(selfcheck, failed=["S4"])

    def test_files_named_in_methodology_ignore_are_accepted(self) -> None:
        box = self.box
        self.assertIn("Methodology/README.md", box.manifest()["methodology_ignore"])
        box.write("Methodology/README.md", "")

        self.assert_status(box.selfcheck(), support.VERIFIED)


class VersionTests(SyntheticCase):
    """Row 5: the version declarations agree and are supported."""

    def _set_version(self, version: str) -> None:
        box = self.box
        box.replace(
            support.GOVERNING, "Repository version v0.5.0", f"Repository version v{version}"
        )
        box.replace(support.PROCESS, "**Version:** 0.5.0", f"**Version:** {version}")
        box.replace(support.CHANGELOG, "## [0.5.0]", f"## [{version}]")
        box.replace(
            support.RUN_STATE_TEMPLATE, '"ijos_version": "0.5.0"', f'"ijos_version": "{version}"'
        )
        box.set_protocol(version)
        box.commit(f"test: declare IJOS {version}")

    def test_disagreeing_version_sources_are_blocked(self) -> None:
        box = self.box
        changes = {
            support.GOVERNING: ("Repository version v0.5.0", "Repository version v0.5.1"),
            support.PROCESS: ("**Version:** 0.5.0", "**Version:** 0.5.1"),
            support.CHANGELOG: ("## [0.5.0]", "## [0.5.1]"),
            support.RUN_STATE_TEMPLATE: ('"ijos_version": "0.5.0"', '"ijos_version": "0.5.1"'),
        }
        originals = {path: box.read(path) for path in changes}
        for path, (old, new) in changes.items():
            with self.subTest(source=path):
                for other, text in originals.items():
                    box.write(other, text)
                box.replace(path, old, new)
                box.commit(f"test: {path} declares another version")

                result = box.warmup(box.project(f"Subject {path.replace('/', ' ')}"))

                self.assert_blocked(result, failed=["V1"])
                self.assertEqual(result.check_statuses().get("V2"), "SKIP")

    def test_version_source_without_a_declaration_is_blocked(self) -> None:
        box = self.box
        changelog = box.read(support.CHANGELOG)
        changes = {
            support.GOVERNING: ("Repository version v0.5.0", "Repository release five"),
            support.PROCESS: ("**Version:** 0.5.0", "**Revision:** five"),
            support.CHANGELOG: (changelog, "# Changelog\n\n## [Unreleased]\n\n- Synthetic.\n"),
            support.RUN_STATE_TEMPLATE: ('"ijos_version": "0.5.0"', '"ijos_version": null'),
        }
        originals = {path: box.read(path) for path in changes}
        for path, (old, new) in changes.items():
            with self.subTest(source=path):
                for other, text in originals.items():
                    box.write(other, text)
                box.replace(path, old, new)
                box.commit(f"test: {path} declares no version")

                result = box.selfcheck("--json")

                self.assertEqual(result.code, support.EXIT_BLOCKED)
                record = result.payload["record"]
                self.assertEqual(record["failed"], ["V1"])
                self.assertIsNone(record["ijos_version"]["sources"][path])
                self.assertIsNone(record["ijos_version"]["declared"])
                self.assertIs(record["ijos_version"]["supported"], False)

    def test_version_above_the_supported_range_is_blocked(self) -> None:
        self._set_version("0.7.0")

        warmup = self.box.warmup(self.box.project())
        selfcheck = self.box.selfcheck()

        self.assert_blocked(warmup, failed=["V2"])
        self.assert_blocked(selfcheck, failed=["V2"])

    def test_version_below_the_supported_range_is_blocked(self) -> None:
        self._set_version("0.4.9")
        # Without the newer release, which the Warm-up would install instead.
        for folder in (self.box.repo, self.box.releases):
            self.box.git("tag", "-d", f"v{support.CURRENT_VERSION}", cwd=folder)

        self.assert_blocked(self.box.warmup(self.box.project()), failed=["V2"])

    def test_patch_version_inside_the_supported_range_is_accepted(self) -> None:
        box = self.box
        self._set_version("0.5.7")
        project = box.project()

        result = box.warmup(project)

        self.assert_status(result, PENDING)
        self.assertEqual(box.state(box.workspace(project))["binding"]["ijos_version"], "0.5.7")

    def test_next_minor_version_inside_the_supported_range_is_accepted(self) -> None:
        box = self.box
        self._set_version("0.6.0")
        project = box.project()

        result = box.warmup(project)

        self.assert_status(result, PENDING)
        self.assertEqual(box.state(box.workspace(project))["binding"]["ijos_version"], "0.6.0")

    def test_two_part_version_equals_its_three_part_form(self) -> None:
        box = self.box
        box.replace(support.CHANGELOG, "## [0.5.0]", "## [v0.5]")
        box.replace(support.PROCESS, "**Version:** 0.5.0", "**Version:** v0.5")
        box.commit("test: two-part version declarations")
        project = box.project()

        result = box.warmup(project)

        self.assert_status(result, PENDING)
        record = box.record(box.workspace(project))
        self.assertEqual(record["ijos_version"]["declared"], "0.5.0")
        self.assertEqual(set(record["ijos_version"]["sources"].values()), {"0.5.0"})

    def test_agent_changelog_entry_is_not_read_as_the_ijos_version(self) -> None:
        box = self.box
        first_heading = next(
            line for line in box.read(support.CHANGELOG).splitlines() if line.startswith("## [")
        )
        self.assertEqual(first_heading, "## [Agent 1.0.0] - IJOS Agent and mandatory Warm-up")

        result = box.selfcheck("--json")

        sources = result.payload["record"]["ijos_version"]["sources"]
        self.assertEqual(sources[support.CHANGELOG], support.CURRENT_VERSION)

    def test_uncommitted_change_to_a_governing_or_methodology_file_blocks_a_new_run(self) -> None:
        box = self.box
        for path in (support.GOVERNING, support.PROCESS, support.WRITING, support.PROFILE):
            with self.subTest(path=path):
                original = box.read(path)
                box.append(
                    path, "An uncommitted line added to the working tree, for the test only."
                )

                warmup = box.warmup(box.project(f"Subject {path.replace('/', ' ')}"))
                selfcheck = box.selfcheck()

                self.assert_blocked(warmup, failed=["V3"])
                self.assert_blocked(selfcheck, failed=["V3"])
                box.write(path, original)
        self.assert_status(box.selfcheck(), support.VERIFIED)

    def test_untracked_methodology_file_blocks_a_new_run(self) -> None:
        box = self.box
        box.git("rm", "-q", "--cached", support.SYNTHESIS)
        box.git("commit", "-q", "-m", "test: stop tracking a Skill")
        box.publish()

        result = box.warmup(box.project())

        self.assert_blocked(result, failed=["V3"])


class DependencyTests(SyntheticCase):
    """Row 6: templates, knowledge, references, conformance and the profile."""

    def test_missing_template_is_blocked(self) -> None:
        box = self.box
        box.remove("Templates/synthesis-ledger.md")
        box.commit()

        result = box.warmup(box.project(), "--json")

        self.assertEqual(result.code, support.EXIT_BLOCKED)
        record = result.payload["record"]
        self.assertEqual(record["failed"], ["D1"])
        dependencies = {entry["path"]: entry["present"] for entry in record["dependencies"]}
        self.assertIs(dependencies["Templates/synthesis-ledger.md"], False)
        self.assertIs(dependencies["Templates/loopback-record.md"], True)
        self.assert_blocked(box.selfcheck(), failed=["D1"])

    def test_missing_knowledge_file_is_blocked(self) -> None:
        box = self.box
        box.remove("Knowledge/editorial-learning-log.md")
        box.commit()

        self.assert_blocked(box.warmup(box.project()), failed=["D1"])

    def test_run_state_template_that_is_not_json_is_blocked(self) -> None:
        box = self.box
        box.write(support.RUN_STATE_TEMPLATE, "{not json")

        result = box.selfcheck()

        self.assert_blocked(result, failed=["D1"], also=["V1", "G3"])

    def test_missing_referenced_path_is_blocked(self) -> None:
        box = self.box
        self.assertIn("`Templates/README.md`", box.read(support.DISCOVERY))
        box.remove("Templates/README.md")
        box.commit()

        warmup = box.warmup(box.project())

        self.assert_blocked(warmup, failed=["D2"])

    def test_new_reference_to_a_missing_template_knowledge_or_methodology_path_is_blocked(
        self,
    ) -> None:
        box = self.box
        references = (
            "Templates/missing-template.md",
            "Knowledge/missing-lesson.md",
            "Methodology/missing-annex.md",
        )
        original = box.read(support.SYNTHESIS)
        for reference in references:
            with self.subTest(reference=reference):
                box.write(support.SYNTHESIS, original)
                box.append(
                    support.SYNTHESIS, f"This placeholder line points to `{reference}` here."
                )
                box.commit(f"test: reference {reference}")

                self.assert_blocked(box.selfcheck(), failed=["D2"])

    def test_missing_reference_under_another_prefix_is_advisory(self) -> None:
        box = self.box
        box.append(
            support.DISCOVERY, "This placeholder line points to `Docs/missing-design-note.md` here."
        )
        box.commit("test: reference a missing design note")
        project = box.project()

        result = box.warmup(project)

        self.assert_status(result, PENDING)
        self.assertEqual(result.check_statuses().get("D2"), "WARN")
        self.assertEqual(box.record(box.workspace(project))["failed"], [])

    def test_failing_conformance_suite_is_blocked(self) -> None:
        box = self.box
        box.fail_conformance()

        result = box.warmup(box.project(), "--json")

        self.assertEqual(result.code, support.EXIT_BLOCKED)
        record = result.payload["record"]
        self.assertEqual(record["failed"], ["D4"])
        self.assertEqual(record["conformance"]["ran"], True)
        self.assertEqual(record["conformance"]["exit_code"], 1)
        self.assertEqual(record["conformance"]["summary"], "2/3 checks passed")
        self.assert_blocked(box.selfcheck(), failed=["D4"])

    def test_missing_conformance_suite_is_blocked(self) -> None:
        box = self.box
        box.remove(support.CONFORMANCE)

        result = box.selfcheck()

        self.assert_blocked(result, failed=["D4"], also=["R5"])

    def test_conformance_suite_runs_isolated_from_the_repository_working_directory(self) -> None:
        box = self.box
        box.write(
            support.CONFORMANCE,
            "import os, sys\n"
            "from pathlib import Path\n"
            "root = Path(__file__).resolve().parents[2]\n"
            "same = Path.cwd().resolve() == root\n"
            "print('1/1 checks passed' if same and sys.flags.isolated else '0/1 checks passed')\n"
            "sys.exit(0 if same and sys.flags.isolated and sys.flags.dont_write_bytecode else 1)\n",
        )

        result = box.selfcheck("--json")

        self.assertEqual(result.payload["status"], support.VERIFIED, result.describe())
        self.assertEqual(result.payload["record"]["conformance"]["summary"], "1/1 checks passed")

    def test_missing_profile_blocks_dossier_but_not_article(self) -> None:
        box = self.box
        box.git("rm", "-q", support.PROFILE)
        box.commit("test: remove the Dossier Product Profile")
        article = box.project("Subject A")
        dossier = box.project("Company One")

        warmup = box.warmup(article)
        self.assert_status(warmup, PENDING)
        self.assertEqual(warmup.check_statuses().get("D3"), "WARN")
        self.assert_status(box.attest(box.workspace(article), "--product", "ARTICLE"), AUTHORIZED)

        self.assert_status(box.warmup(dossier), PENDING)
        blocked = box.attest(box.workspace(dossier), "--product", "DOSSIER")

        self.assert_blocked(blocked, failed=["D3"])
        state = box.state(box.workspace(dossier))
        self.assertEqual(state["authorization"]["status"], support.BLOCKED)
        self.assertEqual(state["authorization"]["authorized_stages"], [])
        self.assertIn("D3", box.record(box.workspace(dossier))["failed"])
        self.assert_blocked(box.gate(box.workspace(dossier), "RESEARCH"))

    def test_missing_profile_blocks_uncertain(self) -> None:
        box = self.box
        box.git("rm", "-q", support.PROFILE)
        box.commit("test: remove the Dossier Product Profile")
        project = box.project()
        box.warmup(project)

        result = box.attest(box.workspace(project), "--product", "UNCERTAIN")

        self.assert_blocked(result, failed=["D3"])

    def test_profile_without_its_identity_header_blocks_dossier_but_not_article(self) -> None:
        box = self.box
        box.replace(support.PROFILE, "# Dossier Product Profile", "# Another Product Profile")
        box.commit("test: rename the profile title")
        article = box.project("Subject A")
        dossier = box.project("Company One")

        self.assert_status(box.warmup(article), PENDING)
        self.assert_status(box.attest(box.workspace(article), "--product", "ARTICLE"), AUTHORIZED)
        self.assert_status(box.warmup(dossier), PENDING)

        self.assert_blocked(
            box.attest(box.workspace(dossier), "--product", "DOSSIER"), failed=["D3"]
        )

    def test_resumed_dossier_run_without_the_profile_is_blocked(self) -> None:
        box = self.box
        box.git("rm", "-q", support.PROFILE)
        box.commit("test: remove the Dossier Product Profile")
        project = box.project()
        box.existing_run(project, ijos_version=support.CURRENT_VERSION, product_type="DOSSIER")

        result = box.resume(project)

        self.assert_blocked(result, failed=["D3"], also=["B1"])

    def test_selfcheck_treats_the_profile_as_mandatory(self) -> None:
        box = self.box
        box.git("rm", "-q", support.PROFILE)
        box.commit("test: remove the Dossier Product Profile")

        self.assert_blocked(box.selfcheck(), failed=["D3"])

    def test_missing_lite_profile_blocks_lite_and_uncertain_only(self) -> None:
        box = self.box
        box.git("rm", "-q", support.LITE_PROFILE)
        box.commit("test: remove the Lite Research Product Profile")
        article = box.project("Subject A")
        dossier = box.project("Company One")

        warmup = box.warmup(article)
        self.assert_status(warmup, PENDING)
        self.assertEqual(warmup.check_statuses().get("D3"), "WARN")
        self.assert_status(box.attest(box.workspace(article), "--product", "ARTICLE"), AUTHORIZED)
        self.assert_status(box.warmup(dossier), PENDING)
        box.attest_until_authorized(box.workspace(dossier), "--product", "DOSSIER")

        for index, product in enumerate(("LITE", "UNCERTAIN"), start=1):
            with self.subTest(product=product):
                project = box.project(f"Subject {index}")
                self.assert_status(box.warmup(project), PENDING)

                blocked = box.attest(box.workspace(project), "--product", product)

                self.assert_blocked(blocked, failed=["D3"])
                state = box.state(box.workspace(project))
                self.assertEqual(state["authorization"]["status"], support.BLOCKED)
                self.assertEqual(state["authorization"]["authorized_stages"], [])
                self.assert_blocked(box.gate(box.workspace(project), "RESEARCH"))

    def test_missing_corpus_profile_blocks_corpus_and_uncertain_only(self) -> None:
        box = self.box
        box.git("rm", "-q", support.CORPUS_PROFILE)
        box.commit("test: remove the Corpus Report Product Profile")
        declared = {"ARTICLE": "Subject A", "DOSSIER": "Company One", "LITE": "Company Two"}

        for product, name in declared.items():
            with self.subTest(product=product):
                project = box.project(name)
                warmup = box.warmup(project)
                self.assert_status(warmup, PENDING)
                self.assertEqual(warmup.check_statuses().get("D3"), "WARN")
                box.attest_until_authorized(box.workspace(project), "--product", product)

        for index, product in enumerate(("CORPUS", "UNCERTAIN"), start=1):
            with self.subTest(product=product):
                project = box.project(f"Subject {index}")
                self.assert_status(box.warmup(project), PENDING)

                blocked = box.attest(box.workspace(project), "--product", product)

                self.assert_blocked(blocked, failed=["D3"])
                state = box.state(box.workspace(project))
                self.assertEqual(state["authorization"]["status"], support.BLOCKED)
                self.assertEqual(state["authorization"]["authorized_stages"], [])
        self.assert_blocked(box.selfcheck(), failed=["D3"])

    def test_missing_dossier_profile_does_not_block_lite(self) -> None:
        box = self.box
        box.git("rm", "-q", support.PROFILE)
        box.commit("test: remove the Dossier Product Profile")
        project = box.project()
        self.assert_status(box.warmup(project), PENDING)

        box.attest_until_authorized(box.workspace(project), "--product", "LITE")

        state = box.state(box.workspace(project))
        self.assertEqual(state["output"]["product_type"], "LITE")
        self.assertIn(support.LITE_PROFILE, state["attested"])

    def test_lite_profile_without_its_identity_header_blocks_lite_but_not_dossier(self) -> None:
        box = self.box
        box.replace(
            support.LITE_PROFILE, "# Lite Research Product Profile", "# Another Product Profile"
        )
        box.commit("test: rename the Lite profile title")
        dossier = box.project("Company One")
        lite = box.project("Subject A")

        self.assert_status(box.warmup(dossier), PENDING)
        box.attest_until_authorized(box.workspace(dossier), "--product", "DOSSIER")
        self.assert_status(box.warmup(lite), PENDING)

        self.assert_blocked(box.attest(box.workspace(lite), "--product", "LITE"), failed=["D3"])

    def test_resumed_lite_run_without_the_lite_profile_is_blocked(self) -> None:
        box = self.box
        box.git("rm", "-q", support.LITE_PROFILE)
        box.commit("test: remove the Lite Research Product Profile")
        project = box.project()
        box.existing_run(project, ijos_version=support.CURRENT_VERSION, product_type="LITE")

        result = box.resume(project)

        self.assert_blocked(result, failed=["D3"], also=["B1"])

    def test_selfcheck_treats_the_lite_profile_as_mandatory(self) -> None:
        box = self.box
        box.git("rm", "-q", support.LITE_PROFILE)
        box.commit("test: remove the Lite Research Product Profile")

        self.assert_blocked(box.selfcheck(), failed=["D3"])


class GoverningTests(SyntheticCase):
    """Checks G1 and G3: the governing file and the stage vocabulary."""

    def test_governing_file_without_its_anchors_is_blocked(self) -> None:
        box = self.box
        changes = {
            "role statement": ("Governing instructions of IJOS", "Placeholder text of IJOS"),
            "process pointer": ("`Docs/ijos-process.md`", "the process document"),
            "section": ("## Restricted data", "## Other data"),
        }
        original = box.read(support.GOVERNING)
        for label, (old, new) in changes.items():
            with self.subTest(anchor=label):
                box.write(support.GOVERNING, original)
                box.replace(support.GOVERNING, old, new)
                box.commit(f"test: governing file without its {label}")

                self.assert_blocked(box.selfcheck(), failed=["G1"])

    def test_stage_vocabulary_differing_from_the_manifest_is_blocked(self) -> None:
        box = self.box
        template = json.loads(box.read(support.RUN_STATE_TEMPLATE))
        variants = {
            "stage added": [*support.STAGES, "PUBLICATION"],
            "stage removed": list(support.STAGES[:-1]),
            "another order": [support.STAGES[1], support.STAGES[0], *support.STAGES[2:]],
        }
        for label, stages in variants.items():
            with self.subTest(vocabulary=label):
                template["_vocabulary"]["stage"] = stages
                box.write(support.RUN_STATE_TEMPLATE, json.dumps(template, indent=2) + "\n")

                self.assert_blocked(box.selfcheck(), failed=["G3"])

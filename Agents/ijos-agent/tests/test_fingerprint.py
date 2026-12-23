"""The methodology fingerprint.

Row 11 of the required tests (SPECIFICATION section 4.4). The expected value is
recomputed from the specification by `support.spec_fingerprint`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tests import support
from tests.support import PENDING, SyntheticCase


class FingerprintTests(SyntheticCase):
    def _warmup_record(self, name: str) -> dict[str, Any]:
        """The record of a new Warm-up, before the product is declared."""
        box = self.box
        project = box.project(name)
        self.assert_status(box.warmup(project), PENDING)
        return box.record(box.workspace(project))

    def _authorized_record(self, name: str, product: str) -> dict[str, Any]:
        box = self.box
        workspace = box.authorize(box.project(name), product=product)
        return box.record(workspace)

    def test_fingerprint_follows_the_specified_formula(self) -> None:
        box = self.box
        hashes = box.hashes(support.WIDEST_SET)

        undeclared = self._warmup_record("Subject A")
        article = self._authorized_record("Subject B", "ARTICLE")
        dossier = self._authorized_record("Company One", "DOSSIER")
        lite = self._authorized_record("Company Three", "LITE")
        corpus = self._authorized_record("Company Four", "CORPUS")
        uncertain = self._authorized_record("Company Two", "UNCERTAIN")

        def of(paths: tuple[str, ...]) -> str:
            return support.spec_fingerprint({path: hashes[path] for path in paths})

        widest = support.spec_fingerprint(hashes)
        self.assertRegex(widest, support.SHA256_PATTERN)
        self.assertEqual(undeclared["methodology"]["fingerprint"], widest)
        self.assertEqual(undeclared["methodology"]["effective"], list(support.WIDEST_SET))
        self.assertEqual(article["methodology"]["fingerprint"], of(support.ARTICLE_SET))
        self.assertEqual(article["methodology"]["effective"], list(support.ARTICLE_SET))
        self.assertEqual(dossier["methodology"]["fingerprint"], of(support.DOSSIER_SET))
        self.assertEqual(dossier["methodology"]["effective"], list(support.DOSSIER_SET))
        self.assertEqual(lite["methodology"]["fingerprint"], of(support.LITE_SET))
        self.assertEqual(lite["methodology"]["effective"], list(support.LITE_SET))
        self.assertEqual(corpus["methodology"]["fingerprint"], of(support.CORPUS_SET))
        self.assertEqual(corpus["methodology"]["effective"], list(support.CORPUS_SET))
        self.assertEqual(uncertain["methodology"]["fingerprint"], widest)
        self.assertEqual(uncertain["methodology"]["effective"], list(support.WIDEST_SET))

    def test_fingerprint_differs_between_article_and_dossier(self) -> None:
        article = self._authorized_record("Subject A", "ARTICLE")
        dossier = self._authorized_record("Company One", "DOSSIER")

        self.assertNotEqual(
            article["methodology"]["fingerprint"], dossier["methodology"]["fingerprint"]
        )
        self.assertNotIn(support.PROFILE, article["methodology"]["effective"])
        self.assertIn(support.PROFILE, dossier["methodology"]["effective"])

    def test_fingerprint_differs_between_the_products(self) -> None:
        article = self._authorized_record("Subject A", "ARTICLE")["methodology"]
        dossier = self._authorized_record("Company One", "DOSSIER")["methodology"]
        lite = self._authorized_record("Company Two", "LITE")["methodology"]
        corpus = self._authorized_record("Company Three", "CORPUS")["methodology"]

        fingerprints = {
            article["fingerprint"],
            dossier["fingerprint"],
            lite["fingerprint"],
            corpus["fingerprint"],
        }
        self.assertEqual(len(fingerprints), 4)
        self.assertIn(support.LITE_PROFILE, lite["effective"])
        self.assertNotIn(support.PROFILE, lite["effective"])
        self.assertNotIn(support.LITE_PROFILE, dossier["effective"])
        self.assertNotIn(support.LITE_PROFILE, article["effective"])
        self.assertIn(support.CORPUS_PROFILE, corpus["effective"])
        self.assertNotIn(support.PROFILE, corpus["effective"])
        self.assertNotIn(support.LITE_PROFILE, corpus["effective"])
        for other in (article, dossier, lite):
            self.assertNotIn(support.CORPUS_PROFILE, other["effective"])

    def test_fingerprint_changes_when_any_effective_file_changes_by_one_byte(self) -> None:
        box = self.box
        seen = [self._warmup_record("Subject 0")["methodology"]["fingerprint"]]
        for index, path in enumerate(support.WIDEST_SET, start=1):
            with self.subTest(path=path):
                before = box.path(path).read_bytes()
                box.change_one_byte(path)
                after = box.path(path).read_bytes()
                self.assertEqual(len(after), len(before))
                self.assertEqual(sum(a != b for a, b in zip(after, before, strict=True)), 1)
                box.commit(f"test: one byte of {path}")

                record = self._warmup_record(f"Subject {index}")

                fingerprint = record["methodology"]["fingerprint"]
                self.assertNotIn(fingerprint, seen)
                self.assertEqual(fingerprint, box.fingerprint(support.WIDEST_SET))
                seen.append(fingerprint)
        self.assertEqual(len(set(seen)), len(support.WIDEST_SET) + 1)

    def test_fingerprint_ignores_files_outside_the_effective_set(self) -> None:
        box = self.box
        baseline = self._warmup_record("Subject 0")["methodology"]["fingerprint"]
        changes: dict[str, str] = {
            support.GOVERNING: "A governing line outside the bound methodology, for the test only.",
            support.CHANGELOG: "- A changelog line outside the bound methodology.",
            "Templates/synthesis-ledger.md": "A template line outside the bound methodology.",
            "Knowledge/style-guide-v1.md": "A knowledge line outside the bound methodology.",
            "Methodology/README.md": "A layer note outside the bound methodology.",
            "Agents/ijos-agent/skill/SKILL.md": "A protocol line outside the bound methodology.",
        }
        for index, (path, line) in enumerate(changes.items(), start=1):
            with self.subTest(path=path):
                box.append(path, line)
                box.commit(f"test: change {path}")

                record = self._warmup_record(f"Subject {index}")

                self.assertEqual(record["methodology"]["fingerprint"], baseline)

    def test_article_fingerprint_ignores_the_profile_and_dossier_does_not(self) -> None:
        box = self.box
        article = self._authorized_record("Subject A", "ARTICLE")["methodology"]["fingerprint"]
        dossier = self._authorized_record("Company One", "DOSSIER")["methodology"]["fingerprint"]
        box.change_one_byte(support.PROFILE)
        box.commit("test: one byte of the profile")

        article_after = self._authorized_record("Subject B", "ARTICLE")
        dossier_after = self._authorized_record("Company Two", "DOSSIER")

        self.assertEqual(article_after["methodology"]["fingerprint"], article)
        self.assertNotEqual(dossier_after["methodology"]["fingerprint"], dossier)

    def test_lite_profile_changes_the_lite_fingerprint_only(self) -> None:
        box = self.box
        before = {
            product: self._authorized_record(f"Subject {product}", product)["methodology"][
                "fingerprint"
            ]
            for product in ("ARTICLE", "DOSSIER", "LITE")
        }
        box.change_one_byte(support.LITE_PROFILE)
        box.commit("test: one byte of the Lite profile")

        after = {
            product: self._authorized_record(f"Company {product}", product)["methodology"][
                "fingerprint"
            ]
            for product in ("ARTICLE", "DOSSIER", "LITE")
        }

        self.assertEqual(after["ARTICLE"], before["ARTICLE"])
        self.assertEqual(after["DOSSIER"], before["DOSSIER"])
        self.assertNotEqual(after["LITE"], before["LITE"])

    def test_corpus_profile_changes_the_corpus_fingerprint_only(self) -> None:
        box = self.box
        products = ("ARTICLE", "DOSSIER", "LITE", "CORPUS")
        before = {
            product: self._authorized_record(f"Subject {product}", product)["methodology"][
                "fingerprint"
            ]
            for product in products
        }
        box.change_one_byte(support.CORPUS_PROFILE)
        box.commit("test: one byte of the corpus profile")

        after = {
            product: self._authorized_record(f"Company {product}", product)["methodology"][
                "fingerprint"
            ]
            for product in products
        }

        for product in ("ARTICLE", "DOSSIER", "LITE"):
            self.assertEqual(after[product], before[product], product)
        self.assertNotEqual(after["CORPUS"], before["CORPUS"])

    def test_fingerprint_is_not_tied_to_a_commit(self) -> None:
        box = self.box
        first = self._warmup_record("Subject A")
        box.commit("test: an empty commit")
        box.write("Docs/another-note.md", "A file outside the methodology.\n")
        second_head = box.commit("test: a commit that leaves the methodology alone")

        second = self._warmup_record("Subject B")

        self.assertNotEqual(second["methodology"]["commit"], first["methodology"]["commit"])
        self.assertEqual(second["methodology"]["commit"], second_head)
        self.assertEqual(second["repository"]["head"], second_head)
        self.assertEqual(second["methodology"]["fingerprint"], first["methodology"]["fingerprint"])

    def test_same_content_in_another_repository_location_has_the_same_fingerprint(self) -> None:
        box = self.box
        other = support.Sandbox()
        self.addCleanup(other.destroy)
        self.assertNotEqual(other.repo, box.repo)
        project = other.project()
        self.assert_status(other.warmup(project), PENDING)

        here = self._warmup_record("Subject A")
        there = other.record(other.workspace(project))

        self.assertEqual(here["methodology"]["fingerprint"], there["methodology"]["fingerprint"])
        self.assertNotEqual(here["repository"]["root"], there["repository"]["root"])

    def test_fingerprint_is_printed_as_sixteen_hex_and_stored_in_full(self) -> None:
        box = self.box
        project = box.project()

        result = box.warmup(project)

        full = box.record(box.workspace(project))["methodology"]["fingerprint"]
        self.assertIn(full[:16], result.out)
        self.assertNotIn(full[:17], result.out)
        as_json = box.warmup(box.project("Subject B"), "--json")
        self.assertEqual(as_json.payload["record"]["methodology"]["fingerprint"], full)

    def test_fingerprint_proves_file_identity_per_file_hash(self) -> None:
        box = self.box
        record = self._warmup_record("Subject A")

        files = record["methodology"]["files"]
        for path in support.WIDEST_SET:
            target: Path = box.path(path)
            self.assertEqual(files[path]["sha256"], support.file_sha256(target))
        effective = {path: files[path]["sha256"] for path in record["methodology"]["effective"]}
        self.assertEqual(record["methodology"]["fingerprint"], support.spec_fingerprint(effective))

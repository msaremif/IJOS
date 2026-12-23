"""Stage gates.

Row 21 of the required tests (SPECIFICATION section 6).
"""

from __future__ import annotations

from tests import support
from tests.support import AUTHORIZED, BLOCKED, PENDING, SyntheticCase

NOT_AUTHORIZED_STAGES = ("RESEARCH", "SYNTHESIS", "WRITING", "MACHINE_COMPLETE")


class StageGateTests(SyntheticCase):
    def test_gate_for_a_stage_of_an_attested_skill_authorizes_at_once(self) -> None:
        box = self.box
        workspace = box.authorize()

        gate = box.gate(workspace, "RESEARCH")

        self.assert_status(gate, AUTHORIZED)
        state = box.state(workspace)
        self.assertIsNone(state["pending"])
        self.assertEqual(state["authorization"]["status"], AUTHORIZED)
        self.assertEqual(state["authorization"]["stage"], "RESEARCH")
        self.assertEqual(state["authorization"]["authorized_stages"], ["DISCOVERY", "RESEARCH"])

    def test_gate_for_the_next_stage_requires_its_skill_when_it_was_not_attested(self) -> None:
        box = self.box
        workspace = box.authorize()

        gate = box.gate(workspace, "SYNTHESIS")

        self.assert_status(gate, PENDING)
        self.assertNotIn(AUTHORIZED, gate.out)
        state = box.state(workspace)
        self.assertEqual(state["pending"]["purpose"], "gate")
        self.assertEqual(state["pending"]["stage"], "SYNTHESIS")
        self.assertEqual(box.pending_files(workspace), [support.SYNTHESIS])
        self.assertEqual(state["authorization"]["authorized_stages"], ["DISCOVERY"])
        self.assertIn(str(box.path(support.SYNTHESIS)), gate.out)

        attest = box.attest(workspace)

        self.assert_status(attest, AUTHORIZED)
        state = box.state(workspace)
        self.assertEqual(state["authorization"]["stage"], "SYNTHESIS")
        self.assertEqual(state["authorization"]["authorized_stages"], ["DISCOVERY", "SYNTHESIS"])
        self.assertIn(support.SYNTHESIS, state["attested"])
        self.assert_status(box.gate(workspace, "SYNTHESIS"), AUTHORIZED)

    def test_wrong_answer_does_not_pass_a_gate(self) -> None:
        box = self.box
        workspace = box.authorize()
        self.assert_status(box.gate(workspace, "WRITING"), PENDING)

        failed = box.attest(workspace, answers=box.answers(workspace, wrong=[support.WRITING]))

        self.assert_status(failed, PENDING)
        self.assertNotIn("WRITING", box.state(workspace)["authorization"]["authorized_stages"])
        self.assertEqual(box.pending_files(workspace), [support.WRITING])
        self.assert_status(box.attest(workspace), AUTHORIZED)

    def test_every_stage_of_the_pipeline_asks_for_its_skill_once(self) -> None:
        box = self.box
        workspace = box.authorize(session=support.SESSION)
        expected = {
            "RESEARCH": [],
            "SYNTHESIS": [support.SYNTHESIS],
            "WRITING": [support.WRITING],
            "MACHINE_COMPLETE": [],
        }
        for stage, files in expected.items():
            with self.subTest(stage=stage):
                gate = box.gate(workspace, stage, "--session", support.SESSION)

                self.assertEqual(box.pending_files(workspace), files)
                if files:
                    self.assert_status(gate, PENDING)
                    self.assert_status(box.attest(workspace), AUTHORIZED)
                else:
                    self.assert_status(gate, AUTHORIZED)
                self.assertEqual(box.state(workspace)["authorization"]["stage"], stage)
        authorization = box.state(workspace)["authorization"]
        self.assertEqual(authorization["authorized_stages"], list(support.STAGES))
        self.assertEqual(box.events(workspace).count("GATE_AUTHORIZED"), 4)
        self.assertEqual(
            sorted(box.state(workspace)["attested"]),
            sorted([support.GOVERNING, support.PROCESS, *support.SKILL_FILES]),
        )

    def test_gate_records_the_stage_authorization(self) -> None:
        box = self.box
        workspace = box.authorize()

        box.pass_gate(workspace, "SYNTHESIS")

        history = box.state(workspace)["history"]
        self.assertEqual(history[-1]["event"], "GATE_AUTHORIZED")
        self.assertEqual(history[-1]["detail"]["stage"], "SYNTHESIS")
        self.assertRegex(history[-1]["at"], support.TIMESTAMP_PATTERN)
        report = box.report(workspace)
        self.assertIn(AUTHORIZED, report)
        self.assertIn("SYNTHESIS", report)

    def test_repeated_gate_prints_the_open_challenge_again(self) -> None:
        box = self.box
        workspace = box.authorize()
        first = box.gate(workspace, "SYNTHESIS")
        pending = box.state(workspace)["pending"]

        second = box.gate(workspace, "SYNTHESIS")

        self.assert_status(second, PENDING)
        self.assertEqual(box.state(workspace)["pending"], pending)
        self.assertEqual(second.next_action(), first.next_action())

    def test_gate_without_any_warmup_is_blocked(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        for stage in NOT_AUTHORIZED_STAGES:
            with self.subTest(stage=stage):
                self.assert_blocked(box.gate(workspace, stage))
        self.assertFalse(workspace.exists())

    def test_gate_before_the_attestation_is_blocked(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        self.assert_status(box.warmup(project), PENDING)
        for stage in support.STAGES:
            with self.subTest(stage=stage):
                gate = box.gate(workspace, stage)

                self.assert_blocked(gate)
        state = box.state(workspace)
        self.assertEqual(state["authorization"]["authorized_stages"], [])
        self.assertEqual(state["authorization"]["status"], PENDING)
        self.assertIsNotNone(state["pending"], "the open challenge is kept")
        self.assert_status(box.attest(workspace, "--product", "ARTICLE"), AUTHORIZED)

    def test_gate_after_a_blocked_warmup_is_blocked(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.authorize(project)
        box.remove("Knowledge/style-guide-v1.md")
        self.assert_blocked(box.resume(project), failed=["D1", "D2"])

        for stage in support.STAGES:
            with self.subTest(stage=stage):
                self.assert_blocked(box.gate(workspace, stage))
        self.assertEqual(box.state(workspace)["authorization"]["status"], BLOCKED)

    def test_gate_requires_the_governing_file_again_when_it_changed(self) -> None:
        box = self.box
        workspace = box.authorize()
        box.append(support.GOVERNING, "A governing line added after the run was authorized.")

        status = box.status(workspace)
        gate = box.gate(workspace, "RESEARCH")

        self.assert_status(status, support.VALID)
        self.assert_status(gate, PENDING)
        self.assertEqual(box.pending_files(workspace), [support.GOVERNING])
        self.assertNotIn("RESEARCH", box.state(workspace)["authorization"]["authorized_stages"])
        self.assert_status(box.attest(workspace), AUTHORIZED)
        self.assertEqual(
            box.state(workspace)["attested"][support.GOVERNING]["sha256"],
            support.file_sha256(box.path(support.GOVERNING)),
        )
        self.assert_status(box.gate(workspace, "RESEARCH"), AUTHORIZED)

    def test_gate_for_a_dossier_asks_for_the_stage_skill_only(self) -> None:
        box = self.box
        workspace = box.authorize(product="DOSSIER", depth="COMPACT")

        self.assert_status(box.gate(workspace, "RESEARCH"), AUTHORIZED)
        gate = box.gate(workspace, "WRITING")

        self.assert_status(gate, PENDING)
        self.assertEqual(box.pending_files(workspace), [support.WRITING])

    def test_gate_that_resolves_an_article_into_a_dossier_requires_the_profile(self) -> None:
        box = self.box
        workspace = box.authorize(product="ARTICLE")

        gate = box.gate(workspace, "RESEARCH", "--product", "DOSSIER", "--depth", "COMPACT")

        self.assert_status(gate, PENDING)
        self.assertEqual(box.pending_files(workspace), [support.PROFILE])
        self.assertNotIn("RESEARCH", box.state(workspace)["authorization"]["authorized_stages"])
        self.assert_status(box.attest(workspace), AUTHORIZED)
        state = box.state(workspace)
        self.assertEqual(state["output"], {"product_type": "DOSSIER", "depth_preset": "COMPACT"})
        self.assertEqual(
            box.record(workspace)["methodology"]["fingerprint"],
            box.fingerprint(support.DOSSIER_SET),
        )
        self.assertEqual(box.events(workspace).count("PRODUCT_DECLARED"), 2)

    def test_gate_that_resolves_an_article_into_a_lite_run_requires_the_lite_profile(self) -> None:
        box = self.box
        workspace = box.authorize(product="ARTICLE")

        gate = box.gate(workspace, "RESEARCH", "--product", "LITE")

        self.assert_status(gate, PENDING)
        self.assertEqual(box.pending_files(workspace), [support.LITE_PROFILE])
        self.assertNotIn("RESEARCH", box.state(workspace)["authorization"]["authorized_stages"])
        self.assert_status(box.attest(workspace), AUTHORIZED)
        state = box.state(workspace)
        self.assertEqual(state["output"], {"product_type": "LITE", "depth_preset": None})
        self.assertEqual(
            box.record(workspace)["methodology"]["fingerprint"], box.fingerprint(support.LITE_SET)
        )
        self.assertEqual(box.events(workspace).count("PRODUCT_DECLARED"), 2)

    def test_gate_resolves_an_uncertain_product_into_a_lite_run(self) -> None:
        box = self.box
        workspace = box.authorize(product="UNCERTAIN")

        gate = box.gate(workspace, "RESEARCH", "--product", "LITE")

        self.assert_status(gate, AUTHORIZED)
        self.assertEqual(
            box.state(workspace)["output"], {"product_type": "LITE", "depth_preset": None}
        )
        self.assertEqual(box.record(workspace)["methodology"]["effective"], list(support.LITE_SET))

    def test_gate_resolves_an_uncertain_product_into_a_corpus_run(self) -> None:
        box = self.box
        workspace = box.authorize(product="UNCERTAIN")

        gate = box.gate(workspace, "RESEARCH", "--product", "CORPUS")

        self.assert_status(gate, AUTHORIZED)
        self.assertEqual(
            box.state(workspace)["output"], {"product_type": "CORPUS", "depth_preset": None}
        )
        self.assertEqual(
            box.record(workspace)["methodology"]["effective"], list(support.CORPUS_SET)
        )

    def test_gate_with_a_depth_for_a_corpus_run_is_a_usage_error(self) -> None:
        box = self.box
        workspace = box.authorize(product="CORPUS")
        before = box.state_path(workspace).read_bytes()

        result = box.gate(workspace, "RESEARCH", "--depth", "COMPACT")

        self.assert_usage_error(result)
        self.assertEqual(box.state_path(workspace).read_bytes(), before)

    def test_gate_with_a_depth_for_a_lite_run_is_a_usage_error(self) -> None:
        box = self.box
        workspace = box.authorize(product="LITE")
        before = box.state_path(workspace).read_bytes()

        result = box.gate(workspace, "RESEARCH", "--depth", "COMPACT")

        self.assert_usage_error(result)
        self.assertEqual(box.state_path(workspace).read_bytes(), before)

    def test_gate_resolves_an_uncertain_product(self) -> None:
        box = self.box
        workspace = box.authorize(product="UNCERTAIN")

        gate = box.gate(workspace, "RESEARCH", "--product", "DOSSIER", "--depth", "COMPREHENSIVE")

        self.assert_status(gate, AUTHORIZED)
        self.assertEqual(
            box.state(workspace)["output"],
            {"product_type": "DOSSIER", "depth_preset": "COMPREHENSIVE"},
        )
        self.assertIn("DOSSIER (COMPREHENSIVE)", gate.out)

        article = box.gate(workspace, "RESEARCH", "--product", "ARTICLE")

        self.assert_status(article, AUTHORIZED)
        self.assertEqual(
            box.state(workspace)["output"], {"product_type": "ARTICLE", "depth_preset": None}
        )
        self.assertEqual(
            box.record(workspace)["methodology"]["effective"], list(support.ARTICLE_SET)
        )

    def test_gate_with_an_invalid_stage_product_or_depth_is_a_usage_error(self) -> None:
        box = self.box
        workspace = box.authorize()
        before = box.state_path(workspace).read_bytes()
        attempts = (
            ("PUBLICATION",),
            ("research",),
            ("RESEARCH", "--product", "REPORT"),
            ("RESEARCH", "--depth", "COMPACT"),
            ("RESEARCH", "--product", "ARTICLE", "--depth", "COMPACT"),
            ("RESEARCH", "--product", "DOSSIER", "--depth", "FULL"),
        )
        for stage, *options in attempts:
            with self.subTest(stage=stage, options=options):
                result = box.gate(workspace, stage, *options)

                self.assert_usage_error(result)
                self.assertEqual(box.state_path(workspace).read_bytes(), before)

    def test_gate_reverifies_the_repository_identity(self) -> None:
        box = self.box
        workspace = box.authorize()
        manifest = box.manifest()
        manifest["repository"]["root_commit"] = "1" * 40
        box.write_manifest(manifest)

        gate = box.gate(workspace, "RESEARCH")

        self.assert_blocked(gate)
        self.assertIn("R3", gate.out)
        self.assertEqual(box.state(workspace)["authorization"]["status"], BLOCKED)

    def test_gate_reverifies_run_state_consistency(self) -> None:
        box = self.box
        workspace = box.authorize()
        (workspace / support.RUN_STATE_FILE).write_text("{not json", encoding="utf-8")

        gate = box.gate(workspace, "RESEARCH")

        self.assert_blocked(gate)
        self.assertEqual(box.state(workspace)["authorization"]["status"], BLOCKED)

    def test_gate_reads_the_product_recorded_in_run_state(self) -> None:
        box = self.box
        workspace = box.authorize(product="UNCERTAIN")
        box.write_run_state(
            workspace,
            {
                "stage": "RESEARCH",
                "ijos_version": support.CURRENT_VERSION,
                "product_type": "DOSSIER",
                "depth_preset": "COMPACT",
            },
        )

        gate = box.gate(workspace, "RESEARCH")

        self.assert_status(gate, AUTHORIZED)
        self.assertEqual(
            box.state(workspace)["output"], {"product_type": "DOSSIER", "depth_preset": "COMPACT"}
        )

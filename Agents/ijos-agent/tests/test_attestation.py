"""Read attestation: no dependency on conversational memory.

Row 18 of the required tests (SPECIFICATION sections 4, 4.5 and 4.6).
"""

from __future__ import annotations

import json
import shutil
import unicodedata
from pathlib import Path

from tests import support
from tests.support import AUTHORIZED, BLOCKED, PENDING, SyntheticCase

FILE_CHANGED = "a file changed during the Warm-up; run warmup again"
TAMPERED = "state file was modified outside the controller"
NEW_SESSION = "new session: run warmup --mode resume"
SHORT_NAME_LINE = f"**Short name:** {support.SKILLS[0].short_name} (Discovery)"
ACCENTED_LINES = (
    "Ligne synthétique numéro un, dédiée à la normalisation des caractères.",
    "Ligne synthétique numéro deux, dédiée à la normalisation des caractères.",
)


def crafted_skill(extra: tuple[str, ...]) -> str:
    """A Discovery Skill whose only lines of 30 to 300 characters are the given ones.

    The identity header stays valid; its short-name line is itself not ASCII.
    """
    short = [f"Short line {number:04d}." for number in range(1, 41)]
    lines = [
        "# Skill 01 - Discovery",
        "",
        SHORT_NAME_LINE,
        "**Version:** 1.0",
        "",
        *short[:20],
        *extra,
        *short[20:],
    ]
    return "\n".join(lines) + "\n"


class NewCycleTests(SyntheticCase):
    """Every Warm-up starts a new cycle; nothing carries over."""

    def test_new_cycle_clears_attestation_and_issues_a_new_challenge(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.authorize(project, session="session-one")
        box.pass_gate(workspace, "SYNTHESIS", "--session", "session-one")
        first = box.state(workspace)
        self.assertEqual(len(first["attested"]), 4)

        resumed = box.resume(project, session="session-two")

        self.assert_status(resumed, PENDING)
        state = box.state(workspace)
        authorization = state["authorization"]
        self.assertEqual(state["attested"], {})
        self.assertEqual(authorization["status"], PENDING)
        self.assertEqual(authorization["authorized_stages"], [])
        self.assertIsNone(authorization["authorized_at"])
        self.assertEqual(authorization["failed_attestations"], 0)
        self.assertEqual(authorization["session"], "session-two")
        self.assertNotEqual(authorization["warmup_id"], first["authorization"]["warmup_id"])
        self.assertEqual(state["pending"]["purpose"], "warmup")
        self.assertEqual(
            box.pending_files(workspace), [support.GOVERNING, support.PROCESS, support.DISCOVERY]
        )
        self.assertNotIn(AUTHORIZED, resumed.out)

    def test_authorization_does_not_carry_over_to_a_new_cycle(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.authorize(project)
        self.assert_status(box.gate(workspace, "RESEARCH"), AUTHORIZED)

        self.assert_status(box.resume(project), PENDING)

        for stage in support.STAGES:
            self.assert_blocked(box.gate(workspace, stage))
        status = box.status(workspace)
        self.assertEqual(status.status, PENDING)
        self.assertEqual(status.code, support.EXIT_BLOCKED)
        self.assert_status(box.attest(workspace), AUTHORIZED)
        self.assertEqual(box.state(workspace)["authorization"]["authorized_stages"], ["DISCOVERY"])

    def test_challenges_are_drawn_at_random(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        self.assert_status(box.warmup(project), PENDING)
        drawn = set()
        for _cycle in range(6):
            drawn.add(tuple(number for _file, number, _text in box.challenged_lines(workspace)))
            self.assert_status(box.resume(project), PENDING)

        self.assertGreater(len(drawn), 1, "six cycles drew the same lines every time")

    def test_attest_without_an_open_challenge_reports_the_current_status(self) -> None:
        box = self.box
        workspace = box.authorize()
        before = box.state_path(workspace).read_bytes()

        result = box.attest(workspace, answers="@@ AGENTS.md:1\n# AGENTS.md\n")

        self.assert_status(result, AUTHORIZED)
        self.assertEqual(box.state_path(workspace).read_bytes(), before)

        declared = box.attest(workspace, "--product", "DOSSIER", answers="")

        self.assert_status(declared, AUTHORIZED)
        self.assertEqual(box.state(workspace)["output"]["product_type"], "ARTICLE")
        self.assertEqual(box.state_path(workspace).read_bytes(), before)

    def test_gate_from_a_different_session_is_blocked(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.authorize(project, session="session-one")

        other = box.gate(workspace, "RESEARCH", "--session", "session-two")

        self.assert_blocked(other)
        self.assertIn(NEW_SESSION, other.out)
        self.assertNotIn("RESEARCH", box.state(workspace)["authorization"]["authorized_stages"])
        self.assertEqual(box.events(workspace)[-1], "GATE_BLOCKED")
        missing = box.gate(workspace, "RESEARCH")
        self.assert_blocked(missing)
        self.assertIn(NEW_SESSION, missing.out)
        self.assert_usage_error(box.gate(workspace, "RESEARCH", "--session", ""))
        self.assertNotIn("RESEARCH", box.state(workspace)["authorization"]["authorized_stages"])
        self.assert_status(box.gate(workspace, "RESEARCH", "--session", "session-one"), AUTHORIZED)

    def test_new_session_starts_its_own_cycle_and_the_old_one_loses_the_run(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.authorize(project, session="session-one")

        self.assert_status(box.resume(project, session="session-two"), PENDING)
        self.assert_status(box.attest(workspace), AUTHORIZED)

        self.assert_status(box.gate(workspace, "RESEARCH", "--session", "session-two"), AUTHORIZED)
        self.assert_blocked(box.gate(workspace, "RESEARCH", "--session", "session-one"))

    def test_copied_state_file_does_not_authorize_another_workspace(self) -> None:
        box = self.box
        workspace = box.authorize()
        other = box.project("Company One") / "IJOS-Topic-Two"
        other.mkdir(parents=True)
        shutil.copy2(box.state_path(workspace), box.state_path(other))

        self.assert_blocked(box.gate(other, "RESEARCH"))
        self.assert_blocked(box.status(other))
        self.assert_blocked(box.attest(other, answers=""))


class AnswerCheckingTests(SyntheticCase):
    """Answers are checked against the current content of the files."""

    def setUp(self) -> None:
        super().setUp()
        self.project = self.box.project()
        self.workspace = self.box.workspace(self.project)
        self.assert_status(self.box.warmup(self.project), PENDING)

    def test_wrong_line_fails_and_draws_a_new_challenge_for_that_file(self) -> None:
        box, workspace = self.box, self.workspace
        before = {item["file"]: item for item in box.pending_items(workspace)}
        expected_texts = [text for _file, _number, text in box.challenged_lines(workspace)]

        result = box.attest(
            workspace,
            "--product",
            "ARTICLE",
            answers=box.answers(workspace, wrong=[support.PROCESS]),
        )

        self.assert_status(result, PENDING)
        self.assertNotIn(AUTHORIZED, result.out)
        self.assertIn(support.PROCESS, result.lines[1])
        state = box.state(workspace)
        self.assertEqual(sorted(state["attested"]), sorted([support.GOVERNING, support.DISCOVERY]))
        self.assertEqual(state["authorization"]["failed_attestations"], 1)
        self.assertEqual(state["authorization"]["authorized_stages"], [])
        self.assertEqual(box.pending_files(workspace), [support.PROCESS])
        self.assertIn("ATTESTATION_FAILED", box.events(workspace))
        self.assertEqual(len(box.pending_items(workspace)[0]["lines"]), 3)
        self.assertNotEqual(state["pending"]["issued_at"], "")
        self.assertEqual(
            before[support.PROCESS]["sha256"], box.pending_items(workspace)[0]["sha256"]
        )
        for text in expected_texts:
            self.assertNotIn(text, result.out, "an expected line was printed")
        for _file, _number, text in box.challenged_lines(workspace):
            self.assertNotIn(text, result.out, "a line of the new challenge was printed")

        self.assert_status(box.attest(workspace), AUTHORIZED)

    def test_text_of_another_line_of_the_same_file_fails(self) -> None:
        box, workspace = self.box, self.workspace
        blocks = []
        for item in box.pending_items(workspace):
            lines = support.read_lines(Path(item["read_path"]))
            requested = {int(entry["line"]) for entry in item["lines"]}
            other = next(
                text
                for number, text in enumerate(lines, start=1)
                if number not in requested and " sentence " in text
            )
            blocks.extend(f"@@ {item['file']}:{number}\n{other}\n" for number in sorted(requested))

        result = box.attest(workspace, "--product", "ARTICLE", answers="".join(blocks))

        self.assert_status(result, PENDING)
        self.assertEqual(box.state(workspace)["attested"], {})
        self.assertEqual(box.state(workspace)["authorization"]["failed_attestations"], 1)

    def test_correct_text_under_another_line_number_fails(self) -> None:
        box, workspace = self.box, self.workspace
        shifted = "".join(
            f"@@ {file}:{number + 1}\n{text}\n"
            for file, number, text in box.challenged_lines(workspace)
        )

        result = box.attest(workspace, "--product", "ARTICLE", answers=shifted)

        self.assert_status(result, PENDING)
        self.assertEqual(box.state(workspace)["attested"], {})

    def test_altered_line_fails(self) -> None:
        box, workspace = self.box, self.workspace
        alterations = {
            "another letter case": str.upper,
            "truncated": lambda text: text[:-5],
            "first word dropped": lambda text: text.split(" ", 1)[1],
            "one character changed": lambda text: text[:10] + "#" + text[11:],
            "empty": lambda _text: "",
        }
        for label, alter in alterations.items():
            with self.subTest(alteration=label):
                if box.state(workspace)["authorization"]["failed_attestations"] == 2:
                    self.assert_status(box.resume(self.project), PENDING)
                governing = [
                    row for row in box.challenged_lines(workspace) if row[0] == support.GOVERNING
                ]
                self.assertTrue(all(alter(text) != text for _file, _number, text in governing))
                answers = "".join(
                    f"@@ {file}:{number}\n{alter(text)}\n" for file, number, text in governing
                )

                result = box.attest(workspace, "--product", "ARTICLE", answers=answers)

                self.assert_status(result, PENDING)
                self.assertNotIn(support.GOVERNING, box.state(workspace)["attested"])

    def test_file_changed_after_the_challenge_fails(self) -> None:
        box = self.box
        for index, path in enumerate((support.GOVERNING, support.PROCESS, support.DISCOVERY), 1):
            with self.subTest(path=path):
                project = box.project(f"Subject {index}")
                workspace = box.workspace(project)
                self.assert_status(box.warmup(project), PENDING)
                answers = box.answers(workspace)
                original = box.read(path)
                box.append(
                    path, "A line appended after the challenge was issued, for the test only."
                )

                result = box.attest(workspace, "--product", "ARTICLE", answers=answers)

                self.assert_blocked(result)
                self.assertIn(FILE_CHANGED, result.out)
                state = box.state(workspace)
                self.assertEqual(state["authorization"]["status"], BLOCKED)
                self.assertEqual(state["authorization"]["reason"], FILE_CHANGED)
                self.assertEqual(state["attested"], {})
                box.write(path, original)
                self.assert_blocked(box.attest(workspace, "--product", "ARTICLE", answers=answers))

    def test_three_failed_attestations_block_the_cycle(self) -> None:
        box, workspace = self.box, self.workspace

        first = box.attest(
            workspace,
            "--product",
            "ARTICLE",
            answers=box.answers(workspace, wrong=[support.PROCESS]),
        )
        second = box.attest(workspace, answers=box.answers(workspace, wrong=[support.PROCESS]))
        self.assert_status(first, PENDING)
        self.assert_status(second, PENDING)
        self.assertEqual(box.state(workspace)["authorization"]["failed_attestations"], 2)

        third = box.attest(workspace, answers=box.answers(workspace, wrong=[support.PROCESS]))

        self.assert_blocked(third)
        state = box.state(workspace)
        self.assertEqual(state["authorization"]["status"], BLOCKED)
        self.assertEqual(state["authorization"]["failed_attestations"], 3)
        self.assertEqual(state["authorization"]["authorized_stages"], [])
        self.assertIsNone(state["pending"])
        self.assertEqual(box.events(workspace).count("ATTESTATION_FAILED"), 3)
        self.assert_blocked(box.attest(workspace, answers=""))
        self.assert_blocked(box.gate(workspace, "RESEARCH"))
        self.assert_blocked(box.status(workspace))

        self.assert_status(box.resume(self.project), PENDING)
        self.assertEqual(box.state(workspace)["authorization"]["failed_attestations"], 0)
        self.assert_status(box.attest(workspace), AUTHORIZED)

    def test_partial_submission_keeps_the_rest_of_the_challenge_open(self) -> None:
        box, workspace = self.box, self.workspace
        challenged = box.challenged_lines(workspace)
        first = "".join(
            f"@@ {file}:{number}\n{text}\n"
            for file, number, text in challenged
            if file == support.GOVERNING
        )
        rest = "".join(
            f"@@ {file}:{number}\n{text}\n"
            for file, number, text in challenged
            if file != support.GOVERNING
        )

        partial = box.attest(workspace, "--product", "ARTICLE", answers=first)

        self.assert_status(partial, PENDING)
        self.assertEqual(sorted(box.state(workspace)["attested"]), [support.GOVERNING])
        self.assertEqual(box.state(workspace)["authorization"]["failed_attestations"], 0)
        self.assertEqual(box.pending_files(workspace), [support.PROCESS, support.DISCOVERY])
        self.assertEqual(
            box.challenged_lines(workspace),
            [row for row in challenged if row[0] != support.GOVERNING],
        )

        self.assert_status(box.attest(workspace, answers=rest), AUTHORIZED)

    def test_empty_or_unrelated_submission_authorizes_nothing(self) -> None:
        box, workspace = self.box, self.workspace
        before = box.state_path(workspace).read_bytes()
        submissions = {
            "empty": "",
            "blank lines": "\n\n",
            "another file": "@@ README.md:3\nA line of a file that was not challenged at all.\n",
            "no header": "A line of text without any header in front of it.\n",
            "broken JSON": '{"answers": [',
            "JSON without answers": '{"lines": []}',
        }
        for label, text in submissions.items():
            with self.subTest(submission=label):
                result = box.attest(workspace, answers=text)

                self.assertNotEqual(result.code, support.EXIT_OK, result.describe())
                self.assert_no_traceback(result)
                self.assertNotIn(support.STATUS_PREFIX + AUTHORIZED, result.out)
                self.assertEqual(box.state_path(workspace).read_bytes(), before)

    def test_answers_are_accepted_in_json_form(self) -> None:
        box, workspace = self.box, self.workspace

        result = box.attest(workspace, "--product", "ARTICLE", answers=box.answers_json(workspace))

        self.assert_status(result, AUTHORIZED)

    def test_answers_are_accepted_from_an_answers_file(self) -> None:
        box, workspace = self.box, self.workspace
        answers = box.root / "answers.txt"
        answers.write_text(box.answers(workspace), encoding="utf-8")

        result = box.run(
            "attest",
            "--workspace",
            str(workspace),
            "--product",
            "ARTICLE",
            "--answers-file",
            str(answers),
        )

        self.assert_status(result, AUTHORIZED)

    def test_missing_answers_file_is_a_usage_error(self) -> None:
        box, workspace = self.box, self.workspace
        before = box.state_path(workspace).read_bytes()

        result = box.run(
            "attest",
            "--workspace",
            str(workspace),
            "--product",
            "ARTICLE",
            "--answers-file",
            str(box.root / "no-such-answers.txt"),
        )

        self.assert_usage_error(result)
        self.assertEqual(box.state_path(workspace).read_bytes(), before)

    def test_read_tool_line_number_prefix_is_dropped(self) -> None:
        box = self.box
        prefixes = {"arrow": "{number:>6}\u2192{text}", "tab": "{number:>6}\t{text}"}
        for index, (label, template) in enumerate(prefixes.items(), start=1):
            with self.subTest(prefix=label):
                project = box.project(f"Subject {index}")
                workspace = box.workspace(project)
                self.assert_status(box.warmup(project), PENDING)
                answers = "".join(
                    f"@@ {file}:{number}\n{template.format(number=number, text=text)}\n"
                    for file, number, text in box.challenged_lines(workspace)
                )

                result = box.attest(workspace, "--product", "ARTICLE", answers=answers)

                self.assert_status(result, AUTHORIZED)

    def test_whitespace_runs_and_invisible_characters_are_normalized(self) -> None:
        box, workspace = self.box, self.workspace
        invisible = "\u200b\u200c\u200d\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\ufeff"
        answers = "".join(
            f"@@ {file}:{number}\n \t {text.replace(' ', '  \t ')}{invisible}   \r\n"
            for file, number, text in box.challenged_lines(workspace)
        )

        result = box.attest(workspace, "--product", "ARTICLE", answers=answers)

        self.assert_status(result, AUTHORIZED)

    def test_answers_may_name_the_file_by_its_read_path(self) -> None:
        box, workspace = self.box, self.workspace
        answers = "".join(
            f"@@ {box.path(file)}:{number}\n{text}\n"
            for file, number, text in box.challenged_lines(workspace)
        )

        result = box.attest(workspace, "--product", "ARTICLE", answers=answers)

        self.assert_status(result, AUTHORIZED)


class ChallengeShapeTests(SyntheticCase):
    """Which lines are asked for (SPECIFICATION 4.5, brief A.9)."""

    def _challenge(self, name: str) -> dict[str, list[int]]:
        box = self.box
        project = box.project(name)
        self.assert_status(box.warmup(project), PENDING)
        return {
            item["file"]: [int(entry["line"]) for entry in item["lines"]]
            for item in box.pending_items(box.workspace(project))
        }

    def test_two_lines_for_files_up_to_400_lines_and_three_for_longer_files(self) -> None:
        box = self.box
        self.assertLessEqual(len(support.read_lines(box.path(support.GOVERNING))), 400)
        self.assertGreater(len(support.read_lines(box.path(support.PROCESS))), 400)

        challenge = self._challenge("Subject 0")

        self.assertEqual(len(challenge[support.GOVERNING]), 2)
        self.assertEqual(len(challenge[support.PROCESS]), 3)
        self.assertEqual(len(challenge[support.DISCOVERY]), 2)

        base = support.read_lines(box.path(support.DISCOVERY))
        filler = support.sentences("Discovery filler", support.CURRENT_CANON, 400)
        for index, (size, expected) in enumerate(((400, 2), (401, 3)), start=1):
            with self.subTest(lines=size):
                lines = [*base, *filler][:size]
                box.write(support.DISCOVERY, "\n".join(lines) + "\n")
                box.commit(f"test: a Discovery Skill of {size} lines")
                self.assertEqual(len(support.read_lines(box.path(support.DISCOVERY))), size)

                challenge = self._challenge(f"Subject {index}")

                self.assertEqual(len(challenge[support.DISCOVERY]), expected)

    def test_challenged_lines_have_30_to_300_characters_and_are_ascii_when_enough_exist(
        self,
    ) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        self.assert_status(box.warmup(project), PENDING)
        for _cycle in range(5):
            for file, number, text in box.challenged_lines(workspace):
                self.assertTrue(30 <= len(text.strip()) <= 300, f"{file}:{number}")
                self.assertTrue(text.isascii(), f"{file}:{number} is not ASCII")
            self.assert_status(box.resume(project), PENDING)

    def test_challenge_is_spread_across_the_file(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        self.assert_status(box.warmup(project), PENDING)
        eligible: dict[str, list[int]] = {}
        for path in (support.GOVERNING, support.PROCESS, support.DISCOVERY):
            lines = support.read_lines(box.path(path))
            numbers = [
                number
                for number, text in enumerate(lines, start=1)
                if 30 <= len(text.strip()) <= 300 and text.isascii()
            ]
            texts = [lines[number - 1] for number in numbers]
            self.assertEqual(len(set(texts)), len(texts), f"{path}: eligible lines are unique")
            eligible[path] = numbers
        for _cycle in range(5):
            for item in box.pending_items(workspace):
                pool = eligible[item["file"]]
                chosen = [int(entry["line"]) for entry in item["lines"]]
                count = len(chosen)
                self.assertEqual(chosen, sorted(set(chosen)), item["file"])
                for part, number in enumerate(chosen):
                    rank = pool.index(number)
                    low = len(pool) * part // count - 1
                    high = len(pool) * (part + 1) // count
                    self.assertTrue(low <= rank <= high, f"{item['file']}: segment {part}")
            self.assert_status(box.resume(project), PENDING)

    def test_file_with_too_few_ascii_lines_is_challenged_on_any_eligible_line(self) -> None:
        box = self.box
        box.write(support.DISCOVERY, crafted_skill(ACCENTED_LINES))
        box.commit("test: a Discovery Skill whose long lines are not ASCII")
        project = box.project()
        workspace = box.workspace(project)

        self.assert_status(box.warmup(project), PENDING)

        allowed = {SHORT_NAME_LINE, *ACCENTED_LINES}
        lines = [
            text for file, _n, text in box.challenged_lines(workspace) if file == support.DISCOVERY
        ]
        self.assertEqual(len(lines), 2)
        self.assertLessEqual(set(lines), allowed)
        self.assertTrue(all(not text.isascii() for text in lines))

    def test_unicode_composition_is_normalized_before_comparison(self) -> None:
        box = self.box
        box.write(support.DISCOVERY, crafted_skill(ACCENTED_LINES))
        box.commit("test: a Discovery Skill whose long lines are not ASCII")
        project = box.project()
        workspace = box.workspace(project)
        self.assert_status(box.warmup(project), PENDING)
        answers = "".join(
            f"@@ {file}:{number}\n{unicodedata.normalize('NFD', text)}\n"
            for file, number, text in box.challenged_lines(workspace)
        )
        self.assertNotEqual(answers, unicodedata.normalize("NFC", answers))

        result = box.attest(workspace, "--product", "ARTICLE", answers=answers)

        self.assert_status(result, AUTHORIZED)

    def test_ascii_lines_are_preferred_over_other_eligible_lines(self) -> None:
        box = self.box
        ascii_lines = (
            "An ASCII line of the crafted Skill, long enough to be asked for, one.",
            "An ASCII line of the crafted Skill, long enough to be asked for, two.",
        )
        too_short = "An ASCII line of 29 characters"[:29]
        too_long = " ".join(["An ASCII line that is longer than three hundred characters."] * 6)
        self.assertEqual((len(too_short), len(too_long) > 300), (29, True))
        box.write(
            support.DISCOVERY,
            crafted_skill((too_long, *ACCENTED_LINES, too_short, *ascii_lines, too_long + "!")),
        )
        box.commit("test: a Discovery Skill with two ASCII lines of 30 to 300 characters")
        project = box.project()
        workspace = box.workspace(project)
        self.assert_status(box.warmup(project), PENDING)
        for _cycle in range(4):
            lines = [
                text
                for file, _n, text in box.challenged_lines(workspace)
                if file == support.DISCOVERY
            ]
            self.assertEqual(sorted(lines), sorted(ascii_lines))
            self.assert_status(box.resume(project), PENDING)

    def test_file_without_any_eligible_line_is_challenged_on_its_longest_lines(self) -> None:
        box = self.box
        longest = ("Longest profile line, 29 chr.", "Second longest line, 28 chr.")
        self.assertEqual([len(line) for line in longest], [29, 28])
        body = [f"Short line {number:04d}." for number in range(1, 31)]
        profile = ["# Dossier Product Profile", "", "**Version:** v1", "", *body[:12], longest[1]]
        profile.extend([*body[12:24], longest[0], *body[24:]])
        box.write(support.PROFILE, "\n".join(profile) + "\n")
        box.commit("test: a profile without any line of 30 characters")
        project = box.project()
        workspace = box.workspace(project)
        box.warmup(project)

        self.assert_status(box.attest(workspace, "--product", "DOSSIER"), PENDING)

        lines = [text for _file, _number, text in box.challenged_lines(workspace)]
        self.assertEqual(sorted(lines), sorted(longest))
        self.assert_status(box.attest(workspace), AUTHORIZED)


class EditedStateTests(SyntheticCase):
    """The state file is evidence: an edit outside the controller is rejected."""

    def _assert_rejected(self, workspace: Path) -> None:
        box = self.box
        commands = {
            "gate": box.gate(workspace, "RESEARCH"),
            "status": box.status(workspace),
            "attest": box.attest(workspace, "--product", "ARTICLE", answers=""),
            "rebind": box.rebind(workspace, "D-001"),
        }
        for name, result in commands.items():
            with self.subTest(command=name):
                self.assert_blocked(result)
                self.assertIn(TAMPERED, result.out)

    def test_edited_state_file_is_rejected(self) -> None:
        box = self.box
        project = box.project()
        workspace = box.workspace(project)
        self.assert_status(box.warmup(project), PENDING)
        original = box.state(workspace)
        edits = {
            "status set to AUTHORIZED": lambda state: state["authorization"].update(
                {"status": AUTHORIZED, "authorized_at": "2026-01-05T09:00:00Z"}
            ),
            "stage added": lambda state: state["authorization"]["authorized_stages"].append(
                "WRITING"
            ),
            "challenge removed": lambda state: state.update({"pending": None}),
            "attestation added": lambda state: state["attested"].update(
                {
                    support.GOVERNING: {
                        "sha256": "0" * 64,
                        "at": "2026-01-05T09:00:00Z",
                        "lines": [1],
                    }
                }
            ),
            "product declared": lambda state: state["output"].update({"product_type": "ARTICLE"}),
            "binding moved": lambda state: state["binding"].update({"commit": box.legacy_commit}),
            "history rewritten": lambda state: state["history"].clear(),
        }
        for label, edit in edits.items():
            with self.subTest(edit=label):
                state = json.loads(json.dumps(original))
                edit(state)
                box.save_state(workspace, state, restamp=False)

                self._assert_rejected(workspace)
                resumed = box.resume(project)
                # B1 fails, and a second line tells the owner what to do with the file.
                self.assert_blocked(resumed, failed=["B1"], remediation_lines=2)
                self.assertIn(TAMPERED, resumed.out)
                self.assertEqual(box.state(workspace), state, "a rejected file is left as it is")

    def test_state_file_that_is_not_a_state_is_rejected(self) -> None:
        box = self.box
        workspace = box.authorize()
        for content in ("{not json", "[]", "{}", '{"kind": "ijos-warmup-state"}', ""):
            with self.subTest(content=content):
                box.state_path(workspace).write_text(content, encoding="utf-8")

                self._assert_rejected(workspace)

    def test_unedited_state_file_is_accepted_whatever_its_formatting(self) -> None:
        box = self.box
        workspace = box.authorize()
        state = box.state(workspace)
        box.state_path(workspace).write_text(json.dumps(state, ensure_ascii=True), encoding="utf-8")

        self.assert_status(box.status(workspace), support.VALID)
        self.assert_status(box.gate(workspace, "RESEARCH"), AUTHORIZED)

    def test_removed_state_file_ends_the_authorization(self) -> None:
        box = self.box
        workspace = box.authorize()
        box.state_path(workspace).unlink()

        self.assert_blocked(box.gate(workspace, "RESEARCH"))
        self.assert_blocked(box.status(workspace))

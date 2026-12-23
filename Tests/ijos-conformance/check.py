"""IJOS conformance checks.

Deterministic structural checks for the rules of evidence, decisions and run state
and for those of IJOS V5 (repository 0.5.0; T-34 to T-64). Standard library only; no test
framework, no CI, no third-party dependency. Run it directly:

    python3 Tests/ijos-conformance/check.py

    python3 Tests/ijos-conformance/check.py --config DIR

The second form checks a researcher's own profile and learning log, and nothing else
(`Docs/ijos-process.md` section 9).

Fixtures are project-neutral: generic placeholders only, never material from a real
investigation. Each check asserts one canonical rule and names the methodology
section it enforces.

Judgment-based requirements that cannot be machine-decided are listed in
`CHECKLIST.md` and are not asserted here.
"""

from __future__ import annotations

import copy
import json
import os
import re
import sys
import unicodedata
from collections.abc import Callable, Iterator, Mapping, Sequence
from datetime import date
from itertools import chain, pairwise
from pathlib import Path
from typing import Any, Final, TypeAlias

FIXTURES: Final[Path] = Path(__file__).parent / "fixtures"
REPO: Final[Path] = Path(__file__).resolve().parents[2]

ORIGIN_CLASSES: Final[frozenset[str]] = frozenset(
    {"A1", "A2", "A3", "A4", "B1", "B2", "C", "D", "E"}
)
VERIFICATION_STATES: Final[frozenset[str]] = frozenset(
    {
        "INVESTIGATOR-VERIFIED",
        "INVESTIGATOR-PROVIDED",
        "SYSTEM-VERIFIED",
        "PUBLIC CLAIM",
        "INFERRED",
    }
)
TASK_STATES: Final[frozenset[str]] = frozenset(
    {"PENDING", "RUNNING", "COMPLETE", "FAILED", "BLOCKED", "DEFERRED"}
)
ATTRIBUTION_STATES: Final[frozenset[str]] = frozenset(
    {"VERIFIED", "ATTRIBUTED", "SAME-NAME / UNRESOLVED", "REJECTED MATCH"}
)
BLANK_PAGE_WORDS: Final[int] = 10
SIGNIFICANCE: Final[frozenset[str]] = frozenset(
    {"Central", "Major Supporting", "Contextual"}
)
HIGH_SIGNIFICANCE: Final[frozenset[str]] = frozenset({"Central", "Major Supporting"})
DISPOSITIONS: Final[frozenset[str]] = frozenset(
    {"PROMINENT", "COVERED", "REPOSITIONED", "EXCLUDED"}
)
# Skill 02 section 24: the Disposition each significance indicates without a reason.
INDICATED_DISPOSITIONS: Final[dict[str, frozenset[str]]] = {
    "Central": frozenset({"PROMINENT"}),
    "Major Supporting": frozenset({"PROMINENT", "COVERED"}),
    "Contextual": frozenset({"COVERED"}),
}
NEEDS_REASON: Final[frozenset[str]] = frozenset({"REPOSITIONED", "EXCLUDED"})
CARRIED_AT_LAYER: Final[frozenset[str]] = frozenset({"PROMINENT", "COVERED"})
LIMITED_CONFIDENCE: Final[frozenset[str]] = frozenset({"Low", "Unresolved"})
DIRECTION_MIRROR: Final[dict[str, str]] = {"supports": "weakens", "weakens": "supports"}

Violation: TypeAlias = tuple[str, str]


def load(name: str) -> dict[str, Any]:
    with (FIXTURES / name).open(encoding="utf-8") as handle:
        return json.load(handle)


class Results:
    """Collects check outcomes."""

    def __init__(self) -> None:
        self.rows: list[tuple[str, str, bool, str]] = []

    def record(self, test_id: str, title: str, passed: bool, detail: str = "") -> None:
        self.rows.append((test_id, title, passed, detail))

    @property
    def failed(self) -> list[tuple[str, str, bool, str]]:
        return [row for row in self.rows if not row[2]]

    def report(self) -> int:
        for test_id, title, passed, detail in self.rows:
            mark = "PASS" if passed else "FAIL"
            suffix = f"  -- {detail}" if detail else ""
            print(f"  {mark}  {test_id}  {title}{suffix}")
        print(f"\n{len(self.rows) - len(self.failed)}/{len(self.rows)} checks passed")
        return 1 if self.failed else 0


# --------------------------------------------------------------------------- #
# Skill 01 Stage 3b: evidence provenance and verification state
# --------------------------------------------------------------------------- #


def check_evidence(r: Results) -> None:
    data = load("evidence-records.json")
    records = {rec["id"]: rec for rec in data["records"]}

    # T-01: INVESTIGATOR-VERIFIED survives Discovery -> Synthesis -> Writing.
    carry = data["stage_carry"]
    stages = ("DISCOVERY", "SYNTHESIS", "WRITING")
    by_claim: dict[str, set[str]] = {}
    for stage in stages:
        for row in carry[stage]:
            by_claim.setdefault(row["claim"], set()).add(row["verification_status"])
    stable = all(len(states) == 1 for states in by_claim.values())
    r.record(
        "T-01",
        "Investigator states survive all three stages unchanged",
        stable,
        ""
        if stable
        else f"drifted: { {k: v for k, v in by_claim.items() if len(v) > 1} }",
    )

    # T-02: the two axes never collapse into each other.
    collapsed = [
        rec["id"]
        for rec in data["records"]
        if rec["origin_class"] in VERIFICATION_STATES
        or rec["verification_status"] in ORIGIN_CLASSES
    ]
    vocab_ok = all(
        rec["origin_class"] in ORIGIN_CLASSES
        and rec["verification_status"] in VERIFICATION_STATES
        for rec in data["records"]
    )
    r.record(
        "T-02",
        "Origin authority and verification status stay orthogonal",
        not collapsed and vocab_ok,
        "" if not collapsed else f"collapsed: {collapsed}",
    )

    # T-02b: INVESTIGATOR-VERIFIED is never relabelled as independent authentication.
    iv_claims = {
        row["claim"]
        for stage in stages
        for row in carry[stage]
        if row["verification_status"] == "INVESTIGATOR-VERIFIED"
    }
    relabelled = {
        row["claim"]
        for stage in stages
        for row in carry[stage]
        if row["claim"] in iv_claims and row["verification_status"] == "SYSTEM-VERIFIED"
    }
    r.record(
        "T-02b",
        "Investigator verification is not relabelled as system verification",
        not relabelled,
        "" if not relabelled else f"relabelled: {sorted(relabelled)}",
    )

    # T-02c: INVESTIGATOR-PROVIDED is not silently recoded as PUBLIC CLAIM.
    ip_claims = {
        row["claim"]
        for row in carry["DISCOVERY"]
        if row["verification_status"] == "INVESTIGATOR-PROVIDED"
    }
    downgraded = {
        row["claim"]
        for stage in ("SYNTHESIS", "WRITING")
        for row in carry[stage]
        if row["claim"] in ip_claims and row["verification_status"] == "PUBLIC CLAIM"
    }
    r.record(
        "T-02c",
        "Investigator-provided is not recoded as a public claim",
        not downgraded,
        "" if not downgraded else f"downgraded: {sorted(downgraded)}",
    )

    # T-03: an original record delivered by an intermediary keeps its authority.
    intermediated = [
        rec
        for rec in data["records"]
        if rec["delivery_channel"] not in ("direct", None)
        and rec["underlying_authority"] is not None
    ]
    kept = all(rec["origin_class"].startswith("A") for rec in intermediated)
    r.record(
        "T-03",
        "Intermediary-delivered official records keep class A authority",
        bool(intermediated) and kept,
        "" if kept else "an intermediated original record was demoted below class A",
    )

    # T-04: platform analysis and graph edges never carry class A.
    platform_derived = [
        rec for rec in data["records"] if rec["underlying_authority"] is None
    ]
    no_inherit = all(
        not rec["origin_class"].startswith("A") for rec in platform_derived
    )
    r.record(
        "T-04",
        "Platform analysis and graph edges do not inherit record authority",
        bool(platform_derived) and no_inherit,
        "" if no_inherit else "a platform-derived item was classed A",
    )

    # T-08: reproductions of one authority are not corroboration.
    problems: list[str] = []
    for claim in data["claims"]:
        authorities = {
            records[sid]["underlying_authority"]
            for sid in claim["sources"]
            if sid in records and records[sid]["underlying_authority"]
        }
        if claim["disposition"] == "CORROBORATED" and len(authorities) < 2:
            problems.append(claim["id"])
    r.record(
        "T-08",
        "Repeated reproductions of one authority are not corroboration",
        not problems,
        "" if not problems else f"over-stated: {problems}",
    )


# --------------------------------------------------------------------------- #
# Skill 01 Stage 5b: social media attribution
# --------------------------------------------------------------------------- #


def check_social(r: Results) -> None:
    data = load("evidence-records.json")

    # T-13: an account without an identifier anchor cannot be VERIFIED.
    bad = [
        acct["handle"]
        for acct in data["social_accounts"]
        if not acct["supporting_identifiers"]
        and acct["attribution_state"] in ("VERIFIED", "ATTRIBUTED")
    ]
    vocab_ok = all(
        acct["attribution_state"] in ATTRIBUTION_STATES
        for acct in data["social_accounts"]
    )
    r.record(
        "T-13",
        "Unanchored accounts stay unresolved or rejected",
        not bad and vocab_ok,
        "" if not bad else f"over-attributed: {bad}",
    )

    # T-14: an interaction-only edge is never a documented relationship.
    bad_edges = [
        f"{e['from']}->{e['to']}"
        for e in data["social_edges"]
        if e["basis"] in ("interaction", "follow", "reaction", "self-described")
        and (e["relationship_documented"] or e["origin_class"] != "B2")
    ]
    r.record(
        "T-14",
        "Digital interaction creates no documented relationship",
        not bad_edges,
        "" if not bad_edges else f"promoted: {bad_edges}",
    )


# --------------------------------------------------------------------------- #
# Process section 3b: owner decisions
# --------------------------------------------------------------------------- #


def check_decisions(r: Results) -> None:
    data = load("owner-decisions.json")
    decisions = {d["id"]: d for d in data["decisions"]}
    openers = data["stage_openers"]

    # T-09: every ACTIVE decision applicable to a stage appears in its opener.
    missing: list[str] = []
    for stage, loaded in openers.items():
        for d in data["decisions"]:
            if (
                d["status"] == "ACTIVE"
                and stage in d["applies_to"]
                and d["id"] not in loaded
            ):
                missing.append(f"{stage}:{d['id']}")
    r.record(
        "T-09",
        "Active owner decisions propagate to every applicable stage",
        not missing,
        "" if not missing else f"missing: {missing}",
    )

    # T-10: superseded and withdrawn decisions never reappear.
    reappeared = [
        f"{stage}:{did}"
        for stage, loaded in openers.items()
        for did in loaded
        if decisions.get(did, {}).get("status") in ("SUPERSEDED", "WITHDRAWN")
    ]
    r.record(
        "T-10",
        "Superseded and withdrawn decisions do not reappear",
        not reappeared,
        "" if not reappeared else f"reappeared: {reappeared}",
    )

    # T-10b: supersession is recorded on both decisions.
    broken = [
        d["id"]
        for d in data["decisions"]
        if d["status"] == "SUPERSEDED"
        and (
            "superseded_by" not in d
            or decisions.get(d.get("superseded_by", ""), {}).get("supersedes")
            != d["id"]
        )
    ]
    r.record(
        "T-10b",
        "Supersession is recorded on both decisions",
        not broken,
        "" if not broken else f"one-sided: {broken}",
    )


# --------------------------------------------------------------------------- #
# Process section 4c: run state and resumption
# --------------------------------------------------------------------------- #


def check_run_state(r: Results) -> None:
    data = load("run-state.json")
    vocab_ok = all(t["status"] in TASK_STATES for t in data["tasks"])

    def output_valid(task: dict[str, Any]) -> bool:
        return bool(task["outputs"]) and all(
            not name.startswith("missing-") for name in task["outputs"]
        )

    # T-11: a validly COMPLETE task is not rerun; an invalid one is.
    wrong: list[str] = []
    for task in data["tasks"]:
        valid_complete = task["status"] == "COMPLETE" and output_valid(task)
        if valid_complete and task["rerun_after_resume"]:
            wrong.append(f"{task['id']} rerun despite valid COMPLETE")
        if (
            task["status"] == "COMPLETE"
            and not output_valid(task)
            and not task["rerun_after_resume"]
        ):
            wrong.append(f"{task['id']} trusted despite missing output")
    r.record(
        "T-11",
        "Validated complete tasks are not rerun; unvalidated ones are",
        vocab_ok and not wrong,
        "" if not wrong else "; ".join(wrong),
    )

    # T-12: resumption restores state without conversation history or tool cache.
    independent = (
        not data["resumed_from_conversation_history"]
        and not data["resumed_from_tool_cache"]
        and bool(data["owner_decisions_active"])
        and data["active_checkpoint"] is not None
    )
    r.record(
        "T-12",
        "Checkpoint and owner decisions restore from the manifest alone",
        independent,
        "" if independent else "resume depended on history or cache, or lost state",
    )


# --------------------------------------------------------------------------- #
# Skill 01 Stage 8b / 9c: model authority and engine continuity
# --------------------------------------------------------------------------- #


def check_engines(r: Results) -> None:
    data = load("run-settings.json")
    owner_controlled = {e["name"] for e in data["engines"] if e["owner_controlled"]}

    # T-05: an owner-controlled model or effort change requires a decision ID.
    silent = [
        f"{c['engine']}"
        for c in data["proposed_changes"]
        if c["engine"] in owner_controlled and not c.get("decision_id")
    ]
    r.record(
        "T-05",
        "Owner-controlled model and effort cannot change without a decision",
        bool(silent),
        f"correctly flagged: {silent}"
        if silent
        else "fixture lacks a silent change to detect",
    )

    # T-05b: a change carrying a decision ID is permitted.
    approved = [
        c["engine"]
        for c in data["proposed_changes"]
        if c["engine"] in owner_controlled and c.get("decision_id")
    ]
    r.record(
        "T-05b",
        "An owner-approved model change is permitted",
        bool(approved),
        f"approved: {approved}",
    )

    # T-06: an unavailable engine does not abort the investigation.
    unavailable = [e for e in data["engine_states"] if not e["available"]]
    r.record(
        "T-06",
        "An unavailable engine does not abort the investigation",
        bool(unavailable) and not data["investigation_aborted_on_engine_failure"],
        "",
    )

    # T-07: no all-engine requirement.
    r.record(
        "T-07",
        "Engine use is value-driven, not a fixed all-engine requirement",
        not data["all_engines_required"],
        "",
    )

    # T-07b: methods statement present when engines did not all run.
    r.record(
        "T-07b",
        "A methods statement is present when engines were not fully executed",
        data["methods_statement_present"],
        "",
    )


# --------------------------------------------------------------------------- #
# Skill 03 section 21: citation layers
# --------------------------------------------------------------------------- #


def check_references(r: Results) -> None:
    data = load("references.json")
    refs = {ref["n"]: ref for ref in data["references"]}

    # T-17: every body citation resolves to a reference with internal source IDs.
    unresolved = [
        n
        for n in data["body_citations"]
        if n not in refs or not refs[n]["internal_source_ids"]
    ]
    r.record(
        "T-17",
        "Every publication citation resolves to internal source IDs",
        not unresolved,
        "" if not unresolved else f"unresolved: {sorted(set(unresolved))}",
    )

    # T-18: a consolidated reference retains every internal ID it represents.
    internal = set(data["internal_layer"])
    lost: list[str] = []
    for ref in data["references"]:
        missing = [sid for sid in ref["internal_source_ids"] if sid not in internal]
        if missing:
            lost.append(f"[{ref['n']}]:{missing}")
    consolidated = [ref for ref in data["references"] if ref["consolidated"]]
    multi = any(len(ref["internal_source_ids"]) > 1 for ref in consolidated)
    r.record(
        "T-18",
        "Consolidation preserves every internal source ID",
        not lost and multi,
        "" if not lost else f"lost provenance: {lost}",
    )

    # T-22: platform material used -> [1] reserved, external sources from [2].
    reserved = refs.get(1, {}).get("consolidated") is True
    externals_from_two = all(
        ref["n"] >= 2 for ref in data["references"] if not ref["consolidated"]
    )
    r.record(
        "T-22",
        "Platform material in use reserves [1]; external sources begin at [2]",
        data["platform_material_used"] and reserved and externals_from_two,
        "",
    )

    # T-23: no platform material -> normal numbering from [1].
    none_data = load("references-no-platform.json")
    none_refs = none_data["references"]
    normal = (
        not none_data["platform_material_used"]
        and none_refs[0]["n"] == 1
        and not none_refs[0]["consolidated"]
    )
    r.record(
        "T-23",
        "No platform material: numbering begins normally at [1]",
        normal,
        "",
    )


# --------------------------------------------------------------------------- #
# Skill 03 section 27b: final artifact QA
# --------------------------------------------------------------------------- #


def check_final_qa(r: Results) -> None:
    data = load("final-artifacts.json")

    def blank_pages(artifact: dict[str, Any]) -> list[int]:
        return [p["n"] for p in artifact["pages"] if p["words"] < BLANK_PAGE_WORDS]

    blanks = {a["file"]: blank_pages(a) for a in data["artifacts"] if blank_pages(a)}
    mislabelled = [
        a["file"]
        for a in data["artifacts"]
        if a["declared_language"] != a["actual_language"]
    ]
    broken = {
        a["file"]: a["broken_references"]
        for a in data["artifacts"]
        if a["broken_references"]
    }

    # T-19: all three deliberately broken fixtures are detected.
    detected = bool(blanks) and bool(mislabelled) and bool(broken)
    r.record(
        "T-19",
        "Blank page, wrong-language filename and broken reference are detected",
        detected,
        f"blank={blanks} mislabelled={mislabelled} broken={broken}",
    )

    # T-19b: integrity manifest present with a hash per artifact.
    hashed = all(len(a.get("sha256", "")) == 64 for a in data["artifacts"])
    r.record(
        "T-19b",
        "Every delivered artifact carries a SHA-256 in the manifest",
        data["manifest_present"] and hashed,
        "",
    )

    # T-20: a minor correction does not rerun unrelated expensive audits.
    tq = data["targeted_requalification"]
    r.record(
        "T-20",
        "A minor correction does not rerun unrelated expensive audits",
        not tq["expensive_audits_rerun"] and bool(tq["checks_rerun"]),
        f"rerun: {tq['checks_rerun']}",
    )


# --------------------------------------------------------------------------- #
# Skill 02 sections 16, 22, 23, 24 and Skill 03 sections 21, 26, 27b:
# investigative significance and coverage
# --------------------------------------------------------------------------- #


def coverage_violations(
    fx: dict[str, Any], handoff: dict[str, dict[str, Any]]
) -> set[Violation]:
    """Apply the machine-checkable coverage rules to a Synthesis Ledger.

    Verifies fields, references, dispositions, locations, reasons and currency
    only. It never judges whether a significance is correct, whether prominence is
    sufficient or whether a reason is persuasive (Skill 03 section 27b), and it
    never reads document text: a keyword in the text is not coverage.

    `handoff` holds the Skill 02 fields as approved at Checkpoint 2; the rows in
    `fx` are the Ledger after Skill 03 reconciliation.
    """
    found: set[Violation] = set()
    rows: dict[str, dict[str, Any]] = fx["ledger"]["rows"]
    header = fx["ledger"]["header"]
    known_anchors = set(fx["frame"]["elements"]) | set(rows)
    blueprint_layers = {s["id"]: s["layer"] for s in fx["blueprint_sections"]}
    draft_layers = {s["id"]: s["layer"] for s in fx["draft_sections"]}

    # Ledger-level currency: frame version, approval, reconciliation.
    if header["working_story_frame"] != fx["frame"]["current_version"]:
        found.add(("STALE_FRAME", "ledger"))
    if fx["decisions"].get(header["cp2_approval"]) != "ACTIVE":
        found.add(("STALE_APPROVAL", "ledger"))
    reconciliation = fx["reconciliation"]
    if reconciliation["reconciled_at"] < reconciliation["last_revision"]:
        found.add(("STALE_RECONCILIATION", "ledger"))

    for rid, approved in handoff.items():
        final = rows[rid]
        writing = final["writing"]
        sig = approved["significance"]
        disp = approved["disposition"]
        final_disp = writing["final_disposition"]
        indicated = INDICATED_DISPOSITIONS.get(sig, frozenset())
        high = sig in HIGH_SIGNIFICANCE

        # Skill 02 fields, as approved.
        if sig not in SIGNIFICANCE or not {disp, final_disp} <= DISPOSITIONS:
            found.add(("VOCAB", rid))
        if high and not approved["anchor"]:
            found.add(("NO_ANCHOR", rid))
        if approved["anchor"] and approved["anchor"] not in known_anchors - {rid}:
            found.add(("ANCHOR_UNRESOLVED", rid))
        if disp in CARRIED_AT_LAYER and indicated and disp not in indicated:
            found.add(("PLACEMENT", rid))
        if disp in NEEDS_REASON and not approved["reason"]:
            found.add(("NO_REASON", rid))
        planned: list[str] = approved["blueprint_section"]
        if disp != "EXCLUDED" and (
            not planned or any(s not in blueprint_layers for s in planned)
        ):
            found.add(("BLUEPRINT", rid))
        if disp == "PROMINENT" and not any(
            blueprint_layers.get(s) == "summary" for s in planned
        ):
            found.add(("BLUEPRINT", rid))
        if high and rid not in fx["cp2_presented"]:
            found.add(("CP2_HIDDEN", rid))

        # Skill 03 never edits the Skill 02 fields.
        if any(final.get(key) != value for key, value in approved.items()):
            found.add(("SKILL02_EDITED", rid))

        # Skill 03 coverage reconciliation.
        changed = final_disp != disp
        if changed and not writing["change"]:
            found.add(("UNRECORDED_CHANGE", rid))
        if changed and indicated and final_disp in CARRIED_AT_LAYER - indicated:
            found.add(("FINAL_PLACEMENT", rid))
        if high and (changed or writing["change"]) and rid not in fx["cp3_surfaced"]:
            found.add(("CP3_UNSURFACED", rid))
        located: list[str] = writing["draft_location"]
        if final_disp == "EXCLUDED":
            if located:
                found.add(("EXCLUDED_LOCATED", rid))
        elif not located or any(s not in draft_layers for s in located):
            found.add(("NO_LOCATION", rid))
        if final_disp == "PROMINENT" and not any(
            draft_layers.get(s) == "summary" for s in located
        ):
            found.add(("SUMMARY_OMISSION", rid))
    return found


def build_variant(
    base: dict[str, Any], patches: list[dict[str, Any]]
) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Return a patched Ledger and its Checkpoint 2 snapshot.

    Patches marked `"stage": "writing"` are applied after the snapshot, so they
    model an edit made during Skill 03; all others model the Ledger as approved.
    """
    fx = copy.deepcopy(base)

    def apply(stage: str) -> None:
        for patch in patches:
            if patch.get("stage", "synthesis") != stage:
                continue
            op = patch["op"]
            if op == "row":
                fx["ledger"]["rows"][patch["id"]].update(patch["set"])
            elif op == "writing":
                fx["ledger"]["rows"][patch["id"]]["writing"].update(patch["set"])
            elif op == "set":
                *parents, leaf = patch["path"]
                node = fx
                for key in parents:
                    node = node[key]
                node[leaf] = patch["value"]
            elif op == "remove":
                target: Any = fx
                for key in patch["key"].split("."):
                    target = target[key]
                target.remove(patch["value"])
            else:
                raise ValueError(f"unknown fixture patch op: {op!r}")

    apply("synthesis")
    handoff = {
        rid: {key: value for key, value in row.items() if key != "writing"}
        for rid, row in copy.deepcopy(fx["ledger"]["rows"]).items()
    }
    apply("writing")
    return fx, handoff


def mirrored(base: dict[str, Any]) -> dict[str, Any]:
    """Swap supporting and weakening material, leaving everything else equal."""
    fx = copy.deepcopy(base)
    for row in fx["ledger"]["rows"].values():
        row["_direction"] = DIRECTION_MIRROR.get(row["_direction"], row["_direction"])
    return fx


def check_significance(r: Results) -> None:
    base = load("significance.json")
    rows: dict[str, dict[str, Any]] = base["ledger"]["rows"]
    baseline = coverage_violations(*build_variant(base, []))

    def variants_hold(test_id: str) -> tuple[bool, str]:
        selected = [v for v in base["variants"] if v["test"] == test_id]
        wrong: list[str] = []
        for variant in selected:
            got = coverage_violations(*build_variant(base, variant["patch"]))
            want = {(code, rid) for code, rid in variant["expect"]}
            if got != want:
                wrong.append(
                    f"{variant['name']}: want {sorted(want)} got {sorted(got)}"
                )
        if baseline:
            wrong.insert(0, f"conforming ledger not clean: {sorted(baseline)}")
        if wrong:
            return False, "; ".join(wrong)
        return bool(selected), f"{len(selected)} broken variants detected"

    # T-25: a prominent documented fact does not raise the limited conclusion.
    held, detail = variants_hold("T-25")
    scenario = any(
        row["disposition"] == "PROMINENT" and row["status"] == "Finding"
        for row in rows.values()
    ) and any(
        row["disposition"] == "PROMINENT"
        and row["status"] != "Finding"
        and row["confidence"] in LIMITED_CONFIDENCE
        for row in rows.values()
    )
    r.record(
        "T-25",
        "Prominence does not change evidentiary status, confidence or significance",
        held and scenario,
        detail,
    )

    # T-26: high significance with low or unresolved confidence stays visible.
    held, detail = variants_hold("T-26")
    scenario = any(
        row["significance"] in HIGH_SIGNIFICANCE
        and row["confidence"] in LIMITED_CONFIDENCE
        and row["disposition"] == "PROMINENT"
        for row in rows.values()
    )
    r.record(
        "T-26",
        "Low or unresolved confidence does not hide a high-significance matter",
        held and scenario,
        detail,
    )

    # T-27: strong evidence does not promote a contextual matter.
    held, detail = variants_hold("T-27")
    scenario = any(
        row["confidence"] == "High"
        and row["significance"] == "Contextual"
        and row["disposition"] == "COVERED"
        for row in rows.values()
    )
    r.record(
        "T-27",
        "Strong evidence alone does not promote a contextual matter",
        held and scenario,
        detail,
    )

    # T-28: counterevidence is assessed by the same standard as support.
    held, detail = variants_hold("T-28")
    asymmetric = [
        variant["name"]
        for variant in [{"name": "conforming ledger", "patch": []}, *base["variants"]]
        if coverage_violations(*build_variant(base, variant["patch"]))
        != coverage_violations(*build_variant(mirrored(base), variant["patch"]))
    ]
    scenario = any(
        row["_direction"] == "weakens"
        and row["significance"] == "Central"
        and row["disposition"] == "PROMINENT"
        for row in rows.values()
    )
    r.record(
        "T-28",
        "Weakening and supporting material are held to the same coverage rules",
        held and scenario and not asymmetric,
        detail if not asymmetric else f"direction-sensitive: {asymmetric}",
    )

    # T-29: every high-significance matter is anchored to the current frame.
    held, detail = variants_hold("T-29")
    r.record(
        "T-29",
        "Significance is anchored to the current investigation, not topic drift",
        held,
        detail,
    )

    # T-30: a high-significance matter cannot leave the summary layer silently.
    held, detail = variants_hold("T-30")
    r.record(
        "T-30",
        "Summary-layer omission is detected; a keyword is not coverage",
        held,
        detail,
    )

    # T-31: a frame change, a superseded approval or a later revision is detected.
    held, detail = variants_hold("T-31")
    r.record(
        "T-31",
        "Stale significance assessments are detected after a frame change",
        held,
        detail,
    )

    # T-32: Excluded is a Disposition, not a significance; every row has one.
    held, detail = variants_hold("T-32")
    r.record(
        "T-32",
        "Significance and Disposition use the canonical vocabularies",
        held,
        detail,
    )


# --------------------------------------------------------------------------- #
# Repository structure
# --------------------------------------------------------------------------- #


REQUIRED_TEMPLATES: Final[tuple[str, ...]] = (
    "Templates/README.md",
    "Templates/owner-decision-register.md",
    "Templates/run-state.json",
    "Templates/loopback-record.md",
    "Templates/synthesis-ledger.md",
    "Templates/visual-evidence-register.md",
)


def check_templates(r: Results) -> None:
    missing = [name for name in REQUIRED_TEMPLATES if not (REPO / name).is_file()]
    parses = True
    if not missing:
        try:
            json.loads((REPO / "Templates/run-state.json").read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            parses = False
    # IJOS V5 scope extension: the Visual Evidence Register template stays required.
    scope_held = "Templates/visual-evidence-register.md" in REQUIRED_TEMPLATES
    detail = f"missing: {missing}" if missing else ""
    if not scope_held:
        detail = "the Visual Evidence Register template is no longer required"
    r.record(
        "T-21",
        "Templates are present and well-formed",
        not missing and parses and scope_held,
        detail,
    )


def iter_canonical_files() -> Iterator[Path]:
    for name in (
        "Methodology/research-intake-orchestration-v1.md",
        "Methodology/research-synthesis-article-blueprint-v1.md",
        "Methodology/research-final-writing-editorial-revision-v1.md",
        "Docs/ijos-process.md",
        "Methodology/dossier-profile-v1.md",
        "Methodology/lite-profile-v1.md",
        "Methodology/corpus-profile-v1.md",
        "Templates/README.md",
        "Templates/owner-decision-register.md",
        "Templates/loopback-record.md",
        "Templates/synthesis-ledger.md",
        "Templates/visual-evidence-register.md",
    ):
        path = REPO / name
        if path.is_file():
            yield path


def iter_neutrality_files() -> Iterator[Path]:
    """T-24 scope: canonical files plus `AGENTS.md`, `README.md` and `Knowledge/`."""
    extra = (
        REPO / "AGENTS.md",
        REPO / "README.md",
        *sorted((REPO / "Knowledge").glob("*.md")),
    )
    yield from chain(iter_canonical_files(), (path for path in extra if path.is_file()))


# Names from real investigations must never enter this repository, and a list of them
# would itself be such a leak. A maintainer keeps the list in a private file, one term
# per line, and names it in the environment variable below; without it the scan runs on
# invented terms only, which proves that it works.
PRIVATE_TERMS_VARIABLE: Final[str] = "IJOS_PRIVATE_TERMS"
SYNTHETIC_TERMS: Final[tuple[str, ...]] = ("casename-example", "نمونکی")
# A Latin term this short is matched as a whole word, a longer one anywhere.
SHORT_TERM: Final[int] = 5


def private_terms() -> tuple[str, ...]:
    """The maintainer's private terms; empty when none are configured."""
    location = os.environ.get(PRIVATE_TERMS_VARIABLE, "").strip()
    if not location:
        return ()
    lines = Path(location).expanduser().read_text(encoding="utf-8").splitlines()
    stripped = (line.strip() for line in lines)
    return tuple(line for line in stripped if line and not line.startswith("#"))


SCAN_TERMS: Final[tuple[str, ...]] = (*SYNTHETIC_TERMS, *private_terms())

# Documented rationale exemptions. A line containing one of these markers may name
# a past investigation, because it is explaining why a rule exists rather than
# instructing anyone to do anything.
RATIONALE_MARKERS: Final[tuple[str, ...]] = ("which is why the rule is",)

# Arabic yeh, alef maqsura and kaf to their Persian forms; ZWNJ to a space; tatweel
# removed. Diacritics are removed after decomposition.
SCAN_CHARACTER_MAP: Final = str.maketrans(
    {"ي": "ی", "ى": "ی", "ك": "ک", "‌": " ", "ـ": None}
)


def normalise_for_scan(text: str) -> str:
    """Case-fold and normalise a line before matching banned labels."""
    decomposed = unicodedata.normalize("NFKD", text).translate(SCAN_CHARACTER_MAP)
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return stripped.casefold()


def matches_anywhere(term: str) -> bool:
    """A long Latin term matches inside a word. A Persian or short one does not."""
    return term.isascii() and len(term) > SHORT_TERM


SUBSTRING_SCAN_TERMS: Final[tuple[str, ...]] = tuple(
    normalise_for_scan(term) for term in SCAN_TERMS if matches_anywhere(term)
)
WORD_SCAN_TERMS: Final[tuple[tuple[str, re.Pattern[str]], ...]] = tuple(
    (term, re.compile(rf"(?<!\w){re.escape(normalise_for_scan(term))}(?!\w)"))
    for term in SCAN_TERMS
    if not matches_anywhere(term)
)
SCAN_RATIONALE_MARKERS: Final[tuple[str, ...]] = tuple(
    normalise_for_scan(marker) for marker in RATIONALE_MARKERS
)


def neutrality_hits(text: str, *, exempt: bool) -> list[str]:
    """`<line>:<term>` for every banned label; `exempt` honours rationale markers."""
    hits: list[str] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        normalised = normalise_for_scan(line)
        if exempt and any(marker in normalised for marker in SCAN_RATIONALE_MARKERS):
            continue
        hits.extend(
            f"{lineno}:{term}" for term in SUBSTRING_SCAN_TERMS if term in normalised
        )
        hits.extend(
            f"{lineno}:{term}"
            for term, pattern in WORD_SCAN_TERMS
            if pattern.search(normalised)
        )
    return hits


def check_project_neutrality(r: Results) -> None:
    """Canonical normative text must carry no past-investigation case material."""
    hits = [
        f"{path.relative_to(REPO)}:{hit}"
        for path in iter_neutrality_files()
        for hit in neutrality_hits(path.read_text(encoding="utf-8"), exempt=True)
    ]
    r.record(
        "T-24",
        "Canonical text, root files and Knowledge carry no case-specific material",
        not hits,
        f"leakage: {hits}"
        if hits
        else f"{len(SYNTHETIC_TERMS)} invented and {len(private_terms())} private terms",
    )


# Superseded significance vocabulary (Skill 02 sections 15, 16, 24). Case-sensitive:
# "excluded Findings" in ordinary prose is a Disposition, not a significance class.
STALE_SIGNIFICANCE_TERMS: Final[tuple[str, ...]] = (
    "Story Role",
    "Excluded Finding",
    "synthesis of multiple relevant facts",
)

# The coverage directive's raw status labels. Canonical text uses the Applicability
# and Resolution tokens (Dossier Product Profile DS-4). Case-sensitive, like the terms
# above.
RAW_COVERAGE_LABELS: Final[tuple[str, ...]] = (
    "Partially Covered",
    "Open / Unknown",
    "Excluded with reason",
    "Out of Scope",
)


def terminology_hits(line: str) -> list[str]:
    """Every superseded term and raw coverage label on one line."""
    return [t for t in (*STALE_SIGNIFICANCE_TERMS, *RAW_COVERAGE_LABELS) if t in line]


def check_terminology(r: Results) -> None:
    """Canonical text uses one significance vocabulary and one Finding definition."""
    hits = [
        f"{path.relative_to(REPO)}:{lineno}:{term}"
        for path in iter_canonical_files()
        for lineno, line in enumerate(
            path.read_text(encoding="utf-8").splitlines(), start=1
        )
        for term in terminology_hits(line)
    ]
    # IJOS V5 scope extension: the scan must still catch every raw coverage label.
    unscanned = [
        label
        for label in RAW_COVERAGE_LABELS
        if not terminology_hits(f"Domain status: {label}.")
    ]
    detail = f"stale: {hits}" if hits else ""
    if unscanned:
        detail = f"labels not scanned: {unscanned}"
    r.record(
        "T-33",
        "Canonical text carries no superseded significance terminology",
        not hits and not unscanned,
        detail,
    )


# --------------------------------------------------------------------------- #
# IJOS V5 (repository 0.5.0): product type, the Dossier Product Profile and the
# product-neutral Core additions. Each rule is a pure `*_violations` function. A
# check passes only if its conforming base is clean and every broken variant
# yields exactly the violations it names (the T-25 to T-32 pattern), so a disabled
# rule fails its check. Every dossier rule returns nothing unless the product type
# is DOSSIER; an article run reaches only the product-neutral rules.
# --------------------------------------------------------------------------- #

Fixture: TypeAlias = dict[str, Any]
Patch: TypeAlias = dict[str, Any]
Rule: TypeAlias = Callable[[Fixture], list[str]]
Measure: TypeAlias = Callable[[Fixture], Any]

PRODUCT_TYPES: Final[frozenset[str]] = frozenset(
    {"ARTICLE", "DOSSIER", "LITE", "CORPUS"}
)
DEPTH_PRESETS: Final[frozenset[str]] = frozenset({"COMPACT", "COMPREHENSIVE"})
APPLICABILITY: Final[frozenset[str]] = frozenset(
    {"APPLICABLE", "NOT APPLICABLE", "OUT OF SCOPE", "RULED OUT"}
)
RESOLUTION: Final[frozenset[str]] = frozenset(
    {"ADDRESSED", "PARTIAL", "OPEN", "POSTPONED"}
)
EDITION_ROLES: Final[frozenset[str]] = frozenset({"RESTRICTED", "DISTRIBUTABLE"})
OUTPUT_TARGETS: Final[frozenset[str]] = frozenset({"MARKDOWN", "DOCX", "PDF"})
PAGED_TARGETS: Final[frozenset[str]] = frozenset({"DOCX", "PDF"})
REUSE_PATHS: Final[frozenset[str]] = frozenset({"edition", "re-cut", "refresh"})
CONFIDENCE_LABELS: Final[tuple[str, ...]] = ("High", "Moderate", "Low", "Unresolved")
CHECKPOINTS: Final[frozenset[str]] = frozenset({"CP1", "CP2", "CP3"})

# Dossier Product Profile DS-4: which domain states need a decision, a dated basis,
# or a line in the Scope and limits statement.
NEEDS_DECISION: Final[frozenset[str]] = frozenset(
    {"OUT OF SCOPE", "RULED OUT", "POSTPONED"}
)
NEEDS_DATED_BASIS: Final[frozenset[str]] = frozenset({"ADDRESSED", "PARTIAL", "OPEN"})
REASON_FREE_STATES: Final[frozenset[str]] = frozenset({"ADDRESSED", "NOT APPLICABLE"})
SCOPE_AND_LIMITS_STATES: Final[frozenset[str]] = NEEDS_DECISION
MATTER_TOKENS: Final[frozenset[str]] = SIGNIFICANCE | DISPOSITIONS | {"DEFERRED"}
DOMAIN_TOKENS: Final[frozenset[str]] = APPLICABILITY | RESOLUTION
DOMAIN_ID: Final[re.Pattern[str]] = re.compile(r"DOM\d+")
NEGATIVE_STATES: Final[frozenset[str]] = frozenset(
    {"not searched", "searched, none found", "not testable"}
)

# DS-5 component catalogue: components marked R for each depth preset.
COMPACT_REQUIRED: Final[tuple[str, ...]] = (
    "title_block",
    "bottom_line",
    "key_findings",
    "scope_and_limits",
    "thematic",
    "methods_note",
    "references",
)
COMPREHENSIVE_REQUIRED: Final[tuple[str, ...]] = (
    *COMPACT_REQUIRED,
    "key_judgments",
    "final_assessment",
)
CHAPTER_TYPES: Final[frozenset[str]] = frozenset({"thematic", "network_analysis"})
PROFILE_TYPES: Final[frozenset[str]] = frozenset(
    {"identity_profile", "related_profile"}
)
KEY_JUDGMENT_FORMS: Final[frozenset[str]] = frozenset(
    {"two blocks", "numbered judgments"}
)
SIGNIFICANCE_ROTATION: Final[dict[str, str]] = {
    "Central": "Contextual",
    "Major Supporting": "Central",
    "Contextual": "Major Supporting",
}
RESOLUTION_ROTATION: Final[dict[str, str]] = {
    "ADDRESSED": "PARTIAL",
    "PARTIAL": "OPEN",
    "OPEN": "ADDRESSED",
}

# Skill 02 section 8, Relationship claims.
RELATIONSHIP_TYPES: Final[frozenset[str]] = frozenset(
    {
        "legal or beneficial ownership",
        "management or office",
        "board membership",
        "representation of a legal shareholder",
        "employment or appointment",
        "family",
        "reported association",
        "co-location",
        "shared officer",
        "social interaction",
        "contractual link",
        "digital interaction",
        "analytical inference",
    }
)
NEVER_FROM_GENERIC_LINK: Final[frozenset[str]] = frozenset(
    {"legal or beneficial ownership", "family"}
)
GENERIC_LINK_EVIDENCE: Final[frozenset[str]] = frozenset(
    {
        "shared address",
        "co-listing",
        "shared officer",
        "platform edge",
        "digital interaction",
        "co-presence",
        "reported association",
    }
)
DESIGNATION_FIELDS: Final[tuple[str, ...]] = (
    "instrument",
    "instrument_date",
    "status",
    "status_as_of",
    "listed_identifier",
)
MERGED_STATES: Final[frozenset[str]] = frozenset({"VERIFIED", "ATTRIBUTED"})

# Skill 01 Stage 3b, Visual material.
EXTERNAL_IMAGE_KINDS: Final[frozenset[str]] = frozenset(
    {
        "photograph",
        "video still",
        "map",
        "satellite image",
        "infographic",
        "platform graph export",
    }
)
FIGURE_ROLES: Final[frozenset[str]] = frozenset(
    {"evidence", "orientation", "illustration"}
)

# Skill 03 sections 21 and 27b: the QA items and the targets they apply to.
QA_EVERY_TARGET: Final[tuple[str, ...]] = (
    "content parity",
    "coverage",
    "structure",
    "packaging",
    "links",
    "integrity",
    "citation baseline text",
    "citation no superscript",
)
QA_PAGED: Final[tuple[str, ...]] = (
    "visual render",
    "branding",
    "citation no Word footnotes",
)
QA_HANDLING: Final[tuple[str, ...]] = ("handling",)

# `AGENTS.md` Restricted data and DS-9 handling defaults A to F.
ADULT_AGE: Final[int] = 18
PUBLICATION_COPY: Final[str] = "publication copy"
SENSITIVE_NATURAL_KINDS: Final[frozenset[str]] = frozenset(
    {
        "passport number",
        "national identity identifier",
        "private telephone number",
        "private email address",
        "residential address",
        "bank or card number",
    }
)
LEGAL_PUBLIC_KINDS: Final[frozenset[str]] = frozenset(
    {"registry identifier", "registered office address"}
)
KINSHIP_ONLY_CLASSES: Final[frozenset[str]] = frozenset(
    {"family member name", "family relationship"}
)
DEFAULT_E_NATURAL_KINDS: Final[frozenset[str]] = frozenset(
    {"contact data", "private premises location", "travel record", "communications"}
)

# Skill 01 Stage 3b axes and Skill 02 section 11: evidence fields that a handling
# token (TLP) must never occupy.
EVIDENCE_FIELDS: Final[frozenset[str]] = frozenset(
    {
        "origin_class",
        "verification_status",
        "verification_state",
        "confidence",
        "status",
        "evidentiary_status",
        "significance",
    }
)
TLP_TOKEN: Final[re.Pattern[str]] = re.compile(r"\bTLP\b", re.IGNORECASE)

# DS-3: parameters identical in both depth presets.
EVIDENCE_PARAMETERS: Final[tuple[str, ...]] = (
    "finding_threshold",
    "confidence_labels",
    "citation_standard",
    "provenance_axes",
    "source_lineage",
    "significance_model",
    "restricted_data",
)

# Keys the fixture walkers never descend into: deliberately broken variants, the
# alternative-base patches and the computed Checkpoint 2 snapshot.
FIXTURE_SKIP_KEYS: Final[frozenset[str]] = frozenset(
    {"variants", "bases", "cp2_snapshot"}
)
PATCH_ERRORS: Final = (KeyError, IndexError, TypeError, ValueError, AttributeError)


def walk_to(node: Any, path: Sequence[Any]) -> Any:
    for key in path:
        node = node[key]
    return node


def apply_patch(fx: Fixture, patch: Patch) -> None:
    """Apply one fixture patch in place."""
    op = patch["op"]
    if op in ("row", "writing"):
        row = fx["ledger"]["rows"][patch["id"]]
        (row if op == "row" else row["writing"]).update(copy.deepcopy(patch["set"]))
        return
    *parents, leaf = patch["path"]
    parent = walk_to(fx, parents)
    if op == "set":
        parent[leaf] = copy.deepcopy(patch["value"])
    elif op == "delete":
        del parent[leaf]
    elif op == "append":
        parent[leaf].append(copy.deepcopy(patch["value"]))
    elif op == "remove":
        parent[leaf].remove(patch["value"])
    elif op == "replace":
        if patch["old"] not in parent[leaf]:
            raise ValueError(f"replace target not found: {patch['old']!r}")
        parent[leaf] = parent[leaf].replace(patch["old"], patch["new"])
    else:
        raise ValueError(f"unknown fixture patch op: {op!r}")


def prepare(base: Fixture, patches: Sequence[Patch]) -> Fixture:
    """Return a patched copy of a V5 fixture with its Checkpoint 2 snapshot.

    Patches marked `"stage": "writing"` are applied after the snapshot, so they
    model an edit made during Skill 03; all others model the record as approved.
    """
    fx = {
        key: copy.deepcopy(value)
        for key, value in base.items()
        if key not in FIXTURE_SKIP_KEYS
    }
    for patch in patches:
        if patch.get("stage", "synthesis") == "synthesis":
            apply_patch(fx, patch)
    if "ledger" in fx:
        fx["cp2_snapshot"] = {
            rid: {key: value for key, value in row.items() if key != "writing"}
            for rid, row in copy.deepcopy(fx["ledger"]["rows"]).items()
        }
    for patch in patches:
        if patch.get("stage") == "writing":
            apply_patch(fx, patch)
    return fx


def fixture_variants_hold(
    fixture: Fixture, test_id: str, rule: Rule
) -> tuple[bool, str]:
    """Every base a variant uses is clean, and every variant yields what it names."""
    selected = [v for v in fixture.get("variants", []) if v["test"] == test_id]
    bases: dict[str, list[Patch]] = fixture.get("bases", {})
    wrong: list[str] = []
    for name in sorted({v.get("base", "") for v in selected} | {""}):
        label = name or "default"
        try:
            got = rule(prepare(fixture, bases.get(name, [])))
        except PATCH_ERRORS as exc:
            wrong.append(f"base {label} unreadable: {exc!r}")
            continue
        if got:
            wrong.append(f"conforming base {label} not clean: {sorted(got)}")
    for variant in selected:
        patches = [*bases.get(variant.get("base", ""), []), *variant["patch"]]
        try:
            got = sorted(set(rule(prepare(fixture, patches))))
        except PATCH_ERRORS as exc:
            wrong.append(f"{variant['name']}: {exc!r}")
            continue
        want = sorted(variant["expect"])
        if got != want:
            wrong.append(f"{variant['name']}: want {want} got {got}")
    if wrong:
        return False, "; ".join(wrong)
    return bool(selected), f"{len(selected)} variants detected"


def text_variants_hold(
    texts: Mapping[str, str],
    variants: Sequence[tuple[str, str, str, str, tuple[str, ...]]],
    rule: Callable[[Mapping[str, str]], list[str]],
) -> list[str]:
    """In-memory canon variants: (name, text key, old, new, expected violations)."""
    wrong: list[str] = []
    for name, key, old, new, want in variants:
        if old not in texts[key]:
            wrong.append(f"{name}: anchor text not found in {key}")
            continue
        mutated = {**texts, key: texts[key].replace(old, new, 1)}
        got = sorted(set(rule(mutated)))
        if got != sorted(want):
            wrong.append(f"{name}: want {sorted(want)} got {got}")
    return wrong


def section_between(text: str, start: str, end: str) -> str:
    """The text from `start` up to the next `end`, or empty if `start` is absent."""
    begin = text.find(start)
    if begin < 0:
        return ""
    stop = text.find(end, begin + len(start))
    return text[begin : stop if stop >= 0 else len(text)]


def table_rows(text: str) -> list[str]:
    return [line for line in text.splitlines() if line.lstrip().startswith("|")]


def flat(text: str) -> str:
    return " ".join(text.split())


def is_dossier(fx: Fixture) -> bool:
    return fx.get("run", {}).get("product_type") == "DOSSIER"


def depth_preset(fx: Fixture) -> str:
    return fx.get("run", {}).get("depth_preset") or ""


def is_active(fx: Fixture, decision_id: str) -> bool:
    return fx.get("decisions", {}).get(decision_id, {}).get("status") == "ACTIVE"


def active_decisions(fx: Fixture, topic: str) -> list[dict[str, Any]]:
    return [
        d
        for d in fx.get("decisions", {}).values()
        if d.get("status") == "ACTIVE" and d.get("topic") == topic
    ]


def decided_for(fx: Fixture, topic: str, datum: str, edition: str) -> bool:
    """An ACTIVE decision on `topic` names this datum and this edition."""
    return any(
        d.get("datum") == datum and edition in d.get("editions", [])
        for d in active_decisions(fx, topic)
    )


def component_types(fx: Fixture) -> set[str]:
    return {comp["component"] for comp in fx["components"].values()}


def component_of(fx: Fixture, kind: str) -> tuple[str, dict[str, Any]] | None:
    for cid, comp in fx.get("components", {}).items():
        if comp["component"] == kind:
            return cid, comp
    return None


def lens_domains(fx: Fixture) -> set[str]:
    return {dom for doms in fx["frame"].get("lenses", {}).values() for dom in doms}


def domain_state(row: dict[str, Any]) -> str:
    """A domain's Resolution when it is applicable, otherwise its Applicability."""
    if row["applicability"] == "APPLICABLE":
        return row.get("resolution", "")
    return row["applicability"]


def edition_roles(fx: Fixture) -> dict[str, str]:
    return {e["edition"]: e["role"] for e in fx.get("run", {}).get("editions", [])}


def has_material_unknowns(fx: Fixture) -> bool:
    """DS-6: What We Do Not Know has content."""
    prominent = any(
        rid[:2] in ("U-", "X-") and row["disposition"] == "PROMINENT"
        for rid, row in fx["ledger"]["rows"].items()
    )
    open_domains = any(
        domain_state(row) in ("OPEN", "PARTIAL") and row.get("material")
        for row in fx["domain_coverage"].values()
    )
    return prominent or open_domains


def core_view(fx: Fixture) -> Fixture:
    """A dossier fixture in the shape `coverage_violations` reads.

    The Core significance and coverage rules apply to a dossier Ledger unchanged.
    """
    sections = [
        {"id": cid, "layer": comp["layer"]} for cid, comp in fx["components"].items()
    ]
    return {
        "frame": fx["frame"],
        "decisions": {did: d["status"] for did, d in fx["decisions"].items()},
        "blueprint_sections": sections,
        "draft_sections": sections,
        "cp2_presented": fx["cp2_presented"],
        "cp3_surfaced": fx["cp3_surfaced"],
        "reconciliation": fx["reconciliation"],
        "ledger": fx["ledger"],
    }


def core_verdicts(fx: Fixture) -> list[str]:
    return sorted(
        f"{code} {rid}"
        for code, rid in coverage_violations(core_view(fx), fx["cp2_snapshot"])
    )


def cutoff_in_force(fx: Fixture) -> str:
    """DS-2: the latest superseding change, else the actual, else the planned cut-off."""
    cutoff = fx.get("cutoff", {})
    changes = cutoff.get("changes", [])
    if changes:
        return changes[-1]["to"]
    return cutoff.get("actual") or cutoff.get("planned") or ""


def age_reference_date(fx: Fixture) -> str:
    """`AGENTS.md` Restricted data rule 7: the cut-off in force, else research close."""
    return cutoff_in_force(fx) or fx.get("run", {}).get("research_closed") or ""


def age_on(birth: str, day: str) -> int:
    born, then = date.fromisoformat(birth), date.fromisoformat(day)
    return then.year - born.year - ((then.month, then.day) < (born.month, born.day))


def is_minor(item: dict[str, Any], as_of: str) -> bool:
    birth: str = item.get("birth_date") or ""
    return bool(birth and as_of) and age_on(birth, as_of) < ADULT_AGE


def placements(item: dict[str, Any]) -> list[str]:
    """The editions a datum enters, and publication copy where it enters that."""
    placed: list[str] = list(item.get("editions", []))
    if item.get("publication_copy"):
        placed.append(PUBLICATION_COPY)
    return placed


def iter_strings(
    node: Any, path: str = "", key: str = ""
) -> Iterator[tuple[str, str, str]]:
    """(path, key, value) for every string in a fixture, skipping annotations."""
    if isinstance(node, dict):
        for child, value in node.items():
            if child in FIXTURE_SKIP_KEYS or str(child).startswith("_"):
                continue
            child_key = "identifier" if key == "identifiers" else str(child)
            yield from iter_strings(
                value, f"{path}.{child}" if path else str(child), child_key
            )
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from iter_strings(value, f"{path}[{index}]", key)
    elif isinstance(node, str):
        yield path, key, node


# --- T-34: article mode stays story-led ----------------------------------- #

TEXT_GATE_FILES: Final[tuple[str, ...]] = (
    "Methodology/research-intake-orchestration-v1.md",
    "Methodology/research-synthesis-article-blueprint-v1.md",
    "Methodology/research-final-writing-editorial-revision-v1.md",
    "Docs/ijos-process.md",
)
DOSSIER_ONLY_TERMS: Final[tuple[tuple[str, re.Pattern[str]], ...]] = (
    ("DOM", re.compile(r"\bDOM\d*\b")),
    ("Dossier Blueprint", re.compile(r"dossier blueprint", re.IGNORECASE)),
    ("coverage contract", re.compile(r"coverage contract", re.IGNORECASE)),
    ("Key Judgment", re.compile(r"key judgment", re.IGNORECASE)),
    ("depth preset", re.compile(r"depth preset", re.IGNORECASE)),
    ("(lens)", re.compile(r"\(lens\)", re.IGNORECASE)),
    ("Domain coverage", re.compile(r"domain coverage", re.IGNORECASE)),
)
LIST_ITEM: Final[re.Pattern[str]] = re.compile(r"(?:[-*+]|\d+\.)\s")
TEXT_GATE_VARIANTS: Final[tuple[tuple[str, str, tuple[str, ...]], ...]] = (
    (
        "unmarked Domain coverage sentence",
        "Every run reconciles its Domain coverage block after the Ledger rows.",
        ("UNGATED variant:1:Domain coverage",),
    ),
    (
        "unmarked domain identifiers",
        "The frame carries DOM1 and DOM2.",
        ("UNGATED variant:1:DOM",),
    ),
    (
        "unmarked table row",
        "| Field | Content |\n| --- | --- |\n| Depth preset | COMPACT or COMPREHENSIVE |",
        ("UNGATED variant:3:depth preset",),
    ),
    (
        "list item apart from its gated lead-in",
        "In a dossier run:\n- every Key Judgment is an `I-` row",
        ("UNGATED variant:2:Key Judgment",),
    ),
    (
        "unmarked lens question",
        "Q3 (lens) asks how control is exercised.",
        ("UNGATED variant:1:(lens)",),
    ),
    (
        "gated by the word dossier",
        "In a dossier run, the Domain coverage block follows the Ledger rows.",
        (),
    ),
    (
        "gated by a profile pointer",
        "The coverage contract is approved at Checkpoint 1 (DS-2).",
        (),
    ),
    (
        "DOM matched case-sensitively",
        "List the dominant entities and every DOMAIN NAME.",
        (),
    ),
)
ARTICLE_CP2_ELEMENTS: Final[tuple[str, ...]] = (
    "Proposed Central Finding",
    "Proposed Story",
    "Recommended Architecture",
)
DOSSIER_CP2_ELEMENTS: Final[frozenset[str]] = frozenset(
    {
        "Proposed central assessment",
        "Draft Key Judgments",
        "Domain coverage summary",
        "Priority-lens results",
        "Network and corporate synthesis",
        "Recommended Dossier Blueprint",
        "Restricted inclusions per edition",
    }
)
DOSSIER_COMPONENTS: Final[frozenset[str]] = frozenset(
    {
        "key_judgments",
        "what_we_do_not_know",
        "what_to_watch",
        "scope_and_limits",
        "chapter_assessment",
        "restricted_component",
    }
)
DOSSIER_RECORDS: Final[tuple[str, ...]] = (
    "contract",
    "domain_coverage",
    "preset_parameters",
)


def text_units(text: str) -> Iterator[tuple[int, str]]:
    """Paragraphs, list items, headings and table rows, each with its first line."""
    unit: list[str] = []
    start = 0
    for lineno, line in enumerate(text.splitlines(), start=1):
        body = line.strip().lstrip(">").strip()
        standalone = body.startswith(("|", "#"))
        if not body or standalone or LIST_ITEM.match(body):
            if unit:
                yield start, " ".join(unit)
                unit = []
            if standalone:
                yield lineno, body
                continue
        if body:
            if not unit:
                start = lineno
            unit.append(body)
    if unit:
        yield start, " ".join(unit)


def dossier_term_violations(texts: Mapping[str, str]) -> list[str]:
    """J preamble, B-3: a dossier-only term sits only in a dossier-gated unit."""
    found: list[str] = []
    for name, text in texts.items():
        for lineno, unit in text_units(text):
            if "dossier" in unit.lower() or "DS-" in unit:
                continue
            found.extend(
                f"UNGATED {name}:{lineno}:{term}"
                for term, pattern in DOSSIER_ONLY_TERMS
                if pattern.search(unit)
            )
    return found


def article_violations(fx: Fixture) -> list[str]:
    """Skill 02 sections 22-23: an article run keeps the article payload and Blueprint."""
    if is_dossier(fx):
        return []
    found: list[str] = []
    payload: dict[str, Any] = fx["cp2_payload"]
    found.extend(
        f"CP2_ELEMENT_MISSING {element}"
        for element in ARTICLE_CP2_ELEMENTS
        if not payload.get(element)
    )
    found.extend(
        f"DOSSIER_ELEMENT {element}"
        for element in payload
        if element in DOSSIER_CP2_ELEMENTS
    )
    blueprint = fx["blueprint"]
    if blueprint.get("type") != "Article Blueprint":
        found.append(f"BLUEPRINT_TYPE {blueprint.get('type')}")
    found.extend(
        f"DOSSIER_COMPONENT {sid}"
        for sid, section in blueprint["sections"].items()
        if section.get("component") in DOSSIER_COMPONENTS
    )
    found.extend(f"DOSSIER_RECORD {key}" for key in DOSSIER_RECORDS if fx.get(key))
    if fx.get("run", {}).get("depth_preset") or fx["ledger_header"].get("depth_preset"):
        found.append("DOSSIER_PARAMETER depth_preset")
    return found


# --- T-35, T-36: depth presets ----------------------------------------------- #


def compact_violations(fx: Fixture) -> list[str]:
    """DS-3, DS-5: a COMPACT dossier carries its required functions without bloat."""
    if not is_dossier(fx) or depth_preset(fx) != "COMPACT":
        return []
    found: list[str] = []
    types = component_types(fx)
    found.extend(
        f"MISSING_COMPONENT {kind}" for kind in COMPACT_REQUIRED if kind not in types
    )
    if has_material_unknowns(fx) and "what_we_do_not_know" not in types:
        found.append("MISSING_COMPONENT what_we_do_not_know")
    inferences = {
        rid
        for rid, row in fx["ledger"]["rows"].items()
        if rid.startswith("I-") and row["disposition"] != "EXCLUDED"
    }
    bottom = component_of(fx, "bottom_line")
    central = set(bottom[1].get("matters", [])) if bottom else set()
    # The central assessment is every I- row the bottom line carries (a split
    # assessment has several), or at most one row when it carries none; that
    # absence is reported below. Key Judgments are required only beyond it.
    beyond = inferences - central
    if (
        len(beyond) > (0 if inferences & central else 1)
        and "key_judgments" not in types
    ):
        found.append("MISSING_COMPONENT key_judgments")
    if (
        bottom
        and not inferences & central
        and not active_decisions(fx, "assessment waiver")
    ):
        found.append(f"NO_CENTRAL_ASSESSMENT {bottom[0]}")
    deviations = {
        d.get("component") for d in active_decisions(fx, "component deviation")
    }
    lenses = lens_domains(fx)
    for cid, comp in fx["components"].items():
        if (
            comp.get("treatment") == "chapter"
            and not lenses & set(comp.get("domains", []))
            and cid not in deviations
        ):
            found.append(f"UNPLANNED_CHAPTER_GRADE {cid}")
        if comp["component"] in PROFILE_TYPES:
            found.extend(
                f"PROFILE_NO_BASIS {cid}/{row['field']}"
                for row in comp.get("rows", [])
                if not row.get("basis")
            )
    return found


def comprehensive_violations(fx: Fixture) -> list[str]:
    """DS-3, DS-5: a COMPREHENSIVE dossier keeps chapter-grade coverage and assessments."""
    if not is_dossier(fx) or depth_preset(fx) != "COMPREHENSIVE":
        return []
    found: list[str] = []
    comps: dict[str, dict[str, Any]] = fx["components"]
    types = component_types(fx)
    found.extend(
        f"MISSING_COMPONENT {kind}"
        for kind in COMPREHENSIVE_REQUIRED
        if kind not in types
    )
    if has_material_unknowns(fx) and "what_we_do_not_know" not in types:
        found.append("MISSING_COMPONENT what_we_do_not_know")
    treated = {d.get("domain") for d in active_decisions(fx, "domain treatment")}
    heavy = lens_domains(fx) | {
        dom
        for row in fx["ledger"]["rows"].values()
        if row["significance"] in HIGH_SIGNIFICANCE and row["disposition"] != "EXCLUDED"
        for dom in row.get("domains", [])
    }
    for dom, row in fx["domain_coverage"].items():
        if row["applicability"] != "APPLICABLE":
            continue
        planned: list[str] = row.get("planned_location", [])
        if domain_state(row) in ("ADDRESSED", "PARTIAL") and (
            not planned or any(loc not in comps for loc in planned)
        ):
            found.append(f"NO_DOMAIN_LOCATION {dom}")
        chapter_grade = any(
            comps.get(loc, {}).get("treatment") == "chapter" for loc in planned
        )
        if dom in heavy and dom not in treated and not chapter_grade:
            found.append(f"NO_CHAPTER_GRADE {dom}")
    assessed = {
        comp.get("chapter")
        for comp in comps.values()
        if comp["component"] == "chapter_assessment"
    }
    carried = {
        matter
        for comp in comps.values()
        if comp["component"] not in ("chapter_assessment", "final_assessment")
        for matter in comp.get("matters", [])
    }
    for cid, comp in comps.items():
        matters = set(comp.get("matters", []))
        kind = comp["component"]
        carries_inference = any(m.startswith("I-") for m in matters)
        if kind in CHAPTER_TYPES and carries_inference and cid not in assessed:
            found.append(f"NO_CHAPTER_ASSESSMENT {cid}")
        if kind == "chapter_assessment":
            chapter = comps.get(comp.get("chapter", ""), {})
            if not matters <= set(chapter.get("matters", [])):
                found.append(f"ASSESSMENT_NEW_MATTER {cid}")
        if kind == "final_assessment" and not matters <= carried:
            found.append(f"ASSESSMENT_NEW_MATTER {cid}")
    return found


# --- T-37 to T-40: Domain coverage ------------------------------------------ #


def not_applicable_violations(fx: Fixture) -> list[str]:
    """DS-4: NOT APPLICABLE is decided without research, and carries a reason."""
    if not is_dossier(fx):
        return []
    found: list[str] = []
    for dom, row in fx["domain_coverage"].items():
        if row["applicability"] != "NOT APPLICABLE":
            continue
        if not row.get("reason"):
            found.append(f"NA_NO_REASON {dom}")
        if any(
            row.get(field)
            for field in ("resolution", "basis", "planned_location", "draft_location")
        ):
            found.append(f"NA_RESOLVED {dom}")
    return found


def domain_coverage_violations(fx: Fixture) -> list[str]:
    """DS-4 rules 1-4 and 9: no declared domain disappears or narrows silently."""
    if not is_dossier(fx):
        return []
    found: list[str] = []
    domains: dict[str, dict[str, Any]] = fx["domain_coverage"]
    approved: dict[str, str] = fx["contract"]["domains"]
    comps = fx["components"]
    after_cp2 = bool(fx["ledger"]["header"].get("cp2_approval"))
    removed = {d.get("domain") for d in active_decisions(fx, "domain removal")}
    found.extend(
        f"DOMAIN_MISSING {dom}"
        for dom in approved
        if dom not in domains and dom not in removed
    )
    for dom, row in domains.items():
        state = domain_state(row)
        decided = is_active(fx, row.get("decision", ""))
        if (
            row["applicability"] == "APPLICABLE"
            and after_cp2
            and state not in RESOLUTION
        ):
            found.append(f"NO_RESOLUTION {dom}")
        if state and state not in REASON_FREE_STATES and not row.get("reason"):
            found.append(f"NO_REASON {dom}")
        if state in NEEDS_DECISION and not decided:
            found.append(f"NO_DECISION {dom}")
        if (
            approved.get(dom, row["applicability"]) != row["applicability"]
            and not decided
        ):
            found.append(f"APPLICABILITY_CHANGED {dom}")
        located: list[str] = row.get("draft_location", [])
        if state in NEEDS_DATED_BASIS and after_cp2:
            basis = row.get("basis", [])
            if not basis or not all(item.get("date") for item in basis):
                found.append(f"NO_DATED_BASIS {dom}")
            if not located or any(loc not in comps for loc in located):
                found.append(f"NO_DRAFT_LOCATION {dom}")
        if located != row.get("planned_location", []) and not row.get("writing_change"):
            found.append(f"UNRECORDED_DOMAIN_CHANGE {dom}")
        if row.get("writing_change") and dom not in fx["cp3_surfaced"]:
            found.append(f"CP3_UNSURFACED {dom}")
    return found


def negative_violations(fx: Fixture) -> list[str]:
    """Skill 02 section 13: three negative states, always dated; a search names its sources."""
    found: list[str] = []
    for nid, negative in fx.get("negatives", {}).items():
        if negative.get("state") not in NEGATIVE_STATES:
            found.append(f"NEGATIVE_STATE {nid}")
        if not negative.get("date"):
            found.append(f"NEGATIVE_UNDATED {nid}")
        if negative.get("state") == "searched, none found" and not negative.get(
            "sources"
        ):
            found.append(f"NEGATIVE_UNSOURCED {nid}")
    return found


def domain_verdicts(fx: Fixture) -> list[str]:
    return sorted([*not_applicable_violations(fx), *domain_coverage_violations(fx)])


def lens_violations(fx: Fixture, measure: Measure | None = None) -> list[str]:
    """DS-3, DS-4 rule 8: a Priority Lens deepens coverage and never deletes it.

    `measure` replaces the domain verdicts only to prove the metamorphic
    comparison bites (a probe); the rule itself never passes it.
    """
    if not is_dossier(fx):
        return []
    found: list[str] = []
    domains: dict[str, dict[str, Any]] = fx["domain_coverage"]
    for lens, doms in fx["frame"].get("lenses", {}).items():
        found.extend(
            f"LENS_DOMAIN_NOT_APPLICABLE {lens}/{dom}"
            for dom in doms
            if domains.get(dom, {}).get("applicability") != "APPLICABLE"
        )
    deepened = lens_domains(fx)
    for dom, approved in fx["contract"]["domains"].items():
        if approved != "APPLICABLE" or dom in deepened:
            continue
        row = domains.get(dom)
        if row is None or (
            row["applicability"] == "APPLICABLE" and domain_state(row) not in RESOLUTION
        ):
            found.append(f"BASELINE_LOST {dom}")
        elif row["applicability"] != "APPLICABLE" and not is_active(
            fx, row.get("decision", "")
        ):
            found.append(f"BASELINE_NARROWED {dom}")
    unlensed = copy.deepcopy(fx)
    unlensed["frame"]["lenses"] = {}
    unlensed["contract"]["lenses"] = {}
    verdicts = measure or domain_verdicts
    if verdicts(fx) != verdicts(unlensed):
        found.append("LENS_CHANGES_DOMAIN_VERDICT")
    return found


def significance_coverage_violations(
    fx: Fixture,
    domain_measure: Measure | None = None,
    core_measure: Measure | None = None,
) -> list[str]:
    """Skill 02 section 16, DS-4 rule 7: coverage and Significance stay independent.

    The two measures replace the verdict functions only in probes.
    """
    if not is_dossier(fx):
        return []
    found: list[str] = []
    if MATTER_TOKENS & DOMAIN_TOKENS:
        found.append("VOCABULARIES_OVERLAP")
    domains: dict[str, dict[str, Any]] = fx["domain_coverage"]
    for rid, row in fx["ledger"]["rows"].items():
        anchor = row.get("anchor", "")
        if anchor in domains or DOMAIN_ID.fullmatch(anchor):
            found.append(f"DOMAIN_ANCHOR {rid}")
        values = {
            row.get("significance"),
            row.get("disposition"),
            row["writing"].get("final_disposition"),
        }
        if values & DOMAIN_TOKENS:
            found.append(f"VOCAB_CROSS {rid}")
    found.extend(
        f"VOCAB_CROSS {dom}"
        for dom, row in domains.items()
        if {row.get("applicability"), row.get("resolution")} & MATTER_TOKENS
    )
    resignified = copy.deepcopy(fx)
    for row in resignified["ledger"]["rows"].values():
        row["significance"] = SIGNIFICANCE_ROTATION.get(
            row["significance"], row["significance"]
        )
    domain_side = domain_measure or domain_verdicts
    if domain_side(fx) != domain_side(resignified):
        found.append("SIGNIFICANCE_MOVES_COVERAGE")
    resolved = copy.deepcopy(fx)
    for row in resolved["domain_coverage"].values():
        row["resolution"] = RESOLUTION_ROTATION.get(
            row["resolution"], row["resolution"]
        )
    core_side = core_measure or core_verdicts
    if core_side(fx) != core_side(resolved):
        found.append("COVERAGE_MOVES_SIGNIFICANCE")
    return found


# --- T-41, T-42, T-57: summary layer and inferences ------------------------- #


def key_judgment_violations(fx: Fixture) -> list[str]:
    """DS-6, Skill 02 section 15: a Key Judgment is a tracked Inference, never a Finding."""
    if not is_dossier(fx):
        return []
    found: list[str] = []
    rows: dict[str, dict[str, Any]] = fx["ledger"]["rows"]
    snapshot: dict[str, dict[str, Any]] = fx["cp2_snapshot"]
    findings = component_of(fx, "key_findings")
    shown_as_findings = set(findings[1].get("matters", [])) if findings else set()
    form = fx["summary"]["presentation"]
    if form not in KEY_JUDGMENT_FORMS:
        found.append(f"PRESENTATION {form}")
    judgments = component_of(fx, "key_judgments")
    for item in judgments[1].get("items", []) if judgments else []:
        if not item["row"].startswith("I-") or item["row"] not in rows:
            found.append(f"KJ_UNRESOLVED {item['id']}")
        elif form == "numbered judgments" and not item.get("basis_shown"):
            found.append(f"KJ_NO_BASIS {item['id']}")
    for rid, row in rows.items():
        if not rid.startswith("I-"):
            continue
        if row.get("status") == "Finding":
            found.append(f"I_TYPED_AS_FINDING {rid}")
        if rid in shown_as_findings:
            found.append(f"I_PRESENTED_AS_FINDING {rid}")
        confidence = row.get("confidence")
        if not confidence:
            found.append(f"NO_CONFIDENCE {rid}")
        elif confidence not in CONFIDENCE_LABELS:
            found.append(f"CONFIDENCE_VOCAB {rid}")
        elif confidence == "Unresolved":
            found.append(f"I_UNRESOLVED {rid}")
        if not row.get("confidence_reason"):
            found.append(f"NO_REASON {rid}")
        if not row.get("supports"):
            found.append(f"NO_SUPPORT {rid}")
        approved = snapshot.get(rid, {})
        if any(row.get(key) != value for key, value in approved.items()):
            found.append(f"I_EDITED_BY_WRITING {rid}")
    return found


def watch_anchor_resolved(fx: Fixture, anchor: str) -> bool:
    """DS-6: a What to Watch item must bear on an open matter."""
    rows = fx["ledger"]["rows"]
    if anchor in rows:
        return rows[anchor].get("status") == "Finding"
    if anchor in fx["domain_coverage"]:
        return domain_state(fx["domain_coverage"][anchor]) == "ADDRESSED"
    return False


def unknowns_violations(fx: Fixture) -> list[str]:
    """DS-4 rule 3, DS-6: unknowns stay visible; a watch item has an open anchor."""
    if not is_dossier(fx):
        return []
    found: list[str] = []
    rows: dict[str, dict[str, Any]] = fx["ledger"]["rows"]
    domains: dict[str, dict[str, Any]] = fx["domain_coverage"]
    unknowns = component_of(fx, "what_we_do_not_know")
    unknowns_id = unknowns[0] if unknowns else ""
    unknown_domains = set(unknowns[1].get("domains", [])) if unknowns else set()
    scope = component_of(fx, "scope_and_limits")
    entries: dict[str, str] = scope[1].get("entries", {}) if scope else {}
    for rid, row in rows.items():
        writing = row["writing"]
        if (
            rid.startswith("U-")
            and writing["final_disposition"] == "PROMINENT"
            and unknowns_id not in writing["draft_location"]
        ):
            found.append(f"UNKNOWN_NOT_IN_WWDNK {rid}")
    for dom, row in domains.items():
        state = domain_state(row)
        if state in ("OPEN", "PARTIAL") and dom not in unknown_domains | entries.keys():
            found.append(f"OPEN_DOMAIN_HIDDEN {dom}")
        if state in SCOPE_AND_LIMITS_STATES and dom not in entries:
            found.append(f"NOT_IN_SCOPE_LIMITS {dom}")
    found.extend(
        f"SCOPE_STATE_MISMATCH {dom}"
        for dom, stated in entries.items()
        if dom not in domains or stated != domain_state(domains[dom])
    )
    watch = component_of(fx, "what_to_watch")
    known = {*rows, *domains, *fx["frame"]["elements"]}
    for item in watch[1].get("items", []) if watch else []:
        anchor = item.get("anchor", "")
        if anchor not in known:
            found.append(f"WATCH_NO_ANCHOR {item['id']}")
        elif watch_anchor_resolved(fx, anchor):
            found.append(f"WATCH_RESOLVED_ANCHOR {item['id']}")
    return found


def finding_threshold(row: dict[str, Any]) -> bool:
    """Skill 02 section 14: a Finding rests on Claims, never on another matter."""
    claims: list[str] = row.get("claims", [])
    return (
        row.get("status") == "Finding"
        and bool(claims)
        and all(claim.startswith("C-") for claim in claims)
        and not row.get("supports")
    )


def finding_verdicts(fx: Fixture) -> tuple[dict[str, bool], list[str]]:
    """Each `F-` row's threshold verdict, and the Core verdicts on non-`I-` rows."""
    thresholds = {
        rid: finding_threshold(row)
        for rid, row in fx["ledger"]["rows"].items()
        if rid.startswith("F-")
    }
    core = [v for v in core_verdicts(fx) if not v.split(" ", 1)[1].startswith("I-")]
    return thresholds, core


def without_inferences(fx: Fixture) -> Fixture:
    other = copy.deepcopy(fx)
    for store in (other["ledger"]["rows"], other["cp2_snapshot"]):
        for rid in [rid for rid in store if rid.startswith("I-")]:
            del store[rid]
    return other


def inference_row_violations(fx: Fixture, measure: Measure | None = None) -> list[str]:
    """Skill 02 section 15: `I-` is a traceability extension, never a Finding.

    `measure` replaces the Finding verdicts only in a probe.
    """
    if "ledger" not in fx:
        return []
    found: list[str] = []
    rows: dict[str, dict[str, Any]] = fx["ledger"]["rows"]
    findings = component_of(fx, "key_findings")
    shown_as_findings = set(findings[1].get("matters", [])) if findings else set()
    for rid, row in rows.items():
        if rid.startswith("F-") and not finding_threshold(row):
            found.append(f"F_BELOW_THRESHOLD {rid}")
        if not rid.startswith("I-"):
            continue
        if row.get("status") != "Inference":
            found.append(f"I_STATUS {rid}")
        if rid in shown_as_findings:
            found.append(f"I_PRESENTED_AS_FINDING {rid}")
        if not row.get("proposition"):
            found.append(f"I_NO_PROPOSITION {rid}")
        if row.get("confidence") not in CONFIDENCE_LABELS[:3]:
            found.append(f"I_CONFIDENCE {rid}")
        supports: list[str] = row.get("supports", [])
        if not supports:
            found.append(f"I_NO_SUPPORT {rid}")
        elif any(matter not in rows for matter in supports):
            found.append(f"I_SUPPORT_UNRESOLVED {rid}")
    verdicts = measure or finding_verdicts
    if verdicts(fx) != verdicts(without_inferences(fx)):
        found.append("I_ALTERS_FINDINGS")
    return found


# --- T-43, T-52, T-53, T-58 to T-61: restricted data and editions ----------- #


def edition_texts(edition: dict[str, Any]) -> Iterator[tuple[str, str]]:
    yield "file_name", edition.get("file_name", "")
    for key, value in edition.get("metadata", {}).items():
        yield f"metadata:{key}", value
    for bid, block in edition.get("blocks", {}).items():
        yield f"block:{bid}", block["text"]


def token_released(fx: Fixture, edition: str, role: str, entry: dict[str, Any]) -> bool:
    """`AGENTS.md` rule 4: the decision names the edition, the data class and, for a
    distributable edition, the datum."""
    return any(
        edition in d.get("editions", [])
        and d.get("data_class") == entry["data_class"]
        and (role != "DISTRIBUTABLE" or d.get("datum") == entry["datum"])
        for d in active_decisions(fx, "restricted inclusion")
    )


def edition_violations(fx: Fixture) -> list[str]:
    """DS-9, process section 6: a distributable edition is derived by removal only."""
    if not is_dossier(fx) or not fx.get("editions"):
        return []
    found: list[str] = []
    comps: dict[str, dict[str, Any]] = fx["components"]
    restricted = {cid for cid, comp in comps.items() if comp.get("restricted")}
    editions: dict[str, dict[str, Any]] = fx["editions"]
    for label, edition in editions.items():
        role = edition["role"]
        for where, text in edition_texts(edition):
            for entry in fx.get("leak_audit_list", []):
                if entry["token"] not in text or token_released(fx, label, role, entry):
                    continue
                if role == "DISTRIBUTABLE":
                    found.append(f"LEAK {label}:{where}")
                else:
                    found.append(f"NO_DECISION {label}:{entry['token']}")
    masters = [e["blocks"] for e in editions.values() if e["role"] == "RESTRICTED"]
    kept: dict[str, dict[str, Any]] = {}
    if masters:
        for bid, block in masters[0].items():
            if block["component"] in restricted:
                continue
            kept[bid] = block
            found.extend(
                f"NOT_SEPARABLE {ref}"
                for ref in block.get("refs", [])
                if ref in restricted
            )
    for label, edition in editions.items():
        if edition["role"] != "DISTRIBUTABLE":
            continue
        blocks: dict[str, dict[str, Any]] = edition["blocks"]
        for bid in sorted(kept.keys() | blocks.keys()):
            mine, master = blocks.get(bid), kept.get(bid)
            if (
                mine is None
                or master is None
                or (
                    mine["text"] != master["text"] and not master.get("variant_element")
                )
            ):
                found.append(f"EDITION_DIFF {label}:{bid}")
    for rid, row in fx["ledger"]["rows"].items():
        if row.get("editions") != "RESTRICTED ONLY":
            continue
        if any(loc not in restricted for loc in row["writing"]["draft_location"]):
            found.append(f"RESTRICTED_ONLY_PRESENT {rid}")
        found.extend(
            f"RESTRICTED_ONLY_UNACCOUNTED {label}:{rid}"
            for label, edition in editions.items()
            if edition["role"] == "DISTRIBUTABLE"
            and rid not in edition.get("withheld", [])
        )
    return found


def shared_record_violations(fx: Fixture) -> list[str]:
    """`AGENTS.md` Restricted data rule 6: no restricted value in a shared record."""
    tokens = [entry["token"] for entry in fx.get("leak_audit_list", [])]
    return [
        f"SHARED_LEAK {kind}:{index}"
        for kind, texts in fx.get("shared_records", {}).items()
        for index, text in enumerate(texts)
        if any(token in text for token in tokens)
    ]


def restricted_placement_violations(fx: Fixture) -> list[str]:
    """DS-6, DS-9: summary components are never restricted; restricted-only is marked."""
    if not is_dossier(fx):
        return []
    comps: dict[str, dict[str, Any]] = fx["components"]
    found = [
        f"SUMMARY_RESTRICTED {cid}"
        for cid, comp in comps.items()
        if comp["layer"] == "summary" and comp.get("restricted")
    ]
    for rid, row in fx["ledger"]["rows"].items():
        located: list[str] = row["writing"]["draft_location"]
        only_restricted = bool(located) and all(
            comps.get(loc, {}).get("restricted") for loc in located
        )
        if (
            row["significance"] in HIGH_SIGNIFICANCE
            and only_restricted
            and (
                row.get("editions") != "RESTRICTED ONLY"
                or not row.get("editions_reason")
            )
        ):
            found.append(f"RESTRICTED_ONLY_UNMARKED {rid}")
    return found


def expected_handling(item: dict[str, Any], as_of: str) -> str:
    """DS-9 handling defaults A, C, D, E and F for one datum."""
    if item.get("breach_derived"):
        return "excluded"
    if is_minor(item, as_of) and item.get("reference_form") != "record type and date":
        return "excluded"
    if item.get("holder") == "legal" and item.get("kind") in LEGAL_PUBLIC_KINDS:
        return "restricted" if item.get("other_restriction") else "distributable"
    if item.get("holder") == "natural" and item.get("kind") in SENSITIVE_NATURAL_KINDS:
        return "restricted"
    if item.get("holder") == "natural" and (
        item.get("kind") in DEFAULT_E_NATURAL_KINDS or item.get("other_restriction")
    ):
        return "restricted"
    return "distributable"


def family_violations(fx: Fixture) -> list[str]:
    """`AGENTS.md` rule 7, DS-9 default B: relevance, not kinship, governs a family datum.

    The family-tree test covers every placement; relevance, proportionality and basis
    are required in publication copy and in a distributable edition.
    """
    found = [
        f"KINSHIP_RESTRICTED {entry['datum']}"
        for entry in fx.get("leak_audit_list", [])
        if entry.get("data_class") in KINSHIP_ONLY_CLASSES
    ]
    as_of = age_reference_date(fx)
    roles = edition_roles(fx)
    for iid, item in fx.get("data_items", {}).items():
        if not item.get("family") or is_minor(item, as_of):
            continue
        if (
            item.get("handling") == "restricted"
            and expected_handling(item, as_of) != "restricted"
        ):
            found.append(f"KINSHIP_RESTRICTED {iid}")
        placed = placements(item)
        if placed and item.get("purpose") == "family tree":
            found.append(f"FAMILY_TREE_ONLY {iid}")
        if not any(
            where == PUBLICATION_COPY or roles.get(where) == "DISTRIBUTABLE"
            for where in placed
        ):
            continue
        found.extend(
            f"{code} {iid}"
            for field, code in (
                ("relevance", "FAMILY_NO_RELEVANCE"),
                ("proportionality", "FAMILY_NO_PROPORTIONALITY"),
                ("basis", "FAMILY_NO_BASIS"),
            )
            if not item.get(field)
        )
    return found


def minor_violations(fx: Fixture) -> list[str]:
    """`AGENTS.md` rule 7, DS-9 default C: minors stay out of every placement."""
    as_of = age_reference_date(fx)
    return [
        f"MINOR_INCLUDED {iid}:{placed}"
        for iid, item in fx.get("data_items", {}).items()
        if is_minor(item, as_of)
        and item.get("reference_form") != "record type and date"
        for placed in placements(item)
        if not decided_for(fx, "minor exception", iid, placed)
    ]


def classification_violations(fx: Fixture) -> list[str]:
    """DS-9 defaults A, D, E: legal-person data and natural-person data are told apart."""
    found: list[str] = []
    as_of = age_reference_date(fx)
    roles = edition_roles(fx)
    for iid, item in fx.get("data_items", {}).items():
        expected = expected_handling(item, as_of)
        handling = item.get("handling")
        if handling != expected and not (
            expected == "restricted" and handling == "excluded"
        ):
            found.append(f"MISCLASSED {iid}")
        if expected != "restricted":
            continue
        found.extend(
            f"RESTRICTED_IN_DISTRIBUTABLE {iid}:{edition}"
            for edition in item.get("editions", [])
            if roles.get(edition) == "DISTRIBUTABLE"
            and not decided_for(fx, "restricted inclusion", iid, edition)
        )
    return found


def breach_violations(fx: Fixture) -> list[str]:
    """`AGENTS.md` rule 7, DS-9 default F: breach-derived personal data stays out of
    publication copy and every edition."""
    return [
        f"BREACH_INCLUDED {iid}:{placed}"
        for iid, item in fx.get("data_items", {}).items()
        if item.get("breach_derived")
        for placed in placements(item)
        if not decided_for(fx, "breach data exception", iid, placed)
    ]


# --- T-44, T-45, T-47, T-49 to T-51: product-neutral Core additions --------- #


def cutoff_violations(fx: Fixture) -> list[str]:
    """DS-2, process section 3b: the cut-off governs information dates, never silently."""
    cutoff = fx.get("cutoff")
    if not cutoff:
        return []
    found: list[str] = []
    in_force = cutoff_in_force(fx)
    actual = cutoff.get("actual", "")
    decided = {d.get("cutoff") for d in active_decisions(fx, "research cut-off")}
    if actual and actual > cutoff["planned"] and actual not in decided:
        found.append("ACTUAL_AFTER_PLANNED")
    for number, change in enumerate(cutoff.get("changes", []), start=1):
        decision = fx["decisions"].get(change.get("decision", ""), {})
        if (
            decision.get("status") != "ACTIVE"
            or decision.get("topic") != "research cut-off"
        ):
            found.append(f"CUTOFF_CHANGE_WITHOUT_DECISION {number}")
        before, after = change.get("frame_before"), change.get("frame_after")
        if not after or after == before or fx["frame"]["current_version"] == before:
            found.append(f"CUTOFF_CHANGE_NOT_REVERSIONED {number}")
    admitted = {
        sid
        for d in active_decisions(fx, "post-cut-off admission")
        for sid in d["admits"]
    }
    found.extend(
        f"POST_CUTOFF_ADMITTED {sid}"
        for sid, source in fx.get("sources", {}).items()
        if source.get("admitted")
        and source.get("information_date", "") > in_force
        and sid not in admitted
    )
    printed = cutoff.get("printed", "")
    if printed != in_force:
        found.append("PRINTED_CUTOFF_MISMATCH")
        if printed == cutoff.get("build_date"):
            found.append("BUILD_DATE_AS_CUTOFF")
    return found


def visual_violations(fx: Fixture) -> list[str]:
    """Skill 01 Stage 3b, Visual material: optional, and fully recorded when used.

    An image of a record already in the evidence base, a screenshot, or a table or
    chart built from Ledger rows opens no register; a single illustrative image may
    keep its rights in the internal provenance layer (Skill 03 section 21) instead.
    """
    found: list[str] = []
    register: dict[str, dict[str, Any]] = fx.get("visual_evidence_register", {})
    sources: dict[str, dict[str, Any]] = fx.get("sources", {})
    figures: dict[str, dict[str, Any]] = fx.get("figures", {})
    external = [
        fid
        for fid, figure in figures.items()
        if figure.get("kind") in EXTERNAL_IMAGE_KINDS
        and figure.get("depicts_record") not in sources
    ]
    illustrations = [
        fid for fid in external if figures[fid].get("role") == "illustration"
    ]
    for fid, figure in figures.items():
        role, kind = figure.get("role"), figure.get("kind")
        if role not in FIGURE_ROLES:
            found.append(f"FIGURE_ROLE {fid}")
        if figure.get("generated"):
            if role == "evidence":
                found.append(f"GENERATED_AS_EVIDENCE {fid}")
            if not figure.get("label"):
                found.append(f"GENERATED_UNLABELLED {fid}")
        if kind == "screenshot":
            if not figure.get("locator"):
                found.append(f"SCREENSHOT_NO_LOCATOR {fid}")
            if not figure.get("captured"):
                found.append(f"SCREENSHOT_NO_CAPTURED_DATE {fid}")
            if role != "evidence":
                found.append(f"SCREENSHOT_ROLE {fid}")
        if fid not in external:
            continue
        vid = figure.get("register", "")
        entry = register.get(vid)
        if entry is None:
            kept = sources.get(figure.get("provenance", ""), {}).get("rights")
            if not (kept and illustrations == [fid]):
                found.append(f"VE_MISSING {fid}")
            continue
        found.extend(
            f"{code} {vid}"
            for field, code in (
                ("role", "VE_NO_ROLE"),
                ("source_and_creator", "VE_NO_ATTRIBUTION"),
                ("rights", "VE_NO_RIGHTS"),
            )
            if not entry.get(field)
        )
        if not (entry.get("origin_class") and entry.get("verification_state")):
            found.append(f"VE_NO_VERIFICATION {vid}")
        if entry.get("role") == "evidence" and not entry.get("supports"):
            found.append(f"VE_NO_SUPPORT {vid}")
    return found


def handling_applies(fx: Fixture) -> bool:
    run = fx.get("run", {})
    return bool(run.get("editions")) or bool(run.get("restricted_in_deliverable"))


def target_rule_violations(fx: Fixture) -> list[str]:
    """Skill 03 sections 21 and 27b: Word and render QA apply to paged targets only."""
    targets = set(fx.get("run", {}).get("output_targets", []))
    paged = not targets or bool(targets & PAGED_TARGETS)
    required = {
        *QA_EVERY_TARGET,
        *(QA_PAGED if paged else ()),
        *(QA_HANDLING if handling_applies(fx) else ()),
    }
    applied = set(fx["qa_record"]["applied"])
    known = {*QA_EVERY_TARGET, *QA_PAGED, *QA_HANDLING}
    return [
        *(f"QA_MISSING {item}" for item in sorted(required - applied)),
        *(f"QA_NOT_APPLICABLE {item}" for item in sorted((applied & known) - required)),
    ]


def identity_violations(fx: Fixture) -> list[str]:
    """Skill 01 Stage 5b: records merge only on an identifier anchor or a linking record."""
    found: list[str] = []
    records: dict[str, dict[str, Any]] = fx.get("person_records", {})
    for rid, resolution in fx.get("identity_resolutions", {}).items():
        state = resolution.get("state")
        if state not in ATTRIBUTION_STATES:
            found.append(f"STATE_VOCAB {rid}")
            continue
        if state not in MERGED_STATES or resolution.get("linking_record"):
            continue
        idsets = [records[p]["identifiers"] for p in resolution["records"]]
        kinds = {kind for ids in idsets for kind in ids}
        values = {kind: {ids[kind] for ids in idsets if kind in ids} for kind in kinds}
        if any(len(found_values) > 1 for found_values in values.values()):
            found.append(f"MERGE_CONFLICTING_IDS {rid}")
        elif not any(all(kind in ids for ids in idsets) for kind in kinds):
            found.append(f"MERGE_NO_ANCHOR {rid}")
    found.extend(
        f"ALIAS_UNDOCUMENTED {aid}"
        for aid, alias in fx.get("aliases", {}).items()
        if not alias.get("documented_by")
    )
    return found


def relationship_violations(fx: Fixture) -> list[str]:
    """Skill 02 section 8, Relationship claims: typed, dated, sourced, never upgraded."""
    found: list[str] = []
    relationships: dict[str, dict[str, Any]] = fx.get("relationships", {})
    for rid, rel in relationships.items():
        found.extend(
            f"REL_INCOMPLETE {rid}:{field}"
            for field in ("type", "direction", "basis")
            if not rel.get(field)
        )
        if not (rel.get("from_date") or rel.get("as_of")):
            found.append(f"REL_INCOMPLETE {rid}:dates")
        kind = rel.get("type")
        if kind and kind not in RELATIONSHIP_TYPES:
            found.append(f"REL_TYPE_VOCAB {rid}")
        if (
            kind in NEVER_FROM_GENERIC_LINK
            and rel.get("evidence_kind") in GENERIC_LINK_EVIDENCE
        ):
            found.append(f"REL_UPGRADED {rid}")
        if rel.get("stated_current") and (
            rel.get("to_date") or not rel.get("current_record_date")
        ):
            found.append(f"REL_PAST_AS_CURRENT {rid}")
        via: list[str] = rel.get("via", [])
        hops: list[str] = rel.get("hops", [])
        if via and (
            len(hops) != len(via) + 1 or any(h not in relationships for h in hops)
        ):
            found.append(f"REL_HOP_UNSTATED {rid}")
    found.extend(
        f"EDGE_UNBACKED {eid}"
        for eid, edge in fx.get("graph", {}).get("edges", {}).items()
        if edge.get("relationship") not in relationships
    )
    return found


def designation_violations(fx: Fixture) -> list[str]:
    """Skill 02 section 10: a designation is sourced to its instrument, dated, one lineage."""
    found: list[str] = []
    sources: dict[str, dict[str, Any]] = fx.get("sources", {})
    for did, designation in fx.get("designations", {}).items():
        found.extend(
            f"DESIGNATION_INCOMPLETE {did}:{field}"
            for field in DESIGNATION_FIELDS
            if not designation.get(field)
        )
        lineages = {
            sources.get(sid, {}).get("instrument") or sid
            for sid in designation.get("sources", [])
        }
        if designation.get("lineage_count", 0) > len(lineages):
            found.append(f"MIRROR_COUNTED {did}")
    found.extend(
        f"SCREEN_UNDATED {dom}"
        for dom, row in fx.get("domain_coverage", {}).items()
        if row.get("kind") == "designations"
        and domain_state(row) == "ADDRESSED"
        and not row.get("designation_screen", {}).get("date")
    )
    return found


# --- T-46, T-62: neutrality and handling tokens in fixtures ------------------ #

RATIONALE_EXEMPT_FILES: Final[frozenset[str]] = frozenset(TEXT_GATE_FILES)
PLACEHOLDER_NAME: Final[re.Pattern[str]] = re.compile(
    r"Subject [A-Z]|Authority [A-Z]|Publication [A-Z]"
    r"|Company (?:One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten|Eleven|Twelve)"
)
PLACEHOLDER_ID: Final[re.Pattern[str]] = re.compile(r"ID-\d{4}-TEST")
ID_LIKE: Final[re.Pattern[str]] = re.compile(r"\bID-[\w-]*")
URL_HOST: Final[re.Pattern[str]] = re.compile(
    r"(?:https?://|www\.)([^/\s\"'<>()\[\]]+)", re.IGNORECASE
)
RESERVED_DOMAINS: Final[tuple[str, ...]] = ("example.com", "example.org", "example.net")
NAME_KEYS: Final[frozenset[str]] = frozenset(
    {
        "name",
        "subject",
        "party",
        "person",
        "entity",
        "authority",
        "publication",
        "creator",
        "issuer",
        "source_party",
        "target_party",
        "alias",
        "source_and_creator",
        "credit",
    }
)
ID_KEYS: Final[frozenset[str]] = frozenset({"identifier", "listed_identifier", "token"})


def iter_dossier_scan_files() -> Iterator[Path]:
    """T-46 scope: the profile, the domain catalogue once created, templates, fixtures."""
    for name in (
        "Methodology/dossier-profile-v1.md",
        "Methodology/lite-profile-v1.md",
        "Methodology/corpus-profile-v1.md",
        "Knowledge/dossier-domain-catalogue.md",
    ):
        if (REPO / name).is_file():
            yield REPO / name
    yield from sorted(
        path
        for path in (REPO / "Templates").iterdir()
        if path.is_file() and path.suffix in (".md", ".json")
    )
    yield from sorted(FIXTURES.glob("*.json"))


def benchmark_label_violations(texts: Mapping[str, tuple[str, bool]]) -> list[str]:
    """No banned term in the scanned text; `exempt` only for Skills and process."""
    return [
        f"BENCHMARK_LABEL {name}:{hit}"
        for name, (text, exempt) in texts.items()
        for hit in neutrality_hits(text, exempt=exempt)
    ]


def benchmark_label_variants() -> Iterator[tuple[str, str, bool, bool]]:
    """(name, line, exempt, detected) for every label and its spelling variants."""
    latin = [term for term in SYNTHETIC_TERMS if term.isascii()]
    persian = [term for term in SYNTHETIC_TERMS if not term.isascii()]
    marker = RATIONALE_MARKERS[0]
    for label in latin:
        yield f"{label} inserted", f"Example subject: {label.upper()}.", False, True
        yield (
            f"{label} beside a marker in a scanned file",
            f"{label}, {marker} kept.",
            False,
            True,
        )
        yield (
            f"{label} beside a marker in an exempt file",
            f"{label}, {marker} kept.",
            True,
            False,
        )
    for label in persian:
        arabic = label.replace("ی", "ي").replace("ک", "ك")
        yield f"{label} inserted", f"نمونه: {label}.", False, True
        yield f"{label} in Arabic letters", f"نمونه: {arabic}.", False, True
        yield f"{label} with a ZWNJ suffix", f"نمونه: {label}‌ها", False, True
        yield f"{label} with tatweel", f"{label[:2]}ـ{label[2:]}", False, True
        yield f"{label} with a diacritic", f"{label[:1]}َ{label[1:]}", False, True
    yield "a Persian label inside a longer word", "نمونکیان", False, False


def placeholder_violations(doc: Fixture) -> list[str]:
    """L.2: names, identifiers and URLs in the V5 fixtures use placeholder patterns."""
    found: list[str] = []
    for path, key, value in iter_strings(doc):
        if key in NAME_KEYS and value and not PLACEHOLDER_NAME.fullmatch(value):
            found.append(f"PLACEHOLDER_NAME {path}")
        if (key in ID_KEYS and value and not PLACEHOLDER_ID.fullmatch(value)) or any(
            not PLACEHOLDER_ID.fullmatch(match.group())
            for match in ID_LIKE.finditer(value)
        ):
            found.append(f"PLACEHOLDER_IDENTIFIER {path}")
        for match in URL_HOST.finditer(value):
            host = match.group(1).lower().split(":")[0]
            if not any(host == d or host.endswith(f".{d}") for d in RESERVED_DOMAINS):
                found.append(f"PLACEHOLDER_URL {path}")
    return found


def tlp_violations(doc: Fixture) -> list[str]:
    """DS-9 default G: a handling token never fills an evidence field."""
    return [
        f"TLP_IN_EVIDENCE {path}"
        for path, key, value in iter_strings(doc)
        if key in EVIDENCE_FIELDS and TLP_TOKEN.search(value)
    ]


def tlp_sections() -> dict[str, str]:
    skill01 = (REPO / TEXT_GATE_FILES[0]).read_text(encoding="utf-8")
    skill02 = (REPO / TEXT_GATE_FILES[1]).read_text(encoding="utf-8")
    return {
        "skill01": section_between(skill01, "#### Axis A", "#### Provenance record"),
        "skill02": section_between(
            skill02, "### Confidence is object-specific", "## 12."
        ),
    }


def tlp_canon_violations(sections: Mapping[str, str]) -> list[str]:
    """No TLP token in the Stage 3b axis tables or the Skill 02 section 11 tables."""
    found: list[str] = []
    for name, text in sections.items():
        rows = table_rows(text)
        if not rows:
            found.append(f"TAXONOMY_TABLE_MISSING {name}")
        if any(TLP_TOKEN.search(row) for row in rows):
            found.append(f"TLP_IN_TAXONOMY {name}")
    return found


TLP_CANON_VARIANTS: Final[tuple[tuple[str, str, str, str, tuple[str, ...]], ...]] = (
    (
        "TLP row added to the origin-authority table",
        "skill01",
        "| **E** | Investigator or user assertion |",
        "| **E** | Investigator or user assertion |\n| **TLP:RED** | Restricted handling |",
        ("TLP_IN_TAXONOMY skill01",),
    ),
    (
        "TLP label added to the confidence labels",
        "skill02",
        "| **Unresolved** |",
        "| **TLP:AMBER** | Handling marking |\n| **Unresolved** |",
        ("TLP_IN_TAXONOMY skill02",),
    ),
    (
        "handling marking named in prose outside the tables",
        "skill01",
        "#### Axis B",
        "TLP:CLEAR is a handling marking, never an origin class.\n\n#### Axis B",
        (),
    ),
)


# --- T-54 to T-56: product selection ------------------------------------------ #

PARVANDEH: Final[str] = "پرونده"
KEYWORD_TRIGGERS: Final[tuple[tuple[str, re.Pattern[str]], ...]] = (
    ("selected only by", re.compile(r"selected only by", re.IGNORECASE)),
    (
        "if the instruction contains",
        re.compile(r"if the (?:instruction|brief|request) contains", re.IGNORECASE),
    ),
    (
        "presence of a word",
        re.compile(
            r"(?:presence|appearance|occurrence) of (?:the|a) word", re.IGNORECASE
        ),
    ),
    ("keyword", re.compile(r"(?<!no )\bkeywords?\b", re.IGNORECASE)),
)
SELECTION_CANON_FILES: Final[tuple[str, ...]] = (
    *TEXT_GATE_FILES,
    "Methodology/dossier-profile-v1.md",
    "Methodology/lite-profile-v1.md",
    "Methodology/corpus-profile-v1.md",
    "AGENTS.md",
)


def names_product(instruction: str) -> bool:
    """The literal product word, in either language."""
    return "dossier" in instruction.lower() or "دوسیه" in instruction


def naive_product(instruction: str) -> str:
    """The keyword classifier the canon forbids; used only to prove the fixture bites."""
    if names_product(instruction):
        return "DOSSIER"
    if re.search(r"\bcorpus\b", instruction, re.IGNORECASE) or "کورپوس" in instruction:
        return "CORPUS"
    lite = re.search(r"\blite\b", instruction, re.IGNORECASE) or "لایت" in instruction
    return "LITE" if lite else "ARTICLE"


def product_class(cell: str) -> str:
    upper = cell.strip().upper()
    for product in ("CORPUS", "DOSSIER", "ARTICLE", "UNCERTAIN", "LITE"):
        if upper.startswith(product):
            return product
    return cell.strip()


def example_rows(section: str) -> list[dict[str, str]]:
    """The process section 0 "Product intent examples" table."""
    rows: list[dict[str, str]] = []
    in_table = False
    for line in section.splitlines():
        if line.startswith("| Instruction"):
            in_table = True
            continue
        if not in_table:
            continue
        if not line.startswith("|"):
            break
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if set(cells[0]) <= {"-", " "}:
            continue
        rows.append(
            {
                "instruction": cells[0].strip('"«»').strip(),
                "product": product_class(cells[1]),
            }
        )
    return rows


def selection_violations(scn: Fixture) -> list[str]:
    """Process section 0, Product type: intent, not regex; no keyword selects a product."""
    found: list[str] = []
    section = flat(scn["section"])
    if "intent" not in section.lower() or "not regex" not in section.lower():
        found.append("INTENT_STATEMENT_MISSING")
    found.extend(
        f"KEYWORD_TRIGGER {name}"
        for name, pattern in KEYWORD_TRIGGERS
        if pattern.search(section)
    )
    found.extend(
        f"KEYWORD_TRIGGER {doc}:{name}"
        for doc, text in scn["canon"].items()
        for name, pattern in KEYWORD_TRIGGERS[:3]
        if pattern.search(flat(text))
    )
    canon = {row["instruction"]: row["product"] for row in scn["canon_rows"]}
    rows: list[dict[str, str]] = scn["fixture_rows"]
    for number, row in enumerate(rows, start=1):
        if row["instruction"] not in canon:
            found.append(f"FIXTURE_ROW_UNKNOWN {number}")
        elif row["expected"] != canon[row["instruction"]]:
            found.append(f"FIXTURE_ROW_CONTRADICTS {number}")
    listed = {row["instruction"] for row in rows}
    found.extend(
        f"FIXTURE_ROW_MISSING {number}"
        for number, row in enumerate(scn["canon_rows"], start=1)
        if row["instruction"] not in listed
    )
    if sum(naive_product(row["instruction"]) != row["expected"] for row in rows) < 2:
        found.append("NOT_DISCRIMINATING")
    return found


def parvandeh_violations(scn: Fixture) -> list[str]:
    """Process section 0: «پرونده» alone means the case and never selects DOSSIER."""
    found: list[str] = []
    section = flat(scn["section"])
    if (
        f"«{PARVANDEH}» alone" not in section
        or "never selects a product" not in section
    ):
        found.append("PARVANDEH_STATEMENT_MISSING")
    if not any(
        PARVANDEH in row["instruction"] and not names_product(row["instruction"])
        for row in scn["canon_rows"]
    ):
        found.append("PARVANDEH_ROW_MISSING")
    for source, rows, key in (
        ("canon", scn["canon_rows"], "product"),
        ("fixture", scn["fixture_rows"], "expected"),
    ):
        found.extend(
            f"PARVANDEH_SELECTS_DOSSIER {source}:{number}"
            for number, row in enumerate(rows, start=1)
            if PARVANDEH in row["instruction"]
            and not names_product(row["instruction"])
            and row[key] == "DOSSIER"
        )
    return found


def implicit_dossier_violations(scn: Fixture) -> list[str]:
    """Process section 0: the literal word is sufficient but not necessary."""
    found: list[str] = []
    if "sufficient but not necessary" not in flat(scn["section"]):
        found.append("IMPLICIT_STATEMENT_MISSING")
    if not any(
        row["product"] == "DOSSIER" and not names_product(row["instruction"])
        for row in scn["canon_rows"]
    ):
        found.append("IMPLICIT_ROW_MISSING")
    return found


# --- T-48, T-63, T-64: presets, checkpoints, versions ------------------------ #


def evidence_verdicts(fx: Fixture) -> dict[str, list[str]]:
    """Every rule that is not a component-presence rule (DS-3)."""
    rules: dict[str, Rule] = {
        "core coverage": core_verdicts,
        "domain coverage": domain_verdicts,
        "negatives": negative_violations,
        "lenses": lens_violations,
        "key judgments": key_judgment_violations,
        "inference rows": inference_row_violations,
        "unknowns": unknowns_violations,
        "editions": edition_violations,
        "restricted placement": restricted_placement_violations,
        "shared records": shared_record_violations,
        "family": family_violations,
        "minors": minor_violations,
        "classification": classification_violations,
        "breach": breach_violations,
        "cut-off": cutoff_violations,
        "visual": visual_violations,
        "identity": identity_violations,
        "relationships": relationship_violations,
        "designations": designation_violations,
    }
    return {name: sorted(rule(fx)) for name, rule in rules.items()}


def swap_preset(fx: Fixture) -> Fixture:
    other = copy.deepcopy(fx)
    swapped = "COMPACT" if depth_preset(fx) == "COMPREHENSIVE" else "COMPREHENSIVE"
    other["run"]["depth_preset"] = swapped
    other["ledger"]["header"]["depth_preset"] = swapped
    return other


def preset_parity_violations(fx: Fixture, measure: Measure | None = None) -> list[str]:
    """DS-3: both presets share every evidence and provenance standard.

    `measure` replaces the evidence verdicts only in a probe.
    """
    if not is_dossier(fx) or depth_preset(fx) not in DEPTH_PRESETS:
        return []
    found: list[str] = []
    params: dict[str, dict[str, Any]] = fx["preset_parameters"]
    found.extend(
        f"PRESET_EVIDENCE_DIFF {key}"
        for key in EVIDENCE_PARAMETERS
        if params["COMPACT"].get(key) != params["COMPREHENSIVE"].get(key)
    )
    found.extend(
        f"CONFIDENCE_LABELS {name}"
        for name in sorted(DEPTH_PRESETS)
        if tuple(params[name].get("confidence_labels", ())) != CONFIDENCE_LABELS
    )
    verdicts = measure or evidence_verdicts
    before, after = verdicts(fx), verdicts(swap_preset(fx))
    found.extend(
        f"PRESET_CHANGES_EVIDENCE {name}"
        for name in before
        if before[name] != after[name]
    )
    return found


# DS-3 "Identical in both, without exception": the evidence rules the profile must
# keep listing, and the parameter-table rows that would make one of them a preset
# parameter.
DS3_IDENTICAL: Final[tuple[str, ...]] = (
    "evidence standards",
    "provenance",
    "the Confidence vocabulary",
    "the Finding threshold",
    "the Significance model",
    "source lineage",
    "the citation standard",
)
DS3_EVIDENCE_ROW: Final[re.Pattern[str]] = re.compile(
    r"finding threshold|confidence|citation|provenance|lineage|significance|evidence",
    re.IGNORECASE,
)
PRESET_CANON_VARIANTS: Final[tuple[tuple[str, str, str, str, tuple[str, ...]], ...]] = (
    (
        "a preset-specific Finding threshold row",
        "profile",
        "| Length |",
        "| Finding threshold | One source | Two independent sources |\n| Length |",
        ("DS3_EVIDENCE_PARAMETER Finding threshold",),
    ),
    (
        "the Finding threshold leaves the identical list",
        "profile",
        "the Finding threshold, the\nSignificance model",
        "the\nSignificance model",
        ("DS3_NOT_IDENTICAL the Finding threshold",),
    ),
)


def preset_canon_violations(texts: Mapping[str, str]) -> list[str]:
    """DS-3 canon: evidence rules are listed as identical and never as preset parameters."""
    ds3 = section_between(texts["profile"], "## DS-3 ", "## DS-4 ")
    para = section_between(
        flat(ds3), "Identical in both, without exception", "Swapping the preset"
    )
    found = [f"DS3_NOT_IDENTICAL {term}" for term in DS3_IDENTICAL if term not in para]
    for row in table_rows(ds3)[2:]:
        first = row.strip().strip("|").split("|")[0].strip()
        if DS3_EVIDENCE_ROW.search(first):
            found.append(f"DS3_EVIDENCE_PARAMETER {first}")
    return found


EXTRA_CHECKPOINT: Final[re.Pattern[str]] = re.compile(
    r"\b(?:Checkpoint[ \t]+|CP)(?![123](?![0-9A-Za-z]))\d[0-9A-Za-z]*"
)
CHECKPOINT_VARIANTS: Final[tuple[tuple[str, str, str, str, tuple[str, ...]], ...]] = (
    (
        "fourth checkpoint column added to section 3",
        "process",
        "| Checkpoint 3 — Draft Editorial |",
        "| Checkpoint 3 — Draft Editorial | Checkpoint 4 — Coverage Approval |",
        ("CHECKPOINT_COUNT 4", "EXTRA_CHECKPOINT process"),
    ),
    (
        "revision rounds made a separate checkpoint",
        "process",
        "inside Checkpoint 3",
        "as a separate checkpoint",
        ("CP3_ROUNDS_OUTSIDE",),
    ),
    (
        "profile defines a checkpoint of its own",
        "profile",
        "### Checkpoint 3 (Skill 03 §26)",
        "### Checkpoint 4 (coverage approval)\n\n### Checkpoint 3 (Skill 03 §26)",
        ("PROFILE_DEFINES_CHECKPOINT",),
    ),
    (
        "profile drops its no-checkpoint statement",
        "profile",
        "defines no checkpoint",
        "defines its own stops",
        ("PROFILE_CHECKPOINT_STATEMENT_MISSING",),
    ),
    (
        "profile defines a checkpoint 0",
        "profile",
        "### Checkpoint 3 (Skill 03 §26)",
        "### Checkpoint 0 (product selection)\n\n### Checkpoint 3 (Skill 03 §26)",
        ("PROFILE_DEFINES_CHECKPOINT",),
    ),
    (
        "Skill 01 adds a CP1b stop",
        "skill01",
        "# Skill 01 — Research Intake and Orchestration",
        (
            "# Skill 01 — Research Intake and Orchestration\n\n"
            "Stop at CP1b for coverage approval."
        ),
        ("EXTRA_CHECKPOINT skill01",),
    ),
    (
        "fourth checkpoint subsection added to section 3",
        "process",
        "## 3b. Owner Decision Register",
        "### Checkpoint 4 — Coverage Approval\n\n## 3b. Owner Decision Register",
        ("EXTRA_CHECKPOINT process",),
    ),
    (
        "Lite profile defines a checkpoint of its own",
        "lite",
        "### Checkpoint 2 (Skill 02 section 22)",
        "### Checkpoint 4 (plan approval)\n\n### Checkpoint 2 (Skill 02 section 22)",
        ("LITE_PROFILE_DEFINES_CHECKPOINT",),
    ),
    (
        "Lite profile drops its no-checkpoint statement",
        "lite",
        "defines no checkpoint",
        "defines its own stops",
        ("LITE_PROFILE_CHECKPOINT_STATEMENT_MISSING",),
    ),
    (
        "corpus profile defines a checkpoint of its own",
        "corpus",
        "### Checkpoint 2 (Skill 02 section 22)",
        "### Checkpoint 4 (corpus approval)\n\n### Checkpoint 2 (Skill 02 section 22)",
        ("CORPUS_PROFILE_DEFINES_CHECKPOINT",),
    ),
    (
        "corpus profile drops its no-checkpoint statement",
        "corpus",
        "defines no checkpoint",
        "defines its own stops",
        ("CORPUS_PROFILE_CHECKPOINT_STATEMENT_MISSING",),
    ),
    (
        "Skill 03 turns the editorial revision pass into a checkpoint",
        "skill03",
        "## 19b. Editorial Revision Pass",
        "## 19b. Editorial Revision Pass\n\nThis pass is Checkpoint 4.",
        ("EXTRA_CHECKPOINT skill03",),
    ),
)


def checkpoint_violations(texts: Mapping[str, str]) -> list[str]:
    """Exactly three checkpoints, all in process section 3; no other canon adds one."""
    found: list[str] = []
    section = section_between(texts["process"], "## 3. ", "## 3b.")
    rows = table_rows(section)
    numbers = re.findall(r"Checkpoint (\d+)", rows[0]) if rows else []
    if numbers != ["1", "2", "3"]:
        found.append(f"CHECKPOINT_COUNT {len(numbers)}")
    if "inside Checkpoint 3" not in flat(section):
        found.append("CP3_ROUNDS_OUTSIDE")
    profile = texts["profile"]
    if EXTRA_CHECKPOINT.search(profile):
        found.append("PROFILE_DEFINES_CHECKPOINT")
    if "defines no checkpoint" not in flat(profile):
        found.append("PROFILE_CHECKPOINT_STATEMENT_MISSING")
    for key, label in (("lite", "LITE"), ("corpus", "CORPUS")):
        text = texts.get(key)
        if text is None:
            continue
        if EXTRA_CHECKPOINT.search(text):
            found.append(f"{label}_PROFILE_DEFINES_CHECKPOINT")
        if "defines no checkpoint" not in flat(text):
            found.append(f"{label}_PROFILE_CHECKPOINT_STATEMENT_MISSING")
    found.extend(
        f"EXTRA_CHECKPOINT {name}"
        for name, text in texts.items()
        if name not in ("profile", "lite", "corpus") and EXTRA_CHECKPOINT.search(text)
    )
    return found


def parse_version(version: str) -> tuple[int, ...]:
    """`0.4.x` sorts after every 0.4 patch release and before 0.5.0."""
    return tuple(int(part) if part.isdigit() else 999 for part in version.split("."))


def read_run_state(state: dict[str, Any]) -> tuple[str, str]:
    """Process section 4c: absent keys mean ARTICLE under 0.4.x."""
    return state.get("product_type") or "ARTICLE", state.get("ijos_version") or "0.4.x"


def version_violations(scn: Fixture) -> list[str]:
    """Process section 4c: a resumed run never migrates to a new version silently.

    `AGENTS.md` Current state: a stricter 0.5.0 Restricted data rule applies to a
    resumed 0.4.x run without a switch; the rule 7 adult-family treatment does not,
    and family data in publication copy without a rule 4 decision rests on it.
    """
    found: list[str] = []
    product, version = read_run_state(scn["run_state"])
    if product not in PRODUCT_TYPES:
        found.append(f"PRODUCT_TYPE_VOCAB {product}")
    effective = version
    for did, decision in scn["decisions"].items():
        if (
            decision.get("topic") != "IJOS version switch"
            or decision.get("status") != "ACTIVE"
        ):
            continue
        if decision.get("stage") not in CHECKPOINTS:
            found.append(f"SWITCH_NOT_AT_CHECKPOINT {did}")
        elif parse_version(decision["to_version"]) > parse_version(effective):
            effective = decision["to_version"]
    applied = [
        (rule["rule"], rule["introduced"])
        for rule in scn["applied_rules"]
        if not rule.get("stricter")
    ]
    if product == "DOSSIER":
        applied.append(("product type DOSSIER", "0.5.0"))
    if product == "LITE":
        applied.append(("product type LITE", "0.5.1"))
    if product == "CORPUS":
        applied.append(("product type CORPUS", "0.6.0"))
    applied.extend(
        (f"rule 7 adult-family treatment {iid}", "0.5.0")
        for iid, item in scn.get("data_items", {}).items()
        if item.get("family")
        and item.get("publication_copy")
        and not decided_for(scn, "restricted inclusion", iid, PUBLICATION_COPY)
    )
    found.extend(
        f"V5_RULE_WITHOUT_SWITCH {name}"
        for name, introduced in applied
        if parse_version(introduced) > parse_version(effective)
    )
    return found


# --- check runners -------------------------------------------------------------- #


def metamorphic_probes(base: Fixture) -> dict[str, Callable[[], bool]]:
    """Each metamorphic comparison detects a measure that reads the swapped property.

    Without these probes a disabled comparison would go unnoticed, because no rule
    reads the property it swaps.
    """

    def significance(fx: Fixture) -> list[str]:
        return sorted(row["significance"] for row in fx["ledger"]["rows"].values())

    def resolutions(fx: Fixture) -> list[str]:
        return sorted(row["resolution"] for row in fx["domain_coverage"].values())

    return {
        "T-37": lambda: (
            "LENS_CHANGES_DOMAIN_VERDICT"
            in lens_violations(base, lambda fx: sorted(fx["frame"]["lenses"]))
        ),
        "T-40": lambda: (
            {"SIGNIFICANCE_MOVES_COVERAGE", "COVERAGE_MOVES_SIGNIFICANCE"}
            <= set(significance_coverage_violations(base, significance, resolutions))
        ),
        "T-48": lambda: (
            "PRESET_CHANGES_EVIDENCE probe"
            in preset_parity_violations(base, lambda fx: {"probe": depth_preset(fx)})
        ),
        "T-57": lambda: (
            "I_ALTERS_FINDINGS"
            in inference_row_violations(base, lambda fx: sorted(fx["ledger"]["rows"]))
        ),
    }


def product_parity_violations(
    significance: Fixture,
    measure: Callable[[dict[str, Any], dict[str, dict[str, Any]]], object]
    | None = None,
) -> list[str]:
    """T-34: every Core verdict is identical with product type unset and ARTICLE.

    `measure` replaces the Core coverage verdicts only in a probe.
    """
    judge = measure or coverage_violations
    marked = {
        "op": "set",
        "path": ["ledger", "header", "product_type"],
        "value": "ARTICLE",
    }
    return [
        f"{v['name']}: product type changed a Core verdict"
        for v in [{"name": "conforming ledger", "patch": []}, *significance["variants"]]
        if judge(*build_variant(significance, v["patch"]))
        != judge(*build_variant(significance, [*v["patch"], marked]))
    ]


def check_article_mode(r: Results, article: Fixture, dossier: Fixture) -> None:
    """T-34: dossier-only canon is gated; an article run meets no dossier rule."""
    texts = {
        name: (REPO / name).read_text(encoding="utf-8") for name in TEXT_GATE_FILES
    }
    wrong = [f"canon {hit}" for hit in dossier_term_violations(texts)]
    for name, text, want in TEXT_GATE_VARIANTS:
        got = sorted(dossier_term_violations({"variant": text}))
        if got != sorted(want):
            wrong.append(f"{name}: want {sorted(want)} got {got}")
    held, detail = fixture_variants_hold(article, "T-34", article_violations)
    if not held:
        wrong.append(detail)
    dossier_rules: tuple[tuple[str, Rule], ...] = (
        ("compact", compact_violations),
        ("comprehensive", comprehensive_violations),
        ("lenses", lens_violations),
        ("not applicable", not_applicable_violations),
        ("domain coverage", domain_coverage_violations),
        ("significance and coverage", significance_coverage_violations),
        ("key judgments", key_judgment_violations),
        ("unknowns", unknowns_violations),
        ("editions", edition_violations),
        ("restricted placement", restricted_placement_violations),
        ("preset parity", preset_parity_violations),
    )
    for flavour in ("", "ARTICLE", "LITE", "CORPUS"):
        patch = [{"op": "set", "path": ["run", "product_type"], "value": flavour}]
        run = prepare(article, patch if flavour else [])
        for name, rule in dossier_rules:
            try:
                fired = rule(run)
            except PATCH_ERRORS as exc:
                fired = [repr(exc)]
            if fired:
                wrong.append(f"{name} fired on an article run: {fired}")
    # Every broken dossier variant of a gated rule, re-run without DOSSIER, must be
    # silent; a removed product-type gate fails here.
    gated: dict[str, Rule] = {
        "T-35": compact_violations,
        "T-36": comprehensive_violations,
        "T-37": lens_violations,
        "T-38": not_applicable_violations,
        "T-39": domain_coverage_violations,
        "T-40": significance_coverage_violations,
        "T-41": key_judgment_violations,
        "T-42": unknowns_violations,
        "T-43": edition_violations,
        "T-48": preset_parity_violations,
        "T-53": restricted_placement_violations,
    }
    for variant in dossier["variants"]:
        rule = gated.get(variant["test"])
        if rule is None or not variant["expect"]:
            continue
        for flavour in ("", "ARTICLE", "LITE", "CORPUS"):
            patches = [
                *dossier.get("bases", {}).get(variant.get("base", ""), []),
                *variant["patch"],
                {"op": "set", "path": ["run", "product_type"], "value": flavour},
            ]
            if fired := rule(prepare(dossier, patches)):
                wrong.append(f"{variant['name']} fired without DOSSIER: {fired}")
    significance = load("significance.json")
    wrong.extend(product_parity_violations(significance))
    if not product_parity_violations(
        significance, lambda fx, _: fx["ledger"]["header"].get("product_type")
    ):
        wrong.append("product-type parity probe not detected")
    r.record(
        "T-34",
        "Article mode stays story-led; dossier-only text and rules are gated",
        not wrong,
        "; ".join(wrong) if wrong else detail,
    )


def check_domain_disappearance(r: Results, dossier: Fixture, article: Fixture) -> None:
    """T-39: in a dossier and, for dated negatives, in an article."""

    def rule(fx: Fixture) -> list[str]:
        return [*domain_coverage_violations(fx), *negative_violations(fx)]

    results = [
        fixture_variants_hold(dossier, "T-39", rule),
        fixture_variants_hold(article, "T-39", rule),
    ]
    r.record(
        "T-39",
        "An applicable domain or a dated negative cannot silently disappear",
        all(held for held, _ in results),
        "; ".join(detail for _, detail in results),
    )


def check_dossier_neutrality(r: Results, dossier: Fixture, article: Fixture) -> None:
    """T-46: no benchmark material in the profile, templates or fixtures."""
    texts = {
        path.relative_to(REPO).as_posix(): (
            path.read_text(encoding="utf-8"),
            path.relative_to(REPO).as_posix() in RATIONALE_EXEMPT_FILES,
        )
        for path in iter_dossier_scan_files()
    }
    wrong = [f"leak {hit}" for hit in benchmark_label_violations(texts)]
    for name, doc in (
        ("dossier.json", dossier),
        ("article-run.json", article),
        *(
            (name, load(name))
            for name in (
                "lite-run.json",
                "writing-run.json",
                "approved-text.json",
                "editorial-learning.json",
                "editorial-examples.json",
                "corpus.json",
                "geospatial.json",
                "process-stages.json",
            )
        ),
    ):
        wrong.extend(f"{name} {hit}" for hit in placeholder_violations(doc))
    variants = list(benchmark_label_variants())
    for name, line, exempt, detected in variants:
        if bool(benchmark_label_violations({"variant": (line, exempt)})) != detected:
            wrong.append(f"{name}: expected detected={detected}")
    held, detail = fixture_variants_hold(dossier, "T-46", placeholder_violations)
    if not held:
        wrong.append(detail)
    r.record(
        "T-46",
        "No benchmark label or real identifier enters the profile, templates or fixtures",
        not wrong,
        "; ".join(wrong) if wrong else f"{len(variants)} label variants; {detail}",
    )


def check_both_products(
    r: Results,
    dossier: Fixture,
    article: Fixture,
    checks: Sequence[tuple[str, str, Rule]],
) -> None:
    """T-58, T-59, T-61: `AGENTS.md` rule 7 covers publication copy and every edition.

    Each rule holds in a dossier and in an article; an article without a declared
    cut-off is aged at its research-close date (T-59).
    """
    for test_id, title, rule in checks:
        results = [
            fixture_variants_hold(dossier, test_id, rule),
            fixture_variants_hold(article, test_id, rule),
        ]
        r.record(
            test_id,
            title,
            all(held for held, _ in results),
            "; ".join(detail for _, detail in results),
        )


def check_target_rule(r: Results, dossier: Fixture, article: Fixture) -> None:
    """T-47: Word and render QA follow the declared output target."""
    held, detail = fixture_variants_hold(article, "T-47", target_rule_violations)
    dossier_hits = target_rule_violations(prepare(dossier, []))
    r.record(
        "T-47",
        "Article mode does not inherit Word or PDF requirements",
        held and not dossier_hits,
        detail if not dossier_hits else f"dossier base: {dossier_hits}",
    )


def check_preset_parity(r: Results, dossier: Fixture) -> None:
    """T-48: swapping the preset never changes an evidence verdict."""
    held, detail = fixture_variants_hold(dossier, "T-48", preset_parity_violations)
    if not metamorphic_probes(prepare(dossier, []))["T-48"]():
        held, detail = False, f"metamorphic probe not detected; {detail}"
    texts = {
        "profile": (REPO / "Methodology/dossier-profile-v1.md").read_text(
            encoding="utf-8"
        )
    }
    wrong = [f"canon {hit}" for hit in preset_canon_violations(texts)]
    wrong.extend(
        text_variants_hold(texts, PRESET_CANON_VARIANTS, preset_canon_violations)
    )
    r.record(
        "T-48",
        "COMPACT and COMPREHENSIVE share every evidence and provenance standard",
        held and not wrong,
        detail if not wrong else "; ".join(wrong),
    )


def check_product_selection(r: Results) -> None:
    """T-54 to T-56: product intent is read semantically (process section 0)."""
    selection = load("product-selection.json")
    process = (REPO / "Docs/ijos-process.md").read_text(encoding="utf-8")
    section = section_between(process, "### Product type", "\n### ")
    scenario: Fixture = {
        "section": flat(section),
        "canon": {
            name: (REPO / name).read_text(encoding="utf-8")
            for name in SELECTION_CANON_FILES
        },
        "canon_rows": example_rows(section),
        "fixture_rows": selection["rows"],
        "variants": selection["variants"],
    }
    for test_id, title, rule in (
        (
            "T-54",
            "Product selection is semantic, never a keyword trigger",
            selection_violations,
        ),
        ("T-55", "«پرونده» alone never selects DOSSIER", parvandeh_violations),
        (
            "T-56",
            "An unambiguous dossier instruction selects DOSSIER without the word",
            implicit_dossier_violations,
        ),
    ):
        held, detail = fixture_variants_hold(scenario, test_id, rule)
        r.record(test_id, title, held, detail)


def check_tlp(r: Results, dossier: Fixture) -> None:
    """T-62: TLP stays a handling marking (DS-9 default G)."""
    wrong = [
        f"{path.name} {hit}"
        for path in sorted(FIXTURES.glob("*.json"))
        for hit in tlp_violations(json.loads(path.read_text(encoding="utf-8")))
    ]
    sections = tlp_sections()
    wrong.extend(f"canon {hit}" for hit in tlp_canon_violations(sections))
    wrong.extend(text_variants_hold(sections, TLP_CANON_VARIANTS, tlp_canon_violations))
    held, detail = fixture_variants_hold(dossier, "T-62", tlp_violations)
    if not held:
        wrong.append(detail)
    r.record(
        "T-62",
        "TLP is never an evidence-authority, Confidence or provenance taxonomy",
        not wrong,
        "; ".join(wrong) if wrong else detail,
    )


def check_checkpoints(r: Results) -> None:
    """T-63: the three-checkpoint lifecycle is unchanged."""
    texts = {
        "process": (REPO / "Docs/ijos-process.md").read_text(encoding="utf-8"),
        "profile": (REPO / "Methodology/dossier-profile-v1.md").read_text(
            encoding="utf-8"
        ),
        "lite": (REPO / "Methodology/lite-profile-v1.md").read_text(encoding="utf-8"),
        "corpus": (REPO / "Methodology/corpus-profile-v1.md").read_text(
            encoding="utf-8"
        ),
        "skill01": (REPO / TEXT_GATE_FILES[0]).read_text(encoding="utf-8"),
        "skill02": (REPO / TEXT_GATE_FILES[1]).read_text(encoding="utf-8"),
        "skill03": (REPO / TEXT_GATE_FILES[2]).read_text(encoding="utf-8"),
        "claude": (REPO / "AGENTS.md").read_text(encoding="utf-8"),
    }
    wrong = [f"canon {hit}" for hit in checkpoint_violations(texts)]
    wrong.extend(text_variants_hold(texts, CHECKPOINT_VARIANTS, checkpoint_violations))
    r.record(
        "T-63",
        "Exactly three checkpoints; CP3 revision rounds sit inside Checkpoint 3",
        not wrong,
        "; ".join(wrong) if wrong else f"{len(CHECKPOINT_VARIANTS)} variants detected",
    )


def check_version(r: Results) -> None:
    """T-64: resume and version backward compatibility (process section 4c)."""
    resume = load("resume-version.json")
    legacy = load("run-state.json")
    scenario: Fixture = {
        "run_state": legacy,
        **resume["scenario"],
        "variants": resume["variants"],
    }
    held, detail = fixture_variants_hold(scenario, "T-64", version_violations)
    template = json.loads(
        (REPO / "Templates/run-state.json").read_text(encoding="utf-8")
    )
    vocabulary = template.get("_vocabulary", {})
    template_ok = (
        parse_version(template.get("ijos_version") or "0") >= (0, 5)
        and set(vocabulary.get("product_type", [])) == PRODUCT_TYPES
        and set(vocabulary.get("depth_preset", [])) == DEPTH_PRESETS
        and set(vocabulary.get("output_targets", [])) == OUTPUT_TARGETS
        and set(vocabulary.get("editions[].role", [])) == EDITION_ROLES
        and set(vocabulary.get("lineage.relation", [])) == REUSE_PATHS
    )
    legacy_ok = read_run_state(legacy) == ("ARTICLE", "0.4.x")
    problems = [
        text
        for ok, text in (
            (legacy_ok, "legacy run state not read as ARTICLE under 0.4.x"),
            (template_ok, "run-state template version or vocabulary drifted"),
        )
        if not ok
    ]
    r.record(
        "T-64",
        "A resumed run keeps its recorded version; a switch is a checkpoint decision",
        held and not problems,
        "; ".join(problems) if problems else detail,
    )


def check_v5(r: Results) -> None:
    """T-34 to T-64: IJOS V5 conformance."""
    dossier = load("dossier.json")
    article = load("article-run.json")
    probes = metamorphic_probes(prepare(dossier, []))

    def simple(checks: Sequence[tuple[str, str, Rule]]) -> None:
        for test_id, title, rule in checks:
            held, detail = fixture_variants_hold(dossier, test_id, rule)
            if test_id in probes and not probes[test_id]():
                held, detail = False, f"metamorphic probe not detected; {detail}"
            r.record(test_id, title, held, detail)

    check_article_mode(r, article, dossier)
    simple(
        (
            (
                "T-35",
                "A COMPACT dossier is usable without COMPREHENSIVE-only bloat",
                compact_violations,
            ),
            (
                "T-36",
                "A COMPREHENSIVE dossier keeps chapter-grade coverage and assessments",
                comprehensive_violations,
            ),
            (
                "T-37",
                "Priority Lenses never delete baseline coverage",
                lens_violations,
            ),
            (
                "T-38",
                "A NOT APPLICABLE domain carries a reason and no resolution",
                not_applicable_violations,
            ),
        )
    )
    check_domain_disappearance(r, dossier, article)
    simple(
        (
            (
                "T-40",
                "Significance and coverage status stay separate",
                significance_coverage_violations,
            ),
            (
                "T-41",
                "A Key Judgment cannot masquerade as a Finding",
                key_judgment_violations,
            ),
            ("T-42", "Unknowns and open domains remain visible", unknowns_violations),
            (
                "T-43",
                "A restricted identifier does not leak into a distributable edition",
                edition_violations,
            ),
            (
                "T-44",
                "The research cut-off prevents silent post-cut-off updates",
                cutoff_violations,
            ),
            (
                "T-45",
                "Visual evidence is optional and recorded when used",
                visual_violations,
            ),
        )
    )
    check_dossier_neutrality(r, dossier, article)
    check_target_rule(r, dossier, article)
    check_preset_parity(r, dossier)
    simple(
        (
            (
                "T-49",
                "Identity resolution merges records only on an anchor",
                identity_violations,
            ),
            (
                "T-50",
                "Relationship claims are typed, dated, sourced and never upgraded",
                relationship_violations,
            ),
            (
                "T-51",
                "Designations are sourced to the instrument, dated, one lineage",
                designation_violations,
            ),
            (
                "T-52",
                "No restricted value in recovery packages, logs, file names or prompts",
                shared_record_violations,
            ),
            (
                "T-53",
                "Summary components are never restricted; restricted-only is marked",
                restricted_placement_violations,
            ),
        )
    )
    check_product_selection(r)
    simple(
        (
            (
                "T-57",
                "An I- row is a traceability extension and never a Finding",
                inference_row_violations,
            ),
        )
    )
    check_both_products(
        r,
        dossier,
        article,
        (
            (
                "T-58",
                "Adult family data follows relevance and proportionality, not kinship",
                family_violations,
            ),
            (
                "T-59",
                "Minors are excluded from publication copy and every edition by default",
                minor_violations,
            ),
        ),
    )
    simple(
        (
            (
                "T-60",
                "Legal-person identifiers and public addresses are classified correctly",
                classification_violations,
            ),
        )
    )
    check_both_products(
        r,
        dossier,
        article,
        (
            (
                "T-61",
                "Breach-derived personal data is excluded by default",
                breach_violations,
            ),
        ),
    )
    check_tlp(r, dossier)
    check_checkpoints(r)
    check_version(r)


# --------------------------------------------------------------------------- #
# IJOS 0.5.1: Lite Research (Methodology/lite-profile-v1.md)
# --------------------------------------------------------------------------- #

LITE_PROFILE: Final[str] = "Methodology/lite-profile-v1.md"
LITE_RECORD_KEYS: Final[tuple[str, ...]] = ("question_contract", "editorial_plan")
OBJECTIVE_STATUSES: Final[frozenset[str]] = frozenset(
    {"Satisfied", "Partially satisfied", "Unsatisfied", "Blocked"}
)
LITE_CONTRACT_ELEMENTS: Final[tuple[str, ...]] = (
    "central_question",
    "boundary",
    "audience",
    "output_function",
    "languages",
)
LITE_PLAN_ELEMENTS: Final[tuple[str, ...]] = (
    "reader_proposition",
    "angle",
    "central_assessment",
    "separation",
    "draft_lede",
    "outline",
    "uncertainties",
    "headline_directions",
)
LITE_SEPARATION: Final[tuple[str, ...]] = (
    "established",
    "inferred",
    "uncertain",
    "owner_position",
)
SUMMARY_LAYER: Final[frozenset[str]] = frozenset({"lede", "nut graf"})
LINK_STRENGTH: Final[tuple[str, ...]] = ("none", "association", "documented", "causal")
EVIDENCE_AUDITS: Final[tuple[str, ...]] = (
    "factual and source audit",
    "overclaim audit",
    "verification pass",
    "red team",
)
COUNT_REASON: Final[re.Pattern[str]] = re.compile(
    r"\b\d+\s+(?:search(?:es)?|engines?|documents?|rounds?|sources?)\b", re.IGNORECASE
)
REVISION_ROUND: Final[re.Pattern[str]] = re.compile(r"^CP3-R\d+$")
PERSIAN_DIGITS: Final = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
LITE_PATTERNS: Final[dict[str, dict[str, re.Pattern[str]]]] = {
    "self_reference": {
        "fa": re.compile(r"این (?:مقاله|گزارش|نوشته)"),
        "en": re.compile(r"\bthis (?:article|report|piece|story)\b", re.IGNORECASE),
    },
    "relaying_outlet": {
        "fa": re.compile(r"به گزارش"),
        "en": re.compile(
            r"\b(?:according to (?:a |the )?report(?:s|ing)? (?:by|in|from)|as reported by)\b",
            re.IGNORECASE,
        ),
    },
    "recap": {
        "fa": re.compile(r"همان[‌ ]طور که گفته شد|به طور خلاصه"),
        "en": re.compile(
            r"\b(?:as noted above|as mentioned earlier|in summary|to recap)\b",
            re.IGNORECASE,
        ),
    },
}
LITE_ONLY_TERMS: Final[tuple[tuple[str, re.Pattern[str]], ...]] = (
    ("Question Contract", re.compile(r"question contract", re.IGNORECASE)),
    ("Editorial Plan", re.compile(r"editorial plan", re.IGNORECASE)),
)
LITE_IDENTICAL_TERMS: Final[tuple[str, ...]] = (
    "provenance",
    "verification status",
    "Finding thresholds",
    "Confidence",
    "Significance",
    "Disposition",
    "contradictions",
    "Unknowns",
    "critical opposition",
    "lineage",
    "Synthesis Ledger",
)
LITE_STATEMENTS: Final[tuple[tuple[str, str], ...]] = (
    ("RELAXATION", "never relaxes a Core rule"),
    ("LENGTH", "No length makes a run Lite"),
    ("ENGINE_COUNT", "No fixed number of research engines"),
    ("COMPLETION_COUNT", "never set by a count"),
    ("OWNER_POSITION", "never recorded as a Finding"),
    ("CERTIFICATION", "not a certification"),
    ("FLUENCY", "never becomes more certain because it was rewritten more fluently"),
    ("SECOND_LEDGER", "no ledger of its own"),
    ("PRODUCT_CHANGE", "never changes silently"),
)
LITE_WORD_LIMIT: Final[re.Pattern[str]] = re.compile(
    r"\b\d[\d,]*[ -]words?\b", re.IGNORECASE
)
LITE_EXTRA_PRODUCT: Final[re.Pattern[str]] = re.compile(
    r"\b(?:LITE_[A-Z]+|OPED|OP_ED|COMMENTARY|OPINION)\b"
)


def is_lite(fx: Fixture) -> bool:
    return fx.get("run", {}).get("product_type") == "LITE"


def pass_sequence_ordered(sequence: Sequence[str]) -> bool:
    """Skill 03 sections 19b and 24b: revision, then the audits, then the delta check.

    The Editorial Revision Pass runs on the complete draft; the evidence audits run on
    the revised text; the evidence-delta check follows them and precedes Checkpoint 3.
    """
    try:
        revised = sequence.index("editorial revision pass")
        audits = [sequence.index(name) for name in EVIDENCE_AUDITS]
        delta = sequence.index("evidence-delta check")
        checkpoint = sequence.index("checkpoint 3")
    except ValueError:
        return False
    return revised < min(audits) and max(audits) < delta < checkpoint


def lite_contract_violations(fx: Fixture) -> list[str]:
    """LR-2: the Question Contract is complete, verbatim-backed and evidence-neutral."""
    if not is_lite(fx):
        return []
    contract = fx["question_contract"]
    found: list[str] = []
    if not contract.get("brief_verbatim"):
        found.append("BRIEF_NOT_VERBATIM")
    found.extend(
        f"CONTRACT_ELEMENT_MISSING {name}"
        for name in LITE_CONTRACT_ELEMENTS
        if not contract.get(name)
    )
    languages = contract.get("languages") or []
    if len(languages) > 1 and contract.get("source_of_truth") not in languages:
        found.append("SOURCE_OF_TRUTH_MISSING")
    found.extend(
        f"NO_ALTERNATIVE {pid}"
        for pid, proposition in contract["propositions"].items()
        if not proposition.get("alternatives")
    )
    position = contract.get("owner_position")
    if position and (
        position.get("recorded_as") != "owner position" or position.get("ledger_row")
    ):
        found.append("OWNER_POSITION_AS_FINDING")
    found.extend(
        f"OPEN_REFERENCE_NOT_SURFACED {reference['name']}"
        for reference in contract.get("open_references", [])
        if reference.get("changes_collection") and not reference.get("at_cp1")
    )
    if contract.get("target_length") and not contract.get("length_in_brief"):
        found.append("LENGTH_INVENTED")
    return found


def lite_collection_violations(fx: Fixture) -> list[str]:
    """LR-3: effort follows the need; engines are optional and never corroboration."""
    if not is_lite(fx):
        return []
    contract = fx["question_contract"]
    collection = fx["collection"]
    sources: dict[str, Any] = collection["sources"]
    found: list[str] = []
    for pid, proposition in contract["propositions"].items():
        if not proposition.get("output_bound"):
            continue
        route = collection["routes"].get(pid)
        if route is None:
            found.append(f"NO_ROUTE {pid}")
            continue
        used = [sources[sid] for sid in route.get("sources", []) if sid in sources]
        if used and all(source.get("kind") == "engine report" for source in used):
            found.append(f"ENGINE_ONLY_BASIS {pid}")
        if route.get("corroborated") and len({s["underlying"] for s in used}) < 2:
            found.append(f"ONE_LINEAGE_AS_CORROBORATION {pid}")
    found.extend(
        f"SOURCE_NOT_OPENED {sid}"
        for sid, source in sources.items()
        if not source.get("opened")
    )
    for eid, engine in collection.get("engines", {}).items():
        if not engine.get("need"):
            found.append(f"ENGINE_WITHOUT_NEED {eid}")
        if engine.get("replacement_for") and engine.get("need_satisfied_before"):
            found.append(f"REPLACEMENT_WITHOUT_NEED {eid}")
    found.extend(
        f"TRIGGER_NOT_ACTED {trigger['type']}"
        for trigger in collection.get("triggers", [])
        if not trigger.get("second_route")
    )
    if "required_engine_count" in collection:
        found.append("FIXED_ENGINE_COUNT")
    return found


def lite_completion_violations(fx: Fixture) -> list[str]:
    """LR-4, LR-5: the stop rule, out-of-frame matters, escalation, the product type."""
    if not is_lite(fx):
        return []
    contract = fx["question_contract"]
    closing = fx["collection"]["closing"]
    found = [
        f"QUESTION_STATUS_MISSING {qid}"
        for qid, question in contract["questions"].items()
        if question.get("status") not in OBJECTIVE_STATUSES
    ]
    for pid, proposition in contract["propositions"].items():
        if not proposition.get("output_bound"):
            continue
        if not proposition.get("basis_examined") and not proposition.get(
            "limit_stated"
        ):
            found.append(f"BASIS_NOT_EXAMINED {pid}")
        if (
            proposition.get("central")
            and proposition.get("asserted")
            and not proposition.get("resolved")
        ):
            found.append(f"CENTRAL_UNRESOLVED_ASSERTED {pid}")
    found.extend(
        f"ALTERNATIVE_DROPPED {aid}"
        for aid, alternative in contract["alternatives"].items()
        if not alternative.get("tested") and not alternative.get("kept_open")
    )
    if COUNT_REASON.search(closing.get("reason", "")):
        found.append("CLOSED_BY_COUNT")
    if closing.get("last_round_changed_status") or closing.get("open_gaps"):
        found.append("COLLECTION_STILL_MATERIAL")
    found.extend(
        f"OUT_OF_FRAME_NOT_SURFACED {matter['id']}"
        for matter in fx.get("out_of_frame", [])
        if matter.get("high_significance") and not matter.get("at_cp2")
    )
    escalation = fx.get("escalation", {})
    if escalation.get("triggers") and not escalation.get("decided"):
        found.append("ESCALATION_UNDECIDED")
    history: list[str] = fx.get("product_history", [])
    for earlier, later in pairwise(history):
        if earlier != later and not any(
            decision.get("topic") == "product type"
            and decision.get("value") == later
            and decision.get("status") == "ACTIVE"
            and decision.get("supersedes")
            for decision in fx["decisions"].values()
        ):
            found.append(f"SILENT_PRODUCT_CHANGE {later}")
    return found


def lite_plan_violations(fx: Fixture) -> list[str]:
    """LR-6: Checkpoint 2 carries an Editorial Plan in sentences, tied to the Ledger."""
    if not is_lite(fx):
        return []
    contract = fx["question_contract"]
    plan = fx.get("editorial_plan")
    if not plan or not fx["checkpoints"].get("CP2", {}).get("has_plan"):
        return ["CP2_WITHOUT_PLAN"]
    rows: dict[str, Any] = fx["ledger"]["rows"]
    found = [
        f"PLAN_ELEMENT_MISSING {name}"
        for name in LITE_PLAN_ELEMENTS
        if not plan.get(name)
    ]
    separation = plan.get("separation") or {}
    found.extend(
        f"PLAN_ELEMENT_MISSING separation.{name}"
        for name in LITE_SEPARATION
        if name not in separation
    )
    if "owner position" in separation.get("established", []):
        found.append("OWNER_POSITION_AS_EVIDENCE")
    if plan.get("language") != contract.get("source_of_truth"):
        found.append("PLAN_LANGUAGE")
    outline: list[dict[str, Any]] = plan.get("outline") or []
    placed: set[str] = set()
    for number, item in enumerate(outline, start=1):
        if not item.get("ledger"):
            found.append(f"OUTLINE_UNMAPPED {number}")
        found.extend(
            f"OUTLINE_UNKNOWN_ID {rid}"
            for rid in item.get("ledger", [])
            if rid not in rows
        )
        placed.update(item.get("ledger", []))
    labels = [item.get("label") for item in outline]
    if labels and labels == list(contract.get("question_labels", [])):
        found.append("OUTLINE_MIRRORS_QUESTIONS")
    if plan.get("proposition_at") not in SUMMARY_LAYER:
        found.append("PROPOSITION_BURIED")
    found.extend(
        f"HIGH_SIGNIFICANCE_UNPLACED {rid}"
        for rid, row in rows.items()
        if row.get("significance") in HIGH_SIGNIFICANCE
        and rid not in placed
        and not (row.get("disposition") in NEEDS_REASON and row.get("reason"))
    )
    if plan.get("length_allocation") and not contract.get("target_length"):
        found.append("ALLOCATION_WITHOUT_TARGET")
    return found


def lite_pattern_counts(language: str, paragraphs: Sequence[str]) -> dict[str, int]:
    """Deterministic counts over the text itself: what the audit record must match."""
    text = "\n".join(paragraphs)
    counts = {
        name: len(patterns[language].findall(text))
        for name, patterns in LITE_PATTERNS.items()
    }
    latin = sum(
        1 for p in paragraphs if p.lstrip()[:1].isascii() and p.lstrip()[:1].isalpha()
    )
    other = sum(
        1 for p in paragraphs if p.lstrip()[:1] and not p.lstrip()[:1].isascii()
    )
    counts["other_script_opening"] = latin if language == "fa" else other
    return counts


def lite_audit_violations(fx: Fixture) -> list[str]:
    """LR-7: the editorial audit reads the text, in Persian and in English."""
    if not is_lite(fx):
        return []
    found: list[str] = []
    if not pass_sequence_ordered(fx.get("sequence", [])):
        found.append("AUDIT_OUT_OF_SEQUENCE")
    for language in fx["question_contract"]["languages"]:
        edition = fx["editions"].get(language, {})
        audit = edition.get("audit")
        if not audit:
            found.append(f"AUDIT_MISSING {language}")
            continue
        if audit.get("passages_examined", 0) < 1:
            found.append(f"AUDIT_EXAMINED_NOTHING {language}")
        if audit.get("certified"):
            found.append(f"AUDIT_CLAIMS_CERTIFICATION {language}")
        actual = lite_pattern_counts(language, edition["paragraphs"])
        for name, count in actual.items():
            if audit.get("counts", {}).get(name) != count:
                found.append(f"AUDIT_COUNT_WRONG {language}:{name}")
            if count and name not in audit.get("kept", {}):
                found.append(f"PATTERN_REMAINS {language}:{name}")
        before = "\n".join(edition.get("draft_before_audit", []))
        for revision in audit.get("revisions", []):
            if revision.get("passage", "") not in before or not revision.get("passage"):
                found.append(f"PASSAGE_NOT_IN_TEXT {language}")
            if not revision.get("issue"):
                found.append(f"REVISION_WITHOUT_ISSUE {language}")
    return found


def lite_delta_violations(fx: Fixture) -> list[str]:
    """LR-7: a rewrite never states more than the approved Ledger supports."""
    if not is_lite(fx):
        return []
    return delta_violations(fx)


def delta_violations(fx: Fixture) -> list[str]:
    """Skill 03 section 24b: editing changes sentences, never the evidence."""
    rows: dict[str, Any] = fx["ledger"]["rows"]
    found: list[str] = []
    for version in fx.get("versions", []):
        changes: list[dict[str, Any]] = version.get("changes", [])
        if (changes or version.get("kind") != "draft") and not version.get(
            "delta_checked"
        ):
            found.append(f"DELTA_NOT_RUN {version['id']}")
        for change in changes:
            rid = change["row"]
            row = rows[rid]
            before, after = change["before"], change["after"]
            justified: list[str] = change.get("justified", [])
            ceiling, stated = row.get("confidence"), after.get("confidence")
            if stated is not None and (
                ceiling is None
                or CONFIDENCE_LABELS.index(stated) < CONFIDENCE_LABELS.index(ceiling)
            ):
                found.append(f"CERTAINTY_RAISED {rid}")
            if any(
                qualifier not in after.get("qualifiers", [])
                and qualifier not in justified
                for qualifier in before.get("qualifiers", [])
            ):
                found.append(f"QUALIFIER_DROPPED {rid}")
            if LINK_STRENGTH.index(after.get("link", "none")) > LINK_STRENGTH.index(
                row.get("link_ceiling", "none")
            ):
                found.append(f"LINK_UPGRADED {rid}")
            if (
                before.get("scope_limit")
                and not after.get("scope_limit")
                and "scope_limit" not in justified
            ):
                found.append(f"SCOPE_LIMIT_LOST {rid}")
            if any(
                ref not in row.get("references", []) for ref in after.get("refs", [])
            ):
                found.append(f"REFERENCE_UNSUPPORTED {rid}")
            if before.get("facts", []) != after.get("facts", []) and not change.get(
                "recorded_change"
            ):
                found.append(f"FACT_CHANGED_UNRECORDED {rid}")
            if after.get("stage") not in (None, row.get("stage")):
                found.append(f"STAGE_NOT_IN_LEDGER {rid}")
    final = fx.get("final", {})
    found.extend(
        f"DECISION_NOT_CARRIED {did}"
        for did, decision in fx["decisions"].items()
        if decision.get("status") == "ACTIVE"
        and decision.get("carrier")
        and did not in final.get("carried_decisions", [])
    )
    found.extend(
        f"DISPOSITION_UNRECONCILED {rid}"
        for rid, row in rows.items()
        if row.get("significance") in HIGH_SIGNIFICANCE
        and row.get("disposition") in CARRIED_AT_LAYER
        and rid not in final.get("locations", {})
    )
    found.extend(
        f"PARAGRAPH_UNTRACEABLE {paragraph['n']}"
        for paragraph in final.get("paragraphs", [])
        if paragraph.get("function") == "content" and not paragraph.get("ledger")
    )
    return found


def jalali_to_gregorian(year: int, month: int, day: int) -> tuple[int, int, int]:
    """Solar Hijri to Gregorian, by the arithmetic day-count method."""
    year += 1595
    days = -355668 + 365 * year + (year // 33) * 8 + ((year % 33) + 3) // 4 + day
    days += (month - 1) * 31 if month < 7 else (month - 7) * 30 + 186
    gregorian = 400 * (days // 146097)
    days %= 146097
    if days > 36524:
        days -= 1
        gregorian += 100 * (days // 36524)
        days %= 36524
        if days >= 365:
            days += 1
    gregorian += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        gregorian += (days - 1) // 365
        days = (days - 1) % 365
    leap = (gregorian % 4 == 0 and gregorian % 100 != 0) or gregorian % 400 == 0
    lengths = (31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    month_out = 0
    remaining = days + 1
    while remaining > lengths[month_out]:
        remaining -= lengths[month_out]
        month_out += 1
    return gregorian, month_out + 1, remaining


def date_pair_problem(jalali: dict[str, Any], gregorian: dict[str, Any]) -> str | None:
    """Why a Solar Hijri date and its Gregorian rendering disagree, or `None`."""
    if (jalali.get("d") is None) != (gregorian.get("d") is None):
        return "DATE_PRECISION_INVENTED"
    if jalali.get("d") is not None:
        want = jalali_to_gregorian(jalali["y"], jalali["m"], jalali["d"])
        got = (gregorian["y"], gregorian["m"], gregorian["d"])
        return None if got == want else "DATE_PARITY"
    last_day = 31 if jalali["m"] < 7 else 30 if jalali["m"] < 12 else 29
    first = jalali_to_gregorian(jalali["y"], jalali["m"], 1)[:2]
    last = jalali_to_gregorian(jalali["y"], jalali["m"], last_day)[:2]
    through = gregorian.get("through") or {}
    got_span = ((gregorian["y"], gregorian["m"]), (through.get("y"), through.get("m")))
    return None if got_span == (first, last) else "DATE_PARITY"


def lite_parity_violations(fx: Fixture) -> list[str]:
    """LR-8: two editions, one evidence base, the source-of-truth edition first."""
    if not is_lite(fx):
        return []
    contract = fx["question_contract"]
    languages: list[str] = contract["languages"]
    if len(languages) < 2:
        return []
    parity = fx["parity"]
    source = contract["source_of_truth"]
    second = next(language for language in languages if language != source)
    found: list[str] = []
    if parity.get("approval_order") != [source, second]:
        found.append("SECOND_EDITION_BEFORE_SOURCE")
    for paragraph in parity["paragraphs"]:
        number = paragraph["n"]
        first, other = paragraph.get(source), paragraph.get(second)
        if first is None or other is None:
            found.append(f"STRUCTURE_PARITY {number}")
            continue
        if sorted(first["ledger"]) != sorted(other["ledger"]):
            found.append(f"CLAIM_PARITY {number}")
        if first["refs"] != other["refs"]:
            found.append(f"REFERENCE_PARITY {number}")
        normal = [
            sorted(str(n).translate(PERSIAN_DIGITS) for n in side.get("numbers", []))
            for side in (first, other)
        ]
        if normal[0] != normal[1]:
            found.append(f"NUMBER_PARITY {number}")
        if first.get("confidence", {}) != other.get("confidence", {}):
            found.append(f"CONFIDENCE_PARITY {number}")
        pairs = list(zip(first.get("dates", []), other.get("dates", []), strict=False))
        if len(first.get("dates", [])) != len(other.get("dates", [])):
            found.append(f"DATE_PARITY {number}")
        for one, two in pairs:
            jalali, gregorian = (
                (one, two) if one["calendar"] == "jalali" else (two, one)
            )
            if problem := date_pair_problem(jalali, gregorian):
                found.append(f"{problem} {number}")
        found.extend(
            f"TRANSLATED_QUOTE_AS_ORIGINAL {number}"
            for quote in paragraph.get("quotes", [])
            for language in (source, second)
            if language != quote["original_language"]
            and quote.get(language) == "original"
        )
    return found


def lite_checkpoint_violations(fx: Fixture) -> list[str]:
    """LR-9: three checkpoints; Checkpoint 1 stops only on a qualifying item."""
    if not is_lite(fx):
        return []
    checkpoints: dict[str, Any] = fx["checkpoints"]
    found: list[str] = []
    if set(checkpoints) != CHECKPOINTS:
        found.append("LITE_CHECKPOINT_SET")
    first = checkpoints.get("CP1", {})
    if not first.get("recorded"):
        found.append("CP1_NOT_RECORDED")
    qualifying = first.get("qualifying_items", 0)
    if first.get("stopped") and not qualifying:
        found.append("CP1_STOP_WITHOUT_ITEM")
    if not first.get("stopped") and qualifying:
        found.append("CP1_SKIPPED_WITH_ITEM")
    third = checkpoints.get("CP3", {})
    if third.get("first") != "reading copy":
        found.append("CP3_NOT_READING_COPY_FIRST")
    rounds: list[str] = third.get("rounds", [])
    if any(REVISION_ROUND.match(name) is None for name in rounds):
        found.append("ROUND_OUTSIDE_CP3")
    review = fx.get("parity", {}).get("second_edition_review")
    if len(fx["question_contract"]["languages"]) > 1 and review not in rounds:
        found.append("SECOND_EDITION_NEW_CHECKPOINT")
    return found


LITE_RULES: Final[tuple[tuple[str, str, Rule], ...]] = (
    (
        "T-65",
        "A Lite Question Contract is complete and evidence-neutral",
        lite_contract_violations,
    ),
    (
        "T-66",
        "Lite collection is proportionate; an engine is never corroboration",
        lite_collection_violations,
    ),
    (
        "T-67",
        "Lite research closes on the contract, never on a count; no silent product change",
        lite_completion_violations,
    ),
    (
        "T-68",
        "Checkpoint 2 of a Lite run carries an Editorial Plan tied to the Ledger",
        lite_plan_violations,
    ),
    (
        "T-69",
        "The Lite editorial revision record matches the Persian and the English text",
        lite_audit_violations,
    ),
    (
        "T-70",
        "A rewrite never states more than the approved Ledger supports",
        lite_delta_violations,
    ),
    (
        "T-71",
        "Two language editions agree in claims, Confidence, numbers and dates",
        lite_parity_violations,
    ),
    (
        "T-75",
        "A Lite run keeps three checkpoints; Checkpoint 1 stops only on a qualifying item",
        lite_checkpoint_violations,
    ),
)


def lite_profile_violations(texts: Mapping[str, str]) -> list[str]:
    """LR-1: the Lite profile changes scope and form, never an evidence rule."""
    profile = texts["lite"]
    body = flat(profile)
    found = [
        f"LITE_STATEMENT_MISSING {name}"
        for name, sentence in LITE_STATEMENTS
        if sentence not in body
    ]
    identical = flat(
        section_between(profile, "**Identical to every other run", "Rules:")
    )
    found.extend(
        f"LITE_IDENTICAL_TERM_MISSING {term}"
        for term in LITE_IDENTICAL_TERMS
        if term not in identical
    )
    if LITE_WORD_LIMIT.search(profile):
        found.append("LITE_WORD_LIMIT")
    if LITE_EXTRA_PRODUCT.search(profile):
        found.append("LITE_EXTRA_PRODUCT")
    if re.search(r"depth preset", profile, re.IGNORECASE):
        found.append("LITE_DEPTH_PRESET")
    return found


LITE_PROFILE_VARIANTS: Final[tuple[tuple[str, str, str, str, tuple[str, ...]], ...]] = (
    (
        "profile allows a Core rule to be relaxed",
        "lite",
        "never relaxes a Core rule",
        "may relax a Core rule",
        ("LITE_STATEMENT_MISSING RELAXATION",),
    ),
    (
        "profile sets a word limit",
        "lite",
        "**No checkpoint.**",
        "A Lite output is at most 2,000 words.\n\n**No checkpoint.**",
        ("LITE_WORD_LIMIT",),
    ),
    (
        "profile fixes an engine count",
        "lite",
        "No fixed number of research engines",
        "One research engine is always used",
        ("LITE_STATEMENT_MISSING ENGINE_COUNT",),
    ),
    (
        "profile lets the owner position stand as a Finding",
        "lite",
        "never recorded as a Finding",
        "recorded as a Finding",
        ("LITE_STATEMENT_MISSING OWNER_POSITION",),
    ),
    (
        "profile adds an opinion product",
        "lite",
        "**No preset.**",
        "An opinion text is the product `LITE_OPINION`.\n\n**No preset.**",
        ("LITE_EXTRA_PRODUCT",),
    ),
    (
        "profile drops Significance from the unchanged list",
        "lite",
        "Significance and its independence from",
        "prominence and its independence from",
        ("LITE_IDENTICAL_TERM_MISSING Significance",),
    ),
    (
        "profile certifies editorial quality",
        "lite",
        "it is not a certification of editorial quality",
        "it certifies editorial quality",
        ("LITE_STATEMENT_MISSING CERTIFICATION",),
    ),
)


def lite_term_violations(texts: Mapping[str, str]) -> list[str]:
    """A Lite-only term sits in the Skills and the process only in a Lite-gated unit."""
    found: list[str] = []
    for name, text in texts.items():
        for lineno, unit in text_units(text):
            if "lite" in unit.lower() or "LR-" in unit:
                continue
            found.extend(
                f"UNGATED {name}:{lineno}:{term}"
                for term, pattern in LITE_ONLY_TERMS
                if pattern.search(unit)
            )
    return found


def names_lite(instruction: str) -> bool:
    """The literal product word, in either language."""
    return (
        re.search(r"\blite\b", instruction, re.IGNORECASE) is not None
        or "لایت" in instruction
    )


def lite_selection_violations(scn: Fixture) -> list[str]:
    """Process section 0: LITE is read from intent; length and «تحقیق عمیق» select nothing."""
    section = flat(scn["section"])
    found = [
        f"LITE_SELECTION_STATEMENT_MISSING {name}"
        for name, sentence in (
            ("DEEP_COMMAND", "«تحقیق عمیق» alone never selects LITE"),
            ("LENGTH", "a length limit alone never selects LITE"),
            ("SHORT_DOSSIER", "a short dossier is a DOSSIER run"),
        )
        if sentence not in section
    ]
    rows: list[dict[str, str]] = scn["canon_rows"]
    lite_rows = [row for row in rows if row["product"] == "LITE"]
    if not any(names_lite(row["instruction"]) for row in lite_rows):
        found.append("LITE_NAMED_ROW_MISSING")
    if not any(not names_lite(row["instruction"]) for row in lite_rows):
        found.append("LITE_IMPLICIT_ROW_MISSING")
    expected = {
        "deep command with a length limit": "ARTICLE",
        "lite as an input": "ARTICLE",
        "short dossier": "DOSSIER",
    }
    canon = {row["instruction"]: row["product"] for row in rows}
    for row in scn["fixture_rows"]:
        case = row.get("case")
        if case in expected and canon.get(row["instruction"]) != expected[case]:
            found.append(f"LITE_OVERSELECTED {case}")
    found.extend(
        f"LITE_CASE_MISSING {case}"
        for case in expected
        if not any(row.get("case") == case for row in scn["fixture_rows"])
    )
    return found


def check_lite(r: Results) -> None:
    """T-65 to T-75: IJOS 0.5.1, Lite Research."""
    lite = load("lite-run.json")
    for test_id, title, rule in LITE_RULES:
        held, detail = fixture_variants_hold(lite, test_id, rule)
        r.record(test_id, title, held, detail)

    # T-72: nothing of Lite reaches another product.
    wrong: list[str] = []
    rules = {test_id: rule for test_id, _title, rule in LITE_RULES}
    for variant in lite["variants"]:
        if not variant["expect"]:
            continue
        for flavour in ("", "ARTICLE", "DOSSIER", "CORPUS"):
            patches = [
                *variant["patch"],
                {"op": "set", "path": ["run", "product_type"], "value": flavour},
            ]
            if fired := rules[variant["test"]](prepare(lite, patches)):
                wrong.append(f"{variant['name']} fired without LITE: {fired}")
    for name in ("article-run.json", "dossier.json"):
        if present := [key for key in LITE_RECORD_KEYS if key in load(name)]:
            wrong.append(f"{name} carries Lite records: {present}")
    gate_texts = {
        name: (REPO / name).read_text(encoding="utf-8") for name in TEXT_GATE_FILES
    }
    wrong.extend(lite_term_violations(gate_texts))
    probe = {
        **gate_texts,
        TEXT_GATE_FILES[0]: gate_texts[TEXT_GATE_FILES[0]]
        + "\n\nEvery run writes a Question Contract.\n",
    }
    if not lite_term_violations(probe):
        wrong.append("ungated Lite term not detected")
    r.record(
        "T-72",
        "Article and dossier runs carry no Lite record; Lite-only text is gated",
        not wrong,
        "; ".join(wrong) if wrong else "4 product flavours and 4 canon files clean",
    )

    # T-73: the profile's own limits.
    texts = {"lite": (REPO / LITE_PROFILE).read_text(encoding="utf-8")}
    wrong = [f"canon {hit}" for hit in lite_profile_violations(texts)]
    wrong.extend(
        text_variants_hold(texts, LITE_PROFILE_VARIANTS, lite_profile_violations)
    )
    r.record(
        "T-73",
        "The Lite profile states no evidence rule, no length, no count and no extra product",
        not wrong,
        "; ".join(wrong)
        if wrong
        else f"{len(LITE_PROFILE_VARIANTS)} variants detected",
    )

    # T-74: selection of LITE.
    selection = load("product-selection.json")
    process = (REPO / "Docs/ijos-process.md").read_text(encoding="utf-8")
    section = section_between(process, "### Product type", "\n### ")
    scenario: Fixture = {
        "section": flat(section),
        "canon_rows": example_rows(section),
        "fixture_rows": selection["rows"],
        "variants": selection["variants"],
    }
    held, detail = fixture_variants_hold(scenario, "T-74", lite_selection_violations)
    r.record(
        "T-74",
        "LITE is selected by intent; a length limit or «تحقیق عمیق» alone selects nothing",
        held,
        detail,
    )


# --------------------------------------------------------------------------- #
# IJOS 0.6.0: editorial enforcement and learning (Skill 03 sections 19, 19b, 24b,
# 26b, 30b), the Corpus Report, geospatial enrichment (Skill 01 Stage 5c), process
# stages and attribution (Skill 02 section 8), and the four-product architecture
# --------------------------------------------------------------------------- #

STYLE_GUIDE: Final[str] = "Knowledge/style-guide-v1.md"
OWNER_PROFILE: Final[str] = "Knowledge/owner-editorial-profile-v1.md"
LEARNING_LOG: Final[str] = "Knowledge/editorial-learning-log.md"
ALL_PRODUCT_FLAVOURS: Final[tuple[str, ...]] = (
    "",
    "ARTICLE",
    "DOSSIER",
    "LITE",
    "CORPUS",
)
# Style Guide section 9: the catalogue entries that have a countable signal.
RD_COUNTABLE: Final[tuple[str, ...]] = (
    "RD-01",
    "RD-02",
    "RD-03",
    "RD-05",
    "RD-06",
    "RD-08",
)
LONG_SENTENCE_WORDS: Final[int] = 35
CITATION_MARK: Final[re.Pattern[str]] = re.compile(r"\[[0-9۰-۹,، ]+\]|\[\.\.\.\]")
SENTENCE_END: Final[re.Pattern[str]] = re.compile(r"(?<=[.!?؟])[\"”»]?\s+")
RD_SOURCE_LED: Final[dict[str, re.Pattern[str]]] = {
    "en": re.compile(
        r"^(?:According to (?:a |the )?report|As reported by"
        r"|[A-Z][^,.;:]{0,40}? (?:reported|wrote|writes) that)\b"
    ),
    "fa": re.compile(r"^به (?:گزارش|نوشتهٔ|نوشته)\s"),
}
RD_APPARATUS: Final[dict[str, re.Pattern[str]]] = {
    "en": re.compile(
        r"\bthis (?:report|article|investigation|research|review)\b|\ba search of\b"
        r"|\bcould not be (?:opened|accessed|retrieved)\b"
        r"|\((?:documented|verified|unverified|high confidence|moderate confidence"
        r"|low confidence)[^)]*\)",
        re.IGNORECASE,
    ),
    "fa": re.compile(
        r"این (?:تحقیق|گزارش|مقاله|بررسی)|در جست‌وجوی|\((?:مستند|اطمینان)[^)]*\)"
    ),
}
RD_LIMITS: Final[dict[str, re.Pattern[str]]] = {
    "en": re.compile(
        r"\b(?:no document shows|nothing in the record|cannot be confirmed"
        r"|does not prove|do not prove|has not been proven|there is no evidence that)\b",
        re.IGNORECASE,
    ),
    "fa": re.compile(r"هیچ سندی|ثابت نشده|ثابت نمی‌کند|تأیید نشده|معلوم نیست"),
}
RD_RECAP: Final[dict[str, re.Pattern[str]]] = {
    "en": re.compile(
        r"^(?:as noted above|as mentioned earlier|in sum|in summary|to recap)\b[, ]*",
        re.IGNORECASE,
    ),
    "fa": re.compile(
        r"^(?:همان‌طور که گفته شد|چنان‌که گفته شد|به طور خلاصه|در مجموع)[،, ]*"
    ),
}
RD_FRAMING: Final[dict[str, re.Pattern[str]]] = {
    "en": re.compile(
        r"\b(?:in this context|it should be noted|it is worth noting|in this regard"
        r"|it is important to note|against this backdrop)\b",
        re.IGNORECASE,
    ),
    "fa": re.compile(
        r"در همین راستا|در این راستا|لازم به ذکر است|شایان ذکر است|باید گفت|باید توجه داشت"
    ),
}
RD_CALQUE_FA: Final[re.Pattern[str]] = re.compile(
    r"صورت گرفت|انجام بررسی|مورد \S+ قرار|(?<!\w)توسط(?!\w)"
)


def prose_sentences(paragraph: str) -> list[str]:
    """Sentences of a paragraph, with citation markers and ellipses removed."""
    text = CITATION_MARK.sub(" ", paragraph)
    return [part.strip() for part in SENTENCE_END.split(text) if part.strip()]


def defect_counts(language: str, paragraphs: Sequence[str]) -> dict[str, int]:
    """Countable signals of the recurring-defect catalogue, recomputed from the text.

    An indicator of each defect, never the defect itself: the catalogue says so, and
    a record may keep an instance with a reason.
    """
    sentences = [s for paragraph in paragraphs for s in prose_sentences(paragraph)]
    stripped = [RD_RECAP[language].sub("", s).strip(" .").casefold() for s in sentences]
    repeated = sum(
        stripped.count(text) - 1 for text in set(stripped) if stripped.count(text) > 1
    )
    counts = {
        "RD-01": sum(1 for s in sentences if RD_SOURCE_LED[language].search(s)),
        "RD-02": sum(len(RD_APPARATUS[language].findall(p)) for p in paragraphs),
        "RD-03": sum(1 for p in paragraphs if len(RD_LIMITS[language].findall(p)) >= 2),
        "RD-05": repeated + sum(1 for s in sentences if RD_RECAP[language].search(s)),
        "RD-06": sum(len(RD_FRAMING[language].findall(p)) for p in paragraphs),
        "RD-08": sum(1 for s in sentences if len(s.split()) > LONG_SENTENCE_WORDS),
    }
    if language == "fa":
        counts["RD-08"] += sum(len(RD_CALQUE_FA.findall(p)) for p in paragraphs)
    return counts


def catalogue_section(guide: str) -> str:
    return section_between(guide, "## 9. Recurring Defects", "\n## 10. ")


def catalogue_ids(guide: str) -> list[str]:
    """The `RD-` entries of the Style Guide catalogue table, in order."""
    return [
        match.group(1)
        for line in table_rows(catalogue_section(guide))
        if (match := re.match(r"\|\s*(RD-\d{2})\s*\|", line))
    ]


def profile_ids(profile: str) -> list[str]:
    """The `OEP-` entries that have a section of their own in the profile."""
    return re.findall(r"^## (OEP-\d{3}) ", profile, flags=re.MULTILINE)


def optional_ids(profile: str) -> list[str]:
    """Profile entries the owner keeps as techniques: strength Optional, never a rule."""
    return [
        entry
        for entry in profile_ids(profile)
        if "- **Strength:** Optional"
        in section_between(profile, f"## {entry} ", "\n## ")
    ]


# --- T-76: the editorial rules reach the draft, and the pass shows the text --- #


APPROVED_INPUTS: Final[frozenset[str]] = frozenset(
    {"blueprint", "synthesis ledger", "owner decisions"}
)
# Skill 03 section 19b: countable entries that are never kept in the opening.
OPENING_ENTRIES: Final[tuple[str, ...]] = ("RD-02", "RD-03", "RD-06")


def editorial_pass_violations(fx: Fixture) -> list[str]:
    """Skill 03 sections 19 and 19b, for every product."""
    found: list[str] = []
    known: list[str] = fx["known_rules"]
    optional: list[str] = fx["optional_rules"]
    sequence: list[str] = fx.get("sequence", [])
    brief = fx.get("drafting_brief")
    if not brief:
        found.append("BRIEF_MISSING")
    else:
        try:
            early = sequence.index("drafting brief") < sequence.index("draft")
        except ValueError:
            early = False
        if not early:
            found.append("BRIEF_AFTER_DRAFT")
        if not brief.get("catalogue"):
            found.append("BRIEF_WITHOUT_CATALOGUE")
        if not brief.get("knowledge_versions"):
            found.append("BRIEF_WITHOUT_VERSIONS")
        if brief.get("loaded_from") != "repository files":
            found.append("RULES_NOT_LOADED_FROM_FILES")
        if not APPROVED_INPUTS <= set(brief.get("approved_inputs", [])):
            found.append("BRIEF_WITHOUT_APPROVED_SYNTHESIS")
        if not brief.get("opening"):
            found.append("BRIEF_WITHOUT_OPENING")
        found.extend(
            f"BRIEF_UNKNOWN_RULE {rule}"
            for rule in (*brief.get("catalogue", []), *brief.get("profile_entries", []))
            if rule not in known
        )
    if not pass_sequence_ordered(sequence):
        found.append("PASS_OUT_OF_SEQUENCE")
    reported: list[str] = fx.get("checkpoint_3", {}).get("candidates_reported", [])
    for language, edition in fx["editions"].items():
        record = edition.get("record")
        if not record:
            found.append(f"RECORD_MISSING {language}")
            continue
        if record.get("passages_examined", 0) < 1:
            found.append(f"RECORD_EXAMINED_NOTHING {language}")
        if record.get("certified"):
            found.append(f"RECORD_CLAIMS_CERTIFICATION {language}")
        draft: list[str] = edition["draft_before_pass"]
        text: list[str] = edition["paragraphs"]
        before, after = defect_counts(language, draft), defect_counts(language, text)
        for entry in RD_COUNTABLE:
            if record.get("counts_before", {}).get(entry) != before[entry]:
                found.append(f"COUNT_BEFORE_WRONG {language}:{entry}")
            if record.get("counts_after", {}).get(entry) != after[entry]:
                found.append(f"COUNT_AFTER_WRONG {language}:{entry}")
            if after[entry] and entry not in record.get("kept", {}):
                found.append(f"DEFECT_REMAINS {language}:{entry}")
        found.extend(
            f"OPTIONAL_COUNTED {language}:{entry}"
            for entry in optional
            if entry in record.get("counts_before", {})
            or entry in record.get("counts_after", {})
        )
        opening: dict[str, Any] = record.get("opening", {})
        if opening.get("before") != draft[0] or opening.get("after") != text[0]:
            found.append(f"OPENING_NOT_QUOTED {language}")
        first = defect_counts(language, [text[0]])
        found.extend(
            f"OPENING_DEFECT_KEPT {language}:{entry}"
            for entry in OPENING_ENTRIES
            if first[entry] and not opening.get("limit_needed_to_read_the_finding")
        )
        if sum(before.values()) and text == draft and not record.get("kept"):
            found.append(f"PASS_CHANGED_NOTHING {language}")
        joined_draft, joined_text = "\n".join(draft), "\n".join(text)
        for revision in record.get("revisions", []):
            if revision.get("entry") not in known:
                found.append(f"REVISION_WITHOUT_RULE {language}")
            if revision.get("entry") in optional:
                found.append(f"OPTIONAL_ENFORCED {language}:{revision['entry']}")
            if not revision.get("before") or revision["before"] not in joined_draft:
                found.append(f"REVISION_NOT_IN_DRAFT {language}")
            if not revision.get("after") or revision["after"] not in joined_text:
                found.append(f"REVISION_NOT_IN_TEXT {language}")
        evidence = edition.get("evidence", {})
        for number, held in evidence.get("before", {}).items():
            now = evidence.get("after", {}).get(number, {})
            for key, code in (
                ("refs", "PASS_DROPPED_REFERENCE"),
                ("qualifiers", "PASS_DROPPED_QUALIFIER"),
                ("ledger", "PASS_DROPPED_MATTER"),
            ):
                if set(held.get(key, [])) - set(now.get(key, [])):
                    found.append(f"{code} {language}:{number}")
        found.extend(
            f"CANDIDATE_NOT_REPORTED {candidate}"
            for candidate in record.get("candidates_applied", [])
            if candidate not in reported
        )
    return found


# --- T-78: an owner-edited or owner-approved text is the baseline ------------- #

OWNER_BASELINES: Final[frozenset[str]] = frozenset({"owner-edited", "owner-approved"})
COMPARISON_STATUSES: Final[tuple[str, ...]] = (
    "unchanged",
    "changed as instructed",
    "changed for a stated reason",
    "added",
    "removed",
)


def approved_text_violations(fx: Fixture) -> list[str]:
    """Skill 03 section 26b: only what was asked changes, and the comparison shows it."""
    baseline, operation, result = fx["baseline"], fx["operation"], fx["result"]
    found: list[str] = []
    if baseline.get("source") not in OWNER_BASELINES or operation.get(
        "built_from"
    ) != baseline.get("version"):
        found.append("BASE_NOT_OWNER_VERSION")
    translated = operation.get("kind") == "translation"
    field = "carries" if translated else "text"
    base = {p["id"]: p[field] for p in baseline["paragraphs"]}
    new = {p["id"]: p[field] for p in result["paragraphs"]}
    instructions = {item["id"]: item for item in operation.get("instructions", [])}
    comparison = {item["id"]: item for item in result.get("comparison", [])}
    changed: list[str] = []
    for pid in (*base, *(p for p in new if p not in base)):
        was, now = base.get(pid), new.get(pid)
        if was is None:
            actual = "added"
        elif now is None:
            actual = "removed"
        else:
            actual = "unchanged" if was == now else "changed"
        entry = comparison.get(pid)
        if entry is None:
            found.append(f"COMPARISON_MISSING {pid}")
            continue
        status = entry.get("status", "")
        if status not in COMPARISON_STATUSES:
            found.append(f"COMPARISON_STATUS {pid}")
            continue
        if ("changed" if status.startswith("changed") else status) != actual:
            found.append(f"COMPARISON_WRONG {pid}")
        if actual == "unchanged":
            continue
        changed.append(pid)
        if operation.get("kind") == "layout":
            found.append(f"LAYOUT_CHANGED_TEXT {pid}")
            continue
        instruction = entry.get("instruction")
        if instruction is not None:
            targets = instructions.get(instruction, {}).get("targets", [])
            if pid not in targets:
                found.append(f"UNREQUESTED_CHANGE {pid}")
        elif not entry.get("reason"):
            found.append(f"UNREQUESTED_CHANGE {pid}")
        elif not entry.get("presented_to_owner"):
            found.append(f"REASON_NOT_PRESENTED {pid}")
    if [p for p in base if p in new] != [p for p in new if p in base]:
        found.append("STRUCTURE_REORDERED")
    if not translated:
        text = "\n".join(str(value) for value in new.values())
        if any(item in text for item in fx.get("deleted_material", [])):
            found.append("DELETED_MATERIAL_RETURNED")
    if changed and not result.get("delta_checked"):
        found.append("DELTA_NOT_RUN")
    if operation.get("open_option") and operation.get("option_decided_by") != "owner":
        found.append("OPTION_NOT_ASKED")
    return found


# --- T-79: from an owner correction to a rule --------------------------------- #

CORRECTION_CLASSES: Final[frozenset[str]] = frozenset("ABCDEF")
CORRECTION_STATUSES: Final[frozenset[str]] = frozenset(
    {"PROMOTED", "COVERED", "CANDIDATE", "PROJECT-ONLY", "DECLINED"}
)
CORRECTION_STRENGTHS: Final[frozenset[str]] = frozenset(
    {"Explicit", "Repeated", "Emerging", "One-off"}
)
CLASS_DESTINATIONS: Final[dict[str, frozenset[str]]] = {
    "A": frozenset({"style guide", "methodology"}),
    "B": frozenset({"style guide"}),
    "C": frozenset({"profile"}),
    "D": frozenset({"product profile"}),
    "E": frozenset(),
    "F": frozenset(),
}


def learning_violations(fx: Fixture) -> list[str]:
    """Skill 03 section 30b: what may become a rule, where, and on whose word."""
    found: list[str] = []
    for cid, item in fx["corrections"].items():
        klass, status = item.get("class"), item.get("status")
        strength, destination = item.get("strength"), item.get("destination")
        if klass not in CORRECTION_CLASSES:
            found.append(f"CLASS_INVALID {cid}")
            continue
        if status not in CORRECTION_STATUSES or strength not in CORRECTION_STRENGTHS:
            found.append(f"VOCABULARY {cid}")
            continue
        if item.get("carries_case_content"):
            found.append(f"CASE_CONTENT_RECORDED {cid}")
        if item.get("source") == "conversation memory":
            found.append(f"LEARNED_FROM_MEMORY {cid}")
        if klass == "E" and (status != "PROJECT-ONLY" or destination):
            found.append(f"CASE_DECISION_GENERALIZED {cid}")
        if status == "PROMOTED":
            if not item.get("owner_confirmed"):
                found.append(f"PROMOTED_WITHOUT_OWNER {cid}")
            if strength not in ("Explicit", "Repeated"):
                found.append(f"PROMOTED_ON_WEAK_EVIDENCE {cid}")
            if klass not in "EF" and destination not in CLASS_DESTINATIONS[klass]:
                found.append(f"DESTINATION_MISMATCH {cid}")
            if destination == "methodology" and not item.get("improvement_proposal"):
                found.append(f"METHODOLOGY_WITHOUT_PROPOSAL {cid}")
            if klass == "F":
                found.append(f"UNCONFIRMED_PROMOTED {cid}")
        if strength == "Repeated" and len(set(item.get("runs", []))) < 2:
            found.append(f"REPEATED_WITHOUT_RECURRENCE {cid}")
        if status == "COVERED" and (destination or not item.get("existing_rule")):
            found.append(f"COVERED_NOT_AN_EXISTING_RULE {cid}")
        if status == "CANDIDATE":
            if destination:
                found.append(f"CANDIDATE_WRITTEN_AS_RULE {cid}")
            if item.get("applied_in_runs") and not item.get("reported_at_cp3"):
                found.append(f"CANDIDATE_APPLIED_UNREPORTED {cid}")
        if status == "DECLINED" and item.get("proposed_again"):
            found.append(f"DECLINED_PROPOSED_AGAIN {cid}")
    return found


REGISTER_ROW: Final[re.Pattern[str]] = re.compile(r"^\|\s*(EC-\d{3})\s*\|")


def register_rows(log: str) -> list[list[str]]:
    """The cells of each `EC-` row of the correction register."""
    return [
        [cell.strip() for cell in line.strip().strip("|").split("|")]
        for line in log.splitlines()
        if REGISTER_ROW.match(line)
    ]


REGISTER_HEADER: Final[re.Pattern[str]] = re.compile(
    r"^\|\s*ID\s*\|\s*Run\s*\|\s*Date\s*\|", re.MULTILINE
)


def register_violations(texts: Mapping[str, str]) -> list[str]:
    """A correction register agrees with the Style Guide and the profile.

    A register without entries is valid: it is what a new installation ships. The
    evidence behind the shared catalogue is private to its author, so a text set claims
    to hold it only with the key `evidence`.
    """
    rows = register_rows(texts["log"])
    catalogue = catalogue_ids(texts["guide"])
    known = {*catalogue, *profile_ids(texts["profile"])}
    found: list[str] = []
    if not rows and not REGISTER_HEADER.search(texts["log"]):
        return ["REGISTER_MISSING"]
    identifiers = [row[0] for row in rows]
    if identifiers != [f"EC-{n:03d}" for n in range(1, len(rows) + 1)]:
        found.append("REGISTER_ID_SEQUENCE")
    cited: set[str] = set()
    for row in rows:
        if len(row) != 9:
            found.append(f"REGISTER_ROW_SHAPE {row[0]}")
            continue
        cid, klass, rule, strength, status = row[0], row[5], row[6], row[7], row[8]
        state = status.split()[0] if status else ""
        if klass not in CORRECTION_CLASSES:
            found.append(f"REGISTER_CLASS {cid}")
        if strength not in CORRECTION_STRENGTHS:
            found.append(f"REGISTER_STRENGTH {cid}")
        if state not in CORRECTION_STATUSES:
            found.append(f"REGISTER_STATUS {cid}")
        named = re.findall(r"RD-\d{2}|OEP-\d{3}", rule)
        cited.update(named)
        found.extend(
            f"REGISTER_RULE_UNKNOWN {cid}:{name}" for name in named if name not in known
        )
        if klass == "E" and (state != "PROJECT-ONLY" or rule != "None"):
            found.append(f"REGISTER_CASE_ENTRY {cid}")
        if state == "PROMOTED" and rule in ("", "None"):
            found.append(f"REGISTER_PROMOTED_NO_RULE {cid}")
        if state == "CANDIDATE" and named:
            found.append(f"REGISTER_CANDIDATE_AS_RULE {cid}")
        owned = [name for name in named if name.startswith("OEP-")]
        if state == "PROMOTED" and klass == "C" and not owned:
            found.append(f"REGISTER_OWNER_RULE_SHARED {cid}")
        if state == "PROMOTED" and klass in ("A", "B") and rule == "; ".join(owned):
            found.append(f"REGISTER_SHARED_RULE_IN_PROFILE {cid}")
    found.extend(
        f"CATALOGUE_WITHOUT_EVIDENCE {entry}"
        for entry in catalogue
        if "evidence" in texts and entry not in cited
    )
    section = catalogue_section(texts["guide"])
    for line in table_rows(section):
        match = re.match(r"\|\s*(RD-\d{2})\s*\|", line)
        if match is None:
            continue
        found.extend(
            f"CATALOGUE_RULE_UNKNOWN {match.group(1)}:{name}"
            for name in re.findall(r"OEP-\d{3}", line)
            if name not in known
        )
    return found


# A small synthetic register. The broken variants and the growth check run on it: the
# shipped register is empty, and a researcher's own is private.
REGISTER_SAMPLE: Final[dict[str, str]] = {
    "evidence": "held in this set",
    "log": """## Correction register

| EC-001 | R1 | 2026-01-10 | Owner edit | Source leads | A | RD-01; OEP-001 | Explicit | PROMOTED 2026-01-11 |
| EC-002 | R1 | 2026-01-10 | Owner edit | Process text | A | RD-02 | Explicit | PROMOTED 2026-01-11 |
| EC-003 | R1 | 2026-01-10 | Owner edit | House term | C | OEP-002 | Explicit | PROMOTED 2026-01-11 |
| EC-004 | R2 | 2026-02-10 | Owner edit | A fact of one case | E | None | Explicit | PROJECT-ONLY |
| EC-005 | R2 | 2026-02-10 | Owner edit | Sentence order | C | Candidate for the profile | One-off | CANDIDATE |
| EC-006 | R2 | 2026-02-10 | Owner edit | Source leads | A | RD-01 | Repeated | COVERED |
""",
    "guide": """## 9. Recurring Defects and Their Corrections

| RD-01 | **Source-led narration** | Reason | Rule | OEP-001; section 7 |
| RD-02 | **Research process** | Reason | Rule | Section 7 |

## 10. Language Editions
""",
    "profile": "## OEP-001 Actor first\n\n## OEP-002 House terms\n",
}
REGISTER_VARIANTS: Final[tuple[tuple[str, str, str, str, tuple[str, ...]], ...]] = (
    (
        "a case decision promoted to a rule",
        "log",
        "| E | None | Explicit | PROJECT-ONLY |",
        "| E | RD-01 | Explicit | PROMOTED 2026-02-11 |",
        ("REGISTER_CASE_ENTRY EC-004",),
    ),
    (
        "an entry cites a rule that does not exist",
        "log",
        "| A | RD-01 | Repeated | COVERED |",
        "| A | RD-99 | Repeated | COVERED |",
        ("REGISTER_RULE_UNKNOWN EC-006:RD-99",),
    ),
    (
        "a class outside the vocabulary",
        "log",
        "| C | OEP-002 | Explicit |",
        "| Z | OEP-002 | Explicit |",
        ("REGISTER_CLASS EC-003",),
    ),
    (
        "a candidate written as if it were a rule",
        "log",
        "| C | Candidate for the profile | One-off |",
        "| C | OEP-002 | One-off |",
        ("REGISTER_CANDIDATE_AS_RULE EC-005",),
    ),
    (
        "a catalogue entry loses its only evidence",
        "log",
        "| A | RD-02 | Explicit |",
        "| A | Skill 03 section 21 | Explicit |",
        ("CATALOGUE_WITHOUT_EVIDENCE RD-02",),
    ),
    (
        "the catalogue cites a profile entry that does not exist",
        "guide",
        "| OEP-001; section 7 |",
        "| OEP-099; section 7 |",
        ("CATALOGUE_RULE_UNKNOWN RD-01:OEP-099",),
    ),
    (
        "a status outside the vocabulary",
        "log",
        "| One-off | CANDIDATE |",
        "| One-off | PENDING |",
        ("REGISTER_STATUS EC-005",),
    ),
    (
        "a strength outside the vocabulary",
        "log",
        "| One-off | CANDIDATE |",
        "| Strong | CANDIDATE |",
        ("REGISTER_STRENGTH EC-005",),
    ),
    (
        "a promoted entry names no rule",
        "log",
        "| A | RD-01; OEP-001 | Explicit |",
        "| A | None | Explicit |",
        ("REGISTER_PROMOTED_NO_RULE EC-001",),
    ),
    (
        "an owner preference is written into the shared guide only",
        "log",
        "| C | OEP-002 | Explicit |",
        "| C | RD-02 | Explicit |",
        ("REGISTER_OWNER_RULE_SHARED EC-003",),
    ),
    (
        "a universal rule is kept in one owner's profile only",
        "log",
        "| A | RD-01; OEP-001 | Explicit |",
        "| A | OEP-001 | Explicit |",
        ("REGISTER_SHARED_RULE_IN_PROFILE EC-001",),
    ),
    (
        "the entry numbers skip",
        "log",
        "| EC-006 |",
        "| EC-008 |",
        ("REGISTER_ID_SEQUENCE",),
    ),
    (
        "a row loses a cell",
        "log",
        "| E | None | Explicit | PROJECT-ONLY |",
        "| E | None | PROJECT-ONLY |",
        ("REGISTER_ROW_SHAPE EC-004",),
    ),
)


def register_growth_violations(texts: Mapping[str, str]) -> tuple[int, list[str]]:
    """The next runs may write to a register without breaking its check.

    A valid new entry of every class, a project-only entry and the promotion of an
    open candidate are applied in memory; none may produce a violation.
    """
    rows = register_rows(texts["log"])
    if not rows or register_violations(texts):
        return 0, []
    guide_rule = catalogue_ids(texts["guide"])[0]
    owner_rule = profile_ids(texts["profile"])[0]
    entries = (
        ("A", guide_rule, "Repeated", "COVERED"),
        ("B", guide_rule, "Explicit", "PROMOTED 2027-01-01"),
        ("C", owner_rule, "Explicit", "PROMOTED 2027-01-01"),
        ("C", "Candidate for the profile", "One-off", "CANDIDATE"),
        ("D", "Skill 03 section 19c", "Explicit", "PROMOTED 2027-01-01"),
        ("E", "None", "Explicit", "PROJECT-ONLY"),
        ("F", "None", "One-off", "DECLINED"),
    )
    lines = texts["log"].splitlines()
    last = max(i for i, line in enumerate(lines) if REGISTER_ROW.match(line))
    added = [
        f"| EC-{len(rows) + n:03d} | R99 | 2027-01-01 | Owner edit | Text | "
        + " | ".join(entry)
        + " |"
        for n, entry in enumerate(entries, start=1)
    ]
    grown = "\n".join([*lines[: last + 1], *added, *lines[last + 1 :]])
    found = [
        f"GROWTH_BLOCKED {hit}" for hit in register_violations({**texts, "log": grown})
    ]
    for row in register_rows(grown):
        if row[8].split()[0] != "CANDIDATE":
            continue
        rule = guide_rule if row[5] in ("A", "B") else owner_rule
        old = " | ".join(row)
        new = " | ".join([*row[:6], rule, "Explicit", "PROMOTED 2027-01-01"])
        promoted = grown.replace(old, new)
        found.extend(
            f"PROMOTION_BLOCKED {hit}"
            for hit in register_violations({**texts, "log": promoted})
        )
    return len(register_rows(grown)), found


def optional_technique_violations(texts: Mapping[str, str]) -> list[str]:
    """A technique the owner keeps optional is decided, marked and never a rule."""
    profile = texts["profile"]
    optional = optional_ids(profile)
    listed = [
        match.group(1)
        for line in table_rows(profile)
        if (match := re.match(r"\|\s*(OEP-\d{3})\s*\|.*\|\s*Optional\s*\|$", line))
    ]
    found: list[str] = []
    if sorted(listed) != sorted(optional):
        found.append("OPTIONAL_INDEX_MISMATCH")
    decided: set[str] = set()
    for row in register_rows(texts["log"]):
        if len(row) != 9:
            continue
        named = re.findall(r"OEP-\d{3}", row[6])
        if "as Optional" in row[8]:
            decided.update(named)
            found.extend(
                f"OPTIONAL_BECAME_A_RULE {name}"
                for name in named
                if name not in optional
            )
        elif row[8].startswith("PROMOTED"):
            found.extend(
                f"OPTIONAL_RECORDED_AS_RULE {row[0]}:{name}"
                for name in named
                if name in optional
            )
    found.extend(
        f"OPTIONAL_WITHOUT_DECISION {name}" for name in optional if name not in decided
    )
    return sorted(set(found))


OPTIONAL_SAMPLE: Final[dict[str, str]] = {
    "log": """| EC-001 | R1 | 2026-01-10 | Owner edit | House term | C | OEP-001 | Explicit | PROMOTED 2026-01-11 |
| EC-002 | R2 | 2026-02-10 | Owner decision | A technique | C | OEP-002 | Explicit | PROMOTED 2026-02-11, as Optional |
""",
    "profile": """| OEP-001 | House terms | Global | Explicit |
| OEP-002 | A technique | Global | Optional |

## OEP-001 House terms

- **Strength:** Explicit

## OEP-002 A technique

- **Strength:** Optional

## Guardrails
""",
}
OPTIONAL_VARIANTS: Final[tuple[tuple[str, str, str, str, tuple[str, ...]], ...]] = (
    (
        "an optional technique is made a rule in its section",
        "profile",
        "- **Strength:** Optional",
        "- **Strength:** Explicit",
        ("OPTIONAL_BECAME_A_RULE OEP-002", "OPTIONAL_INDEX_MISMATCH"),
    ),
    (
        "the index shows an optional technique as a rule",
        "profile",
        "| Global | Optional |",
        "| Global | Explicit |",
        ("OPTIONAL_INDEX_MISMATCH",),
    ),
    (
        "the register records an optional technique as an ordinary promotion",
        "log",
        "PROMOTED 2026-02-11, as Optional",
        "PROMOTED 2026-02-11",
        (
            "OPTIONAL_RECORDED_AS_RULE EC-002:OEP-002",
            "OPTIONAL_WITHOUT_DECISION OEP-002",
        ),
    ),
    (
        "a technique is called optional and no owner decision says so",
        "log",
        "| C | OEP-002 | Explicit | PROMOTED 2026-02-11, as Optional |",
        "| C | None | Explicit | DECLINED |",
        ("OPTIONAL_WITHOUT_DECISION OEP-002",),
    ),
)


# --- T-80: synthetic before-and-after examples of the catalogue --------------- #

EXAMPLE_HEADING: Final[re.Pattern[str]] = re.compile(r"^\*\*(RD-\d{2}), ", re.MULTILINE)
COUNTABLE_SENTENCE: Final[re.Pattern[str]] = re.compile(r"countable signal \(([^)]*)\)")
GREGORIAN_MONTHS: Final[tuple[str, ...]] = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)
EDITION_TEXTS: Final[tuple[str, ...]] = ("approved", "drifted", "faithful")


def example_blocks(guide: str) -> dict[str, str]:
    """The synthetic-example block of each catalogue entry."""
    section = section_between(
        catalogue_section(guide), "### Synthetic examples", "\n---"
    )
    marks = list(EXAMPLE_HEADING.finditer(section))
    return {
        mark.group(1): section[
            mark.start() : marks[index + 1].start() if index + 1 < len(marks) else None
        ]
        for index, mark in enumerate(marks)
    }


def example_violations(scn: Fixture) -> list[str]:
    """Style Guide section 9: each entry has an example, and its signal behaves."""
    guide: str = scn["guide"]
    blocks = example_blocks(guide)
    found = [
        f"EXAMPLE_MISSING {entry}"
        for entry in catalogue_ids(guide)
        if entry not in blocks
    ]
    listed = COUNTABLE_SENTENCE.search(flat(catalogue_section(guide)))
    if (
        listed is None
        or tuple(re.findall(r"RD-\d{2}", listed.group(1))) != RD_COUNTABLE
    ):
        found.append("COUNTABLE_LIST_MISMATCH")
    covered: set[str] = set()
    for item in scn["examples"]:
        entry, language = item["entry"], item["language"]
        label = f"{entry}:{language}"
        block = blocks.get(entry, "")
        if item["before"] not in block or item["after"] not in block:
            found.append(f"EXAMPLE_NOT_IN_GUIDE {label}")
        if entry in RD_COUNTABLE:
            covered.add(entry)
            if not defect_counts(language, [item["before"]])[entry]:
                found.append(f"SIGNAL_NOT_ON_BEFORE {label}")
            if defect_counts(language, [item["after"]])[entry]:
                found.append(f"SIGNAL_ON_AFTER {label}")
    found.extend(
        f"COUNTABLE_WITHOUT_EXAMPLE {entry}"
        for entry in RD_COUNTABLE
        if entry not in covered
    )
    for item in scn["controls"]:
        got = bool(defect_counts(item["language"], [item["text"]])[item["entry"]])
        if got != item["signal"]:
            found.append(f"CONTROL_MISREAD {item['entry']}:{item['language']}")
    found.extend(edition_example_violations(scn.get("edition_example"), blocks))
    return found


def edition_example_violations(
    edition: Mapping[str, Any] | None, blocks: Mapping[str, str]
) -> list[str]:
    """The edition-drift example: the faithful edition keeps the date span and the
    attribution of the approved text, and the drifted one loses part of them."""
    if not edition:
        return ["EDITION_EXAMPLE_MISSING"]
    found: list[str] = []
    block = blocks.get(edition["entry"], "")
    if any(edition[key] not in block for key in EDITION_TEXTS):
        found.append("EDITION_EXAMPLE_NOT_IN_GUIDE")
    month = edition["jalali_month"]
    for day in (1, month["days"]):
        year, number, date = jalali_to_gregorian(month["y"], month["m"], day)
        if f"{date} {GREGORIAN_MONTHS[number - 1]} {year}" not in edition["faithful"]:
            found.append("EDITION_EXAMPLE_DATE_WRONG")
    kept: list[str] = edition["must_carry"]
    if any(item not in edition["faithful"] for item in kept):
        found.append("EDITION_EXAMPLE_NOT_FAITHFUL")
    if all(item in edition["drifted"] for item in kept):
        found.append("EDITION_EXAMPLE_NOT_DRIFTED")
    return found


# --- T-81 to T-83: the Corpus Report ------------------------------------------ #

CORPUS_PROFILE: Final[str] = "Methodology/corpus-profile-v1.md"
SYSTEM_OWN: Final[frozenset[str]] = frozenset({"B1", "B2"})
SYSTEM_KINDS: Final[frozenset[str]] = frozenset(
    {"system summary", "system relationship"}
)
RECORD_KINDS: Final[frozenset[str]] = frozenset(
    {"official record", "structured extraction", "screenshot of a record"}
)
RECORD_CLASSES: Final[frozenset[str]] = frozenset({"A1", "A2", "A3", "A4"})
# CR-3: what an action of a corpus run is for. The tool it uses is never the test.
ACTION_PURPOSES: Final[frozenset[str]] = frozenset(
    {"processing", "technical reference", "evidence acquisition"}
)
# CR-4, rule 3: what the source audit of a corpus run establishes.
CORPUS_AUDIT: Final[tuple[str, ...]] = (
    "claims supported by the corpus",
    "no unauthorized evidence",
    "calculations from supplied data",
    "inferences have a basis",
    "no gap filled in silence",
    "provenance preserved",
)
CORPUS_RECORD_KEYS: Final[tuple[str, ...]] = ("boundary", "items", "actions")
CAPTION_FIELDS: Final[tuple[str, ...]] = (
    "shows",
    "how_to_read",
    "withheld",
    "date",
    "source",
)
LINK_WORDING: Final[re.Pattern[str]] = re.compile(
    r"\b(?:is|are|was|were) (?:closely )?(?:linked|connected|tied)\b", re.IGNORECASE
)
NARRATOR_VERBS: Final[str] = r"(?:shows|records|lists|reports|indicates|says|states)"
OUTSIDE_VERIFICATION: Final[re.Pattern[str]] = re.compile(
    r"\bindependently (?:verified|confirmed)\b|\bconfirmed (?:elsewhere|online)\b"
    r"|\b(?:was|were) (?:opened|visited|checked) online\b",
    re.IGNORECASE,
)
ABSENCE_WORDING: Final[re.Pattern[str]] = re.compile(
    r"\bdoes not exist\b|\bnever (?:had|held|existed|owned)\b|\bthere (?:is|was) no\b",
    re.IGNORECASE,
)
STATEMENT_KINDS: Final[frozenset[str]] = frozenset(
    {
        "documented fact",
        "source assertion",
        "finding",
        "calculation",
        "inference",
        "contradiction",
        "limit",
    }
)
OPENING_PLACES: Final[frozenset[str]] = frozenset({"introduction", "summary"})


def is_corpus(fx: Fixture) -> bool:
    return fx.get("run", {}).get("product_type") == "CORPUS"


def system_only(fx: Fixture, basis: Sequence[str]) -> bool:
    """True when every basis item is a system's own analysis or inference."""
    items: dict[str, Any] = fx["items"]
    classes = [items[iid].get("origin_class") for iid in basis if iid in items]
    return bool(classes) and all(c in SYSTEM_OWN for c in classes)


def boundary_violations(fx: Fixture) -> list[str]:
    """CR-2: a recorded boundary, owner-decided amendments and one product."""
    found: list[str] = []
    boundary: dict[str, Any] = fx["boundary"]
    decisions: dict[str, Any] = fx["decisions"]

    def decided(did: str | None, topic: str) -> bool:
        entry = decisions.get(did or "", {})
        return entry.get("topic") == topic and entry.get("status") == "ACTIVE"

    if not boundary.get("authorized"):
        found.append("BOUNDARY_NOT_RECORDED")
    if not decided(boundary.get("boundary_decision"), "authorized corpus"):
        found.append("BOUNDARY_UNDECIDED")
    amended: set[str] = set()
    for amendment in boundary.get("amendments", []):
        added = set(amendment.get("added", []))
        amended |= added
        if not decided(amendment.get("decision"), "corpus amendment"):
            found.append(f"AMENDMENT_UNDECIDED {','.join(sorted(added))}")
    for iid, item in fx["items"].items():
        if item.get("supplied") == "later" and iid not in amended:
            found.append(f"ITEM_WITHOUT_AMENDMENT {iid}")
        if item.get("supplied") == "found nearby":
            found.append(f"ITEM_OUTSIDE_BOUNDARY {iid}")
    if fx["run"].get("product_changed") and not decided(
        fx["run"].get("product_decision"), "product type"
    ):
        found.append("PRODUCT_CHANGED_SILENTLY")
    return found


def evidence_boundary_violations(fx: Fixture) -> list[str]:
    """CR-3, CR-4: no evidence from outside, whatever the tool; any tool for the work.

    An action is judged by what it is for and by whether it brings in a fact about the
    subject. Being online is recorded and is never a violation by itself.
    """
    found: list[str] = []
    for aid, action in fx["actions"].items():
        purpose = action.get("purpose")
        if purpose not in ACTION_PURPOSES:
            found.append(f"ACTION_PURPOSE {aid}")
        if action.get("restricted") and action.get("sent_to_external_service"):
            found.append(f"RESTRICTED_DATA_SENT {aid}")
        if purpose != "evidence acquisition" and not action.get("brings_subject_fact"):
            continue
        breach = fx.get("breaches", {}).get(aid)
        if breach is None:
            found.append(f"OUTSIDE_EVIDENCE {aid}")
        elif not (
            breach.get("removed")
            and breach.get("rechecked")
            and breach.get("reported_at") in CHECKPOINTS
        ):
            found.append(f"BREACH_NOT_HANDLED {aid}")
    return found


def corpus_violations(fx: Fixture) -> list[str]:
    """CR-2 to CR-6: the boundary holds and the material is weighed as evidence."""
    if not is_corpus(fx):
        return []
    found = [*boundary_violations(fx), *evidence_boundary_violations(fx)]
    items: dict[str, Any] = fx["items"]
    corpus_map: dict[str, Any] = fx["corpus_map"]
    if "gaps" not in corpus_map or "contradictions" not in corpus_map:
        found.append("CORPUS_MAP_INCOMPLETE")
    counted: dict[str, int] = {}
    for iid, item in items.items():
        klass, kind = item.get("origin_class"), item.get("kind")
        if not klass:
            found.append(f"ITEM_UNCLASSIFIED {iid}")
        elif kind in SYSTEM_KINDS and klass not in SYSTEM_OWN:
            found.append(f"SYSTEM_OUTPUT_AS_RECORD {iid}")
        elif kind in RECORD_KINDS and klass not in RECORD_CLASSES:
            found.append(f"RECORD_DOWNGRADED {iid}")
        if item.get("read") != "in full" and iid not in corpus_map.get("unread", []):
            found.append(f"UNREAD_NOT_NAMED {iid}")
        if item.get("underlying"):
            counted[item["underlying"]] = counted.get(item["underlying"], 0) + int(
                item.get("counted", 1)
            )
    found.extend(
        f"LINEAGE_COUNTED_TWICE {underlying}"
        for underlying, times in counted.items()
        if times > 1
    )
    found.extend(
        f"CONTRADICTION_NOT_RECORDED {xid}"
        for xid in corpus_map.get("contradictions", [])
        if xid not in fx.get("conflicts", {})
    )
    for fid, finding in fx["findings"].items():
        basis: list[str] = finding.get("basis", [])
        if not basis:
            found.append(f"FINDING_WITHOUT_ITEM {fid}")
        found.extend(
            f"SOURCE_OUTSIDE_CORPUS {fid}:{iid}" for iid in basis if iid not in items
        )
        if finding.get("confidence_source") == "system score":
            found.append(f"SYSTEM_SCORE_AS_CONFIDENCE {fid}")
        lineages = {
            items[iid].get("underlying") or iid for iid in basis if iid in items
        }
        if finding.get("corroborated") and len(lineages) < 2:
            found.append(f"ONE_LINEAGE_AS_CORROBORATION {fid}")
    for rid, relation in fx.get("relationships", {}).items():
        if (
            system_only(fx, relation.get("basis", []))
            and not relation.get("document")
            and relation.get("type") != "association"
        ):
            found.append(f"ASSOCIATION_AS_RELATIONSHIP {rid}")
    return found


def calculation_violations(
    sid: str, statement: Mapping[str, Any], items: Mapping[str, Any]
) -> list[str]:
    """CR-4, CR-6: a calculation names supplied inputs, and its result follows."""
    inputs: list[dict[str, Any]] = statement.get("inputs", [])
    if not inputs:
        return [f"CALCULATION_WITHOUT_INPUTS {sid}"]
    found = [
        f"SOURCE_OUTSIDE_CORPUS {sid}:{entry['item']}"
        for entry in inputs
        if entry["item"] not in items
    ]
    values = [entry["value"] for entry in inputs]
    results = {"sum": sum(values), "difference": values[0] - sum(values[1:])}
    if statement.get("result") != results.get(statement.get("operation", "")):
        found.append(f"CALCULATION_WRONG {sid}")
    return found


def corpus_audit_violations(fx: Fixture) -> list[str]:
    """CR-4: the source audit answers six questions and guarantees nothing."""
    audit: dict[str, Any] = fx.get("audit", {})
    found = [
        f"AUDIT_INCOMPLETE {name}"
        for name in CORPUS_AUDIT
        if name not in audit.get("established", [])
    ]
    if audit.get("recorded_with") != "audit results of the run":
        found.append("AUDIT_SECOND_LEDGER")
    if audit.get("technical_guarantee_claimed"):
        found.append("AUDIT_CLAIMS_GUARANTEE")
    return found


def corpus_report_violations(fx: Fixture) -> list[str]:
    """CR-4, CR-6 to CR-10: seven kinds of statement, the audit and the payloads."""
    if not is_corpus(fx):
        return []
    found: list[str] = []
    run: dict[str, Any] = fx["run"]
    if run.get("request") == "production of an approved text":
        found.extend(
            f"PRODUCTION_OPENED_ROUND {stage}"
            for stage in run.get("rounds_opened", [])
            if stage != "production"
        )
        if run.get("wording_changed"):
            found.append("PRODUCTION_CHANGED_TEXT")
        return found
    if run.get("depth_preset") or "preset" in run:
        found.append("CORPUS_PRESET")
    found.extend(corpus_audit_violations(fx))
    items: dict[str, Any] = fx["items"]
    report: dict[str, Any] = fx["report"]
    associations = {
        rid
        for rid, relation in fx.get("relationships", {}).items()
        if relation.get("type") == "association"
    }
    labels = "|".join(re.escape(label) for label in report.get("carrier_labels", []))
    narrator = re.compile(rf"^(?:{labels}) {NARRATOR_VERBS}\b") if labels else None
    pasted = [
        flat(sentence)
        for item in items.values()
        if item.get("kind") == "system summary"
        for sentence in prose_sentences(item.get("prose", ""))
    ]
    for sid, statement in report["statements"].items():
        text, kind = statement["text"], statement["kind"]
        basis: list[str] = statement.get("basis", [])
        if kind not in STATEMENT_KINDS:
            found.append(f"STATEMENT_KIND {sid}")
        if kind == "limit":
            if ABSENCE_WORDING.search(text):
                found.append(f"SILENCE_AS_ABSENCE {sid}")
        elif not basis:
            found.append(f"STATEMENT_WITHOUT_ITEM {sid}")
        found.extend(
            f"SOURCE_OUTSIDE_CORPUS {sid}:{iid}" for iid in basis if iid not in items
        )
        if kind == "inference" and not statement.get("marked_as_assessment"):
            found.append(f"ASSESSMENT_NOT_MARKED {sid}")
        if kind == "source assertion" and (
            not statement.get("attributed_to") or statement["attributed_to"] not in text
        ):
            found.append(f"ASSERTION_NOT_ATTRIBUTED {sid}")
        if kind == "calculation":
            found.extend(calculation_violations(sid, statement, items))
        if kind == "contradiction" and len(set(basis)) < 2:
            found.append(f"ONE_SIDE_OF_CONFLICT {sid}")
        if OUTSIDE_VERIFICATION.search(text):
            found.append(f"OUTSIDE_VERIFICATION_CLAIMED {sid}")
        sentences = prose_sentences(text)
        if narrator and any(narrator.search(s) for s in sentences):
            found.append(f"CARRIER_AS_NARRATOR {sid}")
        found.extend(
            f"SYSTEM_VOCABULARY {sid}:{term}"
            for term in report.get("system_terms", [])
            if term in text
        )
        if any(flat(s) in pasted for s in sentences):
            found.append(f"PASTED_SYSTEM_PROSE {sid}")
        if associations & set(
            statement.get("relationships", [])
        ) and LINK_WORDING.search(text):
            found.append(f"ASSOCIATION_WORDED_AS_LINK {sid}")
    found.extend(
        f"SECTION_UNSUPPORTED {name}"
        for name, held in report["sections"].items()
        if not held
    )
    places: list[str] = report.get("basis_stated_in", [])
    if len(places) != 1:
        found.append(f"BASIS_STATED {len(places)}")
    if OPENING_PLACES & set(places) and not report.get("basis_changes_reading"):
        found.append("BASIS_IN_OPENING")
    for table in report.get("tables", []):
        spellings: dict[str, set[str]] = {}
        for row in table["rows"]:
            spellings.setdefault(row["entity"], set()).add(row["name"])
        entities = [row["entity"] for row in table["rows"]]
        found.extend(
            f"TABLE_DUPLICATE_ENTITY {table['id']}:{entity}"
            for entity in sorted(set(entities))
            if entities.count(entity) > 1 and len(spellings[entity]) == 1
        )
        found.extend(
            f"NAME_VARIANT_IN_TABLE {table['id']}:{entity}"
            for entity, forms in sorted(spellings.items())
            if len(forms) > 1
        )
    figures: list[dict[str, Any]] = report.get("figures", [])
    if [figure["n"] for figure in figures] != list(range(1, len(figures) + 1)):
        found.append("FIGURE_SEQUENCE")
    for figure in figures:
        found.extend(
            f"CAPTION_INCOMPLETE {figure['n']}:{name}"
            for name in CAPTION_FIELDS
            if not figure.get("caption", {}).get(name)
        )
        basis = figure.get("basis", [])
        if not basis or any(iid not in items for iid in basis):
            found.append(f"FIGURE_NOT_FROM_CORPUS {figure['n']}")
    checkpoints: dict[str, Any] = fx["checkpoints"]
    if set(checkpoints) != CHECKPOINTS:
        found.append("CORPUS_CHECKPOINT_SET")
    found.extend(
        f"PAYLOAD_INCOMPLETE {cid}:{name}"
        for cid, names in (
            ("CP1", ("boundary", "coverage", "unread_items", "limits")),
            ("CP2", ("findings", "architecture", "contradictions", "limits")),
            ("CP3", ("basis_sentence", "audit", "amendments", "breaches")),
        )
        for name in names
        if name not in checkpoints.get(cid, {}).get("payload", [])
    )
    return found


CORPUS_STATEMENTS: Final[tuple[tuple[str, str], ...]] = (
    ("RELAXATION", "never relaxes a Core rule"),
    ("NO_PROVIDER", "No provider is mandatory"),
    ("NO_PRESET", "has no depth setting"),
    (
        "PRINCIPLE",
        "A closed evidence corpus, not a closed execution environment",
    ),
    (
        "CLOSED",
        (
            "Every factual claim and every substantive finding about the subject rests "
            "on the authorized corpus"
        ),
    ),
    ("RESEARCH", "further research about the subject"),
    ("ANY_ROUTE", "a research engine or an external AI service"),
    ("RECALL", "filling an evidentiary gap from general knowledge"),
    ("TECHNICAL", "technical documentation, software help and reference material"),
    ("ANY_TOOL", "with any suitable and authorized tool, local or online"),
    ("NOT_A_SOURCE", "Technical material is not a source"),
    ("NO_TRANSMISSION", "Permission to use a tool is not permission to send it"),
    ("LINK", "Its presence does not authorize taking evidence from the page"),
    ("SCREENSHOT", "It authorizes no retrieval of further entries from that registry"),
    ("NO_VERIFICATION", "is never called independently verified"),
    ("AMENDMENT", "An amendment is an owner decision"),
    ("PRODUCT", "The product never changes silently"),
    ("NO_TOOL_BLOCK", "No tool is switched off because the product is"),
    ("NO_GUARANTEE", "no automated test proves that a model never drew on outside"),
    (
        "SYNTHESIS",
        "The report may compare, calculate, reconcile, interpret and conclude",
    ),
    ("GEOGRAPHY", "no further geographical information about the subject is retrieved"),
    ("SILENCE", "Silence is not proof of absence"),
    ("SECOND_LEDGER", "no ledger of its own"),
    (
        "PRODUCTION",
        "It opens no Discovery, no research, no synthesis and no writing round",
    ),
    ("NOT_VALIDATED", "No real corpus run has been completed and reviewed"),
)
# The public map project the methodology names as an example, and an invented platform.
PROVIDER_NAMES: Final[re.Pattern[str]] = re.compile(
    r"mahsa alert|\bplatform one\b", re.IGNORECASE
)
SHARE_THRESHOLD: Final[re.Pattern[str]] = re.compile(
    r"\b\d{1,3}\s?(?:%|percent)", re.IGNORECASE
)
CORPUS_EXTRA_PRODUCT: Final[re.Pattern[str]] = re.compile(r"\bCORPUS_[A-Z]+\b")


def corpus_profile_violations(texts: Mapping[str, str]) -> list[str]:
    """CR-1 to CR-11: the rule stands, names no provider and relaxes nothing."""
    profile = texts["corpus"]
    body = flat(profile)
    found = [
        f"CORPUS_STATEMENT_MISSING {name}"
        for name, sentence in CORPUS_STATEMENTS
        if sentence not in body
    ]
    identical = flat(
        section_between(profile, "**Identical to every other run", "Every statement")
    )
    found.extend(
        f"CORPUS_IDENTICAL_TERM_MISSING {term}"
        for term in LITE_IDENTICAL_TERMS
        if term not in identical
    )
    if PROVIDER_NAMES.search(profile):
        found.append("CORPUS_PROVIDER_NAMED")
    if SHARE_THRESHOLD.search(profile):
        found.append("CORPUS_THRESHOLD")
    if CORPUS_EXTRA_PRODUCT.search(profile):
        found.append("CORPUS_EXTRA_PRODUCT")
    return found


CORPUS_PROFILE_VARIANTS: Final[
    tuple[tuple[str, str, str, str, tuple[str, ...]], ...]
] = (
    (
        "profile names a mandatory provider",
        "corpus",
        "No provider\nis mandatory",
        "The corpus comes from Platform One",
        ("CORPUS_PROVIDER_NAMED", "CORPUS_STATEMENT_MISSING NO_PROVIDER"),
    ),
    (
        "profile sets a share threshold",
        "corpus",
        "**No checkpoint.**",
        "A corpus holds 90 percent of the evidence.\n\n**No checkpoint.**",
        ("CORPUS_THRESHOLD",),
    ),
    (
        "profile allows research for what is missing",
        "corpus",
        "- further research about the subject: a search",
        "- idle research with no bearing on the text: a search",
        ("CORPUS_STATEMENT_MISSING RESEARCH",),
    ),
    (
        "profile switches tools off again",
        "corpus",
        "No tool is switched off because the product is",
        "Web tools are switched off when the product is",
        ("CORPUS_STATEMENT_MISSING NO_TOOL_BLOCK",),
    ),
    (
        "profile promises a technical guarantee",
        "corpus",
        "no automated test proves that a model never drew on outside",
        "the tests prove that a model never drew on outside",
        ("CORPUS_STATEMENT_MISSING NO_GUARANTEE",),
    ),
    (
        "profile splits the product in two",
        "corpus",
        "**No preset.**",
        "A narrative report is the product `CORPUS_NARRATIVE`.\n\n**No preset.**",
        ("CORPUS_EXTRA_PRODUCT",),
    ),
    (
        "profile drops the Finding thresholds from the unchanged list",
        "corpus",
        "the Claim and\nFinding thresholds",
        "the Claim\nthresholds",
        ("CORPUS_IDENTICAL_TERM_MISSING Finding thresholds",),
    ),
    (
        "profile claims validation",
        "corpus",
        "No real corpus run has been completed and reviewed",
        "Corpus runs have been completed and reviewed",
        ("CORPUS_STATEMENT_MISSING NOT_VALIDATED",),
    ),
)

# The evidence boundary stays in units of the Core that name the corpus product.
CORPUS_ONLY_TERMS: Final[tuple[tuple[str, re.Pattern[str]], ...]] = (
    (
        "closed corpus",
        re.compile(r"closed[- ](?:evidence[- ])?corpus", re.IGNORECASE),
    ),
    ("authorized corpus", re.compile(r"authorized\s+corpus", re.IGNORECASE)),
    (
        "outside the corpus",
        re.compile(r"outside\s+(?:the|its|that)\s+corpus", re.IGNORECASE),
    ),
    ("supplied material only", re.compile(r"supplied\s+material\s+only")),
)
CORPUS_GATE: Final[re.Pattern[str]] = re.compile(
    r"\bCORPUS\b|\bCorpus\b|\bcorpus\s+(?:run|report)\b|\bCR-\d"
)


def corpus_term_violations(texts: Mapping[str, str]) -> list[str]:
    """No other product inherits the evidence boundary from the Core."""
    return [
        f"UNGATED {name}:{lineno}:{term}"
        for name, text in texts.items()
        for lineno, unit in text_units(text)
        if not CORPUS_GATE.search(unit)
        for term, pattern in CORPUS_ONLY_TERMS
        if pattern.search(unit)
    ]


def corpus_selection_violations(scn: Fixture) -> list[str]:
    """Process section 0: CORPUS is an instruction to stay inside the material."""
    section = flat(scn["section"])
    found = [
        f"CORPUS_SELECTION_STATEMENT_MISSING {name}"
        for name, sentence in (
            ("FOLDER", "A folder of supplied material never selects CORPUS by itself"),
            (
                "MISSING",
                (
                    "to use the collected material and also to research what is "
                    "missing is not a corpus run"
                ),
            ),
            ("FOUR", "These four are the only products"),
        )
        if sentence not in section
    ]
    rows: list[dict[str, str]] = scn["canon_rows"]
    selected = [row for row in rows if row["product"] == "CORPUS"]
    named = [row for row in selected if naive_product(row["instruction"]) == "CORPUS"]
    if not named:
        found.append("CORPUS_NAMED_ROW_MISSING")
    if len(named) == len(selected):
        found.append("CORPUS_IMPLICIT_ROW_MISSING")
    expected = {
        "collected material with research asked for": "ARTICLE",
        "supplied material as an input": "ARTICLE",
        "collected documents as a dossier input": "DOSSIER",
    }
    canon = {row["instruction"]: row["product"] for row in rows}
    for row in scn["fixture_rows"]:
        case = row.get("case")
        if case in expected and canon.get(row["instruction"]) != expected[case]:
            found.append(f"CORPUS_OVERSELECTED {case}")
    found.extend(
        f"CORPUS_CASE_MISSING {case}"
        for case in expected
        if not any(row.get("case") == case for row in scn["fixture_rows"])
    )
    return found


# --- T-87: four products, one vocabulary, no product that restricts tools ----- #

PRODUCT_ORDER: Final[tuple[str, ...]] = ("ARTICLE", "DOSSIER", "LITE", "CORPUS")
PRODUCT_NAMES: Final[tuple[tuple[str, str], ...]] = (
    ("ARTICLE", "Deep Research"),
    ("DOSSIER", "Dossier"),
    ("LITE", "Lite Research"),
    ("CORPUS", "Corpus Report"),
)
PRODUCT_ORIENTATION: Final[str] = (
    "ARTICLE is story-driven, DOSSIER coverage-driven, LITE question-driven and "
    "CORPUS corpus-driven"
)
RETIRED_PRODUCT: Final[re.Pattern[str]] = re.compile(r"\bDATA_DRIVEN\b")
# The evidence of a corpus run is closed and its tools are not: no current document,
# template or agent file may restrict the tools of a run because of its product.
SKILL_TOOL_KEYS: Final[re.Pattern[str]] = re.compile(
    r"^(hooks|allowed-tools|disallowed-tools):", re.MULTILINE
)
TOOL_RESTRICTION: Final[re.Pattern[str]] = re.compile(
    r"closed[- ]corpus guard|tool block|network isolation|TOOL_BLOCK|INSTRUCTION_ONLY"
    r"|\benforcement state\b|corpus\.enforcement|\"enforcement\"",
    re.IGNORECASE,
)


def product_identity_violations(texts: Mapping[str, str]) -> list[str]:
    """Exactly four products, the same in canon, templates and agent."""
    found: list[str] = []
    process = flat(section_between(texts["process"], "### Product type", "\n### "))
    if PRODUCT_ORIENTATION not in process:
        found.append("ORIENTATION_MISSING")
    found.extend(
        f"PRODUCT_UNDEFINED {product}"
        for product, name in PRODUCT_NAMES
        if f"**{product}** " not in process or name not in process
    )
    vocabulary = json.loads(texts["run_state"])["_vocabulary"]
    manifest = json.loads(texts["manifest"])
    if vocabulary["product_type"] != list(PRODUCT_ORDER):
        found.append("PRODUCT_VOCABULARY run_state")
    if manifest["products"] != [*PRODUCT_ORDER, "UNCERTAIN"]:
        found.append("PRODUCT_VOCABULARY manifest")
    if set(manifest["profiles"]) != set(PRODUCT_ORDER) - {"ARTICLE"}:
        found.append("PRODUCT_PROFILES manifest")
    if vocabulary["depth_preset"] != manifest["depth_presets"] or set(
        manifest["depth_presets"]
    ) != set(DEPTH_PRESETS):
        found.append("DEPTH_PRESETS")
    found.extend(
        f"PRODUCT_NOT_INVOCABLE {product}"
        for product in PRODUCT_ORDER
        if f"`{product}`" not in texts["skill"]
        and f"--product {product}" not in texts["skill"]
    )
    found.extend(
        f"RETIRED_PRODUCT_ACTIVE {name}"
        for name in ("process", "claude", "readme", "skill")
        for _lineno, unit in text_units(texts[name])
        if RETIRED_PRODUCT.search(unit) and "retired" not in unit
    )
    frontmatter = section_between(texts["skill"], "---\n", "\n---\n")
    found.extend(
        f"SKILL_RESTRICTS_TOOLS {key}" for key in SKILL_TOOL_KEYS.findall(frontmatter)
    )
    found.extend(
        f"PRODUCT_RESTRICTS_TOOLS {name}"
        for name, text in texts.items()
        if TOOL_RESTRICTION.search(text)
    )
    return found


PRODUCT_IDENTITY_VARIANTS: Final[
    tuple[tuple[str, str, str, str, tuple[str, ...]], ...]
] = (
    (
        "a fifth product enters the run-state vocabulary",
        "run_state",
        '"LITE", "CORPUS"]',
        '"LITE", "CORPUS", "BRIEFING"]',
        ("PRODUCT_VOCABULARY run_state",),
    ),
    (
        "the retired product returns to the agent's vocabulary",
        "manifest",
        '"products": ["ARTICLE", "DOSSIER", "LITE", "CORPUS", "UNCERTAIN"]',
        (
            '"products": ["ARTICLE", "DOSSIER", "LITE", "DATA_DRIVEN", "CORPUS", '
            '"UNCERTAIN"]'
        ),
        ("PRODUCT_VOCABULARY manifest",),
    ),
    (
        "the process offers the retired product as a choice",
        "process",
        "### Product type\n",
        "### Product type\n\nA run may also be DATA_DRIVEN.\n",
        ("RETIRED_PRODUCT_ACTIVE process",),
    ),
    (
        "a depth preset is added",
        "manifest",
        '"depth_presets": ["COMPACT", "COMPREHENSIVE"]',
        '"depth_presets": ["COMPACT", "STANDARD", "COMPREHENSIVE"]',
        ("DEPTH_PRESETS",),
    ),
    (
        "a hook on tool calls returns to the skill",
        "skill",
        "\ndescription:",
        "\nhooks:\n  PreToolUse: []\ndescription:",
        ("SKILL_RESTRICTS_TOOLS hooks",),
    ),
    (
        "the skill lists the only tools a run may use",
        "skill",
        "\ndescription:",
        "\nallowed-tools: Read\ndescription:",
        ("SKILL_RESTRICTS_TOOLS allowed-tools",),
    ),
    (
        "the run-state template records a tool block again",
        "run_state",
        '"amendments": []',
        '"amendments": [], "enforcement": null',
        ("PRODUCT_RESTRICTS_TOOLS run_state",),
    ),
    (
        "the overview describes a corpus run as isolated",
        "readme",
        "not a closed execution environment",
        "with network isolation",
        ("PRODUCT_RESTRICTS_TOOLS readme",),
    ),
)

# --- T-88: the writing and learning rules stand in the canon ------------------ #

WRITING_STATEMENTS: Final[tuple[tuple[str, str, str], ...]] = (
    ("skill03", "LOADED", "The rules a draft must follow are loaded before drafting"),
    ("skill03", "SYNTHESIS", "Load with them the approved synthesis of this run"),
    ("skill03", "FRESH_SESSION", "never from memory of an earlier conversation"),
    ("skill03", "OPENING", "The opening is read under a stricter rule"),
    ("skill03", "SUBSTANCE", "Substance, not taste"),
    (
        "skill03",
        "NOT_A_CHECKPOINT",
        "The pass asks the owner nothing and stops nothing",
    ),
    (
        "skill03",
        "NEVER_REGENERATED",
        "Correcting one section never regenerates the document",
    ),
    ("skill03", "LAYOUT", "None of them becomes another writing or research round"),
    ("skill03", "TRANSLATION", "A translation is compared for meaning"),
    ("skill03", "OWNER_CLASS", "Preference of this owner"),
    ("skill03", "UNIVERSAL_CLASS", "Universal journalistic requirement"),
    ("skill03", "CHECKED", "Every later run reads the register"),
    (
        "skill03",
        "OPTIONAL",
        "The owner decided that this is a technique and not a rule",
    ),
    (
        "skill03",
        "NOT_ENFORCED",
        "neither counts nor corrects against an Optional entry",
    ),
    ("skill02", "ACTOR", "An act of one party is never carried over to its partner"),
    ("skill02", "SIMILARITY", "does not establish coordination"),
    ("guide", "PERSIAN", "## 2. Persian"),
    ("guide", "ENGLISH", "## 3. English"),
    ("guide", "EDITIONS", "## 10. Language Editions"),
)


def writing_canon_violations(texts: Mapping[str, str]) -> list[str]:
    bodies = {key: flat(text) for key, text in texts.items()}
    return [
        f"WRITING_STATEMENT_MISSING {name}"
        for key, name, sentence in WRITING_STATEMENTS
        if sentence not in bodies[key]
    ]


# --- T-84: geospatial enrichment ---------------------------------------------- #

GEO_STATUSES: Final[frozenset[str]] = frozenset(
    {
        "verified geographical fact",
        "reported, not verified",
        "historical",
        "analytical interpretation",
        "uncertain or conflicting",
    }
)
GEO_PRIVATE_KINDS: Final[dict[str, str]] = {
    "residence": "GEO_RESIDENCE",
    "movement": "GEO_MOVEMENT_TRACKING",
    "private premises": "GEO_RESIDENCE",
}


def geo_violations(fx: Fixture) -> list[str]:
    """Skill 01 Stage 5c: conditional use, evidence rules and safeguards."""
    run: dict[str, Any] = fx["run"]
    geo: dict[str, Any] = fx["geospatial"]
    product, depth = run.get("product_type") or "ARTICLE", run.get("depth_preset")
    found: list[str] = []
    items: dict[str, Any] = geo.get("items", {})
    if product == "DOSSIER" and depth == "COMPREHENSIVE":
        owed = geo.get("public_activities_documented")
    elif product == "ARTICLE":
        owed = True
    else:
        owed = False
    if owed and not geo.get("considered"):
        found.append("GEO_NOT_CONSIDERED")
    if geo.get("map_required") or geo.get("chapter_required"):
        found.append("GEO_MANDATORY_OUTPUT")
    if geo.get("required_source"):
        found.append("GEO_SOURCE_REQUIRED")
    for gid, item in items.items():
        if not item.get("relevant"):
            found.append(f"GEO_WITHOUT_RELEVANCE {gid}")
        if product == "CORPUS" and not item.get("in_supplied_corpus"):
            found.append(f"GEO_OUTSIDE_CORPUS {gid}")
        if product == "CORPUS" and item.get("fact_read_from_base_map"):
            found.append(f"GEO_BASE_MAP_AS_EVIDENCE {gid}")
        if product == "LITE" and not item.get("needed_for_material_finding"):
            found.append(f"GEO_NOT_NEEDED {gid}")
        if not item.get("source") or not item.get("source_class"):
            found.append(f"GEO_SOURCE_MISSING {gid}")
        if not item.get("observation_date") or not item.get("accessed"):
            found.append(f"GEO_DATE_MISSING {gid}")
        if not item.get("precision"):
            found.append(f"GEO_PRECISION_MISSING {gid}")
        status = item.get("status")
        if status not in GEO_STATUSES:
            found.append(f"GEO_STATUS {gid}")
        if status == "historical" and (
            not item.get("period") or item.get("worded_as_current")
        ):
            found.append(f"HISTORICAL_AS_CURRENT {gid}")
        if (
            status == "verified geographical fact"
            and item.get("source_class") == "B1"
            and not item.get("supporting_record")
        ):
            found.append(f"PLATFORM_LAYER_AS_AUTHORITY {gid}")
        if item.get("basis") == "proximity" and item.get("relationship_claimed"):
            found.append(f"PROXIMITY_AS_RELATIONSHIP {gid}")
        if item.get("subject_kind") == "private individual":
            found.append(f"GEO_PRIVATE_PERSON {gid}")
        if item.get("location_kind") in GEO_PRIVATE_KINDS:
            found.append(f"{GEO_PRIVATE_KINDS[item['location_kind']]} {gid}")
        if item.get("purpose") == "targeting":
            found.append(f"GEO_TARGETING {gid}")
        if item.get("restricted") and item.get("sent_to_external_service"):
            found.append(f"GEO_RESTRICTED_TRANSMITTED {gid}")
    return found


GEO_STATEMENTS: Final[tuple[tuple[str, str], ...]] = (
    ("CONDITIONAL", "Carrying it out stays conditional on relevance"),
    ("ARTICLE", "Systematically, once during Discovery"),
    ("COMPREHENSIVE", "documented public institutional activities, ask whether"),
    ("LITE", "Only where it is needed to establish a material finding"),
    ("CORPUS", "Only as the supplied corpus carries it"),
    ("CORPUS_TOOLS", "Mapping software and a base map may process and present"),
    ("CORPUS_RETRIEVAL", "No further geographical information about the subject is"),
    ("CORPUS_OVERRIDE", "This row overrides every other instruction of this stage"),
    ("NO_MAP", "No run owes a map"),
    ("NO_SOURCE", "No source is mandatory"),
    ("NO_CONNECTOR", "None is reached through a connector"),
    ("PROXIMITY", "Proximity proves no relationship"),
    ("PRIVATE", "never used to locate a private individual"),
    ("RESIDENCE", "expose a residential address"),
    ("MOVEMENT", "track a person's movements"),
    ("TARGETING", "operational targeting information"),
    ("RESTRICTED", "not sent to an external service"),
)
GEO_TEXT_VARIANTS: Final[tuple[tuple[str, str, str, str, tuple[str, ...]], ...]] = (
    (
        "a map becomes mandatory",
        "skill01",
        "No run owes a map",
        "Every run includes a map",
        ("GEO_STATEMENT_MISSING NO_MAP",),
    ),
    (
        "a geospatial source becomes mandatory",
        "skill01",
        "No source is mandatory",
        "Mahsa Alert is mandatory",
        ("GEO_STATEMENT_MISSING NO_SOURCE", "PROVIDER_DEPENDENCY skill01"),
    ),
    (
        "proximity allowed to prove a relationship",
        "skill01",
        "Proximity proves no relationship",
        "Proximity can prove a relationship",
        ("GEO_STATEMENT_MISSING PROXIMITY",),
    ),
    (
        "the private-person safeguard removed",
        "skill01",
        "never used to locate a private individual",
        "also used to locate an individual",
        ("GEO_STATEMENT_MISSING PRIVATE",),
    ),
    (
        "Skill 02 lets nearness count as a relationship",
        "skill02",
        "Geographic proximity is not a relationship type",
        "Geographic proximity is a relationship type",
        ("GEO_PROXIMITY_RULE_MISSING",),
    ),
)

# --- T-85: process-stage claims ------------------------------------------------ #

HARM_STAGE: Final[str] = "documented harmful use"


def stage_violations(fx: Fixture) -> list[str]:
    """Skill 02 section 8: evidence of one stage does not establish another."""
    process: dict[str, Any] | None = fx.get("process")
    if process is None:
        return ["STAGE_MAP_FORCED"] if fx.get("stage_map_required") else []
    found: list[str] = []
    documented = {
        name for name, stage in process["stages"].items() if stage.get("evidence")
    }
    if any(
        "score" in stage or "level" in stage for stage in process["stages"].values()
    ):
        found.append("STAGE_SCORE_INVENTED")
    if process.get("assumed_order"):
        found.append("SEQUENCE_ASSUMED")
    for sid, statement in fx["statements"].items():
        stage, kind = statement["asserts_stage"], statement["kind"]
        if kind == "finding" and stage not in documented:
            code = "HARM_FROM_USE" if stage == HARM_STAGE else "STAGE_UPGRADED"
            found.append(f"{code} {sid}")
        tracked = str(statement.get("ledger_row") or "").startswith("I-")
        if kind == "inference" and not tracked:
            found.append(f"STAGE_INFERENCE_UNTRACKED {sid}")
        if kind == "withheld" and stage in documented:
            found.append(f"DOCUMENTED_STAGE_WITHHELD {sid}")
    return found


def attribution_violations(fx: Fixture) -> list[str]:
    """Skill 02 section 8: an act belongs to the party the evidence names."""
    found: list[str] = []
    for cid, claim in fx.get("acts", {}).items():
        named, shown = set(claim["attributed_to"]), set(claim["evidence_names"])
        if claim["kind"] == "finding" and not shown:
            found.append(f"ACTOR_ASSUMED {cid}")
        elif claim["kind"] == "finding" and named - shown:
            found.append(f"ACT_CARRIED_OVER {cid}")
        if claim["kind"] == "finding" and not claim.get("period"):
            found.append(f"ACT_UNDATED {cid}")
    for cid, link in fx.get("links", {}).items():
        if link["claimed"] in ("coordination", "technology transfer") and link[
            "basis"
        ] in ("similarity", "commercial relationship"):
            found.append(f"SIMILARITY_AS_COORDINATION {cid}")
        if link["claimed"] == "shared responsibility" and link["basis"] != "record":
            found.append(f"ASSOCIATION_AS_RESPONSIBILITY {cid}")
    return found


def stage_and_actor_violations(fx: Fixture) -> list[str]:
    return [*stage_violations(fx), *attribution_violations(fx)]


STAGE_STATEMENTS: Final[tuple[tuple[str, str], ...]] = (
    ("PRINCIPLE", "Evidence of one stage does not establish another stage"),
    ("CONDITIONAL", "It is not required in an investigation that has no such process"),
    ("CONTRACT", "A signed contract does not prove delivery"),
    ("PAYMENT", "A payment does not establish what was delivered"),
    ("TESTING", "A test does not establish deployment"),
    ("INSTALLATION", "An installation does not prove operational use"),
    (
        "HARM",
        "Operational use does not, by itself, establish a particular harmful application",
    ),
    ("NO_ORDER", "The list is not a universal order"),
    ("NO_REGISTER", "No further register, score or classification is created"),
)
STAGE_TEXT_VARIANTS: Final[tuple[tuple[str, str, str, str, tuple[str, ...]], ...]] = (
    (
        "a contract allowed to prove delivery",
        "skill02",
        "A signed contract does not prove\n   delivery",
        "A signed contract proves delivery",
        ("STAGE_STATEMENT_MISSING CONTRACT",),
    ),
    (
        "the framework made mandatory in every investigation",
        "skill02",
        "It is not required in an\ninvestigation that has no such process",
        "It is required in every investigation",
        ("STAGE_STATEMENT_MISSING CONDITIONAL",),
    ),
    (
        "the stages declared a fixed order",
        "skill02",
        "The list is not a universal order",
        "The list is the universal order",
        ("STAGE_STATEMENT_MISSING NO_ORDER",),
    ),
)

# --- T-86: no dependency, no archive integration, no personal path ------------- #

INDEPENDENCE_FILES: Final[tuple[str, ...]] = (
    "AGENTS.md",
    "README.md",
    "Docs/ijos-process.md",
    "Methodology/research-intake-orchestration-v1.md",
    "Methodology/research-synthesis-article-blueprint-v1.md",
    "Methodology/research-final-writing-editorial-revision-v1.md",
    "Methodology/dossier-profile-v1.md",
    "Methodology/lite-profile-v1.md",
    "Methodology/corpus-profile-v1.md",
    "Knowledge/style-guide-v1.md",
    "Knowledge/owner-editorial-profile-v1.md",
    "Knowledge/editorial-learning-log.md",
    "Templates/README.md",
    "Templates/run-state.json",
    "Agents/ijos-agent/manifest.json",
    "Agents/ijos-agent/skill/SKILL.md",
    "Agents/ijos-agent/README.md",
    "Agents/ijos-agent/SPECIFICATION.md",
)
ARCHIVE_INTEGRATION: Final[re.Pattern[str]] = re.compile(
    r"personal (?:research|document) archive|personal knowledge repositor",
    re.IGNORECASE,
)
PERSONAL_PATH: Final[re.Pattern[str]] = re.compile(
    r"/Users/[A-Za-z]|/home/[a-z]|~/Public"
)
PROVIDER_REQUIREMENT: Final[re.Pattern[str]] = re.compile(
    r"\b(?:is mandatory|is required|must be used|must use|requires|depends on|only through)\b",
    re.IGNORECASE,
)
# The shared methodology names no data platform. A researcher's own reference label is
# configuration and stays in their copy of the Owner Editorial Profile.
PLATFORM_BRAND: Final[re.Pattern[str]] = re.compile(r"\bplatform one\b", re.IGNORECASE)
SHARED_LAYERS: Final[tuple[str, ...]] = (
    "Methodology/",
    "Templates/",
    "Docs/ijos-process.md",
)
PROVIDER_DISCLAIMERS: Final[tuple[str, ...]] = (
    "no source is mandatory",
    "no provider is mandatory",
    "create no dependency",
)


def independence_violations(texts: Mapping[str, str]) -> list[str]:
    """No archive integration, no personal path, and no required data provider."""
    found: list[str] = []
    for name, text in texts.items():
        if name.startswith(SHARED_LAYERS) and PLATFORM_BRAND.search(text):
            found.append(f"PLATFORM_NAMED {name}")
        if ARCHIVE_INTEGRATION.search(text):
            found.append(f"ARCHIVE_INTEGRATION {name}")
        if PERSONAL_PATH.search(text):
            found.append(f"PERSONAL_PATH {name}")
        for _lineno, unit in text_units(text):
            if not PROVIDER_NAMES.search(unit):
                continue
            cleaned = flat(unit).casefold()
            for phrase in PROVIDER_DISCLAIMERS:
                cleaned = cleaned.replace(phrase, " ")
            if PROVIDER_REQUIREMENT.search(cleaned):
                found.append(f"PROVIDER_DEPENDENCY {name}")
                break
    return found


def geo_text_violations(texts: Mapping[str, str]) -> list[str]:
    """Skill 01 Stage 5c and Skill 02 section 8 keep their conditional and safeguards."""
    stage = flat(section_between(texts["skill01"], "### Stage 5c", "### Stage 6"))
    found = [
        f"GEO_STATEMENT_MISSING {name}"
        for name, sentence in GEO_STATEMENTS
        if sentence not in stage
    ]
    if "Geographic proximity is not a relationship type" not in flat(texts["skill02"]):
        found.append("GEO_PROXIMITY_RULE_MISSING")
    found.extend(
        hit
        for hit in independence_violations({"skill01": texts["skill01"]})
        if hit.startswith("PROVIDER_DEPENDENCY")
    )
    return found


def stage_text_violations(texts: Mapping[str, str]) -> list[str]:
    section = flat(
        section_between(texts["skill02"], "### Process-stage claims", "\n## 9. ")
    )
    return [
        f"STAGE_STATEMENT_MISSING {name}"
        for name, sentence in STAGE_STATEMENTS
        if sentence not in section
    ]


INDEPENDENCE_VARIANTS: Final[tuple[tuple[str, str, str, str, tuple[str, ...]], ...]] = (
    (
        "the personal archive becomes a discovery source",
        "Methodology/research-intake-orchestration-v1.md",
        "### Stage 3 — Input Analysis",
        "Search the personal document archive first.\n\n### Stage 3 — Input Analysis",
        ("ARCHIVE_INTEGRATION Methodology/research-intake-orchestration-v1.md",),
    ),
    (
        "a personal path enters the process document",
        "Docs/ijos-process.md",
        "## 5. Project workspace conventions",
        (
            "Projects live under /Users/someone/Investigations.\n\n"
            "## 5. Project workspace conventions"
        ),
        ("PERSONAL_PATH Docs/ijos-process.md",),
    ),
    (
        "one researcher's platform label becomes a requirement",
        "Knowledge/owner-editorial-profile-v1.md",
        "## Guardrails",
        "Platform One is required in every investigation.\n\n## Guardrails",
        ("PROVIDER_DEPENDENCY Knowledge/owner-editorial-profile-v1.md",),
    ),
    (
        "a platform's name enters the shared methodology",
        "Methodology/research-final-writing-editorial-revision-v1.md",
        "### Optional convention: a consolidated evidence layer at `[1]`",
        "### Optional convention: `[1] Platform One`",
        ("PLATFORM_NAMED Methodology/research-final-writing-editorial-revision-v1.md",),
    ),
)


def statement_removals_missed(
    texts: Mapping[str, str],
    key: str,
    statements: Sequence[tuple[str, str]],
    rule: Callable[[Mapping[str, str]], list[str]],
    code: str,
) -> list[str]:
    """Each required statement, taken out of the canon text, is reported missing."""
    missed: list[str] = []
    for name, sentence in statements:
        pattern = r"\s+".join(re.escape(word) for word in sentence.split())
        mutated, count = re.subn(pattern, "[removed]", texts[key])
        if not count:
            missed.append(f"{name}: statement not found in {key}")
        elif f"{code} {name}" not in rule({**texts, key: mutated}):
            missed.append(f"{name}: removal from {key} not detected")
    return missed


def product_invariant(
    fixture: Fixture, test_id: str, rule: Rule, wrong: list[str]
) -> None:
    """A writing rule gives one verdict whatever the product type of the run."""
    for variant in fixture["variants"]:
        if variant["test"] != test_id:
            continue
        for flavour in ALL_PRODUCT_FLAVOURS:
            patches = [
                *fixture.get("bases", {}).get(variant.get("base", ""), []),
                *variant["patch"],
                {"op": "set", "path": ["run", "product_type"], "value": flavour},
            ]
            got = sorted(set(rule(prepare(fixture, patches))))
            if got != sorted(variant["expect"]):
                wrong.append(f"{variant['name']} under {flavour or 'unset'}: {got}")


def check_v6(r: Results) -> None:
    """T-76 to T-88: IJOS 0.6.0."""
    guide = (REPO / STYLE_GUIDE).read_text(encoding="utf-8")
    profile = (REPO / OWNER_PROFILE).read_text(encoding="utf-8")
    log = (REPO / LEARNING_LOG).read_text(encoding="utf-8")
    skill01 = (REPO / TEXT_GATE_FILES[0]).read_text(encoding="utf-8")
    skill02 = (REPO / TEXT_GATE_FILES[1]).read_text(encoding="utf-8")

    # T-76, T-77: the editorial pass and the evidence-delta check, in every product.
    # The profile of the synthetic run stands in the fixture: the shipped one is empty.
    writing = load("writing-run.json")
    writing["known_rules"] = [*catalogue_ids(guide), *writing["profile_rules"]]
    for test_id, title, rule in (
        (
            "T-76",
            "The editorial rules are loaded before drafting and the pass shows the text",
            editorial_pass_violations,
        ),
        (
            "T-77",
            "Editing never changes the evidence, in any product",
            delta_violations,
        ),
    ):
        held, detail = fixture_variants_hold(writing, test_id, rule)
        wrong = [] if held else [detail]
        product_invariant(writing, test_id, rule, wrong)
        r.record(test_id, title, not wrong, "; ".join(wrong) if wrong else detail)

    # T-78: approved text.
    approved = load("approved-text.json")
    held, detail = fixture_variants_hold(approved, "T-78", approved_text_violations)
    wrong = [] if held else [detail]
    product_invariant(approved, "T-78", approved_text_violations, wrong)
    r.record(
        "T-78",
        "An owner-approved text changes only where the owner asked",
        not wrong,
        "; ".join(wrong) if wrong else detail,
    )

    # T-79: the learning route, on a synthetic set and on the shipped files.
    held, detail = fixture_variants_hold(
        load("editorial-learning.json"), "T-79", learning_violations
    )
    texts = {"log": log, "guide": guide, "profile": profile}
    wrong = [] if held else [detail]
    wrong.extend(f"canon {hit}" for hit in register_violations(texts))
    wrong.extend(f"sample {hit}" for hit in register_violations(REGISTER_SAMPLE))
    grown, growth = register_growth_violations(REGISTER_SAMPLE)
    wrong.extend(growth)
    if not grown:
        wrong.append("the growth of a register is not exercised")
    wrong.extend(
        text_variants_hold(REGISTER_SAMPLE, REGISTER_VARIANTS, register_violations)
    )
    wrong.extend(f"canon {hit}" for hit in optional_technique_violations(texts))
    wrong.extend(
        f"sample {hit}" for hit in optional_technique_violations(OPTIONAL_SAMPLE)
    )
    wrong.extend(
        text_variants_hold(
            OPTIONAL_SAMPLE, OPTIONAL_VARIANTS, optional_technique_violations
        )
    )
    if register_violations({**texts, "log": "# Editorial Learning Log\n"}) != [
        "REGISTER_MISSING"
    ]:
        wrong.append("a log without a correction register is not detected")
    r.record(
        "T-79",
        "An owner correction becomes a rule only by class, evidence and confirmation",
        not wrong,
        "; ".join(wrong)
        if wrong
        else f"{detail}; {grown} sample entries, shipped register empty and valid",
    )

    # T-80: the synthetic before-and-after examples.
    examples = load("editorial-examples.json")
    scenario: Fixture = {**examples, "guide": guide}
    held, detail = fixture_variants_hold(scenario, "T-80", example_violations)
    r.record(
        "T-80",
        "Every catalogued defect has a synthetic example whose signal behaves",
        held,
        detail,
    )

    # T-81, T-82: the corpus product.
    corpus = load("corpus.json")
    corpus_rules: tuple[tuple[str, str, Rule], ...] = (
        (
            "T-81",
            "A corpus run takes no evidence from outside its corpus, with any tool",
            corpus_violations,
        ),
        (
            "T-82",
            "A corpus report states what the material shows and what it does not",
            corpus_report_violations,
        ),
    )
    for test_id, title, rule in corpus_rules:
        held, detail = fixture_variants_hold(corpus, test_id, rule)
        r.record(test_id, title, held, detail)

    # T-83: gating, the profile's own limits and selection.
    wrong = []
    rules = {test_id: rule for test_id, _title, rule in corpus_rules}
    for variant in corpus["variants"]:
        if not variant["expect"]:
            continue
        for flavour in ("", "ARTICLE", "DOSSIER", "LITE"):
            patches = [
                *corpus.get("bases", {}).get(variant.get("base", ""), []),
                *variant["patch"],
                {"op": "set", "path": ["run", "product_type"], "value": flavour},
            ]
            if fired := rules[variant["test"]](prepare(corpus, patches)):
                wrong.append(f"{variant['name']} fired without CORPUS: {fired}")
    for name in ("article-run.json", "dossier.json", "lite-run.json"):
        if present := [key for key in CORPUS_RECORD_KEYS if key in load(name)]:
            wrong.append(f"{name} carries corpus records: {present}")
    process = (REPO / "Docs/ijos-process.md").read_text(encoding="utf-8")
    skill03 = (REPO / TEXT_GATE_FILES[2]).read_text(encoding="utf-8")
    profile_text = {"corpus": (REPO / CORPUS_PROFILE).read_text(encoding="utf-8")}
    wrong.extend(f"canon {hit}" for hit in corpus_profile_violations(profile_text))
    wrong.extend(
        text_variants_hold(
            profile_text, CORPUS_PROFILE_VARIANTS, corpus_profile_violations
        )
    )
    wrong.extend(
        statement_removals_missed(
            profile_text,
            "corpus",
            CORPUS_STATEMENTS,
            corpus_profile_violations,
            "CORPUS_STATEMENT_MISSING",
        )
    )
    core = {
        "skill01": skill01,
        "skill02": skill02,
        "skill03": skill03,
        "process": process,
    }
    wrong.extend(f"canon {hit}" for hit in corpus_term_violations(core))
    probe = {"skill01": "Every run works inside its authorized corpus only."}
    if not corpus_term_violations(probe):
        wrong.append("an ungated evidence boundary is not detected")
    selection = load("product-selection.json")
    section = section_between(process, "### Product type", "\n### ")
    selection_scenario: Fixture = {
        "section": flat(section),
        "canon_rows": example_rows(section),
        "fixture_rows": selection["rows"],
        "variants": selection["variants"],
    }
    held, detail = fixture_variants_hold(
        selection_scenario, "T-83", corpus_selection_violations
    )
    if not held:
        wrong.append(detail)
    r.record(
        "T-83",
        "The evidence boundary binds CORPUS alone, which is selected by intent",
        not wrong,
        "; ".join(wrong)
        if wrong
        else f"{len(CORPUS_PROFILE_VARIANTS)} profile variants; {detail}",
    )

    # T-84: geospatial enrichment.
    geo = load("geospatial.json")
    held, detail = fixture_variants_hold(geo, "T-84", geo_violations)
    geo_texts = {"skill01": skill01, "skill02": skill02}
    wrong = [] if held else [detail]
    wrong.extend(f"canon {hit}" for hit in geo_text_violations(geo_texts))
    wrong.extend(text_variants_hold(geo_texts, GEO_TEXT_VARIANTS, geo_text_violations))
    wrong.extend(
        statement_removals_missed(
            geo_texts,
            "skill01",
            GEO_STATEMENTS,
            geo_text_violations,
            "GEO_STATEMENT_MISSING",
        )
    )
    r.record(
        "T-84",
        "Geospatial enrichment is conditional, dated and never locates a private person",
        not wrong,
        "; ".join(wrong) if wrong else detail,
    )

    # T-85: process-stage claims.
    held, detail = fixture_variants_hold(
        load("process-stages.json"), "T-85", stage_and_actor_violations
    )
    stage_texts = {"skill02": skill02}
    wrong = [] if held else [detail]
    wrong.extend(f"canon {hit}" for hit in stage_text_violations(stage_texts))
    wrong.extend(
        text_variants_hold(stage_texts, STAGE_TEXT_VARIANTS, stage_text_violations)
    )
    wrong.extend(
        statement_removals_missed(
            stage_texts,
            "skill02",
            STAGE_STATEMENTS,
            stage_text_violations,
            "STAGE_STATEMENT_MISSING",
        )
    )
    r.record(
        "T-85",
        "One stage never establishes another, and an act belongs to the party shown",
        not wrong,
        "; ".join(wrong) if wrong else detail,
    )

    # T-86: independence of the canon.
    canon = {
        name: (REPO / name).read_text(encoding="utf-8")
        for name in INDEPENDENCE_FILES
        if (REPO / name).is_file()
    }
    wrong = [f"missing {name}" for name in INDEPENDENCE_FILES if name not in canon]
    wrong.extend(f"canon {hit}" for hit in independence_violations(canon))
    wrong.extend(
        text_variants_hold(canon, INDEPENDENCE_VARIANTS, independence_violations)
    )
    r.record(
        "T-86",
        "No required data provider, no archive integration and no personal path",
        not wrong,
        "; ".join(wrong) if wrong else f"{len(canon)} files clean",
    )

    # T-87: four products, the same everywhere, and none that restricts tools.
    identity = {
        "process": process,
        "claude": canon["AGENTS.md"],
        "readme": canon["README.md"],
        "run_state": canon["Templates/run-state.json"],
        "manifest": canon["Agents/ijos-agent/manifest.json"],
        "skill": canon["Agents/ijos-agent/skill/SKILL.md"],
        "specification": canon["Agents/ijos-agent/SPECIFICATION.md"],
        "agent_readme": canon["Agents/ijos-agent/README.md"],
        "corpus": profile_text["corpus"],
    }
    wrong = [f"canon {hit}" for hit in product_identity_violations(identity)]
    wrong.extend(
        text_variants_hold(
            identity, PRODUCT_IDENTITY_VARIANTS, product_identity_violations
        )
    )
    r.record(
        "T-87",
        "Exactly four products, one vocabulary, and none restricts the session's tools",
        not wrong,
        "; ".join(wrong)
        if wrong
        else f"{len(PRODUCT_IDENTITY_VARIANTS)} variants detected",
    )

    # T-88: the writing, learning and attribution rules stand in the canon.
    writing_texts = {"skill02": skill02, "skill03": skill03, "guide": guide}
    wrong = [f"canon {hit}" for hit in writing_canon_violations(writing_texts)]
    for key in writing_texts:
        wrong.extend(
            statement_removals_missed(
                writing_texts,
                key,
                [
                    (name, text)
                    for owner, name, text in WRITING_STATEMENTS
                    if owner == key
                ],
                writing_canon_violations,
                "WRITING_STATEMENT_MISSING",
            )
        )
    r.record(
        "T-88",
        "The writing, learning and attribution rules stand in the canon",
        not wrong,
        "; ".join(wrong) if wrong else f"{len(WRITING_STATEMENTS)} statements held",
    )


RESEARCHER_FILES: Final[dict[str, str]] = {
    "profile": "owner-editorial-profile-v1.md",
    "log": "editorial-learning-log.md",
}


def check_configuration(directory: Path) -> int:
    """Check a researcher's own profile and learning log against the shared guide."""
    print("IJOS researcher configuration\n")
    texts = {"guide": (REPO / "Knowledge" / "style-guide-v1.md").read_text("utf-8")}
    for key, name in RESEARCHER_FILES.items():
        path = directory / name
        if not path.is_file():
            print(f"  note: no {name} in this folder; the shipped default is used")
            path = REPO / "Knowledge" / name
        texts[key] = path.read_text("utf-8")
    found = [*register_violations(texts), *optional_technique_violations(texts)]
    for hit in found:
        print(f"  FAIL  {hit}")
    entries, rules = len(register_rows(texts["log"])), len(profile_ids(texts["profile"]))
    print(f"{entries} corrections, {rules} preferences: {len(found)} violations")
    return 1 if found else 0


def main(arguments: Sequence[str]) -> int:
    if arguments:
        if len(arguments) != 2 or arguments[0] != "--config":
            print("usage: check.py [--config DIR]", file=sys.stderr)
            return 64
        directory = Path(arguments[1]).expanduser()
        if not directory.is_dir():
            print(f"no such folder: {directory}", file=sys.stderr)
            return 64
        return check_configuration(directory)
    print("IJOS conformance checks\n")
    results = Results()
    check_evidence(results)
    check_social(results)
    check_decisions(results)
    check_run_state(results)
    check_engines(results)
    check_references(results)
    check_final_qa(results)
    check_significance(results)
    check_templates(results)
    check_project_neutrality(results)
    check_terminology(results)
    check_v5(results)
    check_lite(results)
    check_v6(results)
    return results.report()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

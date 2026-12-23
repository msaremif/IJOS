# Dossier Product Profile

**File:** `Methodology/dossier-profile-v1.md`
**Version:** v1
**Status:** PROPOSED, NOT VALIDATED (IJOS V5, repository 0.5.0; DS-1).
**Product scope:** DOSSIER only. An ARTICLE, LITE or CORPUS run never applies
this file.
**Canonical process:** `Docs/ijos-process.md` defines the pipeline, the three human
checkpoints, auto-continuation and the product type (section 0).

> **Provenance note (non-normative).** Written from the approved IJOS V5 product
> architecture and the owner's decisions on it (repository 0.5.0). It applies the
> unchanged Core to a coverage-led product and adds no evidence rule.

---

## DS-1 Scope and index

**Applies to DOSSIER runs only.** The product type is selected under
`Docs/ijos-process.md` section 0 (intent, not regex). With the product type unset,
ARTICLE, LITE or CORPUS, nothing in this file applies.

**What this profile is.** The IJOS Core (Skills 01-03, `Docs/ijos-process.md`,
`AGENTS.md`) applied to a coverage-led product about a defined subject, entity or
network. It governs scope, structure, presentation and editions only. It states no
evidence, provenance, attribution, Confidence, Finding, Significance, lineage or
citation rule, and it never relaxes a Core rule. Where a Core rule is needed, this
file points to it.

**Checkpoints.** Exactly three checkpoints apply, as defined in
`Docs/ijos-process.md` section 3. This profile defines no checkpoint and no stop; it
defines dossier payloads for Checkpoints 1, 2 and 3 only (DS-11). Owner-assisted
recovery (process section 4b) is not a checkpoint. Auto-continuation is unchanged.

**Function, not fixed chapters.** There is no fixed dossier chapter list. Which
components a dossier carries follows from function, the applicable domains, the
depth preset, the approved Priority Lenses, the significance of the matters found
and owner decisions (DS-5).

**Benchmarks.** Benchmark dossiers remain human comparison references only. They
never become templates, automated fixtures or shared test data, and no real-case
personal data, fact, chapter structure, conclusion or identifier enters a shared
fixture. No benchmark's chapter order is a template.

**Validation status.** PROPOSED, NOT VALIDATED. The conditions for validation are
those stated in `AGENTS.md`, "Current state"; this profile does not restate them.

**Index.** Pointers only; no rule is restated here.

| Core location | What this profile adds or scopes in a dossier | DS |
| --- | --- | --- |
| Process §0, Product type | DOSSIER applies this file | DS-1 |
| Process §3, Product-specific payload | Dossier payloads for CP1, CP2 and CP3 | DS-11 |
| Process §3b | Product parameters, coverage contract, preset, lenses, cut-off, edition plan and restricted inclusions as Owner Decision Register entries | DS-2, DS-3, DS-9 |
| Process §4c and `Templates/run-state.json` | `product_type`, `depth_preset`, `research_cutoff`, `output_targets[]`, `editions[]`, `lineage` | DS-2, DS-12 |
| Process §6 | Deliverable set; edition, re-cut and refresh paths | DS-3, DS-9, DS-11 |
| Process §7 | Domain coverage, cut-off and edition assignment survive the pipeline | DS-4, DS-9 |
| Skill 01 Stages 1, 2, 4, 5, 8, 9c, 10 | The coverage contract is built and applied | DS-2 |
| Skill 01 Stages 6-7 | The coverage contract is approved at CP1 | DS-2, DS-11 |
| Skill 02 §6 | Subject definition, domains, lenses and cut-off as frame elements | DS-2, DS-3 |
| Skill 02 §§3, 7, 16, 19 (dossier clauses) | Material, Level 1 floor, Central, loopback trigger | DS-4 |
| Skill 02 §§11, 15 | Key Judgments tracked as `I-` rows | DS-6 |
| Skill 02 §§20, 21 | Assessment and coverage selection; chapter-order alternatives | DS-5 |
| Skill 02 §22 | CP2 payload | DS-11 |
| Skill 02 §23 | Dossier Blueprint | DS-5 |
| Skill 02 §24 | Domain coverage block; `I-` rows; Editions field | DS-4, DS-6, DS-9 |
| Skill 02 §27 | Effort floor and ceiling per domain | DS-3, DS-4 |
| Skill 03 §5 | Drafting from the Dossier Blueprint; structured blocks stay structured | DS-5, DS-10 |
| Skill 03 §§10A, 23 (Narrative dimension) | Narrative chapters only | DS-10 |
| Skill 03 §§12, 13, 15 | Navigability; multi-block summary layer | DS-6, DS-10 |
| Skill 03 §16 | Depth preset in place of the word target | DS-3, DS-10 |
| Skill 03 §19 | Structured blocks exempt from the inventory-prose and uniformity signals | DS-10 |
| Skill 03 §20 | Title block | DS-5 |
| Skill 03 §21 | Domain coverage reconciliation | DS-4 |
| Skill 03 §25 | Resolution problems return as an Editorial Research Gap | DS-4 |
| Skill 03 §26 | CP3 payload | DS-11 |
| Skill 03 §27b | Structure and Handling rows in a dossier | DS-9, DS-11 |
| `AGENTS.md`, Restricted data rules 2, 4, 6, 7 | Handling defaults, by pointer | DS-7, DS-9 |

---

## DS-2 Coverage contract

The coverage contract is the dossier's scope, built in Discovery and approved at
Checkpoint 1 as **one record**. It holds:

1. **Subject and subject type.**
2. **Entity boundary:** the entities in and out, each with a reason.
3. **Temporal and geographic scope.**
4. **Declared domains** `DOM1`, `DOM2` ... (DS-4): for each, a short label, the
   proposed Applicability, a provisional Resolution where the corpus already supports
   one (otherwise blank), and the source classes it will be searched in.
5. **Priority Lenses** (DS-3), each naming the `DOM` identifiers it touches.
6. **Depth preset** (DS-3).
7. **Planned research cut-off.**
8. **Identity requirements**, each with its evidentiary path (DS-7).
9. **Edition and handling plan** as plain-text tokens, with the processing
   environment (DS-9).
10. **Client and audience.**
11. **Output targets** (`MARKDOWN`, `DOCX`, `PDF`), for information.
12. **Investigator-provided items** (Skill 01 Stage 3b).

Domains are derived from the subject definition. There is no canonical domain list.
A function or component (chronology, What We Do Not Know, What to Watch, visual
evidence) is never declared as a domain.

**How Discovery applies it.**

- Stage 1 records the product parameters: product type, depth preset, output
  targets, client and audience, research cut-off (required in a dossier),
  sensitivity and edition plan.
- Stage 2: a prior dossier edition, profile or annex is class C input
  (propositions to test). The records it cites are classified by what they are
  (Stage 3b). Its domain coverage enters only as a baseline to re-confirm, never as
  evidence.
- Stages 4 and 5: the Evidence Budget and Gap Detection run per domain.
- Stage 8: priorities are ordered by lens; every applicable domain still receives
  research effort at the preset's floor (DS-4 rule 5). Each workstream declares the
  domains it serves.
- Stage 9c: workstream outcomes roll up into provisional domain Resolution.
- Stage 10: the manifest records "Product parameters".
- Restricted values never enter prompts, queries or recovery packages (`AGENTS.md`,
  Restricted data rule 6).

**Approval at Checkpoint 1.** The whole contract is presented for approval, even when
every item was inferred confidently. Only items that fail the Skill 01 Stage 6-7 gate,
or remain genuinely unresolved, are put as questions. Handling levels are confirmed as plain-text tokens. Approval is
one Owner Decision Register entry. Any later change is a superseding decision
(process §3b); a change to the subject definition, a domain, a lens or the cut-off
re-versions the frame (Skill 02 §6).

**Research cut-off.**

- CP1 approves the planned cut-off as the latest admissible information date.
- When research closes, the actual cut-off (on or before the planned date) is
  recorded in run state and stated in the CP2 payload. Recording it executes the
  approved decision, supersedes nothing and does not re-version the frame.
- A cut-off later than the planned date, or any change after CP2, is a superseding
  decision and re-versions the frame.
- Material dated after the cut-off in force that surfaces later, for example in a
  loopback, is set aside and listed in the CP3 payload. Admitting it is a
  superseding decision taken there, never a new stop.
- The cut-off governs information dates, never access dates.

---

## DS-3 Depth presets and lenses

**Two presets.** `COMPACT` and `COMPREHENSIVE` are the only canonical depth presets.
They are two settings of one parameter set, chosen at project start (Skill 01
Stage 1, "expected depth") and recorded as an owner decision; a depth word in the
instruction only pre-fills the preset for confirmation at CP1. A deviation for a
single component is recorded as an owner decision at CP2. There is no third preset,
no numerical depth score, no per-domain depth scale and no canonical page or word
budget. A size target may be set per project; an irreducible overrun is surfaced at
CP3.

- **COMPACT** is a lookup-oriented dossier architecture with lighter treatment where
  appropriate. It is an architectural preset, not a page count and not a shortened
  COMPREHENSIVE dossier.
- **COMPREHENSIVE** supports deep reconstruction and argued analysis.

| Parameter | COMPACT | COMPREHENSIVE |
| --- | --- | --- |
| Purpose | Fast consumption, modular lookup | Deep coverage, reconstruction, extended analysis |
| Treatment of an applicable domain | Lookup-grade: facts, status, basis, as-of date | Chapter-grade (narrative, chronology, conflicting evidence, assessment) where the domain carries a high-significance matter or a lens; lookup-grade otherwise |
| Overall assessment and Key Judgments | The bottom line states the central assessment as at least one `I-` row, unless the owner waives it at CP2; a separate Key Judgments block when more is stated | Required |
| Chapter openers and chapter assessments | Optional | Chapter assessments required for chapters that carry an `I-` row; openers optional |
| Final assessment | Optional | Required |
| Length | Governed by the preset and any project size target; no canonical budget; an irreducible overrun is surfaced at CP3 | Same |
| Effort ceiling per domain (Skill 02 §27) | Lower | Higher; lenses deepen further |
| Geospatial enrichment (Skill 01 Stage 5c) | Considered selectively | Considered systematically for the subject's documented public institutional activities; carried out only where it is relevant |

**Identical in both, without exception:** every Core rule (evidence standards,
provenance, attribution, the Confidence vocabulary, the Finding threshold, the
Significance model, Disposition, source lineage, the citation standard, restricted
data); domain completeness (every applicable domain resolved and accounted for); the
summary-layer functions (bottom line, Key Findings, What We Do Not Know); the Scope
and limits statement; the cut-off; the edition rules; the three checkpoints.
Swapping the preset changes only which components are expected, never an evidence
verdict.

**Priority Lenses.**

- Optional. Declared in the CP1 coverage contract, or later by a superseding
  decision, as numbered research questions marked "(lens)" in the Working Story
  Frame (Skill 02 §6). No new token.
- A lens orders research priority and deepens the treatment of the domains it
  touches.
- A lens **never deletes baseline coverage**: it never removes an applicable domain
  and never changes a domain's Applicability or Resolution.
- A lens **never confers Significance or PROMINENT** by itself. Once declared, a lens
  is a question of this investigation and may serve as a Significance anchor; a
  matter's Significance is still assessed under Skill 02 §16, and its Disposition
  under §24.
- A lens is tested in both directions: the symmetry rule (Skill 02 §16) and Critical
  Opposition (§18) apply to it. A lens that embeds a proposition is split: the
  proposition becomes a hypothesis (`H`) to test, and the lens stays a question.

**Editions of different depth.** A COMPACT dossier cut from a COMPREHENSIVE Machine
Final is a **re-cut**: a new run entering at Synthesis with its own CP2 and CP3,
because a re-planned Blueprint is an architecture decision. It is never an Owner
Final edit. Deriving a DISTRIBUTABLE edition from a RESTRICTED one is the **edition**
path (DS-9); it needs no checkpoint.

---

## DS-4 Domain coverage

**Name and place.** Domain coverage is a dossier-only block inside the existing
Synthesis Ledger (Skill 02 §24). There is no second ledger and no new register. The
Ledger records coverage at two grains:

| Grain | Unit | Question it answers | Vocabulary |
| --- | --- | --- | --- |
| Matter (Core) | Finding, Claim, conflict, Unknown, objection, Inference | How much does this matter bear on the investigation, how strongly can it be stated, and where is it carried? | Significance, Confidence, evidentiary status, Disposition (unchanged) |
| Domain (dossier) | A declared area of the subject | Is this area part of the dossier, and is it resolved? | Applicability, Resolution |

The block is always called **Domain coverage**. None of its values reuses `COVERED`,
`EXCLUDED` or `DEFERRED`, and no token crosses between the two grains.

**Fields.** One row per domain declared in the coverage contract approved at CP1.
Domain numbers are run-stable: never renumbered when the frame is re-versioned, and
never reused.

| Field | Written by | Content |
| --- | --- | --- |
| Domain | Skill 01 / 02 | `DOM<n>` and a short label |
| Applicability | Skill 01 (proposed), CP1 (approved) | `APPLICABLE` · `NOT APPLICABLE` · `OUT OF SCOPE` · `RULED OUT` |
| Resolution | Skill 01 (provisional), Skill 02 | For applicable domains: `ADDRESSED` · `PARTIAL` · `OPEN` · `POSTPONED`. Blank until a declared source class has been searched; blank is valid only before CP2 |
| Reason | Skill 02 | Required for every value except `APPLICABLE` and `ADDRESSED` |
| Decision | Skill 02 | Owner Decision Register ID; required for `OUT OF SCOPE`, `RULED OUT`, `POSTPONED` and any Applicability change after CP1 |
| Basis | Skill 02 | Dated references to the Ledger rows (`F-`, `C-`, `X-`, `U-`, `I-`), workstreams (`WS-`) or structured blocks (profiles, record tables) that resolve it |
| As of | Skill 02 | Blank means the research cut-off; filled only where it differs (for example a designation-screen date) |
| Planned location | Skill 02 | Dossier Blueprint components |
| Final resolution, Draft location, Writing change | Skill 03 | Reconciliation as for Ledger rows, except that Skill 03 copies the resolution and never changes it (rule 10); only location changes are Writing changes |

**Applicability values.**

| Value | Meaning |
| --- | --- |
| `APPLICABLE` | The domain is part of the dossier |
| `NOT APPLICABLE` | The domain cannot exist for this subject type, decided from the subject definition alone, without research. A domain whose absence can be known only by searching is `APPLICABLE`; if nothing is found it is `ADDRESSED` with a dated, bounded negative |
| `OUT OF SCOPE` | The owner excluded the domain from this dossier |
| `RULED OUT` | The domain exists and could in principle be commissioned, but a handling, legal, ethical or safety rule, or an owner decision, bars it. A domain that is resolved but carried only in restricted components is a placement, not a ruling out: the distributable edition's Scope and limits statement marks it as withheld |

**Resolution values.**

| Value | Meaning |
| --- | --- |
| `ADDRESSED` | Every declared source class searched, each with a dated answer or a bounded negative |
| `PARTIAL` | Some declared source classes searched |
| `OPEN` | Searched but unresolved: a conflict or an access failure |
| `POSTPONED` | Not pursued in this run, by owner decision |

**Rules.**

1. Every declared domain has exactly one Applicability and, if applicable, exactly
   one Resolution from CP2 on (blank before then means not yet searched). A domain
   declared at CP1 never disappears: removing it requires a superseding owner
   decision, which re-versions the frame.
2. **A dated, bounded negative is `ADDRESSED`** ("searched these sources, as of this
   date, found nothing"). From CP2 on, every `ADDRESSED`, `PARTIAL` and `OPEN` domain
   carries a dated basis, so "not searched" is invalid unless the domain is
   `POSTPONED` by decision. This lets a machine tell "not researched" from "nothing
   found". Neither result proves absence.
3. `OPEN` and `PARTIAL` domains appear in What We Do Not Know when they are material
   to the dossier assessment (Skill 02 §3), and otherwise in the Scope and limits
   statement. `POSTPONED`, `OUT OF SCOPE` and `RULED OUT` domains, and domains
   withheld from a distributable edition, appear in the Scope and limits statement.
   No domain leaves both.
4. Domains that are `NOT APPLICABLE`, `OUT OF SCOPE` or `RULED OUT` carry no location.
5. **Coverage is accounting, not extraction.** It never licenses exhaustive claim
   extraction: Skill 02 §§3, 27 and 28 still govern effort. The floor is a resolution
   with a dated basis for every applicable domain, so the §27 "None" row never
   starves a baseline domain. The depth preset sets the ceiling.
6. **An open domain does not trigger broad research.** It starts a loopback only
   through an existing narrow Skill 02 §19 trigger, and only when the dossier
   assessment depends on it.
7. **Coverage and Significance never derive from each other.** A coverage domain is
   never a Significance anchor. In a dossier, anchors are the frame's numbered
   questions (lenses included) and hypotheses, or another tracked matter (Skill 02
   §16, unchanged). Coverage pressure never raises a matter's Significance, and a
   matter's Significance never removes a domain. A Central matter can sit in a
   `PARTIAL` domain; an `ADDRESSED` domain can hold only Contextual material.
8. **Priority Lenses never change a domain's Applicability or Resolution.**
9. Only the owner narrows scope (`OUT OF SCOPE`, `RULED OUT`, `POSTPONED`), by
   decision at CP1, CP2 or CP3. The orchestrator never narrows scope silently; an
   unsatisfied workstream leaves its domains `OPEN` or `PARTIAL`.
10. Skill 03 never edits a domain's resolution. A resolution problem returns to
    Skill 02 as an Editorial Research Gap (Skill 03 §25).

**Relationship to evidence and the Blueprint.**

- Domain rows **reference** evidence; they never hold it. The Basis column points to
  Ledger rows or to structured blocks whose rows carry their own Basis (identity
  profiles, record tables).
- The Dossier Blueprint plans where each applicable domain is carried (Planned
  location); Skill 03 records where it actually is (Draft location) and any change.
  Skill 03 reconciles the Domain coverage block after the Ledger rows (Skill 03 §21).
- Material needed to give an applicable domain its dated resolution at the preset's
  floor passes the Skill 02 §7 Level 1 gate, and a valid Finding in a domain's
  resolution basis is carried (normally `COVERED`, lookup-grade) even when Contextual
  (Skill 02 §16 dossier clause). Neither raises its Significance (rule 7).
- Chapters are planned by function and significance, not one per domain: several
  domains may share a chapter, and a large domain may span several.

**Machine and human boundary.**

| The machine verifies | The human decides |
| --- | --- |
| Every declared domain present; vocabulary valid; one value per field | Whether a domain is really applicable to this subject |
| Reasons present where required; decisions present for `OUT OF SCOPE`, `RULED OUT` and `POSTPONED`; a dated basis from CP2 on | Whether a reason persuades |
| Basis and locations present and resolvable | Whether treatment is adequate for the depth preset |
| Every `OPEN` or `PARTIAL` domain appears in What We Do Not Know or in the Scope and limits statement | Whether an open domain is material enough for What We Do Not Know, and whether it is stated usefully |
| No domain removed without a decision; adding or removing a lens changes no domain verdict | Whether a lens was well chosen |
| Domains are not anchors; tokens do not cross between the two grains | Whether the dossier is balanced rather than checklist-driven |

---

## DS-5 Dossier Blueprint

**Principle.** A dossier is built **by function, not by a fixed chapter list**. The
Dossier Blueprint is the dossier variant inside Skill 02 §23. It lists components;
each component has a function and a status per depth preset. Chapter count, order and
titles follow the subject, its applicable domains, the significance of what was found
and the declared lenses.

**Components.** R = required · C = conditional (condition stated) · O = optional

| Component | Function | COMPACT | COMPREHENSIVE |
| --- | --- | --- | --- |
| Title block | Subject designation, product label, depth preset, research cut-off, edition, handling, version | R | R |
| Bottom line / executive summary | What the reader must know first | R (short; states the central assessment unless the owner waives it at CP2) | R (strategic assessment) |
| Key Findings | The documented Findings carried `PROMINENT` (Skill 02 §24), each with its evidentiary status | R (function, DS-6) | R (function, DS-6) |
| Key Judgments | The dossier's analytical assessments, each with its own Confidence | C (when more than the central assessment is stated; the central assessment is an `I-` row either way) | R |
| What We Do Not Know | Material unknowns, including open applicable domains material to the assessment | R (when it has content) | R (when it has content) |
| What to Watch | Observable indicators that would change an assessment | O (when a concrete indicator exists) | O (when a concrete indicator exists) |
| Scope and limits statement | In the methods section: the domains not addressed (`OUT OF SCOPE`, `RULED OUT`, `POSTPONED`), `OPEN` or `PARTIAL` domains not material enough for What We Do Not Know, and any withheld from a distributable edition | R | R |
| Subject identity or entity profile | Identity resolved and stated in Field / Value / Basis form (DS-7) | C (identity domain applicable) | C (identity domain applicable) |
| Related-person and related-entity profiles | Identity of others, where the analysis needs it | C (planned in the Blueprint) | C (planned in the Blueprint) |
| Thematic sections | The body, organized by domain, period or question | R (lookup-grade) | R (argued chapters) |
| Chapter opener | One-sentence bottom line for orientation | O | O |
| Chapter assessment | The chapter's closing assessment: restates its `I-` rows by ID and may summarize its Findings by `F-` ID; adds no new matter | O | R for chapters that carry at least one `I-` row; O otherwise |
| Network and corporate analysis, with a relationship table | Relationships, ownership, management, group structure (DS-8) | C (those domains applicable) | C (those domains applicable) |
| Chronology | Dated sequence | C (person, career or organization history) | C |
| Final assessment | What is established; the assessment; open questions; watch indicators only where What to Watch applies | O | R (restates `I-` rows; adds no new matter) |
| Annexes | Reference tables, designations, glossary, sub-threshold claims; never the only home of the decisive evidence for a Finding stated in a chapter | C (reference material the body cites) / O | C (reference material the body cites) / O |
| Changes since the previous edition | What changed since the prior edition | C (refresh runs) | C (refresh runs) |
| Related-research panel | Points the reader to earlier house publications; never evidence for this dossier (Skill 01 input class C) | O | O |
| Methods and sources note | Sources, verification, the confidence legend, the cut-off, source currency where it differs from the cut-off, the designation-screen date and lists screened where that domain applies, the inventory of restricted locations, and the Skill 01 Stage 9c methods statement disclosures (engines not run or run in reduced mode); no workflow narrative | R (short) | R |
| References | Numbered `[n]` list, one numbering across editions: the reader-facing source register (Skill 03 §21 publication layer: title, issuer, date and locator per `[n]`), set out as a lookup table where that serves the reader | R | R |
| Restricted components | Identity selectors and other restricted material (DS-9) | C (edition plan) | C (edition plan) |

- "R (when it has content)" means the function is required whenever there is
  something to put in it. **An empty heading is never required.**
- A conditional component whose condition holds and that is absent needs a recorded
  reason. An optional or untriggered component needs nothing.
- The **Scope and limits statement** is short and reader-facing. It states each
  domain's state so that "not researched", "out of scope", "open" and "partial" never
  read as "nothing found".
- Navigation (contents, lists of figures and tables) belongs to the output target;
  the information architecture requires only consistent numbering and resolvable
  cross-references (DS-10).
- **Imagery is never mandatory.** No component or section requires a figure, there is
  no standing image search, and no record that imagery was considered is required.
  When an image is used or considered, Skill 01 Stage 3b (Visual material), Stage 8
  and the optional Figures field of Skill 02 §23 govern it.

**Planning fields.** The Blueprint opens with the title block and the opening summary
layer (DS-6), each listing the tracked matters it carries `PROMINENT`. For every other
component or chapter it records the Skill 02 §23 section fields, with "Domains
addressed and status" and "Chapter assessment" in place of "Relationship to
previous/next section":

- component and status for the preset (R, C with its condition, or O); treatment
  (lookup-grade or chapter-grade, DS-8); planned location per edition;
- Proposed heading; Editorial purpose; Argument;
- Findings used (`F-` IDs and the Ledger identifiers of any other tracked matter,
  `I-` included); Claims / evidence; Essential points; Caveats / uncertainty;
- Domains addressed and status (`DOM` IDs with Applicability and Resolution);
- Chapter assessment (the `I-` rows it restates, or none);
- Exclusions; Figures (optional).

Skill 02 §23 "Every high-significance matter has a traceable plan" applies, with the
opening summary layer as the summary layer.

**Assessment and coverage selection.** In a dossier run this replaces Skill 02 §20
Story Selection. The §20 axes and interaction rule apply verbatim, read against the
central assessment and the applicable domains. Skill 02 §21 is replaced by
chapter-order alternatives only.

**Internal records stay out of the deliverable.** Never in the dossier: the internal
source layer and the internal source, claim and finding registers (Skill 03 §21
two-layer model; Skill 02 §19), gap and collection plans, registers of negative
searches, QC records, change logs, transfer maps, engine-error narratives and
coverage working files. The reader-facing source register is the References
component, and the methods note states method (its content is in the table above)
without narrating the workflow. Caveats and qualifiers follow Skill 03 §§9 and 21;
every restatement carries identical qualifiers (DS-10), and a caveat is never repeated
as freestanding boilerplate.

---

## DS-6 Summary layer

**Bottom line.** Required in both presets. A COMPREHENSIVE bottom line is the
strategic assessment. A COMPACT bottom line is its lighter equivalent: it states the
central assessment as at least one `I-` row, unless the owner waives assessment for
that dossier at CP2.

**Key Findings and Key Judgments are separate functions and are never merged.**

- **Key Findings** are Findings (Skill 02 §14) with Disposition `PROMINENT`, each with
  its evidentiary status.
- **Key Judgments** are Inferences (Skill 02 §15) stated as assessments. Each is an
  `I-` row in the Ledger carrying its own Skill 02 §11 Confidence and reason, a §16
  Significance and anchor, and the identifiers of the Findings and other matters it
  rests on. **It never takes the evidentiary status of those matters.** Reader-facing
  wording marks it as the organization's assessment.
- A judgment that combines separable propositions is split into one `I-` row per
  part, each with one label; no Confidence range is ever stated (Skill 02 §11).
- An inference whose Confidence is Unresolved stays an Unknown, never a Key Judgment
  (Skill 02 §15).
- Chapter and final assessments restate `I-` rows by ID and add no new matter. One
  inference, one row: a Key Judgment and the chapter assessment that develops it cite
  the same `I-` row.

**Assessment traceability.** In a dossier, an `I-` row is required for every
inference stated in the summary layer or in an assessment component (chapter
assessment, final assessment). `I-` is a traceability extension under the guardrail
in Skill 02 §15; this profile changes nothing in that guardrail, the Finding
threshold, Confidence or Significance.

**Presentation.** Two forms satisfy the rule, chosen by the owner per project:

1. two blocks: Key Findings (documented) and Key Judgments (assessed); or
2. numbered Key Judgments, each followed by its documented basis (the Findings it
   rests on, with citations) and a confidence statement that isolates the
   inferential step.

Reader-facing confidence wording uses the four Skill 02 §11 labels and their
meanings, worded under `Knowledge/style-guide-v1.md`, stated once as a legend in the
methods note. For an Inference the label grades the inferential step. The machine
checks the function, not the form: every Key Judgment is an `I-` row with Confidence
and a basis, and no `I-` row is presented or typed as a Finding. "Key Judgments" is a
reader-facing label only; it never means the Skill 02 §15 category Editorial
Judgment.

**Prominence.** Only the **opening** summary layer counts as `PROMINENT`. A final
assessment at the end of the document does not, so a significant matter is never
satisfied by placement at the back. Summary-layer components are never restricted
(DS-9). A high-significance matter whose only location is a restricted component is
marked `RESTRICTED ONLY` in the Ledger's Editions field, with a reason; its
Disposition follows Skill 02 §24 unchanged.

**What We Do Not Know is a function, not a heading.**

- Required whenever material unknowns exist; never an empty mandatory heading. Its
  label is set per product and language ("What We Do Not Know", "Key Open
  Questions", "Unresolved Matters").
- Built only from existing records: `PROMINENT` Unknowns (`U-`), unresolved conflicts
  (`X-`) and Claims, and applicable domains whose Resolution is `OPEN` or `PARTIAL`
  and material to the dossier assessment (the rest go to the Scope and limits
  statement).
- Only **material** unknowns qualify (Skill 02 §3). Each states the gap and why it
  exists.
- **No research-process negatives:** failed-search lists, "what the sources do not
  show" inventories, inaccessible sources, tool errors, collection priorities,
  defensive or exculpatory negatives and duplicated caveats stay in internal records.
- The three negative states stay distinct (Skill 02 §13).

**What to Watch is optional.**

- Used only when at least one concrete, observable indicator exists: an evolving
  situation, a term expiry, a pending filing or a scheduled event. Omitted when none
  exists, as in a static historical dossier.
- Each item has: the **indicator** (a filing, appointment, term expiry, designation,
  court step, corporate event or other observable condition); its **anchor** (the
  open matter it bears on: an Unknown, a conflict, an Inference, a question or
  hypothesis, or an open domain); **what it would suggest**; and, where known, a date
  or trigger stated relative to the cut-off.
- An item without an anchor, or anchored to a resolved matter, is invalid. Research
  tasks (re-screen, verify, collect) are never Watch items; a pre-use re-check, such
  as re-screening designations before distribution, is an internal release note.
- A dossier without What to Watch is never in violation.

---

## DS-7 Identity and entity profiles

**Applies:** dossier runs in which an identity domain is applicable, and any
related-person or related-entity profile the Blueprint plans.

- **Form:** Field / Value / Basis, with Handling as a separate attribute of each row.
  Basis is a short record reference, never an argument: the `[n]` reference or
  internal source ID, the Stage 3b origin class and verification state, the
  identity-resolution state and, for values that change, an as-of date.
  Identity-matching reasoning sits in the adjacent prose.
- **Field menu, used as applicable.** For persons: canonical name (the form this
  dossier uses, with its anchoring record); legal or registered name; publicly used
  name, where different; native-script name; documented aliases; transliteration
  variants (kept apart from aliases); date and place of birth with documented
  variants; nationality or residency where relevant (city or region level by
  default); documented occupation and offices; affiliations (as pointers);
  identifiers; identity-resolution state. For entities: legal name, native script,
  legal form, jurisdiction, registry ID, registration date and status as of the
  cut-off.
- "Not established" is a valid value. Residence and nationality are never inferred.
  No field is filled by seeking a new private identifier.
- **Default handling** follows the DS-9 handling defaults and the `AGENTS.md`
  restricted-data rules; family relationship alone neither includes nor restricts a
  field. A field holding restricted data, or data a handling default restricts or
  excludes, enters an edition only under `AGENTS.md` Restricted data rule 4; any other
  field is distributable unless the owner decides otherwise.
- Contested or consequential fields carry full Claim records (Skill 02 §8);
  uncontested context fields carry a lightweight basis on the Parking Lot pattern
  (§9).
- Identity requirements and their evidentiary paths are approved in the CP1 coverage
  contract. Approval plans those paths; it does not discharge `AGENTS.md` Restricted
  data rule 2, which is applied to each datum when it enters a working artifact.
- **Three tiers for the same datum:**
  - internal working record, only where an evidentiary path needs it (`AGENTS.md`
    rule 2);
  - restricted edition, by an owner decision under rule 4 naming that edition and the
    data class, with a justification for its readers;
  - distributable edition: no restricted value unless an owner decision under rule 4
    names that edition and that datum. An adult family member is governed by handling
    default B (DS-9).
- **Identity resolution** follows Skill 01 Stage 5b, "Identity resolution beyond
  accounts". This profile adds nothing to it.
- Related-person profiles sit at first analytical use, limited to the identity
  details the analysis needs; any other table that lists the same person points to
  the profile rather than repeating it. No family or household component is standard:
  family appears only where a family domain is applicable and the person meets
  handling default B.
- **Profile images** follow Skill 01 Stage 3b, "Visual material". A profile needs no
  image.

---

## DS-8 Network and corporate presentation

**Applies:** dossier runs in which a network, ownership, corporate-role or related
domain is applicable. Thematic treatment applies to every dossier.

- **Treatment grade.** Thematic sections follow significance and lenses. A domain
  receives chapter-grade treatment where it carries a high-significance matter or a
  lens, and lookup-grade treatment (facts, status, basis, as-of date) otherwise
  (DS-3); in COMPACT a lens domain may receive chapter-grade treatment. A chapter
  closes with a chapter assessment when it carries an `I-` row (DS-5).
- **Relationships.** Every relationship is a typed, dated relationship Claim under
  Skill 02 §8 ("Relationship claims"); designations follow Skill 02 §10.
- **Graphs.** The graph is an analytic tool. Every edge shown is backed by a
  relationship row (type, basis, Confidence, dates). Secondary nodes such as shared
  officers are leads until a record establishes them. Corporate chronology and group
  structure are dated. Platform graph exports keep their B1/B2 class and disclose
  whether a view is partial or expanded.
- **Legend.** A figure keeps documented and inferred relationships visibly distinct,
  and one legend per graph maps its edge styles onto canonical relationship types,
  verification states and Confidence labels (Skill 03 §22). The visual form is
  production.
- **Registry tables.** One table per entity, never blended. Corporate records from
  more than one jurisdiction are tabulated per registry: each row names the
  jurisdiction and registry, keeps the registry's own role and legal-form terms (a
  translation in brackets), and carries the extract date and that jurisdiction's
  identifier. A person or entity is linked across jurisdictions only by identity
  resolution (Skill 01 Stage 5b), never by name.
- **Power and economic networks** are separated when the evidence supports both;
  that is a Blueprint decision, not a fixed chapter.
- At CP3 the reviewer checks for verified graph relationships missing from the
  narrative.

---

## DS-9 Restricted components

**Applies:** dossier runs with an edition plan, or in which restricted data enters a
deliverable by owner decision. The product-neutral rules are in `AGENTS.md`
("Restricted data", rules 1-7) and are not restated here.

**Handling defaults.** These apply unless the owner records otherwise for a project
or an edition:

- **A.** Sensitive natural-person identifiers are restricted. These include passport
  or national identity identifiers, private telephone numbers, private email
  addresses, exact private residential addresses and equivalent sensitive personal
  identifiers.
- **B.** Family relationship alone is neither a reason for inclusion nor a reason for
  restriction (`AGENTS.md`, Restricted data rule 7).
  - An adult family member may appear in a DISTRIBUTABLE edition where there is
    documented investigative relevance, proportionality and an adequate evidentiary
    basis.
  - Family information is never included merely to complete a family tree.
- **C.** Persons under 18 at the research cut-off are excluded from every edition.
  - An exception needs strong investigative necessity and an explicit owner decision
    for that datum and edition.
  - A minor's record needed only to anchor an identity is cited by record type and
    date, or by another non-identifying reference.
- **D.** Legal-person registry identifiers are distributable unless another
  restriction independently applies.
- **E.** Contact data, precise private premises or residential locations, travel and
  communications are restricted or excluded unless justified and approved for the
  relevant edition. A public corporate registered office, or an equivalent public
  legal-person address, is not a private residential address merely because both are
  addresses.
- **F.** Breach-derived personal data is excluded.
- **G.** TLP 2.0 may be used as the house handling and marking convention, recorded as
  plain-text tokens. It is a handling marking only. It is never an
  evidence-authority, Confidence, provenance or evidentiary classification, and never
  a new IJOS taxonomy.
- **H.** Restricted data is processed locally only, unless the owner authorizes a
  named environment (`AGENTS.md`, Restricted data rule 6).
- **I.** Edition roles are RESTRICTED and DISTRIBUTABLE.
  - Restricted components are placed inline by default, and each one is separable.
  - A distributable edition is derived on request (the edition path,
    `Docs/ijos-process.md` §6).
  - Reference numbering is identical across editions, with withheld entries.

Departures from these defaults, and every restricted inclusion per edition, are Owner
Decision Register entries (`AGENTS.md`, Restricted data rule 4).

**Restricted components.**

- Written as marked RESTRICTED components from Writing onward, even when only one
  edition is planned.
- **Summary-layer components are never restricted.**
- Placed inline at the point of analytical use (the default) or collected in a
  restricted supplement, by owner choice. In either placement every restricted
  component is **separable**: removable without rewording the surrounding text.
- Each opens with a handling statement whose function is fixed; its wording is
  production.
- Compartmentalization never strips non-sensitive findings.
- The methods note's handling inventory lists every restricted location; the
  inventory is itself a RESTRICTED component.
- Restricted imagery (identity-bearing images, premise-level locations) is restricted
  data (Skill 01 Stage 3b, "Visual material").

**Editions.**

- Reference numbering is identical across editions; a reference that exists only in
  removed components is a withheld entry.
- The edition-variant elements, written and approved with the restricted edition at
  CP3, are only: the title-block edition and handling label; the "withheld" lines of
  the Scope and limits statement; and withheld reference placeholders. No other text
  differs between editions.
- Coverage reconciliation runs on the complete (restricted) edition. In each derived
  edition, a Draft location inside a removed component is recorded as withheld, never
  as missing.
- A matter whose only location is a restricted component is `RESTRICTED ONLY` (DS-6)
  and is accounted for by a withheld line in the distributable edition.
- The edition path is mechanical and needs no checkpoint. A derived distributable
  edition passes the Skill 03 §27b Handling leak audit and reviewer item C-17 before
  release.

---

## DS-10 Dossier writing

- **Navigability.** Chapters are self-sufficient for lookup use: a reader can enter
  at any chapter. Cross-references to sections, figures, tables and annexes resolve.
- **Controlled repetition with certainty parity.** A matter restated elsewhere
  carries identical certainty, attribution, qualifiers and `[n]` references.
- **Figures and tables.** Figures, graphs and lookup tables sit beside the analysis
  they support. A caption carries its number, title, what the figure shows (for a
  graph, the relationship types shown), its source and a cross-reference; caption and
  body text do not duplicate each other. Figure and table numbering is consistent and
  continuous.
- **Length.** The depth preset, not a word target, governs length (DS-3).
- **Empty template fields are never rendered.**
- **Narrative standards are scoped.** The Skill 03 §10A narrative benchmark and the
  Narrative dimension of Skill 03 §23 apply to narrative chapters only. Assessment and
  lookup sections are judged by Skill 03 §10B-C and the Skill 02 §11 labels; no
  separate assessment benchmark applies.
- **Structured blocks stay structured.** Blocks designated as structured by the
  approved Dossier Blueprint (profiles, record tables, relationship tables) stay
  structured (Skill 03 §5) and are exempt from the Skill 03 §19 inventory-prose and
  uniformity signals. Narrative rules apply to narrative chapters.
- Skill 03 §11 source-to-sentence discipline covers every carrier, including table
  cells, profile fields, captions and figures.

---

## DS-11 Payloads and QA additions

Every dossier payload **opens with the decisions requested**, each with its proposed
default and its consequence. Supporting tables follow; detail stays in named
workspace files. The checkpoints, their positions and their stop behaviour are those
of `Docs/ijos-process.md` section 3; only the payloads below are dossier-specific.

### Checkpoint 1 (Skill 01 Stage 7)

- The coverage contract (DS-2) as one record for approval, even when every item was
  inferred confidently.
- Only items that fail the Stage 6-7 gate, or remain genuinely unresolved, are put as
  questions. An uncertain product type is resolved here (process §0); a pre-filled
  depth preset is confirmed as part of the contract.
- Handling levels confirmed as plain-text tokens.
- The planned research cut-off approved as the latest admissible information date.
- Approval recorded as one Owner Decision Register entry.

### Checkpoint 2 (Skill 02 §22)

Three article elements (Proposed Central Finding, Proposed Story, Recommended
Architecture) are replaced by the elements below. The other §22 elements and the §22
visibility rule are unchanged.

- The proposed central assessment, or, where the owner waives an assessment for a
  COMPACT dossier, the proposed bottom line and that waiver.
- Draft Key Judgments where DS-5 requires them, each with Confidence, reason, basis
  and strongest objection.
- Key Findings.
- A domain coverage summary, with proposed `OUT OF SCOPE`, `RULED OUT` and
  `POSTPONED` decisions.
- Priority-lens results: for each lens, what it found, including weakening and
  negative results, and the domains it deepened.
- A network and corporate synthesis where those domains apply: principal
  relationships by type, with basis and Confidence, and the leads still open.
- A draft What We Do Not Know; What to Watch, if proposed.
- The recommended Dossier Blueprint, with chapter-order alternatives where useful,
  and any component deviation from the preset.
- Restricted inclusions per edition.
- The cut-off in force (the actual cut-off once research has closed).
- Any move of a matter between `U-` and `I-` (Skill 02 §15).

### Checkpoint 3 (Skill 03 §26)

Added elements:

- **Domain Coverage Changes:** every change in a domain's location or treatment
  against the approved Dossier Blueprint.
- **Blueprint conformance result**, run on the draft before the checkpoint: every
  component the approved Dossier Blueprint expects for the preset is present, or its
  departure is listed.
- Key Judgment wording needing the owner.
- The edition plan with a **derivation preview**: leak-audit result, dangling
  pointers, Key Judgments whose whole basis sits in removed components, and an
  omission report.
- Restricted inclusions per edition.
- The cut-off in force, unchanged, and any post-cut-off material set aside (DS-2).
- Figures still open on rights, role or handling.
- Each applicable owner decision with its location.

Relabelled: "Word-Length Overrun" becomes **Depth overrun**; "Title / Subtitle
Options" becomes **Title block options**. Visual and production review is not a CP3
element: the rendered artifact is checked in Skill 03 §27b. Owner corrections after
CP3 and before the Machine Final run as revision rounds CP3-R1, CP3-R2 ... inside
Checkpoint 3, each re-presenting only the changes; they are not a new checkpoint.

### Machine Final and QA (Skill 03 §27b; process §6)

- The Machine Final is the approved deliverable set: per language, per edition and
  per declared output target, with one SHA-256 manifest. The edition, re-cut and
  refresh paths are defined in `Docs/ijos-process.md` §6 and recorded in the run-state
  `lineage`.
- **Structure:** in a dossier, the Structure row adds component conformance to the
  approved Dossier Blueprint.
- **Coverage** runs against the complete (restricted) edition and includes the Domain
  coverage block. With an edition plan, a per-edition check confirms that every
  `RESTRICTED ONLY` matter is absent from the distributable edition and accounted for
  by a withheld line.
- **Handling** applies when an edition plan exists or restricted data enters a
  deliverable by owner decision (DS-9).

---

## DS-12 Glossary

Token allocations recorded here hold until the namespace is settled (Skill 02 §37,
S2-7).

| Term | Meaning | Where |
| --- | --- | --- |
| `ARTICLE`, `DOSSIER`, `LITE`, `CORPUS` | The four product types; one run, one product. `LITE` and `CORPUS` have their own profiles, `Methodology/lite-profile-v1.md` and `Methodology/corpus-profile-v1.md` | Process §0 |
| `COMPACT`, `COMPREHENSIVE` | The two depth presets | DS-3 |
| Priority Lens | A numbered frame question marked "(lens)" that orders and deepens research | DS-3 |
| Coverage contract | The dossier scope approved at CP1 as one record | DS-2 |
| Domain coverage | The dossier-only block inside the Synthesis Ledger | DS-4 |
| `DOM<n>` | A declared domain; run-stable, never reused | DS-4 |
| Applicability | `APPLICABLE` · `NOT APPLICABLE` · `OUT OF SCOPE` · `RULED OUT` | DS-4 |
| Resolution | `ADDRESSED` · `PARTIAL` · `OPEN` · `POSTPONED` | DS-4 |
| `I-` | A tracked Inference stated as an assessment; a traceability extension | Skill 02 §15; DS-6 |
| Key Findings | Findings carried `PROMINENT` in the opening summary layer | DS-6 |
| Key Judgments | Inferences stated as assessments, each an `I-` row | DS-6 |
| Bottom line | What the reader must know first; states the central assessment unless waived | DS-6 |
| What We Do Not Know | The material-unknowns function; its label varies | DS-6 |
| What to Watch | Optional anchored indicators | DS-6 |
| Scope and limits statement | Reader-facing statement of domains not addressed, not material, or withheld | DS-5 |
| Lookup-grade, chapter-grade | The two treatment grades of an applicable domain | DS-3, DS-8 |
| Research cut-off | Planned (approved at CP1), actual (recorded at research close), in force | DS-2 |
| `RESTRICTED`, `DISTRIBUTABLE` | Edition roles | DS-9 |
| Editions field | Ledger row field: `ALL` (default) or `RESTRICTED ONLY` with a reason | DS-6, DS-9 |
| Edition-variant elements | Title-block edition and handling label; withheld lines; withheld reference placeholders | DS-9 |
| Handling token | A plain-text handling marking; never an evidentiary classification | DS-9 |
| Figure roles | Evidence, orientation, illustration | Skill 01 Stage 3b |
| `VE-<n>` | A row of the conditional Visual Evidence Register | `Templates/visual-evidence-register.md` |
| `MARKDOWN`, `DOCX`, `PDF` | Output targets | Skill 01 Stage 1 |
| Deliverable-set axes | Language, edition, output target, version | Process §6 |
| Reuse paths | **edition** (derived by removal; no checkpoint), **re-cut** (new run from Synthesis), **refresh** (new run with a new cut-off) | Process §6; DS-3, DS-9 |
| CP3-R*n* | A revision round inside Checkpoint 3 | Process §3; DS-11 |

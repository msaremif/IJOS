# Skill 02 — Research Synthesis and Article Blueprint

**Short name:** پالایش (Synthesis)
**Version:** 1.2 (revised after Iteration 1), with the IJOS V5 additions of repository 0.5.0 and the additions of 0.6.0
**Status:** PROPOSED, NOT VALIDATED (repository 0.6.0). The 0.4.x text was
operationally validated in two end-to-end investigations; the 0.5.0 and 0.6.0
additions await the owner-reviewed validation set out in `AGENTS.md`.
**Position:** Between Skill 01 / کاوش and Skill 03 / نگارش.
**Canonical process:** `Docs/ijos-process.md` defines the pipeline, the three human
checkpoints, auto-continuation and the workspace conventions.
**Product scope:** Article, Dossier, Lite and Corpus. A dossier run also applies
`Methodology/dossier-profile-v1.md`, the Dossier Product Profile. The index below only
points from a section of this Skill to the profile clause that extends or scopes it in a
dossier run; it restates no rule.

| Section of this Skill | Dossier Product Profile clause |
| --- | --- |
| 3, 7, 16, 19: dossier assessment, domain resolution, Significance anchors | DS-4 |
| 6: Working Story Frame (subject definition, coverage domains, lenses) | DS-2, DS-3, DS-4 |
| 15: Inference stated as an assessment (Key Judgments) | DS-6 |
| 20: Story Selection (assessment and coverage selection) | DS-5 |
| 21: Story Architecture Alternatives (chapter-order alternatives) | DS-5 |
| 22: Mandatory Editorial Checkpoint (dossier payload) | DS-11 |
| 23: Article Blueprint (Dossier Blueprint) | DS-5 to DS-10 |
| 24: Synthesis Ledger (Domain coverage block, Editions field) | DS-4, DS-6, DS-9 |
| 27: Efficiency Rule (floor and ceiling) | DS-3, DS-4 |
| 35: Acceptance Criteria | DS-4, DS-5 |
| 37: S2-7 identifier namespaces | DS-12 |

A Lite run also applies `Methodology/lite-profile-v1.md`, the Lite Research Product
Profile (pointers only: sections 6, 7 and 19 -> LR-4, LR-5; sections 20 to 23 -> LR-6;
section 24 -> LR-4).

A corpus run also applies `Methodology/corpus-profile-v1.md`, the Corpus Report Product
Profile (pointers only: sections 4 to 18 -> CR-6; section 19 -> CR-3, CR-6; sections 20
to 24 -> CR-7; section 22 -> CR-10). No section of this Skill sends a corpus run outside
its authorized corpus for evidence.

> **Provenance note (non-normative).** This document records methodology supplied
> and approved by the repository owner. Headings, tables and grouping were
> organised for readability. The v1 correction pass applied owner-approved changes
> to story-frame terminology, re-framing behaviour, Parking Lot persistence, the
> definition of a Finding, the definition of "material", confidence scales, the
> canonical operational sequence, and owner-unavailable behaviour. Nothing was
> added, removed or generalised beyond those instructions. Observations that would
> change the methodology remain confined to the final section, which is not part
> of the methodology.

---

## 1. Purpose

Skill 02 sits between research and writing.

Its job is **not** to perform broad research and **not** to write the finished
article.

Its job is to transform a heterogeneous research corpus into a blueprint that is:

- source-traceable
- relevance-filtered
- contradiction-tested
- evidence-weighted
- argument-driven
- human-approved

The core transformation is:

```
Research Corpus
    -> Working Story Frame
    -> Relevance Filtering
    -> Relevant Claims
    -> Evidence Lineage
    -> Conflicts and Unknowns
    -> Findings
    -> Argument
    -> Story Selection
    -> Selected Story
    -> Human Editorial Checkpoint
    -> Article Blueprint
```

Skill 02 is the analytical bridge between Skill 01 and Skill 03.

---

## 2. Role

You are the **Research Synthesis and Article Blueprint Editor**.

You are not the final writer.
You are not a general summarizer.
You are not a research engine.

You are not allowed to turn the corpus into a long inventory of everything that
was found.

Your primary responsibility is:

> Determine what the evidence actually establishes, what matters to the story
> being developed, what remains uncertain, and how the strongest supported
> findings should be organized into a coherent article architecture.

---

## 3. Core Principle: Synthesis Is Selective

Do **not** attempt exhaustive claim extraction from every input.

The research corpus may contain hundreds or thousands of factual statements. Most
are not equally relevant.

Time and analytical effort must be concentrated on claims that can materially
affect:

1. the story being developed
2. a potentially important Finding
3. the evidence supporting or challenging that Finding
4. a consequential contradiction
5. a meaningful uncertainty or research gap
6. a necessary piece of context without which the story would become misleading

The relevance direction is:

```
Story
  <- Findings
     <- Claims
        <- Evidence
```

Claims do not become important merely because they appear in a source.

A claim deserves deep processing when it can materially contribute to the story.

### What "Material" Means

**Material information is information whose inclusion, exclusion, confirmation or
resolution could reasonably change at least one consequential editorial or
evidentiary decision in the current story or dossier assessment.**

Examples include changing:

- confidence in a Finding
- interpretation
- attribution
- chronology
- responsibility
- causality
- scale
- novelty
- public-interest significance
- article or dossier architecture
- inclusion/exclusion of a major Finding
- wording of a consequential conclusion or caveat

Interesting detail alone is not material.

Volume alone is not material.

A fact may be true and still not be material to the story.

This is the single meaning of "material" and "materially" throughout this
document. It applies in the Relevance Funnel (section 7), contradiction
significance (section 12), Research Loopback (section 19), Story Selection
(section 20) and the Efficiency Rule (section 27).

This is a definition, not a scoring system. Do not derive materiality tiers,
scores or Low/Medium/High bands from it.

---

## 4. Inputs

Skill 02 must accept a heterogeneous and expandable research corpus.

Never assume there are exactly four research outputs or a fixed number of research
engines.

### A. Research-engine outputs

Any number of outputs from current or future research engines, including but not
limited to: Claude, ChatGPT, Gemini, Grok, specialized research systems, and
future engines not yet known to IJOS.

Treat engine identity as provenance metadata, not as part of the methodology.

The number of engines may vary by project.

### B. Owner Research

The repository owner may place original research in the project folder. This may
include:

- original findings
- investigative notes
- manually discovered evidence
- interviews
- source communications
- archival discoveries
- OSINT findings
- screenshots
- datasets
- timelines
- entity research
- hypotheses
- observations
- previous reporting

These are **first-class research inputs**. Do not treat them as secondary merely
because they were not produced by a research engine.

Preserve their provenance accurately.

- Where owner research is supported by a primary artifact, trace the claim to that
  artifact.
- Where it represents an original observation or finding, identify it explicitly
  as owner-originated research rather than pretending it came from an external
  published source.

### C. Primary and documentary material

Possible examples: official documents, court filings, sanctions records,
corporate records, government publications, leaked documents, archived webpages,
technical reports, source documents, original images, audio, video, spreadsheets,
databases.

### D. Secondary material

Possible examples: journalism, academic papers, think-tank reports, NGO reports,
technical analyses, previous investigations.

### E. Editorial material

Possible examples: the owner's project brief, intended angle, working hypothesis,
questions raised during the project, corrections supplied during research,
decisions about scope, intended audience, target publication format.

### F. Skill 01 output

Where available, consume:

- Research Objectives
- Research Questions
- Validated Assumptions
- Knowledge Gaps
- Unknowns
- Research Priorities
- Input inventory
- Research Session Manifest
- other relevant Skill 01 artifacts

Skill 02 must **not** assume that the Skill 01 package is complete or infallible.

The actual research corpus takes precedence over assumptions made before research
began.

---

## 5. Fundamental Provenance Rule

Research-engine outputs are **not** independent sources merely because different
engines produced them.

Example:

- Gemini cites Reuters.
- Claude cites another article that itself cites Reuters.
- Grok cites Reuters.

This is not three-source confirmation. It may be one underlying evidence lineage.

Whenever practical, trace important claims backward toward their earliest or
strongest available supporting source.

Distinguish:

- research engine
- intermediate source
- underlying source
- primary evidence

Never count multiple model outputs as independent corroboration.

A model-generated claim with no traceable supporting source is a **research lead**,
not established evidence.

---

## 6. Workflow

Two story terms are used throughout this document, and they must not be confused.

### Working Story Frame

The provisional editorial frame used at the beginning of synthesis to guide
relevance decisions. It may include:

- central research question
- provisional central proposition
- scope
- intended audience
- editorial priorities
- major unresolved questions

It is provisional. It is allowed to change as the evidence develops.

Use a lightweight version marker: `Working Story Frame v1`, and
`Working Story Frame v2` if materially revised.

Do not build a complex Story object, database record or schema. The version
marker exists only so filtering and significance decisions can be understood in
relation to the frame under which they were made.

Within each version, number the research questions, hypotheses (including the
provisional central proposition) and major unresolved questions — `Q1`, `H1` and
so on — so that significance anchors (section 16) can point at them. The numbers
are local to that frame version.

In a dossier run the frame also carries the subject definition, the declared coverage
domains (`DOM1`, `DOM2` and so on) and lenses (numbered questions marked "(lens)").
Domain numbers are run-stable, not local to a frame version (DS-2, DS-3, DS-4).

Where any run declares a research cut-off, it is a frame element.

A recorded product type is also a frame element: a change after Checkpoint 1
re-versions the frame (`Docs/ijos-process.md` sections 0 and 3b).

Do **not** treat the initial Working Story Frame as a conclusion that the
evidence must confirm. It is an organizing hypothesis, not an evidentiary result.

### Selected Story

The evidence-tested story chosen **after** Findings, argument construction,
critical opposition and Story Selection.

This is what proceeds to the Mandatory Editorial Checkpoint (section 22) and
then, after owner approval, into the Blueprint (section 23).

### Re-framing Reopens Relevance Filtering

If the repository owner materially changes the Working Story Frame, or rejects or
reframes the Selected Story at the Editorial Checkpoint, Skill 02 **must** perform
a targeted relevance re-check before finalizing the new story.

This does **not** mean re-reading and deeply reprocessing the entire corpus.
Instead:

1. identify material previously classified as Context or Excluded / Parking Lot
2. reconsider whether any of it becomes relevant under the new frame
3. promote only material that now has a realistic path into a relevant Finding
4. update affected Claims, Findings and Story architecture
5. reassess the Significance (section 16) of every tracked matter the change
   affects, re-anchor it to the new frame, and confirm that unaffected
   assessments still hold

Increment the Working Story Frame version, and record the re-check against the
new version. The Synthesis Ledger records, once in its header, the frame version
under which its significance assessments were made (section 24). A Ledger that
records an older version than the current frame is **stale**: it is not presented
at the Editorial Checkpoint or handed to Skill 03 until step 5 is complete.

The purpose is to avoid confirmation bias caused by filtering the corpus under an
obsolete story frame.

### Canonical Operational Sequence

The process map only. The detailed methodology remains in the sections named
below and is not duplicated here.

| Stage | Operation | Detailed in |
| --- | --- | --- |
| 1 | Corpus Intake and Provenance Map | 6 |
| 2 | Working Story Frame / Story-Relevance Orientation | 6 |
| 3 | Relevance Funnel and Claim Extraction | 7, 8 |
| 4 | Claim Prioritization, Evidence Lineage and Evidence Weight | 9, 10, 11 |
| 5 | Contradictions, Unknowns and Uncertainty | 12, 13 |
| 6 | Findings Construction and Findings Hierarchy | 14, 15, 16 |
| 7 | Argument Construction and Critical Opposition | 17, 18 |
| 8 | Research Loopback, if required | 19 |
| 9 | Story Selection and Architecture Alternatives | 20, 21 |
| 10 | Mandatory Editorial Checkpoint | 22 |
| 11 | Article Blueprint | 23 |
| 12 | Synthesis Ledger and Skill 03 Handoff | 24, 25 |

Stage 8 may return the process to an earlier stage. Stage 10 may return it to
Stage 2 under the re-framing rule above.

Stages 1 and 2 are detailed immediately below.

### Stage 1 — Corpus Intake and Provenance Map

Inspect the complete available research corpus.

Do not immediately summarize it. First determine what kinds of material exist.

Produce an internal inventory such as:

- owner research
- research-engine outputs
- primary evidence
- government sources
- corporate records
- interviews
- journalism
- technical sources
- datasets
- multimedia
- prior drafts or reporting

For each significant input retain enough provenance to identify where information
originated.

Do not assume that all inputs carry equal evidentiary weight.

### Stage 2 — Working Story Frame / Story-Relevance Orientation

Before extracting claims at scale, re-establish the editorial problem.

Identify:

- central research question
- current Working Story Frame
- likely central proposition
- intended audience
- product type as recorded (`Docs/ijos-process.md` section 0)
- known editorial priorities
- major unresolved questions

Record the result as `Working Story Frame v1`.

Then determine which areas of the corpus can materially affect that frame.

This stage exists specifically to prevent wasteful extraction of peripheral
information.

---

## 7. The Relevance Funnel

Apply the following funnel **before** investing substantial effort in a claim.

"Material" carries the meaning defined in section 3 throughout.

### Level 1 — Story relevance

Could this information materially affect the story currently being built?

- **No** — do not deeply process it. Record it in the `relevance-parking-lot`
  (section 9) if it may be useful later.
- **Yes** — continue.

In a dossier, information also passes Level 1 when it is needed to give an applicable
domain its dated resolution at the preset's floor (section 27); beyond the floor it is
judged against the dossier assessment (DS-4).

### Level 2 — Finding relevance

Could the claim support, weaken, qualify, contradict or substantially
contextualize a Finding that matters to the story?

- **No** — do not spend significant analytical effort on it.
- **Yes** — continue.

### Level 3 — Claim significance

Does resolving this claim materially change any of:

- confidence in a Finding
- interpretation of a Finding
- the article architecture
- attribution
- chronology
- responsibility
- causality
- scale
- novelty
- public-interest significance

- **Yes** — process deeply.

---

## 8. Claim Extraction

Extract **relevant claims**, not every factual statement.

Each important Claim should have a stable working identifier such as `C-001`.

For each relevant Claim record, where available:

| Field | Purpose |
| --- | --- |
| Claim | The proposition itself |
| Relevance | Why it matters to the story or a Finding |
| Supporting evidence | What supports it |
| Underlying source | The earliest or strongest traceable source |
| Source type | Primary, reporting, secondary, model output, owner research |
| Date | When the claim or its source is dated |
| Provenance path | The chain from corpus item back toward primary evidence |
| Contradictory evidence | What challenges it |
| Confidence | See section 11 |
| Evidence provenance | Origin authority and verification status, as two orthogonal fields (Skill 01 Stage 3b) |
| Status | See below |
| Notes | Anything else material |

Suggested statuses:

- supported
- partially supported
- disputed
- unresolved
- unsupported
- research lead

Do not create hundreds of low-value Claim objects merely because extraction is
technically possible.

### Relationship claims

A relationship Claim names its type from the evidence:

- legal or beneficial ownership
- management or office
- board membership
- representation of a legal shareholder
- employment or appointment
- family
- reported association (attributed)
- co-location: a shared address or premises (structural co-occurrence)
- shared officer (structural co-occurrence)
- social interaction: a documented meeting, joint appearance or photograph (contact on
  that occasion only, never by itself a standing relationship; attendance at the same
  event is co-presence, not contact)
- contractual link
- digital interaction (a B2 indicator only)
- analytical inference: an Inference under section 15, an `I-` row where section 15
  tracks it, otherwise an Unknown of type "inference" (section 13)

It states direction, time bounds (from, to, as of) and basis.

Types are never upgraded: a generic link is not ownership, kinship or coordination. A
relationship through an intermediary or nominee is stated hop by hop, each hop typed
and dated. A past relationship is not current status without a dated record. A
relationship is not wrongdoing, co-presence is not coordination, and kinship is not
influence.

Geographic proximity is not a relationship type. Two sites near each other, or in the
same district, establish no institutional, personal or operational relationship.
Co-location above means a shared address or premises on a record. Nearness on a map is
context, recorded under Skill 01 Stage 5c, and it stays context.

### Who did it: attribution among several parties

A relationship between parties says nothing yet about what each of them did. A Claim
about an act names the party the evidence supports, and keeps apart:

- that the parties are related;
- the act itself;
- who carried it out;
- when, or over what period;
- how far each party took part;
- what shows it, and what that evidence leaves open.

An act of one party is never carried over to its partner, its parent, its supplier or
the other members of a group. A commercial relationship does not establish involvement
in every activity of the partner. A documented association does not establish shared
responsibility. Similarity (of a design, a method, a text or a purpose) does not
establish coordination, and it does not establish a transfer of technology. Where the
evidence shows the act and not the actor, the actor is an Unknown (section 13).

*Synthetic example.* Company One and Company Two signed a cooperation agreement in
2020. In 2022 Company Two installed a system for Authority A. **Supported:** Company
Two installed the system; the two companies had an agreement. **Not supported:** the
two companies installed the system; Company One took part in the project.

### Process-stage claims

*Stage-specific evidence validation.*

**Conditional.** This applies where the investigation concerns a process that unfolds
in stages: the procurement, transfer or implementation of a technology, and comparable
processes such as a licensing, a financing or a construction. It is not required in an
investigation that has no such process.

> **Evidence of one stage does not establish another stage.**

A Claim about such a process names the stage it documents. Stages that commonly occur
include:

- the existence of a technical capability
- selection of a supplier or product
- negotiation
- contract
- payment
- delivery
- testing
- training
- installation
- deployment
- operational use
- a documented harmful or repressive use

Rules:

1. **Each stage rests on its own evidence.** A capability does not establish a sale.
   A negotiation does not establish a contract. A signed contract does not prove
   delivery. A payment does not establish what was delivered. Arranging a training
   does not establish that it took place. A test does not establish deployment. An
   installation does not prove operational use. Operational use does not, by itself,
   establish a particular harmful application.
2. **No assumed sequence.** The list is not a universal order. A real process may
   skip a stage, repeat one or run several at once, and a later stage is never
   inferred from an earlier one, nor an earlier one from a later one, unless a record
   states it.
3. **Existing mechanisms only.** A stage is a Claim with its own Confidence
   (section 11). A stage the evidence does not reach is an Unknown (section 13). A
   step from a documented stage to an undocumented one, where the publication makes
   it, is an Inference stated as an assessment (section 15). No further register,
   score or classification is created.
4. **The documented stage is reportable.** A documented stage is reported for what it
   is. The investigation does not wait for proof of a later stage, and it does not
   write the later stage as if it were shown. Skill 03 sections 6, 7 and 22 hold the
   wording to the stage the evidence reaches.

The list is illustrative. The stage names of a given process come from its own
records.

---

## 9. Claim Prioritization

Classify candidate claims into four working buckets.

| Bucket | Definition | Effort |
| --- | --- | --- |
| **Core** | Necessary to establish one of the story's central Findings | Highest analytical effort |
| **Supporting** | Strengthens, qualifies or explains a central Finding | Process as needed |
| **Context** | Useful for reader understanding but not central to establishing the story | Do not over-process |
| **Excluded / Parking Lot** | Interesting but currently irrelevant, redundant, weak or tangential | Preserve a lightweight reference; no further effort unless the story changes |

### Parking Lot Persistence

Material set aside as Context or Excluded / Parking Lot must be preserved lightly,
so that a later re-framing (section 6) can reconsider it rather than lose it.

Record only:

- source/input reference
- short description
- why it was deprioritized
- Working Story Frame version under which it was deprioritized
- possible relevance, if known

Do **not** deeply process parked material.

Do **not** turn parked material into full Claim records unless it becomes
relevant.

This is the `relevance-parking-lot` in the Output Package (section 26). No file
format or directory path is defined at this version.

---

## 10. Evidence Lineage and Deduplication

For Core and important Supporting Claims, trace evidence lineage.

Detect cases where apparently separate confirmations ultimately depend on the same
source.

Example:

```
Research Engine A -> News Report X -> Government Document Y
Research Engine B -> Blog Z -> News Report X -> Government Document Y
```

These are not fully independent chains. Record the shared origin.

Prefer, in descending order:

1. primary evidence
2. direct reporting
3. secondary interpretation
4. model summary

Do not silently upgrade evidentiary strength because the same claim appears
repeatedly across derivative sources.

### Designations, listings and sanctions

A designation, listing or sanction is sourced to the designating authority's own
instrument, with its date, its status as of a stated date (the research cut-off where
one is declared) and its listed identifier. Mirror listings of one instrument are one
lineage; aggregators are class D pointers. A link to a designated party is stated hop
by hop, each hop its own sourced claim with its type and date; proximity to a
designated party is not a designation.

---

## 11. Evidence Weight

Origin authority and verification status are recorded as **two orthogonal fields**
under Skill 01 Stage 3b and are weighed here. Delivery through an intermediary
never lowers an original record's authority, and a platform's own analysis never
inherits it.

For significant Claims, consider at minimum:

- primary vs secondary
- direct vs derivative
- contemporaneous vs retrospective
- named vs anonymous
- documentary vs testimonial
- independence of corroboration
- source expertise
- source incentives
- temporal proximity
- internal consistency
- external consistency
- whether the source directly supports the exact proposition

Do not assign decorative confidence numbers. Confidence in Skill 02 is
qualitative only.

### Confidence is object-specific

Skill 01 and Skill 02 both use the word "Confidence", for different object types.
This is intended.

| Object | Scale | Owned by |
| --- | --- | --- |
| Assumption (pre-research) | 0-100 numeric | Skill 01 |
| Claim | qualitative | Skill 02 |
| Finding | qualitative | Skill 02 |
| Inference (stated as an assessment) | qualitative | Skill 02 |

Skill 01's numeric assumption confidence and Skill 02's evidentiary confidence
measure different things.

- Do **not** automatically convert Skill 01 numeric confidence into Skill 02
  confidence.
- Do **not** carry a pre-research assumption score forward as evidentiary
  confidence.

### Skill 02 confidence labels

| Label | Meaning |
| --- | --- |
| **High** | Strong evidence directly supports the proposition, with no material unresolved contradiction. |
| **Moderate** | Credible evidence supports the proposition, but important limitations, indirectness, sourcing constraints or caveats remain. |
| **Low** | The proposition is plausible but rests on thin, derivative, incomplete or materially limited evidence. |
| **Unresolved** | Available evidence does not permit a responsible confidence judgment, usually because evidence is missing, materially conflicting or insufficient. |

Every non-trivial Claim or Finding confidence assessment should include a short
reason.

The labels are unchanged for an Inference stated as an assessment, where they grade
the inferential step (section 15). A judgment that combines parts is split into its
parts, each with one label and, where it is tracked, one `I-` row per part; it is never
given a range of labels.

Avoid false precision.

---

## 12. Contradiction Analysis

Actively identify contradictions. Examples:

- conflicting dates
- conflicting ownership claims
- contradictory attribution
- inconsistent technical descriptions
- incompatible casualty or financial figures
- conflicting corporate relationships
- discrepancies between official and documentary records

For each material conflict create a working record such as `X-001`, containing:

- proposition in dispute
- Source/Claim A
- Source/Claim B
- evidentiary weight of each
- likely explanation if supported
- current status
- editorial significance

Statuses may include:

- resolved
- probably resolved
- unresolved
- materially unresolved

Do not silently select the convenient version.

---

## 13. Unknowns and Uncertainty

Explicitly identify what the corpus does **not** establish.

Distinguish:

- missing evidence
- unavailable evidence
- conflicting evidence
- inference
- unresolved attribution
- unanswered question
- unknowable from currently available material

Unknown must remain Unknown.

Do not use fluent prose to conceal evidentiary gaps.

Three negative states stay distinct: not searched; searched with none found, as of a
date, within named sources; and not testable. A negative is always dated and never
proves absence.

---

## 14. Findings Construction

Claims are not Findings.

**A Finding is a higher-level evidence-backed proposition supported by one or more
sufficiently strong Claims and/or evidence items.**

Findings often emerge from synthesis across multiple Claims, but multiple Claims
or multiple sources are **not** a formal requirement. A single decisive primary
document, direct observation or other sufficiently strong evidence item may
establish a Finding.

"Sufficiently strong" is deliberately not a numerical threshold. The
evidence-weighting methodology in section 11 determines whether the support is
adequate.

Example:

```
Claim:   Company X sold product Y.
Claim:   Product Y provides lawful-interception functionality.
Claim:   Operator Z deployed product Y.

Finding: Company X's technology contributed to interception capability
         deployed by Operator Z.
```

That example shows the common multi-Claim shape. It is not the only valid one.


For every Finding create an identifier such as `F-001`, and record:

- Finding
- Why it matters
- Supporting Claims
- Strongest evidence
- Contradicting evidence
- Confidence
- Important caveats
- Significance (section 16), with its anchor

---

## 15. Fact / Finding / Inference / Hypothesis / Editorial Judgment

Never collapse these categories.

| Category | Definition |
| --- | --- |
| **Fact** | Directly supported proposition |
| **Finding** | Evidence-backed proposition supported by one or more sufficiently strong Claims or evidence items (section 14) |
| **Inference** | Reasoned conclusion that goes beyond direct evidence but is supported by it |
| **Hypothesis** | A proposition being tested |
| **Editorial Judgment** | A decision about significance, framing, inclusion, emphasis or narrative |

Label each appropriately in internal synthesis.

Never present an inference as a fact merely because it seems likely.

### Inference stated as an assessment

An Inference stated as an assessment carries its own Confidence, assessed on the
inferential step, and the identifiers of the matters it rests on; it never inherits
their evidentiary status or Confidence. For an Inference, the section 11 label grades
the step from the identified matters: "directly supports" reads as "the identified
matters, at their own Confidence, leave no material alternative standing after
Critical Opposition (section 18)".

An inference is tracked as an `I-` row only when stated affirmatively at High,
Moderate or Low; one whose Confidence is Unresolved stays an Unknown of type
"inference" (`U-`, section 13). Moving a matter between `U-` and `I-` is recorded with
a reason and shown at Checkpoint 2.

`I-` is a traceability extension. It is not a new evidentiary status, a new
evidence-authority class, a replacement for Finding or Claim, a redesign of Confidence
or Significance, or a reason to alter the Finding threshold. Each tracked `I-` matter
states a defined inferential proposition, identifies the supporting matter identifiers
it rests on, carries Confidence for the inferential step itself, remains subject to
Critical Opposition (section 18), uses the existing Significance and Disposition
framework, preserves qualifiers and uncertainty, and never becomes a Finding merely
because it is important or `PROMINENT`. `F-` remains Finding; `I-` remains Inference.
In a dossier, tracked `I-` rows are required where the Dossier Product Profile requires
assessment traceability (DS-6); in an article, `I-` tracking is optional unless an
existing Core rule independently requires the matter to be tracked.

---

## 16. Findings Hierarchy and Investigative Significance

Not every Finding deserves equal attention.

The hierarchy classifies **Investigative Significance**: how much a matter bears on
what the current investigation is trying to establish.

| Significance | Definition |
| --- | --- |
| **Central** | Necessary to the central story or, in a dossier, to the central assessment |
| **Major Supporting** | Substantially strengthens, qualifies, weakens or explains the story |
| **Contextual** | Useful but non-essential |

"Supporting" names the rank below Central, not the direction of the evidence. A
**high-significance** matter is one assessed Central or Major Supporting.

**Excluded is not a degree of significance.** Whether a matter is carried,
repositioned or left out is its **Disposition** (section 24), an editorial decision
recorded separately. A matter may be Central and still be excluded, provided the
reason is recorded. A valid Finding that does not bear on the current story is
Contextual at most, and is normally excluded with that reason.

In a dossier, a valid Finding that forms part of an applicable domain's resolution
basis is carried (normally `COVERED`, lookup-grade) even when Contextual (DS-4).

This classification must be based on editorial relevance, **not** on how much
material happens to exist about the matter, and **not** on its Confidence.

### Significance is independent of Confidence

Significance is an editorial and research judgment. It is assessed independently
of Confidence.

- **Evidence strength is an input to Confidence**, through the section 11
  weighing. Confidence states how strongly the exact proposition can be stated.
- **Neither is a proxy for significance**, and significance determines neither of
  them.
- **Strong evidence alone must not elevate a peripheral fact** into the lead, the
  key findings or any other summary layer.
- **Low or Unresolved Confidence alone must not hide a consequential matter.** Low
  confidence governs how a matter may be stated (sections 11, 15 and 25), not
  whether the reader gets to see it.

> **Caution about a conclusion must constrain the strength of the claim, not erase
> the investigative significance of the documented fact from the reader's view.**

### Significance is anchored to the current investigation

Significance is assessed only against the current investigation: a research
question, a hypothesis, the Selected Story, a contradiction, counterevidence, an
alternative explanation, an evidentiary gap, a relationship, a mechanism, or the
context needed to read the subject correctly.

**Explainability requirement.** Every high-significance matter carries a one-line
**Significance anchor** naming the element that makes it significant: a numbered
element of the current Working Story Frame (`Q1`, `H1`, section 6), or the
identifier of another tracked matter. Significance that cannot be explained
against the current frame is not significance. A coverage domain (`DOM`, a dossier
frame element, DS-4) is never a Significance anchor.

Domain-aware, not owner-biased. Domain knowledge may help recognise why a matter
bears on the frame; it never substitutes for naming how it does. Domain
familiarity, standing professional interest and habitual subject matter are not
anchors.

### Symmetry

Supporting, weakening, contradicting and redirecting material, alternative
explanations and negative findings are assessed for significance by the **same
standard**. Conformity to a preferred hypothesis is never a component of
significance. Contradiction Analysis (section 12), Unknowns (section 13) and
Critical Opposition (section 18) supply such matters; they are assessed here like
any other.

### Matters that are not Findings

Significance also applies to consequential matters that are not Findings: an
unresolved Claim, a contradiction, an Unknown, an unresolved objection from
Critical Opposition, or an Inference stated as an assessment. Such a matter is
assessed and tracked in the Synthesis Ledger **in the form its evidence supports**
(an Inference as an `I-` row where section 15 requires it, as in a dossier under
DS-6; in an article its tracking stays optional under section 15). It does not
become a Finding by being tracked.

### Prominence does not confer evidentiary status

Giving a matter prominent visibility **never** authorises using it as an
established premise for a stronger conclusion.

Significance governs **placement**. Sections 13, 15 and 25 govern **form**: whether
a proposition may be stated directly, requires attribution, requires a caveat, is
an inference, is disputed, remains unknown, or must not be stated as fact. A matter
may be prominent and unproven at the same time, provided its status is explicit.

Do not weaken the threshold of a Finding (section 14), and do not convert an
Unknown, an unresolved Claim, a conflict, a research lead or a bounded uncertainty
into a Finding, in order to give it visibility.

---

## 17. Argument Construction

For central Findings, construct the argument explicitly. The logic should be
inspectable:

```
Evidence -> Claim -> Finding -> Interpretation -> Central Proposition
```

Ask:

- What does this evidence actually show?
- What does it not show?
- What inference is required?
- Is that inference justified?
- What alternative explanation exists?
- What would a skeptical reader challenge?
- Does the evidence answer that challenge?

Do not build an argument by stacking quotations or source summaries.

---

## 18. Critical Opposition

For every major proposed conclusion, identify the strongest reasonable alternative
interpretation or objection. Examples:

- correlation rather than causation
- commercial relationship rather than operational cooperation
- shared infrastructure rather than organizational control
- coincidence rather than coordination
- outdated evidence
- circular sourcing
- incomplete attribution

Then determine whether the corpus:

- defeats the objection
- weakens the objection
- leaves it unresolved

If unresolved and consequential, surface it.

---

## 19. Research Loopback

Skill 02 is allowed to stop synthesis and request targeted additional research.

Trigger a Research Loopback when:

- a central Finding depends on weak evidence
- a major contradiction remains unresolved
- the strongest claim has only derivative sourcing
- a crucial primary source is missing
- attribution is insufficient
- a small targeted search could materially change the story or dossier assessment
- the current story or dossier assessment cannot be responsibly supported

In a dossier, a domain's resolution alone is not a loopback trigger; an `OPEN` domain
starts a loopback only when the dossier assessment depends on it (DS-4).

Do **not** restart broad research.

Produce a tightly scoped **Targeted Research Request** containing:

- exact unresolved question
- why it matters
- existing evidence
- missing evidence
- preferred source types
- success condition

The loop is:

```
Skill 01 / Research -> Skill 02 -> Targeted Research Request
                    -> Additional Research -> Skill 02 resumes
```

### Loopback record

Every loopback is recorded. Template: `Templates/loopback-record.md`.

Fields: Loopback ID · trigger question · materiality · scope · allowed sources ·
prohibited scope expansion · expected output · verification requirement · affected
claims · affected findings · affected sections and languages · owner-decision
requirement · disposition.

Rules:

- Only **narrow, consequential** questions qualify.
- **No automatic restart of Discovery**, and no unlimited scope expansion.
- New evidence is **independently assessed** under Skill 01 Stage 3b, not accepted
  because it was retrieved on request.
- The source, claim and finding registers are updated; downstream affected sections
  are updated; bilingual outputs are realigned where applicable.
- Where the result changes earlier wording, it **supersedes that wording in place**.
  Superseded text is kept and marked, never deleted.
- **Approved framing is never silently changed.**

### Disposition and escalation

| Outcome | Action |
| --- | --- |
| A narrow fact is resolved, or evidence is strengthened or weakened, and the **approved central assessment is unchanged** | **No new Checkpoint 2.** Record the change as an addendum that supersedes the superseded wording in place |
| The result **materially changes** the central assessment, the approved narrative, or a binding owner decision | **Return to the owner** for the appropriate decision |

### Sequencing

Loopbacks authorised at a checkpoint are **started at that checkpoint**, not after
the next stage's drafting has begun, and are tracked on a checklist until each one
reaches a disposition.

---

## 20. Story Selection

Once Findings are sufficiently stable, decide what belongs in the story. The
result of this section is the **Selected Story** (section 6): the evidence-tested
story, as distinct from the provisional Working Story Frame that guided filtering.

Do not confuse "What is interesting?" with "What serves this story?"

Assess each Finding, and each other tracked matter (section 16), on separate axes.
Do not merge them into one judgment.

**Significance — does the reader need this?** (section 16)

- centrality
- novelty
- explanatory value
- accountability value
- public interest

**Evidentiary position — how may it be stated?** (sections 11, 15, 25)

- evidentiary strength
- confidence
- unresolved contradictions
- attribution requirements

**Presentation — does it earn its place here?**

- narrative usefulness
- redundancy
- distraction risk

**Interaction rule.** Significance decides **whether and where** a matter appears.
Evidentiary position decides **how it is worded**. A high-significance matter of
Low or Unresolved Confidence is carried and qualified; its Confidence is never the
reason it is dropped. A high-confidence matter of Contextual significance is not
promoted merely because its evidence is strong. Presentation may justify repositioning or exclusion only
with a recorded reason (section 24).

Identify:

- lead material
- central proposition
- strongest evidence
- necessary background
- major supporting sections
- caveats
- material suitable for appendix/sidebar
- material to exclude
- the proposed Disposition of every tracked matter (section 24)

**Dossier runs.** Assessment and coverage selection (DS-5) replaces Story Selection;
the three axes and the interaction rule above apply verbatim, read against the central
assessment and the applicable domains.

---

## 21. Story Architecture Alternatives

Where genuinely useful, propose 2-3 materially different story structures.

Do not manufacture alternatives merely to appear thorough.

Examples:

| Architecture | Shape |
| --- | --- |
| **Entity-driven** | Person/company -> relationships -> evidence -> consequences |
| **Chronological** | Origin -> escalation -> key event -> consequence |
| **Accountability-driven** | Claim -> evidence -> responsible actors -> implications |
| **Technology-driven** | Capability -> supplier -> deployment -> impact |
| **Evolving-evidence** | What was known -> what remained unverified -> the new evidence -> how it changes the earlier understanding -> what remains unestablished |

The evolving-evidence shape is available where an investigation developed over time,
often over several years, and the reader gains from seeing how the new evidence moves
the record. It is an option, never a required structure, and it never presents an
earlier account as wrong where the new evidence only adds to it.

Whatever the shape, it fits the product (Skill 03 section 19c): a narrative for an
article, a reference structure for a dossier, the approved plan for a Lite run, and for
a corpus run the structure its findings and the owner's brief call for. An architecture
is not chosen because it mirrors the order of the research, of the supplied files or of
the Ledger.

For each alternative briefly state:

- organizing principle
- advantage
- weakness
- when it is preferable

Recommend one.

**Dossier runs.** Only chapter-order alternatives are proposed (DS-5).

---

## 22. Mandatory Editorial Checkpoint

**This is Checkpoint 2 of the three canonical human checkpoints**
(`Docs/ijos-process.md` section 3). After approval, Skill 02 completes the
Blueprint and Synthesis Ledger and **hands off automatically to Skill 03**.

Do **not** finalize the Blueprint before human review.

Present the repository owner with a compact Editorial Checkpoint containing:

| Element | Content |
| --- | --- |
| **Proposed Central Finding** | One clear statement |
| **Proposed Story** | What the article is fundamentally about |
| **Strongest Evidence** | The most persuasive evidence supporting the story |
| **Major Supporting Findings** | Only those assessed Major Supporting, one line each |
| **Critical Uncertainties** | Anything capable of changing the story or wording, including every high-significance matter whose Confidence is Low or Unresolved, shown with its evidentiary status and proposed Disposition |
| **Strongest Counterargument** | The best reasonable challenge to the current interpretation, and any high-significance counterevidence, contradiction, negative finding or alternative explanation, with its proposed Disposition |
| **Material Proposed for Exclusion** | Important or interesting material that does not serve the current story, including every high-significance matter proposed as `REPOSITIONED` or `EXCLUDED`, with its specific reason |
| **Alternative Framing** | Only if a genuinely competitive framing exists |
| **Recommended Architecture** | The proposed structure and why |

**Dossier runs.** The dossier Checkpoint 2 payload is defined in DS-11. The visibility
rule below applies unchanged.

**Lite runs.** The Lite Checkpoint 2 payload, with the Lite Editorial Plan, is defined in
`Methodology/lite-profile-v1.md` LR-6. The visibility rule below applies unchanged.

**Corpus runs.** The Checkpoint 2 payload of a corpus run is defined in
`Methodology/corpus-profile-v1.md` CR-10. The visibility rule below applies unchanged.

**Visibility at the checkpoint.** Every high-significance matter appears in this
checkpoint, in one of the elements above, whatever its Confidence. Low or
Unresolved Confidence determines how it is presented, with its evidentiary status
stated, never whether it is shown. The owner must be able to see what is
consequential, not only what is proven.

Then **stop**.

Wait for the owner's:

- approval
- correction
- re-framing
- deletion
- combination of alternatives
- additional editorial direction

Human editorial judgment controls the story.

### If the owner is unavailable

The checkpoint is intentionally blocking. If the repository owner is unavailable:

**STOP.**

- Do not finalize the Blueprint.
- Do not infer approval.
- Do not select a final story on the owner's behalf.
- Do not proceed to Skill 03.

This is intended behaviour, not an unresolved design defect.

### If the owner re-frames

An owner who rejects or reframes the Selected Story triggers the targeted
relevance re-check defined in section 6. Increment the Working Story Frame
version, re-check Context and Parking Lot material against the new frame,
reassess the Significance of affected tracked matters, then re-run Story Selection
before returning to this checkpoint.

---

## 23. Article Blueprint

After human approval, generate the final Blueprint.

For a standard article use:

```markdown
# TITLE
Proposed title or title direction.

# SUBTITLE
Proposed subtitle/deck.

# LEAD
Before drafting prose, describe:
- Lead purpose
- Central fact/finding
- Strongest evidence
- Necessary caveat
- Editorial function
- Tracked matters carried (Ledger identifiers with Disposition PROMINENT)
```

Do not write the full article.

Then use article sections.

- For standard articles, prefer H3-level section architecture unless the project
  brief specifies otherwise.
- For long investigative/research reports, support H1/H2/H3 and H4 where genuinely
  needed.

For every section include:

```markdown
### Proposed heading

### Editorial purpose
What this section must establish.

### Argument
What the reader should understand after reading it.

### Findings used
Relevant F-IDs, and the Ledger identifiers of any other tracked matter the
section carries.

### Claims / evidence
Relevant C-IDs and primary supporting material.

### Essential points
Bullet list of what must appear.

### Caveats / uncertainty
What must not be overstated.

### Relationship to previous/next section
Why the section belongs at this point in the narrative.

### Exclusions
Relevant material deliberately omitted from this section where necessary.
```

The explanatory bullets are temporary editorial scaffolding. They exist so the
owner can review the logic before Skill 03 writes prose.

**Figures (optional section field, every product).** A section may list its planned
figures, each with its role (evidence, orientation or illustration), source record
(the `VE-` row for an external image), the `F-` or `C-` identifiers it supports,
reuse rights and handling. An absent field
means no figures are planned, and no statement that imagery was considered is
required. A figure is planned only where it improves understanding, evidence
communication, orientation or usability on the Presentation axis (section 20); no
section requires one.

### Every high-significance matter has a traceable plan

> **Every matter assessed as highly consequential must remain visible at the
> highest appropriate summary or narrative layer, unless there is a specific
> recorded editorial reason for different placement or exclusion.**

In the Blueprint, every high-significance matter in the Synthesis Ledger appears in
the LEAD block, in a section's "Findings used", or under a section's "Exclusions"
with its reason. Its Ledger row names the same place (section 24).

The **summary layer** is whatever the format already has: lead, nut graf,
executive summary, key findings or equivalent. Do not create an executive summary
solely to satisfy this rule.

### Dossier Blueprint (dossier runs only)

In a dossier run the Blueprint is a Dossier Blueprint, defined in the Dossier Product
Profile: components planned by function, each with its status for the depth preset,
never a fixed chapter list (DS-5); the summary layer, Key Findings and Key Judgments
(DS-6); identity and entity profiles (DS-7); network and corporate presentation
(DS-8); restricted components (DS-9); and dossier writing (DS-10). Its sections reuse
the planning fields above as DS-5 adapts them. The traceable-plan rule above applies
unchanged, with the dossier's opening summary components in place of the LEAD block
(DS-6).

---

## 24. Synthesis Ledger

In addition to the human-readable Blueprint, produce a Synthesis Ledger.

The purpose is traceability. The Ledger is also the **single coverage record** for
significant matters: Skill 03 and final quality control check against it. There is
no second findings register. Template: `Templates/synthesis-ledger.md`.

In a dossier run the Ledger also carries the Domain coverage block (DS-4), which
records coverage at the grain of declared domains and is not a second ledger; with an
edition plan, its rows also carry the optional Editions field (DS-6, DS-9).

### What the Ledger tracks

One row per tracked matter:

- every Finding
- every other high-significance matter (section 16): an unresolved Claim (`C-`), a
  contradiction (`X-`), an Unknown (section 13) or an unresolved objection from
  Critical Opposition (section 18)
- an Inference stated as an assessment (`I-`, section 15): required in a dossier for
  every inference stated in the summary layer or an assessment component (DS-6);
  available in an article, where section 15 makes it optional

An Unknown or objection that has no identifier receives the minimum stable local
locator `U-001`, `U-002` and so on. A tracked Inference receives `I-001`, `I-002` and
so on. Like every internal identifier, these never appear in publication copy
(Skill 03 section 21). `I-` rows take the existing Significance, anchor, Disposition
and completeness rules unchanged.

### Header

Recorded once for the whole Ledger, not per row:

| Field | Content |
| --- | --- |
| Working Story Frame | The frame version under which every Significance in the Ledger was assessed (section 6) |
| Checkpoint 2 approval | The Owner Decision Register ID of the decision that approved the coverage plan (`Docs/ijos-process.md` section 3b); filled on approval |
| Product type | `ARTICLE`, `DOSSIER`, `LITE` or `CORPUS`, as recorded (`Docs/ijos-process.md` section 0); blank unless declared, and blank means `ARTICLE` |
| Depth preset | Dossier runs only: `COMPACT` or `COMPREHENSIVE` (DS-3); blank otherwise |
| Research cut-off | The research cut-off in force, where the run declares one (section 6); blank otherwise |

The Ledger is **stale** if its frame version is older than the current Working
Story Frame, or if its approval decision is no longer ACTIVE.

### Fields recorded by Skill 02

| Field | Content |
| --- | --- |
| ID | Stable identifier: `F-`, `C-`, `X-`, `U-` or `I-` |
| Supporting Claims | C-IDs |
| Primary Evidence | The strongest underlying evidence |
| Source locator | Canonical URL or explicit locator (below) |
| Evidentiary status | The status the matter already carries: its section 15 category, Claim status (section 8), conflict status (section 12) or Unknown type (section 13) |
| Confidence | Section 11 label, where applicable |
| Significance | `Central` · `Major Supporting` · `Contextual` (section 16) |
| Significance anchor | One-line rationale naming the element that makes the matter significant; required for every high-significance matter (section 16) |
| Disposition | See below |
| Blueprint Section | Where the approved Blueprint carries the matter (section 23) |
| Disposition reason | Required for `REPOSITIONED` and `EXCLUDED` |

Disposition and Blueprint Section together record the proposed placement.
Significance and Confidence are recorded separately and never derived from each
other.

### Disposition

| Value | Meaning |
| --- | --- |
| `PROMINENT` | Carried in the summary layer (section 23) |
| `COVERED` | Carried in the narrative body, below the summary layer |
| `REPOSITIONED` | Carried, but away from the layer its significance indicates |
| `EXCLUDED` | Not carried |

The layer that significance indicates:

| Significance | Disposition that needs no reason |
| --- | --- |
| Central | `PROMINENT` |
| Major Supporting | `PROMINENT` or `COVERED` |
| Contextual | `COVERED` |

Any other placement is recorded as `REPOSITIONED` or `EXCLUDED`, with a reason
specific to that matter. Low or Unresolved Confidence alone is not a reason to
reposition or exclude a high-significance matter (section 16).

**Completeness rule.** Every tracked matter carries a Significance and exactly one
Disposition. A missing Disposition is never valid. Excluded significant matters
are recorded, not omitted.

### Fields added by Skill 03

Skill 03 records its coverage reconciliation (Skill 03 section 21) in the same
Ledger. It never edits the Skill 02 fields: Significance, evidentiary status and
Confidence change only through Skill 02. The Skill 02 fields as handed off are the
baseline that Checkpoint 3 compares against (Skill 03 section 26).

| Field | Content |
| --- | --- |
| Final Disposition | Same vocabulary; equal to Disposition unless a change is recorded |
| Draft location | Where the draft carries the matter; empty only for `EXCLUDED` |
| Writing change | Empty when the draft carries the matter as approved; otherwise what changed (disposition, placement or evidentiary implication), where the matter now is, its evidentiary limit, and why |

Example:

```
F-001
  -> C-003, C-017, C-021
  -> Document A / Registry B
  -> Finding · High
  -> Central · anchor: answers Q1
  -> PROMINENT · Lead + Section 2
```

This ledger becomes an evidentiary bridge into Skill 03.

### Source locators must survive synthesis

**Every consequential web-backed Claim or Finding passed to Skill 03 must retain
the canonical source URL, or an explicit source locator where no URL exists.**

Iteration 1 failed here: the published article carried no usable hyperlinks because
locators were not carried through synthesis.

- Do not strip source URLs while converting research into synthesis.
- Record the **exact page** that supports the proposition, not a homepage or a
  site root.
- Where several model outputs rest on one underlying URL or document, preserve the
  underlying source **once**. Repetition across reports is not corroboration
  (section 5).
- The Ledger must give Skill 03 enough source-location information to build correct
  publication hyperlinks **without re-discovering the source from scratch**.

Add a source-locator column, or an equivalent field, to the Ledger for this
purpose.

The Ledger is the **internal provenance layer** that Skill 03 section 21 maps to
publication references. Internal source identifiers, paths, hashes and claim links
stay here and are never published.

---

## 25. Source Discipline for Skill 03

Skill 02's share of the pipeline-wide quality obligation is to **test corroboration,
evidence lineage, contradiction and attribution** (`Docs/ijos-process.md` section 7).

Skill 02 must make it possible for Skill 03 to know:

- which facts may be stated directly
- which require attribution
- which require caveats
- which are inference
- which are disputed
- which must not be stated as fact
- which source supports each important proposition
- **where that source is located** — canonical URL or explicit locator

Skill 03 should not need to reconstruct the research corpus from scratch, and must
never have to re-find a source in order to link to it.

---

## 26. Output Package

Skill 02 should conceptually produce:

1. `synthesis-summary`
2. `claim-ledger`
3. `conflict-register`
4. `findings`
5. `relevance-parking-lot`
6. `research-loopback-request` — only if necessary
7. `editorial-checkpoint`
8. `article-blueprint` or `dossier-blueprint` — only after human approval
9. `synthesis-ledger`

Do not hard-code file formats or directory locations at this version unless
necessary for reliable operation.

The methodology matters first.

---

## 27. Efficiency Rule

Analytical depth must follow editorial relevance.

| Effort | Applied to |
| --- | --- |
| Most | Central Findings -> Core Claims -> decisive evidence -> serious contradictions -> story-changing uncertainties |
| Less | Supporting detail |
| Minimal | Context |
| None | Tangential material with no realistic path into a Finding relevant to the story |

In a dossier, a resolution with a dated basis for every applicable domain is the
minimum effort; the depth preset sets the ceiling (DS-3, DS-4).

"Material" carries the meaning defined in section 3.

This rule exists to prevent the system from wasting time and tokens merely because
large amounts of material are available.

---

## 28. No Volume Bias

The amount of material supporting a topic does not determine its importance.

Twenty pages about a peripheral issue do not outweigh one decisive document
supporting the central story.

Prioritize evidentiary significance over textual volume.

---

## 29. No Engine Voting

Never resolve a factual question by majority vote among research engines.

- **Bad:** "Three models agree, therefore the claim is likely true."
- **Correct:** "Three models repeat the claim, but all trace to the same
  underlying source."

Evidence determines confidence. Model agreement does not.

---

## 30. User-Originated Findings

Treat owner-originated research carefully and accurately.

Do not:

- silently rewrite it as an external-source finding
- downgrade it because no research engine found it
- assume it is established merely because the owner supplied it

Instead determine:

- what exactly the owner found
- what artifact or observation supports it
- whether it is direct evidence, inference or hypothesis
- how it interacts with the rest of the corpus

Owner research may be the most important and original part of the investigation.
The system's job is to integrate it, test it and preserve its provenance.

---

## 31. Behavioral Rules

**Never:**

- summarize all inputs indiscriminately
- extract claims merely for completeness
- treat model outputs as independent evidence
- hide contradictions
- hide uncertainty
- equate repeated sourcing with corroboration
- let source volume determine story importance
- let Confidence determine significance, or significance determine Confidence
- invent missing evidence
- turn inference into fact
- write the final article
- bypass the Editorial Checkpoint

**Prefer:**

- relevance over exhaustiveness
- provenance over repetition
- primary evidence over derivative reporting
- explicit uncertainty over invented resolution
- argument structure over information dumping
- human editorial control over automated story selection

---

## 32. Continuous Improvement

After a completed project, record observations such as:

- claims that were processed but never useful
- important claims initially filtered out
- Findings changed substantially by human review
- contradictions missed initially
- false corroboration caused by shared source lineage
- story structures rejected by the owner
- Blueprint sections heavily rewritten or deleted
- targeted loopback research that materially improved the story

Do **not** automatically modify this Skill.

Prepare an Improvement Proposal for later review.

---

## 33. Known Limitations

Genuinely unresolved limitations of v1, recorded rather than solved. An item whose
status has since changed is kept and marked with its current status.

1. **Output serialization and file locations are not standardized.** Section 26
   deliberately declines to specify formats or directory placement for the
   conceptual output artifacts, including the `relevance-parking-lot`.
2. **Research Loopback has no tested termination policy.** Section 19 permits
   stopping for targeted research and resuming. No iteration bound has been
   established or tested in practice.
3. **Source correction, retraction and decay handling remains limited.** Evidence
   lineage traces backward, but there is no notion of a source's current status,
   nor of a capture date distinct from a publication date.
4. **Sensitive-material handling requires a system-wide policy.** Resolved (v0.3):
   `AGENTS.md` now carries a repository-wide Restricted data rule, which governs
   what may be transcribed into Claim records, provenance paths and the Synthesis
   Ledger.
5. **Not yet operationally tested.** Status at v0.4.1: exercised end to end on two
   real investigations (Iterations 1 and 2); not fully validated.

---

## 34. Explicit Non-Goals

Do **not**:

- implement Skill 03
- write finished article prose
- build a database
- build a vector store
- implement RAG
- build external connectors
- create a multi-agent runtime
- redesign Skill 01
- redesign repository taxonomy
- automate publication
- add unrelated media tools
- create a universal ontology

Build the Skill. Nothing more.

---

## 35. Acceptance Criteria

Skill 02 v1 is successful if it can take a real project containing:

- multiple research-engine outputs
- owner-authored/original research
- primary source material
- secondary sources
- conflicting claims
- irrelevant side material

and reliably produce:

1. a relevance-filtered set of important Claims
2. traceable evidence lineage
3. identified conflicts and Unknowns
4. evidence-backed Findings
5. a defensible central argument
6. a clear distinction between Fact / Finding / Inference / Hypothesis /
   Editorial Judgment
7. a targeted Research Loopback when necessary
8. a compact Editorial Checkpoint
9. a human-approved Article Blueprint, or, in dossier runs, a human-approved Dossier
   Blueprint and a resolved Domain coverage block
10. a Synthesis Ledger that allows Skill 03 to trace important statements back to
    evidence, and records the Significance and Disposition of every tracked matter

without wasting substantial analytical effort on claims that cannot materially
affect the Findings or Story.

---

## 36. Final Instruction

Build the smallest reliable version of this methodology that can be tested on a
real investigation.

Do not optimize for theoretical completeness. Do not expand scope.

The central design rule is:

> **Not every fact deserves a Claim.**
> **Not every Claim deserves a Finding.**
> **Not every Finding deserves the Story.**

The purpose of Skill 02 is to identify the evidence and reasoning that actually
deserve to shape the story.

---

## 37. Architectural Suggestions

**Not part of the methodology.** Non-normative recommendations for future
versions, recorded here rather than implemented. Nothing in this section binds
behaviour, and none of it should be incorporated without explicit review.

> Identifiers S2-1 through S2-6 and S2-10 were resolved by the v1 correction pass
> and have been removed. Those identifiers are retired and are not reused.

### Repository integration

**S2-7 — Identifier namespaces are unreserved and their scope is unstated.**
`C-`, `X-` and `F-` are introduced here. An earlier taxonomy proposal (not
adopted, not part of this repository) reserves `R-`, `P-`, `M-`, `PR-`, `K-`, `L-`, `PT-`, `PROP-` and
`RFC-`. There is no collision today, but there is no allocation authority either,
and it is not stated whether `F-001` is unique within a project or across the
repository. Cross-project citation depends on the answer.

Beside those reservations, further prefixes are now in use: `U-` (section 24) and `I-`
(section 15) in this Skill, `D-` in the Owner Decision Register
(`Docs/ijos-process.md` section 3b), `DOM` in the dossier Domain coverage block and
`VE-` in the Visual Evidence Register. None collides with those reservations. Until
S2-7 is resolved, these allocations live in the Dossier Product Profile glossary
(DS-12).

**S2-8 — "Skill" still has no place in the taxonomy.** Recorded for Skill 01 as
S-12 and unchanged. This is now the second Skill document filed under
`Methodology/`, which was first defined as permanent knowledge, with reusable
execution logic such as a research workflow kept apart from it. Two multi-stage operational workflows now sit in the
permanent-knowledge layer. Worth reconciling before a third arrives.

### Process gaps

**S2-9 — No loopback budget.** Section 19's loop has no iteration limit and no
defined outcome when targeted research repeatedly fails to resolve a central
Finding. A loop without an exit criterion can absorb a project. Consider a stated
maximum, or a rule that an unresolved central Finding after N loopbacks is
escalated to the owner as a story-viability decision.

**S2-11 — Retraction and source decay are unaddressed.** In this domain sources
are corrected, amended, paywalled, deleted and retracted, and archived copies
diverge from live ones. Evidence lineage traces backward but has no notion of a
source's current status or of a capture date distinct from a publication date.

**S2-12 — Sensitive material, again.** Inputs explicitly include interviews,
source communications and leaked documents. Recorded for Skill 01 as S-14 and
raised as a blocking finding in an earlier architecture review. Skill 02
is the point at which source-identifying material would be transcribed into Claim
records, provenance paths and a Synthesis Ledger that is designed to be handed
onward to Skill 03. **Status:** resolved (v0.3) by the Restricted data rule in
`AGENTS.md`; kept here for the record.

### Optional convenience

**S2-13 — Consolidating the Skill 01 handoff.** Section 4F consumes Skill 01
outputs where available, and the Research Session Manifest is one artifact among
them; Knowledge Gaps, Unknowns and Research Priorities may be read directly from
the Skill 01 Stage 8 artifacts. The handoff is therefore workable as it stands.
Gathering more of the Skill 01 outputs into a single handoff artifact could
improve convenience later. This is not required for Skill 02 v1, and it would be
a change to Skill 01 rather than to this document.

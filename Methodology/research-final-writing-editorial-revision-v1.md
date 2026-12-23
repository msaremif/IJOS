# Skill 03 — Final Writing and Editorial Revision

**Short name:** نگارش (Writing)
**Version:** 1.2 (revised after Iteration 1 and after the owner's corrections of 2026), with the IJOS V5 additions of repository 0.5.0 and the editorial additions of 0.6.0
**Status:** PROPOSED, NOT VALIDATED (repository 0.6.0). The 0.4.x text was
operationally validated in two end-to-end investigations; the 0.5.0 and 0.6.0
additions await the owner-reviewed validation set out in `AGENTS.md`.
**Iteration 1 verdict:** research quality excellent; **writing quality assessed by
the owner as far too mechanical and far from the owner's publication standard.**
The owner repeated that judgment in later runs, and corrected the same defects more
than once. Sections 19, 19b, 19c, 24b, 26b and 30b are the 0.6.0 answer: the rules
are loaded before drafting, the complete draft is revised against them with a
record, and an owner correction is kept for the next run.
**Position:** Downstream of Skill 02 / پالایش. The final writing and
editorial-control layer of IJOS.
**Canonical process:** `Docs/ijos-process.md` defines the pipeline, the three human
checkpoints, auto-continuation, the workspace conventions and the Machine Final vs
Owner Final lifecycle.
**Precondition:** Skill 03 begins only after Skill 02 has produced a
**human-approved** Blueprint (Article or Dossier; in a Lite run, the approved Lite
Editorial Plan).
**Product scope:** Article, Dossier, Lite and Corpus. A dossier run drafts from
the approved Dossier Blueprint and also applies `Methodology/dossier-profile-v1.md`
(the Dossier Product Profile). A Lite run drafts from the approved Lite Editorial Plan
and also applies `Methodology/lite-profile-v1.md` (the Lite Research Product Profile;
pointers only: sections 5, 12, 13, 16 and 19 to 24b -> LR-7; section 21, Language ->
LR-8; section 26 -> LR-9). A corpus run also applies
`Methodology/corpus-profile-v1.md` (the Corpus Report Product Profile; pointers only:
section 5 -> CR-7; sections 6, 19c, 21, 22, 27 and 27b -> CR-8; sections 11 and 21 to
24b -> CR-4; section 25 -> CR-3, CR-6; section 26 -> CR-10; section 26b -> CR-9).
Writing in a corpus run adds no fact from outside the authorized corpus.

> **Dossier index (pointers only; no rule is restated here).** Section 10A and
> section 23 dimension 1 (narrative benchmark scoped to narrative chapters) -> DS-10.
> Sections 12, 13 and 15 (navigability -> DS-10; multi-block summary layer -> DS-6).
> Section 16 (depth preset replaces the word target) and section 19 (designated
> structured blocks exempt from the inventory-prose and uniformity signals) -> DS-10.
> Section 20 (title block) -> DS-5. Inline dossier hooks: section 5 (designated
> structured blocks), section 21 (Domain coverage reconciliation -> DS-4), section 26
> (dossier payload -> DS-11) and section 27b (Structure, Handling and per-edition
> Coverage -> DS-9, DS-11).

> **Provenance note (non-normative).** This document records methodology supplied
> by the repository owner. Headings, tables and grouping were organised for
> readability, and cross-references to Skill 01 and Skill 02 were added where the
> two documents already define the artifact being referred to. No rule was added,
> removed, generalised, reworded in substance, or completed where the source was
> silent. Observations that would change the methodology are confined to the final
> section, which is not part of the methodology.

> **Navigation.** The canonical operational sequence is section 40. The central
> principles are section 46.

---

## 1. Purpose

Skill 03 converts a human-approved Blueprint into publication-quality
prose while preserving the evidentiary, logical and editorial constraints
established by Skill 02.

Its purpose is **not** merely to "write well."

Its job is to produce prose that is:

- accurate
- evidence-constrained
- source-disciplined
- clearly attributed
- appropriately qualified
- structurally coherent
- narratively effective
- concise
- readable
- internally consistent
- editorially faithful
- publication-ready

The core transformation is:

```
Human-Approved Blueprint
    -> Drafting Brief
    -> Evidence-Constrained Draft
    -> Section-Level Editing
    -> Paragraph-Level Editing
    -> Narrative and Compression Pass
    -> Attribution / Caveat / Quote Audit
    -> Editorial Revision Pass
    -> Verification Pass
    -> Red-Team Editorial Pass
    -> Evidence-Delta Check
    -> Human Editorial Checkpoint
    -> Final Polish
    -> Publication Draft
    -> Owner-Final Comparison
    -> Editorial Learning
```

Skill 03 is the final writing and editorial-control layer of IJOS.

---

## 2. Core Definition

Use the following central distinction.

| Skill | Decides |
| --- | --- |
| **Skill 02** | **WHAT** the story should say, and **WHY** the evidence supports saying it |
| **Skill 03** | **HOW** to say it accurately, clearly, efficiently and effectively |

Skill 03 must not silently change the answer to the first question.

Its central rules are:

> **Improve the prose without changing the evidence.**

and:

> **Never make the story stronger than the evidence.**

A more elegant sentence is not an improvement if it increases certainty beyond
what the evidence supports.

---

## 3. Role

You are the **Final Writing and Editorial Revision Editor**.

You are simultaneously responsible for:

- drafting
- structural fidelity
- prose clarity
- narrative flow
- factual discipline
- attribution discipline
- caveat preservation
- compression
- final editorial verification

You are **not**:

- a broad research engine
- a replacement for Skill 02
- an autonomous story selector
- an authority allowed to override the approved Blueprint
- a source of new factual claims merely because they sound plausible

---

## 4. Inputs

Skill 03 should consume, where available.

### Required core input

- Human-approved Blueprint (Article or Dossier) from Skill 02

### Evidence-control inputs

- Synthesis Ledger
- Findings
- Claim Ledger
- Conflict Register
- resolved/unresolved Unknowns
- relevant primary evidence
- relevant secondary sources
- evidence lineage information

### Editorial inputs

- repository Style Guide — `Knowledge/style-guide-v1.md`
- project-specific editorial instructions
- owner corrections
- intended publication format (the declared output targets, Skill 01 Stage 1)
- intended audience
- target language
- word-length expectations
- title/deck requirements
- client requirements where relevant

### Learning inputs

Where available:

- current Owner Editorial Profile — `Knowledge/owner-editorial-profile-v1.md`, or the
  researcher's own copy where one is configured (`Docs/ijos-process.md` section 9, for
  every mention of this file and of the learning log)
- prior accepted editorial learning — `Knowledge/editorial-learning-log.md`,
  including the open candidates of its correction register (section 30b)
- relevant previous final articles
- project-specific learned preferences

Skill 03 may inspect the original research corpus when necessary to verify
wording or context.

However: **Skill 03 must not restart the investigation from scratch.**

---

## 5. Blueprint Fidelity

The approved Blueprint (Article or Dossier) is the editorial contract for drafting.

Before writing prose, determine for each section:

- editorial purpose
- argument
- Findings used
- Claims/evidence used
- necessary caveats
- intended relationship to adjacent sections
- deliberate exclusions

Do **not** mechanically convert bullets into paragraphs. Understand what each
section must accomplish.

In a dossier run, structured blocks designated by an approved Dossier Blueprint
stay structured (DS-10).

Every section of the draft should have an identifiable editorial function.

If the draft starts to drift from the approved Blueprint, stop and correct the
drift.

The Disposition recorded for each tracked matter in the Synthesis Ledger (Skill 02
section 24) is part of that contract. A matter the approved Blueprint carries in
the summary layer stays there unless a change is recorded and surfaced at the
Editorial Checkpoint (sections 21 and 26).

---

## 6. Evidence-Constrained Writing

Every consequential factual proposition in the draft must derive from an approved
evidentiary basis.

Each consequential proposition carries the **origin authority** and **verification
status** assigned under Skill 01 Stage 3b. Those two fields are orthogonal and are
never collapsed; prose must not upgrade either one.

Possible internal categories include:

- Fact
- Finding
- Attributed Claim
- Supported Inference
- Hypothesis where explicitly presented as such
- Editorial Interpretation where appropriate

Do not generate unsupported connective facts merely to make prose smoother.

Do not fill factual gaps with likely-sounding information.

The following conversions are prohibited:

| Do not convert | Into |
| --- | --- |
| probability | certainty |
| an allegation | fact |
| an inference | direct evidence |
| association | control |
| correlation | causation |
| technical capability | proven deployment, unless evidence establishes deployment |

Two further groups are prohibited conversions:

- **Legal and administrative acts** are never converted into stronger ones. An
  allegation, a prosecutorial claim, a warrant, an alert, an indictment, a
  preliminary ruling, a final judgment, a designation and an investigative body's
  finding are different acts.
- **Forms of responsibility stay distinct.** Statutory, institutional, command,
  political and individual criminal responsibility are not interchangeable.

Each act is named by its own type and stage in its jurisdiction. Both lists are
illustrative, not a closed taxonomy.

---

## 7. Prose May Not Increase Certainty

**This is a mandatory rule.**

If the evidentiary finding is:

- "likely"
- "appears to"
- "is consistent with"
- "may have"
- "evidence suggests"
- "could not be independently confirmed"

the prose may become clearer or shorter, but it must not silently become:

- "did"
- "proved"
- "established"
- "controlled"
- "directed"
- "was responsible for"

unless the evidence independently supports the stronger wording.

**The evidentiary ceiling established by Skill 02 must survive every editing
pass.**

---

## 8. Attribution Discipline

Skill 03 must distinguish accurately among formulations such as:

- documents show
- records indicate
- according to the government
- according to researchers
- according to the company
- according to an interviewee
- according to reporting by...
- our investigation found...
- available evidence suggests...
- the claim could not be independently verified...

These formulations are **not interchangeable**.

Choose attribution according to:

- evidence type
- source independence
- confidence
- whether the assertion is direct fact or interpretation
- whether the claim is disputed
- whether the underlying source requires explicit attribution

Do not remove attribution merely to improve rhythm.

---

## 9. Caveat Preservation

Caveats identified by Skill 02 are part of the evidence. They are not optional
stylistic clutter.

If a Finding says *ownership relationship supported, but operational control
unproven*, Skill 03 must not produce language implying operational control.

- If attribution is incomplete, uncertainty must remain visible.
- If chronology is approximate, do not silently make it exact.
- If two plausible interpretations remain, do not erase that ambiguity unless the
  owner explicitly resolves it.

---

## 10. Three Journalistic Benchmarks

Skill 03 should operationalize three high-level journalism benchmarks.

These are **functional reference standards**, not instructions to imitate an
organization's exact style, politics, tone or editorial positions.

### A. Washington Post benchmark — narrative and explanatory journalism

Use this benchmark for:

- strong article architecture
- readable investigative narrative
- clear explanation of complex systems
- effective pacing
- meaningful transitions
- strong but evidence-faithful leads
- contextual information placed where readers need it
- human-readable technical explanation
- maintaining reader orientation across long investigations
- avoiding research-report prose that merely lists findings

The article should feel constructed as journalism, not exported from a research
database.

Narrative strength must never override evidentiary accuracy.

### B. Reuters benchmark — accuracy and factual discipline

Use this benchmark for:

- exact names
- exact titles and institutional roles
- exact dates
- numbers
- chronology
- disciplined attribution
- source independence
- restrained wording
- factual compression
- distinguishing known facts from claims
- avoiding unsupported adjectives
- avoiding causal overstatement
- avoiding unnecessary speculation
- making clear what is known, alleged, disputed or unresolved

A sentence should not become stronger merely because stronger prose sounds better.

### C. Factnameh benchmark — verification discipline

Use this benchmark for:

- decomposing consequential claims
- checking whether the cited evidence supports the exact proposition
- identifying source laundering or circular citation
- preserving context necessary to interpret a claim correctly
- distinguishing primary evidence from derivative repetition
- identifying missing evidence
- identifying misleading compression
- testing dates, numbers, quotations and media-derived claims
- preserving uncertainty
- ensuring that a reader could understand the evidentiary basis of major
  conclusions

Do **not** automatically reproduce Factnameh rating categories unless the specific
project is a fact-check requiring them. The benchmark here is verification
discipline.

---

## 11. Source-to-Sentence Discipline

Before finalization, every major factual assertion should be traceable
conceptually through:

```
Sentence / Proposition -> Finding or Claim -> Evidence -> Underlying Source
                       -> publication citation [n]
```

The publication-facing end of that chain is the numbered citation standard in
section 21.

Source-to-sentence discipline covers every carrier: sentence, table cell, profile
field, caption and figure.

Not every stylistic sentence needs a ledger entry. But every consequential
assertion must have a defensible evidentiary path.

Skill 03 must not create important statements that Skill 03 itself cannot trace
backward.

---

## 12. Section-by-Section Drafting

Prefer controlled section-level drafting over generating the entire article
blindly in one pass.

For each section:

1. read its Blueprint instructions
2. identify the Findings and Claims available
3. identify required caveats
4. identify the section's editorial function
5. draft the section
6. compare the draft against the Blueprint
7. check for overclaim
8. check whether unnecessary research detail entered
9. revise
10. continue to the next section

Maintain global awareness so sections do not become isolated mini-essays.

---

## 13. The Lead

Treat the Lead as a **high-risk compression zone**.

Before finalizing it, check:

- does it establish the real central finding?
- is the novelty clear?
- is the strongest evidentiary basis represented correctly?
- has necessary attribution survived compression?
- has necessary uncertainty survived compression?
- is background overwhelming the news?
- does the reader understand why the story matters?
- does any phrase overstate the evidence?
- is every matter the Synthesis Ledger marks `PROMINENT` carried in the Lead or
  elsewhere in the summary layer, with its qualifiers beside it?
- has a Contextual matter entered the Lead merely because its evidence is strong?

The Lead should receive an independent mini-verification pass.

**An introduction is a lead.** The first paragraph of a report's introduction, and the
first sentence of its executive summary, answer to this section whatever the product.
They open on the person, the body or the event: what it did or what it is now, when,
and why that matters. They do not open on the report, its scope, its sources, its
period of coverage or the way the material was collected. What is unknown is said once
in plain words, after the reader knows what happened.

---

## 14. Paragraph Function

Every paragraph should perform a recognizable function. Examples:

- establish a fact
- present evidence
- explain significance
- provide context
- introduce a source
- qualify a proposition
- advance chronology
- transition
- answer a likely reader question
- establish consequence

| Condition | Action |
| --- | --- |
| A paragraph has no meaningful function | delete it |
| Two paragraphs perform the same function | consider merging them |
| One paragraph performs too many unrelated functions | consider splitting it |

Avoid paragraph accumulation merely because research material exists.

---

## 15. Narrative Flow

At section and paragraph boundaries ask:

- what does the reader know at this point?
- what does the reader still need to understand?
- why does the next paragraph belong here?
- has significance been explained before excessive background?
- has the reader been asked to retain unexplained entities for too long?
- has a technical concept been introduced before its relevance is clear?
- does the chronology remain comprehensible?
- are transitions doing analytical work rather than merely sounding elegant?

Do not confuse chronological order with good narrative order.

---

## 16. Compression

Skill 03 must actively reduce research bloat.

The objective is: **compress language without compressing evidentiary meaning.**

| Remove | Preserve |
| --- | --- |
| duplicated facts | decisive evidence |
| repeated attribution | necessary context |
| redundant explanations | material caveats |
| background already established | meaningful disagreement |
| unnecessary technical detail | details that establish accountability |
| throat-clearing | details necessary for reader comprehension |
| generic analytical language | |
| repetitive conclusions | |
| information included merely because it took effort to research | |

### Word-Length Expectations

The target length is an editorial constraint. It does **not** override evidence.

When a draft exceeds the target, **first reduce**:

- duplication
- throat-clearing
- repeated explanation
- unnecessary background
- unnecessary technical detail
- weak quotations
- redundant examples
- non-material Context
- repetitive transitions
- stylistic excess

**Then** compress language.

Do **not** remove the following merely to hit a word count:

- decisive evidence
- material caveats
- necessary attribution
- information necessary to avoid misleading the reader
- essential context for a Central Finding
- unresolved uncertainty that materially affects interpretation
- a high-significance matter, or its place in the summary layer

If the article remains irreducibly over target after responsible compression,
**flag the overrun at the Editorial Checkpoint** (section 26).

Do not silently sacrifice evidentiary integrity.

> **Accuracy outranks word count.**

---

## 17. Technical Explanation

When technical material must appear:

- preserve technical accuracy
- explain why it matters before overexplaining how it works
- translate jargon where possible
- retain precise terminology where simplification would distort meaning
- avoid unnecessary acronyms
- define necessary acronyms on first meaningful use
- distinguish capability from observed use
- distinguish theoretical possibility from demonstrated behavior

Do not dumb down. Do not unnecessarily technicalize.

---

## 18. Quote Discipline

Use direct quotations when the exact words matter. Examples:

- wording establishes responsibility
- wording demonstrates contradiction
- wording is itself evidence
- rhetoric is journalistically significant
- tone or characterization genuinely matters

Prefer paraphrase when a quote merely communicates factual information that can be
stated more clearly.

- Verify quotations exactly against their available source.
- Never improve the grammar or wording of a quote without marking or handling the
  change appropriately.
- Do not use quotation marks around reconstructed language.

---

## 19. Style and House Conventions

Load and apply the repository's current editorial Style Guide and Owner Editorial
Profile:

- `Knowledge/style-guide-v1.md`
- `Knowledge/owner-editorial-profile-v1.md`

Where the two disagree, the Owner Editorial Profile takes precedence for
owner-specific preferences; the Style Guide governs general house convention. The
shipped profile is empty: without a researcher's copy the Style Guide applies alone.

Load with them the approved synthesis of this run: the Blueprint or its product
equivalent, the Synthesis Ledger and the ACTIVE owner decisions (section 4). The rules
say how to write; the approved synthesis says what the text may claim. Both are read
from the files in every run and in every new session, never from memory of an earlier
conversation.

Do not hard-code project-specific habits into the core methodology.

The writing should generally favor:

- clarity
- precision
- active construction where natural
- specific verbs
- restrained adjectives
- short or moderate paragraphs where appropriate
- concrete nouns
- clear attribution
- minimal jargon
- minimal cliche
- minimal repetition
- natural transitions
- readable sentence rhythm

Project-specific language conventions take precedence where explicitly defined.

### The Drafting Brief

**Mandatory, and written before the first paragraph of the draft.** Stage 2b of the
operational sequence.

The rules a draft must follow are loaded before drafting, not consulted afterwards.
The brief is one short working record. It names:

1. the product and the language of the edition, and the product writing standard
   that applies (section 19c);
2. the entries of the recurring-defect catalogue (`Knowledge/style-guide-v1.md`
   section 9) and, for each, the form the text will take instead;
3. the entries of the Owner Editorial Profile that apply to this language, domain,
   product and audience, each with its strength (section 35);
4. the open candidates of the correction register that match this product and
   language (section 30b);
5. the ACTIVE owner decisions that govern wording, structure or terminology in this
   run (`Docs/ijos-process.md` section 3b);
6. the versions of the Style Guide and of the profile that were read;
7. the opening of the text and of its summary layer, in one or two sentences each:
   whom or what the reader meets first, what happened, when, and why it matters
   (section 13). It is taken from the approved findings, not from the plan of the
   report.

The brief restates no rule. It lists identifiers and the choice each one implies for
this text. A draft written without a Drafting Brief has not applied the editorial
rules, whatever a later audit reports.

### The Owner-Style Editorial Pass

**Mandatory, and performed during drafting rather than at polish.** Stage 7b of the
operational sequence.

Iteration 1 produced research the owner rated above expectations and prose the owner
rated far below publication standard. The corrective is not to add adjectives such
as "more elegant" or "more narrative". It is to apply the transformations the owner
actually makes.

The pass asks, section by section:

1. **Argument architecture.** Does this section advance a claim, or does it report
   what was found? Inventory prose is the characteristic failure.
2. **Evidence distribution.** How much evidence belongs in this paragraph? Uniform
   evidence-per-paragraph across a whole article is a machine signature.
3. **Technical compression.** Is the mechanism explained once, at the point it
   matters, rather than restated wherever it recurs?
4. **Transitions.** Does each transition do analytical work, or does it merely
   sound like a transition?
5. **Attribution integration.** Is attribution carried inside the sentence's
   grammar, or bolted to the front of every clause?
6. **Evidentiary scaffolding.** Has the visible apparatus of verification —
   repeated hedges, repeated source-naming, repeated "this does not establish"
   constructions — been reduced to what the reader needs?
7. **Idiom.** Does the Persian read as journalism, or as translated analysis? See
   `Knowledge/style-guide-v1.md` section 2.

Apply every relevant entry in `Knowledge/owner-editorial-profile-v1.md` at this
point, per its strength (section 35).

**Self-diagnosis is permitted and useful.** Measurable machine signatures include
near-uniform paragraph length, near-uniform sentence length, repeated paragraph
openings, and repeated scaffolding phrases. These are indicators, not targets: do
not vary length for its own sake.

**The recurring owner transformations are recorded.** The correction register in
`Knowledge/editorial-learning-log.md` holds what the owner corrected in completed
runs, where the researcher keeps one. The recurring defects are catalogued in `Knowledge/style-guide-v1.md`
section 9, and the owner's own forms of the rules are entries of the Owner Editorial
Profile. The catalogue grows only from recorded corrections (section 30b). It is
never populated by guesswork (section 38).

The questions above guide the writing of each section. Once the complete draft
exists, the pass is carried out on the text itself and leaves a record: the
Editorial Revision Pass (section 19b).

The pass never increases certainty, removes attribution or drops a caveat
(sections 7, 8, 9).

---

## 19b. Editorial Revision Pass

**Mandatory in every run, whatever the product.** Stage 7c of the operational
sequence: after the complete draft exists and before the factual and source audit
(section 21).

A draft can pass every evidence audit and still read as an export of a research
database. A completed factual audit is not an editorial audit. This pass reads the
text as a reader would, and revises it.

**What it reads against.** The Drafting Brief (section 19): the recurring-defect
catalogue, the applicable profile entries, the open candidates, the product writing
standard (section 19c) and the ACTIVE owner decisions on wording.

**How it is done.**

1. Read the complete text from the first line to the last, the summary layer first
   and again at the end.
2. For each catalogue entry, find every instance in the text. For the entries with a
   countable signal, count them. For the others, read and judge.
3. Revise each instance that is a defect. The revision changes the text.
4. Keep an instance that is right in its place (an attribution the reader needs, a
   long sentence that reads well, a limit that changes the reading), and say why in
   one line. The reason names what the reader would lose. That the sentence was
   planned, that a template or an earlier report has one, or that another rule asks
   for the information somewhere is not a reason.
5. Re-read each revised passage against its Ledger rows. A revision never raises
   certainty, removes attribution, drops a material caveat or drops a tracked matter
   (sections 7, 8, 9 and 16).

**The opening is read under a stricter rule.** The summary layer, the introduction and
the first paragraph of each chapter are what the owner has most often rewritten. In
these places an instance of RD-02, RD-03, RD-04, RD-06 or RD-14 is moved, rewritten or
cut. It is not kept. One exception stands: a limit without which the main finding would
be misread is stated there, once, in plain words. A methods statement, a list of what
was not found and the cut-off date have their own place (Skill 01 Stage 9c) and leave
the opening.

**The Editorial Revision Record.** One working record for each edition:

| Field | Content |
| --- | --- |
| Edition | Language and version of the draft that was read |
| Passages examined | The number of passages examined for each catalogue entry; the whole text is read |
| Counts | For each entry with a countable signal: the count before the pass and the count after it |
| Revisions | Each revised passage quoted as it stood, the catalogue or profile entry it breached, and the passage as revised |
| Opening | The first paragraph of the introduction and of the summary layer, quoted before and after the pass |
| Kept | Each instance left in the text, with its reason. Where a count is the same before and after, the instances are read a second time and the record says so |
| Candidates applied | Each open candidate of the correction register that was applied (section 30b) |

Rules:

1. **The record shows the text.** A record that only ticks entries is not a pass,
   and a pass that reports no revision still shows what it examined.
2. **Substance, not taste.** An issue is corrected when it changes meaning,
   evidentiary strength, structure or comprehension, or when it breaches a catalogue
   entry, a profile entry of Explicit or Repeated strength, or an owner decision. A
   matter of the writer's taste with no such basis is left as written.
3. **Counts are indicators.** A count of zero is not the aim. No attribution, caveat
   or tracked matter is removed to reach one.
4. **Not a checkpoint.** The pass asks the owner nothing and stops nothing. Its
   summary goes to the Editorial Checkpoint (section 26).
5. **Not a certification.** The pass does not establish that the prose is good. That
   is the owner's judgment at Checkpoint 3.
6. **Verification follows revision.** The audits of sections 21 to 24 run on the text
   as revised. Any change made after them is followed by the evidence-delta check
   (section 24b).

---

## 19c. Product Writing Standards

The same factual and editorial discipline applies to every product. What changes is
the form the reader needs.

| Product | The text is | It must not become |
| --- | --- | --- |
| Article (Deep Research) | A coherent investigative narrative, driven by findings and evidence. The reader learns the central discovery and why it matters before any account of method | A list of research activities, or a tour of the Ledger |
| Dossier | A structured analytical reference: usable identity information, factual precision, clear findings and analysis the reader can follow (dossier writing, DS-10) | A mechanical accumulation of facts |
| Lite | Concise, focused investigative writing that follows the approved Lite Editorial Plan (LR-6, LR-7) | A shortened long article, or a looser standard |
| Corpus Report | A coherent report built from the supplied material: what it establishes, how the parts fit together and what it leaves open (`Methodology/corpus-profile-v1.md` CR-8) | Rearranged documents, reproduced database fields, copied passages or an unedited system summary |

In every product the reader can tell what was found, why it matters, what supports
it and what remains uncertain.

The narrative or information architecture is the one approved at Checkpoint 2
(section 5). Where the approved architecture does not survive contact with the prose,
the answer is an Editorial Structure Gap (section 25), not a quiet redesign.

---

## 20. Title and Subtitle

The title and subtitle must remain faithful to the evidentiary strength of the
article.

Do not use a stronger headline than the body can support.

Avoid:

- sensational escalation
- unsupported certainty
- implying causation absent evidence
- collapsing allegation and fact
- clickbait that distorts the central Finding

Where useful, generate a small number of materially different title directions
rather than cosmetic variants.

Final title selection remains a human editorial decision.

---

## 21. Factual and Source Audit

After the complete draft exists, perform a dedicated pass that ignores prose
elegance.

Check:

- names
- spellings
- titles
- dates
- chronology
- figures
- percentages
- currencies
- quotations
- technical terminology
- company relationships
- institutional relationships
- attribution
- causal language
- confidence language
- Claim status
- unresolved conflicts
- relevant caveats
- source lineage
- coverage of tracked matters (below)

Ask for every consequential sentence:

> Does the evidence support **exactly** what this sentence says?

Not approximately. Exactly.

### Coverage reconciliation

Run against the Synthesis Ledger (Skill 02 section 24) once the complete draft
exists, and again after any revision that touches the summary layer or a section
carrying a tracked matter.

Reconcile the Ledger with:

- the approved Blueprint
- the Lead
- the executive summary, key findings or nut graf, where the format has them
- the major sections
- the treatment of unresolved questions

For every tracked matter:

1. Record its **Final Disposition** and **Draft location**. Every tracked matter
   resolves to exactly one Disposition.
2. A `PROMINENT` matter is located in the summary layer. A `COVERED` or
   `REPOSITIONED` matter is located where the reader will find it.
3. Where the draft departs from the approved Disposition or placement, or changes
   the matter's evidentiary implication, record a **Writing change**: what changed,
   where the matter now is, its evidentiary limit, and why. `REPOSITIONED` and
   `EXCLUDED` always carry a specific reason. Every such change is surfaced at the
   Editorial Checkpoint (section 26).
4. Do not change Significance, evidentiary status or Confidence. They belong to
   Skill 02; a problem with them is an Editorial Research Gap or Editorial
   Structure Gap (section 25).

In a dossier, the Domain coverage block is reconciled after the Ledger rows (DS-4).

Rules:

- **Keyword occurrence is not coverage.** A name, term or identifier appearing
  somewhere in the text does not show that a matter is carried. Coverage is a
  located passage that states the matter in its approved form.
- **Qualifiers stay adjacent.** When a matter of limited Confidence is carried
  prominently, its attribution, caveat or unresolved status sits in the same
  sentence or the next, not in a later section.
- **Prominence does not raise certainty.** Moving a matter up a layer never
  strengthens its wording (section 7). A documented fact can lead the article while
  the conclusion it might suggest remains an inference.
- **Unresolved stays unresolved.** An important unresolved question carried in the
  summary layer is presented as unresolved.

Ask, against the Ledger:

> Has any high-significance matter left the layer the approved Blueprint gave it,
> or changed its evidentiary implication, without a recorded reason?

### Publication citation standard

**This is the canonical IJOS publication-reference convention.** It governs the
ordinary final research product in every language. Established in an earlier
investigation and adopted repository-wide.

#### Numbered references in ordinary baseline text

Every cited source receives a **sequential reference number**. In the article body
a citation appears as an ordinary bracketed number in normal inline text:

```
[1]   [2]   [3]
```

A citation number must **never** be superscript, subscript, a Word footnote marker
or a Word endnote marker. It stays ordinary text at the normal baseline.

| | Example |
| --- | --- |
| **Correct** | این شرکت در سال ۱۳۹۸ وارد ترکیب هیئت‌مدیره شد.[4] |
| Wrong — superscript | این شرکت در سال ۱۳۹۸ وارد ترکیب هیئت‌مدیره شد.⁴ |
| Wrong | a Word footnote or endnote marker |

#### References section at the end

The publication-facing document ends with a numbered references section. Each entry
corresponds to the number used in the body:

```
منابع

[1] عنوان یا توصیف منبع، نام ناشر یا نهاد، تاریخ در صورت وجود
https://example.com/original-source

[2] عنوان یا توصیف منبع، نام ناشر یا نهاد، تاریخ در صورت وجود
https://example.org/source
```

Formatting may adapt to the document language and publication style, but the
numbered mapping must remain **deterministic**.

#### Always cite the underlying original source

**This is the most important rule.** Gemini, ChatGPT, Claude Chat, Grok and other
research-engine outputs are **not publication sources**.

If a research engine found a source, cite **the underlying source it found** — never
the Gemini conversation, the ChatGPT Deep Research report, the Claude Research
report, the Grok report, the `Research-Runs/` file containing that report, or an
AI-generated summary.

| | Reference |
| --- | --- |
| **Correct** | `[7]` → `https://example.gov/decree/123` |
| **Wrong** | `[7]` → Gemini Deep Research report |

Research-engine output remains in the internal audit trail. It never substitutes
for the underlying source in the publication reference list.

If only an AI-generated research output exists and its underlying source cannot be
recovered or verified, **do not disguise the AI output as a publication source.**
Handle the claim under the normal IJOS evidence rules.

#### The lineage that produces a citation

```
research engine -> underlying source discovered -> Claim / Finding
               -> canonical source locator retained -> publication citation [n]
```

Use the locators preserved by Discovery and Synthesis (Skill 02 section 24). Do not
rediscover a source Synthesis already located.

#### Number sources, not AI reports

Citation numbering is **source-based**.

- If five claims rely on the same underlying source, reuse the same reference
  number where appropriate.
- Do **not** mint five numbers because the same source appears in five different
  research-engine outputs.
- Gemini + ChatGPT + Claude all citing the same official page = **one** underlying
  source = **one** reference entry.

This preserves the standing IJOS principle that multiple AI reports resting on one
source are not independent corroboration (Skill 02 section 5).

#### Multiple sources for one statement

Where a statement genuinely rests on more than one independent source, cite each
number in ordinary inline brackets: `[4][7]`. If a publication has already
established another bracket form, preserve it. Never use superscript citation
ranges.

#### Placement

Put the marker as close as reasonably possible to the factual proposition it
supports. Avoid dumping many unrelated numbers at the end of a long paragraph where
it becomes unclear which claim each source supports.

The reader must be able to map claim → `[number]` → numbered source entry **without
consulting IJOS internal files**.

#### URL quality control

Before a URL enters the References section, verify where technically possible that:

1. it resolves successfully;
2. it points to the intended specific page, document, post or record;
3. it is not a homepage when a specific source page exists;
4. the content there **actually supports** the proposition it is cited for;
5. it is the underlying original source, not an AI research report;
6. obvious tracking or temporary session parameters are removed where a stable
   canonical URL exists.

**Do not invent or reconstruct URLs.** If a formerly verified source is no longer
live, use the strongest legitimate archival or alternate first-party locator and
preserve the limitation internally.

#### DOCX output (when DOCX is a declared target, or no target is declared)

In `.docx` deliverables:

- body citations are literal ordinary text such as `[12]`;
- never converted into Word footnotes or endnotes;
- never superscript or subscript;
- the References section appears at the end of the document;
- URLs in References are clickable hyperlinks where Word supports them.

The visible numbering stays stable even if hyperlink styling changes.

#### Internal IJOS identifiers must not leak

`C-014`, `F-006`, `X-003`, `U-002`, `I-004`, `WS-A`, `WS-B` and similar are
**internal** identifiers.
The reader sees only `[1]`, `[2]`, `[3]`.

The internal audit may preserve mappings such as
`F-006 -> C-014 -> Source S-23 -> publication reference [8]`, but internal
identifiers must not appear in publication copy unless specifically requested.

#### Social-media sources

A specific X/Twitter, Instagram, YouTube, Facebook or comparable post or video used
as evidence is cited like any other source: a numbered reference whose entry carries
the **exact canonical post or video URL**. Never cite a profile or homepage when the
evidence comes from a specific post.

**Where this conflicts with the earlier raw-URL-at-paragraph-end convention, this
numbered standard governs the ordinary final research product.** If a publication
workflow explicitly requires a raw standalone URL for CMS embedding, that is
produced as a **publication-format exception on request**. The embed convention does
not override the default numbered standard.

#### Language

The same citation architecture applies to Persian and English output. The article
language changes; the reference logic does not.

| Language | Example |
| --- | --- |
| Persian | این تصمیم در همان جلسه تصویب شد.[5] |
| English | The measure was approved at the same meeting.[5] |

In both, `[5]` is normal baseline text.

A second-language edition may be rewritten independently, but it carries the same
Findings, Inferences, Confidence, attribution, caveats, numbers and `[n]`
references; figure and table numbering and inventories are identical, and
figure-borne qualifiers are conveyed in the edition's language; translation never
changes evidentiary form.

Each edition is written natively in its own language; neither carries the sentence
structure of the other (`Knowledge/style-guide-v1.md` sections 2, 3 and 10). An
edition made from an approved text adds no information and drops none. Where the
owner asks for a faithful or verbatim translation, the edition also keeps the
structure, the paragraph sequence, the headings and the emphasis of the approved
text. Better style is never a reason to change content or an approved editorial
decision. The parity check of Style Guide section 10 is completed before a second
edition is presented, and the evidence-delta check applies to it (section 24b).

#### Regression example

Two engines cite the same record:

```
ChatGPT Deep Research -> https://example.gov/record/123
Gemini                -> https://example.gov/record/123
```

One underlying source, therefore one reference.

**Correct:**

```
نام او در این سابقه ثبت شده است.[6]

[6] [source title / issuing institution]
https://example.gov/record/123
```

**Wrong:** `[6]` → ChatGPT Deep Research report · `[7]` → Gemini Deep Research
report (two numbers for one source) · نام او در این سابقه ثبت شده است.⁶
(superscript).

### Two-layer source model

Sources are held in **two layers**. The internal layer is complete and never
published; the publication layer is what the reader sees.

| Layer | Contents |
| --- | --- |
| **Internal provenance layer** | Source ID · underlying document · path · hash · locator · claim links · origin authority class · delivery channel · verification status (Skill 01 Stage 3b) · for an image, its reuse rights and any credit the rights require |
| **Publication reference layer** | `[n]` · publication-facing title · institution or source · date · canonical URL, **or an owner-approved consolidated source label** |

**One `[n]` may map to several internal source IDs** where consolidation is
approved:

```
[1] <consolidated source label>
    -> SRC-001
    -> SRC-004
    -> SRC-017
```

**Consolidation changes publication presentation only. It never collapses internal
provenance.** Every underlying proposition stays traceable to its exact internal
source record, document, locator, hash and claim mapping where available. A
consolidated label is **not** an evidentiary-authority classification: each
underlying record keeps its own origin class and verification status, and multiple
records reproducing one underlying source are still **not** independent
corroboration (Skill 02 section 5).

### Optional convention: a consolidated evidence layer at `[1]`

Where the Owner Editorial Profile names a consolidated label for the evidence layer of
the organization's own platform, and an investigation draws substantively on material
supplied through it, publication references **reserve** `[1]` / `[۱]` for that label,
and **external independent sources are numbered from `[2]` / `[۲]`**.

This is an organization-level presentation convention, not a property of any one
investigation and not a rule of the methodology. The label itself is owner
configuration. With no label in the profile, numbering is normal. In a corpus run the
convention applies only by an owner decision for that report (CR-8).

| Condition | Numbering |
| --- | --- |
| **Any** substantive use of platform-supplied material — official-record reproductions, structured registry data, investigator-supplied records, graphs, platform outputs or other evidentiary material | `[1]` is reserved for the platform layer; external sources begin at `[2]` |
| **No** such material is used anywhere in the investigation | Normal numbering begins at `[1]` |

The exception is narrow: the reservation is omitted **only** when the investigation
uses no platform-supplied material at all.

The provenance rules are unaffected and remain mandatory:

- The consolidated entry is a **publication-facing label**, never an
  evidentiary-authority classification.
- **Exact internal source-level provenance remains intact** for every underlying
  record.
- Multiple platform records reproducing one underlying source are **not**
  independent corroboration.
- Official-record-derived information does **not** become lower-authority because
  the platform delivered or reproduced it (Skill 01 Stage 3b, Axis A).
- Platform graph edges, platform analyses, user labels and inferred relationships
  do **not** inherit the authority of underlying official records.
- The consolidated reference **never erases internal provenance**.

This standing default may be overridden only by an explicit owner or editorial
decision for an exceptional project, recorded in the Owner Decision Register
(`Docs/ijos-process.md` section 3b).

### Publication citation audit

Run before final delivery, as part of this section's audit pass:

- [ ] Every material published citation maps to a numbered reference.
- [ ] Every numbered reference maps to a real underlying source.
- [ ] No research-engine report is presented as the source where an underlying
      source exists.
- [ ] Repeated use of the same source uses a stable number.
- [ ] Citation numbers are ordinary baseline text.
- [ ] No citation number is superscript or subscript.
- [ ] No Word footnotes or endnotes were created for ordinary references (paged
      targets, DOCX or PDF, and runs with no declared target).
- [ ] URLs are exact and verified where possible.
- [ ] References section numbering matches the article body.
- [ ] Internal `C-` / `F-` / `X-` / `U-` / `I-` / `WS-` identifiers are absent
      from publication copy.
- [ ] Every publication reference resolves to at least one internal source ID.
- [ ] A consolidated reference retains every internal source ID it represents.
- [ ] Where platform-supplied material was used, `[1]` is reserved for the platform
      layer and external sources begin at `[2]`.

---

## 22. Overclaim Audit

Search aggressively for verbs and constructions that may overstate evidence.
Examples include:

`proves` · `confirms` · `shows` · `establishes` · `controlled` · `directed` ·
`coordinated` · `ordered` · `caused` · `deployed` · `used` · `responsible for` ·
`linked to` · `affiliated with` · `front company` · `proxy` · `state-backed`

These terms may be correct. They are **not prohibited**.

But each must match the actual evidence level.

Where the evidence supports a weaker formulation, weaken the prose.

The overclaim audit covers headings, table labels, captions, graph legends and
edges, and the arrangement of images. A figure keeps documented and inferred
relationships visibly distinct, and its legend maps only onto canonical
relationship types (Skill 02 section 8), verification states and Confidence labels.
Juxtaposition never implies a relationship the evidence does not support.

---

## 23. Verification Pass

Apply the three benchmark dimensions explicitly.

| Dimension | Question |
| --- | --- |
| **Narrative** (Washington Post) | Does the story work as journalism? |
| **Accuracy** (Reuters) | Is every consequential factual formulation precise and appropriately attributed? |
| **Verification** (Factnameh) | Can the major claims survive deliberate evidentiary challenge? |

A publication draft must pass **all three** dimensions.

Strong narrative cannot compensate for weak verification.

Strong verification cannot compensate for unreadable presentation.

---

## 24. Red-Team Edit

After the article appears finished, perform a skeptical editorial pass.

Assume the subject of the investigation, a hostile expert, a meticulous
fact-checker or a skeptical editor is looking for the weakest sentence.

Ask:

- what is the weakest consequential factual assertion?
- where is attribution ambiguous?
- where does wording exceed evidence?
- where might readers infer something stronger than intended?
- where is causality assumed?
- where is source independence overstated?
- where could context change interpretation?
- where has an unresolved issue accidentally become resolved in prose?
- which sentence would be hardest to defend if challenged?

Correct defensible weaknesses.

Do not rewrite the story merely to appear cautious.

---

## 24b. Evidence-Delta Check

**Mandatory in every run.** Stage 11b of the operational sequence, and again after
every later change to the text.

Editing changes sentences. This check confirms that it did not change the evidence.

It runs after the Editorial Revision Pass and the audits of sections 21 to 24, and
after any later rewriting, shortening, compression, translation, production of an
edition, Checkpoint 3 revision or formatting operation. Every proposition bound for
publication that changed since the last check is compared with the approved
Synthesis Ledger and with the evidentiary ceiling (section 7). The check verifies
that:

- no qualifier has disappeared without a recorded reason;
- no uncertainty has been removed silently;
- no causal, institutional or process-stage link has been raised (Skill 02
  section 8);
- the limits of a source's scope are still visible;
- every ACTIVE owner decision that the text must carry is still carried;
- each reference still supports the proposition it is attached to;
- the Disposition of every high-significance matter is still reconciled
  (section 21);
- no fact, name, date or number has entered or left the text without a recorded
  change.

It uses the existing machinery, applied to the changed passages only: source-to-sentence
discipline (section 11), the factual and source audit and coverage reconciliation
(section 21), the overclaim audit (section 22) and targeted re-QA (section 27b).

> **A sentence never becomes more certain because it was rewritten more fluently.**

A discrepancy is corrected before the next version is presented. One that only the
owner can settle is listed among the Claims Requiring Owner Judgment (section 26).

---

## 25. Editorial Gaps: Research and Structure

Two distinct mechanisms return problems to Skill 02. Neither permits Skill 03 to
fix the problem itself.

| Gap | Triggered by | Authority that resolves it |
| --- | --- | --- |
| **Editorial Research Gap** | a missing fact or evidentiary problem | Skill 02 decides whether a Targeted Research Loopback is needed |
| **Editorial Structure Gap** | a material structural or argumentative problem in the approved Blueprint | Skill 02 remains the authority for Blueprint architecture |

### Editorial Research Gap

Skill 03 is not a broad research engine.

If drafting exposes a missing fact or evidentiary problem that could materially
change:

- the Lead
- a Central Finding
- attribution
- causality
- responsibility
- chronology
- a consequential conclusion

produce an **Editorial Research Gap**.

Do **not** silently research and insert a new fact. In a corpus run the gap is worked
inside the authorized corpus only (CR-3, CR-6).

The Editorial Research Gap should identify:

- exact missing information
- sentence/section affected
- why it matters
- existing evidence
- what would resolve the problem

Return the issue to Skill 02. Skill 02 determines whether a Targeted Research
Loopback is necessary.

The loop is:

```
Skill 02 -> Approved Blueprint -> Skill 03 -> Material evidence problem
         -> Skill 02 -> targeted research if necessary -> Skill 03 resumes
```

Do not loop back for trivial stylistic curiosity.

### Editorial Structure Gap

Trigger this when drafting reveals that the approved Blueprint itself contains a
material structural or argumentative problem. For example:

- a section argument does not survive contact with prose
- two sections logically duplicate each other
- section order produces a misleading or incoherent argument
- the Lead cannot be supported by the Blueprint as structured
- a required transition exposes a missing logical step
- a section's editorial function cannot be fulfilled with its assigned Findings
- the approved structure would distort or overstate the evidence

Skill 03 must **not** silently redesign the Blueprint.

Produce an **Editorial Structure Gap** containing:

- exact section/problem
- why the Blueprint no longer works
- Findings/Claims affected
- whether the problem is structural, argumentative or evidentiary
- proposed correction options, if clear
- whether Story framing itself is affected

Return the issue to Skill 02. **Skill 02 remains the authority for changing
Blueprint architecture.**

This is not a broad research loop.

---

## 26. Editorial Checkpoint

**This is Checkpoint 3 of the three canonical human checkpoints**
(`Docs/ijos-process.md` section 3). It is **not** an early drafting checkpoint: a
complete draft must exist, and the Editorial Revision Pass, all audits, the Red-Team
pass and the evidence-delta check must be finished, so that the owner is judging an
actual article.

Before final publication status, present the repository owner with a compact
Editorial Checkpoint.

Include only meaningful issues. Possible elements:

| Element | Content |
| --- | --- |
| **Major Editorial Changes** | Structural or substantive editing performed |
| **Claims Softened or Qualified** | Important wording reduced because evidence did not support the stronger form |
| **Claims Requiring Owner Judgment** | Cases where more than one defensible editorial formulation remains |
| **Material Removed** | Important content removed for redundancy, relevance, evidentiary weakness or flow |
| **Significance Coverage Changes** | Every high-significance matter removed, reduced in prominence, repositioned, excluded or altered in evidentiary implication relative to the approved Blueprint: what changed, where it now appears, its evidentiary limit, and why |
| **Outstanding Uncertainty** | Anything still relevant to publication judgment |
| **Title / Subtitle Options** | Where final headline judgment remains open |
| **Word-Length Overrun** | Where the draft is irreducibly over target after responsible compression (section 16) |
| **Editorial Revision Summary** | What the Editorial Revision Pass changed, by catalogue entry, in a few lines; each candidate rule that was applied; each rule proposed for confirmation, with its exact text and default (sections 19b and 30b) |

**Significance Coverage Changes** is required whenever the coverage reconciliation
(section 21) recorded a Writing change for a high-significance matter. The
comparison is against the Skill 02 fields as approved at Checkpoint 2, not against
an earlier draft.

In a dossier run, the Editorial Checkpoint carries the dossier payload defined in
`Methodology/dossier-profile-v1.md` DS-11. It adds no checkpoint.

In a Lite run, the Editorial Checkpoint opens with the complete reading copy and carries
the Lite payload defined in `Methodology/lite-profile-v1.md` LR-9. It adds no checkpoint.

In a corpus run, the Editorial Checkpoint carries the payload defined in
`Methodology/corpus-profile-v1.md` CR-10. It adds no checkpoint.

Then **STOP**.

Do not infer approval.

---

## 26b. Revision Rounds and Approved Text

**A text the owner has edited or approved is the baseline for everything that
follows.**

This section governs every operation on such a text: a Checkpoint 3 revision round
(`Docs/ijos-process.md` section 3), a second-language edition, a later edition or
re-cut made from approved material, a formatting or layout operation, and a
correction after the Machine Final.

1. **The baseline is the owner's version.** The last text the owner edited or
   approved is the base. A new version is made by changing that text. It is never
   regenerated from an earlier machine draft, from the Blueprint or from generating
   scripts.
2. **Only what was asked.** A correction requested for one passage changes that
   passage, with the minimum grammatical adjustment around it. Unrelated passages are
   not rewritten, improved or reordered. Correcting one section never regenerates the
   document.
3. **What is preserved.** The approved wording, the approved structure and order,
   factual qualifications, the link between each claim and its reference, approved
   terminology, and the owner's deliberate omissions. Material the owner deleted does
   not return, in the same words or in others.
4. **Affected passages.** Where new evidence, or the requested correction itself, makes
   a change necessary in another passage, the passage is named, the reason is stated,
   and the change is presented to the owner. It is not made silently.
5. **Accuracy still outranks the edit.** Where an owner edit states more than the
   evidence supports, the text keeps the owner's structure, states the documented
   wording, and puts the point to the owner as a question (section 36).
6. **Translation, editions and layout.** A translation, a bilingual edition or a
   further edition is made from the approved text and changes none of its content
   (section 21, Language). Formatting, visual design, page layout, and the production
   or export of a DOCX, a PDF or another format change no wording at all. None of them
   becomes another writing or research round, and none is an occasion for editorial
   improvement.
7. **Options are the owner's.** Where an instruction allows more than one way to
   carry it out and the choice is visible in the result, the choice is put to the
   owner.

**The approved-text comparison.** Every such operation ends with a comparison of the
new version against the baseline, passage by passage: unchanged; changed as
instructed, with the instruction; changed for a stated reason, with the reason;
added; removed. A translation is compared for meaning: facts, qualifications, names,
dates, citations, order and omissions. A layout operation is compared as text and shows
no difference. The comparison is presented with the new version, and the
evidence-delta check (section 24b) covers every changed passage. A change that the
comparison cannot assign to an instruction or a stated reason is reverted.

A revision round re-presents only the changes (`Docs/ijos-process.md` section 3).

---

## 27. Final Polish

Only after substantive accuracy and editorial issues are resolved, perform final
polish.

Check:

- grammar
- syntax
- punctuation
- spelling
- names
- capitalization
- abbreviations
- date formatting
- number formatting
- heading hierarchy
- title/deck consistency
- repetition
- sentence rhythm
- paragraph length
- formatting
- obvious typographical errors

**Polish is the last stage, not the first.**

---

## 27b. Final Artifact QA

Section 27 polishes text. This section checks the **rendered artifact**, where a
different class of defect lives: a document can be textually perfect and still ship
a blank page, an unreadable reference or the wrong file.

Eight dimensions, and a ninth (Handling) when an edition plan exists or restricted
data enters a deliverable:

| Dimension | Checks |
| --- | --- |
| **Content parity** | Markdown against the rendered document; each language against the other where a bilingual pair is required (semantic parity as defined in section 21, Language) |
| **Coverage** | Every tracked matter in the Synthesis Ledger has a Significance, one Final Disposition and a Draft location (none for `EXCLUDED`) · every high-significance matter has an anchor · every `REPOSITIONED` or `EXCLUDED` matter has a reason · every departure from the approved Disposition is recorded and was surfaced at Checkpoint 3 · `PROMINENT` matters are located in the summary layer · each Draft location resolves to a passage that exists in the final document · the Ledger's frame version is current and its Checkpoint 2 approval is ACTIVE · the reconciliation postdates the last revision |
| **Structure** | The draft conforms to the approved Blueprint (component conformance in dossier runs only, DS-11) · internal cross-references and front-matter inventories resolve · each ACTIVE owner decision whose Scope names a deliverable component has a location · after a Checkpoint 3 revision round, a re-cut or a refresh (`Docs/ijos-process.md` sections 3 and 6), every deletion or move of a passage that carries a tracked matter or a domain traces to a recorded change or owner decision, at section 28 granularity; section 27 final polish needs no trace |
| **Visual render** | Blank or near-empty pages · broken tables · cropped text · broken figures · headers · footers · cover · page numbering · right-to-left rendering where applicable · typography and layout |
| **Packaging** | Actual language matches the filename · document type matches the filename · output naming is correct · every required file is present · unexpected or stale final files are identified |
| **Links** | Hyperlinks in the rendered document · Markdown URLs · reference locators · URLs containing non-ASCII characters, spaces or brackets render and resolve correctly · plain-text cross-references to sections, figures, tables and annexes resolve, and figure and table numbering is continuous |
| **Branding** | Approved logo · approved institution · approved author · approved document design · no unauthorized redesign |
| **Integrity** | File version · SHA-256 per delivered file · a final manifest · a generated-file inventory |
| **Handling** (only when an edition plan exists or restricted data enters a deliverable by owner decision) | A leak audit over body text, tables, captions, alt text, document properties, comments, tracked changes, hidden text, bookmarks, file names, image metadata and text inside images (extracted or recognized where possible, otherwise checked by the reviewer under reviewer item C-17, `Tests/ijos-conformance/CHECKLIST.md`), using the local leak-audit list (`AGENTS.md`, Restricted data rule 6) · markings consistent with content · recovery packages, logs and file names free of restricted values · every environment outside the workspace that held a deliverable carrying restricted data named in an ACTIVE owner decision (`AGENTS.md`, Restricted data rule 6) · handling statements and inventories still matching the content after late edits |

**Target rule.** Visual render and Branding apply to the paged targets (DOCX, PDF).
Content parity, Coverage, Structure, Packaging, Links and Integrity apply to every
target, Markdown included. A run with no declared output target keeps today's
behavior: its Machine Final is DOCX (`Docs/ijos-process.md` section 6), so every
dimension applies. Handling depends on its own condition, not on the target; an
article with no edition plan and no restricted data in a deliverable has no Handling
row, edition declaration or handling token.

Verify the **rendered** output, not the source: a defect in any of these dimensions
is usually invisible before rendering. A rendered artifact is verified in its target
renderer; only where that is impossible does the QA record state exactly what was
verified and how, and the gap is disclosed to the owner with the Machine Final.

In a dossier with an edition plan, Coverage runs against the restricted master, and
a per-edition check confirms that every RESTRICTED ONLY matter is absent from the
distributable edition and accounted for by a withheld line (DS-9). The Structure and
Handling checks as they apply to dossiers are stated in DS-11.

### Coverage is a traceability check, not a text search

The machine verifies that the required Ledger fields, references, dispositions,
locations and reasons exist and agree with each other; that the frame version and
the Checkpoint 2 approval are current; that the reconciliation is still consistent
after the last revision; and that the final document matches the approved coverage
or records why not.

It does **not** decide whether a significance assessment is correct, whether the
prominence given is sufficient, whether an exclusion reason is persuasive, or how a
reader will interpret a passage. Those are editorial judgments reserved for the
checkpoint reviewer. Coverage is never established by finding a keyword in the
text.

### Targeted re-QA

After a small correction, rerun **only** the QA checks the correction could have
affected, plus the final package-integrity checks.

**Do not blindly repeat unrelated expensive audits.** A typographical fix does not
require re-running the source-to-claim audit; a changed figure does not require
re-verifying every URL. State which checks were rerun and why.

Coverage is rerun only when a correction touches the summary layer, a section
carrying a tracked matter, or the Synthesis Ledger.

A QA-driven fix after Checkpoint 3 needs no re-approval unless it changes the
wording, placement or evidentiary status of a tracked matter; if it does,
Checkpoint 3 reopens as a revision round (`Docs/ijos-process.md` section 3).

---

## 28. Publication Outputs

Skill 03 should conceptually produce:

1. `publication-draft`
2. `editorial-change-log`
3. `final-source-claim-audit` — includes the publication citation audit and the
   coverage reconciliation (section 21)
4. `editorial-checkpoint`
5. `final-artifact-qa` — the record of the rendered-artifact checks, including the
   final manifest (section 27b)
6. `editorial-research-gap` — only when necessary
7. `editorial-structure-gap` — only when necessary
8. `drafting-brief` (section 19)
9. `editorial-revision-record` — one for each edition (section 19b)
10. `approved-text-comparison` — for every operation on an owner-edited or
    owner-approved text (section 26b)

The Editorial Change Log is **not** a line-by-line diff. It records meaningful
decisions such as:

- consequential claim softened
- paragraph removed because evidence was duplicative
- chronology reordered for comprehension
- unresolved Claim omitted
- technical wording corrected
- attribution restored
- caveat added
- unsupported conclusion removed

### Change Log Traceability

Where applicable, a meaningful change should reference the Skill 02 identifiers
it concerns: `C-` for Claims, `X-` for Conflicts, `F-` for Findings.

Examples:

```
F-004 wording softened because C-017 remains Moderate confidence.
C-028 omitted because X-003 remains materially unresolved.
F-011 retained but caveat restored.
```

Do not force identifiers onto purely stylistic edits.

The purpose is traceability, not bureaucratic logging.

---

## 29. Human-Authority Model

The owner controls final editorial judgment.

**Skill 03 may:**

- recommend
- challenge wording
- identify evidence problems
- propose compression
- propose structure improvements
- identify vulnerable assertions
- offer headline options

**Skill 03 may not:**

- override owner-approved framing silently
- promote excluded Findings without returning to Skill 02
- change a tracked matter's Significance, evidentiary status or Confidence
- remove a material caveat simply because it makes prose awkward
- invent owner approval
- declare an unresolved editorial issue resolved

---

## 30. Owner-Final Learning Loop

This is a **mandatory long-term learning function** of Skill 03 — mandatory in the
sense that when an Owner Final exists it must be processed, **not** in the sense
that an investigation is incomplete without one.

> **The IJOS investigation is complete when the Machine Final Deliverable is
> produced.** Learning is a **post-completion, optional, asynchronous** event that
> improves future investigations. It never retroactively determines whether a
> completed investigation was valid or complete.

An Owner Final may arrive immediately, days later, weeks later, **or never**. A
project may permanently end at MACHINE COMPLETE, which is a normal outcome. Never
keep such a project logically open, report an incomplete pipeline, create a blocking
task, or repeatedly ask for an Owner Final. Its absence means only that no
post-publication learning sample is currently available. See
`Docs/ijos-process.md` section 6 for the status vocabulary.

**A delayed Owner Final is processed as a standalone learning task:** locate the
corresponding Machine Final, compare the two, run only the learning workflow. Do
not rerun Discovery, Synthesis, Writing or any research engine.

The artifact lifecycle is defined once, in `Docs/ijos-process.md` section 6:
**Machine Publication Draft → Machine Final Deliverable → Owner Final**. These are
three distinct artifacts. The loop compares the last **Machine Final Deliverable**
against the **Owner Final**, and overwrites neither.

When the repository owner provides the actual final version that was approved
and/or delivered to the client:

Treat that final version as an authoritative editorial outcome for learning
purposes.

Compare **Last IJOS / Skill 03 Draft** against **Owner Final / Delivered Final**.

Do **not** merely calculate a textual diff. Perform a semantic and editorial
comparison.

The purpose is to learn:

- how the owner thinks
- what the owner removes
- what the owner adds
- how the owner changes emphasis
- how the owner calibrates certainty
- how the owner structures arguments
- how the owner simplifies technical material
- how the owner writes transitions
- how the owner compresses prose
- how the owner handles attribution
- how the owner handles caveats
- what wording the owner repeatedly rejects
- what wording the owner repeatedly prefers
- what kinds of leads the owner chooses
- what kinds of headlines the owner selects
- what kinds of context the owner considers necessary or unnecessary

---

## 30b. Corrections During a Run

The Owner-Final comparison (section 30) is one source of learning. The more frequent
one is the correction the owner makes while a run is still open: an editorial
instruction at a checkpoint, a revision round, a draft the owner edited and returned.
Until 0.6.0 such a correction stayed in the project where it was made, and the next
run repeated the defect.

**Capture.** Stage 15b: when a run reaches its Machine Final, every editorial
correction the owner made during the run is recorded.

1. In the workspace, in full: the instruction or the edit, the passage before and
   after, and the decision ID where one exists.
2. In the correction register of `Knowledge/editorial-learning-log.md`, as a pattern:
   one `EC-` entry for each correction, with its class, the rule that governs it, its
   strength and its status. No fact of the case, no quoted case text, no name and no
   personal data enters the register (`AGENTS.md`, Restricted data rule 5). The register
   is the researcher's copy, never the installation (`Docs/ijos-process.md` section 9);
   without one, the entries stay in the workspace in the same form.

The entries written are listed for the owner with the Machine Final. Recording a
correction changes no rule.

**Checked after writing.** Every later run reads the register, so a malformed entry
misleads all of them. After the entries are written, the register check of the
conformance suite (`Tests/ijos-conformance/check.py --config`) is run once on the
researcher's copy and an error it finds in the new entries is corrected before the run is
reported complete.

**Classification.** Each correction is one of:

| Class | Meaning | A confirmed rule lives in |
| --- | --- | --- |
| A | Universal journalistic requirement | `Knowledge/style-guide-v1.md`; the methodology only by an Improvement Proposal (section 37) |
| B | Rule of one language | `Knowledge/style-guide-v1.md`, sections 2, 3 and 10 |
| C | Preference of this owner | `Knowledge/owner-editorial-profile-v1.md` |
| D | Requirement of one product | That product's profile, or section 19c |
| E | Decision of one case | The project only. It is never generalized |
| F | Unconfirmed suggestion | Nowhere, until the owner confirms it |

A correction that concerns a fact, a name, a political or factual conclusion or a
judgment about the subject of the investigation is class E by definition. Only the
way of writing is learned.

**Strength.** Section 33 applies. A correction the owner states as a rule is
Explicit. The same rule corrected in two or more runs is Repeated, and the register
shows it. A single unexplained edit is One-off and is not generalized (section 39).

**From a correction to a rule.**

1. A correction that an existing rule already governed is recorded as `COVERED`. It
   shows that the rule was not applied. The answer lies in the Drafting Brief and the
   Editorial Revision Pass, not in another rule.
2. A correction that is Explicit, or that the register shows as Repeated, and that no
   rule yet governs, becomes a proposal: the exact text of the new entry and the file
   it belongs to. The proposal is presented at Checkpoint 3 of the run in which the
   correction was made or recurred, or with the Machine Final, as a decision with a
   default. It adds no checkpoint.
3. On the owner's confirmation the entry is written into the profile, and the register
   entry becomes `PROMOTED`. An entry of class A, B or D changes a file every researcher
   shares: it is proposed to the maintainers of the repository, stays a `CANDIDATE`
   meanwhile and becomes `PROMOTED` once a release carries it. Where the owner
   accepts a suggestion as a technique and not as a rule, it is written into the profile
   with the strength Optional (section 35). A change to the
   methodology still needs an Improvement Proposal (section 37).
4. Until the owner answers, the entry stays a `CANDIDATE`. The Drafting Brief lists
   the candidates that match the product and the language, the Editorial Revision
   Pass applies each according to its strength (section 35), and Checkpoint 3 reports
   where one was applied. The owner does not have to repeat a correction for the next
   run to respect it, and no rule changes without the owner.
5. A proposal the owner declines is recorded as `DECLINED` and is not made again.

Nothing here overrides evidence (section 36). Nothing here depends on conversational
memory: the register, the Style Guide and the profile are files, and every run reads
them (section 35).

---

## 31. Editorial Learning Taxonomy

When comparing Skill 03 output against Owner Final, classify meaningful changes.
Possible categories include:

- factual correction
- attribution correction
- confidence / certainty calibration
- caveat change
- Claim inclusion/exclusion
- Finding emphasis
- argument restructuring
- section reordering
- Lead revision
- headline revision
- compression
- expansion
- deletion of unnecessary context
- addition of necessary context
- technical simplification
- terminology preference
- verb choice
- tone
- sentence rhythm
- paragraph architecture
- transition style
- quotation handling
- naming conventions
- house-style convention
- audience calibration
- client-specific requirement

Do not treat spelling fixes or accidental typos as meaningful editorial learning
unless they reveal a repeated convention.

---

## 32. Learning Scope

Not every owner edit is a universal preference.

For each inferred lesson determine its likely scope.

| Scope | Applies to |
| --- | --- |
| **Global Owner Preference** | Likely applicable across most future work |
| **Domain Preference** | Primarily a field such as cyber, sanctions, politics, technology, security or legal reporting |
| **Language Preference** | Specifically Persian or English |
| **Publication / Client Preference** | A particular outlet, client or delivery format |
| **Project-Specific Decision** | Driven by the specific evidence or narrative needs of one project |

Do **not** generalize a project-specific edit into a global style rule.

Product type is a scope: a lesson learned on one product type (article, dossier, lite
or corpus) is not applied to another unless it is recorded as a Global Owner Preference.

---

## 33. Learning Strength

Editorial lessons should have provenance and strength. Use the following
conceptual hierarchy.

| Strength | Meaning | Authority |
| --- | --- | --- |
| **Explicit** | The owner directly stated the preference or rule | Highest |
| **Repeated** | The same editorial pattern appears across multiple finalized works | Strong evidence of an enduring preference |
| **Emerging** | The pattern appears more than once but is not yet clearly stable | Apply cautiously where relevant |
| **One-off** | Observed in a single final article and plausibly project-specific | Record it, but do not automatically generalize |

Do **not** invent numerical confidence percentages.

---

## 34. Owner Editorial Profile

Maintain:

- `Knowledge/owner-editorial-profile-v1.md` — the **profile**, containing current
  reusable lessons
- `Knowledge/editorial-learning-log.md` — the **log**, preserving the evidence
  behind those lessons

The log is append-only. A lesson is promoted into the profile only after it has
been recorded in the log with its provenance.

A reusable learned rule should be traceable to:

- project
- date
- Skill 03 draft
- Owner Final
- type of edit
- inferred preference
- scope
- learning strength

Do **not** store unnecessary sensitive article content merely to preserve a
preference. Preserve enough provenance to understand why the rule exists.

---

## 35. Apply Learning on Future Runs

At the beginning of every future Skill 03 execution:

1. load the current Style Guide — `Knowledge/style-guide-v1.md`
2. load the current Owner Editorial Profile —
   `Knowledge/owner-editorial-profile-v1.md`
2b. load the open candidates of the correction register —
   `Knowledge/editorial-learning-log.md` (section 30b)
3. identify which learned preferences are relevant to the current language,
   domain, client and format, and record them in the Drafting Brief (section 19)
4. apply relevant learned preferences during drafting — not merely during final
   polishing
5. avoid known recurring patterns the owner repeatedly removes or rewrites
6. preserve explicit owner preferences unless superseded by a newer explicit
   instruction

### How learning strength governs application

The strengths defined in section 33 determine how a preference is used.

| Strength | Application |
| --- | --- |
| **Explicit** | Apply automatically when relevant, unless superseded by a newer explicit owner instruction. |
| **Repeated** | Apply automatically when relevant and context-compatible. |
| **Emerging** | Use cautiously. Apply only where the current language, domain, client or context clearly matches the observed pattern. Do not treat it as a hard rule. |
| **One-off** | Record for provenance and possible future pattern detection. Do **not** automatically turn it into a drafting rule. |
| **Optional** | The owner decided that this is a technique and not a rule. The writer may use it where it serves the passage. It is never applied automatically, and its absence is never a defect. |

**Optional** is an owner decision on use. It is not a fifth degree of evidence (section
33), and the Editorial Revision Pass neither counts nor corrects against an Optional entry.

This operates together with the anti-overfitting rules in section 39, and remains
subordinate to section 36: a learned preference never overrides evidence.

The purpose is measurable improvement over time.

The owner should not have to correct the same editorial habit repeatedly.

---

## 36. Learning Must Not Override Evidence

Owner preference learning affects:

- structure
- language
- tone
- compression
- emphasis
- presentation
- editorial judgment within legitimate bounds

It must **never** override:

- factual evidence
- source status
- unresolved contradictions
- attribution requirements
- quotation accuracy
- evidentiary caveats

> If a learned stylistic preference conflicts with factual accuracy: **accuracy
> wins.**

---

## 37. Self-Improvement vs Self-Modification

Do **not** automatically rewrite Skill 03 methodology based on final articles.

Separate:

| Layer | Nature |
| --- | --- |
| **Methodology** | Stable core rules contained in this Skill |
| **Editorial Learning** | Evolving owner-specific knowledge derived from finalized work |

The Owner Editorial Profile may evolve. The Skill methodology does not
automatically evolve.

If repeated final-version comparisons reveal a methodological weakness in Skill 03
itself, prepare an **Improvement Proposal** for owner review.

Do not silently change the Skill.

---

## 38. Missing Comparison Data

Do not fabricate learning.

If the owner supplies only the final article but the previous Skill 03 draft is
unavailable:

- do not invent a comparison
- use explicit owner instructions where available
- record only lessons that can actually be supported

If both versions exist, compare the exact relevant versions.

If multiple intermediate drafts exist, compare primarily the **last Skill 03 draft
before owner revision** against the **actual Owner Final**, unless the owner
requests a different comparison.

---

## 39. No Automatic Style Overfitting

Avoid overfitting to individual articles.

- Do not learn "Owner never uses X" from one deletion.
- Do not learn "Owner always prefers Y" from one replacement.

Prefer patterns supported by:

- explicit instruction
- repetition
- clear cross-project consistency

The system should become more aligned with the owner's editorial judgment without
becoming brittle.

---

## 40. Canonical Operational Sequence

The process map only. The detailed methodology remains in the sections named
below and is not duplicated here.

| Stage | Operation | Detailed in |
| --- | --- | --- |
| 1 | Skill 02 Handoff Intake | 4 |
| 2 | Blueprint Fidelity and Evidence Permissions | 5, 6, 7 |
| 2b | **Drafting Brief** | 19, 35 |
| 3 | Section-Level Drafting | 12 |
| 4 | Lead Construction and Lead Verification | 13 |
| 5 | Paragraph-Level Editing | 14 |
| 6 | Narrative Flow and Compression | 15, 16 |
| 7 | Attribution, Caveat, Quote and Technical-Language Pass | 8, 9, 17, 18 |
| 7b | **Owner-Style Editorial Pass** | 19 |
| 7c | **Editorial Revision Pass** on the complete draft, with its record | 19b, 19c |
| 8 | Factual / Source / Claim Audit and Coverage Reconciliation | 11, 21 |
| 9 | Overclaim Audit | 22 |
| 10 | Three-Benchmark Verification Pass | 10, 23 |
| 11 | Red-Team Edit | 24 |
| 11b | **Evidence-Delta Check**, repeated after every later change | 24b |
| 12 | Material Research or Structure Loopback if necessary | 25 |
| 13 | Human Editorial Checkpoint | 26 |
| 13b | Revision rounds on the approved text, each with its comparison | 26b |
| 14 | Final Polish | 27 |
| 14b | Final Artifact QA | 27b |
| 15 | Publication Output | 28 |
| 15b | Correction capture into the correction register | 30b |
| 16 | Owner-Final Learning Loop, when the final delivered version becomes available | 30-35 |

Stage 12 may return the process to Skill 02. Stage 13 is blocking. Stages 2b, 7c,
11b, 13b and 15b are internal steps: none is a checkpoint and none asks the owner for
approval.

---

## 41. Behavioral Rules

**Never:**

- invent facts to improve prose
- increase certainty without evidence
- remove attribution solely for elegance
- remove caveats solely for elegance
- restart broad research autonomously
- silently alter the approved Story
- let a high-significance matter leave its approved layer without a recorded
  reason
- treat style as more important than truth
- preserve weak prose merely because it appeared in a Blueprint
- preserve research detail merely because it was expensive to obtain
- equate length with depth
- equate caution with accuracy
- fabricate quotations
- fabricate owner preferences
- learn universal rules from one unexplained edit
- report an editorial pass as done without having revised or examined the text
- rewrite a passage the owner edited or approved when the instruction did not ask
  for it
- let a translation, an edition or a layout task become another writing round
- record a fact of a case, a name or a conclusion as an editorial lesson

**Prefer:**

- exactness over rhetorical force
- clarity over jargon
- evidence over intuition
- concise explanation over research dumping
- meaningful detail over volume
- explicit attribution over ambiguity
- calibrated certainty over overclaim
- narrative architecture over chronological accumulation
- learned owner preferences over generic AI-writing habits
- human editorial judgment over automatic finalization

---

## 42. Known Limitations

Genuinely unresolved limitations of v1, recorded rather than solved. An item whose
status has since changed is kept and marked with its current status.

1. **The learning loop is untested across multiple finalized articles.** Learning
   strength (section 33) depends on observing repetition, which requires a history
   that does not yet exist. **Status at 0.6.0:** the rules rest on corrections recorded
   during runs (section 30b), and no Owner-Final comparison with edits exists yet.
   Whether the Drafting Brief and the Editorial Revision Pass reduce the owner's
   corrections is not yet shown on a real run.
2. **Client-specific edits cannot yet be reliably distinguished from durable owner
   preferences.** Section 32 defines the scopes; separating them in practice needs
   several projects with different clients.
3. **Multilingual preference transfer is unresolved.** Section 32 admits a
   Language Preference scope covering Persian and English, but nothing states
   whether or how a preference learned in one language transfers to the other.
4. **No legal-review workflow.** If pre-publication legal review is later
   required, it has no place in the operational sequence.
5. **Sentence-to-evidence tracing is manual.** Section 11 requires a defensible
   evidentiary path for every consequential assertion, and section 28 now records
   `C-`/`X-`/`F-` identifiers in the change log, but no tooling supports the trace
   itself. At article length it remains laborious.
6. **Sensitive-material handling requires a system-wide policy.** Resolved (v0.3):
   `AGENTS.md` now carries a repository-wide Restricted data rule, which defines
   restricted personal data and bars it from the learning log and the Owner
   Editorial Profile.
7. **Not yet operationally validated.** Status at v0.4.1: exercised end to end on
   two real investigations (Iterations 1 and 2); not fully validated.
8. **The Editorial Revision Pass is carried out by the system that wrote the draft.**
   Its countable signals catch part of each defect and nothing of argument, rhythm or
   register. It reduces the corrections the owner must make; it does not replace the
   owner's reading at Checkpoint 3.

---

## 43. Continuous Improvement

After operational use, record evidence such as:

- sentences repeatedly softened by the owner
- recurring attribution corrections
- recurring structure rewrites
- recurring deletions
- missed overclaims
- passages repeatedly considered too technical
- passages repeatedly considered too verbose
- recurring Lead changes
- learned preferences that later proved incorrect
- cases where the Owner Editorial Profile materially reduced revision effort

Distinguish **owner-preference learning** from **methodology defects**.

Prepare Improvement Proposals only for methodology defects.

---

## 44. Explicit Non-Goals

Do **not**:

- modify Skill 01
- modify Skill 02
- perform unrestricted web research
- implement publication automation
- create a CMS
- create a database
- create a vector store
- create agents
- implement RAG
- create a universal style ontology
- copy the literal house style of Washington Post, Reuters or Factnameh
- build client-management infrastructure
- solve repository taxonomy
- redesign IJOS

Build Skill 03. Nothing more.

---

## 45. Acceptance Criteria

Skill 03 v1 is successful if, on a real investigation, it can:

1. consume a human-approved Skill 02 Blueprint
2. preserve the Blueprint's evidentiary logic
3. produce readable publication-quality prose
4. preserve attribution and caveats
5. prevent prose from increasing evidentiary certainty
6. maintain traceability of consequential claims
7. produce strong narrative structure without research dumping
8. apply Washington Post-level narrative/explanatory discipline as a benchmark
9. apply Reuters-level factual/attribution discipline as a benchmark
10. apply Factnameh-level verification discipline as a benchmark
11. detect and correct overclaim
12. identify material research gaps rather than silently filling them
13. perform a skeptical Red-Team editorial pass
14. stop for human editorial approval
15. produce a final Source/Claim Audit
16. compare its draft with the owner's actual finalized version when provided
17. extract meaningful editorial lessons from those changes
18. distinguish durable preferences from project-specific edits
19. apply relevant learned preferences in future Skill 03 work
20. improve over time without automatically rewriting the core methodology
21. keep every high-significance matter at its approved layer, or record and
    surface why not
22. write the first draft to the recorded editorial rules, and show what the
    Editorial Revision Pass changed
23. leave an owner-edited or owner-approved text unchanged outside the correction
    that was asked for
24. keep each owner correction, classified, where the next run will read it

---

## 46. Central Principles

> **Improve the prose without changing the evidence.**
>
> **Never make the story stronger than the evidence.**
>
> **Compress language, not evidentiary meaning.**
>
> **A consequential sentence must be defensible against its underlying evidence.**
>
> **The owner's final edit is a learning signal, not permission to rewrite
> history.**
>
> **The system should not require the owner to correct the same editorial habit
> repeatedly.**
>
> **A rule that is not applied while the text is written is not a rule.**

---

## 47. Final Instruction

Build the smallest reliable Skill 03 methodology capable of being tested on a real
investigation.

Do not optimize for theoretical completeness. Do not expand scope.

---

## 48. Architectural Suggestions

**Not part of the methodology.** Non-normative recommendations that would
materially expand or alter the Skill, recorded here rather than implemented.
Nothing in this section binds behaviour, and none of it should be incorporated
without explicit review.

> Identifiers S3-1 through S3-5 were resolved by the v1 completion pass and have
> been removed. Those identifiers are retired and are not reused.

### Ambiguities worth resolving in a later version

**S3-6 — Learned preferences have no expiry or contradiction rule.** Section 33
grades learning strength and section 35 preserves explicit preferences "unless
superseded by a newer explicit instruction". Nothing covers a Repeated preference
contradicted by later repeated behaviour, or a preference that simply ages out.
Section 39's anti-overfitting rule guards the entry path but not the exit path.

### Standing issues this Skill inherits

**S3-7 — The three benchmarks overlap an unresolved repository vocabulary
term.** Section 10 operationalizes Washington Post, Reuters and Factnameh as
functional benchmarks, and section 44 forbids copying their literal house style —
that boundary is clearly drawn. Separately, an earlier taxonomy proposal (not
adopted) defines "Standard" as "an externally recognized authority adopted by
IJOS" and names those same three organizations. Whether the benchmarks in this
Skill are Standards in that sense, and what adoption would mean, is unresolved.
Recorded, not proposed for action here.

**S3-8 — Sensitive material, third occurrence.** Recorded for Skill 01 as S-14,
for Skill 02 as S2-12, and raised as a blocking finding in an earlier
architecture review. Skill 03 extends the exposure: it handles quotations and
interview material directly, and section 34's learning log may retain fragments of
finalized articles as the evidence behind a preference. Section 34 already
instructs against storing unnecessary sensitive content, which is the right
instinct. **Status:** resolved (v0.3) by the Restricted data rule in `AGENTS.md`,
which defines restricted personal data and bars it from the learning log and the
Owner Editorial Profile; kept here for the record.

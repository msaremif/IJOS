# IJOS Conformance Checks

A minimal, dependency-free conformance harness for the canonical IJOS rules.

```bash
python3 Tests/ijos-conformance/check.py
```

Exits non-zero if any check fails.

To check a researcher's own editorial profile and learning log, and nothing else
(`Docs/ijos-process.md` section 9):

```bash
python3 Tests/ijos-conformance/check.py --config ~/.config/ijos
```

| File | Purpose |
| --- | --- |
| `check.py` | 92 deterministic checks, standard library only |
| `CHECKLIST.md` | 32 judgment-based requirements verified by a human reviewer |
| `fixtures/` | Project-neutral test data |

## Design constraints

- **Standard library only.** No pytest, no CI, no third-party dependency.
- **Tool-agnostic.** Any IJOS implementation can run it.
- **Project-neutral fixtures.** Generic placeholders only. Fixtures never carry
  material from a real investigation, and `T-24` enforces the same rule on the
  canonical methodology files, templates, `AGENTS.md`, `README.md` and
  `Knowledge/`. `T-46` extends the scan to the Dossier Product Profile, every
  template and every fixture, and its placeholder rule to the Lite fixture and the
  0.6.0 fixtures. The suite holds two invented names only. A maintainer keeps the real
  list in a private file and names it in `IJOS_PRIVATE_TERMS` (`Docs/provenance.md`).
- **One rule per check.** Each check names the methodology section it enforces.

## What is covered

| Area | Checks |
| --- | --- |
| Evidence provenance and verification state | T-01, T-02, T-02b, T-02c, T-03, T-04, T-08 |
| Social media attribution | T-13, T-14 |
| Owner decisions | T-09, T-10, T-10b |
| Run state and resumption | T-11, T-12 |
| Model authority and engine continuity | T-05, T-05b, T-06, T-07, T-07b |
| Citation layers and the platform `[1]` convention | T-17, T-18, T-22, T-23 |
| Final artifact QA | T-19, T-19b, T-20 |
| Investigative significance and coverage | T-25, T-26, T-27, T-28, T-29, T-30, T-31, T-32 |
| Repository structure, neutrality and terminology | T-21, T-24, T-33 |
| IJOS V5: product type, dossier, product-neutral Core additions | T-34 to T-64 (below) |
| IJOS 0.5.1: Lite Research | T-65 to T-75 (below) |
| IJOS 0.6.0: editorial enforcement and learning, the Corpus Report, geospatial enrichment, process stages and attribution, the four-product architecture | T-76 to T-88 (below) |

`T-19` is a **negative** test: three fixtures are deliberately broken (a blank
page, a filename whose declared language does not match its content, a broken
reference) and the check fails if they are not all detected.

### Significance and coverage

`fixtures/significance.json` holds one conforming, synthetic Synthesis Ledger and a
set of variants, each breaking one rule. A check passes only if the conforming
Ledger is clean **and** every one of its variants produces exactly the violations
it names. Variants marked `"stage": "writing"` are applied after the Checkpoint 2
snapshot, so they model an edit made during Writing.

| Check | Scenario |
| --- | --- |
| T-25 | Important fact, limited conclusion: prominence changes no evidentiary status, confidence or significance |
| T-26 | High significance, low confidence: not demoted, hidden from Checkpoint 2, or excluded without a reason |
| T-27 | Strong evidence, low significance: not promoted, in the Blueprint or during Writing |
| T-28 | Counterevidence: held to the same rules; the rules give identical results when supporting and weakening material are swapped |
| T-29 | No topic drift: every high-significance matter carries an anchor that resolves to the current frame or Ledger |
| T-30 | Summary-layer omission: detected even when a keyword appears in the text |
| T-31 | Frame change: a re-versioned frame, a superseded approval or a later revision makes the Ledger stale |
| T-32 | Vocabulary: `Excluded` is a Disposition, not a significance; every tracked matter has one Disposition |

`T-33` fails if superseded significance terminology, or a raw coverage-directive
label ("Partially Covered", "Open / Unknown", "Excluded with reason", "Out of
Scope"), appears in canonical text, or if its scan no longer catches one of those
labels.

### IJOS V5 (repository 0.5.0)

Every V5 rule is a pure `<rule>_violations(...) -> list[str]` function in
`check.py`. Each check follows the same pattern as T-25 to T-32: it passes only if
its conforming base is clean **and** every broken variant yields exactly the
violations it names. Dossier rules return nothing unless the product type is
`DOSSIER`, so an article run reaches only the product-neutral rules; T-34 re-runs
every broken dossier variant with the product type unset and `ARTICLE` and requires
silence, so a removed gate fails. `AGENTS.md` Restricted data rule 7 covers
publication copy as well as every edition, so T-58, T-59 and T-61 hold their
variants in both `dossier.json` and `article-run.json`. The machine checks fields,
references, presence, vocabulary, currency and leakage; judgments go to
`CHECKLIST.md` (C-11 extended, C-12 to C-20).

| Rule | Source (DS = Dossier Product Profile) | Checks | Reviewer |
| --- | --- | --- | --- |
| Article mode stays story-led; dossier-only text is gated | Skill 02 §§22-23 | T-34, T-47 | — |
| Product selection is semantic, never a keyword | Process §0, Product type | T-54, T-55, T-56 | — |
| COMPACT and COMPREHENSIVE presets; T-48 also reads the DS-3 identical-rules list and parameter table | DS-3, DS-5 | T-35, T-36, T-48 | C-13, C-19 |
| Priority Lenses never delete coverage | DS-3; DS-4 rule 8 | T-37 | C-16 |
| Domain coverage: applicability, resolution, reasons, dated basis | DS-4 | T-38, T-39 | C-12, C-13 |
| Coverage and Significance stay independent | Skill 02 §16; DS-4 rule 7 | T-40 | C-7 |
| Key Judgments and `I-` rows | Skill 02 §§11, 15, 24; DS-6 | T-41, T-57 | C-11, C-14 |
| What We Do Not Know, What to Watch, Scope and limits | DS-4 rule 3; DS-5; DS-6 | T-42 | C-15 |
| Dated negative states | Skill 02 §13 | T-39 | — |
| Editions and the leak audit | DS-9; `AGENTS.md` rule 4; Process §6 | T-43, T-53 | C-17, C-20 |
| Research cut-off | DS-2; Process §3b; Skill 02 §6 | T-44 | — |
| Visual material | Skill 01 Stage 3b; Skill 02 §23; Skill 03 §21 | T-45 | C-18 |
| Case neutrality and placeholders | DS-1; `AGENTS.md` | T-24 (extended), T-46 | — |
| Output-target QA rule | Skill 03 §§21, 27b | T-47 | — |
| Identity resolution beyond accounts | Skill 01 Stage 5b | T-49 | C-17 |
| Relationship claims | Skill 02 §8 | T-50 | — |
| Designations, listings and sanctions | Skill 02 §10 | T-51 | — |
| No restricted value in shared records | `AGENTS.md` rule 6; Process §4b | T-52 | C-17 |
| Adult family members, minors, legal persons, breach data | `AGENTS.md` rule 7; DS-9 defaults A-F | T-58, T-59, T-60, T-61 | C-17 |
| TLP is a handling marking only | DS-9 default G | T-62 | — |
| Exactly three checkpoints; none added in the Skills, the process, the profile or `AGENTS.md` | Process §3; DS-1; DS-11 | T-63 | — |
| Resume and version backward compatibility, including Restricted data on a resumed 0.4.x run | Process §4c; `AGENTS.md` Current state; `Templates/run-state.json` | T-64 | — |

**Metamorphic checks.** T-28 (supporting and weakening material swapped), T-34
(product type unset and `ARTICLE`), T-37 (lenses removed), T-40 (Significance and
Resolution rotated), T-48 (depth preset swapped) and T-57 (`I-` rows removed)
require identical verdicts when a property that must not matter changes. T-34,
T-37, T-40, T-48 and T-57 also run a probe that reads the swapped property, so a
disabled comparison fails its check.

**Mutation testing.** Before 0.5.0 closed, each new `*_violations` function was
replaced by one that returns no violations, each metamorphic comparison was
disabled, the `DOSSIER` gate of each dossier rule was removed, and the T-21, T-24
and T-33 extensions were removed; every such mutant made a check fail (T-46 holds
the self-test of the T-24 labels).

### V5 fixtures

| Fixture | Content |
| --- | --- |
| `dossier.json` | One conforming synthetic COMPREHENSIVE dossier run about a company-and-network subject, with `bases.compact` turning it into a conforming COMPACT run, and the broken variants for T-35 to T-62. Product parameters, frame and lenses, CP1 coverage contract, Domain coverage, dated negatives, Ledger rows with domains, `I-` rows and the Editions field, components, preset parameters, dated sources, same-name person records, relationships and graph edges, a designation with a mirror listing, figures and a Visual Evidence Register, the leak-audit list, data items, a restricted and a distributable edition, shared records and the QA record |
| `article-run.json` | A minimal article run: product type unset, output target `MARKDOWN`, no declared research cut-off and a recorded research-close date, the canonical Checkpoint 2 article payload and an Article Blueprint, a dated negative and the QA record; variants for T-34, T-39 and T-47, and for T-58, T-59 and T-61 in publication copy |
| `product-selection.json` | The synthetic instructions of the process §0 Product intent examples table with their products; variants for T-54 to T-56, T-74 and T-83 that patch the scenario built from the canonical text. A row tagged `case` names a situation in which LITE or CORPUS must not be selected |
| `resume-version.json` | Resume scenarios for T-64 over `run-state.json`, which records neither `product_type` nor `ijos_version` and so reads as an ARTICLE run under 0.4.x; they include the stricter 0.5.0 Restricted data rules, which apply without a switch, and an adult family member in publication copy, which rests on rule 7 and needs one. A run recorded under 0.5.0 does not become a LITE run without a switch, and a run recorded under 0.5.1 gains neither the CORPUS product type nor a 0.6.0 rule without one. A run recorded under the retired `DATA_DRIVEN` type is reported as outside the vocabulary and is never read as a corpus run |

In `dossier.json` and `article-run.json`, every name field holds a placeholder
(`Subject <letter>`, `Company <number word>`, `Authority <letter>`,
`Publication <letter>`), every identifier value matches `ID-<4 digits>-TEST`, and
every URL uses a reserved example domain; T-46 enforces this. Whether fixture prose
carries real-case facts, entities, structure or conclusions is not machine-tested;
a maintainer confirms it. Benchmark dossiers are human comparison references only and
never enter a fixture.

### Lite Research (repository 0.5.1)

The Lite rules follow the V5 pattern: a pure `lite_<rule>_violations(...) -> list[str]`
function, a conforming synthetic base in `fixtures/lite-run.json`, and broken variants
that must each yield exactly the violations they name. Every rule returns nothing
unless the product type is `LITE`. T-72 re-runs every broken Lite variant with the
product type unset, `ARTICLE` and `DOSSIER` and requires silence, so a removed gate
fails; it also requires that the article and dossier fixtures carry no Lite record and
that a Lite-only term appears in the Skills and the process only in a unit that names
Lite. The article-mode reruns of T-34 gained `LITE` as a third flavor, so no dossier
rule reaches a Lite run.

| Rule | Source (LR = Lite Research Product Profile) | Checks | Reviewer |
| --- | --- | --- | --- |
| Question Contract: brief verbatim, required elements, an alternative for each proposition, the owner position never a Finding, open references shown at Checkpoint 1, no invented length | LR-2 | T-65 | C-21 |
| Proportionate collection: a route for each proposition, no fixed engine count, an engine report is neither a basis nor corroboration, no replacement run once the need is met, triggers acted on | LR-3; Skill 01 Stage 9c; Skill 02 §§5, 10 | T-66 | C-22 |
| Completion, escalation and reframing: the four-part closing rule, never a count; out-of-frame matters shown; no silent change of product | LR-4, LR-5; Process §3b | T-67 | C-23, C-24 |
| Editorial Plan at Checkpoint 2: its elements, the source-of-truth language, an outline mapped to Ledger IDs that does not mirror the questions, the proposition placed early, high-significance coverage | LR-6; Skill 02 §§16, 22, 23 | T-68 | C-25 |
| Editorial revision record, Persian and English: the pass runs on the complete draft before the evidence audits and the evidence-delta check follows them (the Core order since 0.6.0), its counts are recomputed from the text of each edition, quoted passages exist in the draft, and it certifies nothing | LR-7; Skill 03 §§19b, 24b | T-69 | C-25 |
| Evidence-delta check after a rewrite, a compression, a translation or a revision: Confidence, qualifiers, link strength, scope limits, references, owner decisions, Dispositions and paragraph traceability | LR-7; Skill 03 §§7, 11, 21, 22, 24b | T-70 | C-10 |
| Language editions: approval order, claims, references, numbers, Confidence, verified calendar conversion, no invented day, translated quotations | LR-8; Skill 03 §21 | T-71 | C-26 |
| Nothing of Lite reaches an article or a dossier run | LR-1; Process §0 | T-72, T-34 (extended) | — |
| The profile states no evidence rule, no length, no engine count, no preset and no further product | LR-1, LR-3, LR-4 | T-73 | — |
| LITE is selected by intent: «تحقیق عمیق» alone, a length limit alone and a short dossier select nothing | Process §0, Product type | T-74, T-54 to T-56 (extended) | — |
| Three checkpoints: Checkpoint 1 stops only on a qualifying item, Checkpoint 3 opens with the reading copy, the second edition is a Checkpoint 3 revision round | LR-8, LR-9; Process §3 | T-75, T-63 (extended) | — |
| A run recorded under 0.5.0 gains no Lite capability without a switch | Process §4c; `AGENTS.md` Current state | T-64 (extended) | — |
| Case neutrality: banned case labels in the profile and every fixture; placeholder names in the Lite fixture | LR-1 | T-24, T-46 (extended) | — |

**What T-69 does and does not read.** The audit check recomputes four counts from the
paragraphs of each edition: self-reference, narration through a relaying outlet, recap
openers, and a paragraph that opens in the other script (in a Persian edition, a Latin
letter). It compares them with the audit record, requires a recorded reason for each
instance left in the text, and requires every passage the record quotes to exist in
the draft the audit read. It does not judge argument, rhythm, register or clarity;
those are C-25.

**Calendar parity.** T-71 converts each Solar Hijri date with an arithmetic conversion
held in `check.py` and compares it with the Gregorian date of the other edition. A
date known only to the month must appear as the Gregorian span it covers; a single
invented day fails.

**Mutation testing.** Before 0.5.1 closed, each Lite rule was replaced by one that
returns no violations, the `LITE` gate was removed, and the text reading of T-69 and
the date comparison of T-71 were disabled; every such mutant made its check fail.

| Fixture | Content |
| --- | --- |
| `lite-run.json` | One conforming synthetic Lite run in Persian and English about a bounded licensing question: the Question Contract, the collection plan with routes, sources and one engine, the closing record, an out-of-frame matter, the Ledger, the Editorial Plan, both editions with their editorial audit records, three versions with evidence-delta records, the final traceability map, the paragraph-level parity record and the checkpoint record; variants for T-65 to T-71 and T-75 |

Every name in `lite-run.json` is a placeholder and its prose is invented. It carries
no fact, person, source or conclusion of a real investigation.

### Editorial enforcement, Corpus Report, geospatial enrichment, process stages (repository 0.6.0)

The 0.6.0 rules follow the same pattern: a pure `<rule>_violations(...) -> list[str]`
function, a conforming synthetic base, and broken variants that must each yield
exactly the violations they name. Where a rule is a sentence of the canon, the check
also mutates the canonical text in memory and requires the mutation to be detected.

Three kinds of rule are tested differently:

- **Core writing rules apply to every product.** T-76, T-77 and T-78 rerun every
  variant with the product type unset, `ARTICLE`, `DOSSIER`, `LITE` and
  `CORPUS` and require the same verdict each time. A writing rule that someone
  gates on a product fails its check.
- **Corpus rules apply to one product.** T-83 reruns every broken variant of T-81 and
  T-82 as an article, a dossier and a Lite run and requires silence, and requires that
  a term of the evidence boundary appears in the Skills and the process only in a unit that names
  the corpus product. T-34 and T-72 have `CORPUS` as a further flavor, so no dossier
  rule and no Lite rule reaches a corpus run.
- **Geospatial enrichment is conditional.** T-84 changes the product type and the
  preset and checks when consideration is owed and when nothing is owed. In a corpus
  run an item from outside the supplied material fails; supplied geography drawn with
  online mapping software passes.

| Rule | Source (CR = Corpus Report Product Profile) | Checks | Reviewer |
| --- | --- | --- | --- |
| Drafting Brief before the draft, naming the catalogue entries and the Knowledge versions it loaded, written from the repository files and the approved synthesis, and saying how the text opens; the opening quoted before and after the pass, with no research apparatus, stacked limit or framing phrase kept in it; Editorial Revision Pass before the evidence audits; a record for each edition whose counts are recomputed from the text; every remaining instance kept for a recorded reason; each quoted revision present in the draft and in the text; no reference, qualifier or tracked matter lost to the pass; no certification; a candidate rule reported at Checkpoint 3; no text corrected or counted against a technique the owner keeps optional | Skill 03 §§19, 19b, 35; Style Guide §9 | T-76 | C-27 |
| Evidence-delta check in every product and after every version, including a second-language edition and a layout version: Confidence, qualifiers, link strength, the process stage asserted, scope limits, references, facts changed without a recorded change | Skill 03 §24b | T-77, T-70 | C-10 |
| Approved text: the owner's version is the base; only instructed passages change; a change forced by evidence is stated and shown to the owner; a comparison covers every paragraph; deleted material does not return; order is kept; a layout pass changes no text; a translation carries what the approved text carries; an open option is the owner's | Skill 03 §26b | T-78 | C-28 |
| Correction capture: classes A to F, strength, status; a case-specific decision is never generalized; promotion needs the owner and repeated or explicit evidence; each class has its own file; a methodology change needs a proposal; nothing is learned from conversation memory or with case content. The shipped register is empty and must be valid as it is. The rules for entries run on a small synthetic register with its broken variants: identifiers, vocabulary, cited rules exist, every catalogue entry has evidence, an owner preference stands in the profile and a shared rule outside it. Valid new entries of every class, and the promotion of an open candidate, are added to it in memory and must pass, so a correct new entry never breaks the check. A researcher's own register is checked with `--config`. A technique the owner keeps optional is marked so in the profile, its index and the register, rests on an owner decision and never stands as a rule | Skill 03 §§30b, 35; `Knowledge/editorial-learning-log.md` | T-79 | C-29 |
| Synthetic before-and-after examples: every catalogue entry has one; the fixture quotes the Style Guide verbatim; a countable signal fires on the text before the correction and not after it; controls show that a signal is an indicator; the edition-drift example keeps the date span and the attribution | Style Guide §§9, 10 | T-80 | C-27 |
| The closed evidence corpus: the boundary and each amendment are owner decisions; an action is judged by its purpose and by whether it brings in a fact about the subject, never by its tool; online software and technical documentation are allowed; a search, a link, a registry, an engine or an archive used for evidence is not; technical material is no source; restricted data is not sent to an external service; outside evidence that entered is removed, rechecked and reported; items are classified by what they are, a screenshot is evidence, an unread item is named, one record is counted once, a system's score is not Confidence and its relationship is an association | CR-2 to CR-6; Skill 01 Stage 3b; Skill 02 §§5, 8, 10, 11 | T-81 | C-30 |
| The corpus report: every statement is one of seven kinds (documented fact, attributed assertion, finding, calculation, marked inference, two-sided contradiction, stated limit), each with its supplied item; a calculation is recomputed from supplied inputs; the source audit answers its six questions, opens no ledger and claims no guarantee; silence is not written as absence; no outside verification is claimed; no system prose, system vocabulary or carrier as narrator; no section the corpus cannot support; the basis stated once and not in the opening; tables, captions and figures from the corpus; three checkpoints with their payloads; no preset; a production request on an approved text opens no other round | CR-4, CR-6 to CR-10 | T-82 | C-30 |
| Gating, limits and selection of CORPUS: silence in other products; the evidence boundary, the freedom of tools and the limits stand in the profile, which names no provider and adds no product; a folder of supplied material, or collected material with research asked for, selects nothing | CR-1, CR-3, CR-4; Process §0, Product type | T-83, T-54 (extended) | — |
| Geospatial enrichment: when consideration is owed for each product; no mandatory map, chapter or source; source class, observation date, precision and one of five statuses; history is not the present; a platform or crowd-sourced layer is not an authority; proximity is not a relationship; no private individual, residence, movement or targeting; no restricted location sent out; in a corpus run no new geography about the subject and no fact read off a base map | Skill 01 Stage 5c; CR-8; Skill 02 §8; `AGENTS.md`, Restricted data | T-84 | C-31 |
| Process-stage claims and attribution: an act belongs to the party the evidence names, with its period, and is not carried over to a partner; similarity shows neither coordination nor a transfer of technology; a stage is a Finding only with its own evidence; harm is not inferred from use; a step to a later stage is a tracked Inference; no assumed order, no score; a documented stage is not withheld; nothing is required where there is no staged process | Skill 02 §8 | T-85 | C-32 |
| Independence: no required data provider, no archive integration and no personal path in the canon, the Knowledge files, the templates and the agent documents; no data platform is named in the methodology, the templates or the process | Skill 01 Stage 5c; CR-1 | T-86 | — |
| Four products: one vocabulary in the process, the run-state template, the agent's manifest and the skill; two dossier presets; the retired type is recognized and offered nowhere; no product restricts the tools of the session: the skill has no hook and no tool list, and no current document, template or agent file describes a tool block | Process §§0, 4c; CR-3, CR-4 | T-87 | — |
| The writing, learning, approved-text and attribution rules stand in the Skills and the Style Guide, with the Persian, English and edition sections | Skill 02 §8; Skill 03 §§19, 19b, 26b, 30b; Style Guide §§2, 3, 10 | T-88 | — |
| A run recorded under 0.5.1 gains no 0.6.0 rule and no CORPUS product type without a switch | Process §4c; `AGENTS.md` Current state | T-64 (extended) | — |

**What T-76 does and does not read.** The check recomputes six countable signals of
the recurring-defect catalogue from the paragraphs of each edition, before and after
the pass: a sentence that opens with a relaying source (RD-01), research apparatus
in the reader text (RD-02), two or more defensive limits in one paragraph (RD-03),
recap openers and repeated sentences (RD-05), framing openers (RD-06), and sentences
over 35 words or, in Persian, calque markers (RD-08). It compares them with the
record, requires a reason for each instance left in the text, and requires each
quoted revision to exist in the draft and in the final text. A signal is an
indicator and never the defect: a kept instance with a reason passes, and the
controls of T-80 hold sentences where the signal is silent on a look-alike and where
it fires on a sentence that is right as it stands. The check does not judge argument,
hierarchy of findings, register or rhythm, and it does not read the eight entries
that have no countable signal; those are C-27.

**What T-84 and T-85 do not read.** They check records: fields, statuses, classes
and what a statement is recorded as. Whether a location matters to a finding, whether
a status is right, and which stage a document really shows are C-31 and C-32.

**What T-81 to T-83 do not read.** They check a synthetic record of a run. They show
that the rules catch an unsupported statement that was recorded as what it is. They do
not prove that a model added nothing from outside the corpus: no automated test can.
That is the source audit of the run (CR-4) and reviewer item C-30.

**Mutation testing.** Before 0.6.0 closed, each rule function of T-76 to T-88 was
replaced by one that returns no violations, the `CORPUS` gate was removed, and a fixed
entry count was put back into the register rule; each of the 22 mutants made its check
fail. Every canonical statement a text rule requires is removed in turn and must be
reported missing.

| Fixture | Content |
| --- | --- |
| `writing-run.json` | One conforming writing run in English and Persian: the Drafting Brief, the sequence of passes, each edition as drafted and as revised with its Editorial Revision Record and its paragraph-level evidence, four versions with evidence-delta records, and the final traceability map; variants for T-76 and T-77 |
| `approved-text.json` | An owner-edited text of four paragraphs, a revision round with two instructions and one change forced by new evidence, the comparison against the approved text, and two alternative bases (a layout pass, a faithful translation); variants for T-78 |
| `editorial-learning.json` | Nine correction records, one for each class and status; variants for T-79 |
| `editorial-examples.json` | The before-and-after examples of Style Guide section 9, quoted verbatim, the edition-drift example with its calendar month, and ten control sentences; variants for T-80 |
| `corpus.json` | One conforming synthetic corpus run: the owner decisions, the boundary with one amendment and the state of the block, seven supplied items, the corpus map, the actions with one refused search, Findings, relationships, a report with its statements, sections, table and figure, and the checkpoint payloads; an alternative base for a production request on an approved text; variants for T-81 and T-82 |
| `geospatial.json` | Three geographical items (an official record, a dated image of a public site, an unverified crowd-sourced entry); variants for T-84 |
| `process-stages.json` | One staged process with three documented stages and four undocumented ones, five statements, three acts with the parties the evidence names, and two links between parties; variants for T-85 |

Every name in these fixtures is a placeholder, no provider or geospatial source is
named, and their prose is invented. They carry no fact, person, place, source or
conclusion of a real investigation.

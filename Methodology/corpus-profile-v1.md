# Corpus Report Product Profile

**File:** `Methodology/corpus-profile-v1.md`
**Version:** v1
**Status:** PROPOSED, NOT VALIDATED (repository 0.6.0; CR-11).
**Product scope:** CORPUS only. An ARTICLE, DOSSIER or LITE run never applies this
file, and none of them inherits its evidence boundary.
**Canonical process:** `Docs/ijos-process.md` defines the pipeline, the three human
checkpoints, auto-continuation and the product type (section 0).
**Core:** Skill 01 (Discovery), Skill 02 (Synthesis) and Skill 03 (Writing) apply to
a corpus run in full, as scoped below. This file points to them and restates no rule
of theirs.

---

## CR-1 Scope and index

**Applies to CORPUS runs only.** The product type is selected under
`Docs/ijos-process.md` section 0 (intent, not regex). With the product type unset,
ARTICLE, DOSSIER or LITE, nothing in this file applies.

**What a corpus run is.** A Corpus Report turns a defined, closed collection of
supplied documents, records, images, datasets and evidence into a coherent,
structured, publication-quality report. The other products begin with a story, a
subject or a question and collect toward it. This one begins with material the
researcher has supplied, takes its facts from that material alone, and asks what it
establishes. The evidence is closed. The tools are not (CR-3).

The work is examination, not discovery: reading everything that was supplied,
extracting and classifying it, weighing it as evidence, reconciling it, finding its
gaps and contradictions, and then building and writing the report. It is not a
formatting service. Where the material already contains an approved analysis, it is
not a second investigation either: the work is proportionate to the condition and
the completeness of the corpus (CR-7, CR-9).

**Provider independence.** The material may come from any lawful and authorized
source: official documents, gazettes, screenshots of registry records, company
filings, court documents, spreadsheets, photographs, scans, earlier research notes,
exported records, supplied graphs, structured datasets, existing reports. No provider
is mandatory, none is preferred and none is named in this file. The origin of each
item is recorded accurately in the run, and no provider's name or branding enters the
report by default (CR-8).

**What this file governs.** The boundary of the corpus, the closed evidence corpus and
how it is held, how Discovery, Synthesis and Writing work inside the boundary, and the
payloads of the three checkpoints. It states no evidence, provenance, attribution,
Confidence, Finding, Significance, lineage or citation rule, and it never relaxes a
Core rule. Where a Core rule is needed, this file points to it.

**No checkpoint.** This profile defines no checkpoint and no stop; it defines
payloads for Checkpoints 1, 2 and 3 only (CR-10).

**No preset.** A corpus run has no depth setting, no score and no numerical threshold.
One run, one product.

**Index.** Each row names the Core location that a clause scopes or gives form to.

| Core location | In a corpus run | Clause |
| --- | --- | --- |
| Process section 0, Product type | CORPUS applies this file | CR-1 |
| Skill 01 Stages 1 to 3b | The authorized corpus is fixed and recorded | CR-2 |
| Skill 01 Stages 5c, 8 to 9d; Skill 02 section 19; Skill 03 section 25 | No evidence from outside the corpus; a gap is a limit or a request to the owner | CR-3 |
| Skill 03 sections 11, 21 to 24b | The existing audits hold the evidence boundary | CR-4 |
| Skill 01 Stages 3 to 7 | The corpus map is the intake record | CR-5 |
| Skill 02 sections 4 to 18 | Evidence is evaluated inside the corpus | CR-6 |
| Skill 02 sections 20 to 24 | Architecture follows the findings and the brief | CR-7 |
| Skill 03 sections 6, 19 to 22, 27, 27b | A report, not an export | CR-8 |
| Skill 03 section 26b | Approved text and production-only requests | CR-9 |
| Skill 01 Stage 7; Skill 02 section 22; Skill 03 section 26 | Checkpoint payloads | CR-10 |

---

## CR-2 The authorized corpus

The authorized corpus is the material the researcher supplied or named for this
report, and nothing else.

1. **Fixed before examination.** Discovery records the boundary: the folders and
   files that belong to the corpus, the date it was fixed, and the owner's statement
   that authorizes it. The boundary is an Owner Decision Register entry
   (`Docs/ijos-process.md` section 3b), and its location is kept in `run-state.json`
   (section 4c, `corpus`).
2. **A folder is a boundary only as named.** Material that sits near the corpus, an
   earlier investigation of the same subject, a personal archive or another project
   is outside it unless the owner names it.
3. **An amendment is an owner decision.** Material supplied later enters by a new
   register entry that names what was added and when, and by a line in the `corpus`
   record. The added part goes through CR-5 before any statement rests on it. An
   amendment widens the evidence by what it names and by nothing else.
4. **The product never changes silently.** Where the report the owner wants cannot be
   written from the corpus, the owner is told so, with the choices: narrow the
   report, amend the corpus, or start a run of another product. Until the owner
   decides, the run stays a corpus run.
5. **Restricted data.** `AGENTS.md`, Restricted data, governs a corpus without
   exception, whatever tool is used (CR-3, rule 2).

---

## CR-3 The closed evidence corpus

**A closed evidence corpus, not a closed execution environment.** The restriction
concerns the factual and evidentiary content of the report. It does not concern the
tools, the software or the network used to do the work.

**Every factual claim and every substantive finding about the subject rests on the
authorized corpus.**

Prohibited, in every stage and by any route:

- further research about the subject: a search for new facts about the persons,
  organizations, companies, events or relationships under investigation;
- further evidence about the subject from a website, a registry, a database, a local
  archive, another investigation, a research engine or an external AI service;
- historical or contextual information that the corpus does not support;
- filling an evidentiary gap from general knowledge;
- a documentary image retrieved from outside and used as evidence;
- an unsupported assumption presented as an established fact.

Permitted, with any suitable and authorized tool, local or online:

- reading, text recognition, image examination, extraction, transcription, translation
  and comparison of the supplied material;
- conversion of supplied records into structured tables, calculation on supplied
  figures with the inputs named, and a deterministic calendar conversion that keeps the
  precision of the source;
- programming languages and libraries, charts, timelines, maps, layout and document
  rendering;
- technical documentation, software help and reference material on a format or a tool,
  read online where the work needs it;
- analysis, synthesis and inference from the supplied evidence (CR-6).

**The test.** Does it bring in a fact about the subject that the corpus does not hold?
Then it is evidence, and it stays out. Does it help to process, calculate, understand
technically or present what the corpus holds? Then it is a tool.

Rules:

1. **Technical material is not a source.** What was read to operate a tool or to solve
   a processing problem never becomes a factual source on the subject.
2. **Permission to use a tool is not permission to send it documents.** The rules on
   confidentiality, privacy, restricted data and authorized processing apply to every
   tool unchanged (`AGENTS.md`, Restricted data).
3. **A link is part of the material.** A URL in a document is recorded and may be
   printed as a locator. Its presence does not authorize taking evidence from the page
   behind it, and the report does not imply that the page was consulted.
4. **A screenshot is evidence of what it shows.** A supplied image of a registry page,
   a gazette, a newspaper or a website is examined, transcribed, translated, cropped
   and used (Skill 01 Stage 3b, class A3 or C). It authorizes no retrieval of further
   entries from that registry or publication.
5. **No claim of external verification.** A matter checked only against the corpus is
   never called independently verified, confirmed elsewhere or current, unless the
   record of that verification is itself in the corpus.
6. **General knowledge fills no gap.** An event, a role, a relationship, a date, a
   publication or an identity that the corpus does not hold is not added, however
   well known it seems. A background sentence the reader needs is written from the
   corpus or left out.
7. **A limit of the corpus is not a reason to leave it.** It is stated (CR-6) or put
   to the owner as a request for material (CR-2, rule 3).

**Examples.** Synthetic cases that illustrate the test. They are not a lookup list.

| Supplied | Permitted | Outside the run |
| --- | --- | --- |
| Company records of Company One | Reading online software documentation to solve an extraction problem; tables; ownership shares calculated from the records; charts, timelines, the finished report | A search for more about the company; a shareholder or a director the records do not show; a registry query to complete them |
| Screenshots of an official gazette | Examining, transcribing, translating and cropping them; using them in the report | Retrieving further gazette entries about the subject without an owner decision |
| A complete, approved analysis with a request for a document | Producing the document; tables and figures from the supplied information; typography and page layout | Adding facts; another research round; rewriting an approved passage without authorization (CR-9) |

---

## CR-4 How the boundary is held

The boundary is held by the methodology: by the records the run keeps in any case and
by the audits it makes in any case. No tool is switched off because the product is
`CORPUS`, and this clause adds no ledger, no checkpoint and no control system.

1. **In the record.** Every Claim, Finding and Inference in the Synthesis Ledger leads
   to an item of the authorized corpus by an exact locator. What has none does not
   enter the Ledger as evidence.
2. **In the writing.** A fact missing from the corpus is an Editorial Research Gap
   (Skill 03 section 25), worked by re-reading the corpus, and never filled in silence.
3. **In the audit.** Before the Machine Final, the factual and source audit (Skill 03
   section 21) also establishes, sentence by sentence where a sentence is
   consequential, that:
   - each substantive factual claim is supported by the authorized corpus;
   - no evidence about the subject entered without an owner decision;
   - each calculation uses supplied data and names its inputs;
   - each inference has an identifiable basis in the evidence;
   - no evidentiary gap was filled in silence;
   - the provenance of each source is preserved.

   Its result is recorded with the other audit results of the run. A statement that
   fails is corrected, limited or removed.
4. **Outside evidence that entered is removed.** It leaves the working record and every
   artifact, what rested on it is rechecked, and the owner is told at the next
   checkpoint. If the material is worth having, the owner decides on an amendment
   (CR-2, rule 3).
5. **What this establishes.** Methodological and editorial compliance. It is not a
   technical guarantee, and no automated test proves that a model never drew on outside
   knowledge.

---

## CR-5 Discovery: the corpus map

Skill 01 applies, inside the boundary. Its purpose here is to establish what the
corpus contains and what it can and cannot support. The product of Discovery is the
corpus map, one compact record.

| Element | Content |
| --- | --- |
| Inventory | Every item, with its type, its size or length, and whether it was read in full, in part or not at all |
| Families | Groups of items that belong together: one case file, one registry, one correspondence, one dataset |
| What each item is | Its origin class (Skill 01 Stage 3b, Axis A): an original or reproduced record, an image of a record, a structured extraction, a system's own summary (B1), a system's inferred relationship (B2), a publication, an investigator's note (E) |
| Verification status | Skill 01 Stage 3b, Axis B, as the material supports it |
| Issuer and date | The authority or author, the date of the document and the date of the information it carries |
| Duplicates and derivatives | Which items copy, excerpt, translate or summarize another. One underlying record is one lineage, counted once |
| Extraction | The persons, entities, events, amounts, places and quotations the report may use, each with an exact locator |
| Contradictions | Where parts of the corpus disagree |
| Gaps | What the requested report needs and the corpus does not hold |
| Coverage | Each part of the requested report set against the material: supported, supported in part, not supported |

Rules:

1. **Every item is read.** An item that cannot be read is named with its effect on the
   report. It is never passed over in silence.
2. **Classified by what it is.** A record keeps the authority of the body that issued
   it, whoever delivered it. A summary, label, score or inferred relationship produced
   by a system never inherits that authority.
3. **A summary is not the document.** Where the corpus holds both, the statement rests
   on the document. Where it holds only the summary, the statement says so.
4. **Identity before analysis.** Persons and entities are matched inside the corpus
   under Skill 01 Stage 5b. A matching name is not an identity.
5. **No research plan.** Skill 01 Stages 8 to 9b do not run. Where Stage 8 would list
   external targets, the corpus map lists gaps. The RESEARCH stage of the run is the
   complete examination of the corpus.

---

## CR-6 Synthesis inside the corpus

Skill 02 applies in full. The corpus is evidence to be weighed, not a set of
conclusions to be written up.

**Identical to every other run, without exception:** source-level provenance and both
provenance axes, evidence-authority classes, verification status, the Claim and
Finding thresholds, the Confidence vocabulary, Significance and its independence from
Confidence, Disposition, contradictions, Unknowns and dated negatives, critical
opposition, lineage, exact source locators, and the Synthesis Ledger as the single
coverage record. A corpus run has no evidence taxonomy and no ledger of its own.

**Synthesis, not summary.** The report may compare, calculate, reconcile, interpret and
conclude. A conclusion may go beyond the wording of a source where it follows
defensibly from the supplied evidence and is identified as a conclusion.

Every statement the report makes is one of seven, and the reader can tell which:

| Statement | In the Ledger | In the text |
| --- | --- | --- |
| A fact documented in the corpus | Claim, with its locator | Stated, with its source |
| What a source asserts | Claim, attributed to that source | Attributed to whoever says it |
| A finding the evidence supports | Finding, with the items it rests on | Stated, with its sources |
| A calculation from supplied data | Claim or Finding, with its inputs | Stated, with its inputs named or traceable |
| An analytical inference from the evidence | Inference (Skill 02 section 15) | Marked as the report's assessment, with its basis |
| An unresolved contradiction | Conflict (Skill 02 section 12) | Both accounts, and what would settle them |
| A limit of the evidence | Unknown (Skill 02 section 13) | "The supplied material does not show ...", once, where it matters |

Rules:

1. **The corpus is not assumed to be complete.** What it does not contain may exist.
2. **Silence is not proof of absence.** A negative is a statement about the supplied
   material on the date it was fixed, never about the world.
3. **A system's relationship is an association.** A graph edge, a shared attribute or a
   "linked to" label becomes a relationship only with the document that shows it,
   typed and dated (Skill 02 section 8).
4. **A system's score is not Confidence.** Confidence comes from the evidence
   (Skill 02 section 11).
5. **Corroboration stays inside its limit.** Two different underlying authorities in
   the corpus may corroborate each other. The report says that they agree, not that
   the matter was independently verified.
6. **Figures that do not reconcile are a Conflict** until the corpus explains them.
7. **Opposing evidence is looked for in the corpus.** Skill 02 section 18 applies to
   what the corpus holds. Where it holds only one side, the report says so.
8. **No loopback leaves the corpus.** A Research Loopback (Skill 02 section 19) or an
   Editorial Research Gap (Skill 03 section 25) is worked by re-reading the corpus.
   What remains open is a stated limit or a request to the owner.
9. **No finding is invented to fill a section.** A section the corpus cannot support is
   dropped from the plan or shown as a limit.

---

## CR-7 Architecture

1. **Built for the reader and the brief.** The structure follows the subject, the
   owner's brief and the significant findings (Skill 02 sections 16, 20 and 21). The
   order of the files, the fields of a dataset and the sequence in which material was
   read decide nothing.
2. **Components are available, not required.** An executive summary, key findings, a
   narrative, subject sections, tables, timelines, graphs, charts, supplied
   documentary images, references and limitations are chosen where they serve the
   report. There is no universal chapter list, and an earlier report is a comparison
   reference, never a template.
3. **One place for each item.** Evidence appears where it does its work. A second
   appearance needs an editorial purpose.
4. **Proportionate.** An incomplete corpus gets examination and synthesis in depth. A
   corpus that already holds a sound analysis gets a check of that analysis against
   its evidence, and then the report. An approved text goes to CR-9.
5. **The Core Blueprint and Ledger are unchanged** (Skill 02 sections 23 and 24). The
   Ledger header records the product type `CORPUS`.

---

## CR-8 Writing and production

Skill 03 applies in full, including the Drafting Brief, the Editorial Revision Pass
and the evidence-delta check (sections 19, 19b and 24b). The standard of this product
is in section 19c.

The report must not read as a database export, a collection of copied passages, a list
of records, a set of reformatted screenshots or an unedited system summary.

1. **The subject of a sentence is the person, the body or the event.** Field names,
   system labels and export headings stay out of the prose (Style Guide RD-01, RD-02).
2. **Supplied prose is a source, not a draft.** Text written by a system, an assistant
   or an earlier report is rewritten from the evidence behind it and never pasted in
   (Style Guide RD-14). The exception is a text the owner approved (CR-9).
3. **An association is worded as what the record shows.** "The two are listed at one
   address in the 2021 filing", not "the two are linked".
4. **Tables are edited.** One row for each person or entity, one spelling for each
   name, variants in the working record.
5. **Charts, timelines and maps carry supplied evidence only.** Any suitable software
   may draw them. Each names the items it rests on. A figure states what it shows, how
   to read it, what was withheld, its date and its source, and figures and tables are
   numbered in one sequence.
6. **Supplied images** follow Skill 01 Stage 3b, Visual material. No documentary image
   from outside is added, and no visual evidence is generated.
7. **Geography from the corpus.** The geographical evidence is what the supplied
   material gives. Mapping software and a base map may present it, at the precision the
   material has. A base map is background: the report draws no fact about the subject
   from it, and no further geographical information about the subject is retrieved.
   Proximity is context and proves no relationship (Skill 01 Stage 5c; Skill 02
   section 8).
8. **References** follow Skill 03 section 21 and point to the supplied item. A link is
   printed as the item gives it. A provider's name appears where provenance requires
   it: in the reference layer, or in the text when the provider's own role matters.
   The consolidated evidence label of Skill 03 section 21 is not applied unless the
   owner decides so for this report. Provenance is never hidden and never credited to
   the wrong body.
9. **The basis of the report is stated once.** One plain sentence says that the report
   rests on the supplied material and gives its date. It stands with the references,
   the limitations or a closing note, not in the summary or the introduction, unless
   the limit changes how the main finding is read.
10. **Final checks.** Skill 03 section 27b applies in full. A link check is technical:
    it shows whether an address opens. What stands there is not evidence unless the
    corpus holds it.

---

## CR-9 Approved text and production-only requests

Skill 03 section 26b governs. In this product two cases are frequent:

1. **An approved text with a layout or production request.** The text is preserved as
   it stands. The run performs the production work and its checks, and may build
   tables and figures from the supplied information where they are asked for. It opens no
   Discovery, no research, no synthesis and no writing round, and it proposes no new
   wording. An apparent error is reported to the owner, not corrected.
2. **An approved analysis with a request for a report.** The analysis is the baseline.
   The run checks it against the evidence in the corpus, reports what does not hold,
   and writes from it. It does not repeat the investigation.

Which case applies is read from the owner's request. Where it is unclear whether a
supplied text is approved, the question is put at Checkpoint 1.

---

## CR-10 Payloads

Every payload opens with the decisions requested, each with its proposed default and
its consequence. Detail stays in named workspace files.

### Checkpoint 1 (Skill 01 Stage 7)

The authorized corpus and its boundary; the intended report; the coverage table of
CR-5 in brief; the items that could not be read; the limits that need an owner
decision, each with its choices (narrow the report, supply material, accept the
limit). This adds no checkpoint.

### Checkpoint 2 (Skill 02 section 22)

The elements of Skill 02 section 22, with the defensible findings, the proposed
architecture and its editorial priorities, the significant contradictions, the limits
of the evidence, and each Finding that rests only on a system's own analysis or on an
investigator's assertion, with its proposed wording. The visibility rule of that
section applies unchanged.

### Checkpoint 3 (Skill 03 section 26)

The elements of Skill 03 section 26, then: the sentence that states the basis of the
report, the result of the audit of CR-4, any corpus amendment made since Checkpoint 2,
and any outside evidence that had entered and was removed.

---

## CR-11 Status and limits

- **Not validated.** No real corpus run has been completed and reviewed by the owner.
  Synthetic demonstrations were made during implementation; they test the path, not
  the product.
- **Earlier definition.** An experimental product with a different rule, which allowed
  supplementary external research, existed in the first local build of 0.6.0. It is
  retired. Its text stays in the repository history (`CHANGELOG.md`), and nothing of
  it applies to a corpus run.
- **The boundary is not a technical barrier.** No control prevents a language model from
  recalling a fact or a session from reaching one. The protection is the locator: a
  statement with no supplied item behind it does not pass the source audit (CR-4). How
  well a run applies it is the reviewer's judgment at the checkpoints.

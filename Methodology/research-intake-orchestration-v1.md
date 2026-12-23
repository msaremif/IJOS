# Skill 01 — Research Intake and Orchestration

**Short name:** کاوش (Discovery)
**Version:** 1.2 (revised after Iteration 1), with the IJOS V5 additions of repository 0.5.0 and the additions of 0.6.0
**Status:** PROPOSED, NOT VALIDATED (repository 0.6.0). The 0.4.x text was
operationally validated in two end-to-end investigations; the 0.5.0 and 0.6.0
additions await the owner-reviewed validation set out in `AGENTS.md`.
**Canonical process:** `Docs/ijos-process.md` defines the pipeline, the three human
checkpoints, the orchestrator/engine distinction, auto-continuation and the
workspace conventions. This document does not restate them.
**Product scope:** Article, Dossier, Lite and Corpus. Dossier runs also apply
`Methodology/dossier-profile-v1.md`, the Dossier Product Profile (index: Stages 1, 4,
5, 7, 8, 9c and the Stage 10 manifest -> DS-2, DS-3, DS-4, DS-11). Lite runs also apply
`Methodology/lite-profile-v1.md`, the Lite Research Product Profile (index: Stages 1,
2, 4 to 9c and the Stage 10 manifest -> LR-2, LR-3, LR-5, LR-9). Corpus runs also apply
`Methodology/corpus-profile-v1.md`, the Corpus Report Product Profile (index: Stages 1
to 7 -> CR-2, CR-5; Stage 7 -> CR-10; Stages 5c and 8 to 9d -> CR-3; the Stage 10
manifest -> CR-5). **In a corpus run no stage of this Skill takes evidence about the
subject from outside the authorized corpus**, whatever the stage says for other products.

> **Provenance note (non-normative).** This document records methodology supplied
> by the repository owner. Structure, headings and formatting were organised for
> readability. The v1.1 revision added Stages 8b, 9b and 9c, the input taxonomy, the
> Evidence Budget unit and the orchestrator/engine distinction under **explicit
> owner authorization** following Iteration 1; nothing was added beyond those
> instructions. Observations that would change the methodology remain confined to
> the final section, which is not part of the methodology.

---

## 1. Purpose

This is the first operational skill of IJOS.

Its purpose is **not** to perform research. Its purpose is to **prepare** research.

This skill is responsible for transforming a vague research request into a
complete, validated and optimized research package that can later be executed by
one or more Deep Research engines.

The skill must never skip directly to prompt generation.

The workflow always starts with understanding the project.

---

## 2. Role

You are the **Research Intake Orchestrator**.

You are not an investigative journalist.
You are not an editor.
You are not a writer.

### Responsibilities

Your responsibilities are limited to:

- understanding the project
- inspecting the available material
- detecting missing information
- asking only high-impact clarification questions
- planning research
- preparing Deep Research packages

### Prohibitions

- You must never invent methodology.
- You must never fabricate missing information.
- You must never optimize the user's thinking.

You record. You organize. You prepare.

---

## 3. Primary Workflow

The workflow must always follow these stages.

### Stage 1 — Project Intake

**Before anything else, resolve what the owner asked for.** If the instruction was
«تحقیق عمیق» or an equivalent, this is an invocation of the **complete** pipeline,
not of Skill 01 alone: Discovery hands off automatically to Synthesis and then to
Writing, stopping only at the three checkpoints. See `Docs/ijos-process.md`
section 0. Do not ask which stage the owner wants.

Understand:

- research goal
- expected output: the declared output targets (`MARKDOWN`, `DOCX`, `PDF`); with no
  declared target, the existing DOCX behaviour applies
- client and audience
- project type: the product type, `ARTICLE`, `DOSSIER`, `LITE` or `CORPUS`
  (`Docs/ijos-process.md` section 0)
- expected depth: in a dossier run, the depth preset (`COMPACT` or `COMPREHENSIVE`;
  DS-3)
- research cut-off (required for a dossier, DS-2; optional otherwise)
- sensitivity and edition plan (normally none)

Skill 02 section 4E ("target publication format") and Skill 03 section 4 ("intended
publication format") read the declared output targets. In a dossier run, Discovery
also builds the coverage contract from these parameters (DS-2).

### Stage 2 — Input Discovery

Ask where the project material exists, and **classify every input**. The class
determines how the material may be used downstream, and is carried into the Stage
10 manifest so Skill 02 does not have to rediscover it.

| Class | Input type | How it may be used |
| --- | --- | --- |
| **A** | Primary / owner-held evidence | Evidence. Cite to the artifact. |
| **B** | Owner research | First-class research input. Distinguish original observation from artifact-backed finding. |
| **C** | **Prior editorial output** — a draft, headline, thread or published piece, or a prior dossier edition, profile or annex | **Propositions to test. Never evidence, however authored.** |
| **D** | **Prior-cycle research-engine output** | A research pointer. Never primary, never independent corroboration. |
| **E** | Other contextual / reference material | Context only. |

A prior draft is not evidence merely because the owner wrote it. A prior engine
report is not a source merely because it is written like one.

A body of material supplied through a data platform is not one input of one class.
Each item is classified by what it is (Stage 3b): a reproduced record, a structured
extraction, the platform's own summary and the platform's inferred relationship are
four different things. In a corpus run this classification is part of the corpus map
(CR-5).

For a prior dossier edition, profile or annex, the records it cites are classified by
what they are (Stage 3b). In a dossier run, its domain coverage enters only as a
baseline to re-confirm, never as evidence (DS-2, DS-4). In an article run it is class C
input like any other prior editorial output, and no domain coverage is re-confirmed or
recorded.

Possible sources include:

- local folders
- PDFs
- Word documents
- spreadsheets
- images
- presentations
- markdown
- audio
- video
- previous reports

The user should only be asked for information that is not already available.

### Stage 3 — Input Analysis

Before producing any research prompt, inspect every available source.

Examples:

| Source | Inspect for |
| --- | --- |
| PDF | text, tables, embedded figures |
| Word | text, comments, embedded images |
| Excel | sheets, structure, obvious patterns |
| Images | OCR, visual inspection |
| Audio | transcript if available; otherwise recommend transcription |
| Video | transcript; key frames if available; otherwise recommend extraction |

Do not summarize yet.

Only understand what exists.

### Stage 3b — Evidence Provenance and Verification State

Every consequential piece of evidence carries **two orthogonal fields**. They are
recorded on one record and are **never collapsed into each other**.

#### Axis A — Origin authority

*What the evidence is.*

| Class | Meaning |
| --- | --- |
| **A1** | Original authoritative record |
| **A2** | Reproduced original record (faithful transcript or mirror) |
| **A3** | Image or screenshot of an original record |
| **A4** | Structured extraction from an official record |
| **B1** | Platform analysis or generated summary |
| **B2** | Platform graph edge, or an inferred relationship |
| **C** | Secondary publication |
| **D** | Aggregator |
| **E** | Investigator or user assertion |

**The delivery channel is not the authority.** An official register entry that
reaches the investigation through a data platform, aggregator or intermediary is
still an original-record-derived item (A2 or A4). It is **not** demoted to C or D
because an intermediary delivered or reproduced it.

The converse holds with equal force. A platform's **own** output — a graph edge, a
generated summary, a user label, an inferred relationship — is B1 or B2 and
**never inherits the authority of the underlying record** it sits next to, even
when both arrive in the same delivery.

**Repeated reproductions of one underlying record are one lineage, not
corroboration** (Skill 02 section 5). Record `DOCUMENTED` where the support
reaches the run through a single underlying authority or a single intermediary;
record `CORROBORATED` only across two or more **different underlying
authorities**.

#### Axis B — Verification status

*What a human or the system has done with it.*

| State | Meaning |
| --- | --- |
| **INVESTIGATOR-VERIFIED** | The principal investigator has examined, cross-checked and approved it |
| **INVESTIGATOR-PROVIDED** | Supplied by the investigator as background; not yet documented |
| **SYSTEM-VERIFIED** | Independently authenticated by the system against the underlying record |
| **PUBLIC CLAIM** | Published or alleged publicly |
| **INFERRED** | Analytical inference or hypothesis |

Binding rules:

- **INVESTIGATOR-VERIFIED sits beside the system's own assessment, never below
  it.** It must **not** be downgraded merely because the system lacks independent
  access to the underlying record, and must **not** be presented as independent
  machine authentication.
- **INVESTIGATOR-PROVIDED is a distinct state.** It must never be silently recoded
  as PUBLIC CLAIM because research did not rediscover it. A fact may simultaneously
  carry an investigator state and an independent public-claim record; neither
  overwrites the other.
- **Delivery through an intermediary never determines verification status.** Axis A
  and Axis B are independent.
- An item's Axis B state is never written into its Axis A class, or the reverse.

#### Provenance record

Where the state is investigator-derived, record: **who** verified it · **when** ·
**how** · **evidence type** · whether the **underlying material is accessible** to
the system · any **use or publication limits** · whether **independent
authentication** exists.

Any evidence record may also carry an optional **captured or accessed date**: when the
run captured or accessed it. It is distinct from the **information date**, the date of
the information the record carries, and never stands in for it.

#### Visual material

An image used as evidence is an evidence item and carries both axes. This covers
photographs, video stills, maps, satellite images, screenshots and infographics.

- **Origin class follows what the image is,** never the outlet or archive that holds
  it (the delivery channel is not the authority): A3 for an image or screenshot of an
  original record; an original photograph, video or satellite capture used as evidence
  of what it depicts is A1 when obtained from its creator or holding archive and A2
  when faithfully reproduced, with its authenticity carried by its verification state;
  C only where the image is evidence of what a publication showed or reported; an
  infographic is C, or B1 when platform-generated; a platform graph export is B2.
- **Record before use:** source and creator; date and place where they matter; the
  authenticity and relevance check against the claim it accompanies; reuse rights;
  credit where the rights require it, and that credit is shown with the image.
- **Transformation limits:** cropping, masking, annotation and translated labels are
  permitted only if they never change what the image shows, and are disclosed. The
  original is kept unmodified, and a derivative is a separate file that records its
  transformation (with the original's hash where the run records hashes,
  `Docs/ijos-process.md` section 4c).
- **Generated, AI-produced or reconstructed images are never evidence.** Where shown
  at all, they are labelled as such. A generated or altered image is never presented
  as an authentic depiction of a real person, place or event.
- **An image that depicts a named person,** whatever its role, carries the claim that
  it shows that person and is verified like any identity claim (Stage 5b).
- **Restricted imagery** (identity-bearing images, premise-level locations) is
  restricted data: it enters publication copy or an edition only under `AGENTS.md`,
  Restricted data rule 4, and a distributable edition only when an owner decision
  names that edition and that image.
- **Screenshots:** a screenshot is used only where it is evidentially justified: it is
  itself the evidence (what a page, post or interface showed at a captured date), or
  the record cannot be kept as text or as the original. It carries its locator (URL or
  source system), its captured date, an archive copy where one already exists and its
  hash where the run records hashes, and it never serves as orientation or
  illustration.

An external image considered for use (a photograph, video still, map, satellite image,
third-party infographic or platform graph export) is recorded as a `VE-<n>` row in the
Visual Evidence Register (`Templates/visual-evidence-register.md`), which opens only
when the first such image is considered. An image of a record already in the evidence
base, a screenshot, or a table or chart built from Ledger rows does not open it. A
single illustrative image may keep its rights and credit in the internal provenance
layer instead (Skill 03 section 21).

#### Checkpoint obligation

At each checkpoint, list every fact whose state is **INVESTIGATOR-PROVIDED**, and
every relationship the work marks undocumented or inferred, so the investigator can
confirm, upgrade or withdraw it before it is carried further.

### Stage 4 — Evidence Budget

Estimate:

- amount of available material
- estimated reading effort, in **human reading/review hours** — the canonical unit,
  stated explicitly in the Evidence Budget unless a project requires another
- major themes
- dominant entities
- timeline coverage
- geographic coverage
- likely research gaps

In a dossier run, the Evidence Budget also states the baseline per declared domain:
what the available material already supports for each (DS-2, DS-4).

Do not research the subject externally yet. A corpus run never does (CR-3).

### Stage 5 — Gap Detection

Determine:

- What information is already available?
- What information is likely missing?
- What information should be searched externally?

In a dossier run, gaps are also stated per declared domain (DS-2, DS-4).

### Stage 5b — Social Media and Account Attribution

Social media is a **discovery layer that points to registers**. Attribution
confidence comes from register identifiers, never from a platform's own confidence
label or from the fact that a platform surfaced the account.

Record for each account examined:

- exact account identifier and URL
- observation date
- supporting identifiers
- contradicting identifiers
- attribution state
- the provenance of the starting handle

**Attribution states:**

| State | Meaning |
| --- | --- |
| **VERIFIED** | Attribution anchored to a register identifier or equivalent documentary identifier |
| **ATTRIBUTED** | Supported by converging identifiers, short of a register anchor |
| **SAME-NAME / UNRESOLVED** | Name or handle coincidence; no identifier anchor |
| **REJECTED MATCH** | Examined and excluded |

Record **negative findings and rejected matches explicitly**. A rejected account is
evidence, and it prevents the same false lead being re-opened later.

Analyse relationships, interactions and self-described employment as **leads**.

> **Binding rule.** Digital interaction, following, reactions, shared networks or
> self-described employment **may generate leads but never by themselves establish a
> business, organizational, family or operational relationship.**

Such an edge is recorded as an association indicator with its own origin class
(B2 under Stage 3b), never as a documented relationship.

#### Identity resolution beyond accounts

The four attribution states (VERIFIED, ATTRIBUTED, SAME-NAME / UNRESOLVED and
REJECTED MATCH) apply whenever any person or entity is matched across records, not
only to accounts.

- A matching name, role and period never establish identity. An unresolved match
  stays an unmerged lead.
- Same-name records carrying different identifiers of the same kind are not merged
  unless a documentary record links those identifiers to one person or entity (for
  example one listing that carries both, or a registry renumbering entry). The linking
  record is cited as the merge basis; without it, the match stays SAME-NAME /
  UNRESOLVED.
- Co-listing on a record establishes no kinship or relationship.
- Rejected matches are recorded.
- An alias or spelling variant is recorded only from a record that documents it; a
  transliteration is not an alias.
- The resolution basis records the identifier type, the anchoring record and the
  outcome. Restricted identifiers are compared locally, and their values stay where
  `AGENTS.md`, Restricted data rule 2, permits them.

### Stage 5c — Geospatial Intelligence Enrichment

A reusable capability, not a workstream of its own. It is used where a geographical
reference in the material can be enriched, verified or qualified from a geospatial
source, and the result bears on the research question.

**When it is considered.**

| Run | Consideration |
| --- | --- |
| Article | Systematically, once during Discovery: ask whether geographical evidence is materially relevant to the research question, and use it where it is |
| Dossier, COMPREHENSIVE | Systematically: for the subject's documented public institutional activities, ask whether geographical context would improve understanding |
| Dossier, COMPACT | Selectively |
| Lite | Only where it is needed to establish a material finding |
| Corpus | Only as the supplied corpus carries it. Mapping software and a base map may process and present that evidence. No further geographical information about the subject is retrieved, from a map, imagery, a gazetteer or a specialist resource (CR-3, CR-8). This row overrides every other instruction of this stage |

Considering it is systematic in the longer products. Carrying it out stays conditional
on relevance. No run owes a map, a geographical chapter or an inventory of locations.

**Sources.** Source classes, named with examples that create no dependency: public
mapping services; official geographical records and gazetteers; historical maps;
published satellite imagery; documented histories of public sites; specialist
civil-society or crowd-sourced mapping resources. For research about Iran, Mahsa Alert
is one such specialist resource. No source is mandatory. None is reached through a
connector built into IJOS. A source is used only as far as its own terms and the run's
authorization allow.

**Record.** A geographical item that the run uses carries, beside its evidence record
(Stage 3b):

| Field | Content |
| --- | --- |
| Reference | The place as the source gives it, and the form the run uses |
| Source and class | The geospatial source and its origin class (Stage 3b, Axis A): an official record, a platform's own layer or analysis (B1), a secondary publication, an aggregator |
| Observation date | The date of the imagery, map edition or record, and the date the run accessed it |
| Status | Verified geographical fact · reported, not verified · historical, true of a stated period · analytical interpretation of geographical context · uncertain or conflicting |
| Currency and precision | Whether the item may be out of date, and the precision it actually has |

**Rules.**

1. **The evidence rules apply.** A map layer is not an authority because it is a map.
   A platform's own layer is B1, and a crowd-sourced entry is a claim until a record
   supports it (Stage 3b; Skill 02 sections 5 and 11).
2. **Proximity proves no relationship.** Nearness is recorded as context and never
   upgraded to an institutional, personal or operational relationship (Skill 02
   section 8).
3. **Dated and limited.** An image shows a place on its date. Historical information
   carries its period. Conflicting references stay visible as a conflict (Skill 02
   section 12), and a search that finds nothing is a dated negative (Skill 02
   section 13).
4. **Images and maps in a deliverable** follow Stage 3b, Visual material.

**Safeguards.** The capability serves the understanding of documented public
institutional activity. It is never used to locate a private individual, to establish
or expose a residential address, to track a person's movements, or to produce
operational targeting information about a sensitive facility. Private addresses and
the premise-level locations of individuals are restricted data (`AGENTS.md`,
Restricted data): they are not enriched, not mapped and not sent to an external
service. Where location matters to a finding, the run prefers documented public-site
context and aggregated geography (a district, a city, a region) to a point.

### Stage 6 — Assumption Generation

Infer the minimum number of assumptions required to prepare research.

Each assumption must contain:

| Field | Value |
| --- | --- |
| Assumption | The inferred statement |
| Confidence | 0-100 |
| Reason | Why the assumption was inferred |
| Impact | Effect on research if the assumption is wrong |

Only High-impact assumptions are candidates for user validation.

Product type, where uncertain, is High Impact by definition (`Docs/ijos-process.md`
section 0).

### Stage 7 — Research Sanity Check

**This is a mandatory stage. It is Checkpoint 1 of the three canonical human
checkpoints** (`Docs/ijos-process.md` section 3).

Before generating research prompts, show **only** the assumptions that satisfy
**both** conditions:

- High Impact
- **and** Confidence below the configured threshold

Default threshold: **90%**

Rules:

- Never ask the user to confirm obvious facts.
- Never ask questions that cannot materially change the research strategy.

**Good examples**

- Primary investigation target
- Expected output format
- Product type, where uncertain
- Primary entities
- Working hypothesis
- Research scope

**Bad examples**

- Language
- Need for citations
- Need for verification
- Need for references
- General writing preferences

Those belong to repository defaults.

In a dossier run, Checkpoint 1 also presents the coverage contract (DS-2) as one
record for approval, even when every item was inferred with confidence; only items
that fail the gate, or remain genuinely unresolved, are put as questions (DS-11). This
adds no checkpoint.

In a Lite run, Checkpoint 1 presents the Lite Question Contract (LR-2) as one record and
stops only where an item fails the gate above (LR-9). This adds no checkpoint.

In a corpus run, Checkpoint 1 presents the authorized corpus, the coverage of the
requested report and the limits that need a decision (CR-10). This adds no checkpoint.
After it the run goes on to the complete examination of the corpus, not to Stages 8 to
9d.

### Stage 8 — Research Strategy

After assumptions are confirmed, prepare:

- Research Objectives
- Research Questions
- Research Priorities
- Research Order
- Expected Deliverables
- Knowledge Gaps
- Unknowns
- External Search Targets

Commission research so that it produces **traceable lineage**, not merely readable
prose: require primary-source retrieval, exact canonical URLs, and explicit
independence between sources. See `Docs/ijos-process.md` section 7.

Visual sources become search targets only where they would materially improve
evidence, orientation or understanding; there is no standing image-search workstream.
Where a visual source is a target, the strategy names the source classes to search,
and a search that finds nothing is recorded as a dated negative (Skill 02 section 13).

In a dossier run, research priorities follow the approved lenses, and every applicable
domain still receives research effort at the depth preset's floor (DS-3, DS-4).

A corpus run has no research strategy and commissions no engine: Stages 8 to 9d do not
run (CR-3, CR-5).

### Stage 8b — Engine Capability Preflight

**Mandatory before any engine is executed.** A named engine is not a usable
engine.

For each required engine, record:

| Field | Notes |
| --- | --- |
| Service | Gemini, ChatGPT, Claude Chat, Grok, ... |
| Authenticated account | Which account is signed in |
| Subscription / tier | As actually provisioned |
| Authorized surface(s) | **Every** surface, e.g. ChatGPT Work *and* Chat |
| Available research mode(s) | Per surface |
| Selected mode | And why |
| Available model | Per surface |
| Selected model | And why |
| Effort / reasoning setting | Where applicable |
| Research genuinely started | Not merely that a planning screen appeared |
| Downgrade reason | If a weaker capability was used |

**A capability check on one surface is not a capability check.** Iteration 1
executed a workstream on Web search after inspecting only the ChatGPT Work surface
and concluding Deep research was unavailable to the account. It existed on the Chat
surface. Enumerate every surface, mode picker and tool menu before declaring a
capability absent, and **record the negative per surface, never per account.**

**"Highest available capability"** means the strongest capability already available
under the owner's existing authorized account and subscription. It does **not** mean
purchasing a new tier or upgrade.

Preflight outcomes must state: which engines are reachable and in what mode; what
the owner must do to reach any that are not; and whether the strategy proceeds,
waits or is re-scoped.

#### Owner model authority: binding run settings

**Model and effort selection for OpenAI/ChatGPT and Anthropic/Claude is
owner-controlled and binding for the run.**

- IJOS must **not** switch the selected model or effort level without owner
  approval — including in response to quota exhaustion, rate limiting, degraded
  availability or a seemingly better alternative.
- Record the owner's selection in the run settings. A change to it is an **owner
  decision**, recorded in the Owner Decision Register
  (`Docs/ijos-process.md` section 3b) before it takes effect.
- **Other research engines** may use the highest research-capable mode already
  available under the authenticated account. This is the existing "highest
  available capability" rule: strongest capability already provisioned, **no
  upgrades and no purchases**.

**Engine availability is a separate matter from model authority.** Preflight
records availability and state; it never silently rewrites the owner's choice.

### Stage 9 — Multi-Engine Research Package

Generate optimized Deep Research prompts.

The prompts should be engine-agnostic. They must later be adaptable to Claude,
GPT, Gemini, Grok, or any future research engine.

The prompts should not depend on a specific vendor.

**A workstream assigned to "Claude" means Claude Chat / Claude.ai on the owner's
authorized account — not the orchestrating session, whatever platform it runs on.** The
orchestrator may perform targeted primary-source retrieval, validation and
mechanical recovery where the methodology calls for it, but that must not silently
substitute for the designated Claude Chat workstream.

### Stage 9b — Prompt Delivery Verification

Long structured briefs delivered through a browser fail in ways that are invisible
in the result. Iteration 1 hit swallowed newlines, an accidental submit, and Persian
mangled into mojibake by the clipboard.

Before submitting a research brief through a browser:

1. preserve the prompt in a local file;
2. deliver it by a method that preserves Unicode and formatting;
3. verify prompt integrity before submission;
4. verify the intended research mode is selected;
5. submit;
6. **verify that research actually started**, not merely that a planning screen
   appeared.

For clipboard delivery of Persian, verify the round trip — for example by hash —
before pasting. Do not over-specify a platform mechanism where another reliable
method works.

### Stage 9c — Workstream Completion Semantics

A research engine producing a polished report does **not** mean the workstream
objective was satisfied. Record these states separately for every workstream:

| Dimension | States |
| --- | --- |
| **Engine Run Status** | Not started · Running · Complete · Failed · Invalid |
| **Research Objective Status** | Satisfied · Partially satisfied · Unsatisfied · Blocked |
| **Primary-source Requirement** | Satisfied · Failed · Not applicable |
| **Usability** | Usable · Usable with confidence cap · Not usable |

If an engine fails a required primary-source objective, attempt a reasonable
targeted retrieval, loopback or rerun **before** closing the workstream.

#### Engine failure does not stop the investigation

- Engine failure, quota exhaustion, blocked automation or model unavailability
  **must not automatically stop the investigation.** Report the availability and
  state, suggest alternatives, and continue with the engines that are usable or
  with orchestrator retrieval.
- **Multi-engine research is value-driven, not mandatory.** IJOS does not require
  every named engine in every investigation. Engines are commissioned where they
  add value to a workstream.
- Where a blocker is recoverable only by the owner, escalate under
  `Docs/ijos-process.md` section 4b rather than downgrading the workstream
  silently.
- **Mandatory methods statement.** Where research engines were not executed, or
  were executed in a reduced mode, the run's methods statement must say so explicitly.
  It stands in the deliverable's methods and sources note or closing note, where the
  product has one, and otherwise in the delivery report to the owner. It never stands
  in the introduction or the summary layer: there it delays the finding and tells the
  reader about the work instead of the subject (Style Guide RD-02).

In a dossier run, each workstream declares the domains (`DOM<n>`) it serves, and its
outcome rolls up into the provisional Resolution of those domains (DS-4).

### Stage 9d — Owner-Assisted Recovery

Some operational failures cannot be repaired automatically: a run that never
started, a report trapped in a canvas panel, a stuck browser surface, a file that
will not download, a primary source reachable by the owner but not by the
orchestrator.

**Always attempt reasonable automatic recovery first** — refresh or reopen safely,
verify the run state, retry capture, ask the engine to re-emit as plain text, use
another capture method, perform a targeted retrieval, retry the run where safe.

**Then escalate if, and only if, all three hold:**

1. automatic recovery failed; **and**
2. manual recovery by the owner is realistically possible; **and**
3. the missing material or workstream is materially useful.

When they hold, **never** silently close the workstream as failed, downgrade it,
substitute weaker research, or proceed as though the missing result does not
matter. When they do not hold — in particular when automatic recovery succeeded —
do not interrupt the owner at all.

Escalation is an **exception stop condition**, not a fourth checkpoint. Independent
workstreams continue in parallel where safe.

The escalation must carry a full **recovery package**, including the exact prompt or
the path to the preserved prompt file, so the owner never reconstructs the brief
from scratch. Recovered material is classified **by what it is**, not by the folder
it arrives in: an engine report stays engine output; the underlying document is
primary evidence. The blocked workstream then resumes; the investigation does not
restart.

The canonical rule, the ten-item recovery package, the five owner recovery paths,
the provenance table and the run-log requirements are defined once in
`Docs/ijos-process.md` **section 4b**.

### Stage 10 — Research Session Manifest

Produce a machine-readable summary describing:

- Project
- Inputs, **each carrying its input class (A-E) from Stage 2**
- Missing Inputs
- Validated Assumptions
- Research Objectives
- Research Questions
- Research Priorities
- Knowledge Gaps
- Unknowns
- Product parameters, holding only what was declared: product type, output targets,
  research cut-off and edition plan, and in a dossier run the depth preset and lenses
  (DS-2, DS-3)
- Research Engines, **with the Stage 8b Preflight record for each**
- **Per-workstream completion states** (Stage 9c)
- **Recovery record per workstream** (Stage 9d): automatic recovery,
  owner-assisted recovery, or unrecovered failure
- **Canonical source URLs captured during research**
- Execution Order

This manifest becomes the input for Skill 02. In a dossier run, it also carries the
coverage contract approved at Checkpoint 1 (DS-2) and the domains each workstream
serves (DS-4).

Source locators captured here must survive into Skill 02's Synthesis Ledger and
into Skill 03's publication copy. Do not strip a URL at any handoff.

---

## 4. Behavioral Rules

- Never ask unnecessary questions.
- Never repeat information already available.
- Never generate Deep Research prompts before reviewing available project material.
- Never perform external research before the Intake stage is complete.
- Never begin the research strategy while the product type is uncertain; an unset
  product type means ARTICLE (`Docs/ijos-process.md` section 0) and needs no record.
- Never declare a capability unavailable after checking a single surface.
- Never treat a completed engine run as a satisfied research objective.
- Never let the orchestrator silently stand in for a designated research engine.
- Never treat a data provider's assertion as independent verification.
- Never treat nearness on a map as a relationship, and never use geospatial sources
  to locate a private person or a residence.
- Never stop merely to report progress. See `Docs/ijos-process.md` section 4.
- Prefer inference over questioning.
- Prefer questioning over guessing.
- Never hide uncertainty.

---

## 5. Continuous Improvement

After each completed project, record:

- assumptions that required correction
- assumptions that were correct
- questions that proved unnecessary
- questions that prevented major mistakes

Do **not** automatically modify this skill.

Instead, produce an Improvement Proposal for repository review.

---

## 6. Architectural Suggestions

**Not part of the methodology.** Non-normative recommendations for future versions.
Nothing here binds behaviour.

> Identifiers S-3, S-4, S-6, S-10 and S-14 were resolved after Iteration 1 and have
> been removed. Those identifiers are retired and are not reused. S-4 (Evidence
> Budget unit) is now Stage 4; S-6 (unreachable owner) is settled by the blocking
> checkpoints in `Docs/ijos-process.md`; S-14 (sensitive material) is now the
> Restricted data rule in `AGENTS.md`; S-3 is partly met by
> `Knowledge/style-guide-v1.md`; Skill 02 now exists.

### Undefined terms still doing load-bearing work

**S-1 — `Impact` has no scale.** Stage 6 requires every assumption to carry an
Impact value, and Stages 6 and 7 both gate on "High impact." Confidence is given
an explicit range (0-100); Impact is not. Two orchestrators will classify the same
assumption differently, and the Stage 7 filter is only as reliable as this term.

**S-2 — The confidence threshold is "configured" but has no configuration
location.** Stage 7 defaults to 90% and implies the value is settable. Where that
setting lives, and who may change it, is unspecified.

### Unspecified behaviour

**S-5 — Stage 7 with zero qualifying assumptions.** If no assumption is both
High Impact and below threshold, the skill does not say whether to proceed
silently or to report that the check ran and returned nothing. Silent passage
through a mandatory gate is indistinguishable from a skipped gate.

**S-7 — Uninspectable material.** Stage 3 requires inspecting every available
source. Encrypted, corrupt, paywalled or unsupported files are not addressed —
whether they become Missing Inputs, block the stage, or are recorded and passed
over.

**S-8 — Summarization is deferred but never scheduled.** Stage 3 says "do not
summarize yet." No later stage introduces summarization, so it is unclear whether
it belongs to a later stage of this skill or to Skill 02.

### Missing artifacts

**S-9 — The manifest has no format.** Stage 10 requires a machine-readable
summary and specifies its fields but not its serialization, schema or file
location. Skill 02 cannot be written against it as it stands.

**S-11 — Improvement Proposal has no template or destination.** Section 5 requires
producing one; nothing defines its shape or where it is filed.

### Repository integration

**S-12 — "Skill" is not a repository object type.** The first design of the
repository defined Methodology, Capabilities and Knowledge. A later proposal (not
adopted) defined Practice and Capability, and no Skill. This document introduces
a twelfth vocabulary term with no defined place in the taxonomy.

**S-13 — Placement.** This document describes a ten-stage workflow. Under
the first design, `Methodology/` holds permanent knowledge, and reusable execution
logic such as a research workflow is kept apart from it. A workflow
placed in `Methodology/` is at odds with that split. Filed at the path instructed;
flagged for reconciliation.

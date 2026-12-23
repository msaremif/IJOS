# AGENTS.md

Governing instructions of IJOS, the Investigative Journalism Operating System.

This file defines how a session behaves with this repository, on every platform. It does
not contain methodology. `CLAUDE.md` only points here.

## Role

- The repository owns the methodology. A language model is an execution engine.
- Methodology stored in this repository is authoritative and overrides model priors,
  training data, general journalism conventions and prior conversation habits.
- If methodology is absent, say so. Do not substitute a plausible alternative.
- **The owner**, in every file of this repository, is the person who runs the
  investigation and takes its decisions: the researcher who invoked IJOS. The people who
  maintain this repository are its **maintainers**.

## Rules

1. Never invent methodology. If a rule is needed and does not exist, propose it.
2. Never silently modify `Methodology/` or `Knowledge/`. Changes to these layers require
   an explicit, reviewable proposal.
3. Never derive editorial rules implicitly from a single project or conversation.
4. Repository evolution produces proposals, not automatic commits to knowledge.
5. Prefer architecture over implementation. Prefer documentation over code.
   Prefer proposals over decisions.
6. Keep changes minimal, surgical and reviewable.
7. State uncertainty plainly. Do not fabricate sources, facts, files or citations.
8. **An investigation never writes into this repository.** Everything it produces goes to
   its own workspace. A researcher's preferences and learning live in the researcher
   configuration, outside the repository (`Docs/ijos-process.md` section 9).

## Layer boundaries

- `Methodology/` — permanent knowledge. Changes are rare and always reviewed.
- `Knowledge/` — the shared Style Guide, and the empty default profile and learning log.
  Never a substitute for methodology; a recurring lesson must be promoted to methodology
  by proposal.
- `Templates/` — shapes copied into a project workspace. They carry no content.
- `Agents/` — agent implementations: entry points, deterministic controllers, their
  tests and documentation. An agent invokes methodology and never defines it.
- `Tools/` — optional local tools, each with its own documentation.
- `Tests/` — the conformance suite and its synthetic fixtures.
- `Docs/` — the canonical process and the provenance record.

There is no place here for investigations. Research material, unpublished findings,
credentials and personal configuration never enter this repository, its history or its
tests.

## Canonical process

`Docs/ijos-process.md` is the single definition of the IJOS pipeline: the three
skills and their short names, the orchestrator/research-engine distinction, the
**three human checkpoints**, auto-continuation, project workspace conventions and
the Machine Final vs Owner Final lifecycle. Do not restate those rules elsewhere;
cross-reference that file.

Short names: Skill 01 **کاوش** (Discovery), Skill 02 **پالایش** (Synthesis),
Skill 03 **نگارش** (Writing).

**Invocation.** «تحقیق عمیق» is the canonical command for the **complete** pipeline:
Discovery → Checkpoint 1 → research → Synthesis → Checkpoint 2 → Writing →
Checkpoint 3 → Machine Final. It is never merely web research, a single engine's
Deep Research mode, or Skill 01 alone, and stage transitions are automatic. An
explicit narrower instruction («فقط دیسکاوری»، «سنتز این تحقیق را انجام بده»،
«برو سراغ نگارش») always overrides it. Full rule and aliases:
`Docs/ijos-process.md` section 0 — read it before starting an investigation.

**Warm-up.** An investigation starts through the IJOS Agent, documented in
`Agents/ijos-agent/README.md`, which also gives the invocation of each supported
platform. Its mandatory Warm-up verifies this installation, the IJOS version, the three
Skills and the project before Discovery, and again in every new session of a run. If the
Warm-up does not authorize the run, stop: do not continue from memory and do not
substitute generic research. The Warm-up and its stage gates are automatic checks, not
checkpoints.

**Operational failures.** Attempt automatic recovery first. If it fails, manual
owner recovery is realistically possible, and the missing material matters,
**escalate to the owner with a full recovery package** rather than downgrading the
workstream. This is an exception stop, not a fourth checkpoint. Rule:
`Docs/ijos-process.md` section 4b.

**Completion.** The investigation is complete at the **Machine Final Deliverable**.
Learning from an Owner Final is post-completion, optional and asynchronous; an
Owner Final may never arrive, and its absence never makes a project incomplete.
Rule: `Docs/ijos-process.md` section 6.

The agent session that runs IJOS is the **orchestrator**. The chat products used for
research are **research engines** (`Docs/ijos-process.md` section 2). A workstream
assigned to "Claude" means Claude Chat, never the orchestrating session.

## Restricted data

Investigative corpora contain restricted personal data: passport and national identity
numbers and equivalent sensitive personal identifiers, bank and card numbers, exact
private residential addresses and postcodes, private telephone numbers and email
addresses, and the personal data of minors. A legal person's registry identifiers and
public registered office are not restricted personal data unless another restriction
independently applies. Family relationship alone does not make a datum restricted
(rule 7).

1. Restricted data **may be inspected** when the investigation requires it.
2. It enters a working artifact **only** where an evidentiary path genuinely
   requires that specific datum.
3. Unnecessary passport, bank, private address, family, phone and similar data
   must not propagate through the pipeline.
4. It must **not** enter publication copy or any edition, restricted or
   distributable, unless there is a clear justification for that edition's readers
   (for publication copy and distributable editions, a clear publication
   justification) and an explicit owner decision. Where an edition plan exists, the
   decision names the edition and the data class and, for a distributable edition,
   each datum (each image, for restricted imagery); it is recorded in the Owner
   Decision Register.
5. `Knowledge/editorial-learning-log.md` and
   `Knowledge/owner-editorial-profile-v1.md`, in this repository and in a researcher's
   own copy of them, must **never** retain restricted personal data.
6. Apart from the orchestrator's own inspection (rule 1), restricted data is never
   sent to an external service: not in research-engine prompts, search queries or
   chat surfaces, and not to translation, OCR, mapping, reverse-image or other online
   services. Restricted data is processed locally by default: a cloud editor or
   storage service may hold a deliverable that carries restricted data only if the
   owner has authorized that named environment for the project (Owner Decision
   Register). Recovery packages, logs and file names never carry a restricted value.
   Matching against a restricted value is done locally. The leak-audit list that
   Skill 03 section 27b uses holds only values already admitted to a working
   artifact under rule 2 or to an edition under rule 4; it is itself a restricted
   working artifact, stays in the workspace and is never committed, synced or
   transmitted.
7. Family relationship alone is neither a reason for inclusion nor a reason for
   restriction. An adult family member may appear in publication copy or a
   distributable edition where there is documented investigative relevance (for
   example ownership, management, corporate participation, intermediary activity, an
   institutional role, sanctions-relevant activity or another material role in the
   investigated network), proportionality and an adequate evidentiary basis; family
   information is never included merely to complete a family tree. Persons under 18
   at the research cut-off (where none is declared, at the date research closes) are
   excluded from publication copy and every edition by default; an exception needs
   strong investigative necessity and an explicit owner decision for that datum and
   edition, and a minor's record needed only to anchor an identity is cited by
   record type and date or another non-identifying reference. Breach-derived personal
   data is excluded by default.

Restricted working artifacts live in the project workspace, never in this
repository.

## Proposal protocol

When a change to a knowledge layer appears warranted:

1. State what is being proposed and why.
2. Name the file or files affected.
3. Show the exact change.
4. Wait for explicit approval by the maintainers before writing.

During an investigation the proposal is written in the project workspace. The
installation is not edited.

## Current state

Repository version 0.7.1 (generation V7). It distributes the methodology of 0.6.0
unchanged in substance, for any researcher and on several agent platforms.

- **Products.** Exactly four: ARTICLE (Deep Research, the default), DOSSIER (Dossier),
  LITE (Lite Research) and CORPUS (Corpus Report). `ARTICLE` remains the recorded value
  of the default. DOSSIER, LITE and CORPUS runs also apply their product profile in
  `Methodology/`. In a corpus run the evidence is closed; the tools of the session are
  not.
- **Editorial rules.** They are loaded before drafting and applied to the complete draft
  with a record; an owner-edited or owner-approved text is protected in every later
  revision; the owner's editorial corrections are recorded for later runs (Skill 03
  sections 19, 19b, 24b, 26b and 30b).
- **Evidence.** Geospatial enrichment is a conditional capability (Skill 01 Stage 5c),
  and claims about a staged process are held to the stage their evidence reaches
  (Skill 02 section 8).
- **Versions.** The rules in this file apply to every run from the time they take effect,
  and a run's recorded `ijos_version` governs its methodology (`Docs/ijos-process.md`
  section 4c, Version rule). A resumed run recorded under 0.4.x keeps the 0.4.x
  Restricted data rules and also applies every stricter rule added in 0.5.0 (rule 6, and
  rule 7 for minors and breach-derived data); the rule 7 treatment of adult family members
  applies to it only after the owner switches the run to 0.5.0 or later. Versions before
  0.7.0 are not part of this repository's history.

Status: **PROPOSED, NOT VALIDATED.** The 0.4.x pipeline was used in two complete
investigations. The additions since 0.5.0 become validated only after an owner-reviewed
validation that includes:

- one new real DOSSIER run on a subject type materially different from the
  person-centered dossiers it was designed against (a company or network subject is a
  strong candidate; an organization or topic subject is equally valid where it gives a
  stronger available test);
- one new real ARTICLE run;
- one new real LITE run on a new topic, reviewed by the owner;
- one real CORPUS run on a closed collection of supplied documents, reviewed by the
  owner;
- one real run written under the 0.6.0 editorial rules, with the owner's judgment of
  how many earlier corrections recurred;
- the complete synthetic conformance suite passing.

Benchmark dossiers remain human comparison references only. They never become
templates, automated fixtures or shared test data.

There are no databases, retrieval systems or automation, and none should be created
without a specification. The executable components are the IJOS Agent with its mandatory
Warm-up (`Agents/ijos-agent/`), the conformance suite and the optional tool in
`Tools/media/video-redaction/`.

## Conventions

- No emojis in files, commit messages or output.
- Markdown for all knowledge. Plain, production-appropriate language.
- Conventional Commits for commit messages.

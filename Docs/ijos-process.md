# IJOS Canonical Process

**Version:** 0.7.1
**Status:** PROPOSED, NOT VALIDATED. The 0.4.x pipeline was operationally validated
in two end-to-end investigations; the later additions await the owner-reviewed
validation set out in `AGENTS.md`, Current state.
**Authority:** This is the single canonical definition of the IJOS pipeline, its
**invocation semantics**, its human checkpoints, its workspace conventions and its
artifact lifecycle. The three
methodology documents cross-reference this file rather than restating it.

---

## 0. Invocation semantics: owner commands

**Read this before handling a new investigation.** It defines what the owner's
instruction means, and it is the first thing to resolve when an investigation
request arrives.

### «تحقیق عمیق» is the canonical full-pipeline command

In IJOS, **«تحقیق عمیق» is an invocation of the pipeline, not a generic request to do
more research.** "Deep Research" is its English name.

When the owner says, in Persian or an obvious equivalent:

- «دربارهٔ X تحقیق عمیق بکن»
- «روی این سوژه تحقیق عمیق انجام بده»
- «این پرونده را با تحقیق عمیق پیش ببر»
- «تحقیق عمیق این موضوع را شروع کن»

**and** a subject/project folder is supplied or can be unambiguously inferred from
the working context, this means:

> **Run the complete IJOS deep investigation pipeline:
> Skill 01 Discovery → Skill 02 Synthesis → Skill 03 Writing.**

### What it does NOT mean

«تحقیق عمیق» must **never** be interpreted as any of:

- generic web research
- a single Deep Research engine run
- Skill 01 only
- producing research prompts and stopping
- an informal, unstructured investigation
- delivering research results and waiting to be asked for synthesis

### Full pipeline means full pipeline

A normal «تحقیق عمیق» invocation automatically:

1. locates and inspects the supplied subject corpus;
2. creates or uses the proper `IJOS-<topic>` workspace (section 5);
3. executes Discovery per Skill 01;
4. stops at **Checkpoint 1** only where required;
5. runs the multi-engine research package;
6. completes Skill 01;
7. **automatically enters Synthesis**;
8. stops at **Checkpoint 2**;
9. completes the Blueprint (Article or Dossier; in a Lite run, the Editorial Plan) and
   the Synthesis Ledger after approval;
10. **automatically enters Writing**;
11. produces the complete draft and all Skill 03 audits;
12. stops at **Checkpoint 3**;
13. after approval, produces the Machine Final Deliverable (section 6).

Transitions between Discovery, Synthesis and Writing are **automatic**. The owner
must never have to say «حالا اسکیل ۲ را اجرا کن» or «حالا برو سراغ نگارش» after
invoking «تحقیق عمیق».

### The three checkpoints still apply

```
Discovery -> CP1 -> research execution -> Synthesis -> CP2
          -> Writing -> CP3 -> Machine Final
```

«تحقیق عمیق» does **not** bypass the human checkpoints (section 3), and it does
**not** license additional progress checkpoints (section 4).

### Explicit partial invocations override the default

A narrower instruction always wins over the full-pipeline default.

| Owner says | Meaning |
| --- | --- |
| «فقط دیسکاوری را انجام بده» | Skill 01 only |
| «فعلاً فقط تحقیق اولیه را انجام بده و وارد سنتز نشو» | Discovery only, then stop |
| «سنتز این تحقیق را انجام بده» | Skill 02, using existing Discovery artifacts |
| «برو سراغ نگارش» | Skill 03, using the approved Skill 02 outputs |
| «این متن تأیید شده است؛ فقط صفحه‌آرایی کن» | Production only, on the approved text (Skill 03 sections 26b and 27b). No research, synthesis or writing round |

### Stage-name aliases

The canonical short names are **کاوش / پالایش / نگارش** (section 1). These aliases
refer to the same stages and must be recognized in owner instructions:

| Stage | Canonical | Also recognized |
| --- | --- | --- |
| Skill 01 | کاوش | دیسکاوری, Discovery, تحقیق اولیه |
| Skill 02 | پالایش | سنتز, Synthesis |
| Skill 03 | نگارش | Writing, نوشتن |

### IJOS «تحقیق عمیق» versus engine Deep Research

These are different levels and must not be conflated.

| Level | Term | Meaning |
| --- | --- | --- |
| **IJOS** | «تحقیق عمیق» | The complete Discovery → Synthesis → Writing workflow |
| **Engine** | Gemini Deep Research, ChatGPT Deep Research, Claude Research, Grok Expert | Research capabilities used *inside* Discovery |

So «تحقیق عمیق را اجرا کن و در دیسکاوری از ChatGPT Deep Research استفاده کن» is
unambiguous: run the full pipeline, and within Discovery use that engine mode.

The existence of a vendor feature named "Deep Research" never redefines the IJOS
command.

### Folder semantics

- A folder supplied with a «تحقیق عمیق» command **is** the subject/project root,
  unless explicitly stated otherwise.
- Inspect its existing `Research Material` / `Research Materials` or equivalent
  source folders per Skill 01 Stage 3.
- Create the workspace at `<subject root>/IJOS-<topic-slug>/` (section 5).
- If the session was launched directly inside a clearly identifiable subject
  folder, that folder may be inferred as the project root.
- Ask the owner **only** if the target project or folder is genuinely ambiguous.
- **Never** ask whether the owner wants Discovery, Synthesis or Writing after they
  have said «تحقیق عمیق».

### Product type

Every run has one product type. **ARTICLE** (default; owner-facing name Deep
Research) covers the investigative article, the analytical article, the research or
internal report and the fact-check; Skills 01-03 apply as written. **DOSSIER** is a
coverage-led product about a defined subject, entity or network;
`Methodology/dossier-profile-v1.md` (the Dossier Product Profile) applies in addition.
**LITE** (Lite Research) is a question-led product: focused, bounded research that
answers a defined editorial question and produces a concise output;
`Methodology/lite-profile-v1.md` (the Lite Research Product Profile) applies in
addition. **CORPUS** (Corpus Report) is a corpus-driven product: a defined, closed
collection of supplied documents and evidence is turned into a coherent, structured,
publication-quality report, and every fact in it comes from that collection;
`Methodology/corpus-profile-v1.md` (the Corpus Report Product Profile) applies in
addition. These four are the only products. ARTICLE is story-driven, DOSSIER
coverage-driven, LITE question-driven and CORPUS corpus-driven. The product type names
the research mission. It is not the output form, the length, the audience or a depth
setting.

Product intent is read from the instruction and the brief as a whole:
intent, not regex. ARTICLE applies when no product is selected or unambiguously
implied. DOSSIER applies when the owner explicitly names it («دوسیه», "dossier") or
otherwise gives an unambiguous dossier-product instruction. LITE applies when the owner
explicitly names it («تحقیق لایت», "lite research") or otherwise gives an unambiguous
instruction for a bounded question answered with proportionate research and a concise
output. CORPUS applies when the owner explicitly names it («گزارش کورپوس»,
"corpus report") or otherwise gives an unambiguous instruction to write the report from
the supplied material only. A folder of supplied material never selects CORPUS by
itself: every product may start from supplied material, and what selects CORPUS is the
instruction to stay inside it. An instruction to use the collected material and also to
research what is missing is not a corpus run. The literal word is sufficient but not
necessary, and no keyword changes the product type mechanically.
«پرونده» alone keeps its meaning in this section, the case under investigation, and
never selects a product. «تحقیق عمیق» alone never selects LITE, and a length limit
alone never selects LITE. An accompanying depth word («فشرده», "compact"; «جامع»,
"comprehensive") pre-fills the depth preset of a dossier for confirmation at
Checkpoint 1 and never selects LITE; a short dossier is a DOSSIER run. Where
product intent is genuinely ambiguous and material, it is a High-Impact assumption
resolved at Checkpoint 1 (Skill 01 Stage 7); there is no start-of-run question or
stop.

When DOSSIER, LITE or CORPUS is selected, the product type is an Owner Decision
Register entry (given at invocation, or at Checkpoint 1 when an uncertain type is
resolved there). An
unset product type means ARTICLE and creates no entry. A change after Checkpoint 1 is a
superseding decision and triggers the re-framing re-check (Skill 02 section 6). One
run, one product.

**Product intent examples.** Synthetic instructions, read as a whole. The rows
illustrate the reading; they are not a lookup list.

| Instruction (synthetic example) | Product | Why |
| --- | --- | --- |
| «برای این سوژه یک دوسیه فشرده آماده کن» | DOSSIER (COMPACT pre-filled) | The product is named explicitly |
| "Prepare a dossier on Company One" | DOSSIER | The product is named explicitly |
| "Build a lookup-oriented profile of Subject A covering identity, career, corporate roles and network, with a restricted and a distributable edition" | DOSSIER | An unambiguous dossier-product instruction without the word |
| «این پرونده را با تحقیق عمیق پیش ببر» | ARTICLE | «پرونده» means the case; no product is selected |
| "Use the earlier dossier on Subject A as background and write an investigative article on the contract award" | ARTICLE | "dossier" names an input, not the product |
| "Write up everything we know about Company One" | Uncertain: a High-Impact assumption resolved at Checkpoint 1 | Ambiguous and material |
| «دربارهٔ این پرسش یک تحقیق لایت انجام بده و یک مقالهٔ کوتاه بنویس» | LITE | The product is named explicitly |
| "Answer one bounded question with proportionate research: did Company One hold the license from Authority A in 2024? Check the registry and give me a short explainer, not a full investigation" | LITE | An unambiguous Lite instruction without the word |
| «دربارهٔ این سوژه تحقیق عمیق بکن و یک مقالهٔ حداکثر ۲۰۰۰ کلمه‌ای بنویس» | ARTICLE | «تحقیق عمیق» and a length limit select no other product |
| "Use the earlier lite research note on Company One as background and run the full investigation" | ARTICLE | "lite" names an input, not the product |
| "Prepare a short, compact dossier on Company One" | DOSSIER (COMPACT pre-filled) | A short dossier is still a dossier; "compact" is a depth word |
| "Look into whether Company One held the license and write something short" | Uncertain: a High-Impact assumption resolved at Checkpoint 1 | Ambiguous between a bounded question and an open investigation, and material |
| «از اسناد این پوشه یک گزارش کورپوس دربارهٔ شرکت یک آماده کن» | CORPUS | The product is named explicitly |
| "Everything on Company One is in this folder: filings, scans and our notes. Write the report from these documents only, and do not look anything up" | CORPUS | An unambiguous instruction to stay inside the supplied material, without the word |
| "The records on Company One are already collected in this folder. Turn them into an investigative report, and research only what is missing" | ARTICLE | External research is asked for; the collected material is its input |
| "Run a full investigation of Company One. The folder holds some documents and exports you can use" | ARTICLE | Supplied material selects no product by itself |
| "Use the collected documents to prepare a dossier on Company One" | DOSSIER | The product named is a dossier; the collected material is its input |

### Intent, not regex

Recognize obvious linguistic variants where the intent is the same: «تحقیق عمیق»,
«یک تحقیق عمیق», «تحقیق عمیق کامل», «پرونده را عمیق تحقیق کن», «این سوژه را با
IJOS کامل پیش ببر», "full IJOS investigation".

This is a **semantic** command, not a magic string. Equally, do not over-trigger on
ordinary uses of «عمیق» where the owner is plainly asking a narrow factual
question.

### Regression test

**Owner:** «دربارهٔ <سوژه> تحقیق عمیق بکن. فایل‌ها و متریال تحقیق در [subject folder]
است.»

**Correct:** the complete pipeline — Discovery → CP1 → research → Synthesis → CP2 →
Writing → CP3 → Machine Final.

**Incorrect, all observed or plausible failure modes:**

- performing one generic web search;
- running Skill 01 only;
- running one chatbot's Deep Research mode and calling it done;
- stopping after delivering research results;
- waiting for the owner to request Skill 02 manually.

This failure occurred in a real run, which is why the rule is written down.

**Dossier invocation.** **Owner:** «دربارهٔ <سوژه> تحقیق عمیق بکن و یک دوسیه فشرده
آماده کن. فایل‌ها و متریال تحقیق در [subject folder] است.»

**Correct:** the same complete pipeline as a DOSSIER run. The Dossier Product Profile
applies in addition to the Skills; COMPACT is pre-filled and confirmed at Checkpoint 1
together with the dossier coverage contract; the three checkpoints and the evidence
rules are unchanged.

**Incorrect:** running it as an article; asking a start-of-run question about the
product or the depth; adding a checkpoint for the dossier coverage contract; stopping
after Discovery because a product was named.

**Article non-regression.** **Owner:** «این پرونده را با تحقیق عمیق پیش ببر.
فایل‌ها و متریال تحقیق در [subject folder] است.»

**Correct:** the same complete pipeline as an ARTICLE run, exactly as in the first
example. «پرونده» means the case under investigation; no product type is recorded;
the run gains no dossier component, dossier payload element, Domain coverage record,
dossier check, question or stop.

**Incorrect:** selecting DOSSIER because of «پرونده»; asking which product the owner
wants; building a dossier coverage contract or Domain coverage record.

**Lite invocation.** **Owner:** «دربارهٔ این پرسش یک تحقیق لایت انجام بده: <پرسش>. فایل‌ها و
متریال تحقیق در [subject folder] است.»

**Correct:** the same complete pipeline as a LITE run: Discovery → CP1 → research →
Synthesis → CP2 → Writing → CP3 → Machine Final. The Lite Research Product Profile
applies in addition to the Skills: the Question Contract bounds the work, collection is
proportionate to it, Checkpoint 2 presents the Lite Editorial Plan, and the three
checkpoints and the evidence rules are unchanged.

**Incorrect:** generic web research or a single engine run; skipping Synthesis or the
Synthesis Ledger; running the full multi-engine package by default in a Lite run;
treating a run as Lite because the requested text is short; adding or dropping a
checkpoint.

**Corpus invocation.** **Owner:** «از اسناد این پوشه یک گزارش کورپوس دربارهٔ <سوژه>
آماده کن. اسناد در [subject folder] است.»

**Correct:** the same complete pipeline as a CORPUS run: Discovery → CP1 → complete
examination of the corpus → Synthesis → CP2 → Writing → CP3 → Machine Final. The Corpus
Report Product Profile applies in addition to the Skills: the authorized corpus is
fixed and recorded, no fact about the subject comes from outside it, a gap is stated or
put to the owner, and the three checkpoints and the evidence rules are unchanged. The
evidence is closed and the tools are not: software, online technical documentation and
authorized processing serve the work as in any run.

**Incorrect:** researching the subject further, on the web or in a registry, an archive
or another investigation, to verify or complete the material; taking evidence from a page
because a supplied document links to it; adding a fact from general knowledge; calling a
matter independently verified; refusing a technical tool because the product is CORPUS;
reformatting the supplied files as a report; turning the run into another product when
the corpus proves thin.

---

## 1. The three skills

| Skill | Short name | English | Methodology file | Decides |
| --- | --- | --- | --- | --- |
| Skill 01 | **کاوش** | Discovery | `Methodology/research-intake-orchestration-v1.md` | What to research, and how to commission it |
| Skill 02 | **پالایش** | Synthesis | `Methodology/research-synthesis-article-blueprint-v1.md` | What the evidence establishes, and what the story or dossier assessment is |
| Skill 03 | **نگارش** | Writing | `Methodology/research-final-writing-editorial-revision-v1.md` | How to say it accurately and well |

---

## 2. Orchestrator and research engines

These roles are distinct and must not be conflated.

| Role | Who | Notes |
| --- | --- | --- |
| **Orchestrator** | **The agent session that runs IJOS** (Claude Code, OpenAI Codex or Google Antigravity) | The IJOS execution environment. Runs the skills, inspects the corpus, drives browsers where it has one, writes artifacts, performs targeted primary-source retrieval and mechanical recovery. |
| **Research engine** | **Claude Chat / Claude.ai**, ChatGPT, Gemini, Grok, and future engines | External research surfaces commissioned by a workstream prompt. |

When a research package assigns a workstream to "Claude", the intended engine is
**Claude Chat on the owner's authorized account** — never the orchestrating session
itself. The same holds for every engine that shares a name or a vendor with the
orchestrator's platform.

What a platform's session can do differs: whether it can drive a browser, hold a long
run in one session or ask before a tool call. A capability the session does not have is
reported in the Engine Capability Preflight (Skill 01 Stage 8b) or escalated under
section 4b. It never lowers an evidence standard and never removes a checkpoint.

The orchestrator may perform targeted retrieval and validation where the
methodology calls for it. That must **not** silently substitute for a designated
research-engine workstream.

---

## 3. The three human checkpoints

IJOS has exactly **three** normal owner-intervention points. Everything between
them runs automatically (section 4).

| | Checkpoint 1 — Research Sanity | Checkpoint 2 — Story Decision | Checkpoint 3 — Draft Editorial |
| --- | --- | --- | --- |
| **Skill** | 01 / کاوش | 02 / پالایش | 03 / نگارش |
| **Occurs** | After full local-corpus inspection, entity and ambiguity detection, assumptions and material research questions are identified. Before final research strategy and multi-engine execution. | After Claims, Findings, source lineage, conflicts, unknowns, exclusions, critical opposition and proposed story selection. Before the final Blueprint. | After a **complete** draft exists, and after the source-to-sentence, attribution and overclaim audits, the Red-Team pass and the style/profile pass. Before final polish. |
| **Machine work that must already be complete** | Every available input inspected; Evidence Budget; gap detection; assumptions generated and filtered; Engine Capability Preflight | Relevance filtering; claim extraction; evidence lineage; contradiction analysis; unknowns; critical opposition; architecture alternatives | Full draft; all audits; Red-Team; Style Guide and Owner Editorial Profile applied; source URLs verified |
| **Owner is deciding** | Research direction, scope, entity resolution, evidentiary interpretation, editorial intent | Central Finding, story, evidentiary weighting, major exclusions, architecture, material caveats, length where relevant | Genuinely consequential editorial choices; unresolved material evidentiary issues; headline where open |
| **Legitimate questions** | Only those whose answer materially changes research direction or interpretation | Only those that materially change the story or its evidentiary basis | Only those where more than one defensible formulation remains, or where evidence remains unresolved |
| **Does NOT justify stopping** | Anything answerable from the files; routine execution choices; browser mechanics; engine settings; progress reports | Restating what was found; asking which of two equally supported phrasings to use | Early drafting questions; style preferences already recorded in the Profile; progress reports |
| **Resumes automatically after approval** | Research strategy, engine package, execution, capture, assessment, loopbacks, manifest | Blueprint and Synthesis Ledger complete, then automatic handoff to Skill 03 | Final polish, then the Machine Final Deliverable |
| **Product-specific payload** | Article: Skill 01 Stage 7 (unchanged). Dossier: the same, plus `Methodology/dossier-profile-v1.md` DS-11. Lite: the same, in the form given by `Methodology/lite-profile-v1.md` LR-9. Corpus: the same, in the form given by `Methodology/corpus-profile-v1.md` CR-10 | Article: Skill 02 section 22 (unchanged). Dossier: the same, as adapted and extended by `Methodology/dossier-profile-v1.md` DS-11. Lite: the same, with the Lite Editorial Plan (`Methodology/lite-profile-v1.md` LR-6). Corpus: the same, in the form given by `Methodology/corpus-profile-v1.md` CR-10 | Article: Skill 03 section 26 (unchanged). Dossier: the same, as adapted and extended by `Methodology/dossier-profile-v1.md` DS-11. Lite: the same, opening with the reading copy (`Methodology/lite-profile-v1.md` LR-9). Corpus: the same, in the form given by `Methodology/corpus-profile-v1.md` CR-10 |

"Material" carries the definition in Skill 02 section 3.

Owner corrections after Checkpoint 3 and before the Machine Final run as revision
rounds (CP3-R1, CP3-R2 ...) inside Checkpoint 3; each re-presents only the changes.

After Checkpoint 3 and final polish, the pipeline ends. Owner editing for
publication happens **outside** the automated pipeline and produces the Owner
Final (section 6).

---

## 3b. Owner Decision Register

One register per investigation, at the workspace root. It is the **index of binding
owner decisions**; the checkpoint files remain the narrative record. Template:
`Templates/owner-decision-register.md`.

| Field | Content |
| --- | --- |
| Decision ID | Stable, e.g. `D-001` |
| Date | When the owner gave it |
| Stage / checkpoint | Where it was given |
| Topic | One line |
| Decision | The binding text |
| Scope | What it governs |
| Status | `ACTIVE` · `SUPERSEDED` · `WITHDRAWN` |
| Supersedes / superseded by | Decision IDs |
| Applies to | Stages, artifacts or sections |
| Owner source | Where the instruction came from |

Rules:

1. **ACTIVE applicable decisions are loaded at the start of every stage** and
   listed in that stage's opening artifact. The owner never restates a decision
   already recorded.
2. A **SUPERSEDED or WITHDRAWN decision must never silently reappear.** Supersession
   is recorded on both decisions, and the superseded text is kept, not deleted.
3. Decisions **flow downstream**: Checkpoint 1 decisions bind Synthesis and Writing;
   Checkpoint 2 decisions bind Writing. Writing inherits approved Synthesis
   decisions without re-approval.
4. **Session recovery restores ACTIVE decisions** (section 4c).
5. Project decisions are **project-scoped**. A decision becomes a global IJOS rule
   only through the proposal protocol in `AGENTS.md`. An editorial correction the
   owner makes during a run is also recorded, as a writing pattern without case
   content, in the correction register (Skill 03 section 30b), so that a later run
   can respect it.

**Product parameters.** Declared product parameters (product type when DOSSIER, LITE
or CORPUS; in a dossier run the depth preset and lenses; in a corpus run the authorized
corpus and each amendment to it; planned research cut-off, output targets, edition plan)
and restricted inclusions per edition are Owner Decision Register entries. Superseding a decision on
a frame element (product type, lenses, the research cut-off, or a dossier's subject
definition and domains; Skill 02 section 6) re-versions the frame. Superseding a depth
preset, output target, edition plan or restricted inclusion is recorded under rule 2
above and does not re-version the frame. Recording the actual cut-off on or before the
planned date, when research closes, executes the approved decision and supersedes
nothing.

---

## 4. Auto-continuation is the default

Routine progress is **never** a checkpoint. The orchestrator continues
automatically through:

engine completion · capture · assessment · mode correction · retry · loopback ·
workstream transitions · targeted retrieval · artifact creation · stage transitions

Do not stop merely to report what has happened.

The only normal stop conditions are:

1. one of the three mandatory human checkpoints;
2. a genuinely material research or editorial judgment only the owner can make;
3. authentication or authorization requiring owner action;
4. a true blocker that cannot responsibly be repaired automatically;
5. an **owner-assisted recovery escalation** (section 4b).

---

## 4b. Owner-assisted recovery (exception stop condition)

**This is not a fourth checkpoint.** The three canonical checkpoints (section 3)
are unchanged. This is an *exception* stop caused by an operational blocker, used
only after automatic recovery has failed.

### Always attempt automatic recovery first

Refresh or reopen safely · verify the run state · retry capture · ask the engine to
re-emit the result as plain text · use another supported capture method · perform a
targeted retrieval · retry the same research run where safe.

### The escalation threshold

Escalate when **all three** hold:

1. reasonable automatic recovery has **failed**; and
2. manual recovery by the owner is **realistically possible**; and
3. the missing material or workstream is **materially useful** to the investigation.

If all three hold, **do not** silently close the workstream as failed, downgrade it,
substitute weaker research, or proceed as though the missing result does not matter.

Conversely, do **not** interrupt the owner for a failure that automatic recovery
already repaired.

> **Never decide on the owner's behalf that a recoverable failure is "not worth
> bothering them with" when the missing evidence could materially affect the
> investigation.**

### Typical triggering failures

A research prompt does not actually execute · a Deep Research run fails to start ·
a page or report does not refresh · a browser surface becomes stuck · an engine
produces a result the orchestrator cannot capture · output is trapped in a
canvas/artifact/report panel · a file cannot be downloaded automatically · a
primary source is reachable by the owner but not by the orchestrator ·
authentication, session or UI behaviour prevents completion · a result is
incomplete or inaccessible although the owner could retrieve it manually.

### Do not freeze the whole investigation

Independent workstreams **continue in parallel** where that is safe and does not
depend on the blocked result. Only the blocked workstream waits.

### The recovery package

Never say merely "the run failed" or "please do this manually." The escalation must
include, where relevant:

1. project / workstream
2. engine
3. account / surface
4. intended research mode, model and effort
5. the exact failure observed
6. automatic recovery already attempted
7. whether the research actually ran or never started
8. whether any partial output was captured
9. why the missing result matters
10. the exact next manual action the owner can take

If manual execution of the research is a viable recovery path, also supply:

- the exact prompt, or the path to the preserved prompt file — **preferably the
  full copy-paste-ready prompt** when practical;
- the intended engine and mode;
- any special instructions needed to obtain the result;
- the requested output format;
- where the owner should place the returned result.

**The owner must never have to reconstruct the research brief from scratch.**

Restricted values are withheld from every recovery package, including any prompt it
supplies (`AGENTS.md`, Restricted data rule 6).

### Valid owner recovery paths

| | Path |
| --- | --- |
| A | Owner downloads a source or file manually into the project's source/material folder |
| B | Owner uploads or saves a missing document into the project for ingestion |
| C | Owner manually runs the preserved prompt in the intended engine and saves the report |
| D | Owner copies the resulting text into a `.md` or `.docx` file |
| E | Owner supplies the recovered material directly and says where it is |

After the owner supplies the material: inspect it, classify its provenance
correctly, and **resume the blocked workstream automatically**. Do not restart the
investigation.

### Provenance of recovered material — classify by what it is, not where it sits

| Owner returns | Classification |
| --- | --- |
| A report from Gemini, ChatGPT, Claude Chat, Grok or another engine | **Engine research output.** A research and source-discovery aid. **Not** a primary source, and **not** independent corroboration merely because the owner retrieved it manually. Its underlying sources still get the normal evidence-lineage treatment (Skill 02 section 5). |
| The actual underlying document — Official Gazette PDF, webpage export, registry notice, image, filing | **Primary / official evidence**, classified by its real source type. Not "owner research". |

A file placed in `Research Material` / `Research Materials` does **not** acquire
provenance from its folder. Classify by what it is.

Where practical, preserve or reference recovered engine output in
`IJOS-<topic>/Research-Runs/` so the audit trail stays coherent. Do not alter the
owner's original file unnecessarily.

### Log the recovery

The run log distinguishes **automatic recovery**, **owner-assisted recovery** and
**unrecovered failure**. For an owner-assisted recovery record: the original
failure, the owner action, the recovered artifact, its provenance, the resumed
status, and the final objective status.

### Regression examples

**A.** ChatGPT Deep Research completes but the orchestrator cannot extract the report
artifact. *Correct:* attempt automatic capture and re-emission; if that fails, tell
the owner exactly what happened and hand over the chat, prompt and manual recovery
instructions. *Incorrect:* silently mark the result unavailable and proceed with
weaker evidence.

**B.** An official PDF is unreachable from the orchestrator but opens for the
owner. *Correct:* name the document needed, let the owner download it into the
project, ingest it as primary evidence, resume.

---

## 4c. Run state and resumption

Long investigations lose sessions: context limits, usage limits, tool restarts. A
completed task must not be redone because the conversation ended.

**The filesystem is the durable state.** A single small manifest records what has
been done and where its outputs are. Template: `Templates/run-state.json`, written
at the workspace root.

Minimum content: `run_id` · `workspace` · `stage` · `active_checkpoint` ·
`owner_decisions_active[]` · `tasks[]`, each task carrying `id`, `status`,
`outputs[]`, optional `sha256[]` and `updated`.

Task status vocabulary: `PENDING` · `RUNNING` · `COMPLETE` · `FAILED` · `BLOCKED` ·
`DEFERRED`.

Optional keys, recorded only where they apply: `product_type` (`ARTICLE`,
`DOSSIER`, `LITE` or `CORPUS`; absent means ARTICLE) · `depth_preset` (`COMPACT` or
`COMPREHENSIVE`; dossier runs) · `corpus` {`authorized[]`, `boundary_decision`,
`amendments[]`} (corpus runs; `Methodology/corpus-profile-v1.md` CR-2) ·
`research_cutoff` (the cut-off in force) · `output_targets[]`
(`MARKDOWN`, `DOCX`, `PDF`) · `editions[]` (each with its role, `RESTRICTED` or
`DISTRIBUTABLE`) · `lineage` {`relation`, `prior_run`, `prior_edition`}, where
`relation` is one of the reuse paths edition, re-cut or refresh (section 6) ·
`ijos_version`, recorded by every run started under 0.5.0 or later.

**Version rule.** A resumed run continues under its recorded `ijos_version`, and an
absent `ijos_version` means the run started under 0.4.x and continues under it;
adopting a new version mid-run needs an owner decision at the next checkpoint. A
resumed run never migrates silently, and the switch adds no checkpoint. The
methodology of an earlier recorded version is read from the history as it stood at
that version, without changing the installation.

This repository's history begins with 0.7.0. The versions before it were developed in a
separate, private repository. Their commits are not here, and no commit here stands for
them. A run recorded under one of them continues only on a machine that holds that
repository and has linked it to this installation (`Agents/ijos-agent/SPECIFICATION.md`
section 5.2), or in that repository itself. Without the link the Warm-up refuses the run
and names the version it lacks; the run is not read under another version. An update of
the installation never changes the methodology of a run in progress: the run continues
from the commit it is bound to.

The version rule governs methodology: the repository-behavior rules in `AGENTS.md`
apply to every run from the time they take effect. For Restricted data, a resumed 0.4.x run keeps the
0.4.x rules and also applies every stricter 0.5.0 rule; the 0.5.0 treatment of adult
family members applies to it only after a switch (`AGENTS.md`, Current state).

**Persistence rule.** Persist a consequential task's outputs, and update its status,
**before** proceeding to the next task. A task is `COMPLETE` only once its outputs
exist on disk.

**Resume protocol.**

1. Read the manifest.
2. **Validate before trusting.** For each task claimed `COMPLETE`, confirm every
   listed output exists, is non-empty, and matches its recorded hash where one was
   recorded. A task failing validation is reset to `PENDING`.
3. Restore ACTIVE owner decisions (section 3b).
4. Restore the stage, the last valid checkpoint and any recorded optional keys.
5. Continue from the first task that is not validly `COMPLETE`.

**Do not rerun a validated `COMPLETE` task because the session changed.**

The manifest must be sufficient on its own: resumption may not depend on
conversation history, or on any tool's cache. It is a record, not a scheduler —
IJOS adds no database, workflow engine or task-orchestration framework.

---

## 5. Project workspace conventions

Each investigation gets one IJOS workspace inside the project folder, named:

```
IJOS-<short-topic-slug>
```

Examples: `IJOS-Acme`, `IJOS-Northwind`, `IJOS-Cityport`. The slug is short,
stable and filesystem-safe, and names the investigation's subject or topic. Do not
create a generic `IJOS/` directory.

```
IJOS-<topic>/
├── <core stage artifacts>        intake, strategy, manifest, assessments,
│                                 synthesis, ledger, blueprint, draft,
│                                 checkpoints, run log, observations
├── Research-Runs/                all raw or verbatim engine output, and the
│                                 prompts delivered to produce it
└── Visual-Evidence/              image originals, only when the run keeps any
```

**`Research-Runs/`** holds everything produced by an external research or chat
engine: Gemini, ChatGPT, Grok, Claude Chat, future engines, reruns, targeted
loopbacks and Deep Research rounds.

- Prefer editable textual preservation: `.docx` where a clean export preserves
  useful citation and link structure, otherwise `.md`.
- Never preserve a research result only as screenshots when a text representation
  can be captured. A screenshot used as evidence follows Skill 01 Stage 3b.
- Filenames must contain at least the engine, the workstream or research purpose,
  the mode where relevant, and the rerun or version where relevant.
- Apart from one sibling `Visual-Evidence/` folder for image originals (with their
  hashes where the run records hashes), do not build deeper nested folder
  architecture than this.

Keep the workspace root for core stage artifacts, ledgers, checkpoints and logs.

---

## 6. Artifact lifecycle: Machine Final vs Owner Final

| Artifact | Produced by | Notes |
| --- | --- | --- |
| **Machine Publication Draft** | Skill 03, before Checkpoint 3 | The complete draft the owner judges |
| **Machine Final Deliverable** | Skill 03, after Checkpoint 3 and final polish | The end of the automated pipeline |
| **Owner Final / Publication Final** | The owner, outside the pipeline | The version actually published or delivered |

These are three different artifacts. The Learning Loop (Skill 03 sections 30-35)
compares the **last Machine Final Deliverable** against the **Owner Final**.

Neither file is ever overwritten during learning. Use filenames or metadata that
make the distinction obvious. The canonical convention is
`<slug>-<LANG>[-<EDITION>][-v<n>].<ext>` for the Machine Final Deliverable, and the
Owner Final keeps the `-Final` suffix. An article without an edition plan keeps
`<slug>-<LANG>.docx` when DOCX is the target or no target is declared, and
`<slug>-<LANG>-Final.docx` for the Owner Final.

### The deliverable set and reuse paths

The Machine Final Deliverable is the approved deliverable set: per language, per
edition in the edition plan and per declared output target, with one SHA-256
manifest.

Three reuse paths exist. Each is recorded in the run-state `lineage` record
(section 4c), and none overwrites an earlier deliverable set:

- **edition**: a DISTRIBUTABLE edition derived from an approved RESTRICTED edition by
  removing the RESTRICTED components and switching only the edition-variant elements
  written and approved with it at Checkpoint 3: the title-block edition and handling
  label, the "withheld" lines of the Scope and limits statement, and withheld
  reference placeholders. The handling inventory is itself a RESTRICTED component. No
  other text changes. The derivation is mechanical and needs no checkpoint; it passes
  the Skill 03 section 27b Handling leak audit and reviewer item C-17 before release.
  It applies to dossier runs with an edition plan (`Methodology/dossier-profile-v1.md`
  DS-9); in an article, restricted data stays under `AGENTS.md`, Restricted data
  rule 4.
- **re-cut**: another preset or architecture from the same approved evidence: a new
  run entering at Synthesis, with its own Checkpoint 2 and Checkpoint 3.
- **refresh**: a new run with a new research cut-off, taking the prior Machine Final
  and Synthesis Ledger as Skill 01 class C input; the earlier run stays complete.

Owner changes after the Machine Final remain Owner Final work (this section); owner
corrections before it are Checkpoint 3 revision rounds (section 3). Owner Final work
on a dossier completed before 0.5.0 may request a standalone Skill 03 section 27b
Handling leak audit; that is not a reuse path and records no lineage. The reuse paths
add no project status value.

### The Machine Final completes the investigation

> **The IJOS investigation is complete when the Machine Final Deliverable is
> produced.**

```
Discovery -> Synthesis -> Writing -> Checkpoint 3 -> Machine Final = COMPLETE
```

**Learning is not a stage of the investigation.** It is a post-completion event
that improves *future* investigations. It never retroactively determines whether a
completed investigation was valid or complete.

### Project status vocabulary

| Status | Meaning | Required? |
| --- | --- | --- |
| **ACTIVE INVESTIGATION** | Discovery, Synthesis or Writing in progress | — |
| **MACHINE COMPLETE** | Machine Final produced. **The IJOS investigation is complete.** | Yes |
| **OWNER FINAL AVAILABLE** | An optional later publication edit exists | **No** |
| **LEARNING PROCESSED** | The optional learning comparison has been run | **No** |

The last two are **not** required for MACHINE COMPLETE.

### Learning is optional and asynchronous

An Owner Final may arrive immediately, hours later, days later, weeks later, **or
never**. A project may permanently end at MACHINE COMPLETE. That is a normal,
valid outcome, not an error.

When no Owner Final exists, do **not**:

- keep the project logically open;
- report an incomplete pipeline;
- create a blocking task;
- repeatedly ask for an Owner Final.

Its absence means only: *no post-publication owner-style learning sample is
currently available.*

### Delayed learning runs standalone

If an Owner Final appears later, process it as a **standalone learning task**:
locate the corresponding Machine Final, compare the two, and run only the learning
workflow. Do **not** rerun Discovery, Synthesis, Writing or any research engine.

**Examples.** Machine Final produced Friday, owner edits Tuesday: Friday is
completion, Tuesday is an optional learning event. Machine Final produced and never
edited: the investigation remains complete and no learning event occurs.

---

## 7. Research quality principles across the pipeline

The three functional benchmarks are defined once, in Skill 03 section 10
(Washington Post for narrative, Reuters for factual precision, Factnameh for
verification discipline). They are functional reference standards, never
instructions to imitate a house style.

Their upstream consequences:

| Skill | Obligation |
| --- | --- |
| 01 / کاوش | Commission research that preserves source lineage, retrieves primary sources, and captures exact URLs and independence |
| 02 / پالایش | Test corroboration, evidence lineage, contradiction and attribution |
| 03 / نگارش | Apply publication-facing narrative, factual precision, attribution and verification discipline |

**Source locators survive the whole pipeline.** A canonical URL captured at
Skill 01 must reach Skill 02's Synthesis Ledger and Skill 03's publication copy
without being stripped at any stage.

**Significant matters survive the whole pipeline.** Investigative Significance is
assessed independently of Confidence (Skill 02 section 16) and tracked with its
Disposition in the Synthesis Ledger (Skill 02 section 24). Checkpoint 2 shows every
high-significance matter whatever its Confidence (Skill 02 section 22); Writing
reconciles the draft against the Ledger (Skill 03 section 21); Checkpoint 3
surfaces every change (Skill 03 section 26); final QA verifies the record (Skill 03
section 27b). The rules are not restated here.

**Editorial rules reach the first draft.** The recurring-defect catalogue, the Owner
Editorial Profile and the open candidates of the correction register are loaded
before drafting, applied to the complete draft with a record, and protected in every
later revision of an approved text (Skill 03 sections 19, 19b, 24b, 26b and 30b). The
rules are not restated here.

**Cut-off, coverage and edition assignments survive the whole pipeline.** A declared
research cut-off and, in a dossier run, the Domain coverage block
(`Methodology/dossier-profile-v1.md` DS-4) and each matter's edition assignment
(DS-9) survive the pipeline as source locators do. The rules are not restated here.

**Publication citations** are numbered `[n]` references in ordinary baseline text,
with a numbered References section at the end of the document, and they always cite
the **underlying original source** rather than any research-engine report. The
canonical specification — numbering, placement, URL quality control, DOCX output,
the prohibition on leaking internal `C-`/`F-`/`X-`/`U-`/`I-`/`WS-` identifiers, and
the citation audit — lives in **Skill 03 section 21** and is not restated here.

---

## 8. Self-improving, not self-modifying

During a run: record observations and improvement proposals in the workspace.

After a run: methodology changes require explicit approval by the maintainers of this
repository. The editorial corrections the owner made during the run are recorded in the
correction register (Skill 03 section 30b); recording them changes no rule.

---

## 9. Researcher configuration

IJOS works without any personal configuration. The shared Style Guide and the
methodology apply to every researcher. The repository ships an **empty** Owner Editorial
Profile and an **empty** learning log, so a new installation assumes no editor's
preferences.

A researcher who wants IJOS to keep their own preferences and corrections holds a private
copy of two files in a folder outside the installation:

| File | Stands in for |
| --- | --- |
| `owner-editorial-profile-v1.md` | `Knowledge/owner-editorial-profile-v1.md` |
| `editorial-learning-log.md` | `Knowledge/editorial-learning-log.md` |

1. **Where.** The folder is `~/.config/ijos/`, or the one named by the environment
   variable `IJOS_CONFIG_DIR`. The Warm-up reports which copy applies, with its path.
2. **Reading.** Wherever a file of this repository names one of the two paths under
   `Knowledge/`, a run reads the researcher's copy when the Warm-up reports one, and the
   shipped default when it does not. The same holds for a run bound to an earlier
   version.
3. **Writing.** A run writes corrections, candidates and confirmed preferences only to
   the researcher's copy, never to the installation. Without a researcher's copy the
   entries stay in the project workspace, and the delivery names the command that creates
   the copy (`README.md`, Optional researcher configuration).
4. **Scope.** The copy holds writing preferences. It never holds a fact of a case, a
   name, restricted data or a credential (`AGENTS.md`, Restricted data rule 5). It is
   private: it is never committed to this repository and never sent to a service.
5. **Rank.** It has the authority Skill 03 gives the Owner Editorial Profile, and no more:
   it never overrides evidence, the methodology or a checkpoint.

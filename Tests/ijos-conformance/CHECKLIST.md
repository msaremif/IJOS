# IJOS Conformance Checklist

Requirements that are **judgment-based** and cannot be decided by a deterministic
check. They are verified by a human reviewer at the checkpoint named, against the
canonical section named.

The machine-checkable requirements are in `check.py`; run it with:

```bash
python3 Tests/ijos-conformance/check.py
```

## Checklist items

| # | Requirement | Verified at | Canonical rule | How to verify |
| --- | --- | --- | --- | --- |
| C-1 | An unavailable engine did not abort the investigation, and the alternatives offered were reasonable | CP1 | Skill 01 Stage 9c | The preflight and run log record the unavailability, the alternative chosen, and why |
| C-2 | Engine selection was value-driven for this investigation, not mechanical | CP1 | Skill 01 Stage 9c | Each commissioned workstream states what the engine adds |
| C-3 | A loopback stayed inside its declared scope and did not reopen Discovery | CP3 | Skill 02 §19 | The loopback record's scope and prohibited-expansion fields match what was actually done |
| C-4 | A loopback that materially changed the approved framing was escalated to the owner | CP3 | Skill 02 §19 | Compare the loopback disposition against the approved central assessment |
| C-5 | Targeted re-QA after a correction covered everything the correction could have affected | Machine Final | Skill 03 §27b | The QA record states which checks were rerun and why |
| C-6 | Investigator-provided facts were put to the investigator before the checkpoint | CP1, CP2, CP3 | Skill 01 Stage 3b | Each checkpoint package lists items in INVESTIGATOR-PROVIDED state |
| C-7 | Each high-significance assessment is correct for this investigation, and its anchor genuinely explains it rather than reflecting domain familiarity or standing interest | CP2 | Skill 02 §16 | Read each anchor against the frame element or Ledger matter it names |
| C-8 | Weakening, contradicting and alternative-explanation material was assessed by the same standard as supporting material, and no repositioning or exclusion reason rests on conformity to a hypothesis | CP2, CP3 | Skill 02 §16, §24 | Compare the Significance, Disposition and reasons of supporting and weakening matters side by side |
| C-9 | The prominence given to each high-significance matter is sufficient, and each repositioning or exclusion reason is persuasive | CP3 | Skill 02 §24; Skill 03 §26 | Read the summary layer and the Significance Coverage Changes element against the Ledger |
| C-10 | A prominent matter of limited Confidence is worded at its evidentiary ceiling with its qualifiers adjacent, and no prominent fact is used as an established premise for an unproven conclusion | CP3 | Skill 02 §16; Skill 03 §7, §21 | Read every sentence carrying a `PROMINENT` matter against its evidentiary status |
| C-11 | A reader of the summary layer, including a dossier's Key Findings and Key Judgments, would not reach a stronger conclusion than the Ledger's evidentiary status allows | CP3 | Skill 03 §21, §24; Dossier Product Profile DS-6 | Red-team the Lead, nut graf or executive summary, or a dossier's bottom line, Key Findings and Key Judgments, as a first-time reader |
| C-12 | The domain list and each domain's applicability are right for this subject | CP1 | Dossier Product Profile DS-2, DS-4 | Read each declared domain and its proposed Applicability in the coverage contract against the subject definition |
| C-13 | Scope reasons persuade, and each applicable domain is treated adequately for the depth preset | CP2, CP3 | DS-3, DS-4, DS-5 | Read each domain's Reason and the Scope and limits statement; compare each applicable domain's treatment with the preset parameters in DS-3 |
| C-14 | Each Key Judgment is worded at its inferential ceiling, and documented elements are not presented as assessments, or the reverse | CP2, CP3 | DS-6; Skill 02 §11, §15 | Read each Key Judgment against its `I-` row: the Confidence of the inferential step, its reason and the identifiers it rests on |
| C-15 | What We Do Not Know holds material unknowns only, and What to Watch items are concrete | CP3 | DS-6; Skill 02 §3 | Each What We Do Not Know item states a material gap and why it exists; each What to Watch item names an observable indicator and the open matter it bears on |
| C-16 | Lenses were declared for this investigation, were tested in both directions, and starved no domain | CP2 | DS-3; Skill 02 §16, §18 | Read the Checkpoint 2 lens results, including weakening and negative results, and confirm every applicable domain kept a dated resolution at the preset's floor |
| C-17 | Identity resolution is sound, and the distributable edition carries no residual identifiability, including through images, captions or combined quasi-identifiers, and no deliverable carrying restricted data was held in an environment the owner had not authorised | CP3; release of an edition derived after the Machine Final | Skill 01 Stage 5b; DS-7, DS-9; Skill 03 §27b (Handling); `AGENTS.md`, Restricted data rules 4, 6, 7 | Read each resolution basis; read the distributable edition, its images, captions, metadata and file names as an outsider would; check each environment that held a restricted deliverable against the Owner Decision Register |
| C-18 | Each figure earns its place, its role is right, its caption is true and its rights are clear | CP3 | Skill 01 Stage 3b (Visual material); Skill 02 §23 (Figures); Skill 03 §22; DS-10 | Read each figure's role, caption and Visual Evidence Register row against what the figure shows |
| C-19 | A Compact dossier is usable: a standard question is answered in one lookup, and nothing is bloated or checklist-driven | CP3 | DS-3, DS-5, DS-10 | Answer standard lookup questions about the subject from the draft; look for empty, repeated or checklist-driven sections |
| C-20 | After late edits, captions, handling statements, inventories and cross-references still match the content | Machine Final | DS-9, DS-10; Skill 03 §27b (Structure, Handling) | Compare captions, handling statements, the handling inventory and cross-references with the final content of each edition |
| C-21 | The Question Contract frames the right question: the central question is the one the brief asks, the boundary is neither wider nor narrower than the brief, and the alternatives named are real ones | CP1 | Lite Research Product Profile LR-2 | Read the contract against the verbatim brief; ask what a reasonable reader of the brief would expect to be in scope |
| C-22 | Collection was proportionate: each engine or route answered a need the plan names, primary sources were opened where they exist, and no route was added or skipped for a mechanical reason | CP2 | LR-3; Skill 01 Stage 9c | Read each route and engine against the proposition it served and the result it returned |
| C-23 | The decision to close research is defensible: what remains open is stated, and further collection had no demonstrated material value for the approved question | CP2 | LR-5 | Read the closing reason against each question's status and the open gaps; ask what one more round would plausibly have changed |
| C-24 | The escalation call was right: each matter outside the frame was correctly left out, added to the contract or put to the owner, and the product type still fits the mission | CP2 | LR-4, LR-5 | Read each out-of-frame matter and each escalation trigger against the Question Contract |
| C-25 | The text reads as natural journalistic prose in its language, the central proposition arrives early, and the keep-or-revise decisions of the editorial audit are sound | CP3 | LR-6, LR-7; `Knowledge/style-guide-v1.md`; `Knowledge/owner-editorial-profile-v1.md` | Read the reading copy as a first-time reader before any review material; then read the audit record against the passages it quotes |
| C-26 | The second edition says what the source-of-truth edition says, with the same strength, and reads as written in its own language rather than translated | CP3 (revision round) | LR-8; Skill 03 §21 (Language); `Knowledge/style-guide-v1.md` §10 | Read the two editions side by side, paragraph by paragraph: claims, qualifiers, attribution, causal strength, legal and institutional terms |
| C-27 | The revised text is better prose and not only a lower count: the finding leads, the argument or the reference structure moves, each paragraph does one job, the language is natural in its own right, the introduction and the summary layer open on the subject and not on the report, and every instance the pass kept is right to keep | CP3 | Skill 03 §§13, 19b, 19c; `Knowledge/style-guide-v1.md` §9 | Read the reading copy as a first-time reader before any review material; then read the Editorial Revision Record against the passages it quotes and the reasons it gives |
| C-28 | A revision of an owner-edited or owner-approved text respected it in substance: nothing approved was reworded, reordered, softened or restored without an instruction, and each change made for a stated reason was necessary | CP3 (revision round); any later edition, translation or layout version | Skill 03 §26b | Read the approved-text comparison beside the owner's version; read each changed passage against the instruction or the reason it cites |
| C-29 | Each recorded correction is classified correctly and worded generally: nothing case-specific, factual, political or personal was promoted, an owner preference did not enter the shared Style Guide, and a universal rule did not stay in one owner's profile | When the correction register is updated | Skill 03 §30b; `Knowledge/editorial-learning-log.md`, Correction register | Read each new entry against the correction it records; ask whether another journalist on another subject would have to follow it |
| C-30 | A corpus report reads as a publication and stays inside its material: the corpus map shows the real gaps and contradictions, the significant story was selected and not the order of the files, each statement can be found in the supplied item it cites, nothing in it comes from general knowledge, and a statement that rests on a system's own analysis is worded as that | CP1, CP2, CP3 | Corpus Report Product Profile CR-3 to CR-8 | Read the corpus map against a sample of the corpus; trace a sample of statements to their items; look for any fact that has no item behind it |
| C-31 | Geospatial enrichment was used where it changes the understanding of a finding and only there, each status is right, and no location is more precise or more exposing than the finding needs | CP1, CP3 | Skill 01 Stage 5c; `AGENTS.md`, Restricted data | Read each geographical item against the finding it serves; check that no private person can be located from the text, the figures or their metadata |
| C-32 | Each claim about a staged process names the stage its evidence reaches, each act is attributed only to the party the evidence shows, a step to a later stage is worded as an assessment, and an evolving-evidence architecture, where chosen, serves the reader | CP2, CP3 | Skill 02 §§8, 21 | Read each stage claim against the document it cites; read the sentences that connect one stage to the next |

## Why these are not automated

Each turns on a judgment the methodology deliberately reserves for a human:
whether an alternative was *reasonable*, whether a change was *material*, whether a
scope was *respected in spirit*. Encoding a threshold would convert an editorial
judgment into a false precision, which the methodology forbids.

The same holds for significance and coverage (C-7 to C-11). The machine checks
`T-25` to `T-32` verify that the Ledger's fields, references, dispositions,
locations and reasons exist, agree and are current. They never decide whether a
significance is *correct*, whether prominence is *sufficient*, whether a reason is
*persuasive*, or how a reader will *interpret* a passage (Skill 03 §27b).

The same holds for the IJOS V5 items (C-12 to C-20). The machine checks `T-34` to
`T-64` verify fields, references, presence, vocabulary, currency and leakage in
synthetic fixtures. They never decide whether a domain is truly applicable, whether
coverage is adequate for the depth preset, whether a reason persuades, whether a
judgment is worded proportionately, or whether an edition is still identifying
through its images or combined details.

The same holds for the Lite Research items (C-21 to C-26). The machine checks
`T-65` to `T-75` verify that the records exist and agree, that the audit record
matches the text it claims to have read, and that a rewrite or a second edition
states nothing stronger than the Ledger: counts, markers, numbers, dates,
references and the presence of qualifiers. They never decide whether the question
is the right one, whether collection was proportionate, whether research closed at
the right point, or whether the prose is good in either language (Lite Research
Product Profile LR-7).

The same holds for the 0.6.0 items (C-27 to C-32). The machine checks `T-76` to
`T-86` verify that the editorial rules were loaded before drafting, that the record
of the revision pass matches the text, that an approved text changed only where the
comparison says it did, and that corpus, geographical and stage records carry their
fields. They count a small set of signals; a signal is an indicator of a defect and
never the defect. They never decide whether the prose is good, whether a correction
deserves to become a rule, whether a location matters, or which stage a document
shows.

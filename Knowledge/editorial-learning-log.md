# Editorial Learning Log

**Version:** 1.4
**Status:** Shipped default. It holds the form of the log and no entry.
**Layer:** Knowledge. Written by Skill 03: the correction capture at the end of a
run (Stage 15b, section 30b) and the Owner-Final Learning Loop (Stage 16, sections 30
to 35) of `Methodology/research-final-writing-editorial-revision-v1.md`.
**Companion:** `Knowledge/owner-editorial-profile-v1.md` and
`Knowledge/style-guide-v1.md` section 9.

> **Never written in the installation.** A run writes only to the researcher's own copy,
> outside the repository (`Docs/ijos-process.md` section 9). That copy starts as a copy
> of this file.

---

## Purpose

This log preserves the **evidence behind** learned editorial preferences. The
Owner Editorial Profile holds the current reusable lessons; this log holds why
each one exists.

It is **append-only**. Entries are not rewritten when a preference later changes;
a new entry supersedes an old one, and the supersession is recorded.

A lesson is promoted into the Owner Editorial Profile only after it has been
recorded here with its provenance.

This log is **not** a Style Guide and does not itself govern drafting.

## When an entry is written

There are two kinds of entry.

**A correction entry (`EC-`)** is written when the owner corrects the writing during
a run: an editorial instruction at a checkpoint, a revision round, or a draft the
owner edited and returned. It is recorded in the correction register below when the
run reaches its Machine Final (Skill 03 section 30b).

**A comparison entry (`ELL-`)** is written after the owner supplies the
actual final version that was approved or delivered. Skill 03 compares:

```
last Skill 03 draft before owner revision   vs   actual Owner Final
```

Meaningful editorial changes are classified (Skill 03 section 31), scoped
(section 32) and graded for strength (section 33), then recorded below.

Do **not** compute a plain textual diff. Do **not** record spelling fixes or
accidental typos unless they reveal a repeated convention.

## Rules

- **Do not fabricate learning.** If only the Owner Final exists and the
  corresponding Skill 03 draft is unavailable, do not invent a comparison. Record
  only what explicit owner instruction supports.
- **Do not generalize a single edit.** One deletion is not "the owner never uses
  X". One replacement is not "the owner always prefers Y".
- **Do not store unnecessary sensitive article content.** Preserve enough excerpt
  to make the lesson intelligible, and no more. Where an example would carry
  source-identifying or unpublished material, describe the pattern instead of
  quoting it.
- **Learning never overrides evidence** (Skill 03 section 36).

## Entry template

| Field | Content |
| --- | --- |
| Entry ID | ELL-001, ELL-002, ... |
| Project | Project reference |
| Date | Date of the comparison |
| Skill 03 draft | Which draft was compared |
| Owner Final | Which final version was compared |
| Change category | From the taxonomy in Skill 03 section 31 |
| Related ID | Relevant `C-` / `X-` / `F-` identifier, where applicable |
| Observed edit | What actually changed |
| Inferred preference | The lesson, stated as a rule |
| Scope | Global / Domain / Language / Publication-Client / Project-specific |
| Learning strength | Explicit / Repeated / Emerging / One-off |
| Accepted into Profile? | yes / no, and the OEP- id if accepted |
| Supersedes | Prior entry or OEP- id, if any |
| Notes | Anything else material |

---

## Entries

None yet. A comparison entry gets a heading of its own here, `### ELL-001`, with the table
above.

---

## Correction register

The durable record of what the owner corrected in machine writing, across runs. A
correction recorded only in the project where it was made does not reach the next run,
and the next run repeats the defect.

### What an entry holds

| Field | Content |
| --- | --- |
| ID | `EC-001`, `EC-002`, ... Never reused |
| Run | A neutral run label. No case name, no subject, no source |
| Date | When the owner gave the correction |
| Evidence | Owner instruction at a checkpoint; owner-edited draft; owner-approved final; Owner-Final comparison |
| Correction | The pattern, in general terms. No case fact, no quoted case text, no personal data |
| Class | A to F, below |
| Rule | The catalogue entry (`RD-`), profile entry (`OEP-`) or methodology section that governs it |
| Strength | Explicit, Repeated, Emerging or One-off (Skill 03 section 33) |
| Status | `PROMOTED`, `COVERED`, `CANDIDATE`, `PROJECT-ONLY` or `DECLINED` |

### Classes

| Class | Meaning | Where a confirmed rule lives |
| --- | --- | --- |
| A | Universal journalistic requirement | `Knowledge/style-guide-v1.md`, or the methodology by proposal |
| B | Rule of one language | `Knowledge/style-guide-v1.md`, sections 2, 3 and 10 |
| C | Preference of this owner | `Knowledge/owner-editorial-profile-v1.md` |
| D | Requirement of one product | The product's profile, or Skill 03 section 19c |
| E | Decision of one case | Nowhere in this repository. It stays in the project |
| F | Unconfirmed suggestion | Nowhere until the owner confirms it. It stays a `CANDIDATE` here |

### Status

- `PROMOTED`: the owner confirmed the rule and it was written into the file named
  under Rule. A suggestion the owner accepted as a technique and not as a rule stands in
  the profile with the strength Optional and is never applied automatically.
- `COVERED`: a rule already governed the matter when the correction was made. The
  entry records a failure to apply it, not a missing rule.
- `CANDIDATE`: recorded, classified and waiting for the owner's confirmation. The
  Editorial Revision Pass reads candidates and reports at Checkpoint 3 where one was
  applied. A candidate of class A or B is never written into the Style Guide without
  the owner's approval.
- `PROJECT-ONLY`: class E. Never generalized.
- `DECLINED`: the owner decided against it. It is kept so that it is not proposed
  again.

### Rules

- An entry describes a writing pattern. It never records a fact of the case, a
  political or factual conclusion, a name, or any personal information
  (`AGENTS.md`, Restricted data rule 5).
- One correction is one entry. Recurrence shows as several entries under one Rule,
  and that is what raises Strength.
- Nothing here binds a draft by itself. Rules bind once they stand in the Style
  Guide, the profile, a product profile or the methodology.
- The register is append-only. A changed status is a new line in the entry's Status
  cell with its date.

### Runs

One row for each run that gave a correction.

| Run | Product | Language | What the review used |
| --- | --- | --- | --- |

### Entries

One row for each correction, numbered without a gap from `EC-001`.

| ID | Run | Date | Evidence | Correction | Class | Rule | Strength | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

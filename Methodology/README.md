# Methodology

**Layer A — permanent knowledge.**

The authoritative source of truth for how investigative work is done. Everything
else in this repository derives from what is written here.

## Status

Active. Holds the three Skills
(`research-intake-orchestration-v1.md`, `research-synthesis-article-blueprint-v1.md`,
`research-final-writing-editorial-revision-v1.md`), each with its version and
status in its header. The
pipeline that connects the Skills is defined in `Docs/ijos-process.md`.

Since 0.5.0 (IJOS V5) it also holds `dossier-profile-v1.md`, the **Dossier Product
Profile**. It applies to DOSSIER runs in addition to the Skills and states no
evidence, provenance, Confidence, Finding or citation rule of its own. ARTICLE runs,
the default, do not load it. Product type: `Docs/ijos-process.md` section 0.

Since 0.5.1 it also holds `lite-profile-v1.md`, the **Lite Research Product Profile**.
It applies to LITE runs in addition to the Skills and, like the dossier profile, states
no evidence, provenance, Confidence, Finding or citation rule of its own. ARTICLE and
DOSSIER runs do not load it.

Since 0.6.0 it also holds `corpus-profile-v1.md`, the **Corpus Report Product Profile**.
It applies to CORPUS runs in addition to the Skills, on the same terms, and holds the
rule of the closed evidence corpus. No other product loads it or inherits that rule.

## What belongs here

Durable, model-independent statements of practice. Candidate domains:

- Editorial standards
- Research methodology
- Verification methodology
- Terminology
- Writing conventions
- Quality gates

## What does not belong here

- Prompts, agent definitions or tool instructions
- Execution logic (that is `Agents/`)
- Project-specific findings, or a researcher's own preferences
- Anything specific to one agent platform (that is `Agents/`)

## Rules

- This layer is never modified silently. Every change requires an explicit,
  reviewable proposal naming the affected files and showing the exact change.
- Methodology is never inferred from a single project, conversation or model
  output. It is written deliberately by a human, or proposed and then approved.
- Absence of a rule is a finding, not a gap to be filled by improvisation.
- Superseded methodology stays readable in the history.

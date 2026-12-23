# Synthesis Ledger — <project>

**Workspace:** `IJOS-<topic>/`
**Canonical rule:** Skill 02 section 24 (`Methodology/research-synthesis-article-blueprint-v1.md`).
**Reconciled by:** Skill 03 section 21; verified by Skill 03 section 27b.

The single coverage record for the investigation. One row per tracked matter: every
Finding, and every other high-significance matter. There is no second findings
register.

## Header

| Field | Value |
| --- | --- |
| Working Story Frame | v1 |
| Checkpoint 2 approval | D-000 |
| Product type | |
| Depth preset | |
| Research cut-off | |

The Ledger is stale if its frame version is older than the current Working Story
Frame, or if its approval decision is no longer ACTIVE.

Product type, Depth preset and Research cut-off stay blank unless declared
(`Docs/ijos-process.md` sections 0 and 3b). A blank Product type means ARTICLE. An
article Ledger without these fields stays valid.

## Skill 02 fields

Skill 03 never edits these columns.

| ID | Supporting Claims | Primary Evidence | Source locator | Evidentiary status | Confidence | Significance | Significance anchor | Disposition | Blueprint Section | Disposition reason | Editions |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F-001 | | | | | | | | | | | |

Editions is an optional row field, used only in a dossier run with an edition plan
(`Methodology/dossier-profile-v1.md`, DS-6 and DS-9). Otherwise leave it blank or
omit the column.

## Skill 03 fields

| ID | Final Disposition | Draft location | Writing change |
| --- | --- | --- | --- |
| F-001 | | | |

A dossier run adds its Domain coverage block to this Ledger from the field table in
the Dossier Product Profile (DS-4). This template carries no domain section.

**Vocabulary**

- Significance: `Central` · `Major Supporting` · `Contextual`
- Disposition and Final Disposition: `PROMINENT` · `COVERED` · `REPOSITIONED` ·
  `EXCLUDED`
- ID prefixes: `F-` Finding · `C-` Claim · `X-` conflict · `U-` Unknown or
  unresolved objection without another identifier · `I-` Inference stated as an
  assessment (required in a dossier for every inference stated in the summary layer
  or an assessment component; available in an article)
- Product type: `ARTICLE` · `DOSSIER` · `LITE` · `CORPUS`
- Depth preset (dossier runs): `COMPACT` · `COMPREHENSIVE`
- Research cut-off: the cut-off in force, `YYYY-MM-DD`
- Editions: `ALL` (default) · `RESTRICTED ONLY`, with a reason

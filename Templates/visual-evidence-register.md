# Visual Evidence Register — <project>

**Workspace:** `IJOS-<topic>/`
**Canonical rule:** Skill 01 Stage 3b, Visual material
(`Methodology/research-intake-orchestration-v1.md`); Skill 03 sections 11, 21 and 22.
**Conditional:** created only when the first external image is considered for use.

One row per external image considered, whether used or not: a photograph, video
still, map, satellite image, third-party infographic or platform graph export. These
do not open the register:

- an image of a record already in the evidence base;
- a screenshot (Skill 01 Stage 3b);
- a table or chart built internally from Ledger rows.

A single illustrative image may keep its rights and credit in the internal
provenance layer (Skill 03 section 21) instead. No external image means no register,
and nothing records that imagery was considered.

## Register

| ID | Description | Source and creator | Date and place | Origin class and verification state | Role | Supports | Rights | Transformation | Handling | Status and placement | Hash |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| VE-1 | | | | | | | | | | | |

## Fields

| Field | Content |
| --- | --- |
| ID | Local identifier `VE-<n>` |
| Description | What the image shows, and its kind |
| Source and creator | Photographer, agency, institution or platform; original locator |
| Date and place | Where they matter, with how they were verified |
| Origin class and verification state | The two Skill 01 Stage 3b axes |
| Role | Evidence, orientation or illustration |
| Supports | The `F-` or `C-` rows it supports (evidence role only) |
| Rights | License or permission, owner, conditions on reuse and modification |
| Transformation | Crop, mask, annotation, translated labels |
| Handling | Restricted or distributable |
| Status and placement | Used or not used, and why; where it sits |
| Hash | Of the kept original, where the run records hashes |

**Vocabulary**

- Kind: photograph · video still · map · satellite image · infographic · platform
  graph export
- Role: evidence · orientation · illustration
- Handling: `RESTRICTED` · `DISTRIBUTABLE`
- Status: used · not used

Unresolved rights block distributable use unless the owner decides otherwise.
Restricted imagery follows `AGENTS.md`, Restricted data rules 4 and 6.
Originals, with their hashes where recorded, are kept in the one sibling
`Visual-Evidence/` folder of the workspace (`Docs/ijos-process.md` section 5).

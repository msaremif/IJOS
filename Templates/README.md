# Templates

Project-neutral record shapes for IJOS investigations. Copy a template into the
project workspace (`IJOS-<topic>/`) at the start of a run, or a conditional
template when its condition first holds, and fill it there.

| Template | Used by | Copied by | Canonical rule |
| --- | --- | --- | --- |
| `owner-decision-register.md` | All stages | Every run, whatever the product | `Docs/ijos-process.md` section 3b |
| `run-state.json` | All stages | Every run, whatever the product | `Docs/ijos-process.md` section 4c |
| `loopback-record.md` | Synthesis, Writing | Every run that opens a loopback | Skill 02 section 19 |
| `synthesis-ledger.md` | Synthesis, Writing, final QA | Every run; a DOSSIER run adds its Domain coverage block (Dossier Product Profile, DS-4) | Skill 02 section 24 |
| `visual-evidence-register.md` | Research, Synthesis, Writing | **Conditional:** any run, only when the first external image is considered for use | Skill 01 Stage 3b, Visual material |

There is no Dossier Blueprint or Domain coverage template: in a dossier run their
shapes are inline in `Methodology/dossier-profile-v1.md` (DS-4, DS-5), as Skill 02
section 23 does for the Article Blueprint.

There is no Question Contract or Editorial Plan template either: in a Lite run their
shapes are inline in `Methodology/lite-profile-v1.md` (LR-2, LR-6). The corpus map of a
corpus run is inline in `Methodology/corpus-profile-v1.md` (CR-5). The
Drafting Brief, the Editorial Revision Record and the approved-text comparison of
every run are inline in Skill 03 (sections 19, 19b and 26b).

Rules:

- Templates are **shapes, not content.** They carry no project, subject, entity or
  case material from any past investigation.
- A template never duplicates a rule. The canonical rule lives in the methodology
  file named above; the template is the form it is recorded on.
- Filling a template in a project workspace does not modify the template.

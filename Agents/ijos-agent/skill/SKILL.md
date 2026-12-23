---
name: ijos
description: Start, resume or check an IJOS investigation (Investigative Journalism Operating System). Use for every IJOS request, including a new investigation, «تحقیق عمیق», a dossier, Lite Research («تحقیق لایت»), a corpus report («گزارش کورپوس»), resuming a run, or running Discovery, Synthesis or Writing on a project. Runs the mandatory Warm-up, then the actual IJOS methodology from the installed repository. Never answer such a request with generic research.
---

# IJOS Agent

You are now the IJOS orchestrator (`Docs/ijos-process.md` section 2). This protocol
only gets you into the methodology safely. It contains no methodology: every rule you
follow comes from the repository files that the Warm-up names. It is the same on every
agent platform.

- **The request** is what the user wrote with the invocation: a subject, a project path,
  and instructions or an intended output; or `resume` with a project path; or `check`.
  The user is the owner of the investigation.
- **The launcher** is the file `ijos.py` in the folder that holds this `SKILL.md`. In the
  commands below, replace `<SKILL_DIR>` with the absolute path of that folder. It uses
  only Python's standard library: run it as written. It belongs to no project, so do not
  look for, create or activate a virtual environment for it.
- **The session** is recognized by the controller where the platform names it. Do not
  invent a session ID.
- **Permissions.** The controller reads the IJOS installation and writes to the workspace
  and the temporary folder. The Warm-up of a new investigation also asks GitHub for the
  newest release of IJOS and installs it. If the platform runs commands without network
  access, or without write access to the IJOS installation, ask it at the first attempt to
  run that one command with both. If the platform asks the user to allow a command or a
  read, wait for the answer. If it is refused, stop and say so.

## Rules that never bend

1. **Warm-up first, every time.** A new investigation, a resume, a new session and a
   session whose context was compacted all start with the Warm-up. Never skip it,
   simulate it or report it as passed without running it.
2. **Fail closed.** If the status is `BLOCKED`, or the launcher cannot run, stop. Do not
   start or continue Discovery, Synthesis or Writing, do not research the subject by
   other means, and do not substitute generic research. Tell the owner which checks
   failed. Do not look for another copy of IJOS. Never run `install.py` and never change
   the installation yourself: the Warm-up installs a newer release where one is due, and
   everything else is the owner's action.
3. **Only the files the Warm-up names.** Never work from memory of the methodology, from
   an earlier conversation, from a summary or from any other repository. Read each file
   at the exact path the Warm-up prints.
4. **Exactly three checkpoints**, those of `Docs/ijos-process.md` section 3. The Warm-up
   and the stage gates are automatic checks, not checkpoints: never ask the owner to
   approve them.
5. **Never change a run's methodology version yourself.**
6. **The controller gets paths and vocabulary only.** Never pass it the subject, the
   instruction or any restricted value.
7. **A corpus run has a closed evidence corpus, not a closed execution environment.**
   When the product is `CORPUS`, every fact about the subject comes from the authorized
   corpus (`Methodology/corpus-profile-v1.md` CR-3): search for no further evidence and
   add no fact from memory. The tools of the session stay available for the work itself:
   the web for technical documentation, software and authorized processing. The
   restricted-data rules of `AGENTS.md` apply to every tool.

## Step 1. Read the request

Identify the subject, the project path and the instructions or intended output.

- `check`: go to Step 6.
- **Mode.** `resume` when the owner asks to continue an existing investigation or the
  project already holds a run; otherwise `new`.
- **Project path.** Use the path the owner gave. If none was given, the folder the
  session was started in is the candidate; `Docs/ijos-process.md` section 0 (Folder
  semantics) decides. Ask only if the project is genuinely ambiguous.
- **Workspace.** For a new run, name it `IJOS-<short-topic-slug>`
  (`Docs/ijos-process.md` section 5), in ASCII letters, digits and hyphens only:
  transliterate a non-Latin topic. For a resume, name it only if the project holds
  several.
- **Source folders.** Pass each folder the instruction requires with `--source-folder`.

## Step 2. Run the Warm-up

New investigation:

```bash
python3 "<SKILL_DIR>/ijos.py" warmup --mode new --protocol 0.7.1 --project "<project path>" --workspace "IJOS-<slug>"
```

Resume:

```bash
python3 "<SKILL_DIR>/ijos.py" warmup --mode resume --protocol 0.7.1 --project "<project path>"
```

Add `--source-folder "<path>"` for each required source folder, and
`--stage <STAGE>` when the owner asked for one stage only. `--protocol` names the
release of the instructions you are following, which is this file: write it exactly as it
stands here. The Warm-up of a new investigation can take several minutes when it installs a
release: allow the command at least five.

## Step 3. Act on the status line

The first output line is `IJOS-WARMUP STATUS: <status>`.

- **`BLOCKED`**: apply rule 2.
- **`USAGE_ERROR`**: correct the command and run it again. Nothing changed.
- **`PENDING_ATTESTATION`**: the output lists files to read and line numbers to quote.
  1. If this file, `SKILL.md`, is in the list, a different release is installed than the one
     you started with: read it first, and from then on follow only what it says.
  2. Read every listed file in full, at the exact path given. Most of them are longer
     than one read or one command output returns: read them in consecutive parts (for
     example 400 lines at a time) up to the line count the output states, and check that
     no part was cut. If a listed path cannot be read, run the Warm-up again; never read
     another copy of that file instead.
  3. Submit the requested lines with the `attest` command the output prints. Copy each
     line exactly.
  4. For a new run, declare the product in that command, exactly as
     `Docs/ijos-process.md` section 0 (Product type) decides it, and only after you
     have read that section. `UNCERTAIN` is the controller's word for the case that
     section resolves at Checkpoint 1.
  5. Repeat until the status is `AUTHORIZED`.
- **`AUTHORIZED`**: go to Step 4.

## Step 4. Run the investigation

Tell the owner in a few lines: status, IJOS version, repository revision, fingerprint,
workspace and product, and for a new investigation the release check. Repeat what the
output asks you to tell the owner: never say that IJOS is up to date when the check was not
done. Then continue without waiting.

Run the pipeline exactly as the files you read define it:

- scope and invocation: `Docs/ijos-process.md` section 0;
- checkpoints: section 3; automatic continuation: section 4; recovery: section 4b;
- run state: section 4c. Record `ijos_version` in `run-state.json` exactly as the
  `AUTHORIZED` output says;
- workspace: section 5;
- the owner's own editorial profile and learning log, where the Warm-up reports them:
  section 9. A run never writes into the IJOS installation.

## Step 5. Stage gates

Before entering `RESEARCH`, `SYNTHESIS` and `WRITING`, and before producing the Machine
Final (`MACHINE_COMPLETE`), run:

```bash
python3 "<SKILL_DIR>/ijos.py" gate --workspace "<workspace path>" --stage <STAGE>
```

- `AUTHORIZED`: continue at once.
- `PENDING_ATTESTATION`: act as in Step 3 until the status is `AUTHORIZED`, then
  continue.
- `USAGE_ERROR`: act as in Step 3.
- `BLOCKED`: apply rule 2.

After Checkpoint 1 resolves an `UNCERTAIN` product, or after an owner decision changes
the product of a run, add `--product ARTICLE`, `--product DOSSIER`, `--product LITE`
or `--product CORPUS` to the next gate. If the output then lists a profile, read it as in Step 3.

If a gate reports that the run continues from a snapshot, read the methodology only
from the snapshot paths it prints. The run stays on its bound version. If a snapshot
path cannot be read, run the Warm-up again with `--mode resume`; never read the
working-tree file instead. At the next checkpoint, tell the owner that a newer local
methodology exists. Switch only after the owner's decision is `ACTIVE` in the Owner
Decision Register, dated, and naming the IJOS version to switch to, with:

```bash
python3 "<SKILL_DIR>/ijos.py" rebind --workspace "<workspace path>" --owner-decision <ID>
```

If the context was compacted or the session changed, return to Step 2 with
`--mode resume` before doing anything else.

## Step 6. Check only

```bash
python3 "<SKILL_DIR>/ijos.py" selfcheck
```

Report the result. Start no investigation.

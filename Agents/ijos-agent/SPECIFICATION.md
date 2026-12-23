# IJOS Agent and Mandatory Warm-up: Specification

**Agent:** `ijos-agent` **Version:** 2.0.0
**Status:** Implemented. Covered by synthetic tests. What was tested on which platform is
in the repository's `README.md`, Current release and validation status.
**Applies to:** Claude Code, OpenAI Codex CLI and Google Antigravity CLI (section 3).
**IJOS versions supported:** 0.7.x (declared in `manifest.json`); earlier ones through a
linked repository (section 5.2).

It defines what the agent is, what the Warm-up verifies, how the agent is installed and
updated, and the exact contract of the controller. It contains no methodology: the agent
invokes the methodology in this repository and never restates or changes it.

---

## 1. Purpose

The owner starts or resumes an investigation with one command, here in the form of Claude
Code and Antigravity (Codex uses `$ijos`):

```
/ijos <subject> — <project path> — <instructions or intended output>
```

The agent then runs the **actual** IJOS methodology from this repository. Before
Discovery (or before continuing a resumed run) it must pass a standardized, mostly
deterministic **Warm-up**. If the Warm-up does not authorize the run, the investigation
does not proceed: there is no fallback to generic research, to memory of the
methodology, or to any other copy of IJOS.

## 2. Architecture

| Part | Location | Role |
| --- | --- | --- |
| Methodology | `AGENTS.md`, `Docs/ijos-process.md`, `Methodology/`, `Templates/`, `Knowledge/` | The platform-neutral Core. No platform has a copy or a variant of it |
| Entry point | `skill/SKILL.md` | The IJOS Agent protocol: what the session does, in order. The one execution contract of every platform |
| Launcher | `skill/ijos.py` | Resolves this repository from its own real path and runs the controller |
| Warm-up controller | `ijos_warmup/` (Python package, standard library only) | Every deterministic check, the evidence record, attestation, stage gates |
| Platform table | `ijos_warmup/platforms.py` | Everything that differs between platforms |
| Manifest | `manifest.json` | Repository identity, effective methodology set, stages, supported versions |
| Machine-local records | `local/` (git-ignored, written by `install.py`) | `registration.json` declares this installation; `history.json` links earlier versions |
| Installer | `install.py`; the file of the same name at the repository root runs it | Installs, checks, updates and removes (section 7) |
| Tests | `tests/` | Synthetic repositories and projects only |

**The IJOS Agent is the main session** of the platform, acting as the orchestrator that
`Docs/ijos-process.md` section 2 defines, under the protocol in `skill/SKILL.md`. It is
deliberately not a subagent and not a separate system-prompt profile: a subagent returns
only a final result and cannot hold the three checkpoints with the owner.

**No hooks are used.** A hook stays active for unrelated work in the same session, cannot
portably locate this repository, and exists in a different form or not at all on each
platform. The controller, the attestation and the stage gates give fail-closed behavior
without one. The corpus rule of a CORPUS run is not a reason for one: it limits the
evidence of the report and not the tools of the session
(`Methodology/corpus-profile-v1.md` CR-3).

## 3. Platforms and reaching the repository

`SKILL.md` follows the Agent Skills format that the three platforms read: YAML
frontmatter with `name` and `description` only, then plain instructions. It uses no
placeholder of any platform. The session finds the launcher in the folder that holds
`SKILL.md`.

| | Claude Code | OpenAI Codex CLI | Google Antigravity CLI |
| --- | --- | --- | --- |
| Command | `claude` | `codex` | `agy` |
| Entry point | `~/.claude/skills/ijos`; `CLAUDE_CONFIG_DIR` moves `~/.claude` | `~/.agents/skills/ijos` | `~/.agents/skills/ijos` |
| Invocation | `/ijos` | `$ijos` | `/ijos` |
| Session ID | `CLAUDE_CODE_SESSION_ID` | `CODEX_THREAD_ID` | none known; the cycle is not bound to a session |
| Platform file | none | `skill/agents/openai.yaml` (display name and short description) | none |

Codex and Antigravity share one entry point. Antigravity reads `~/.gemini/config/skills/`
first: a skill named `ijos` there would hide this one, and the installer reports it.

**The entry point is a symbolic link** to `Agents/ijos-agent/skill` in the installation.
Nothing is copied, so no platform can fall behind, and no directory is ever searched. The
launcher resolves the repository from its own real path, following the link.

A platform may run commands with another `python3` than the user's terminal. When that one
is older than 3.12, the launcher continues with the Python that ran the installer, recorded
in `local/registration.json`; without a usable record it stops with `BLOCKED`.

The controller accepts the repository only when all of these hold:

1. The launcher's real path lies inside a directory that holds the agent
   (`ijos_warmup/`, `manifest.json`).
2. That directory's repository root is a git working tree whose top level is the same
   path.
3. The repository's root commit equals `repository.root_commit` in the manifest, and the
   manifest declares `id` `ijos` and `environment` `cross-platform`. A shallow clone does
   not hold the root commit and is refused with the command that completes it.
4. `local/registration.json` exists and its `canonical_root` equals the real path of the
   repository root.

A copy or clone at another path fails rule 4: a clone has no registration, and a copy
carries a registration for a different path. The registration is written only by
`install.py`, which verifies rules 1 to 3 first and replaces a registration that names
another path only with `--force`.

The registration is a per-installation, unauthenticated declaration. It stops the
accidental use of a copy, a clone or a worktree, not a deliberate registration of
another one. A session never installs or registers a repository: that is the owner's
action.

## 4. The Warm-up

One Warm-up execution is a **cycle**. A cycle starts with `warmup`, continues with one
or more `attest` calls, and covers the `gate` calls that follow in the same session.
Every invocation, every new session and every resume starts a new cycle.

### 4.1 Checks

Each check has an ID, a title, a `mandatory` flag and a status: `PASS`, `FAIL`, `WARN`
(advisory) or `SKIP`. The Warm-up result is `VERIFIED` only when no mandatory check has
failed; otherwise it is `BLOCKED`.

| ID | Check | Mandatory |
| --- | --- | --- |
| R1 | Repository located from the launcher's real path; `git` available | yes |
| R2 | Repository root is a git working tree whose top level equals the root | yes |
| R3 | Identity: manifest `id`, `environment` and root commit match | yes |
| R4 | Registration: `local/registration.json` names this root | yes |
| R5 | Required repository paths exist and are readable | yes |
| R6 | The linked repository of earlier versions, if there is one, can be used (section 5.2) | advisory |
| V1 | IJOS version declarations parse and agree (`AGENTS.md`, `Docs/ijos-process.md` header, first `CHANGELOG.md` release heading, `Templates/run-state.json` `ijos_version`) | yes |
| V2 | The declared version is inside the agent's supported range | yes |
| V3 | Governing and methodology files are tracked and identical to `HEAD` | yes, when the run reads the working tree |
| G1 | `AGENTS.md` present, with its role statement and its pointer to `Docs/ijos-process.md` | yes |
| G2 | `Docs/ijos-process.md` section 3 declares exactly three checkpoints (1, 2, 3) | yes |
| G3 | Stage vocabulary in `Templates/run-state.json` equals the manifest's stages | yes |
| S0 | The Skills table in `Docs/ijos-process.md` section 1 agrees with the manifest (number, short name, English name, path) | yes |
| S1, S2, S3 | Discovery, Synthesis and Writing Skill: file exists, is not truncated, and carries its identity header (`# Skill 0N`, `**Short name:**`, `**Version:**`) | yes |
| S4 | `Methodology/` holds no file the manifest does not know | yes |
| D1 | Templates and Knowledge files named in the manifest exist; `run-state.json` is valid JSON | yes |
| D2 | Every repository path referenced in backticks by the governing and methodology files exists (`Templates/`, `Knowledge/`, `Methodology/`: mandatory; other prefixes: advisory) | yes |
| D3 | Each product profile (Dossier Product Profile, Lite Research Product Profile, Corpus Report Product Profile) present with its identity header | yes for the profile of the declared product, and for every profile when the product is UNCERTAIN; advisory otherwise |
| D4 | The canonical conformance suite exits 0 (`Tests/ijos-conformance/check.py`) | yes, when the run reads the working tree |
| D5 | The researcher configuration (`Docs/ijos-process.md` section 9) lies outside this repository and its files are readable and what their names say; a missing file is advisory, because the shipped default applies. Without a configuration the check passes | yes |
| P1 | Project path exists, is a directory, is readable | yes |
| P2 | Project path is outside this repository | yes |
| P3 | Workspace identified (section 4.2) | yes |
| P4 | Workspace location is writable | yes |
| P5 | Every required source folder exists and is readable; conventional source folders are listed | yes for required folders |
| P6 | Resume only: `run-state.json` parses; recorded `ijos_version` and `stage` read | yes |
| B1 | Binding established without a silent version change (section 5) | yes |

`selfcheck` runs R, V, G, S and D only.

A check that cannot be evaluated because another mandatory check already failed is
`SKIP`, so the failed list names causes and not consequences. An unexpected error
inside a check is a `FAIL` of that check. S4 ignores entries whose name starts with a
dot. V3 leaves a profile that exists neither in the working tree nor in git to D3.

**A run that reads from a snapshot** (section 5) follows the methodology of its bound
commit. For such a run V3 and D4 are skipped; V1, V2, S0 to S4 and D1 to D3 are
evaluated on the working tree and reported as advisory; G2 is evaluated on the bound
process document; G1, G3 and the R, P and B checks stay mandatory. The bound process
document, Skills and required profile must carry their identity headers, or B1 fails.

### 4.2 Project, workspace and source folders

- `--project` is the subject or project root the owner supplied
  (`Docs/ijos-process.md` section 0, Folder semantics). If the given path itself holds
  `run-state.json` or `ijos-warmup.json`, it is the workspace and its parent is the
  project.
- `--mode new`: `--workspace` names the workspace. A new workspace, existing or not,
  must be named `IJOS-<slug>` (`^IJOS-[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`: ASCII only)
  directly inside the project. A workspace that already holds `run-state.json` or `ijos-warmup.json`
  fails P3: that run must be resumed.
- `--mode resume`: the workspace must hold `run-state.json` or `ijos-warmup.json`.
  Without `--workspace`, the project's immediate subdirectories are inspected; exactly
  one candidate is used, none or several fail P3 (the candidates are named).
- `--source-folder` (repeatable) names a folder the instruction requires. It may be
  relative to the project. A missing or unreadable one fails P5.
- Conventional source folders (manifest `source_folder_names`, matched case-insensitively
  among the project's immediate subdirectories) are reported with an entry count. No
  source folder at all is not a failure: Skill 01 input discovery decides.
- The controller never walks beyond the immediate children of the project.

### 4.3 Output type

The product type is declared at the first `attest` of a new run, after the session has
read `Docs/ijos-process.md` section 0: `ARTICLE`, `DOSSIER`, `LITE`, `CORPUS` or
`UNCERTAIN` (resolved at Checkpoint 1 by the methodology). `--depth COMPACT|COMPREHENSIVE` is
optional and valid only with `DOSSIER`. The controller validates vocabulary only; it
never infers a product from words. The products and their profiles are data of
`manifest.json`: `ARTICLE` has no profile; `DOSSIER`, `LITE` and `CORPUS` have one
each. A linked repository of earlier versions can name retired product types. One of them
cannot be declared, and a `run-state.json` that records it fails P6 with a message that
says so: it is never read as another product and the run is not migrated.

- D3 is advisory at the Warm-up of a new run and is evaluated again, as mandatory,
  when a product that has a profile, or `UNCERTAIN`, is declared at `attest` or at a
  gate. A product whose profile fails D3 blocks the cycle and is not recorded.
- On resume the product is, in this order: an explicit `product_type` in
  `run-state.json`; else the product already declared in the state file; else
  `ARTICLE` when a `run-state.json` exists; else undeclared. `--product` on a gate
  overrides, and is how an `UNCERTAIN` product is resolved after Checkpoint 1.

### 4.4 Methodology fingerprint

- Every methodology file (process document, the three Skills, every profile) is read and
  hashed with SHA-256; bytes and line count are recorded.
- The **effective set** is the process document and the three Skills, plus the profile
  of the product: the Dossier Product Profile for `DOSSIER`, the Lite Research Product
  Profile for `LITE`, the Corpus Report Product Profile for `CORPUS`, and
  every profile for `UNCERTAIN`. Before the product is declared the widest set, with
  every profile, is used.
- `Templates/` and `Knowledge/` files are dependencies, not methodology: they are
  outside the binding and the fingerprint and are read from the working tree.
- The fingerprint is the SHA-256 of
  `"ijos-methodology-fingerprint-v1\n"` followed by `"<path>\0<sha256>\n"` for each
  effective file in path order.
- `AGENTS.md` is governing and always current: it is hashed and attested, but it is not
  part of the bound fingerprint.

A fingerprint proves file identity. It does not prove that anything was read or
understood.

### 4.5 Read attestation

Authorization requires proof that the session accessed the current content of the files
it must follow.

- **Required reads** at Warm-up: `AGENTS.md`, the process document, the Skill of the
  entry stage, and the profile of the product (`DOSSIER`, `LITE`, `CORPUS`), or
  every profile when the product is `UNCERTAIN`.
- For each required file the controller picks line numbers at random (two for files up
  to 400 lines, three otherwise, spread across the file) among lines of 30 to 300
  characters, preferring ASCII lines that occur once in the file and carry words. It
  stores only the SHA-256 of each normalized line.
- The session reads each file in full, then submits the exact text
  of the requested lines. Normalization: Unicode NFC, zero-width and bidirectional
  control characters removed, whitespace runs collapsed, a leading line-number
  prefix of a reading tool dropped.
- A file passes only when every requested line is answered correctly. A wrong or
  incomplete answer leaves the file unattested and draws a new random challenge for it.
  Three failed submissions in a cycle block the cycle.
- A file with no answer in a submission stays pending and counts no failure. An empty
  or malformed submission, or one that names no challenged file, is a usage error and
  costs no attempt.
- If a challenged file changes between challenge and attestation, attestation fails.

This proves access to the file at the sampled lines. It cannot prove a complete read or
comprehension, and it is recorded as such. Any process that can print the requested
lines passes: the controller cannot tell a full read from a targeted one.

### 4.6 Evidence

- `<workspace>/ijos-warmup.json`: binding, output type, authorization, attested files,
  the pending challenge, every Warm-up execution record and an append-only history. It
  carries an integrity hash; a file edited outside the controller is rejected.
- `<workspace>/ijos-warmup-report.md`: the latest report.
- When a Warm-up is blocked and the workspace does not exist, nothing is written into
  the project: the report is printed and the JSON record goes to a private directory
  (mode 0700) in the system temporary directory.

Each execution record holds: Warm-up ID, timestamp (UTC), mode, session ID where known,
agent name and version, repository root, `HEAD`, root commit, declared IJOS version and
its sources, the release the installation stands on, methodology source, bound commit,
fingerprint, per-file hashes, verified Skill identities, dependencies, conformance result,
the place of the researcher configuration with the hash of each file and never its text, project and workspace paths, source
folders (path, required, present, entry count), output type, every check with its
status, and the result.

The record holds the project, workspace and source-folder paths as given, and the
session ID. Folder names usually name the topic, so the topic is in the record through
them; a path must never carry a restricted value (`AGENTS.md`, Restricted data). The
record never holds the instruction, a source file name or any file content, and the
controller has no parameter for a subject or an instruction. A usage error can print an
unrecognized argument back on screen; nothing of it is recorded.

## 5. Version binding and resume

### 5.1 Binding

A run is **bound** to an IJOS version, a commit and the per-file hashes of the
methodology at that commit. The agent never changes a binding by itself.

| Situation | Outcome |
| --- | --- |
| New run | Bound to the declared version at `HEAD`; requires V3 and D4 |
| Resume, state file present, methodology unchanged | Same binding; reads come from the working tree |
| Resume or gate, methodology changed since binding | The working-tree authorization is invalidated. The bound commit is verified (it exists and its files hash to the recorded values), the bound files are exported to a snapshot directory, and the run continues under its binding with reads from the snapshot. The newer local methodology is reported for an owner decision at the next existing checkpoint |
| Resume, no state file, `run-state.json` records the current version | First binding, to `HEAD`; requires V3 and D4 |
| Resume, no state file, `ijos_version` names an earlier version (`legacy_versions` of the manifest or of a linked repository, section 5.2); no recorded version means 0.4.x | Bound to the commit named for that version, read from a snapshot. The run can have only a product whose profile that commit holds |
| Resume, recorded version unknown, or known only to a repository that is not linked | `BLOCKED`. The run is not migrated; linking or switching is the owner's decision |
| Bound commit missing, or its files do not match | `BLOCKED` |

- **Switching** is `rebind --owner-decision <ID>`. It uses the existing owner-decision
  mechanism (`Docs/ijos-process.md` sections 3b and 4c) and adds no checkpoint. The
  decision is accepted only when the workspace's Owner Decision Register
  (`owner-decision-register.md`, or `--register`; resolved, and inside the project)
  holds it in this form: HTML comments and fenced code blocks are ignored; only a
  table with an `ID` and a `Status` column counts; exactly one row carries the ID; the
  `Status` cell of that row, and no other cell, is `ACTIVE`; the `Date` cell is a date
  in digits (`YYYY-MM-DD`) and the `Decision` cell is not empty, so an unfilled
  template row is refused; and the `Topic`, `Decision` or `Scope` cell names the IJOS
  version the run switches to (the version the repository declares now). A refused
  rebind changes nothing: the run stays on its bound version. An accepted rebind runs
  a full verification cycle, binds the run to the current version at `HEAD`, records
  `REBOUND`, clears the attested files and requires a new attestation. The controller
  checks the form of the decision row, not its meaning.
- A gate blocks the cycle when `run-state.json` records an `ijos_version` that differs
  from the binding. When the file records none under a current-line binding, the gate
  is refused without blocking the cycle: the session records the version and runs the
  gate again. A run bound to a legacy version line records no `ijos_version`.
- A snapshot is exported on demand to
  `<system temp>/ijos-agent-snapshots/<commit>/<path>` and verified against the recorded
  hashes every time. `AGENTS.md` is always read from the working tree.
- `legacy_versions` maps an earlier version to its last commit in this repository. It is
  empty in 0.7.0, the first version of this history.
- A product needs its profile in the bound methodology. A run bound to a version that
  does not hold that profile is refused (B1) with the products the binding supports,
  and switching versions needs an owner decision (`rebind`).

### 5.2 Versions before 0.7.0

This history begins with 0.7.0 (`Docs/provenance.md`). The commits of earlier versions are
not in it, and a commit ID recorded by an earlier run names nothing here.

- Without further steps, a run recorded under an earlier version, or without a version, is
  `BLOCKED` on B1 and named as such. It is never read under 0.7.0.
- On a computer that still holds the repository in which the earlier versions were
  developed, the owner links it:

  ```bash
  python3 install.py history <path of that repository>
  ```

  The installer verifies that it is an IJOS repository with another history, that every
  commit named in its manifest exists, and adds the version it declares now at its present
  commit. The link is `local/history.json`, on this computer only.
- Such a run then continues from its own commit, read from the linked repository through a
  snapshot, under its own version and binding. Nothing is written to that repository and
  nothing is copied from it into this one.
- A run that an earlier agent bound, with its state file, is recognized by its commit and
  verified against the linked repository in the same way.
- A link that no longer works is reported on every Warm-up (R6). It stops the runs that need
  it and no other run.
- Recovery without that repository is not possible. The owner can switch the run to the
  installed version with a recorded decision (`rebind`).

## 6. Stage gates

`gate --stage <STAGE>` runs before the session enters `RESEARCH`, `SYNTHESIS`, `WRITING`
and before it produces the Machine Final (`MACHINE_COMPLETE`). Stage names are the
`run-state.json` vocabulary. A gate:

1. requires a cycle that was authorized, and the same session: when the cycle recorded
   a session ID, a gate with another ID, or with none, is refused and a new Warm-up is
   run. A cycle that recorded no session ID is not checked for one. `--session` with
   an empty value is a usage error on `warmup` and `gate`;
2. re-verifies identity (R1 to R4), the binding (section 5) and `run-state.json`
   consistency;
3. requires attestation of the stage's Skill, the profile of the product (every profile
   for `UNCERTAIN`), and `AGENTS.md` if it changed, unless the same content was attested
   in this cycle;
4. records the stage authorization.

Gates are automatic. They are not checkpoints, never wait for the owner and never
change the three checkpoints of `Docs/ijos-process.md` section 3.

## 7. Installation and releases

`install.py` is run by the owner and never by a session. Python 3.12 or later and `git`;
standard library only; no administrator rights; no package is installed.

| Command | Effect |
| --- | --- |
| `install` (default) `[--platform KEY ...]` `[--force]` | Verifies the clone, registers it, links the entry point of each named platform, or of each whose command is on `PATH`, and runs `check` |
| `check` | Reports the registration, each entry point, a hiding skill and the `selfcheck`. Changes nothing |
| `version` | IJOS version, release tag, commit, agent version and place |
| `update` `[--to X.Y.Z]` | Without `--to`: fetches the release tags and lists them. With it: moves to that release |
| `config` `[--from FOLDER]` | Creates the researcher configuration from the shipped defaults or from existing files. Never overwrites a file |
| `history FOLDER` | Links a repository of earlier versions (section 5.2) |
| `uninstall` `[--platform KEY ...]` | Removes the entry points that lead here and, with the last one, the machine-local records. Leaves the clone, the configuration and every workspace |

Exit codes: `0` done; `2` refused or a check failed; `64` usage error.

- **All conflicts are checked before any change.** A real file or folder in the place of an
  entry point is never touched, with or without `--force`. A link that leads elsewhere is
  replaced only with `--force`, and its target is left alone.
- **A release is a tag `vX.Y.Z`** of this history. `update --to` refuses a tag that does not
  descend from the root commit and an installation with local changes. After the move the new
  release checks itself, with its own code; if that fails, the previous position is
  restored.
- **Nothing updates by itself.** The controller never uses the network, and an installation
  never follows a branch.
- An update changes the working tree and not the binding of a run (section 5.1).

## 8. Controller contract

Invocation: `python3 <skill dir>/ijos.py <command> [options]`. Python 3.12 or later.

| Command | Options | Effect |
| --- | --- | --- |
| `warmup` | `--project PATH` `--mode new\|resume` `[--workspace NAME_OR_PATH]` `[--source-folder PATH]...` `[--stage STAGE]` `[--session ID]` `[--json]` | Runs every check, writes the evidence, issues the read challenge |
| `attest` | `--workspace PATH` `[--product ARTICLE\|DOSSIER\|LITE\|CORPUS\|UNCERTAIN]` `[--depth COMPACT\|COMPREHENSIVE]` `[--answers-file PATH]` `[--json]`; answers on standard input | Verifies answers; authorizes, or issues the remaining challenge |
| `gate` | `--workspace PATH` `--stage STAGE` `[--product ...]` `[--depth ...]` `[--session ID]` `[--json]` | Stage gate (section 6) |
| `status` | `--workspace PATH` `[--json]` | Read-only state and live validity |
| `rebind` | `--workspace PATH` `--owner-decision ID` `[--register PATH]` `[--json]` | Switches the binding by owner decision |
| `selfcheck` | `[--json]` | Repository, version, Skills and dependencies only |

`--version` in place of a command prints what `install.py version` prints. Without
`--session`, the session ID is read from the environment variable of the platform (section
3). When two platforms both name a session, because one was started from the other, the
cycle is not bound to a session.

**Answers** (standard input or `--answers-file`), in either form:

- plain text, one answer per pair of lines: a header line `@@ <repository path>:<n>`
  followed by the text of that line. This form needs no escaping;
- JSON: `{"answers": [{"file": "<repository path>", "line": <n>, "text": "<line text>"}, ...]}`.

Standard input is never read from a terminal, and a pipe that delivers nothing within
three seconds counts as no answers: the controller never waits for the owner.

**Exit codes:** `0` the command succeeded (the status line says whether reads are still
required); `2` blocked; `64` usage error. Two cases keep the status line
`PENDING_ATTESTATION` with another exit code: `status` while a read attestation is
open (2), and `attest` when every file is attested but the product is not declared
(64).

**Output.** The first line is `IJOS-WARMUP STATUS: <STATUS>`, where status is
`PENDING_ATTESTATION`, `AUTHORIZED`, `BLOCKED`, `USAGE_ERROR` or, for `selfcheck` and
`status`, `VERIFIED` or `VALID`. `status` reports `VALID` while the working tree has
drifted from the binding, because the binding is still verifiable, and adds a note. The report follows, then a `NEXT ACTION` block with the exact
files to read, the lines to quote and the command to run. A blocked result ends with the
stop directive: the investigation must not proceed, and generic research is not a
substitute. With `--json` the command prints one JSON object instead.

**State statuses:** `PENDING_ATTESTATION`, `AUTHORIZED`, `BLOCKED`.

## 9. Privacy and safety

- No instruction, source file name or file content is recorded or printed. Paths and
  the session ID are recorded as given (section 4.6).
- Evidence lives in the project workspace, never in this repository. A project inside this
  repository is refused.
- The controller makes no network request and starts no process other than `git` and
  the conformance suite. The launcher may replace itself with the recorded Python (section
  3).
- It reads only this repository, the project path it is given, the source folders it
  is given (existence and entry count), the researcher configuration, a repository the owner
  linked, and its own directories in the system temporary directory. It never searches for a
  repository.
- The state file and the registration are evidence and configuration, not security
  boundaries: they detect accidental or naive edits and the accidental use of a copy,
  not a determined operator.

## 10. Non-goals

A research mode, product or preset of the agent's own (the agent carries the product
vocabulary of the methodology and defines none); combined or new Skills; specialized
agents; hooks; a subagent or `--agent` profile; any change to methodology, templates or
the three checkpoints; production or release tooling; synchronization with any other
environment.

## 11. Known limits

- Attestation proves access to sampled lines, not a full read or understanding, and
  any process that can print those lines passes it. For a run that reads from a
  snapshot, the sampled lines can be identical in the working-tree file.
- A gate requires a changed `AGENTS.md` to be read again but does not re-run G1 or V3
  on it, and a snapshot-bound run skips V3 for `AGENTS.md`. A new Warm-up of a run that
  reads the working tree applies both.
- For a snapshot-bound run D1 and D2 are advisory: the dependencies that the bound
  Skills name are not verified at the bound commit.
- V3 covers every profile for a run that reads the working tree, so an uncommitted edit
  to a profile the run does not use blocks a resume until it is committed or restored.
- A gate that is refused without blocking the cycle (cycle not authorized yet, another
  session, `run-state.json` without `ijos_version`) and a refused rebind print
  `BLOCKED` with the stop directive, although the cycle's authorization is unchanged.
  The remediation line names the step.
- An `UNCERTAIN` product stays `UNCERTAIN` in the evidence until a gate is run with
  `--product`.
- `UNCERTAIN` requires every profile of the manifest. A run that was bound to a version
  without one of these profiles while its product was still `UNCERTAIN` is therefore stopped
  (B1). It continues under its bound version when the owner's product decision (a product the
  binding supports) is declared at the next gate or recorded as `product_type` in
  `run-state.json`.
- `rebind` checks the form of the owner's decision row, not its meaning.
- The controller does not check that a corpus report stays inside its corpus. That is a
  methodological and editorial check, made in the source audit of the run.
- For a run bound to an earlier version, the governing file of that version is not
  exported: `git show <commit>:AGENTS.md` gives it (`Docs/ijos-process.md` section 4c).
- At each IJOS version bump the outgoing version and its last commit must be added to
  `legacy_versions` in `manifest.json`; until then a run of that version that has no
  Warm-up state file is blocked.
- The record of a Warm-up that is blocked before a workspace exists stays in the
  system temporary directory, with the paths and the session ID, until that directory
  is cleared. A Warm-up blocked on P2 with an existing workspace directory writes its
  evidence there.
- The snapshot export does not guard against a symbolic link planted in its own
  temporary directory.
- A context compaction inside one session keeps the session ID, so the controller
  cannot detect it: only the protocol rule makes the session run the Warm-up again.
- The platform may ask for permission to run the launcher and to read files outside the
  session's folder (this repository, the snapshot directory). These are tool permissions,
  not checkpoints.
- In a sandboxed session the project folder must be writable by the session; otherwise P4
  fails until the owner opens or adds that folder. The researcher configuration lies outside
  the project, so writing a confirmed correction there can need permission as well.
- A platform cannot be driven by the automated tests. They cover the launcher through a
  link, the installer with an empty home, and `SKILL.md` by static checks. Loading and
  following the skill is tested by hand on each platform.
- On Antigravity no session ID is known, so the controller cannot refuse a gate from another
  session there. Only the protocol rule makes the session run the Warm-up again.
- Windows is not supported: entry points are symbolic links.

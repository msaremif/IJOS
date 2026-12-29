# IJOS Agent

**The entry point of IJOS on every platform, with its mandatory Warm-up.** Agent version
2.1.0, for IJOS 0.7.x, on Claude Code, OpenAI Codex CLI and Google Antigravity CLI.

This file explains how the agent works, for researchers who want to know more than the main
`README.md` says and for developers. Installation, invocation, updating and removal are in
the main `README.md`. This file contains no methodology. The binding design is
`SPECIFICATION.md`; the protocol the session follows is `skill/SKILL.md`.

## More ways to ask

`/ijos` is written `$ijos` in Codex.

New investigation, ARTICLE (Deep Research):

```
/ijos Company One — ~/Investigations/Company-One — full IJOS investigation
/ijos شرکت یک — ~/Investigations/Company-One — تحقیق عمیق بکن
```

New investigation, DOSSIER:

```
/ijos Company One — ~/Investigations/Company-One — prepare a dossier on Company One
/ijos سوژه الف — ~/Investigations/Subject-A — تحقیق عمیق بکن و یک دوسیه فشرده آماده کن
```

New investigation, LITE (Lite Research):

```
/ijos Company One — ~/Investigations/Company-One — lite research: did Company One hold the license from Authority A in 2024?
/ijos شرکت یک — ~/Investigations/Company-One — دربارهٔ این پرسش یک تحقیق لایت انجام بده و یک مقالهٔ کوتاه بنویس
```

New investigation, CORPUS (Corpus Report):

```
/ijos Company One — ~/Investigations/Company-One — write a corpus report from the documents in this folder only
/ijos شرکت یک — ~/Investigations/Company-One — از اسناد این پوشه یک گزارش کورپوس دربارهٔ شرکت یک آماده کن
```

Resume a run, in the same session or in a new one:

```
/ijos resume ~/Investigations/Company-One
/ijos شرکت یک — ~/Investigations/Company-One — این تحقیق را ادامه بده
```

- `resume` and `check` are fixed words in both languages.
- The product is decided as `Docs/ijos-process.md` section 0 defines it. The lines above are
  illustrations, not a lookup list.

## What happens next

1. The session names the workspace `IJOS-<slug>` inside the project and runs the
   Warm-up. The controller receives paths and vocabulary only, never the subject or
   the instruction. For a new investigation the Warm-up first installs a newer approved
   release, if there is one.
2. The session reads the files the Warm-up names and quotes the lines it asks for.
3. On `AUTHORIZED` it reports the status, the IJOS version, the repository revision,
   the methodology fingerprint, the workspace and the product, and continues without
   waiting.
4. It runs the pipeline as `Docs/ijos-process.md` defines it, and passes a stage
   gate before research, Synthesis, Writing and the Machine Final.

The Warm-up and the stage gates are automatic checks. They are not checkpoints and
never wait for the owner: the three checkpoints are those of `Docs/ijos-process.md`
section 3.

## One agent, three platforms

```
~/.claude/skills/ijos  ─┐
                        ├─>  <installation>/Agents/ijos-agent/skill  ─>  ijos_warmup/  ─>  the methodology
~/.agents/skills/ijos  ─┘
```

Each platform finds a link in its own skills folder. The link leads to the one skill file,
the one launcher and the one controller of the installation. Nothing is copied, so no
platform can run another version. What differs between platforms is the table in
`ijos_warmup/platforms.py` (`SPECIFICATION.md` section 3).

The controller accepts only the registered installation: a complete git clone with the
expected identity and root commit, at the path that `install.py` recorded. A copy or a
clone at another path is refused.

## The Warm-up

Every invocation, every new session and every resume runs the Warm-up again.

### What it checks

| Group | What is verified |
| --- | --- |
| Repository (`R`) | The launcher sits in a git working tree with the expected identity and root commit, registered on this computer; the required paths exist; a linked repository of earlier versions can be used; for a new investigation, the newest release is installed and unchanged |
| Version (`V`) | The IJOS version declarations agree and are in the range the agent supports; the governing and methodology files are tracked and identical to `HEAD` |
| Governing files (`G`) | `AGENTS.md` is present and points to `Docs/ijos-process.md`; that file declares exactly three checkpoints; the stage vocabulary matches the manifest |
| Skills (`S`) | The Skills table agrees with the manifest; each of the three Skills exists, is not truncated and carries its identity header; `Methodology/` holds no unknown file |
| Dependencies (`D`) | Templates and Knowledge files exist; referenced repository paths resolve; the profile of the product is present where the product has one; the conformance suite passes; the researcher configuration, where there is one, can be used |
| Project (`P`) | The project path exists and lies outside this repository; the workspace is identified and writable; every required source folder exists; on resume, the run state parses |
| Binding (`B`) | The run is bound to an IJOS version without a silent change |

The full list, and which checks are mandatory, is `SPECIFICATION.md` section 4.1.

**The release check.** Only the Warm-up of a new investigation makes it. It asks GitHub for
the newest approved release, a tag `vX.Y.Z` on `main`. A newer one is downloaded, verified in
a temporary folder and installed, and the Warm-up starts again as that release. If GitHub
cannot be reached or the release fails its verification, the installed release is used and
the session tells you so. Installed files that were changed block a new investigation
(`SPECIFICATION.md` section 7.2).

**Read attestation.** A verified Warm-up names the files the session must follow
(`AGENTS.md`, `Docs/ijos-process.md`, the Skill of the entry stage, and the profile of
the product where it has one: the Dossier Product Profile for DOSSIER, the Lite Research
Product Profile for LITE, the Corpus Report Product Profile for CORPUS)
and line numbers picked at random. The
session reads each file in full and submits those lines exactly. For a new run it
declares the product in the same step. Authorization follows only when every answer
matches the current file (`SPECIFICATION.md` section 4.5).

**Stage gates.** Before `RESEARCH`, `SYNTHESIS`, `WRITING` and the Machine Final,
a gate repeats the identity and binding checks and requires the Skill of that stage
to be attested (`SPECIFICATION.md` section 6).

### What it writes

Two files, in the workspace `<project>/IJOS-<slug>/`:

| File | Content |
| --- | --- |
| `ijos-warmup.json` | The binding, the output type, the authorization, the attested files, every Warm-up record and an append-only history. It carries an integrity hash: a file edited outside the controller is rejected |
| `ijos-warmup-report.md` | The latest Warm-up report |

Both files hold the project, workspace and source-folder paths as given, which usually
name the topic, and the session ID. Neither holds the instruction, a source file name
or any file content, and a path must never carry a restricted value. The Warm-up
writes nothing into this repository. When it is blocked before
the workspace exists, it writes nothing into the project either: the report is
printed and the record goes to the system temporary directory
(`SPECIFICATION.md` section 4.6).

### What `BLOCKED` means

`IJOS-WARMUP STATUS: BLOCKED` means that a mandatory check failed, that three
attestations failed in one cycle, or that the launcher could not run. The
investigation is not authorized. The session stops: it does not start or continue
Discovery, Synthesis or Writing, does not research the subject by other means, does
not substitute generic research and does not look for another copy of IJOS.

The output lists every failed check with its detail and one remediation line. Fix
the cause and invoke IJOS again. No option skips a check.

| Check | Typical cause | What to do |
| --- | --- | --- |
| `R3` | A downloaded archive, a shallow clone or another history | Use a complete `git clone`; for a shallow one run `git fetch --unshallow --tags` |
| `R4` | No registration, or the installation was moved or copied | Run `python3 install.py` in the installation that is meant to be used; after a move or a copy add `--force` |
| `R7` | Files of the installation were changed, or it does not stand on a release | `git status` in the installation shows the files; restore them, or install a release with `python3 install.py update --to X.Y.Z` |
| `V3` | `AGENTS.md` or a methodology file differs from `HEAD` | Restore the file |
| `D4` | The conformance suite fails | Run `python3 Tests/ijos-conformance/check.py` and repair what it reports |
| `D5` | The researcher configuration is missing where `IJOS_CONFIG_DIR` says, lies inside the installation, or holds another file | Correct the path or the file |
| `P1`, `P5` | The project path or a required source folder is missing | Correct the path |
| `P2` | The project lies inside the installation | Move it out |
| `P3` | A new run names a workspace that already holds a run; a resume finds no run, or several | Resume the existing run, or name the workspace |
| `B1` | The run needs an IJOS version this installation does not hold | See Versions and resume |

### The evidence corpus of a CORPUS run

Every fact in a corpus report comes from the material you supplied or named. The
session keeps its normal tools: it may read technical documentation online and use the
software the work needs. It does not search for further facts about the subject. This is
a rule of the methodology, applied in the source audit, and not a block on tools
(`Methodology/corpus-profile-v1.md` CR-3 and CR-4).

To add material, tell the session what to add: it is recorded as your decision.

## Versions and resume

A run is bound to an IJOS version, a commit and the hashes of the methodology files
at that commit. The agent never changes a binding by itself.

- A new run is bound to the installed version at `HEAD`, after the release check.
- A resumed run never triggers an update.
- A resumed run keeps its binding. If IJOS was updated since, the run continues under its
  bound version: the bound files are exported to a snapshot directory and read from there,
  and the session reports the newer version at the next existing checkpoint.
- A run from before 0.7.0 needs the repository that holds its version, linked with
  `python3 install.py history <path>` (`SPECIFICATION.md` section 5.2). Without the link it
  is `BLOCKED`. It is never read under a newer version.
- Switching a run to the installed version needs an owner decision in the workspace's
  Owner Decision Register: one row with that ID, Status `ACTIVE`, a date, a decision
  text, and the IJOS version the run switches to. An unfilled template row is refused.
  The session then runs `rebind --owner-decision <ID>` and attests again. No
  checkpoint is added.

An authorization does not carry over to a new session. Start with `/ijos resume
<project path>`.

The rule the agent enforces is the Version rule of `Docs/ijos-process.md`
section 4c. The full table of cases is `SPECIFICATION.md` section 5.

## For developers

IJOS is source-available: changing it needs the permission described in
[LICENSE.md](../../LICENSE.md).

### Files

```
install.py                  Runs the installer below.
Agents/ijos-agent/
├── SPECIFICATION.md    The binding design. Read it first.
├── README.md           This file.
├── manifest.json       Repository identity, methodology set, stages, versions.
├── install.py          Installs, checks, updates and removes.
├── pyproject.toml      Lint and type-check configuration. No dependency.
├── skill/
│   ├── SKILL.md        The entry point of every platform.
│   ├── ijos.py         The launcher.
│   └── agents/         Display name for Codex.
├── ijos_warmup/        The Warm-up controller. Standard library only.
│   ├── synchronization.py  The release check of a new investigation.
│   ├── release.py      Finds, verifies and installs releases.
│   ├── startup.py      The lock, and the undoing of an interrupted update.
│   └── ...
├── tests/              Synthetic repositories and projects only.
└── local/              Machine-local records. Git-ignored.
```

### Controller commands

The session runs these; the owner normally does not.

```bash
python3 Agents/ijos-agent/skill/ijos.py <command> [options]
```

`warmup`, `attest`, `gate`, `status`, `rebind` and `selfcheck`; options, answer formats,
statuses and exit codes: `SPECIFICATION.md` section 8. The installer: section 7.

### Tests and lint

From the repository root:

```bash
python3 -m unittest discover -s Agents/ijos-agent/tests -t Agents/ijos-agent
```

```bash
python3 Tests/ijos-conformance/check.py
```

From `Agents/ijos-agent/`:

```bash
uvx ruff check . && uvx ruff format --check . && uvx pyright
```

The tests build synthetic repositories and projects in temporary directories. They
read no real project and write nothing to the home directory. `tests/README.md` maps each
required behavior to its tests.

### A new release

1. Change the version in `AGENTS.md`, `Docs/ijos-process.md`, `CHANGELOG.md`,
   `Templates/run-state.json` and both `warmup` commands of `skill/SKILL.md`. Add the outgoing version and its last commit to
   `legacy_versions` in `manifest.json` and adjust `supported_ijos_versions`.
2. Run the tests, and the conformance suite with the private list of names
   (`Docs/provenance.md`).
3. Commit on `main`, and tag the commit `vX.Y.Z`. Never move a published tag.
4. Push `main` first and the tag second. **Publishing the tag approves the release**: from
   then on every new investigation installs it. A tag that is not meant for that needs another
   form, such as `v0.8.0-rc.1`.

What a release must keep so that an older one can install it is in `SPECIFICATION.md` section
7.2, Between releases.

### A new platform

Add one row to `ijos_warmup/platforms.py` from the platform's official documentation, the
row in `SPECIFICATION.md` section 3, and the tests. A platform that cannot read a linked
skill folder, or needs another skill text, needs a design decision first: never a copy of
the methodology.

## Limits

- Attestation proves access to the sampled lines of the current files. It does not
  prove a complete read or understanding.
- The evidence file detects accidental or naive edits. It is not a security boundary.
- The registration stops the accidental use of a copy or a clone, not a deliberate
  registration of another one.
- The release check trusts the GitHub repository and who may publish there; releases are not
  signed.
- The agent does not check where a statement of a corpus report comes from. The source
  audit of the methodology does (`Methodology/corpus-profile-v1.md` CR-4).
- The platform may ask for permission to run the launcher and to read files outside the
  session's folder. These are tool permissions, not checkpoints.
- In a sandboxed session the project folder must be writable by the session; otherwise
  the Warm-up is blocked on `P4`.

The full list is `SPECIFICATION.md` section 11.

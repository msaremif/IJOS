# IJOS

**Investigative Journalism Operating System**: a research agent for investigative work,
for Claude Code, OpenAI Codex and Google Antigravity.

## What is IJOS?

IJOS is an investigative methodology that an AI coding agent can run. It is a git
repository of written rules, a small Python program that checks them, and one skill that
your agent platform loads.

You install it once. Then you open your agent in any research folder, name a subject and
say what you want. IJOS takes the investigation from the research plan through evidence
and synthesis to a finished text, and stops at three points for your decision.

IJOS is publicly available and source-available: anyone may read its source and use it
without payment. Changing or redistributing it needs permission. The terms are in
[LICENSE.md](LICENSE.md) and are explained under [License](#license).

The language model does the work. The rules it follows are the files of this repository,
not its memory: before every run IJOS checks that the installed methodology is complete
and unchanged, and that the model has opened it.

## What problems does it solve?

| Problem in AI-assisted research | What IJOS does |
| --- | --- |
| Claims appear without a traceable source | Every claim is tied to evidence with its origin and verification state |
| Assumptions and facts are mixed | Fact, claim and assessment are written differently and checked before the text is final |
| The model decides what matters | You decide at three checkpoints: the research plan, the direction of the text, the draft |
| Each run works by other rules | A new run starts with the newest approved release and stays bound to that exact version, also when IJOS is updated meanwhile |
| Personal data leaks into drafts and queries | Restricted data has its own rules in every stage |
| Drafts repeat corrected mistakes | Editorial rules are applied to the whole draft, and your corrections can be kept for later runs |

## Supported research products

| Product | What you get | Ask for |
| --- | --- | --- |
| **Article** (default) | A full investigation and an evidence-based article | "full IJOS investigation" or «تحقیق عمیق» |
| **Dossier** | A structured reference on a person, company, network or topic; compact or comprehensive | "a dossier" or «دوسیه» |
| **Lite Research** | A bounded answer to one question, with a short article | "lite research" or «تحقیق لایت» |
| **Corpus Report** | A report from the documents you supply and nothing else | "a corpus report" or «گزارش کورپوس» |

A corpus report has a closed evidence corpus, not a closed execution environment: every
fact comes from your documents, and the agent keeps its normal tools for the work itself.

## Supported platforms

| Platform | Invocation | Status in 0.7.1 |
| --- | --- | --- |
| Claude Code | `/ijos` | Tested on macOS with version 2.1.267 |
| OpenAI Codex CLI | `$ijos` | Tested on macOS with version 0.154.0 |
| Google Antigravity CLI | `/ijos` | Implemented from the official documentation; not tested on the platform |

All three run the same methodology, the same skill file and the same checking program.
IJOS is developed and tested on macOS. Linux should work and is not tested. Windows is not
supported.

## Prerequisites

- One of the platforms above, installed and signed in.
- `git`.
- Python 3.12 or later, available as `python3`. No Python package is needed.

The repository is public: no GitHub account and no sign-in is needed to install or update IJOS.

To check:

```bash
git --version
```

```bash
python3 --version
```

## Quick Start

```bash
git clone --branch v0.7.1 https://github.com/msaremif/IJOS.git ~/IJOS
```

```bash
python3 ~/IJOS/install.py
```

Keep `--branch v0.7.1` in the first command: a new investigation starts only from a release,
and the main branch can hold later changes that are not part of one.

Then open your agent in a research folder, in a **new** session, and type one line:

```
/ijos Company One — ~/Investigations/Company-One — full IJOS investigation
```

In Codex, write `$ijos` in place of `/ijos`.

## Installation

The clone is the installation: keep the folder. `install.py` finds the platforms on your
computer, creates one link for each in your personal skills folder, and checks the result.

| Platform | Link created |
| --- | --- |
| Claude Code | `~/.claude/skills/ijos` |
| OpenAI Codex and Google Antigravity | `~/.agents/skills/ijos` (one link for both) |

To install for one platform, or for one whose command is not on your `PATH` (for example
when you use only a desktop app), name it: `claude`, `codex` or `antigravity`.

```bash
python3 ~/IJOS/install.py --platform claude
```

```bash
python3 ~/IJOS/install.py --platform codex
```

```bash
python3 ~/IJOS/install.py --platform antigravity
```

To check an installation at any time:

```bash
python3 ~/IJOS/install.py check
```

The installer needs no administrator rights, installs no package and may be run again at
any time. It never replaces a skill it did not create: if another skill is already called
`ijos`, it stops, changes nothing and tells you where that skill is.

Use a complete `git clone`. A downloaded ZIP file or a shallow clone (`--depth 1`) is
refused, because IJOS verifies its own history.

To remove the links and the local records:

```bash
python3 ~/IJOS/install.py uninstall
```

Your research folders and your personal configuration are not touched. To remove IJOS
itself, delete the folder `~/IJOS`.

## How to invoke

| | Claude Code | OpenAI Codex | Google Antigravity |
| --- | --- | --- | --- |
| New investigation | `/ijos <subject> — <folder> — <instruction>` | `$ijos <subject> — <folder> — <instruction>` | `/ijos <subject> — <folder> — <instruction>` |
| Continue one | `/ijos resume <folder>` | `$ijos resume <folder>` | `/ijos resume <folder>` |
| Check only | `/ijos check` | `$ijos check` | `/ijos check` |

Subject and instruction can be in English or Persian. If you started the agent inside the
research folder, you can leave the folder out.

## How to start an investigation

1. Make a folder for the investigation, outside the IJOS folder. Put your documents, if you
   have any, in a subfolder named `Research Material`.
2. Start your agent in that folder and invoke IJOS with the subject and what you want.
3. IJOS runs its **Warm-up**: it installs a newer release of IJOS if there is one
   ([Updating](#updating)), verifies the installation, creates a workspace named
   `IJOS-<topic>` in your folder and reads the methodology. If a check fails, it stops and
   says why. It does not fall back to ordinary web research.
4. It continues by itself and asks for your decision at three checkpoints:
   1. the research plan;
   2. the findings and the direction of the text;
   3. the draft.
5. The run ends with the final document in the workspace.

Your agent may ask for permission to run the IJOS program, or to read files in the IJOS
folder. Both are needed. For the Warm-up of a new investigation it may also ask for network
access and for permission to write to the IJOS folder: without them IJOS cannot look for a
newer release, and says so. Codex runs commands without network access unless you allow
it: approve the Warm-up when it asks.

## A minimal example

A question that needs one short answer:

```
/ijos Company One — ~/Investigations/Company-One — lite research: did Company One hold a license from Authority A in 2024?
```

A report from your own documents only:

```
/ijos شرکت یک — ~/Investigations/Company-One — از اسناد این پوشه یک گزارش کورپوس آماده کن
```

After the first one, the folder holds this and the research files of the run:

```
Company-One/
└── IJOS-Company-One/
    ├── ijos-warmup-report.md    what was verified, and which version the run uses
    ├── ijos-warmup.json         the same as a protected record
    ├── run-state.json           where the run stands, so that it can be resumed
    └── ...
```

## Optional researcher configuration

IJOS works without any configuration. If you want it to keep your own writing preferences
and the corrections you make, create a private configuration:

```bash
python3 ~/IJOS/install.py config
```

This creates two files in `~/.config/ijos/`, outside the installation:

- `owner-editorial-profile-v1.md`: your preferences;
- `editorial-learning-log.md`: the corrections they rest on.

IJOS reads them when it writes, records your corrections there at the end of a run, and
turns a correction into a preference only when you confirm it. Updates never touch these
files. To use files you already have, add `--from <folder>`. To keep them elsewhere, set
the environment variable `IJOS_CONFIG_DIR` to that folder.

They are for writing preferences only: never put case facts, names or personal data there.

## Updating

**Automatically, when you start a new investigation.** The Warm-up asks GitHub for the newest
approved release of IJOS: a version tag, such as `v0.7.1`, on the main branch of the official
repository. If it is newer than yours, IJOS downloads it, checks it in a temporary folder,
installs it, and starts your investigation with it. You need no command.

- **Continuing an investigation never changes its version.** It keeps the one it started
  with, until you decide to switch it.
- **Without a network connection**, or when GitHub does not answer, the investigation starts
  with the installed release, which was verified before. The session tells you that no check
  was made.
- **If a newer release cannot be downloaded or fails its check**, nothing is installed, the
  installed release is used, and the session tells you why. An interrupted update is undone
  by the next IJOS command.
- **If files in the IJOS folder were changed**, a new investigation does not start. IJOS never
  overwrites, merges or uploads your changes: restore the files, or install a release as
  below.
- No GitHub account and no sign-in is needed.

Release 0.7.0 cannot do this yet: update it once by hand, as follows.

**By hand.** To see what is installed and which releases exist:

```bash
python3 ~/IJOS/install.py version
```

```bash
python3 ~/IJOS/install.py update
```

To move to a release, name it:

```bash
python3 ~/IJOS/install.py update --to 0.7.1
```

The update verifies the release first and changes nothing if a check fails. You can also
name an older release; the next new investigation installs the newest one again. Your
workspaces and your configuration are not changed by any update.

## Data handling and privacy

- Your research stays in your folder. IJOS writes to the workspace of the investigation, to
  the system's temporary folder and, if you created it, to your private configuration. It
  never writes your research into the IJOS folder and never uploads it to GitHub.
- The IJOS program contacts only GitHub, through `git`, and only to look for releases and
  download them: when a new investigation starts, and when you run `install.py update`. It
  sends nothing about your research: no subject, folder, file, record or configuration.
- **Your agent platform is a cloud service.** What the agent reads is processed by its
  provider under your account's terms. Decide which documents may be opened there before you
  start.
- IJOS has rules for restricted personal data, among them: such data never goes into a
  search or a prompt to an outside service, and enters a text only on your recorded decision
  (`AGENTS.md`, Restricted data). They instruct the agent. They are not a technical barrier.
- The Warm-up record holds folder names and a session ID. Do not put restricted data in a
  folder name.
- Do not keep research, credentials or personal data in the IJOS folder.

## Troubleshooting

`python3 ~/IJOS/install.py check` names the cause of most problems.

| What you see | What to do |
| --- | --- |
| The agent does not know `/ijos` or `$ijos` | Start a new session. Then run `install.py check` |
| `IJOS needs Python 3.12 or later` | Install a newer Python and make sure `python3 --version` shows it |
| `no supported agent platform was found on PATH` | Name your platform: `install.py --platform claude` |
| `already holds a skill that this installer did not create` | Move that folder away yourself, then install again |
| `is a link to ...` another installation | To replace that installation, run `install.py --force` |
| `this is a shallow clone` | Run `git fetch --unshallow --tags` in the IJOS folder |
| `R4`: the installation was copied or moved | Run `install.py --force` in the new folder |
| `V3`, `R7` or `were changed`: files of the installation differ | See them with `git status` in the IJOS folder and restore them with `git restore` |
| `R7`: the installation does not stand on a release, or its release is not on GitHub | Run `install.py update --to` with a release number |
| `Release check: NOT DONE` | The reason follows. Check the network, and that your agent may use it: `git -C ~/IJOS ls-remote origin` must list the releases, without a sign-in |
| `Release check: ... exists and was NOT INSTALLED` | The reason follows. The investigation runs with your release. Try `install.py update --to` with the number of the newer one |
| `an update of IJOS was interrupted and cannot be undone` | Restore the files the message names with `git restore` in the IJOS folder, then run the command again |
| `another IJOS command is still working` | Wait a minute and run the same command again |
| `P2`: the project path lies inside the IJOS repository | Use a research folder outside the IJOS folder |
| `P4`: not writable | Start the agent in the research folder, or allow it to write there |
| `B1`: the run needs an earlier version | Runs from before 0.7.0 need the repository that holds their version: `Agents/ijos-agent/SPECIFICATION.md` section 5.2 |
| `git clone` asks for a password or reports that the repository is not found | Check the address: `https://github.com/msaremif/IJOS.git`. The repository is public and needs no sign-in |

## Current release and validation status

**Release 0.7.1** (generation V7), December 23, 2026. Development release, not a stable one.

| | |
| --- | --- |
| Implemented | The four products, the Warm-up and stage gates, version binding, installer, automatic and manual updates, the entry points of three platforms |
| Tested with synthetic data | Installation, automatic and manual update, and removal; the checks of every product; a new investigation that installs a newer test release by itself, in Claude Code and in Codex; continuing an investigation of an earlier release, in Claude Code. With 0.7.0, one complete corpus report with invented documents in Claude Code and one in Codex. Not tested: Antigravity, Linux |
| Validated in real investigations | The core pipeline in its 0.4 form, in two complete investigations. The rules added since are **proposed, not validated** |

What must happen before the later rules count as validated is in `AGENTS.md`, Current state.
What changed is in `CHANGELOG.md`.

**To see how it works:** `Agents/ijos-agent/README.md` (the agent and its tests),
`Agents/ijos-agent/SPECIFICATION.md` (the contract of the checking program), `AGENTS.md`
(the rules of this repository) and `Docs/` (the process and the provenance record).

## License

IJOS is source-available under the [IJOS Public Use License v1.0](LICENSE.md). It is not
open-source software: the source is public, and the rights to change and redistribute it are
reserved. This is a summary; `LICENSE.md` holds the terms.

| You may, without payment | You need prior written permission to |
| --- | --- |
| Download, install, inspect and use IJOS for personal, academic, research, professional and commercial purposes | Modify the source code or the methodology |
| Configure it normally, your own editorial profile and learning log included | Create derivative works based on IJOS |
| Create, use and publish the research you produce with it | Redistribute, resell or republish IJOS, or distribute a modified or rebranded version |

Your rights under the GitHub Terms of Service and mandatory law are unaffected. Third-party
components keep their own licenses. IJOS comes without warranties of any kind.

The official repository is maintained by its owner alone and does not take pull requests.

`LICENSE.md` was added after release 0.7.1. The tags `v0.7.0` and `v0.7.1` stay as they were
published and do not contain the file: the current text is on the
[main branch](https://github.com/msaremif/IJOS/blob/main/LICENSE.md).

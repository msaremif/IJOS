# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions are those of the
methodology and its distribution; the IJOS Agent has a version of its own.

## [Unreleased]

Documentation and license only. The methodology, the agent and the version are those of 0.7.1.

### Added

- `LICENSE.md`: the IJOS Public Use License v1.0. IJOS is publicly available and
  source-available.

### Changed

- `README.md` explains the license, and that installing and updating need no GitHub account.
- The metadata of `Tools/media/video-redaction/` names the license of the repository in place
  of MIT.

## [0.7.1] - 2026-12-23

A new investigation starts from the newest approved release. The methodology is that of
0.7.0, unchanged.

### Added

- Automatic release synchronization. The Warm-up of every new investigation asks GitHub for
  the newest approved release, downloads and verifies a newer one, installs it, and starts
  again as that release before the investigation is bound
  (`Agents/ijos-agent/SPECIFICATION.md` section 7).
- Check R7 and a release check in the Warm-up record and report: what was asked, what was
  installed, and what the owner must be told when the check was not possible.
- A session that was started with the instructions of another release must read the installed
  `SKILL.md` before it is authorized.
- A lock on the installation, and the automatic undoing of an interrupted update.

### Changed

- IJOS Agent 2.1.0. `install.py update --to` checks a release before it changes the
  installation, not after.
- A new investigation is refused when files of the installation were changed or when the
  installation does not stand on a release.

Existing investigations keep the version they are bound to. Release 0.7.0 cannot find this
release by itself: it needs one manual update.

Status: **proposed, not validated** (`AGENTS.md`, Current state).

## [0.7.0] - 2026-12-23

Generation V7: IJOS as an installable agent for several platforms. The methodology is that
of 0.6.0, unchanged in substance.

### Added

- One installer, `install.py`, with `install`, `check`, `version`, `update`, `config`,
  `history` and `uninstall`.
- Entry points for OpenAI Codex and Google Antigravity beside Claude Code. All use one skill
  file, one checking program and one methodology.
- The researcher configuration: a private editorial profile and learning log outside the
  installation (`Docs/ijos-process.md` section 9). The repository ships empty defaults.
- Release-pinned updates that verify the new release and undo themselves on failure.
- A link to a local repository that holds versions before 0.7.0, for runs recorded under
  them (`Agents/ijos-agent/SPECIFICATION.md` section 5.2).
- `AGENTS.md`, the governing file for every platform. `CLAUDE.md` points to it.
- `Docs/provenance.md`: where this history comes from and what it leaves out.
- `check.py --config`, which checks a researcher's own profile and learning log.

### Changed

- IJOS Agent 2.0.0. The session ID is read from the platform; the repository identity is
  `ijos`; a project must lie outside the installation.
- The process document calls the running agent session the orchestrator, whatever platform
  it runs on.
- An investigation never writes into the installation.

### Removed

- One editor's personal profile and correction register, the design records, and every name
  from a real investigation, in the text, the checks and the history.

Status: **proposed, not validated** (`AGENTS.md`, Current state).

## Before 0.7.0

Developed in a separate, private repository whose history is not part of this one. In
short: 0.4 the three Skills, the checkpoints and the evidence model; 0.5 the dossier and
Lite Research products and the IJOS Agent with its Warm-up; 0.6 the corpus report, the
editorial rules, the learning route, geospatial enrichment and stage-specific evidence.

# Agents

Agent implementations: entry points, deterministic controllers, their tests and their
documentation. An agent invokes the methodology in this repository and never defines it.

| Agent | Version | Platforms | Invocation | Documents |
| --- | --- | --- | --- | --- |
| `ijos-agent` | 2.0.0 | Claude Code, OpenAI Codex, Google Antigravity | `/ijos` or `$ijos` | `ijos-agent/README.md`, `ijos-agent/SPECIFICATION.md` |

## Rules

- An agent never restates or changes a rule and adds no checkpoint. If a rule lives only in
  `Agents/`, it is misplaced.
- One skill file and one controller serve every platform. What differs between platforms
  stands in one table, `ijos-agent/ijos_warmup/platforms.py`. A platform's skills folder
  holds a link into this directory, never a copy.
- What an agent records about a run lives in that project's workspace. Machine-local records
  are written by the installer and ignored by git.
- Tests and examples use synthetic repositories, synthetic projects and placeholders only.

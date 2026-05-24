# Claude Code Plugin

The AgentOrk plugin lives in [`claude-plugin/`](../../claude-plugin/) at the repository root.

## Install

Add this repository as a marketplace (replace org/repo):

```text
/plugin marketplace add your-org/AgentOrk
```

Then install the `agentork` plugin from the marketplace menu.

## Contents

| Path | Purpose |
|------|---------|
| `.claude-plugin/plugin.json` | Plugin manifest |
| `skills/agentork-run/SKILL.md` | Skill for running workflows |
| `hooks/hooks.json` | Optional prompt hooks |

## Usage with Claude

Ask Claude to:

1. Validate: `agentork validate -c <yaml>`
2. Run: `agentork run -c <yaml>`
3. Or call the HTTP API if a server is running

The plugin does not embed the Python runtime — install `agentork` via pip on the machine where commands execute.

## Validate plugin

```bash
claude plugin validate claude-plugin/
```

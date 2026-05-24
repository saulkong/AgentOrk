# Local Monitor Dashboard

AgentOrk provides a browser dashboard inspired by [Claude Code context-timeline](https://github.com/davila7/claude-code-templates/tree/main/cli-tool/components/hooks/monitoring), adapted for workflow orchestration.

## How to find `run_id`

Each `agentork run` gets a UUID `run_id` (folder under `.agentork/runs/{run_id}/`).

| Method | How |
|--------|-----|
| CLI output | `Run ID: …` and `Run dir: …` after `agentork run` |
| Monitor URL | `agentork run … --dashboard` prints `Monitor: http://…/monitor/?run_id=…` |
| Dashboard dropdown | `agentork dashboard` without `--run-id` — pick a run at the top |
| Filesystem | Subfolder name under `.agentork/runs/` |
| `manifest.json` | `"run_id"` inside that folder |
| API | `GET /api/monitor/runs` |

The monitor scans `.agentork/runs` from the **cwd** when you start `dashboard` (override with `--runs-root`). Partial IDs in the URL work (min 4 chars). Custom ID: `--run-id my-demo-01`.

## Start monitor

```bash
# Dedicated monitor server (default http://127.0.0.1:7979)
agentork dashboard

# Open a specific run
agentork dashboard --run-id <uuid>

# Or via API server (port 8080)
agentork serve
# → http://127.0.0.1:8080/monitor/
```

Environment:

| Variable | Description |
|----------|-------------|
| `AGENTORK_MONITOR_PORT` | Default port when using `dashboard` (7979) |
| `AGENTORK_MONITOR_NO_BROWSER` | Set `1` to skip auto-open browser |
| `AGENTORK_RUNS_ROOT` | Runs directory (default `.agentork/runs`) |

## What you see

1. **Workflow topology** — nodes, edges, loops, parallel fan-out/fan-in groups, agent counts per stage
2. **Run status** — manifest status, current node, workflow/collaboration patterns
3. **Context timeline** — per-node column timeline (newest on top), color-coded:
   - `Task` / `node_start` — purple
   - `Bash` / `cli_invoke` — red
   - `Read` / `context_in` — green
   - `Write` / `context_out` — orange
4. **Agent detail** — click a node for full input/output JSON, logs, and events

## Data source

Reads run files directly (no replication):

- `.agentork/runs/{run_id}/manifest.json`
- `workflow.json` — snapshot of YAML at run start
- `events.jsonl` — framework events
- `nodes/{id}/input.json`, `output.json`
- `nodes/{id}/telemetry.jsonl` — optional agent-written tool events

### Agent telemetry format

External agents may append tool/context events:

```json
{"type": "tool_call", "tool_name": "Grep", "status": "ok", "duration_ms": 120, "summary": "pattern=foo"}
```

Write to: `{run_dir}/nodes/{node_id}/telemetry.jsonl`

## API

| Endpoint | Description |
|----------|-------------|
| `GET /monitor/` | Dashboard UI |
| `GET /api/monitor/runs` | List runs |
| `GET /api/monitor/runs/{id}/state` | Full snapshot |
| `GET /api/monitor/runs/{id}/nodes/{node_id}` | Node detail |
| `GET /api/monitor/stream?run_id=` | SSE refresh |

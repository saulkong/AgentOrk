---
name: agentork-run
description: Run AgentOrk YAML workflows that orchestrate external CLI agents via LangGraph. Use when the user wants to trigger, validate, or monitor agentork pipelines.
---

# AgentOrk Run

AgentOrk is an orchestration framework — it does **not** implement agents. Agents are external CLI commands defined in workflow YAML.

## Quick commands

```bash
# Validate workflow
agentork validate -c path/to/workflow.yaml

# Execute locally
agentork run -c path/to/workflow.yaml --inputs '{"key": "value"}'

# Start API server (set AGENTORK_API_KEY or AGENTORK_AUTH_DISABLED=1)
agentork serve --port 8080
```

## Monitor dashboard

```bash
agentork dashboard --run-id <run_id>
# or: agentork serve → http://localhost:8080/monitor/?run_id=<run_id>
```

Shows workflow topology, per-stage agent counts, run status, context timeline, and tool events (see `docs/en/monitor.md`).

## API trigger

```bash
curl -X POST http://localhost:8080/api/v1/runs \
  -H "X-API-Key: $AGENTORK_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"config_path": "examples/parallel_review.yaml", "inputs": {}}'
```

## When helping the user

1. Read their workflow YAML and confirm agents exist in `agents:` section.
2. Prefer `agentork validate` before `run`.
3. Run state is stored under `.agentork/runs/{run_id}/` (manifest + per-node I/O).
4. For parallel nodes, check `parallelism.mode` (`max` or `fixed`) and `limit`.

## Patterns (YAML)

- `workflow.pattern`: `sequential` | `parallel` | `evaluator_optimizer`
- `collaboration.pattern`: `generator_verifier` | `orchestrator_subagent` | `agent_teams` | `message_bus` | `shared_state`

See project `docs/en/yaml-reference.md` for full schema.

# YAML Reference

## Top-level fields

| Field | Type | Description |
|-------|------|-------------|
| `name` | string | Workflow name (required) |
| `version` | string | Config version |
| `workflow.pattern` | enum | `sequential`, `parallel`, `evaluator_optimizer`, `composite` |
| `collaboration.pattern` | enum | See architecture doc |
| `state.backend` | enum | `file` (default), `graph` |
| `state.base_dir` | string | Run directory template, `{run_id}` |
| `graph.nodes` | list | Node definitions |
| `graph.edges` | list | `from` / `to` (string or list) |
| `agents` | map | Agent ID → command config |
| `loops` | list | Embedded evaluator-optimizer loops (composable) |
| `evaluator_optimizer` | object | Legacy single-loop shorthand |
| `termination` | object | `max_rounds`, `idle_rounds` |

## Loop config (`loops[]`)

| Field | Description |
|-------|-------------|
| `id` | Loop identifier (default `default`) |
| `generator_node` | Generator node ID |
| `evaluator_node` | Evaluator node ID |
| `max_iterations` | Max retry rounds |
| `pass_condition` | `state_key` + `equals` to exit early |
| `on_success` | Node after pass (default graph END) |
| `on_exhausted` | Node after max iterations without pass (defaults to `on_success`) |

Combine with `graph.edges`: enter the loop from upstream (`aggregator -> draft`), connect `draft -> review` inside the loop; do **not** edge `review -> publish` manually — use `on_success: publish`.

## Node fields

| Field | Description |
|-------|-------------|
| `id` | Unique node ID |
| `agent` | Key in `agents` |
| `role` | Optional: `orchestrator`, `subagent`, `generator`, `verifier`, `worker` |
| `parallelism.mode` | `max` or `fixed` |
| `parallelism.limit` | Concurrency limit |
| `input.sources` | List of input sources |
| `output.targets` | List of output targets |
| `on_error` | `fail`, `continue`, `retry` |

## Input source (`input.sources[]`)

| Field | Description |
|-------|-------------|
| `from` | `upstream`, `state`, `file`, `literal`, `peer` |
| `node` / `nodes` | Upstream node ID(s) |
| `field` | Field in upstream output |
| `key` | State data key |
| `path` | File path template |
| `value` | Literal for `literal` |
| `merge` | `list`, `dict`, `concat_text` |

## Output target (`output.targets[]`)

| Field | Description |
|-------|-------------|
| `to` | `state`, `file`, `downstream` |
| `key` | State key |
| `path` | File path template |

## Agent config

```yaml
agents:
  my_agent:
    command: ["python3", "script.py", "{input_file}"]
    cwd: "."
    env: {}
    timeout_sec: 300   # -1 = wait until the process exits (no timeout)
    retries: 0
```

| Field | Description |
|-------|-------------|
| `timeout_sec` | Max seconds per subprocess call (default `300`). Use **`-1`** for no limit. |

Placeholders: `{input_file}`, `{input_json}`, `{run_dir}`, `{run_id}`, `{node_id}`, `{task_id}`.

Environment: `AGENTORK_RUN_ID`, `AGENTORK_NODE_ID`, `AGENTORK_INPUT_FILE`, `AGENTORK_TASK_ID`.

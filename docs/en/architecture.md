# Architecture

AgentOrk separates **orchestration** from **agent implementation**. Agents are external CLI processes; the framework handles graph construction, I/O routing, parallelism, and persistence.

## Components

| Module | Role |
|--------|------|
| `config/` | Pydantic YAML schema and loader |
| `state/` | `AgentOrkState` (LangGraph) + `FileStateStore` |
| `io/` | `IOResolver` — upstream, state, file, literal, peer |
| `agents/` | `CLIAgentRunner` — subprocess execution |
| `patterns/` | Workflow and collaboration pattern builders |
| `graph/` | LangGraph `StateGraph` compilation |
| `engine/` | `WorkflowExecutor` — run lifecycle |
| `api/` | FastAPI REST service |

## Workflow patterns

| Pattern | Use case |
|---------|----------|
| `sequential` | Strong dependencies, pipelines |
| `parallel` | Independent tasks, fan-out/fan-in |
| `evaluator_optimizer` | Generator + evaluator loop |

## Collaboration patterns

| Pattern | Use case |
|---------|----------|
| `generator_verifier` | Quality gates with iteration |
| `orchestrator_subagent` | Task split and delegate |
| `agent_teams` | Long-running worker pool |
| `message_bus` | Event-driven routing |
| `shared_state` | Decentralized shared files/state |

Top-level `workflow.pattern` and `collaboration.pattern` select default templates. Override with explicit `graph.nodes` and `graph.edges` for mixed topologies.

## Composing sequential, parallel, and loops

Use `workflow.pattern: composite` (or any pattern with explicit `graph.edges`) to combine:

1. **Sequential** — chain edges: `A -> B -> C`
2. **Parallel fan-out / fan-in** — one source to many targets, then many sources to one sink:
   ```yaml
   - from: orchestrator
     to: [security_scan, style_scan]
   - from: [security_scan, style_scan]
     to: aggregator
   ```
3. **Evaluator-optimizer loop** — declare `loops:`; the framework wires evaluator → tick → generator (retry) or `on_success` (exit):

   ```yaml
   loops:
     - id: refine
       generator_node: draft
       evaluator_node: review
       max_iterations: 3
       pass_condition:
         state_key: review.passed
         equals: true
       on_success: publish
   ```

See [`examples/combined_pipeline.yaml`](../../examples/combined_pipeline.yaml) for a full pipeline: extract → parallel review → aggregate → refine loop → publish.

## State model

Default: **file backend**. Each run stores:

- `manifest.json` — status, metadata
- `nodes/{id}/input.json`, `output.json`
- `logs/{id}.log`

LangGraph `AgentOrkState` holds indexes and merged keys; large payloads stay on disk.

## References

- [Anthropic workflow patterns](https://claude.com/blog/common-workflow-patterns-for-ai-agents-and-when-to-use-them)
- [Anthropic coordination patterns](https://claude.com/blog/multi-agent-coordination-patterns)

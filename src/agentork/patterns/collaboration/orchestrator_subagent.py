"""Orchestrator-subagent — orchestrator fans out tasks to subagents."""

from __future__ import annotations

from agentork.config.schema import WorkflowConfig
from agentork.patterns.registry import PatternBuilder


class OrchestratorSubagentBuilder(PatternBuilder):
    def apply(self, ctx, config: WorkflowConfig) -> None:
        orch = [n for n in config.graph.nodes if n.role == "orchestrator"]
        subs = [n for n in config.graph.nodes if n.role == "subagent"]
        if orch and subs:
            ctx.orchestrator_node = orch[0].id
            ctx.subagent_nodes = [s.id for s in subs]

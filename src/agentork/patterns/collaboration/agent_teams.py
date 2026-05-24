"""Agent teams — task queue with multiple worker agents."""

from __future__ import annotations

from agentork.config.schema import WorkflowConfig
from agentork.patterns.registry import PatternBuilder


class AgentTeamsBuilder(PatternBuilder):
    def apply(self, ctx, config: WorkflowConfig) -> None:
        workers = [n.id for n in config.graph.nodes if n.role in ("worker", "team_member")]
        if workers:
            ctx.team_workers = workers
            ctx.max_rounds = config.termination.max_rounds

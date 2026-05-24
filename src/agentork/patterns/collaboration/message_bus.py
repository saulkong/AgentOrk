"""Message bus — event-driven routing via state events."""

from __future__ import annotations

from agentork.config.schema import WorkflowConfig
from agentork.patterns.registry import PatternBuilder


class MessageBusBuilder(PatternBuilder):
    def apply(self, ctx, config: WorkflowConfig) -> None:
        ctx.message_bus = True
        routers = [n.id for n in config.graph.nodes if n.role == "router"]
        if routers:
            ctx.router_nodes = routers

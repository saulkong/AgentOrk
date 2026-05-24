"""Sequential workflow pattern — linear pipeline edges."""

from __future__ import annotations

from agentork.config.schema import GraphEdgeConfig, WorkflowConfig
from agentork.patterns.registry import PatternBuilder


class SequentialBuilder(PatternBuilder):
    def apply(self, ctx, config: WorkflowConfig) -> None:
        if config.graph.edges:
            return
        nodes = [n.id for n in config.graph.nodes]
        if len(nodes) < 2:
            return
        edges = []
        for i in range(len(nodes) - 1):
            edges.append(GraphEdgeConfig(**{"from": nodes[i], "to": nodes[i + 1]}))
        config.graph.edges.extend(edges)

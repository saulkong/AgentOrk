"""Parallel workflow pattern — fan-out / fan-in when edges not explicit."""

from __future__ import annotations

from agentork.config.schema import GraphEdgeConfig, WorkflowConfig
from agentork.patterns.registry import PatternBuilder


class ParallelBuilder(PatternBuilder):
    def apply(self, ctx, config: WorkflowConfig) -> None:
        if config.graph.edges:
            return
        nodes = config.graph.nodes
        if len(nodes) < 2:
            return
        root = nodes[0].id
        workers = [n.id for n in nodes[1:-1]] if len(nodes) > 2 else [nodes[1].id]
        sink = nodes[-1].id if len(nodes) > 2 else None
        if workers:
            config.graph.edges.append(
                GraphEdgeConfig(**{"from": root, "to": workers})
            )
        if sink and workers:
            config.graph.edges.append(
                GraphEdgeConfig(**{"from": workers, "to": sink})
            )

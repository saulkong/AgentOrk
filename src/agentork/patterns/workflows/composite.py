"""Composite workflow — topology from explicit graph.edges and loops."""

from __future__ import annotations

from agentork.config.schema import WorkflowConfig
from agentork.patterns.registry import PatternBuilder


class CompositeBuilder(PatternBuilder):
    """No auto-edges; user defines sequential, parallel fan-out/fan-in, and loops in YAML."""

    def apply(self, ctx, config: WorkflowConfig) -> None:
        return

"""Shared state — agents read/write common state with termination."""

from __future__ import annotations

from agentork.config.schema import WorkflowConfig
from agentork.patterns.registry import PatternBuilder


class SharedStateBuilder(PatternBuilder):
    def apply(self, ctx, config: WorkflowConfig) -> None:
        ctx.shared_state = True
        ctx.termination = config.termination

"""Evaluator-optimizer loop edges."""

from __future__ import annotations

from agentork.config.schema import GraphEdgeConfig, WorkflowConfig
from agentork.patterns.registry import PatternBuilder


class EvaluatorOptimizerBuilder(PatternBuilder):
    def apply(self, ctx, config: WorkflowConfig) -> None:
        if config.loops:
            return
        eo = config.evaluator_optimizer
        if not eo:
            return
        gen, ev = eo.generator_node, eo.evaluator_node
        if not any(e.from_ == gen and e.to == ev for e in config.graph.edges):
            config.graph.edges.append(GraphEdgeConfig(**{"from": gen, "to": ev}))
        ctx.loop_configs.append(
            {
                "id": "default",
                "generator": gen,
                "evaluator": ev,
                "max_iterations": eo.max_iterations,
                "pass_condition": eo.pass_condition,
                "on_success": eo.on_success,
                "on_exhausted": eo.on_exhausted,
            }
        )

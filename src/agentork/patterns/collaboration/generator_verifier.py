"""Generator-verifier collaboration — iterative verify loop."""

from __future__ import annotations

from agentork.config.schema import WorkflowConfig
from agentork.patterns.registry import PatternBuilder


class GeneratorVerifierBuilder(PatternBuilder):
    def apply(self, ctx, config: WorkflowConfig) -> None:
        gen_nodes = [n for n in config.graph.nodes if n.role == "generator"]
        ver_nodes = [n for n in config.graph.nodes if n.role == "verifier"]
        pairs = {(lc.generator_node, lc.evaluator_node) for lc in config.loops}
        if gen_nodes and ver_nodes and (gen_nodes[0].id, ver_nodes[0].id) not in pairs:
            ctx.loop_configs.append(
                {
                    "id": "generator_verifier",
                    "generator": gen_nodes[0].id,
                    "evaluator": ver_nodes[0].id,
                    "max_iterations": config.termination.max_rounds,
                    "pass_condition": None,
                    "on_success": None,
                    "on_exhausted": None,
                }
            )

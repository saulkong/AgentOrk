"""Pattern registry for workflow and collaboration builders."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from agentork.config.schema import (
    CollaborationPattern,
    WorkflowConfig,
    WorkflowPattern,
)

if TYPE_CHECKING:
    from agentork.graph.builder import GraphBuildContext


class PatternBuilder(ABC):
    """Base class for applying workflow/collaboration patterns to graph topology."""

    @abstractmethod
    def apply(self, ctx: GraphBuildContext, config: WorkflowConfig) -> None:
        """Mutate graph edges/nodes when explicit graph is minimal."""


class PatternRegistry:
    def __init__(self) -> None:
        self._workflow: dict[WorkflowPattern, PatternBuilder] = {}
        self._collaboration: dict[CollaborationPattern, PatternBuilder] = {}

    def register_workflow(self, pattern: WorkflowPattern, builder: PatternBuilder) -> None:
        self._workflow[pattern] = builder

    def register_collaboration(
        self, pattern: CollaborationPattern, builder: PatternBuilder
    ) -> None:
        self._collaboration[pattern] = builder

    def apply(self, ctx: GraphBuildContext, config: WorkflowConfig) -> None:
        wf = config.workflow.pattern
        collab = config.collaboration.pattern
        if wf in self._workflow:
            self._workflow[wf].apply(ctx, config)
        if collab in self._collaboration:
            self._collaboration[collab].apply(ctx, config)


_registry: PatternRegistry | None = None


def get_pattern_registry() -> PatternRegistry:
    global _registry
    if _registry is None:
        _registry = PatternRegistry()
        _register_defaults(_registry)
    return _registry


def _register_defaults(registry: PatternRegistry) -> None:
    from agentork.patterns.collaboration import (
        AgentTeamsBuilder,
        GeneratorVerifierBuilder,
        MessageBusBuilder,
        OrchestratorSubagentBuilder,
        SharedStateBuilder,
    )
    from agentork.patterns.workflows import (
        CompositeBuilder,
        EvaluatorOptimizerBuilder,
        ParallelBuilder,
        SequentialBuilder,
    )

    registry.register_workflow(WorkflowPattern.SEQUENTIAL, SequentialBuilder())
    registry.register_workflow(WorkflowPattern.PARALLEL, ParallelBuilder())
    registry.register_workflow(WorkflowPattern.COMPOSITE, CompositeBuilder())
    registry.register_workflow(
        WorkflowPattern.EVALUATOR_OPTIMIZER, EvaluatorOptimizerBuilder()
    )
    registry.register_collaboration(
        CollaborationPattern.GENERATOR_VERIFIER, GeneratorVerifierBuilder()
    )
    registry.register_collaboration(
        CollaborationPattern.ORCHESTRATOR_SUBAGENT, OrchestratorSubagentBuilder()
    )
    registry.register_collaboration(CollaborationPattern.AGENT_TEAMS, AgentTeamsBuilder())
    registry.register_collaboration(CollaborationPattern.MESSAGE_BUS, MessageBusBuilder())
    registry.register_collaboration(CollaborationPattern.SHARED_STATE, SharedStateBuilder())

"""Pydantic models for workflow YAML configuration."""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class WorkflowPattern(str, Enum):
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    EVALUATOR_OPTIMIZER = "evaluator_optimizer"
    COMPOSITE = "composite"  # explicit edges + loops; mix sequential/parallel/loop


class CollaborationPattern(str, Enum):
    GENERATOR_VERIFIER = "generator_verifier"
    ORCHESTRATOR_SUBAGENT = "orchestrator_subagent"
    AGENT_TEAMS = "agent_teams"
    MESSAGE_BUS = "message_bus"
    SHARED_STATE = "shared_state"


class StateBackend(str, Enum):
    FILE = "file"
    GRAPH = "graph"


class ParallelismMode(str, Enum):
    MAX = "max"
    FIXED = "fixed"


class MergeStrategy(str, Enum):
    LIST = "list"
    DICT = "dict"
    CONCAT_TEXT = "concat_text"


class OnErrorAction(str, Enum):
    FAIL = "fail"
    CONTINUE = "continue"
    RETRY = "retry"


class WorkflowConfigSection(BaseModel):
    pattern: WorkflowPattern = WorkflowPattern.SEQUENTIAL


class CollaborationConfigSection(BaseModel):
    pattern: CollaborationPattern = CollaborationPattern.ORCHESTRATOR_SUBAGENT


class StateConfigSection(BaseModel):
    backend: StateBackend = StateBackend.FILE
    base_dir: str = "./.agentork/runs/{run_id}"


class ParallelismConfig(BaseModel):
    mode: ParallelismMode = ParallelismMode.MAX
    limit: int = Field(default=3, ge=1)


class InputSource(BaseModel):
    from_: Literal["upstream", "state", "file", "literal", "peer"] = Field(alias="from")
    node: str | None = None
    nodes: list[str] | None = None
    field: str | None = None
    key: str | None = None
    path: str | None = None
    value: Any = None
    merge: MergeStrategy | None = None

    model_config = {"populate_by_name": True}


class OutputTarget(BaseModel):
    to: Literal["state", "file", "downstream"]
    key: str | None = None
    path: str | None = None
    field: str | None = None


class NodeInputConfig(BaseModel):
    sources: list[InputSource] = Field(default_factory=list)


class NodeOutputConfig(BaseModel):
    targets: list[OutputTarget] = Field(default_factory=list)


class GraphNodeConfig(BaseModel):
    id: str
    agent: str
    role: str | None = None
    depends_on: list[str] = Field(default_factory=list)
    parallelism: ParallelismConfig | None = None
    input: NodeInputConfig | None = None
    output: NodeOutputConfig | None = None
    on_error: OnErrorAction = OnErrorAction.FAIL


class GraphEdgeConfig(BaseModel):
    from_: str | list[str] = Field(alias="from")
    to: str | list[str]

    model_config = {"populate_by_name": True}


class GraphConfig(BaseModel):
    nodes: list[GraphNodeConfig] = Field(default_factory=list)
    edges: list[GraphEdgeConfig] = Field(default_factory=list)


class AgentConfig(BaseModel):
    command: list[str]
    cwd: str = "."
    env: dict[str, str] = Field(default_factory=dict)
    timeout_sec: int = Field(
        default=300,
        description="Per-invocation timeout in seconds; -1 means no limit",
    )
    retries: int = Field(default=0, ge=0)

    @field_validator("timeout_sec")
    @classmethod
    def validate_timeout_sec(cls, v: int) -> int:
        if v == -1 or v >= 1:
            return v
        raise ValueError("timeout_sec must be -1 (no limit) or a positive integer >= 1")


class PassCondition(BaseModel):
    state_key: str
    equals: Any = True


class LoopConfig(BaseModel):
    """Evaluator-optimizer loop embeddable anywhere in the graph."""

    id: str = "default"
    generator_node: str
    evaluator_node: str
    max_iterations: int = Field(default=5, ge=1)
    pass_condition: PassCondition | None = None
    on_success: str | None = None  # node after loop passes; default END
    on_exhausted: str | None = None  # after max_iterations without pass; default on_success


class EvaluatorOptimizerConfig(BaseModel):
    """Legacy single-loop shorthand (maps to loops[0])."""

    generator_node: str
    evaluator_node: str
    max_iterations: int = Field(default=5, ge=1)
    pass_condition: PassCondition | None = None
    on_success: str | None = None
    on_exhausted: str | None = None


class TerminationConfig(BaseModel):
    max_rounds: int = Field(default=10, ge=1)
    idle_rounds: int = Field(default=2, ge=0)


class WorkflowConfig(BaseModel):
    name: str
    version: str = "1.0"
    workflow: WorkflowConfigSection = Field(default_factory=WorkflowConfigSection)
    collaboration: CollaborationConfigSection = Field(
        default_factory=CollaborationConfigSection
    )
    state: StateConfigSection = Field(default_factory=StateConfigSection)
    graph: GraphConfig = Field(default_factory=GraphConfig)
    agents: dict[str, AgentConfig] = Field(default_factory=dict)
    loops: list[LoopConfig] = Field(default_factory=list)
    evaluator_optimizer: EvaluatorOptimizerConfig | None = None
    termination: TerminationConfig = Field(default_factory=TerminationConfig)

    @field_validator("agents")
    @classmethod
    def agents_not_empty_when_nodes(cls, v: dict[str, AgentConfig]) -> dict[str, AgentConfig]:
        return v

    @model_validator(mode="after")
    def validate_graph_agents(self) -> WorkflowConfig:
        if not self.graph.nodes:
            return self
        for node in self.graph.nodes:
            if node.agent not in self.agents:
                raise ValueError(
                    f"Node '{node.id}' references unknown agent '{node.agent}'"
                )
        return self

    @model_validator(mode="after")
    def normalize_loops(self) -> WorkflowConfig:
        """Merge legacy evaluator_optimizer into loops list."""
        if self.evaluator_optimizer and not self.loops:
            eo = self.evaluator_optimizer
            self.loops = [
                LoopConfig(
                    id="default",
                    generator_node=eo.generator_node,
                    evaluator_node=eo.evaluator_node,
                    max_iterations=eo.max_iterations,
                    pass_condition=eo.pass_condition,
                    on_success=eo.on_success,
                    on_exhausted=eo.on_exhausted,
                )
            ]
        return self

    @model_validator(mode="after")
    def validate_evaluator_optimizer(self) -> WorkflowConfig:
        if self.workflow.pattern == WorkflowPattern.EVALUATOR_OPTIMIZER:
            if not self.loops and self.evaluator_optimizer is None:
                raise ValueError(
                    "evaluator_optimizer or loops section required when workflow.pattern "
                    "is evaluator_optimizer"
                )
        loop_ids = [lc.id for lc in self.loops]
        if len(loop_ids) != len(set(loop_ids)):
            raise ValueError(f"Duplicate loop ids: {loop_ids}")
        node_ids = {n.id for n in self.graph.nodes}
        for lc in self.loops:
            for ref in (lc.generator_node, lc.evaluator_node, lc.on_success, lc.on_exhausted):
                if ref and ref not in node_ids and ref != "__end__":
                    raise ValueError(f"Loop '{lc.id}' references unknown node '{ref}'")
        return self

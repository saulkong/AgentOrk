"""Schema and loader tests."""

from pathlib import Path

import pytest

from agentork.config.loader import load_workflow_config
from agentork.config.schema import AgentConfig

EXAMPLES = Path(__file__).parent.parent / "examples"
STARTERS = Path(__file__).parent.parent / "tests" / "patterns" / "workflows" / "starter"


@pytest.mark.parametrize(
    "name",
    [
        "sequential_pipeline.yaml",
        "parallel_review.yaml",
        "generator_verifier.yaml",
        "combined_pipeline.yaml",
        "ai-pipeline/workflow-gen-rev-act.yaml",
        "ai-pipeline/workflow.yaml",
    ],
)
def test_example_configs_valid(name: str) -> None:
    cfg = load_workflow_config(EXAMPLES / name)
    assert cfg.name
    assert len(cfg.graph.nodes) >= 2
    for node in cfg.graph.nodes:
        assert node.agent in cfg.agents


@pytest.mark.parametrize(
    "path",
    sorted(STARTERS.glob("*.yaml")),
    ids=lambda p: p.name,
)
def test_starter_configs_valid(path: Path) -> None:
    cfg = load_workflow_config(path)
    assert cfg.name
    assert cfg.graph.nodes


@pytest.mark.parametrize("timeout_sec", [-1, 1, 300])
def test_agent_timeout_sec_valid(timeout_sec: int) -> None:
    AgentConfig(command=["echo"], timeout_sec=timeout_sec)


@pytest.mark.parametrize("timeout_sec", [0, -2])
def test_agent_timeout_sec_invalid(timeout_sec: int) -> None:
    with pytest.raises(ValueError, match="timeout_sec"):
        AgentConfig(command=["echo"], timeout_sec=timeout_sec)


def test_unknown_agent_raises() -> None:
    with pytest.raises(ValueError, match="unknown agent"):
        load_workflow_config(
            data={
                "name": "bad",
                "graph": {"nodes": [{"id": "a", "agent": "missing"}]},
                "agents": {},
            }
        )

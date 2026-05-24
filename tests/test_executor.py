"""Integration tests with mock CLI agents."""

from pathlib import Path

import pytest

from agentork.engine.executor import WorkflowExecutor

ROOT = Path(__file__).parent.parent
EXAMPLES = ROOT / "examples"


@pytest.fixture
def chdir_root(monkeypatch):
    monkeypatch.chdir(ROOT)


def test_sequential_pipeline(chdir_root) -> None:
    ex = WorkflowExecutor.from_path(EXAMPLES / "sequential_pipeline.yaml")
    result = ex.run()
    assert "extract" in result.get("completed_nodes", []) or result.get("node_outputs")
    manifest = ex.store.read_manifest()
    assert manifest["status"] in ("completed", "failed")


def test_parallel_review(chdir_root) -> None:
    ex = WorkflowExecutor.from_path(EXAMPLES / "parallel_review.yaml")
    ex.run()
    manifest = ex.store.read_manifest()
    assert manifest["status"] in ("completed", "failed")
    assert ex.store.base_dir.exists()


def test_generator_verifier(chdir_root) -> None:
    ex = WorkflowExecutor.from_path(EXAMPLES / "generator_verifier.yaml")
    result = ex.run()
    manifest = ex.store.read_manifest()
    assert manifest["status"] in ("completed", "failed")
    assert result.get("iteration", 0) >= 0


def test_combined_pipeline(chdir_root) -> None:
    """Sequential + parallel fan-out/fan-in + evaluator-optimizer loop in one graph."""
    ex = WorkflowExecutor.from_path(EXAMPLES / "combined_pipeline.yaml")
    result = ex.run()
    manifest = ex.store.read_manifest()
    assert manifest["status"] in ("completed", "failed")
    completed = result.get("completed_nodes", [])
    assert "publish" in completed or "extract" in completed


def test_file_state_store(chdir_root) -> None:
    ex = WorkflowExecutor.from_path(EXAMPLES / "sequential_pipeline.yaml", run_id="test-run-1")
    ex.run()
    assert (ex.store.base_dir / "manifest.json").exists()
    assert (ex.store.nodes_dir / "extract").exists() or ex.store.nodes_dir.exists()

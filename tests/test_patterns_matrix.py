"""Pattern matrix (3×5) + starter YAML smoke tests."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from agentork.config.loader import load_workflow_config
from agentork.engine.executor import WorkflowExecutor
from tests.patterns.matrix_specs import all_matrix_cases

ROOT = Path(__file__).parent.parent
STARTERS = sorted((ROOT / "tests/patterns/workflows/starter").glob("*.yaml"))
MATRIX = all_matrix_cases()


@pytest.fixture
def chdir_root(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(ROOT)


@pytest.fixture
def workspace_tmp() -> Path:
    with tempfile.TemporaryDirectory(prefix="agentork-pattern-") as d:
        yield Path(d)


@pytest.mark.parametrize("case_id,config_data", MATRIX, ids=[c[0] for c in MATRIX])
def test_pattern_matrix(
    chdir_root: None,
    workspace_tmp: Path,
    case_id: str,
    config_data: dict,
) -> None:
    config = load_workflow_config(data=config_data)
    ex = WorkflowExecutor(config)
    result = ex.run(inputs={"workspace": str(workspace_tmp)})
    manifest = ex.store.read_manifest()
    assert manifest["status"] == "completed", (
        f"{case_id}: {manifest.get('error')} errors={result.get('errors')}"
    )
    assert result.get("completed_nodes"), f"{case_id}: empty completed_nodes"

    if "shared_state" in case_id:
        assert (workspace_tmp / "shared_state.json").exists()
    if "message_bus" in case_id and case_id.startswith(("seq__", "eo__")):
        assert (workspace_tmp / "bus_events.jsonl").exists()


@pytest.mark.parametrize("config_path", STARTERS, ids=lambda p: p.stem)
def test_starter_workflow(
    chdir_root: None,
    workspace_tmp: Path,
    config_path: Path,
) -> None:
    ex = WorkflowExecutor.from_path(
        config_path,
        inputs={"workspace": str(workspace_tmp)},
    )
    result = ex.run()
    assert ex.store.read_manifest()["status"] == "completed"
    assert result.get("completed_nodes")


def test_matrix_case_count() -> None:
    assert len(MATRIX) == 16

"""Monitoring dashboard tests."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from agentork.api.app import create_app
from agentork.engine.executor import WorkflowExecutor
from agentork.monitor.snapshot import build_run_state, list_runs

ROOT = Path(__file__).parent.parent
EXAMPLES = ROOT / "examples"


@pytest.fixture
def client():
    return TestClient(create_app())


def test_monitor_runs_list(client, monkeypatch, tmp_path):
    monkeypatch.chdir(ROOT)
    monkeypatch.setenv("AGENTORK_AUTH_DISABLED", "1")
    r = client.get("/api/monitor/runs")
    assert r.status_code == 200
    assert "runs" in r.json()


def test_monitor_state_after_run(client, monkeypatch):
    monkeypatch.chdir(ROOT)
    ex = WorkflowExecutor.from_path(EXAMPLES / "sequential_pipeline.yaml")
    ex.run()
    r = client.get(f"/api/monitor/runs/{ex.run_id}/state")
    assert r.status_code == 200
    data = r.json()
    assert data["workflow"]["name"] == "sequential-pipeline"
    assert len(data["timeline"]["events"]) >= 3
    assert (ex.store.base_dir / "events.jsonl").exists()


def test_monitor_html(client):
    r = client.get("/monitor/?run_id=test")
    assert r.status_code == 200
    assert "AgentOrk Monitor" in r.text


def test_snapshot_list_runs(monkeypatch):
    monkeypatch.chdir(ROOT)
    runs = list_runs(ROOT / ".agentork" / "runs")
    assert isinstance(runs, list)


def test_build_run_state(monkeypatch):
    monkeypatch.chdir(ROOT)
    ex = WorkflowExecutor.from_path(EXAMPLES / "sequential_pipeline.yaml", run_id="mon-snap-1")
    ex.run()
    state = build_run_state(ex.store.base_dir)
    assert state["workflow"]["node_count"] == 3
    assert state["timeline"]["columns"]


def test_timeline_splits_parallel_tasks_by_instance_id(monkeypatch, tmp_path):
    """Each distinct execution gets its own instance_id / timeline column."""
    from agentork.monitor.events import EventRecorder

    run_dir = tmp_path / "run-1"
    run_dir.mkdir()
    (run_dir / "manifest.json").write_text('{"run_id":"run-1","status":"completed"}')
    log = EventRecorder(run_dir, "run-1")
    log.emit(
        "node_start",
        node_id="dispatch",
        task_id="task-0001",
        instance_id="dispatch:task-0001",
        detail={"task_id": "task-0001", "rel_path": "a.txt"},
    )
    log.emit(
        "cli_invoke",
        node_id="dispatch",
        task_id="task-0002",
        instance_id="dispatch:task-0002",
        detail={"task_id": "task-0002", "rel_path": "b.txt"},
    )
    log.emit(
        "subagent_step",
        node_id="dispatch",
        agent_id="gen",
        task_id="task-0001",
        instance_id="task-0001/gen@0",
        detail={"iteration": 0, "rel_path": "a.txt"},
    )
    log.emit(
        "subagent_step",
        node_id="dispatch",
        agent_id="gen",
        task_id="task-0001",
        instance_id="task-0001/gen@1",
        detail={"iteration": 1, "rel_path": "a.txt"},
    )
    state = build_run_state(run_dir)
    cols = state["timeline"]["columns"]
    assert "dispatch:task-0001" in cols
    assert "dispatch:task-0002" in cols
    assert "task-0001/gen@0" in cols
    assert "task-0001/gen@1" in cols
    inst_ids = {i["instance_id"] for i in state["instances"]}
    assert "task-0001/gen@0" in inst_ids
    assert len(inst_ids) >= 4
    for ev in state["timeline"]["events"]:
        assert ev["column"] == ev["instance_id"]

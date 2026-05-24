"""REST API routes for workflow runs."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, Field

from agentork.api.auth import verify_api_key
from agentork.config.loader import load_workflow_config
from agentork.engine.executor import WorkflowExecutor

router = APIRouter(prefix="/api/v1", dependencies=[Depends(verify_api_key)])

_runs: dict[str, WorkflowExecutor] = {}
_run_results: dict[str, dict[str, Any]] = {}


class CreateRunRequest(BaseModel):
    config_path: str | None = None
    config_yaml: str | None = None
    inputs: dict[str, Any] = Field(default_factory=dict)
    run_id: str | None = None


class CompleteRunRequest(BaseModel):
    metadata: dict[str, Any] = Field(default_factory=dict)


def _load_config(body: CreateRunRequest):
    if body.config_yaml:
        import yaml

        data = yaml.safe_load(body.config_yaml)
        return load_workflow_config(data=data)
    if body.config_path:
        path = Path(body.config_path)
        if not path.exists():
            raise HTTPException(404, f"Config not found: {path}")
        return load_workflow_config(path)
    raise HTTPException(400, "Provide config_path or config_yaml")


def _execute_run(run_id: str, executor: WorkflowExecutor, inputs: dict[str, Any]) -> None:
    try:
        result = executor.run(inputs=inputs)
        _run_results[run_id] = {"status": "completed", "result": dict(result)}
    except Exception as e:
        _run_results[run_id] = {"status": "failed", "error": str(e)}


@router.post("/runs")
async def create_run(body: CreateRunRequest, background_tasks: BackgroundTasks):
    config = _load_config(body)
    run_id = body.run_id or str(uuid.uuid4())
    executor = WorkflowExecutor(config, run_id=run_id)
    _runs[run_id] = executor
    _run_results[run_id] = {"status": "running"}
    background_tasks.add_task(_execute_run, run_id, executor, body.inputs)
    return {
        "run_id": run_id,
        "status": "running",
        "run_dir": str(executor.store.base_dir),
    }


@router.get("/runs/{run_id}")
async def get_run(run_id: str):
    executor = _runs.get(run_id)
    if executor:
        status = executor.get_status()
        result = _run_results.get(run_id, {})
        return {**status, **result}
    runs_root = Path(".agentork/runs")
    run_dirs = list(runs_root.glob(f"*{run_id}*")) if runs_root.exists() else []
    if run_dirs:
        from agentork.state.file_store import FileStateStore

        store = FileStateStore(run_dirs[0], run_id)
        return {"run_id": run_id, "manifest": store.read_manifest()}
    raise HTTPException(404, f"Run not found: {run_id}")


@router.post("/runs/{run_id}/complete")
async def complete_run(run_id: str, body: CompleteRunRequest):
    executor = _runs.get(run_id)
    if not executor:
        raise HTTPException(404, f"Run not found: {run_id}")
    manifest = executor.mark_complete(body.metadata)
    _run_results[run_id] = {"status": "completed", "manifest": manifest}
    return {"run_id": run_id, "status": "completed", "manifest": manifest}


@router.post("/runs/{run_id}/cancel")
async def cancel_run(run_id: str):
    executor = _runs.get(run_id)
    if not executor:
        raise HTTPException(404, f"Run not found: {run_id}")
    executor.cancel()
    _run_results[run_id] = {"status": "cancelled"}
    return {"run_id": run_id, "status": "cancelled"}

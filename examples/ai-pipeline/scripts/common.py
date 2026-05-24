"""Shared helpers for ai-pipeline example scripts.

Note: DIR_* names below are conventions of THIS demo only. AgentOrk does not
require ai-tests / ai-reports / ai-tasks — your own agents may use any layout
under ``workspace`` from ``--inputs``.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

# Example-only directory names (change here if you fork this demo).
DIR_TESTS = "ai-tests"
DIR_REPORTS = "ai-reports"
DIR_TASKS = "ai-tasks"


def load_input() -> dict:
    path = os.environ.get("AGENTORK_INPUT_FILE")
    if path and Path(path).exists():
        return json.loads(Path(path).read_text(encoding="utf-8"))
    if not sys.stdin.isatty():
        try:
            return json.load(sys.stdin)
        except json.JSONDecodeError:
            return {}
    return {}


def workspace_from(data: dict) -> Path:
    ws = data.get("workspace", ".")
    if isinstance(ws, list):
        ws = ws[0] if ws else "."
    if not ws and data.get("payload"):
        ws = data["payload"]
    return Path(ws).resolve()


def tests_dir(root: Path) -> Path:
    return root / DIR_TESTS


def reports_dir(root: Path) -> Path:
    return root / DIR_REPORTS


def tasks_dir(root: Path) -> Path:
    return root / DIR_TASKS


def tasks_md_path(root: Path) -> Path:
    return tasks_dir(root) / "tasks.md"


def stage_path(root: Path, task_id: str) -> Path:
    return tasks_dir(root) / "stage" / f"{task_id}.json"


def ensure_demo_dirs(root: Path) -> None:
    for d in (DIR_TESTS, DIR_REPORTS, DIR_TASKS):
        (root / d).mkdir(parents=True, exist_ok=True)


def task_id_from(data: dict) -> str:
    tid = data.get("task_id") or data.get("id")
    if not tid:
        raise KeyError("task_id (or id) missing from agent input")
    return str(tid)


def task_fields(data: dict) -> dict:
    """Normalize orchestrator task dict (id -> task_id)."""
    tid = task_id_from(data)
    rel = data.get("rel_path")
    if not rel:
        raise KeyError("rel_path missing from agent input")
    return {
        "task_id": tid,
        "rel_path": rel,
        "filename": data.get("filename", Path(rel).name),
        "source_path": data.get("source_path", ""),
    }


def subagent_instance_id(task_id: str, agent: str, payload: dict) -> str:
    """One execution = one instance, even if the script is shared (gen/rev/act)."""
    if payload.get("iteration") is not None:
        return f"{task_id}/{agent}@{payload['iteration']}"
    if payload.get("phase"):
        return f"{task_id}/{agent}@{payload['phase']}"
    return f"{task_id}/{agent}"


def emit_monitor_step(
    agent: str,
    task_id: str,
    summary: str,
    *,
    payload: dict | None = None,
    status: str = "ok",
    duration_ms: int | None = None,
) -> None:
    """Append a sub-agent step for the monitor timeline (gen / rev / act)."""
    import time

    node_id = os.environ.get("AGENTORK_NODE_ID")
    run_dir_env = os.environ.get("AGENTORK_RUN_DIR")
    if not node_id:
        return
    if run_dir_env:
        run_dir = Path(run_dir_env)
    else:
        input_file = os.environ.get("AGENTORK_INPUT_FILE")
        if not input_file:
            return
        run_dir = Path(input_file).resolve().parent.parent.parent
    tel = run_dir / "nodes" / node_id / "telemetry.jsonl"
    tel.parent.mkdir(parents=True, exist_ok=True)
    pl = payload or {}
    instance_id = subagent_instance_id(task_id, agent, pl)
    row = {
        "type": "subagent_step",
        "ts_ms": int(time.time() * 1000),
        "agent_id": agent,
        "task_id": task_id,
        "instance_id": instance_id,
        "tool_name": agent,
        "status": status,
        "duration_ms": duration_ms,
        "summary": summary,
        "iteration": pl.get("iteration"),
        "phase": pl.get("phase"),
        "rel_path": pl.get("rel_path"),
    }
    with tel.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def append_tasks_md(root: Path, task_id: str, rel_path: str, status: str) -> None:
    md = tasks_md_path(root)
    line = (
        f"\n- `{datetime.now(timezone.utc).isoformat()}` "
        f"**{task_id}** `{rel_path}` → **{status}**\n"
    )
    with md.open("a", encoding="utf-8") as f:
        f.write(line)

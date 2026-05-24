#!/usr/bin/env python3
"""
Run one task pipeline: gen -> (rev+gen)*max_iter -> rev(report) -> act.
Invoked by AgentOrk dispatch node (one task per call, parallel max 2).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import emit_monitor_step

MAX_LOOP = 4
SCRIPTS = Path(__file__).resolve().parent


def load_input() -> dict:
    path = os.environ.get("AGENTORK_INPUT_FILE")
    if path and Path(path).exists():
        return json.loads(Path(path).read_text(encoding="utf-8"))
    return {}


def run_script(name: str, payload: dict) -> dict:
    import tempfile

    script = SCRIPTS / f"{name}.py"
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False, encoding="utf-8"
    ) as tmp:
        json.dump(payload, tmp)
        tmp_path = tmp.name
    env = {**os.environ, "AGENTORK_INPUT_FILE": tmp_path}
    proc = subprocess.run(
        [sys.executable, str(script)],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"{name} failed: {proc.stderr or proc.stdout}")
    return json.loads(proc.stdout.strip() or "{}")


def append_tasks_md(root: Path, task_id: str, rel_path: str, status: str) -> None:
    from common import tasks_md_path

    md = tasks_md_path(root)
    line = (
        f"\n- `{datetime.now(timezone.utc).isoformat()}` "
        f"**{task_id}** `{rel_path}` → **{status}**\n"
    )
    with md.open("a", encoding="utf-8") as f:
        f.write(line)


def main() -> None:
    data = load_input()
    workspace = data.get("workspace")
    if isinstance(workspace, list):
        workspace = workspace[0] if workspace else "."
    task = data.get("task") or data
    if "id" in data and "rel_path" in data and "task" not in data:
        task = {k: data[k] for k in ("id", "filename", "rel_path", "source_path") if k in data}

    root = Path(workspace or data.get("workspace", ".")).resolve()
    task_id = task["id"]
    rel_path = task["rel_path"]
    source_path = task.get("source_path", "")
    base = {
        "workspace": str(root),
        "task_id": task_id,
        "filename": task["filename"],
        "rel_path": rel_path,
        "source_path": source_path,
    }

    append_tasks_md(root, task_id, rel_path, "running")

    def step(agent: str, payload: dict) -> dict:
        pl = {**payload, "rel_path": rel_path}
        t0 = time.time()
        emit_monitor_step(agent, task_id, f"{agent} start", payload=pl, status="pending")
        out = run_script(agent, pl)
        emit_monitor_step(
            agent,
            task_id,
            f"{agent} done",
            payload=pl,
            duration_ms=int((time.time() - t0) * 1000),
        )
        return out

    step("gen", {**base, "iteration": 0})
    for i in range(1, MAX_LOOP + 1):
        step("rev", {**base, "phase": "loop", "iteration": i})
        step("gen", {**base, "iteration": i})
    step("rev", {**base, "phase": "report", "iteration": MAX_LOOP})
    step("act", base)

    append_tasks_md(root, task_id, rel_path, "completed")
    print(
        json.dumps(
            {
                "task_id": task_id,
                "rel_path": rel_path,
                "status": "completed",
                "loops": MAX_LOOP,
            }
        )
    )


if __name__ == "__main__":
    main()

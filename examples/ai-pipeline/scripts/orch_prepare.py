#!/usr/bin/env python3
"""Orchestrator prepare: create dirs, list source files, emit task queue."""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from common import ensure_demo_dirs, tasks_dir, tasks_md_path


def load_input() -> dict:
    path = os.environ.get("AGENTORK_INPUT_FILE")
    if path and Path(path).exists():
        return json.loads(Path(path).read_text(encoding="utf-8"))
    if not sys.stdin.isatty():
        return json.load(sys.stdin)
    return {}


def main() -> None:
    data = load_input()
    root = Path(data.get("workspace", ".")).resolve()
    source_dir = Path(data.get("source_dir", ".")).resolve()

    ensure_demo_dirs(root)

    tasks = []
    if source_dir.is_dir():
        for fp in sorted(source_dir.rglob("*")):
            if fp.is_file():
                rel = fp.relative_to(source_dir).as_posix()
                tid = f"task-{len(tasks) + 1:04d}"
                entry = {
                    "id": tid,
                    "filename": fp.name,
                    "rel_path": rel,
                    "source_path": str(fp),
                }
                target = data.get("target_node")
                if target:
                    entry["target_node"] = target
                tasks.append(entry)

    tasks_md = tasks_md_path(root)
    ts = datetime.now(timezone.utc).isoformat()
    lines = [
        f"# AgentOrk Task Queue\n\nUpdated: {ts}\n",
        f"Source: `{source_dir}`\n",
        f"Total tasks: {len(tasks)}\n",
        f"Max parallel dispatch: 2\n\n",
        "## Tasks\n",
    ]
    for t in tasks:
        lines.append(f"- **{t['id']}** → `{t['rel_path']}` (pending)\n")
    tasks_md.write_text("".join(lines), encoding="utf-8")

    (tasks_dir(root) / "task_queue.json").write_text(
        json.dumps({"tasks": tasks, "source_dir": str(source_dir)}, indent=2),
        encoding="utf-8",
    )

    out = {
        "workspace": str(root),
        "source_dir": str(source_dir),
        "tasks": tasks,
        "task_count": len(tasks),
    }
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()

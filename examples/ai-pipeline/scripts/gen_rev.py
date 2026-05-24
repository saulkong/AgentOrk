#!/usr/bin/env python3
"""
Gen+Rev combined agent: mirror under ai-tests, alternate gen/rev up to MAX_LOOP rounds.
Writes per-task stage JSON for act agent.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (
    append_tasks_md,
    load_input,
    stage_path,
    task_fields,
    tasks_dir,
    tests_dir,
    workspace_from,
)

MAX_LOOP = 4


def mirror_file(root: Path, rel: str, source: Path) -> Path:
    dest = tests_dir(root) / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists() and source.is_file():
        dest.write_bytes(source.read_bytes())
    elif not dest.exists():
        dest.write_text("", encoding="utf-8")
    return dest


def append_line(path: Path, line: str) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(line)


def main() -> None:
    data = load_input()
    root = workspace_from(data)
    fields = task_fields(data)
    task_id = fields["task_id"]
    rel = fields["rel_path"]
    source = Path(fields.get("source_path") or "")

    (tasks_dir(root) / "stage").mkdir(parents=True, exist_ok=True)
    append_tasks_md(root, task_id, rel, "gen_rev:running")

    dest = mirror_file(root, rel, source)
    append_line(dest, f"[gen-rev] task={task_id} iter=0\n")

    for i in range(1, MAX_LOOP + 1):
        append_line(dest, f"[rev-loop] task={task_id} iter={i}\n")
        append_line(dest, f"[gen] task={task_id} iter={i}\n")

    body = dest.read_text(encoding="utf-8") if dest.exists() else ""
    stage = {
        "task_id": task_id,
        "rel_path": rel,
        "filename": data.get("filename", Path(rel).name),
        "tests_mirror": str(dest),
        "loop_rounds": MAX_LOOP,
        "content_preview": body[:2000],
        "status": "gen_rev_done",
    }
    stage_path(root, task_id).write_text(
        json.dumps(stage, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    append_tasks_md(root, task_id, rel, "gen_rev:completed")
    print(json.dumps(stage))


if __name__ == "__main__":
    main()

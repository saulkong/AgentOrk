#!/usr/bin/env python3
"""Act agent: read gen_rev stage result, write ai-reports mirror."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (
    append_tasks_md,
    load_input,
    reports_dir,
    stage_path,
    task_fields,
    tests_dir,
    workspace_from,
)


def main() -> None:
    data = load_input()
    root = workspace_from(data)
    fields = task_fields(data)

    stage = data
    if "gen_rev_result" in data:
        stage = data["gen_rev_result"]
    elif "status" not in data:
        sp = stage_path(root, fields["task_id"])
        if sp.exists():
            stage = json.loads(sp.read_text(encoding="utf-8"))

    task_id = stage.get("task_id") or fields["task_id"]
    rel = stage.get("rel_path") or fields["rel_path"]

    append_tasks_md(root, task_id, rel, "act:running")

    tests = tests_dir(root) / rel
    dest = reports_dir(root) / rel
    dest.parent.mkdir(parents=True, exist_ok=True)

    if tests.exists():
        dest.write_text(tests.read_text(encoding="utf-8"), encoding="utf-8")
    else:
        preview = stage.get("content_preview", "")
        dest.write_text(preview, encoding="utf-8")

    line = f"[act] task={task_id} — act已完成 (from gen_rev stage)\n"
    with dest.open("a", encoding="utf-8") as f:
        f.write(line)

    append_tasks_md(root, task_id, rel, "completed")
    print(
        json.dumps(
            {
                "agent": "act",
                "task_id": task_id,
                "rel_path": rel,
                "mirror": str(dest),
                "gen_rev_rounds": stage.get("loop_rounds"),
            }
        )
    )


if __name__ == "__main__":
    main()

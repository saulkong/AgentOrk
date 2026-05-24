#!/usr/bin/env python3
"""Gen agent (ai-pipeline demo): mirror under example DIR_TESTS folder."""

from __future__ import annotations

import json
from pathlib import Path

from common import load_input, tests_dir, workspace_from


def main() -> None:
    data = load_input()
    root = workspace_from(data)
    rel = data["rel_path"]
    task_id = data["task_id"]
    iteration = int(data.get("iteration", 0))
    source = Path(data.get("source_path", ""))

    dest = tests_dir(root) / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists() and source.is_file():
        dest.write_bytes(source.read_bytes())
    elif not dest.exists():
        dest.write_text("", encoding="utf-8")

    line = f"[gen] task={task_id} iter={iteration} at {dest.name}\n"
    with dest.open("a", encoding="utf-8") as f:
        f.write(line)

    print(
        json.dumps(
            {
                "agent": "gen",
                "task_id": task_id,
                "rel_path": rel,
                "mirror": str(dest),
                "iteration": iteration,
            }
        )
    )


if __name__ == "__main__":
    main()

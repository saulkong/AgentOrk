#!/usr/bin/env python3
"""Rev agent (ai-pipeline demo): writes to example DIR_TESTS / DIR_REPORTS."""

from __future__ import annotations

import json
from pathlib import Path

from common import load_input, reports_dir, tests_dir, workspace_from


def main() -> None:
    data = load_input()
    root = workspace_from(data)
    rel = data["rel_path"]
    task_id = data["task_id"]
    phase = data.get("phase", "loop")
    iteration = int(data.get("iteration", 0))

    if phase == "loop":
        dest = tests_dir(root) / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            dest.write_text("", encoding="utf-8")
        line = f"[rev-loop] task={task_id} iter={iteration}\n"
        with dest.open("a", encoding="utf-8") as f:
            f.write(line)
        mirror = str(dest)
    else:
        dest = reports_dir(root) / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        tests = tests_dir(root) / rel
        if tests.exists():
            dest.write_text(tests.read_text(encoding="utf-8"), encoding="utf-8")
        else:
            dest.write_text("", encoding="utf-8")
        line = f"[rev-report] task={task_id} — rev已完成\n"
        with dest.open("a", encoding="utf-8") as f:
            f.write(line)
        mirror = str(dest)

    print(
        json.dumps(
            {
                "agent": "rev",
                "task_id": task_id,
                "phase": phase,
                "iteration": iteration,
                "mirror": mirror,
            }
        )
    )


if __name__ == "__main__":
    main()

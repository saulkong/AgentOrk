#!/usr/bin/env python3
"""Finalize (ai-pipeline demo): aggregate example DIR_REPORTS into final.md."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from common import DIR_REPORTS, load_input, reports_dir, tasks_md_path, workspace_from


def main() -> None:
    data = load_input()
    root = workspace_from(data)
    results = data.get("dispatch_results") or data.get("act_results") or data.get("results")
    completed = 0
    if isinstance(results, dict):
        inner = results.get("results", results)
        if isinstance(inner, list):
            completed = sum(
                1
                for r in inner
                if isinstance(r, dict)
                and r.get("status") == "completed"
                or (isinstance(r.get("node_outputs"), dict))
            )
            if completed == 0 and inner:
                completed = len(inner)

    reports = reports_dir(root)
    sections = []
    for fp in sorted(reports.rglob("*")):
        if fp.is_file() and fp.name != "final.md":
            rel = fp.relative_to(reports).as_posix()
            body = fp.read_text(encoding="utf-8", errors="replace")
            sections.append(f"## {rel}\n\n```\n{body}\n```\n")

    ts = datetime.now(timezone.utc).isoformat()
    final = reports / "final.md"
    content = (
        f"# Final Report\n\nGenerated: {ts}\n\n"
        f"Tasks completed: {completed}\n\n"
        + "\n".join(sections)
    )
    final.write_text(content, encoding="utf-8")

    md = tasks_md_path(root)
    with md.open("a", encoding="utf-8") as f:
        f.write(
            f"\n## Orchestrator finalize ({ts})\n\n"
            f"All tasks done. See `{DIR_REPORTS}/final.md`.\n"
        )

    print(json.dumps({"final": str(final), "files": len(sections)}))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Fast CLI mock agents for workflow × collaboration pattern matrix tests."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def load_input() -> dict:
    path = os.environ.get("AGENTORK_INPUT_FILE")
    if path and Path(path).exists():
        return json.loads(Path(path).read_text(encoding="utf-8"))
    return {}


def workspace(data: dict) -> Path:
    ws = data.get("workspace") or data.get("data", {}).get("workspace") or "."
    if isinstance(ws, list):
        ws = ws[0] if ws else "."
    return Path(ws).resolve()


def main() -> None:
    role = sys.argv[1] if len(sys.argv) > 1 else "step"
    data = load_input()
    node_id = os.environ.get("AGENTORK_NODE_ID", "unknown")
    out: dict = {"role": role, "node_id": node_id, "ok": True}

    if role == "orchestrator":
        out["tasks"] = [
            {"id": "t1", "target_node": "worker_a", "item": "alpha"},
            {"id": "t2", "target_node": "worker_b", "item": "beta"},
        ]
        out["workspace"] = str(workspace(data))

    elif role == "generator":
        out["draft"] = {"content": f"draft-from-{node_id}", "version": 1}

    elif role == "verifier":
        it = int(data.get("iteration") or 0)
        passed = it >= 0
        out["passed"] = passed
        out["review"] = {"passed": passed, "iteration": it, "node_id": node_id}

    elif role in ("subagent", "worker", "team_member"):
        tid = data.get("task_id") or data.get("id") or "task-0"
        out["task_id"] = tid
        out["result"] = f"processed:{tid}"

    elif role == "publisher":
        root = workspace(data)
        bus = root / "bus_events.jsonl"
        bus.parent.mkdir(parents=True, exist_ok=True)
        with bus.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"event": "published", "from": node_id}, ensure_ascii=False) + "\n")
        out["event"] = "published"

    elif role == "subscriber":
        root = workspace(data)
        bus = root / "bus_events.jsonl"
        out["events"] = bus.read_text(encoding="utf-8") if bus.exists() else ""
        out["consumed"] = bool(out["events"])

    elif role == "shared":
        root = workspace(data)
        shared = root / "shared_state.json"
        shared.parent.mkdir(parents=True, exist_ok=True)
        doc: dict = {}
        if shared.exists():
            doc = json.loads(shared.read_text(encoding="utf-8"))
        doc[node_id] = int(doc.get(node_id, 0)) + 1
        shared.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        out["shared"] = doc
        out["writers"] = len(doc)

    elif role == "merge":
        out["merged"] = True
        payload = data.get("payload") or data.get("input")
        if isinstance(payload, list):
            out["parts"] = len(payload)

    elif role == "extract":
        out["stage"] = "extract"
        out["data"] = {"raw": True, "node_id": node_id}

    elif role == "validate":
        out["stage"] = "validate"
        out["valid"] = True
        out["node_id"] = node_id

    elif role == "store":
        out["stage"] = "store"
        out["stored"] = True
        out["node_id"] = node_id

    else:
        out["step"] = role
        out["echo"] = data.get("step") or data.get("echo") or "start"

    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()

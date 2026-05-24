"""Build monitoring snapshots from run directory + workflow config."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from agentork.config.loader import load_workflow_config
from agentork.config.schema import WorkflowConfig
from agentork.monitor.events import read_events


def _load_workflow(run_dir: Path) -> WorkflowConfig | None:
    for name in ("workflow.json", "workflow.yaml"):
        p = run_dir / name
        if not p.exists():
            continue
        if p.suffix == ".json":
            data = json.loads(p.read_text(encoding="utf-8"))
        else:
            data = yaml.safe_load(p.read_text(encoding="utf-8"))
        return load_workflow_config(data=data)
    return None


def _json_file(path: Path) -> Any:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def _preview(data: Any, limit: int = 400) -> str:
    text = json.dumps(data, ensure_ascii=False, default=str)
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _node_status(run_dir: Path, node_id: str, manifest: dict[str, Any]) -> str:
    current = manifest.get("current_node")
    if manifest.get("status") == "running" and current == node_id:
        return "running"
    out = run_dir / "nodes" / node_id / "output.json"
    if out.exists():
        return "completed"
    inp = run_dir / "nodes" / node_id / "input.json"
    if inp.exists():
        return "running"
    return "pending"


def _event_task_id(ev: dict[str, Any]) -> str | None:
    tid = ev.get("task_id")
    if tid:
        return str(tid)
    detail = ev.get("detail") or {}
    if detail.get("task_id"):
        return str(detail["task_id"])
    return None


def _step_suffix(detail: dict[str, Any]) -> str:
    if detail.get("iteration") is not None:
        return f"@{detail['iteration']}"
    if detail.get("phase"):
        return f"@{detail['phase']}"
    return ""


def _event_instance_id(ev: dict[str, Any]) -> str:
    """Stable id for one agent execution (distinct inputs/task/step => distinct id)."""
    iid = ev.get("instance_id")
    if iid:
        return str(iid)
    detail = ev.get("detail") or {}
    if detail.get("instance_id"):
        return str(detail["instance_id"])
    tid = _event_task_id(ev)
    nid = ev.get("node_id")
    agent = ev.get("agent_id")
    if ev.get("type") == "subagent_step" and tid and agent:
        return f"{tid}/{agent}{_step_suffix(detail)}"
    if tid and nid:
        return f"{nid}:{tid}"
    if tid:
        return str(tid)
    if nid:
        return str(nid)
    return "_workflow"


def _instance_display_label(instance_id: str, ev: dict[str, Any] | None = None) -> str:
    detail = (ev or {}).get("detail") or {}
    rel = detail.get("rel_path")
    tid = _event_task_id(ev) if ev else None
    if ":" in instance_id and "/" not in instance_id.split(":", 1)[-1]:
        node, task = instance_id.split(":", 1)
        base = f"{task}"
        if rel:
            base += f" · {rel}"
        return f"{base} ({node})"
    if "/" in instance_id:
        task_part, rest = instance_id.split("/", 1)
        if rel:
            return f"{task_part} · {rel} · {rest}"
        return f"{task_part} · {rest}"
    if rel:
        return f"{instance_id} · {rel}"
    return instance_id


def _build_instances(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, Any]] = {}
    for ev in events:
        iid = _event_instance_id(ev)
        if iid not in grouped:
            grouped[iid] = {
                "instance_id": iid,
                "label": _instance_display_label(iid, ev),
                "task_id": _event_task_id(ev),
                "node_id": ev.get("node_id"),
                "agent_script": ev.get("agent_id"),
                "rel_path": None,
                "event_count": 0,
            }
        row = grouped[iid]
        row["event_count"] += 1
        detail = ev.get("detail") or {}
        if detail.get("rel_path"):
            row["rel_path"] = detail["rel_path"]
            row["label"] = _instance_display_label(iid, ev)
    return sorted(grouped.values(), key=lambda r: r["instance_id"])


def _read_telemetry_events(run_dir: Path, node_id: str) -> list[dict[str, Any]]:
    tel = run_dir / "nodes" / node_id / "telemetry.jsonl"
    if not tel.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in tel.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        row.setdefault("node_id", node_id)
        rows.append(row)
    return rows


def _build_timeline_columns(
    config: WorkflowConfig | None,
    events: list[dict[str, Any]],
) -> list[str]:
    instance_ids = sorted({_event_instance_id(e) for e in events})
    if not config:
        return instance_ids

    by_node: dict[str, list[str]] = {}
    for ev in events:
        nid = ev.get("node_id")
        iid = _event_instance_id(ev)
        if nid and iid not in by_node.get(nid, []):
            by_node.setdefault(nid, []).append(iid)

    columns: list[str] = []
    for n in config.graph.nodes:
        nid = n.id
        ids = by_node.get(nid, [])
        if n.parallelism and len(ids) > 1:
            columns.extend(sorted(ids))
        elif ids:
            columns.append(ids[0] if len(ids) == 1 else nid)
        else:
            columns.append(nid)
    if "_workflow" not in columns:
        columns = ["_workflow", *columns]
    else:
        columns = ["_workflow", *[c for c in columns if c != "_workflow"]]
    seen = set(columns)
    for iid in instance_ids:
        if iid not in seen:
            columns.append(iid)
            seen.add(iid)
    return columns


def _parallel_groups(config: WorkflowConfig) -> list[dict[str, Any]]:
    groups: list[dict[str, Any]] = []
    for edge in config.graph.edges:
        src = edge.from_
        tgt = edge.to
        if isinstance(src, str) and isinstance(tgt, list) and len(tgt) > 1:
            groups.append(
                {
                    "kind": "fan_out",
                    "from": src,
                    "nodes": tgt,
                    "count": len(tgt),
                }
            )
        if isinstance(src, list) and len(src) > 1 and isinstance(tgt, str):
            groups.append(
                {
                    "kind": "fan_in",
                    "from": src,
                    "to": tgt,
                    "count": len(src),
                }
            )
    return groups


def build_run_state(run_dir: Path) -> dict[str, Any]:
    run_dir = Path(run_dir)
    manifest_path = run_dir / "manifest.json"
    manifest: dict[str, Any] = {}
    if manifest_path.exists() and manifest_path.stat().st_size > 0:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            manifest = {}

    run_id = manifest.get("run_id", run_dir.name)
    config = _load_workflow(run_dir)
    events = read_events(run_dir)
    if config:
        for node in config.graph.nodes:
            for row in _read_telemetry_events(run_dir, node.id):
                row.setdefault("ts_ms", row.get("ts_ms", 0))
                events.append(row)

    events.sort(key=lambda e: e.get("ts_ms", 0))
    version = events[-1].get("version", 0) if events else 0

    nodes_out: list[dict[str, Any]] = []
    agent_usage: dict[str, int] = {}

    if config:
        for n in config.graph.nodes:
            agent_usage[n.agent] = agent_usage.get(n.agent, 0) + 1
            inp = _json_file(run_dir / "nodes" / n.id / "input.json")
            out = _json_file(run_dir / "nodes" / n.id / "output.json")
            nodes_out.append(
                {
                    "id": n.id,
                    "agent": n.agent,
                    "role": n.role,
                    "status": _node_status(run_dir, n.id, manifest),
                    "parallelism": (
                        n.parallelism.model_dump() if n.parallelism else None
                    ),
                    "on_error": n.on_error.value,
                    "input_preview": _preview(inp) if inp is not None else None,
                    "output_preview": _preview(out) if out is not None else None,
                    "input_size": len(json.dumps(inp, default=str)) if inp else 0,
                    "output_size": len(json.dumps(out, default=str)) if out else 0,
                    "log_path": str(run_dir / "logs" / f"{n.id}.log"),
                }
            )

    loops = []
    edges = []
    if config:
        loops = [lc.model_dump() for lc in config.loops]
        for e in config.graph.edges:
            edges.append(
                {
                    "from": e.from_,
                    "to": e.to,
                }
            )

    instances = _build_instances(events)
    label_by_instance = {i["instance_id"]: i["label"] for i in instances}
    columns = _build_timeline_columns(config, events)

    timeline_events = []
    for ev in events:
        tid = _event_task_id(ev)
        iid = _event_instance_id(ev)
        timeline_events.append(
            {
                "id": ev.get("id"),
                "ts_ms": ev.get("ts_ms", 0),
                "column": iid,
                "instance_id": iid,
                "instance_label": label_by_instance.get(iid, iid),
                "tool_name": ev.get("tool_name") or ev.get("type"),
                "type": ev.get("type"),
                "status": ev.get("status", "ok"),
                "duration_ms": ev.get("duration_ms"),
                "summary": ev.get("summary"),
                "agent_id": ev.get("agent_id"),
                "task_id": tid,
                "node_id": ev.get("node_id"),
            }
        )

    return {
        "version": version,
        "run_id": run_id,
        "run_dir": str(run_dir),
        "manifest": manifest,
        "workflow": (
            {
                "name": config.name,
                "version": config.version,
                "workflow_pattern": config.workflow.pattern.value,
                "collaboration_pattern": config.collaboration.pattern.value,
                "node_count": len(config.graph.nodes),
                "agent_count": len(config.agents),
                "agent_usage": agent_usage,
                "parallel_groups": _parallel_groups(config),
                "loops": loops,
                "edges": edges,
                "nodes": nodes_out,
            }
            if config
            else None
        ),
        "instances": instances,
        "timeline": {
            "columns": columns,
            "events": timeline_events,
        },
        "events": events,
    }


def list_runs(runs_root: Path | None = None) -> list[dict[str, Any]]:
    root = runs_root or Path(".agentork/runs")
    if not root.exists():
        return []
    runs = []
    for d in sorted(root.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        if not d.is_dir():
            continue
        manifest = d / "manifest.json"
        if not manifest.exists():
            continue
        try:
            m = json.loads(manifest.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            m = {"run_id": d.name, "status": "unknown"}
        runs.append(
            {
                "run_id": m.get("run_id", d.name),
                "run_dir": str(d),
                "status": m.get("status"),
                "workflow": m.get("workflow"),
                "workflow_pattern": m.get("workflow_pattern"),
                "collaboration_pattern": m.get("collaboration_pattern"),
                "current_node": m.get("current_node"),
                "updated_at": m.get("updated_at"),
            }
        )
    return runs

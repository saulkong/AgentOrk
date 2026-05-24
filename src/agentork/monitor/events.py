"""Append-only run events for the monitoring dashboard."""

from __future__ import annotations

import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class EventRecorder:
    """Writes structured events to ``{run_dir}/events.jsonl``."""

    def __init__(self, run_dir: Path, run_id: str) -> None:
        self.run_dir = Path(run_dir)
        self.run_id = run_id
        self.path = self.run_dir / "events.jsonl"
        self._version = 0

    def emit(
        self,
        event_type: str,
        *,
        node_id: str | None = None,
        agent_id: str | None = None,
        task_id: str | None = None,
        instance_id: str | None = None,
        tool_name: str | None = None,
        status: str = "ok",
        duration_ms: int | None = None,
        summary: str | None = None,
        detail: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self._version += 1
        detail = dict(detail or {})
        if task_id and "task_id" not in detail:
            detail["task_id"] = task_id
        if instance_id and "instance_id" not in detail:
            detail["instance_id"] = instance_id
        event = {
            "id": str(uuid.uuid4()),
            "ts": datetime.now(timezone.utc).isoformat(),
            "ts_ms": int(time.time() * 1000),
            "run_id": self.run_id,
            "type": event_type,
            "node_id": node_id,
            "agent_id": agent_id,
            "task_id": task_id or detail.get("task_id"),
            "instance_id": instance_id or detail.get("instance_id"),
            "tool_name": tool_name or event_type,
            "status": status,
            "duration_ms": duration_ms,
            "summary": summary,
            "detail": detail,
            "version": self._version,
        }
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")
        return event

    def ingest_agent_telemetry(self, node_id: str) -> None:
        """Merge optional ``nodes/{id}/telemetry.jsonl`` written by external agents."""
        tel = self.run_dir / "nodes" / node_id / "telemetry.jsonl"
        if not tel.exists():
            return
        for line in tel.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            self.emit(
                row.get("type", "tool_call"),
                node_id=node_id,
                agent_id=row.get("agent_id"),
                task_id=row.get("task_id"),
                instance_id=row.get("instance_id"),
                tool_name=row.get("tool_name", "tool"),
                status=row.get("status", "ok"),
                duration_ms=row.get("duration_ms"),
                summary=row.get("summary"),
                detail=row,
            )


def read_events(run_dir: Path) -> list[dict[str, Any]]:
    path = run_dir / "events.jsonl"
    if not path.exists():
        return []
    events = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return events

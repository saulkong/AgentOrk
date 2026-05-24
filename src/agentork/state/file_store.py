"""File-based state persistence (default backend)."""

from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from agentork.monitor.events import EventRecorder


class FileStateStore:
    """Persists run manifest and per-node I/O under a run directory."""

    def __init__(self, base_dir: Path, run_id: str | None = None) -> None:
        self.run_id = run_id or str(uuid.uuid4())
        self._lock = threading.Lock()
        self.base_dir = Path(str(base_dir).replace("{run_id}", self.run_id))
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.nodes_dir = self.base_dir / "nodes"
        self.logs_dir = self.base_dir / "logs"
        self.nodes_dir.mkdir(exist_ok=True)
        self.logs_dir.mkdir(exist_ok=True)
        if not (self.base_dir / "manifest.json").exists():
            self.write_manifest({"run_id": self.run_id, "status": "created"})
        self._events: EventRecorder | None = None

    @property
    def events(self) -> EventRecorder:
        if self._events is None:
            from agentork.monitor.events import EventRecorder

            self._events = EventRecorder(self.base_dir, self.run_id)
        return self._events

    @classmethod
    def from_template(cls, template: str, run_id: str | None = None) -> FileStateStore:
        rid = run_id or str(uuid.uuid4())
        path = template.replace("{run_id}", rid)
        return cls(Path(path), rid)

    def manifest_path(self) -> Path:
        return self.base_dir / "manifest.json"

    def read_manifest(self) -> dict[str, Any]:
        with self._lock:
            path = self.manifest_path()
            if not path.exists() or path.stat().st_size == 0:
                return {}
            return json.loads(path.read_text(encoding="utf-8"))

    def write_manifest(self, updates: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            path = self.manifest_path()
            manifest = {}
            if path.exists() and path.stat().st_size > 0:
                try:
                    manifest = json.loads(path.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    manifest = {}
            manifest.update(updates)
            manifest["updated_at"] = datetime.now(timezone.utc).isoformat()
            tmp = path.with_suffix(".json.tmp")
            tmp.write_text(
                json.dumps(manifest, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            tmp.replace(path)
            return manifest

    def node_dir(self, node_id: str) -> Path:
        d = self.nodes_dir / node_id
        d.mkdir(parents=True, exist_ok=True)
        return d

    def write_node_input(self, node_id: str, data: Any) -> Path:
        path = self.node_dir(node_id) / "input.json"
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    def read_node_input(self, node_id: str) -> Any:
        path = self.node_dir(node_id) / "input.json"
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def write_node_output(self, node_id: str, data: Any) -> Path:
        path = self.node_dir(node_id) / "output.json"
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    def read_node_output(self, node_id: str) -> Any:
        path = self.node_dir(node_id) / "output.json"
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def log_path(self, node_id: str) -> Path:
        return self.logs_dir / f"{node_id}.log"

    def append_log(self, node_id: str, message: str) -> None:
        with self.log_path(node_id).open("a", encoding="utf-8") as f:
            ts = datetime.now(timezone.utc).isoformat()
            f.write(f"[{ts}] {message}\n")

    def context_vars(
        self, node_id: str | None = None, task_id: str | None = None
    ) -> dict[str, str]:
        return {
            "run_id": self.run_id,
            "run_dir": str(self.base_dir),
            "node_id": node_id or "",
            "task_id": task_id or "",
        }

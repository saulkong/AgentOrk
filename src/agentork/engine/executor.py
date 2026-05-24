"""Workflow execution engine."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from agentork.config.loader import load_workflow_config
from agentork.config.schema import WorkflowConfig
from agentork.graph.builder import GraphBuilder
from agentork.state.file_store import FileStateStore
from agentork.state.models import AgentOrkState, create_initial_state


class WorkflowExecutor:
    """Runs a workflow config to completion."""

    def __init__(
        self,
        config: WorkflowConfig,
        *,
        run_id: str | None = None,
        base_dir: str | Path | None = None,
    ) -> None:
        self.config = config
        rid = run_id or str(uuid.uuid4())
        template = base_dir or config.state.base_dir
        self.store = FileStateStore.from_template(str(template), rid)
        self.run_id = self.store.run_id
        self._cancelled = False

    @classmethod
    def from_path(
        cls,
        path: str | Path,
        *,
        run_id: str | None = None,
        inputs: dict[str, Any] | None = None,
    ) -> WorkflowExecutor:
        config = load_workflow_config(path)
        ex = cls(config, run_id=run_id)
        ex._initial_inputs = inputs
        return ex

    def cancel(self) -> None:
        self._cancelled = True
        self.store.write_manifest({"status": "cancelled"})

    def run(self, inputs: dict[str, Any] | None = None) -> AgentOrkState:
        initial = getattr(self, "_initial_inputs", None) or inputs or {}
        state = create_initial_state(self.run_id, inputs=initial)
        workflow_path = self.store.base_dir / "workflow.json"
        workflow_path.write_text(
            self.config.model_dump_json(indent=2),
            encoding="utf-8",
        )
        self.store.write_manifest(
            {
                "run_id": self.run_id,
                "status": "running",
                "workflow": self.config.name,
                "workflow_pattern": self.config.workflow.pattern.value,
                "collaboration_pattern": self.config.collaboration.pattern.value,
                "config_path": str(workflow_path),
            }
        )
        self.store.events.emit(
            "workflow_start",
            summary=self.config.name,
            detail={
                "workflow_pattern": self.config.workflow.pattern.value,
                "collaboration_pattern": self.config.collaboration.pattern.value,
                "node_count": len(self.config.graph.nodes),
                "agent_count": len(self.config.agents),
            },
        )
        try:
            builder = GraphBuilder(self.config, self.store)
            app = builder.build()
            result = app.invoke(state)
            final_status = "completed" if result.get("status") != "failed" else "failed"
            if self._cancelled:
                final_status = "cancelled"
            self.store.write_manifest({"status": final_status})
            self.store.events.emit(
                "workflow_end",
                status=final_status,
                summary=f"finished: {final_status}",
            )
            return result
        except Exception as e:
            self.store.write_manifest({"status": "failed", "error": str(e)})
            self.store.events.emit(
                "workflow_end",
                status="failed",
                summary=str(e),
            )
            raise

    def get_status(self) -> dict[str, Any]:
        manifest = self.store.read_manifest()
        return {
            "run_id": self.run_id,
            "run_dir": str(self.store.base_dir),
            "manifest": manifest,
        }

    def mark_complete(self, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
        updates = {"status": "completed", **(metadata or {})}
        return self.store.write_manifest(updates)

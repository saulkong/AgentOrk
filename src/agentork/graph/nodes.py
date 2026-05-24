"""Node factory — resolve I/O, run CLI agents, update state."""

from __future__ import annotations

import asyncio
import time
from typing import Any, Callable

from agentork.agents.cli_runner import CLIAgentRunner
from agentork.config.schema import GraphNodeConfig, OnErrorAction, WorkflowConfig
from agentork.io.resolver import IOResolver
from agentork.state.file_store import FileStateStore
from agentork.state.models import AgentOrkState


def make_node_fn(
    node: GraphNodeConfig,
    config: WorkflowConfig,
    store: FileStateStore,
    resolver: IOResolver,
    runner: CLIAgentRunner,
) -> Callable[[AgentOrkState], dict[str, Any]]:
    """Create a LangGraph node function for a single agent node."""

    def _instance_id(task_id: str | None) -> str:
        if task_id:
            return f"{node.id}:{task_id}"
        return node.id

    def _run_single(state: AgentOrkState, task: dict[str, Any] | None = None) -> dict[str, Any]:
        task_id = (task or {}).get("id")
        instance_id = _instance_id(task_id)
        store.write_manifest({"current_node": node.id, "status": "running"})
        store.append_log(node.id, f"Starting node {node.id}")
        t0 = time.time()
        store.events.emit(
            "node_start",
            node_id=node.id,
            agent_id=node.agent,
            task_id=task_id,
            instance_id=instance_id,
            tool_name="Task",
            status="pending",
            summary=(
                f"task={task_id}" if task_id else f"role={node.role or 'agent'}"
            ),
            detail={
                "role": node.role,
                "parallelism": (
                    node.parallelism.model_dump() if node.parallelism else None
                ),
                "task_id": task_id,
                "instance_id": instance_id,
                "rel_path": (task or {}).get("rel_path"),
            },
        )
        try:
            input_data = resolver.resolve_input(node, state, task_id=task_id, extra=task)
            run_data = state.get("data", {})
            for key in ("workspace", "source_dir"):
                if key in run_data and key not in input_data:
                    input_data[key] = run_data[key]
            if "workspace" not in input_data:
                ws = run_data.get("workspace")
                if ws:
                    input_data["workspace"] = ws
            store.events.emit(
                "context_in",
                node_id=node.id,
                agent_id=node.agent,
                task_id=task_id,
                instance_id=instance_id,
                tool_name="Read",
                status="ok",
                summary=f"input {len(str(input_data))} chars",
                detail={"preview": str(input_data)[:500]},
            )
            agent_cfg = config.agents[node.agent]
            output = runner.run(
                node.agent,
                agent_cfg,
                input_data,
                node_id=node.id,
                task_id=task_id,
            )
            elapsed = int((time.time() - t0) * 1000)
            store.events.emit(
                "context_out",
                node_id=node.id,
                agent_id=node.agent,
                task_id=task_id,
                instance_id=instance_id,
                tool_name="Write",
                status="ok",
                duration_ms=elapsed,
                summary=f"output {len(str(output))} chars",
                detail={"preview": str(output)[:500]},
            )
            store.events.ingest_agent_telemetry(node.id)
            store.events.emit(
                "node_end",
                node_id=node.id,
                agent_id=node.agent,
                task_id=task_id,
                instance_id=instance_id,
                tool_name="Task",
                status="ok",
                duration_ms=elapsed,
            )
            new_state = resolver.apply_output(node, state, output, task_id=task_id)
            completed = list(new_state.get("completed_nodes", []))
            if node.id not in completed:
                completed.append(node.id)
            return {
                "node_outputs": new_state.get("node_outputs", {}),
                "data": new_state.get("data", {}),
                "completed_nodes": [node.id],
                "current_node": node.id,
                "status": "running",
            }
        except Exception as e:
            store.append_log(node.id, f"Failed: {e}")
            store.events.emit(
                "node_end",
                node_id=node.id,
                agent_id=node.agent,
                task_id=task_id,
                instance_id=instance_id,
                tool_name="Task",
                status="error",
                duration_ms=int((time.time() - t0) * 1000),
                summary=str(e),
            )
            if node.on_error == OnErrorAction.CONTINUE:
                return {
                    "errors": [str(e)],
                    "completed_nodes": [node.id],
                    "current_node": node.id,
                }
            if node.on_error == OnErrorAction.RETRY:
                raise
            return {"errors": [str(e)], "status": "failed", "current_node": node.id}

    async def _run_parallel_batch(
        state: AgentOrkState,
        tasks: list[dict[str, Any]],
        limit: int,
        fixed: bool,
    ) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        sem = asyncio.Semaphore(limit)

        async def _one(task: dict[str, Any]) -> dict[str, Any]:
            async with sem:
                return await asyncio.to_thread(_run_single, state, task)

        if fixed:
            for i in range(0, len(tasks), limit):
                batch = tasks[i : i + limit]
                batch_results = await asyncio.gather(*[_one(t) for t in batch])
                results.extend(batch_results)
        else:
            batch_results = await asyncio.gather(*[_one(t) for t in tasks])
            results.extend(batch_results)
        return results

    def node_fn(state: AgentOrkState) -> dict[str, Any]:
        raw_tasks = state.get("tasks") or state.get("data", {}).get("tasks") or []
        if isinstance(raw_tasks, dict):
            raw_tasks = raw_tasks.get("tasks", [])
        tasks = [t for t in raw_tasks if isinstance(t, dict)] if isinstance(raw_tasks, list) else []
        node_tasks = [t for t in tasks if t.get("target_node") in (None, node.id)]
        if node_tasks and len(node_tasks) > 1 and node.parallelism:
            limit = node.parallelism.limit
            fixed = node.parallelism.mode.value == "fixed"

            async def _async_run() -> dict[str, Any]:
                partials = await _run_parallel_batch(state, node_tasks, limit, fixed)
                merged_output: dict[str, Any] = {"results": []}
                all_outputs: dict[str, Any] = dict(state.get("node_outputs", {}))
                all_data: dict[str, Any] = dict(state.get("data", {}))
                for p in partials:
                    if "node_outputs" in p:
                        all_outputs.update(p["node_outputs"])
                    if "data" in p:
                        all_data.update(p["data"])
                    if "results" in p.get("node_outputs", {}):
                        pass
                    merged_output["results"].append(p)
                resolver.apply_output(
                    node,
                    {**state, "node_outputs": all_outputs, "data": all_data},
                    merged_output,
                )
                return {
                    "node_outputs": {**all_outputs, node.id: merged_output},
                    "data": all_data,
                    "parallel_results": partials,
                    "completed_nodes": [node.id],
                    "current_node": node.id,
                }

            return asyncio.run(_async_run())
        return _run_single(state)

    return node_fn

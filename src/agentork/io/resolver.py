"""Resolve agent input/output from upstream, state, files, peers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from agentork.config.schema import (
    GraphNodeConfig,
    InputSource,
    MergeStrategy,
    OutputTarget,
    WorkflowConfig,
)
from agentork.state.file_store import FileStateStore
from agentork.state.models import AgentOrkState


class IOResolver:
    """Resolves configured I/O sources and targets for graph nodes."""

    def __init__(
        self,
        config: WorkflowConfig,
        store: FileStateStore,
    ) -> None:
        self.config = config
        self.store = store
        self._upstream: dict[str, list[str]] = {}
        self._build_upstream_map()

    def _build_upstream_map(self) -> None:
        for edge in self.config.graph.edges:
            sources = edge.from_ if isinstance(edge.from_, list) else [edge.from_]
            targets = edge.to if isinstance(edge.to, list) else [edge.to]
            for tgt in targets:
                self._upstream.setdefault(tgt, []).extend(sources)

    def _get_node(self, node_id: str) -> GraphNodeConfig | None:
        for n in self.config.graph.nodes:
            if n.id == node_id:
                return n
        return None

    def _render_path(self, template: str, node_id: str, task_id: str | None = None) -> Path:
        ctx = self.store.context_vars(node_id, task_id)
        rendered = template.format(**ctx)
        return Path(rendered)

    def _resolve_source(
        self,
        source: InputSource,
        state: AgentOrkState,
        node_id: str,
        *,
        task_id: str | None = None,
    ) -> Any:
        kind = source.from_
        if kind == "literal":
            return source.value
        if kind == "state":
            key = source.key or ""
            return state.get("data", {}).get(key)
        if kind == "file":
            path = self._render_path(source.path or "", node_id, task_id)
            if not path.exists():
                return None
            text = path.read_text(encoding="utf-8")
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                return text
        if kind == "upstream":
            nodes = []
            if source.node:
                nodes = [source.node]
            elif source.nodes:
                nodes = source.nodes
            else:
                nodes = self._upstream.get(node_id, [])
            values = []
            for n in nodes:
                out = state.get("node_outputs", {}).get(n)
                if out is None:
                    out = self.store.read_node_output(n)
                if source.field and isinstance(out, dict):
                    out = out.get(source.field, out)
                values.append(out)
            if len(values) == 1:
                return values[0]
            return self._merge_values(values, source.merge)
        if kind == "peer":
            peers = self._upstream.get(node_id, [])
            peer_outputs = []
            for p in peers:
                if p == node_id:
                    continue
                out = state.get("node_outputs", {}).get(p)
                if out is not None:
                    peer_outputs.append(out)
            return self._merge_values(peer_outputs, source.merge)
        return None

    def _merge_values(
        self,
        values: list[Any],
        strategy: MergeStrategy | None,
    ) -> Any:
        filtered = [v for v in values if v is not None]
        if not filtered:
            return None
        if strategy is None or strategy == MergeStrategy.LIST:
            return filtered
        if strategy == MergeStrategy.DICT:
            merged: dict[str, Any] = {}
            for i, v in enumerate(filtered):
                if isinstance(v, dict):
                    merged.update(v)
                else:
                    merged[str(i)] = v
            return merged
        if strategy == MergeStrategy.CONCAT_TEXT:
            return "\n".join(str(v) for v in filtered)
        return filtered

    def resolve_input(
        self,
        node: GraphNodeConfig,
        state: AgentOrkState,
        *,
        task_id: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        result: dict[str, Any] = dict(extra or {})
        if node.input and node.input.sources:
            parts = []
            for src in node.input.sources:
                val = self._resolve_source(src, state, node.id, task_id=task_id)
                if val is not None:
                    parts.append(val)
            if len(parts) == 1:
                payload = parts[0]
            elif parts:
                payload = parts
            else:
                payload = {}
            if isinstance(payload, dict):
                result.update(payload)
            else:
                result["payload"] = payload
        else:
            upstream = self._upstream.get(node.id, [])
            if upstream:
                last = upstream[-1]
                out = state.get("node_outputs", {}).get(last)
                if out is None:
                    out = self.store.read_node_output(last)
                if isinstance(out, dict):
                    result.update(out)
                elif out is not None:
                    result["payload"] = out
        self.store.write_node_input(node.id, result)
        return result

    def apply_output(
        self,
        node: GraphNodeConfig,
        state: AgentOrkState,
        output_data: Any,
        *,
        task_id: str | None = None,
    ) -> AgentOrkState:
        node_outputs = dict(state.get("node_outputs", {}))
        node_outputs[node.id] = output_data
        data = dict(state.get("data", {}))

        if node.output and node.output.targets:
            for target in node.output.targets:
                self._apply_target(target, output_data, data, node.id, task_id)
        else:
            data[f"{node.id}_output"] = output_data

        self.store.write_node_output(node.id, output_data)
        return {
            **state,
            "node_outputs": node_outputs,
            "data": data,
        }

    def _apply_target(
        self,
        target: OutputTarget,
        output_data: Any,
        data: dict[str, Any],
        node_id: str,
        task_id: str | None,
    ) -> None:
        if target.to == "state" and target.key:
            if target.field and isinstance(output_data, dict):
                data[target.key] = output_data.get(target.field, output_data)
            else:
                data[target.key] = output_data
        elif target.to == "file" and target.path:
            path = self._render_path(target.path, node_id, task_id)
            path.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(output_data, (dict, list)):
                path.write_text(
                    json.dumps(output_data, indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
            else:
                path.write_text(str(output_data), encoding="utf-8")

"""Build LangGraph StateGraph from workflow YAML."""

from __future__ import annotations

from typing import Any

from langgraph.graph import END, START, StateGraph

from agentork.agents.cli_runner import CLIAgentRunner
from agentork.config.schema import LoopConfig, PassCondition, WorkflowConfig
from agentork.graph.nodes import make_node_fn
from agentork.io.resolver import IOResolver
from agentork.patterns.registry import get_pattern_registry
from agentork.state.file_store import FileStateStore
from agentork.state.models import AgentOrkState


class GraphBuildContext:
    """Mutable context passed to pattern builders."""

    def __init__(self) -> None:
        self.loop_configs: list[dict[str, Any]] = []
        self.orchestrator_node: str | None = None
        self.subagent_nodes: list[str] = []
        self.team_workers: list[str] = []
        self.max_rounds: int = 10
        self.message_bus: bool = False
        self.router_nodes: list[str] = []
        self.shared_state: bool = False
        self.termination: Any = None

    @property
    def loop_config(self) -> dict[str, Any] | None:
        return self.loop_configs[0] if self.loop_configs else None

    @loop_config.setter
    def loop_config(self, value: dict[str, Any] | None) -> None:
        if value is None:
            self.loop_configs = []
        else:
            self.loop_configs = [value]


class GraphBuilder:
    def __init__(
        self,
        config: WorkflowConfig,
        store: FileStateStore,
    ) -> None:
        self.config = config
        self.store = store
        self.resolver = IOResolver(config, store)
        self.runner = CLIAgentRunner(store)
        self.ctx = GraphBuildContext()
        get_pattern_registry().apply(self.ctx, config)

    def _collect_loops(self) -> list[dict[str, Any]]:
        loops: list[dict[str, Any]] = []
        seen: set[str] = set()

        def add(lc: dict[str, Any]) -> None:
            lid = lc.get("id", "default")
            if lid in seen:
                return
            seen.add(lid)
            loops.append(lc)

        for loop in self.config.loops:
            add(self._loop_to_dict(loop))
        for lc in self.ctx.loop_configs:
            add(lc)
        return loops

    @staticmethod
    def _loop_to_dict(loop: LoopConfig) -> dict[str, Any]:
        return {
            "id": loop.id,
            "generator": loop.generator_node,
            "evaluator": loop.evaluator_node,
            "max_iterations": loop.max_iterations,
            "pass_condition": loop.pass_condition,
            "on_success": loop.on_success,
            "on_exhausted": loop.on_exhausted,
        }

    def _check_pass(self, state: AgentOrkState, pc: PassCondition | None) -> bool:
        if not pc:
            return False
        parts = pc.state_key.split(".")
        val: Any = state.get("data", {})
        for p in parts:
            if isinstance(val, dict):
                val = val.get(p)
            else:
                val = None
                break
        return val == pc.equals

    def _make_loop_router(self, lc: dict[str, Any]):
        loop_id = lc["id"]

        def route(state: AgentOrkState) -> str:
            iters = state.get("loop_iterations", {}).get(loop_id, 0)
            max_iter = lc.get("max_iterations", 5)
            if self._check_pass(state, lc.get("pass_condition")):
                return "success"
            if iters >= max_iter:
                return "exhausted"
            return "continue"

        return route

    def _make_loop_tick(self, loop_id: str):
        def tick(state: AgentOrkState) -> dict[str, Any]:
            iters = dict(state.get("loop_iterations", {}))
            iters[loop_id] = iters.get(loop_id, 0) + 1
            global_iter = state.get("iteration", 0) + 1
            return {"loop_iterations": {loop_id: iters[loop_id]}, "iteration": global_iter}

        return tick

    def _resolve_loop_target(self, target: str | None, default: str = "__end__") -> str:
        if not target or target == "__end__":
            return END
        return target

    def _wire_loops(self, graph: StateGraph, loops: list[dict[str, Any]]) -> set[str]:
        """Attach loop tick nodes; return evaluator node ids owned by loops."""
        loop_evaluators: set[str] = set()
        for lc in loops:
            loop_id = lc["id"]
            gen = lc["generator"]
            ev = lc["evaluator"]
            loop_evaluators.add(ev)
            tick_name = f"_loop_tick_{loop_id}"
            graph.add_node(tick_name, self._make_loop_tick(loop_id))

            if not any(
                e.from_ == gen and e.to == ev for e in self.config.graph.edges
            ):
                graph.add_edge(gen, ev)

            graph.add_edge(ev, tick_name)
            on_success = self._resolve_loop_target(lc.get("on_success"))
            on_exhausted = self._resolve_loop_target(
                lc.get("on_exhausted") or lc.get("on_success")
            )
            graph.add_conditional_edges(
                tick_name,
                self._make_loop_router(lc),
                {
                    "continue": gen,
                    "success": on_success,
                    "exhausted": on_exhausted,
                },
            )
        return loop_evaluators

    def build(self) -> Any:
        """Compile and return LangGraph runnable."""
        graph = StateGraph(AgentOrkState)
        nodes = {n.id: n for n in self.config.graph.nodes}
        loops = self._collect_loops()

        for node_cfg in self.config.graph.nodes:
            fn = make_node_fn(
                node_cfg,
                self.config,
                self.store,
                self.resolver,
                self.runner,
            )
            graph.add_node(node_cfg.id, fn)

        loop_evaluators = self._wire_loops(graph, loops) if loops else set()

        entry_nodes = self._find_entry_nodes()
        if entry_nodes:
            if len(entry_nodes) == 1:
                graph.add_edge(START, entry_nodes[0])
            else:
                for en in entry_nodes:
                    graph.add_edge(START, en)

        for edge in self.config.graph.edges:
            src = edge.from_
            tgt = edge.to
            sources = src if isinstance(src, list) else [src]
            targets = tgt if isinstance(tgt, list) else [tgt]
            for s in sources:
                for t in targets:
                    if t in loop_evaluators and len(targets) == 1:
                        continue
                    graph.add_edge(s, t)

        exit_nodes = self._find_exit_nodes()
        loop_exits = set()
        for lc in loops:
            for key in ("on_success", "on_exhausted"):
                t = lc.get(key)
                if t and t != "__end__":
                    loop_exits.add(t)

        for ex in exit_nodes:
            if ex in loop_evaluators:
                continue
            if ex in loop_exits:
                graph.add_edge(ex, END)
                continue
            if ex not in nodes:
                continue
            graph.add_edge(ex, END)

        if not self.config.graph.edges and not loops:
            node_ids = list(nodes.keys())
            if node_ids:
                graph.add_edge(START, node_ids[0])
                for i in range(len(node_ids) - 1):
                    graph.add_edge(node_ids[i], node_ids[i + 1])
                graph.add_edge(node_ids[-1], END)

        return graph.compile()

    def _find_entry_nodes(self) -> list[str]:
        if not self.config.graph.edges:
            if self.config.graph.nodes:
                return [self.config.graph.nodes[0].id]
            return []
        loop_gens = {lc.generator_node for lc in self.config.loops}
        targets = set()
        sources = set()
        for e in self.config.graph.edges:
            t = e.to if isinstance(e.to, list) else [e.to]
            s = e.from_ if isinstance(e.from_, list) else [e.from_]
            targets.update(t)
            sources.update(s)
        entries = list(sources - targets)
        filtered = [e for e in entries if e not in loop_gens]
        return filtered or entries

    def _find_exit_nodes(self) -> list[str]:
        if not self.config.graph.edges:
            if self.config.graph.nodes:
                return [self.config.graph.nodes[-1].id]
            return []
        targets = set()
        sources = set()
        for e in self.config.graph.edges:
            t = e.to if isinstance(e.to, list) else [e.to]
            s = e.from_ if isinstance(e.from_, list) else [e.from_]
            targets.update(t)
            sources.update(s)
        return list(sources - targets)

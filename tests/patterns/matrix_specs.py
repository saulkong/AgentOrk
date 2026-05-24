"""Build minimal workflow configs for 3×5 pattern matrix (no bloated YAML on disk)."""

from __future__ import annotations

from typing import Any

SCRIPT = "tests/patterns/scripts/pattern_agent.py"

WORKFLOWS = ("sequential", "parallel", "evaluator_optimizer")
COLLABORATIONS = (
    "generator_verifier",
    "orchestrator_subagent",
    "agent_teams",
    "message_bus",
    "shared_state",
)


def _cmd(role: str) -> dict[str, Any]:
    return {"command": ["python3", SCRIPT, role], "cwd": ".", "timeout_sec": 30}


def _agents(*roles: str) -> dict[str, Any]:
    return {r: _cmd(r) for r in roles}


def _shell(name: str, workflow: str, collaboration: str) -> dict[str, Any]:
    return {
        "name": name,
        "workflow": {"pattern": workflow},
        "collaboration": {"pattern": collaboration},
        "graph": {"nodes": [], "edges": []},
        "agents": {},
    }


def _verifier_node() -> dict[str, Any]:
    return {
        "id": "review",
        "agent": "verifier",
        "role": "verifier",
        "output": {"targets": [{"to": "state", "key": "review", "field": "review"}]},
    }


def _eo(gen: str = "draft", ev: str = "review", success: str = "done") -> dict[str, Any]:
    return {
        "evaluator_optimizer": {
            "generator_node": gen,
            "evaluator_node": ev,
            "max_iterations": 2,
            "pass_condition": {"state_key": "review.passed", "equals": True},
            "on_success": success,
        }
    }


def _orch_node() -> dict[str, Any]:
    return {
        "id": "orchestrator",
        "agent": "orchestrator",
        "role": "orchestrator",
        "output": {"targets": [{"to": "state", "key": "tasks", "field": "tasks"}]},
    }


def _parallel_workers(
    head: str,
    workers: list[tuple[str, str]],
    sink: str,
    *,
    tasks_from_orch: bool = False,
) -> tuple[list[dict], list[dict]]:
    """head -> [workers] -> sink."""
    nodes: list[dict] = [{"id": head, "agent": head}]
    edges: list[dict] = []
    wids = []
    for nid, role in workers:
        node: dict[str, Any] = {"id": nid, "agent": role, "role": role}
        if tasks_from_orch and role == "subagent" and nid == workers[0][0]:
            node["parallelism"] = {"mode": "max", "limit": 2}
            node["input"] = {
                "sources": [{"from": "upstream", "node": "orchestrator", "field": "tasks"}]
            }
        nodes.append(node)
        wids.append(nid)
    nodes.append({"id": sink, "agent": "merge"})
    edges = [
        {"from": head, "to": wids},
        {"from": wids, "to": sink},
    ]
    return nodes, edges


def build(workflow: str, collaboration: str) -> dict[str, Any]:
    key = f"{workflow}__{collaboration}"
    cfg = _shell(key, workflow, collaboration)

    if workflow == "sequential":
        cfg.update(_build_sequential(collaboration))
    elif workflow == "parallel":
        cfg.update(_build_parallel(collaboration))
    else:
        cfg.update(_build_evaluator(collaboration))
    return cfg


def _build_sequential(collaboration: str) -> dict[str, Any]:
    if collaboration == "generator_verifier":
        return {
            "agents": _agents("generator", "verifier"),
            "graph": {
                "nodes": [
                    {"id": "draft", "agent": "generator", "role": "generator"},
                    _verifier_node(),
                ],
            },
            **_eo(success="review"),
        }
    if collaboration == "orchestrator_subagent":
        return {
            "agents": _agents("orchestrator", "subagent", "merge"),
            "graph": {
                "nodes": [
                    _orch_node(),
                    {"id": "worker", "agent": "subagent", "role": "subagent"},
                    {"id": "done", "agent": "merge"},
                ],
            },
        }
    if collaboration == "agent_teams":
        return {
            "agents": _agents("orchestrator", "team_member", "merge"),
            "graph": {
                "nodes": [
                    {"id": "lead", "agent": "orchestrator", "role": "orchestrator"},
                    {"id": "worker_a", "agent": "team_member", "role": "team_member"},
                    {"id": "done", "agent": "merge"},
                ],
            },
        }
    if collaboration == "message_bus":
        return {
            "agents": _agents("publisher", "subscriber", "merge"),
            "graph": {
                "nodes": [
                    {"id": "publish", "agent": "publisher", "role": "router"},
                    {"id": "listen", "agent": "subscriber"},
                    {"id": "done", "agent": "merge"},
                ],
            },
        }
    # shared_state
    return {
        "agents": _agents("shared", "merge"),
        "graph": {
            "nodes": [
                {"id": "writer_a", "agent": "shared"},
                {"id": "writer_b", "agent": "shared"},
                {"id": "done", "agent": "merge"},
            ],
        },
    }


def _build_parallel(collaboration: str) -> dict[str, Any]:
    if collaboration == "generator_verifier":
        return {
            "agents": _agents("merge", "generator", "verifier"),
            "graph": {
                "nodes": [
                    {"id": "hub", "agent": "merge"},
                    {"id": "draft", "agent": "generator", "role": "generator"},
                    _verifier_node(),
                    {"id": "done", "agent": "merge"},
                ],
                "edges": [
                    {"from": "hub", "to": ["draft", "review"]},
                    {"from": ["draft", "review"], "to": "done"},
                ],
            },
            "loops": [
                {
                    "id": "gv",
                    "generator_node": "draft",
                    "evaluator_node": "review",
                    "max_iterations": 2,
                    "pass_condition": {"state_key": "review.passed", "equals": True},
                    "on_success": "done",
                }
            ],
        }
    if collaboration == "orchestrator_subagent":
        nodes, edges = _parallel_workers(
            "orchestrator",
            [("worker_a", "subagent"), ("worker_b", "subagent")],
            "aggregator",
            tasks_from_orch=True,
        )
        nodes[0] = _orch_node()
        return {
            "agents": _agents("orchestrator", "subagent", "merge"),
            "graph": {"nodes": nodes, "edges": edges},
        }
    if collaboration == "agent_teams":
        nodes, edges = _parallel_workers(
            "lead",
            [("worker_a", "team_member"), ("worker_b", "team_member")],
            "aggregator",
        )
        nodes[0]["role"] = "orchestrator"
        nodes[0]["agent"] = "orchestrator"
        return {
            "agents": _agents("orchestrator", "team_member", "merge"),
            "graph": {"nodes": nodes, "edges": edges},
        }
    if collaboration == "message_bus":
        nodes, edges = _parallel_workers(
            "publisher",
            [("listener_a", "subscriber"), ("listener_b", "subscriber")],
            "aggregator",
        )
        nodes[0]["role"] = "router"
        return {
            "agents": _agents("publisher", "subscriber", "merge"),
            "graph": {"nodes": nodes, "edges": edges},
        }
    nodes, edges = _parallel_workers(
        "hub", [("writer_a", "shared"), ("writer_b", "shared")], "aggregator"
    )
    nodes[0]["agent"] = "merge"
    return {
        "agents": _agents("merge", "shared"),
        "graph": {"nodes": nodes, "edges": edges},
    }


def _build_evaluator(collaboration: str) -> dict[str, Any]:
    tail = [
        {"id": "draft", "agent": "generator", "role": "generator"},
        _verifier_node(),
        {"id": "done", "agent": "merge"},
    ]
    eo = _eo()
    if collaboration == "generator_verifier":
        return {"agents": _agents("generator", "verifier", "merge"), "graph": {"nodes": tail}, **eo}
    if collaboration == "orchestrator_subagent":
        return {
            "agents": _agents("orchestrator", "generator", "verifier", "merge"),
            "graph": {
                "nodes": [_orch_node(), *tail],
                "edges": [{"from": "orchestrator", "to": "draft"}],
            },
            **eo,
        }
    if collaboration == "agent_teams":
        return {
            "agents": _agents("team_member", "generator", "verifier", "merge"),
            "graph": {
                "nodes": [{"id": "worker", "agent": "team_member", "role": "team_member"}, *tail],
                "edges": [{"from": "worker", "to": "draft"}],
            },
            **eo,
        }
    if collaboration == "message_bus":
        return {
            "agents": _agents("publisher", "generator", "verifier", "merge"),
            "graph": {
                "nodes": [{"id": "publish", "agent": "publisher", "role": "router"}, *tail],
                "edges": [{"from": "publish", "to": "draft"}],
            },
            **eo,
        }
    return {
        "agents": _agents("shared", "generator", "verifier", "merge"),
        "graph": {
            "nodes": [{"id": "writer", "agent": "shared"}, *tail],
            "edges": [{"from": "writer", "to": "draft"}],
        },
        **eo,
    }


def build_composite() -> dict[str, Any]:
    """One graph combining parallel orchestration + eval loop + bus + shared state."""
    return {
        "name": "starter-composite",
        "workflow": {"pattern": "composite"},
        "collaboration": {"pattern": "orchestrator_subagent"},
        "agents": _agents(
            "orchestrator", "subagent", "merge", "generator", "verifier", "publisher", "shared"
        ),
        "graph": {
            "nodes": [
                _orch_node(),
                {
                    "id": "worker_a",
                    "agent": "subagent",
                    "role": "subagent",
                    "parallelism": {"mode": "max", "limit": 2},
                    "input": {
                        "sources": [{"from": "upstream", "node": "orchestrator", "field": "tasks"}]
                    },
                },
                {"id": "worker_b", "agent": "subagent", "role": "subagent"},
                {
                    "id": "aggregator",
                    "agent": "merge",
                    "input": {
                        "sources": [
                            {"from": "upstream", "nodes": ["worker_a", "worker_b"], "merge": "list"}
                        ]
                    },
                },
                {"id": "draft", "agent": "generator", "role": "generator"},
                _verifier_node(),
                {"id": "bus", "agent": "publisher", "role": "router"},
                {"id": "shared_write", "agent": "shared"},
                {"id": "finish", "agent": "merge"},
            ],
            "edges": [
                {"from": "orchestrator", "to": ["worker_a", "worker_b"]},
                {"from": ["worker_a", "worker_b"], "to": "aggregator"},
                {"from": "aggregator", "to": "draft"},
                {"from": "bus", "to": "shared_write"},
                {"from": "shared_write", "to": "finish"},
            ],
        },
        "loops": [
            {
                "id": "refine",
                "generator_node": "draft",
                "evaluator_node": "review",
                "max_iterations": 2,
                "pass_condition": {"state_key": "review.passed", "equals": True},
                "on_success": "bus",
            }
        ],
    }


def all_matrix_cases() -> list[tuple[str, dict[str, Any]]]:
    cases = [(f"{wf}__{col}", build(wf, col)) for wf in WORKFLOWS for col in COLLABORATIONS]
    cases.append(("composite", build_composite()))
    return cases

"""LangGraph state definitions."""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict


def merge_dicts(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    merged = dict(left or {})
    merged.update(right or {})
    return merged


def last_wins(left: Any, right: Any) -> Any:
    """Reducer for fields updated by parallel branches in the same superstep."""
    return right if right is not None else left


def max_int(left: int, right: int) -> int:
    return max(left or 0, right or 0)


class AgentOrkState(TypedDict, total=False):
    """Primary graph state — metadata in-memory, payloads on disk."""

    run_id: str
    status: Annotated[str, last_wins]
    current_node: Annotated[str | None, last_wins]
    iteration: Annotated[int, max_int]
    loop_iterations: Annotated[dict[str, int], merge_dicts]
    round: Annotated[int, max_int]
    data: Annotated[dict[str, Any], merge_dicts]
    node_outputs: Annotated[dict[str, Any], merge_dicts]
    events: Annotated[list[dict[str, Any]], operator.add]
    errors: Annotated[list[str], operator.add]
    tasks: list[dict[str, Any]]
    parallel_results: Annotated[list[dict[str, Any]], operator.add]
    completed_nodes: Annotated[list[str], operator.add]
    messages: Annotated[list[dict[str, Any]], operator.add]


def create_initial_state(
    run_id: str,
    *,
    inputs: dict[str, Any] | None = None,
) -> AgentOrkState:
    return AgentOrkState(
        run_id=run_id,
        status="pending",
        current_node=None,
        iteration=0,
        loop_iterations={},
        round=0,
        data=inputs or {},
        node_outputs={},
        events=[],
        errors=[],
        tasks=[],
        parallel_results=[],
        completed_nodes=[],
        messages=[],
    )

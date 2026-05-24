"""Load and validate workflow YAML configuration."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from agentork.config.schema import WorkflowConfig


def load_yaml_dict(path: str | Path) -> dict[str, Any]:
    path = Path(path)
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError(f"Workflow config must be a mapping: {path}")
    return data


def load_workflow_config(
    path: str | Path | None = None,
    *,
    data: dict[str, Any] | None = None,
) -> WorkflowConfig:
    """Load workflow config from file path or inline dict."""
    if data is None:
        if path is None:
            raise ValueError("Either path or data must be provided")
        data = load_yaml_dict(path)
    return WorkflowConfig.model_validate(data)


def config_to_yaml(config: WorkflowConfig) -> str:
    return yaml.dump(
        config.model_dump(mode="json", by_alias=True),
        default_flow_style=False,
        allow_unicode=True,
    )

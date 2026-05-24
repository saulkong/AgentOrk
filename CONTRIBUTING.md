# Contributing to AgentOrk

Thank you for your interest in contributing!

## Development setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Running tests

```bash
pytest -v
ruff check src tests
```

## Adding a workflow or collaboration pattern

1. Create a builder in `src/agentork/patterns/workflows/` or `collaboration/`.
2. Subclass `PatternBuilder` and implement `apply(ctx, config)`.
3. Register in `src/agentork/patterns/registry.py`.

## Pull requests

- Keep changes focused and include tests for new behavior.
- Update `docs/en/` and `docs/zh/` when changing YAML schema or API.

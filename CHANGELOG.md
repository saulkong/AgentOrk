# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-05-24

### Added

- YAML-driven workflow orchestration for CLI agents on LangGraph
- Workflow patterns: sequential, parallel, evaluator-optimizer, composite
- Collaboration pattern metadata: generator-verifier, orchestrator-subagent, agent teams, message bus, shared state
- CLI: `validate`, `run`, `serve`, `dashboard`
- FastAPI HTTP API with optional API key auth
- Local monitor dashboard and run event stream
- Examples, pattern-matrix tests, and ai-pipeline integration demo
- Claude Code plugin skeleton (`claude-plugin/`)

### Notes

- Initial alpha release; APIs may change before 1.0.

[0.1.0]: https://github.com/agentork/agentork/releases/tag/v0.1.0

"""CLI agent runner tests."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

from agentork.agents.cli_runner import CLIAgentRunner
from agentork.config.schema import AgentConfig
from agentork.state.file_store import FileStateStore


def test_run_no_timeout_when_timeout_sec_is_minus_one(tmp_path: Path) -> None:
    store = FileStateStore(tmp_path, run_id="test-run")
    runner = CLIAgentRunner(store)
    cfg = AgentConfig(command=["python3", "-c", "print('{}')"], timeout_sec=-1)

    with patch("agentork.agents.cli_runner.subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0, stdout="{}", stderr="")
        runner.run("agent", cfg, {"ok": True}, node_id="n1")
        assert mock_run.call_args.kwargs["timeout"] is None

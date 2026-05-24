"""Execute external agents via CLI subprocess."""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path
from typing import Any

from agentork.config.schema import AgentConfig
from agentork.state.file_store import FileStateStore


class CLIAgentRunner:
    """Invokes configured CLI commands; does not implement agent logic."""

    def __init__(self, store: FileStateStore) -> None:
        self.store = store

    def _render_command(
        self,
        command: list[str],
        *,
        input_file: Path | None,
        input_data: dict[str, Any],
        ctx: dict[str, str],
    ) -> list[str]:
        rendered = []
        input_json = json.dumps(input_data, ensure_ascii=False)
        for part in command:
            s = part
            s = s.replace("{input_file}", str(input_file) if input_file else "")
            s = s.replace("{input_json}", input_json)
            s = s.replace("{run_dir}", ctx.get("run_dir", ""))
            s = s.replace("{run_id}", ctx.get("run_id", ""))
            s = s.replace("{node_id}", ctx.get("node_id", ""))
            s = s.replace("{task_id}", ctx.get("task_id", ""))
            rendered.append(s)
        return rendered

    def _parse_output(self, stdout: str, stderr: str) -> Any:
        stdout = stdout.strip()
        if not stdout:
            return {"stderr": stderr, "success": True}
        try:
            return json.loads(stdout)
        except json.JSONDecodeError:
            return {"stdout": stdout, "stderr": stderr}

    def run(
        self,
        agent_id: str,
        agent_config: AgentConfig,
        input_data: dict[str, Any],
        *,
        node_id: str,
        task_id: str | None = None,
    ) -> dict[str, Any]:
        ctx = self.store.context_vars(node_id, task_id)
        input_path = self.store.write_node_input(
            f"{node_id}{'_' + task_id if task_id else ''}",
            input_data,
        )
        cmd = self._render_command(
            agent_config.command,
            input_file=input_path,
            input_data=input_data,
            ctx=ctx,
        )
        env = {**os.environ, **agent_config.env}
        env["AGENTORK_RUN_ID"] = ctx["run_id"]
        env["AGENTORK_RUN_DIR"] = ctx["run_dir"]
        env["AGENTORK_NODE_ID"] = node_id
        env["AGENTORK_INPUT_FILE"] = str(input_path)
        if task_id:
            env["AGENTORK_TASK_ID"] = task_id
            env["AGENTORK_INSTANCE_ID"] = f"{node_id}:{task_id}"
        else:
            env["AGENTORK_INSTANCE_ID"] = node_id

        cwd = Path(agent_config.cwd)
        if not cwd.is_absolute():
            cwd = Path.cwd() / cwd

        attempt = 0
        max_attempts = agent_config.retries + 1
        last_error: Exception | None = None

        cmd_summary = " ".join(cmd[:3]) + ("..." if len(cmd) > 3 else "")
        while attempt < max_attempts:
            attempt += 1
            self.store.append_log(
                node_id,
                f"Executing {agent_id} (attempt {attempt}): {' '.join(cmd)}",
            )
            inst = env.get("AGENTORK_INSTANCE_ID")
            self.store.events.emit(
                "cli_invoke",
                node_id=node_id,
                agent_id=agent_id,
                task_id=task_id,
                instance_id=inst,
                tool_name="Bash",
                status="pending",
                summary=cmd_summary,
                detail={"command": cmd, "attempt": attempt},
            )
            t0 = time.time()
            timeout: float | None = (
                None if agent_config.timeout_sec == -1 else agent_config.timeout_sec
            )
            try:
                proc = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    cwd=str(cwd),
                    env=env,
                    check=False,
                )
                self.store.append_log(
                    node_id,
                    f"Exit code {proc.returncode}, stdout len={len(proc.stdout)}",
                )
                if proc.returncode != 0:
                    raise RuntimeError(
                        f"Agent '{agent_id}' exited with {proc.returncode}: {proc.stderr}"
                    )
                result = self._parse_output(proc.stdout, proc.stderr)
                if isinstance(result, dict):
                    result.setdefault("agent_id", agent_id)
                    result.setdefault("node_id", node_id)
                self.store.events.emit(
                    "cli_complete",
                    node_id=node_id,
                    agent_id=agent_id,
                    task_id=task_id,
                    instance_id=inst,
                    tool_name="Bash",
                    status="ok",
                    duration_ms=int((time.time() - t0) * 1000),
                    summary="exit 0",
                )
                return result if isinstance(result, dict) else {"result": result}
            except (subprocess.TimeoutExpired, RuntimeError) as e:
                last_error = e
                self.store.append_log(node_id, f"Error: {e}")
                if attempt < max_attempts:
                    time.sleep(1)
                else:
                    raise
        if last_error:
            raise last_error
        raise RuntimeError(f"Agent '{agent_id}' failed after retries")

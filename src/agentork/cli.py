"""AgentOrk command-line interface."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer
import uvicorn

from agentork.config.loader import load_workflow_config
from agentork.engine.executor import WorkflowExecutor
from agentork.monitor.server import DEFAULT_PORT

app = typer.Typer(
    name="agentork",
    help="AgentOrk — orchestrate CLI-based agents with LangGraph",
    no_args_is_help=True,
)


@app.command("validate")
def validate(
    config: Path = typer.Option(..., "-c", "--config", help="Workflow YAML path"),
) -> None:
    """Validate workflow YAML against schema."""
    try:
        cfg = load_workflow_config(config)
        typer.echo(f"Valid: {cfg.name} (v{cfg.version})")
        typer.echo(f"  workflow: {cfg.workflow.pattern.value}")
        typer.echo(f"  collaboration: {cfg.collaboration.pattern.value}")
        typer.echo(f"  nodes: {len(cfg.graph.nodes)}")
        typer.echo(f"  agents: {len(cfg.agents)}")
    except Exception as e:
        typer.echo(f"Invalid: {e}", err=True)
        raise typer.Exit(1) from e


@app.command("dashboard")
def dashboard(
    host: str = typer.Option("127.0.0.1", "--host"),
    port: int = typer.Option(DEFAULT_PORT, "--port", help=f"Monitor port (default {DEFAULT_PORT})"),
    run_id: Optional[str] = typer.Option(None, "--run-id", help="Open specific run"),
    open_browser: bool = typer.Option(True, "--open/--no-open"),
    runs_root: Path = typer.Option(
        Path(".agentork/runs"), "--runs-root", help="Runs directory to watch"
    ),
) -> None:
    """Start local workflow monitor (timeline + context visualization)."""
    from agentork.monitor.server import start_monitor_server

    start_monitor_server(
        host=host,
        port=port,
        open_browser=open_browser,
        run_id=run_id,
        runs_root=runs_root,
    )


@app.command("run")
def run(
    config: Path = typer.Option(..., "-c", "--config", help="Workflow YAML path"),
    run_id: Optional[str] = typer.Option(None, "--run-id", help="Custom run ID"),
    inputs: Optional[str] = typer.Option(
        None, "--inputs", help="JSON string of initial inputs"
    ),
    output: Optional[Path] = typer.Option(
        None, "-o", "--output", help="Write final state JSON to file"
    ),
    dashboard_url: bool = typer.Option(
        False,
        "--dashboard/--no-dashboard",
        help="Print monitor URL after start",
    ),
) -> None:
    """Execute a workflow."""
    input_data = json.loads(inputs) if inputs else {}
    executor = WorkflowExecutor.from_path(config, run_id=run_id, inputs=input_data)
    typer.echo(f"Run ID: {executor.run_id}")
    typer.echo(f"Run dir: {executor.store.base_dir}")
    monitor = f"http://127.0.0.1:{DEFAULT_PORT}/monitor/?run_id={executor.run_id}"
    if dashboard_url:
        typer.echo(f"Monitor: {monitor}")
    try:
        result = executor.run(inputs=input_data)
        typer.echo(f"Status: {result.get('status', 'completed')}")
        if output:
            output.write_text(json.dumps(dict(result), indent=2, default=str), encoding="utf-8")
            typer.echo(f"Wrote: {output}")
        else:
            typer.echo(json.dumps(dict(result), indent=2, default=str))
    except Exception as e:
        typer.echo(f"Failed: {e}", err=True)
        raise typer.Exit(1) from e


@app.command("serve")
def serve(
    host: str = typer.Option("0.0.0.0", "--host"),
    port: int = typer.Option(8080, "--port"),
    reload: bool = typer.Option(False, "--reload"),
) -> None:
    """Start the AgentOrk HTTP API server (includes /monitor dashboard)."""
    typer.echo(f"Starting AgentOrk API on {host}:{port}")
    typer.echo(f"Monitor UI: http://127.0.0.1:{port}/monitor/")
    uvicorn.run(
        "agentork.api.app:create_app",
        factory=True,
        host=host,
        port=port,
        reload=reload,
    )


def main() -> None:
    app()


if __name__ == "__main__":
    main()

"""Local monitoring HTTP server and FastAPI routes."""

from __future__ import annotations

import asyncio
import os
import webbrowser
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, StreamingResponse

from agentork.monitor.snapshot import build_run_state, list_runs

STATIC_DIR = Path(__file__).parent / "static"
DEFAULT_PORT = int(os.environ.get("AGENTORK_MONITOR_PORT", "7979"))
RUNS_ROOT = Path(os.environ.get("AGENTORK_RUNS_ROOT", ".agentork/runs"))


def _resolve_run_dir(run_id: str) -> Path:
    direct = RUNS_ROOT / run_id
    if direct.exists():
        return direct
    matches = list(RUNS_ROOT.glob(f"*{run_id}*"))
    if matches:
        return matches[0]
    raise HTTPException(404, f"Run not found: {run_id}")


def create_monitor_router(
    *,
    runs_root: Path | None = None,
) -> APIRouter:
    global RUNS_ROOT
    if runs_root is not None:
        RUNS_ROOT = Path(runs_root)

    router = APIRouter(tags=["monitor"])

    @router.get("/monitor", response_class=HTMLResponse)
    @router.get("/monitor/", response_class=HTMLResponse)
    async def monitor_index(request: Request):
        run_id = request.query_params.get("run_id", "")
        html = (STATIC_DIR / "dashboard.html").read_text(encoding="utf-8")
        return html.replace("{{DEFAULT_RUN_ID}}", run_id)

    @router.get("/monitor/dashboard.html", response_class=HTMLResponse)
    async def monitor_dashboard(request: Request):
        return await monitor_index(request)

    @router.get("/api/monitor/runs")
    async def api_list_runs():
        return {"runs": list_runs(RUNS_ROOT)}

    @router.get("/api/monitor/runs/{run_id}/state")
    async def api_run_state(run_id: str):
        return build_run_state(_resolve_run_dir(run_id))

    @router.get("/api/monitor/runs/{run_id}/nodes/{node_id}")
    async def api_node_detail(run_id: str, node_id: str):
        state = build_run_state(_resolve_run_dir(run_id))
        wf = state.get("workflow") or {}
        for node in wf.get("nodes", []):
            if node["id"] == node_id:
                run_dir = Path(state["run_dir"])
                return {
                    "node": node,
                    "input": _read_json(run_dir / "nodes" / node_id / "input.json"),
                    "output": _read_json(run_dir / "nodes" / node_id / "output.json"),
                    "log": _read_text(run_dir / "logs" / f"{node_id}.log"),
                    "events": [
                        e
                        for e in state.get("events", [])
                        if e.get("node_id") == node_id
                    ],
                }
        raise HTTPException(404, f"Node not found: {node_id}")

    @router.get("/api/monitor/stream")
    async def api_stream(run_id: str):
        run_dir = _resolve_run_dir(run_id)

        async def event_gen():
            last_version = -1
            while True:
                state = build_run_state(run_dir)
                ver = state.get("version", 0)
                if ver != last_version:
                    last_version = ver
                    yield f"data: {{\"version\": {ver}}}\n\n"
                await asyncio.sleep(0.5)

        return StreamingResponse(event_gen(), media_type="text/event-stream")

    return router


def _read_json(path: Path):
    import json

    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def _read_text(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def start_monitor_server(
    host: str = "127.0.0.1",
    port: int | None = None,
    *,
    open_browser: bool = True,
    run_id: str | None = None,
    runs_root: Path | None = None,
) -> None:
    import uvicorn
    from fastapi import FastAPI

    from agentork import __version__

    p = port or DEFAULT_PORT
    app = FastAPI(title="AgentOrk Monitor", version=__version__)
    app.include_router(create_monitor_router(runs_root=runs_root))

    url = f"http://{host}:{p}/monitor/"
    if run_id:
        url += f"?run_id={run_id}"
    if open_browser and os.environ.get("AGENTORK_MONITOR_NO_BROWSER", "") != "1":
        webbrowser.open(url)
    print(f"AgentOrk monitor: {url}")
    uvicorn.run(app, host=host, port=p)

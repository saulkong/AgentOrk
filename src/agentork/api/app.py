"""FastAPI application factory."""

from fastapi import FastAPI

from agentork import __version__
from agentork.api.routes import router
from agentork.monitor.server import create_monitor_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="AgentOrk",
        description="Orchestration API for CLI-based agent workflows",
        version=__version__,
    )

    @app.get("/health")
    async def health():
        return {"status": "ok", "version": __version__}

    app.include_router(router)
    app.include_router(create_monitor_router())
    return app

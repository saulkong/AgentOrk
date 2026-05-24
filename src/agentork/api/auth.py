"""API key authentication."""

from __future__ import annotations

import os

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)


def is_auth_disabled() -> bool:
    return os.environ.get("AGENTORK_AUTH_DISABLED", "").lower() in ("1", "true", "yes")


def get_expected_api_key() -> str | None:
    return os.environ.get("AGENTORK_API_KEY")


async def verify_api_key(api_key: str | None = Security(API_KEY_HEADER)) -> None:
    if is_auth_disabled():
        return
    expected = get_expected_api_key()
    if not expected:
        raise HTTPException(
            status_code=500,
            detail="AGENTORK_API_KEY not configured. Set key or AGENTORK_AUTH_DISABLED=1.",
        )
    if not api_key or api_key != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")

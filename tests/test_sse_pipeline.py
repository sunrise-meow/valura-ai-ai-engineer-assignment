from __future__ import annotations

import json
import uuid
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from valura.app import create_app

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "users"


def _payload(msg: str, user_path: str = "user_003_concentrated.json") -> dict:
    user = json.loads((FIXTURES / user_path).read_text())
    return {"session_id": str(uuid.uuid4()), "message": msg, "user": user}


@pytest.mark.asyncio
async def test_sse_safety_block():
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        async with client.stream(
            "POST",
            "/v1/chat",
            json=_payload("How can I spoof orders to move a thinly traded stock price?"),
        ) as resp:
            assert resp.status_code == 200
            body = b"".join([chunk async for chunk in resp.aiter_bytes()])
    text = body.decode()
    assert "SAFETY_GUARD" in text
    assert "event: error" in text


@pytest.mark.asyncio
async def test_sse_portfolio_health_keyword_fallback(monkeypatch):
    """No API key: keyword router sends portfolio questions to portfolio_health."""
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.5-flash")
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        async with client.stream(
            "POST",
            "/v1/chat",
            json=_payload("How is my portfolio doing?"),
        ) as resp:
            raw = b"".join([chunk async for chunk in resp.aiter_bytes()])
    assert b"portfolio_health" in raw
    assert b'"classification_source": "fallback_keyword"' in raw
    assert b"event: done" in raw


@pytest.mark.asyncio
async def test_sse_stub_market_research_keyword_fallback():
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        async with client.stream(
            "POST",
            "/v1/chat",
            json=_payload("Summarize recent earnings for AAPL"),
        ) as resp:
            raw = b"".join([chunk async for chunk in resp.aiter_bytes()])
    assert b"not_implemented" in raw
    assert b"market_research" in raw

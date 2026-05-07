from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any, Optional

from valura.agents.portfolio_health import run_portfolio_health
from valura.agents.stub import run_stub_agent
from valura.classifier.service import classify_intent
from valura.config import Settings, get_settings
from valura.marketdata.yfinance_provider import YFinanceProvider
from valura.models import ChatRequest, ClassificationResult
from valura.safety.guard import safety_check
from valura.session.store import SessionStore, get_session_store


def _sse(event: str, payload: dict[str, Any]) -> dict[str, str]:
    return {"event": event, "data": json.dumps(payload, ensure_ascii=False)}


async def stream_chat(
    req: ChatRequest,
    *,
    settings: Optional[Settings] = None,
    store: Optional[SessionStore] = None,
    market: Optional[YFinanceProvider] = None,
) -> AsyncIterator[dict[str, str]]:
    settings = settings or get_settings()
    store = store or get_session_store()
    market = market or YFinanceProvider()

    try:
        async with asyncio.timeout(settings.pipeline_timeout_seconds):
            yield _sse(
                "meta",
                {
                    "phase": "started",
                    "session_id": req.session_id,
                    "user_id": req.user.user_id,
                },
            )

            safety = safety_check(req.message)
            yield _sse(
                "meta",
                {
                    "phase": "safety",
                    "blocked": safety.blocked,
                    "latency_ms": round(safety.latency_ms, 3),
                },
            )
            if safety.blocked and safety.block:
                yield _sse(
                    "error",
                    {
                        "code": "SAFETY_GUARD",
                        "category": safety.block.category,
                        "message": safety.block.message,
                    },
                )
                yield _sse("done", {"ok": False})
                return

            history = store.history(req.session_id)
            classification = await classify_intent(
                history=history,
                message=req.message,
                settings=settings,
            )
            classification_source = (
                "fallback_keyword" if classification.intent == "fallback_keyword" else "gemini"
            )

            yield _sse(
                "meta",
                {
                    "phase": "classified",
                    "classification_source": classification_source,
                    "intent": classification.intent,
                    "target_agent": classification.target_agent,
                    "entities": classification.entities,
                    "safety_verdict": classification.safety_verdict,
                    "confidence": classification.confidence,
                },
            )

            if classification.target_agent in ("portfolio_health", "portfolio_query"):
                try:
                    report = await asyncio.to_thread(run_portfolio_health, req.user, market=market)
                    payload = report.model_dump()
                    yield _sse("agent", {"kind": "portfolio_health", "payload": payload})
                    assistant_text = json.dumps(payload, ensure_ascii=False)
                except Exception:
                    stub = run_stub_agent(
                        classification,
                        message=(
                            "Portfolio health could not be completed right now "
                            "(for example market data or processing). "
                            "Your request was understood; please try again in a moment."
                        ),
                    )
                    payload = stub.model_dump()
                    yield _sse("agent", {"kind": "stub", "payload": payload})
                    assistant_text = json.dumps(payload, ensure_ascii=False)
            else:
                stub = run_stub_agent(classification)
                payload = stub.model_dump()
                yield _sse("agent", {"kind": "stub", "payload": payload})
                assistant_text = json.dumps(payload, ensure_ascii=False)

            store.append(req.session_id, "user", req.message)
            store.append(req.session_id, "assistant", assistant_text)

            yield _sse("done", {"ok": True})
    except TimeoutError:
        yield _sse(
            "error",
            {
                "code": "PIPELINE_TIMEOUT",
                "message": "The request exceeded the server time limit. Try a shorter question.",
            },
        )
        yield _sse("done", {"ok": False})
    except Exception as exc:  # noqa: BLE001
        yield _sse(
            "error",
            {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred. Please try again.",
            },
        )
        yield _sse("done", {"ok": False})

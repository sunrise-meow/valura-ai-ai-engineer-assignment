"""Regression tests for classifier / routing failure handling."""

from __future__ import annotations

import pytest

from valura.classifier.service import classify_intent
from valura.config import Settings
from valura.models import ClassificationResult


@pytest.mark.asyncio
async def test_unknown_target_agent_routes_to_customer_support():
    class BadAgentNameClient:
        async def classify(self, *, settings, history, message):  # noqa: ANN001
            return ClassificationResult(
                intent="bad",
                target_agent="totally_unknown_agent_xyz",
                entities={"tickers": ["BAD"]},
                confidence=0.99,
            )

    out = await classify_intent(
        history=[],
        message="hello",
        settings=Settings(gemini_api_key="x", gemini_model="gemini-2.5-flash", _env_file=None),
        client=BadAgentNameClient(),
    )
    assert out.target_agent == "customer_support"
    assert out.intent == "fallback_unknown_agent"

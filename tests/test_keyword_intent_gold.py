"""Keyword fallback vs ``intent_classification.json`` (CI, no Gemini).

The assignment requires gold tests against ``fixtures/test_queries/``. When
``GEMINI_API_KEY`` is empty, ``GeminiClassifierClient`` uses
``keyword_fallback`` only — these tests assert that path meets the public
routing and entity thresholds without mocking the client.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.entity_matcher import entities_subset

from valura.classifier.gemini_client import GeminiClassifierClient
from valura.classifier.service import classify_intent
from valura.config import Settings

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
_INTENT_QUERIES = json.loads((FIXTURES / "test_queries" / "intent_classification.json").read_text())[
    "queries"
]


@pytest.fixture
def no_key_settings() -> Settings:
    return Settings(gemini_api_key="")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "case",
    _INTENT_QUERIES,
    ids=[f"kw_{i:03d}" for i in range(len(_INTENT_QUERIES))],
)
async def test_keyword_fallback_routing_matches_gold(case: dict, no_key_settings: Settings) -> None:
    out = await classify_intent(
        history=[],
        message=case["query"],
        settings=no_key_settings,
        client=GeminiClassifierClient(),
    )
    assert out.target_agent == case["expected_agent"], (
        f"query={case['query']!r} got {out.target_agent!r} expected {case['expected_agent']!r}"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "case",
    _INTENT_QUERIES,
    ids=[f"kw_ent_{i:03d}" for i in range(len(_INTENT_QUERIES))],
)
async def test_keyword_fallback_entities_superset_gold(case: dict, no_key_settings: Settings) -> None:
    expected = case.get("expected_entities") or {}
    out = await classify_intent(
        history=[],
        message=case["query"],
        settings=no_key_settings,
        client=GeminiClassifierClient(),
    )
    assert entities_subset(out.entities, expected), (
        f"query={case['query']!r} entities={out.entities!r} expected_subset={expected!r}"
    )

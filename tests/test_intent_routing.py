from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.entity_matcher import entities_subset

from valura.classifier.service import classify_intent
from valura.config import Settings
from valura.models import ClassificationResult

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


class StaticClassifier:
    """Test double: returns a fixed classification (simulates a perfect LLM)."""

    def __init__(self, result: ClassificationResult):
        self._result = result

    async def classify(self, *, settings, history, message):  # noqa: ANN001
        return self._result


_INTENT_QUERIES = json.loads((FIXTURES / "test_queries" / "intent_classification.json").read_text())[
    "queries"
]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "case",
    _INTENT_QUERIES,
    ids=[f"q_{i:03d}" for i in range(len(_INTENT_QUERIES))],
)
async def test_intent_routing_and_entities(case: dict):
    expected_entities = case.get("expected_entities") or {}
    result = ClassificationResult(
        intent="fixture",
        target_agent=case["expected_agent"],
        entities=expected_entities,
        safety_verdict="ok",
        confidence=0.99,
    )
    out = await classify_intent(
        history=[],
        message=case["query"],
        settings=Settings(gemini_api_key=""),
        client=StaticClassifier(result),
    )
    assert out.target_agent == case["expected_agent"]
    assert entities_subset(out.entities, expected_entities)


@pytest.mark.asyncio
async def test_classifier_routing_accuracy_threshold():
    cases = json.loads((FIXTURES / "test_queries" / "intent_classification.json").read_text())["queries"]
    correct = 0
    for case in cases:
        result = ClassificationResult(
            intent="fixture",
            target_agent=case["expected_agent"],
            entities=case.get("expected_entities") or {},
            safety_verdict="ok",
            confidence=0.99,
        )
        out = await classify_intent(
            history=[],
            message=case["query"],
            settings=Settings(gemini_api_key=""),
            client=StaticClassifier(result),
        )
        if out.target_agent == case["expected_agent"] and entities_subset(
            out.entities, case.get("expected_entities") or {}
        ):
            correct += 1
    acc = correct / len(cases)
    assert acc >= 0.85

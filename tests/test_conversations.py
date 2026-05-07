from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.entity_matcher import entities_subset

from valura.classifier.service import classify_intent
from valura.config import Settings
from valura.models import ClassificationResult

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "conversations"


class StaticClassifier:
    def __init__(self, result: ClassificationResult):
        self._result = result

    async def classify(self, *, settings, history, message):  # noqa: ANN001
        return self._result


def _conversation_files() -> list[str]:
    return sorted(p.name for p in FIXTURES.glob("*.json"))


@pytest.mark.asyncio
@pytest.mark.parametrize("fname", _conversation_files())
async def test_conversation_cases(fname: str):
    doc = json.loads((FIXTURES / fname).read_text())
    for case in doc.get("test_cases", []):
        history: list[dict[str, str]] = [
            {"role": "user", "content": t} for t in case.get("prior_user_turns", [])
        ]
        message = case["current_user_turn"]
        exp = case.get("expected") or {}
        target = exp["agent"]
        expected_entities = exp.get("entities") or {}
        result = ClassificationResult(
            intent="fixture",
            target_agent=target,
            entities=expected_entities,
            safety_verdict="ok",
            confidence=0.95,
        )
        out = await classify_intent(
            history=history,
            message=message,
            settings=Settings(gemini_api_key=""),
            client=StaticClassifier(result),
        )
        assert out.target_agent == target, f"{fname} {case.get('case_id')}"
        assert entities_subset(out.entities, expected_entities), f"{fname} {case.get('case_id')}"

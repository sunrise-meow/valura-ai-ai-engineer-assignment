from __future__ import annotations

import asyncio
import itertools
import json
import logging
import re
import time
from typing import Protocol

from google import genai
from google.genai import types

from valura.classifier.keywords import keyword_fallback
from valura.classifier.prompts import CLASSIFIER_SYSTEM
from valura.config import Settings
from valura.models import ClassificationResult

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
_CALL_COUNTER = itertools.count(1)


class ClassifierClient(Protocol):
    async def classify(
        self,
        *,
        settings: Settings,
        history: list[dict[str, str]],
        message: str,
    ) -> ClassificationResult: ...


def _parse_payload(raw: str) -> ClassificationResult:
    text = raw.strip()
    fence = re.match(r"^```(?:json)?\s*([\s\S]*?)\s*```$", text)
    if fence:
        text = fence.group(1).strip()
    data = json.loads(text)
    return ClassificationResult.model_validate(
        {
            "intent": data.get("intent", "unknown"),
            "target_agent": data["target_agent"],
            "entities": data.get("entities") or {},
            "safety_verdict": data.get("safety_verdict", "ok"),
            "confidence": float(data.get("confidence", 0.0)),
            "rationale": data.get("rationale"),
        }
    )


def _conversation_block(history: list[dict[str, str]], message: str) -> str:
    parts: list[str] = []
    for turn in history:
        role = turn.get("role")
        content = turn.get("content")
        if role == "user" and content:
            parts.append(f"User: {content}\n")
        elif role == "assistant" and content:
            parts.append(f"Assistant: {content}\n")
    parts.append(f"User: {message}\n")
    parts.append("Respond with a single JSON object only, matching the schema you were given.")
    return "".join(parts)


class GeminiClassifierClient:
    """Single-call JSON classification via Google Gemini (JSON mode, google-genai SDK)."""

    async def classify(
        self,
        *,
        settings: Settings,
        history: list[dict[str, str]],
        message: str,
    ) -> ClassificationResult:
        if not settings.gemini_api_key.strip():
            logger.info("gemini classify skipped (no api key): using keyword fallback")
            return keyword_fallback(message)

        call_id = next(_CALL_COUNTER)
        start = time.perf_counter()
        api_key = settings.gemini_api_key.strip()
        prompt = _conversation_block(history, message)
        logger.info(
            "gemini classify start call_id=%s model=%s history_turns=%s message_chars=%s",
            call_id,
            settings.gemini_model,
            len(history),
            len(message),
        )

        def _call() -> str:
            client = genai.Client(
                api_key=api_key,
                http_options=types.HttpOptions(
                    retry_options=types.HttpRetryOptions(attempts=settings.gemini_retry_attempts)
                ),
            )
            response = client.models.generate_content(
                model=settings.gemini_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=CLASSIFIER_SYSTEM,
                    temperature=0.2,
                    max_output_tokens=settings.classifier_max_tokens,
                    response_mime_type="application/json",
                ),
            )
            try:
                return response.text or "{}"
            except ValueError:
                return "{}"

        try:
            content = await asyncio.to_thread(_call)
            parsed = _parse_payload(content)
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.info("gemini classify success call_id=%s elapsed_ms=%.1f", call_id, elapsed_ms)
            return parsed
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.warning(
                "gemini classify fallback call_id=%s elapsed_ms=%.1f error=%s",
                call_id,
                elapsed_ms,
                exc.__class__.__name__,
            )
            return keyword_fallback(message)

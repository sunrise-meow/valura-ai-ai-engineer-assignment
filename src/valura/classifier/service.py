from __future__ import annotations

from typing import Optional

from valura.classifier.keywords import keyword_fallback
from valura.classifier.gemini_client import ClassifierClient, GeminiClassifierClient
from valura.config import Settings, get_settings
from valura.models import ClassificationResult


_default_client = GeminiClassifierClient()


async def classify_intent(
    *,
    history: list[dict[str, str]],
    message: str,
    settings: Optional[Settings] = None,
    client: Optional[ClassifierClient] = None,
) -> ClassificationResult:
    settings = settings or get_settings()
    client = client or _default_client
    try:
        result = await client.classify(settings=settings, history=history, message=message)
        # Hard validation: unknown agent falls back
        allowed = {
            "portfolio_health",
            "portfolio_query",
            "market_research",
            "investment_strategy",
            "financial_planning",
            "financial_calculator",
            "risk_assessment",
            "product_recommendation",
            "predictive_analysis",
            "customer_support",
            "general_query",
        }
        if result.target_agent not in allowed:
            # Hallucinated / legacy agent string: safe handoff (not a second LLM call)
            return ClassificationResult(
                intent="fallback_unknown_agent",
                target_agent="customer_support",
                entities={},
                safety_verdict="caution",
                confidence=0.25,
                rationale=(
                    f"Classifier returned disallowed agent {result.target_agent!r}; "
                    "routed to customer_support."
                ),
            )
        return result
    except Exception:
        return keyword_fallback(message)

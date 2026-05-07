from __future__ import annotations

from typing import Optional

from valura.models import ClassificationResult, StubAgentPayload


def run_stub_agent(
    classification: ClassificationResult,
    *,
    message: Optional[str] = None,
) -> StubAgentPayload:
    default = (
        f"The {classification.target_agent} specialist is not implemented in this build. "
        "Your query was classified and routed correctly; extend `src/valura/agents/` to add it."
    )
    return StubAgentPayload(
        intent=classification.intent,
        target_agent=classification.target_agent,
        entities=classification.entities,
        message=message or default,
    )

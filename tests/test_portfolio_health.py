from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from valura.agents.portfolio_health import run_portfolio_health
from valura.marketdata.yfinance_provider import YFinanceProvider
from valura.models import UserContext

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "users"


class FlatMarket(YFinanceProvider):
    """Deterministic returns for tests (no network)."""

    def total_return_pct(self, symbol: str) -> Optional[float]:  # noqa: ARG002
        return 12.0


def test_user_004_empty_no_crash_and_build_message():
    raw = json.loads((FIXTURES / "user_004_empty.json").read_text())
    user = UserContext.model_validate(raw)
    report = run_portfolio_health(user, market=FlatMarket())
    assert report.concentration_risk.flag == "low"
    joined = " ".join(o.text.lower() for o in report.observations)
    assert "do not have positions" in joined or "starting point" in joined
    assert report.disclaimer


def test_concentrated_flag_high():
    raw = json.loads((FIXTURES / "user_003_concentrated.json").read_text())
    user = UserContext.model_validate(raw)
    report = run_portfolio_health(user, market=FlatMarket())
    assert report.concentration_risk.flag == "high"
    assert any("concentrated" in o.text.lower() for o in report.observations)

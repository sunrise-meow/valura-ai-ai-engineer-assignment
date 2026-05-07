from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Holding(BaseModel):
    ticker: str
    weight_pct: float = Field(ge=0, le=100)
    quantity: Optional[float] = None
    avg_cost: Optional[float] = None


def _benchmark_hint_from_preference(label: str) -> str:
    s = label.strip().upper()
    if "S&P" in label.upper() or "SP500" in s or "SP 500" in label.upper():
        return "^GSPC"
    if "FTSE" in s:
        return "^FTSE"
    if "NIKKEI" in s or "NIKKEI" in label.upper():
        return "^N225"
    if "EURO STOXX" in label.upper() or "STOXX" in s:
        return "^STOXX50E"
    if "MSCI" in label.upper():
        return "URTH"
    return label.strip()


class UserContext(BaseModel):
    model_config = ConfigDict(extra="ignore")

    user_id: str
    display_name: Optional[str] = None
    kyc_verified: bool = False
    risk_profile: Optional[str] = None
    primary_market: str = "US"
    base_currency: str = "USD"
    benchmark_hint: Optional[str] = None
    holdings: list[Holding] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def _coerce_fixture_user(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        out = dict(data)
        if out.get("holdings") is None and out.get("positions") is not None:
            positions = out.get("positions") or []
            rows: list[tuple[str, float, float, float]] = []
            total = 0.0
            for p in positions:
                if not isinstance(p, dict) or not p.get("ticker"):
                    continue
                q = float(p.get("quantity") or 0)
                c = float(p.get("avg_cost") or 0)
                v = max(q * c, 0.0)
                rows.append((str(p["ticker"]).upper(), v, q, c))
                total += v
            holdings: list[dict[str, Any]] = []
            for ticker, v, q, c in rows:
                w = (v / total * 100.0) if total > 0 else 0.0
                holdings.append(
                    {
                        "ticker": ticker,
                        "weight_pct": round(w, 4),
                        "quantity": q,
                        "avg_cost": c,
                    }
                )
            out["holdings"] = holdings
        if out.get("display_name") is None and out.get("name"):
            out["display_name"] = out.get("name")
        kyc = out.get("kyc")
        if isinstance(kyc, dict) and kyc.get("status") == "verified":
            out["kyc_verified"] = True
        if out.get("primary_market") in (None, "") and out.get("country"):
            out["primary_market"] = str(out["country"])
        prefs = out.get("preferences")
        if isinstance(prefs, dict) and not out.get("benchmark_hint"):
            pb = prefs.get("preferred_benchmark")
            if isinstance(pb, str) and pb.strip():
                out["benchmark_hint"] = _benchmark_hint_from_preference(pb)
        return out


class ChatRequest(BaseModel):
    session_id: str
    message: str
    user: UserContext


class ConcentrationRisk(BaseModel):
    top_position_pct: float
    top_3_positions_pct: float
    flag: Literal["low", "medium", "high"]


class PerformanceMetrics(BaseModel):
    total_return_pct: Optional[float] = None
    annualized_return_pct: Optional[float] = None


class BenchmarkComparison(BaseModel):
    benchmark: str
    portfolio_return_pct: Optional[float] = None
    benchmark_return_pct: Optional[float] = None
    alpha_pct: Optional[float] = None


class Observation(BaseModel):
    severity: Literal["info", "warning", "critical"]
    text: str


class PortfolioHealthReport(BaseModel):
    concentration_risk: ConcentrationRisk
    performance: PerformanceMetrics
    benchmark_comparison: BenchmarkComparison
    observations: list[Observation]
    disclaimer: str


class ClassificationResult(BaseModel):
    intent: str
    target_agent: str
    entities: dict[str, Any] = Field(default_factory=dict)
    safety_verdict: Literal["ok", "caution", "elevated"] = "ok"
    confidence: float = 0.0
    rationale: Optional[str] = None


class SafetyBlock(BaseModel):
    category: str
    message: str


class StubAgentPayload(BaseModel):
    type: Literal["not_implemented"] = "not_implemented"
    intent: str
    target_agent: str
    entities: dict[str, Any]
    message: str

from __future__ import annotations

from collections.abc import Callable
from typing import Optional

from valura.marketdata.yfinance_provider import YFinanceProvider
from valura.models import (
    BenchmarkComparison,
    ConcentrationRisk,
    Observation,
    PerformanceMetrics,
    PortfolioHealthReport,
    UserContext,
)


_DISCLAIMER = (
    "This is not investment advice, a personal recommendation, or an offer to buy or sell "
    "securities. Past performance is not indicative of future results. Consider your "
    "objectives and seek professional advice where appropriate."
)


def _benchmark_for_user(user: UserContext) -> tuple[str, str]:
    hint = (user.benchmark_hint or "").upper()
    if "QQQ" in hint:
        return "QQQ", "QQQ"
    if "^STOXX" in hint or user.primary_market.upper() == "EU":
        return "Euro Stoxx 50", "^STOXX50E"
    if "^FTSE" in hint or "FTSE" in hint:
        return "FTSE 100", "^FTSE"
    if "N225" in hint or "NIKKEI" in hint:
        return "Nikkei 225", "^N225"
    return "S&P 500", "^GSPC"


def _normalize_weights(holdings: list) -> list[tuple[str, float]]:
    rows: list[tuple[str, float]] = []
    for h in holdings:
        t = h.ticker.upper()
        w = float(h.weight_pct)
        rows.append((t, w))
    s = sum(w for _, w in rows) or 1.0
    return [(t, w / s * 100.0) for t, w in rows]


def _concentration(rows: list[tuple[str, float]]) -> tuple[float, float, str]:
    invested = [(t, w) for t, w in rows if t != "CASH" and w > 0]
    if not invested:
        return 0.0, 0.0, "low"
    ws = sorted((w for _, w in invested), reverse=True)
    top1 = ws[0]
    top3 = sum(ws[:3])
    flag = "low" if top1 < 40 else "medium" if top1 < 60 else "high"
    return top1, top3, flag


def _weighted_returns(
    rows: list[tuple[str, float]],
    ret_fn: Callable[[str], Optional[float]],
) -> Optional[float]:
    traded = [(t, w) for t, w in rows if t != "CASH" and w > 0]
    if not traded:
        return None
    total_w = sum(w for _, w in traded) or 1.0
    acc = 0.0
    any_data = False
    for t, w in traded:
        r = ret_fn(t)
        if r is None:
            continue
        any_data = True
        acc += (w / total_w) * r
    return acc if any_data else None


def run_portfolio_health(
    user: UserContext,
    *,
    market: Optional[YFinanceProvider] = None,
) -> PortfolioHealthReport:
    market = market or YFinanceProvider()
    rows = _normalize_weights(user.holdings)
    top1, top3, flag = _concentration(rows)

    bench_name, bench_sym = _benchmark_for_user(user)

    def ret_sym(sym: str) -> Optional[float]:
        return market.total_return_pct(sym)

    bench_ret = ret_sym(bench_sym)
    port_ret = _weighted_returns(rows, ret_sym)

    alpha = None
    if port_ret is not None and bench_ret is not None:
        alpha = port_ret - bench_ret

    annualized = None
    if port_ret is not None:
        # Map 1y total to annualized equivalent (already ~1y window)
        annualized = port_ret

    observations: list[Observation] = []

    if not user.holdings:
        observations.append(
            Observation(
                severity="info",
                text=(
                    "You do not have positions yet — that is a normal starting point. "
                    "Before buying anything, consider your goal timeline, emergency fund, "
                    "and a simple diversified core (for example a broad index fund) matched "
                    "to your risk comfort."
                ),
            )
        )
        observations.append(
            Observation(
                severity="info",
                text=(
                    "When you are ready, add a small recurring contribution and revisit "
                    "concentration once you have 3–8 holdings so risk does not silently drift."
                ),
            )
        )
    else:
        if flag == "high":
            top_ticker = max([(t, w) for t, w in rows if t != "CASH"], key=lambda x: x[1])[0]
            observations.append(
                Observation(
                    severity="warning",
                    text=(
                        f"{top1:.1f}% of the portfolio is in {top_ticker} — that is highly concentrated "
                        "relative to typical diversified portfolios."
                    ),
                )
            )
        elif flag == "medium":
            observations.append(
                Observation(
                    severity="info",
                    text=(
                        f"Top position is {top1:.1f}% of the portfolio — moderate concentration; "
                        "watch additions so one theme does not dominate silently."
                    ),
                )
            )

        if port_ret is not None and bench_ret is not None and alpha is not None:
            if alpha > 1.0:
                observations.append(
                    Observation(
                        severity="info",
                        text=(
                            f"Over the last ~year of market data, the portfolio is ahead of {bench_name} "
                            f"by about {alpha:.1f} percentage points (not risk-adjusted)."
                        ),
                    )
                )
            elif alpha < -1.0:
                observations.append(
                    Observation(
                        severity="warning",
                        text=(
                            f"Over the last ~year of market data, the portfolio trails {bench_name} "
                            f"by about {abs(alpha):.1f} percentage points — worth checking costs, "
                            "currency mix, and whether risk taken matches outcomes."
                        ),
                    )
                )
            else:
                observations.append(
                    Observation(
                        severity="info",
                        text=(
                            f"Performance is close to {bench_name} over the last ~year of market data — "
                            "no extreme divergence jumps out."
                        ),
                    )
                )
        else:
            observations.append(
                Observation(
                    severity="info",
                    text="Some live return figures were unavailable; metrics may be incomplete.",
                )
            )

    # Keep at most two primary observations for novices
    observations = observations[:2]

    return PortfolioHealthReport(
        concentration_risk=ConcentrationRisk(
            top_position_pct=round(top1, 1),
            top_3_positions_pct=round(top3, 1),
            flag=flag,  # type: ignore[arg-type]
        ),
        performance=PerformanceMetrics(
            total_return_pct=None if port_ret is None else round(port_ret, 1),
            annualized_return_pct=None if annualized is None else round(annualized, 1),
        ),
        benchmark_comparison=BenchmarkComparison(
            benchmark=bench_name,
            portfolio_return_pct=None if port_ret is None else round(port_ret, 1),
            benchmark_return_pct=None if bench_ret is None else round(bench_ret, 1),
            alpha_pct=None if alpha is None else round(alpha, 1),
        ),
        observations=observations,
        disclaimer=_DISCLAIMER,
    )

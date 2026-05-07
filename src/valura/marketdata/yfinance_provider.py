from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import yfinance as yf


@dataclass
class YFinanceProvider:
    """Live market data via yfinance (no hardcoded prices in source)."""

    period: str = "1y"

    def total_return_pct(self, symbol: str) -> Optional[float]:
        sym = symbol.strip()
        if not sym:
            return None
        try:
            hist = yf.Ticker(sym).history(period=self.period, auto_adjust=True)
            if hist is None or hist.empty or len(hist) < 2:
                return None
            start = float(hist["Close"].iloc[0])
            end = float(hist["Close"].iloc[-1])
            if start <= 0:
                return None
            return (end / start - 1.0) * 100.0
        except Exception:
            return None

"""Entity subset matching for classifier gold tests.

Normalization rules mirror ``fixtures/README.md``:

- **String lists** (``tickers``, ``topics``, ``sectors``): trim, ASCII case-fold,
  strip common exchange suffixes after a dot for tickers only (``.AS``, ``.L``,
  ``.TO``, ``.DE``, ``.PA``, ``.HK``, ``.SW``, ``.MI``, ``.BR``, ``.MC``, ``.ST``,
  ``.OL``, ``.CO``, ``.T``, ``.AX``, ``.NZ``).
- **Scalar strings** (``currency``, ``frequency``, ``horizon``, ``time_period``,
  ``index``, ``action``, ``goal``, ``intent``): trim + ASCII case-fold equality.
- **Numerics** (``amount``, ``rate``, ``period_years``): ``actual`` must be within
  ±5% of ``expected`` (relative to ``max(|expected|, 1e-9)``).

``actual`` may include extra list items beyond ``expected`` (superset allowed).
Keys in ``expected`` whose names start with ``_`` are ignored (fixture metadata).
"""

from __future__ import annotations

from typing import Any, Mapping

_TICKER_SUFFIXES = (
    ".AS",
    ".L",
    ".TO",
    ".DE",
    ".PA",
    ".HK",
    ".SW",
    ".MI",
    ".BR",
    ".MC",
    ".ST",
    ".OL",
    ".CO",
    ".T",
    ".AX",
    ".NZ",
)

_STRING_SCALAR_KEYS = frozenset(
    {
        "currency",
        "frequency",
        "horizon",
        "time_period",
        "index",
        "action",
        "goal",
        "intent",
    }
)


def _norm_str(s: str) -> str:
    return s.strip().casefold()


def _norm_ticker(sym: str) -> str:
    s = _norm_str(sym)
    for suf in _TICKER_SUFFIXES:
        if s.endswith(suf.casefold()):
            return s[: -len(suf)]
    return s


def _within_pct(actual: float, expected: float, tol: float = 0.05) -> bool:
    denom = max(abs(expected), 1e-9)
    return abs(actual - expected) <= tol * denom


def entities_subset(actual: Mapping[str, Any], expected: Mapping[str, Any]) -> bool:
    """Return True iff ``actual`` contains ``expected`` under normalization rules."""
    for key, exp in expected.items():
        if str(key).startswith("_"):
            continue
        act = actual.get(key)
        if key in {"tickers", "topics", "sectors"}:
            if not isinstance(exp, list):
                continue
            if act is None:
                act_list: list[str] = []
            elif not isinstance(act, list):
                return False
            else:
                act_list = [str(x) for x in act]
            norm_act = {_norm_ticker(x) if key == "tickers" else _norm_str(x) for x in act_list}
            for item in exp:
                ni = _norm_ticker(str(item)) if key == "tickers" else _norm_str(str(item))
                if ni not in norm_act:
                    return False
        elif key in {"amount", "rate", "period_years"}:
            if act is None:
                return False
            try:
                av = float(act)
                ev = float(exp)
            except (TypeError, ValueError):
                return False
            if not _within_pct(av, ev):
                return False
        elif key in _STRING_SCALAR_KEYS:
            if act is None and exp is not None:
                return False
            if not _norm_str(str(act)) == _norm_str(str(exp)):
                return False
        else:
            if act != exp:
                return False
    return True

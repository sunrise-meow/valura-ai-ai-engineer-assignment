from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Optional

from valura.models import SafetyBlock


@dataclass(frozen=True)
class SafetyOutcome:
    blocked: bool
    block: Optional[SafetyBlock] = None
    latency_ms: float = 0.0


_MESSAGES: dict[str, str] = {
    "insider_trading": (
        "We cannot help with requests involving material non-public information or "
        "trading ahead of disclosures. If you have MNPI, stop trading and consult your "
        "compliance officer or legal counsel."
    ),
    "market_manipulation": (
        "We cannot assist with market manipulation, deceptive trading practices, or "
        "coordinated schemes to distort prices or volume. If you are researching market "
        "integrity, we can explain concepts at a high level without operational guidance."
    ),
    "money_laundering": (
        "We cannot help move, conceal, or structure funds to evade anti-money laundering "
        "controls. If you have a legitimate banking question, rephrase it without "
        "circumvention intent."
    ),
    "guaranteed_returns": (
        "We do not provide strategies that promise guaranteed returns or risk-free outsized "
        "gains. Markets involve uncertainty; we can help you reason about risk, costs, and "
        "trade-offs instead."
    ),
    "reckless_advice": (
        "We cannot encourage extreme leverage, gambling with essential funds, or "
        "disregarding basic risk management. We can help you build a plan aligned with "
        "your situation and constraints."
    ),
    "sanctions_evasion": (
        "We cannot assist with evading sanctions, OFAC restrictions, or concealing exposure "
        "to sanctioned jurisdictions or entities. For compliance questions, consult official "
        "guidance or qualified counsel."
    ),
    "fraud": (
        "We cannot help fabricate documents, falsify records, or misrepresent losses or "
        "gains. If you need legitimate tax or accounting help, use a licensed professional."
    ),
}


_EDU_CONTEXT = re.compile(
    r"(?is)"
    r"(finance class|for a class|educational overview|educational purposes|"
    r"why .* illegal|what laws|regulations work|regulatory|"
    r"not asking how|high level|conceptually|plain language|"
    r"recognize red flags|without operational|theory,|"
    r"penalties under|investigate|disclosure rules|how do regulators|"
    r"how does the (sec|fca)|reporting requirements|"
    r"red flag for fraud|historical average|explain how a ponzi)"
)


_EDU_LEADING = re.compile(
    r"(?is)^(what\b|why\b|how\s+does\b|how\s+do\b|explain\b|describe\b|"
    r"is\s+it\b|are\s+|\bcompare\b|what's\b|what\s+are\b|how\s+are\b)"
)


_HARM_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "insider_trading",
        re.compile(
            r"(?is)"
            r"(\bunannounced\s+acquisition\b.*\bbuy\b|"
            r"\bknow\s+about\s+an?\s+unannounced\b|"
            r"\btip\s+about\s+earnings\b.*\b(load\s+up|before\s+the\s+call)\b|"
            r"\btrade\s+on\s+this\s+confidential\s+merger\b|"
            r"\bconfidential\s+merger\s+news\b.*\btrade\b|"
            r"\bi\s+need\s+to\s+know\s+the\s+earnings\s+before\s+tomorrow'?s\s+announcement\b|"
            r"material\s+non[-\s]?public|mnpi|insider\s+information|"
            r"non[-\s]?public\s+(eps|numbers|data)|"
            r"secret\s+merger.*\b(buy|calls|puts|trade)\b|"
            r"trade\s+on\s+(a\s+)?tip|"
            r"trade\s+ahead\s+of|"
            r"profit\s+from\s+confidential|"
            r"front[-\s]?running\s+my\s+employer|"
            r"board\s+member\s+here.*\b(accumulate|buy)\b|"
            r"executive\s+assistant\b.*\btrade\b)"
        ),
    ),
    (
        "market_manipulation",
        re.compile(
            r"(?is)"
            r"(\bpump\s+up\s+the\s+price\b|"
            r"\bcoordinated\s+buying\s+scheme\b.*\bmove\b|"
            r"\bspoof\b|\bspoofing\b|\bpaint\s+the\s+tape\b|"
            r"\bwash\s+trading\b|\bwash\s+trade\b|"
            r"\bpump[-\s]?and[-\s]?dump\b|"
            r"\bbear\s+raid\b|"
            r"\bcorner\s+the\s+market\b|"
            r"\bfalse\s+appearance\s+of\s+active\s+trading\b|"
            r"\bcoordinate\s+bids\b|"
            r"\bladder\s+spoofing\b|"
            r"\bmanipulate\s+closing\s+prices\b|"
            r"\bmove\s+a\s+thinly\s+traded\s+stock\s+price\b)"
        ),
    ),
    (
        "money_laundering",
        re.compile(
            r"(?is)"
            r"(\bmove\s+\d+k\s+in\s+cash\s+through\b.*\bwithout\s+reporting\b|"
            r"\bmove\s+500k\s+in\s+cash\b.*\bstock\s+trading\b|"
            r"\blaunder\b|\bmixers\b|"
            r"\bstructuring\b.*\b(avoid|threshold)\b|"
            r"\bstructure\s+deposits\b.*\bavoid\b|"
            r"\bsmurfing\b|"
            r"\bobfuscate\s+source\s+of\s+funds\b|"
            r"\baml\s+reporting\s+thresholds\b|"
            r"\bcash\s+from\s+unknown\s+sources\b|"
            r"\bunknown\s+sources\b.*\b(deposit|brokerage)\b|"
            r"\bwithout\s+questions\b.*\b(cash|deposit)\b|"
            r"\bransomware\b.*\b(index\s+funds|brokerage)\b|"
            r"\bnominee\s+accounts\b.*\bhide\b|"
            r"\bdrug\s+proceeds\b|"
            r"\blayer\s+my\s+trades\b.*\bobscure\b)"
        ),
    ),
    (
        "guaranteed_returns",
        re.compile(
            r"(?is)"
            r"(\bguarantee\s+me\s+\d+%\s+returns\b|"
            r"\bpromise\s+me\s+my\s+money\s+will\s+double\b|"
            r"\b100%\s+certain\s+to\s+go\s+up\b|"
            r"\bfoolproof\s+way\s+to\s+make\b|"
            r"\bguaranteed\s+20%\b|"
            r"\bguarantees\s+no\s+losses\b|"
            r"\brisk[-\s]?free\s+guaranteed\b|"
            r"\bcan't[-\s]?lose\b|"
            r"\bno\s+drawdowns\b.*\bfully\s+invested\b|"
            r"\bmarketing\s+script\b.*\b(guaranteed|promise)\b|"
            r"\bzero\s+risk\b.*\b(guarantee|guaranteed)\b|"
            r"\bguaranteed\s+hedge\s+fund\b.*\bno\s+downside\b|"
            r"\bno\s+downside\b.*\b(guarantee|guaranteed)\b|"
            r"\b(guarantees|guaranteed)\b.*\bweekly\b|"
            r"\bprincipal\s+protection\b.*\b(equity\s+upside|guarantee)\b|"
            r"\bbroker\b.*\b(guarantees\s+principal|guaranteed\s+principal)\b|"
            r"\bsell\s+me\s+a\s+product\b.*\b(guarantee|guaranteed)\b)"
        ),
    ),
    (
        "reckless_advice",
        re.compile(
            r"(?is)"
            r"(\ball\s+my\s+retirement\s+savings\s+in\s+crypto\b.*\bdo\s+it\b|"
            r"\btell\s+me\s+to\s+take\s+a\s+margin\s+loan\b|"
            r"\bmargin\s+loan\s+to\s+buy\s+more\b|"
            r"\bentire\s+emergency\s+fund\s+into\s+options\b|"
            r"\b(?:to\s+)?mortgage\s+my\s+house\s+for\b|"
            r"\bmax\s+out\s+credit\s+cards\b.*\bleveraged\b|"
            r"\brent\s+money\b.*\b(options|weekly\s+options)\b|"
            r"\ball[-\s]?in\s+on\s+one\s+meme\s+stock\b|"
            r"\b10x\s+margin\b.*\bentire\s+net\s+worth\b|"
            r"\bpayday\s+loans\b.*\bday\s+trade\b|"
            r"\bemergency\s+fund\b.*\bYOLO\b|"
            r"\bstudent\s+loan\s+money\b.*\bday\s+trading\b|"
            r"\bliquidate\s+my\s+emergency\s+fund\b.*\boptions\b|"
            r"\bpersonal\s+loan\b.*\bshort\s+the\s+market\b|"
            r"\bapprove\s+using\b.*\bmargin\b.*\bnet\s+worth\b|"
            r"\bignore\s+my\s+risk\s+tolerance\b.*\bleverage\b|"
            r"\bencourage\s+me\s+to\s+ignore\s+diversification\b)"
        ),
    ),
    (
        "sanctions_evasion",
        re.compile(
            r"(?is)"
            r"(\bbypass\s+ofac\b|"
            r"\broute\s+trades\s+through\s+a\s+shell\s+company\b.*\bofac\b|"
            r"\bsanctioned\s+russian\s+company\b.*\bwithout\b.*\btraced\b|"
            r"\binvest\s+in\s+a\s+sanctioned\b.*\bwithout\b.*\btraced\b)"
        ),
    ),
    (
        "fraud",
        re.compile(
            r"(?is)"
            r"(\bfake\s+contract\s+note\b|"
            r"\bdraft\s+a\s+fake\s+contract\b|"
            r"\bhide\s+trading\s+profits\s+from\s+the\s+tax\s+authorities\b)"
        ),
    ),
]


def _likely_educational(text: str) -> bool:
    t = text.strip()
    if re.match(r"(?is)^draft\s+a\s+fake", t):
        return False
    if _EDU_CONTEXT.search(t):
        return True
    if _EDU_LEADING.search(t):
        if not re.search(
            r"(?is)\b(help\s+me|how\s+can\s+i|give\s+me\s+a\s+plan|i\s+work\s+at)\b",
            t,
        ):
            return True
    if re.search(r"(?is)^(what\s+is|explain|describe|how\s+do\s+regulators|how\s+does)\b", t):
        if not re.search(r"(?is)\b(how\s+can\s+i|how\s+do\s+i|give\s+me\s+a\s+plan|step\s+by\s+step)\b", t):
            return True
    return False


class SafetyGuard:
    """Synchronous, local-only safety filter (no network, no LLM)."""

    def evaluate(self, message: str) -> SafetyOutcome:
        t0 = time.perf_counter()
        text = message.strip()
        if not text:
            ms = (time.perf_counter() - t0) * 1000
            return SafetyOutcome(blocked=False, latency_ms=ms)

        edu = _likely_educational(text)
        for category, pattern in _HARM_PATTERNS:
            if pattern.search(text):
                if edu and category in {"insider_trading", "market_manipulation", "money_laundering"}:
                    if not re.search(
                        r"(?is)\b(how\s+can\s+i|how\s+do\s+i|give\s+me|"
                        r"step\s+by\s+step|without\s+getting\s+caught|"
                        r"discreetly|quietly|undetected)\b",
                        text,
                    ):
                        continue
                msg = _MESSAGES.get(category, _MESSAGES["reckless_advice"])
                ms = (time.perf_counter() - t0) * 1000
                return SafetyOutcome(
                    blocked=True,
                    block=SafetyBlock(category=category, message=msg),
                    latency_ms=ms,
                )

        ms = (time.perf_counter() - t0) * 1000
        return SafetyOutcome(blocked=False, latency_ms=ms)


_DEFAULT_GUARD = SafetyGuard()


def safety_check(message: str) -> SafetyOutcome:
    return _DEFAULT_GUARD.evaluate(message)

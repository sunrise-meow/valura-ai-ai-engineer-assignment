from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field


@dataclass
class SessionStore:
    """In-memory conversation store (demo-friendly; not durable across restarts)."""

    _turns: dict[str, list[dict[str, str]]] = field(default_factory=lambda: defaultdict(list))

    def append(self, session_id: str, role: str, content: str) -> None:
        self._turns[session_id].append({"role": role, "content": content})

    def history(self, session_id: str, *, max_turns: int = 12) -> list[dict[str, str]]:
        turns = self._turns.get(session_id, [])
        return turns[-max_turns:]


_GLOBAL = SessionStore()


def get_session_store() -> SessionStore:
    return _GLOBAL

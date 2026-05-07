from __future__ import annotations

from fastapi import FastAPI
from sse_starlette.sse import EventSourceResponse

from valura.models import ChatRequest
from valura.pipeline import stream_chat


def create_app() -> FastAPI:
    app = FastAPI(title="Valura AI", version="0.1.0")

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/v1/chat")
    async def chat(req: ChatRequest) -> EventSourceResponse:
        """Run safety → classify → route → stream (SSE only)."""

        async def gen():
            async for chunk in stream_chat(req):
                yield chunk

        return EventSourceResponse(gen())

    return app

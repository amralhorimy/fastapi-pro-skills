from __future__ import annotations

import os

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from reference_app.modules.comments.adapters import InMemoryCommentRepository
from reference_app.modules.comments.application import CommentService
from reference_app.modules.comments.http import router as comments_router
from reference_app.modules.notes.adapters import InMemoryNoteRepository
from reference_app.modules.notes.application import NoteService
from reference_app.modules.notes.http import router as notes_router
from reference_app.platform.auth import TokenCodec


def create_app(token_secret: bytes | None = None) -> FastAPI:
    """Create the API; the environment secret is mandatory outside injected tests."""
    if token_secret is None:
        token_secret = os.environ.get("APP_TOKEN_SECRET", "").encode("utf-8")
    codec = TokenCodec(token_secret)
    app = FastAPI(title="FastAPI Skills Reference", version="0.1.0")
    app.state.token_codec = codec
    app.state.note_service = NoteService(InMemoryNoteRepository())
    app.state.comment_service = CommentService(InMemoryCommentRepository())
    app.include_router(notes_router, prefix="/api/v1")
    app.include_router(comments_router, prefix="/api/v1")

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, _exc: RequestValidationError) -> JSONResponse:
        # Do not echo attacker-controlled values or custom validator messages in the response.
        return JSONResponse(status_code=422, content={"detail": "Invalid request"})

    @app.get("/healthz", include_in_schema=False)
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    return app

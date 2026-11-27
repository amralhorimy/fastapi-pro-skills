from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from pydantic import BaseModel, Field

from reference_app.modules.notes.application import NoteService
from reference_app.modules.notes.domain import IdempotencyConflict, NoteNotFound
from reference_app.platform.auth_dependency import current_actor

router = APIRouter(prefix="/notes", tags=["notes"])


class NoteCreate(BaseModel):
    text: str = Field(min_length=1, max_length=280)


class NoteView(BaseModel):
    id: str
    text: str


def _service(request: Request) -> NoteService:
    return request.app.state.note_service


@router.post("", response_model=NoteView)
async def create_note(
    payload: NoteCreate,
    response: Response,
    actor_id: str = Depends(current_actor),
    idempotency_key: str = Header(alias="Idempotency-Key", min_length=8, max_length=100),
    service: NoteService = Depends(_service),
) -> NoteView:
    try:
        note, created = await service.create(actor_id, idempotency_key, payload.text)
    except IdempotencyConflict:
        raise HTTPException(status_code=409, detail="Idempotency key was already used with different content") from None
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid note or idempotency key") from None
    response.status_code = 201 if created else 200
    return NoteView(id=note.id, text=note.text)


@router.get("/{note_id}", response_model=NoteView)
async def get_note(
    note_id: str,
    actor_id: str = Depends(current_actor),
    service: NoteService = Depends(_service),
) -> NoteView:
    try:
        note = await service.get_owned(actor_id, note_id)
    except NoteNotFound:
        raise HTTPException(status_code=404, detail="Note not found") from None
    return NoteView(id=note.id, text=note.text)

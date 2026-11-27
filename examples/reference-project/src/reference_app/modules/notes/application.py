from __future__ import annotations

import hashlib
from typing import Protocol

from reference_app.modules.notes.domain import IdempotencyConflict, Note, NoteNotFound


class NoteRepository(Protocol):
    async def create_idempotently(self, actor_id: str, key: str, fingerprint: str, text: str) -> tuple[Note, bool]: ...
    async def get(self, note_id: str) -> Note | None: ...


class NoteService:
    def __init__(self, repository: NoteRepository) -> None:
        self._repository = repository

    async def create(self, actor_id: str, key: str, text: str) -> tuple[Note, bool]:
        normalized = text.strip()
        if not normalized or len(normalized) > 280:
            raise ValueError("text must contain 1 to 280 characters")
        if not 8 <= len(key) <= 100 or any(ch.isspace() for ch in key):
            raise ValueError("invalid idempotency key")
        fingerprint = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
        return await self._repository.create_idempotently(actor_id, key, fingerprint, normalized)

    async def get_owned(self, actor_id: str, note_id: str) -> Note:
        note = await self._repository.get(note_id)
        if note is None or note.owner_id != actor_id:
            raise NoteNotFound
        return note

from __future__ import annotations

import asyncio
from uuid import uuid4

from reference_app.modules.notes.application import NoteRepository
from reference_app.modules.notes.domain import IdempotencyConflict, Note


class InMemoryNoteRepository(NoteRepository):
    """Test/demo adapter. In-memory atomicity is not durable across process restarts."""

    def __init__(self) -> None:
        self._items: dict[str, Note] = {}
        self._keys: dict[tuple[str, str], tuple[str, str]] = {}
        self._lock = asyncio.Lock()

    async def create_idempotently(self, actor_id: str, key: str, fingerprint: str, text: str) -> tuple[Note, bool]:
        async with self._lock:
            binding = self._keys.get((actor_id, key))
            if binding is not None:
                old_fingerprint, note_id = binding
                if old_fingerprint != fingerprint:
                    raise IdempotencyConflict
                return self._items[note_id], False
            note = Note(id=uuid4().hex, owner_id=actor_id, text=text)
            self._items[note.id] = note
            self._keys[(actor_id, key)] = (fingerprint, note.id)
            return note, True

    async def get(self, note_id: str) -> Note | None:
        return self._items.get(note_id)

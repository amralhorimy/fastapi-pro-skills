# Module template: `notes` (replace names; package `myapp`)

**Adapt this example to the repository you inventoried.** The HTTP/domain/use-case snippets are illustrative; the persistence section below is Mongo-specific and applies only if Mongo is the project's actual store and its driver/version match. Otherwise keep the same port semantics and implement them with the existing store, identity, and migration conventions. Do not introduce Profile A, Mongo, Redis, or ObjectId merely to copy this template.

Example shape when the project uses this modular layout:

```
modules/notes/
├── domain/        entities.py errors.py ports.py
├── application/   commands/add_note.py  queries/{views.py,readers.py,list_notes.py}
└── adapters/      http/{schemas.py,deps.py,routes.py}  persistence/<store>_note_repository.py
```

## domain/errors.py
```python
from myapp.shared.errors import Conflict, Forbidden, InvalidInput, NotFound

class NoteNotFound(NotFound):
    code = "NOTE_NOT_FOUND"
    default_detail = "The note does not exist or was deleted"

class NotNoteOwner(Forbidden):
    code = "NOT_NOTE_OWNER"
    default_detail = "You cannot modify this note"

class InvalidNote(InvalidInput):
    code = "INVALID_NOTE"
    default_detail = "The note content or request is invalid"

class IdempotencyKeyConflict(Conflict):
    code = "IDEMPOTENCY_KEY_CONFLICT"
    default_detail = "This idempotency key was already used for a different request"
```

## domain/entities.py
```python
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from myapp.modules.notes.domain.errors import InvalidNote

CONTENT_MAX = 1000

def _clean(content: str) -> str:
    content = content.strip()
    if not content:
        raise InvalidNote("Content cannot be empty")
    if len(content) > CONTENT_MAX:
        raise InvalidNote(f"Content longer than the limit ({CONTENT_MAX} characters)")
    return content

@dataclass(frozen=True, slots=True)
class Note:
    id: str
    author_id: str
    content: str
    created_at: datetime

    @classmethod
    def create(cls, *, id: str, author_id: str, content: str, now: datetime) -> Note:
        return cls(id=id, author_id=author_id, content=_clean(content), created_at=now)

    def can_be_deleted_by(self, user_id: str) -> bool:
        return user_id == self.author_id
```

## domain/ports.py
```python
from typing import Protocol
from myapp.modules.notes.domain.entities import Note

class NoteRepository(Protocol):
    async def add_or_get(
        self, note: Note, *, author_id: str, idempotency_key: str, request_fingerprint: str
    ) -> tuple[Note, bool]:
        """Atomically create once per (author, key); return (stored_note, was_created).

        Same key + same fingerprint returns the original note. Same key + different
        fingerprint raises IdempotencyKeyConflict. A unique constraint must enforce this
        under concurrency; a read-then-write check alone is not sufficient.
        """
        ...
    async def get(self, note_id: str) -> Note | None: ...
    async def delete(self, note_id: str) -> bool:
        """Delete the note. True if it existed."""
        ...
```

## application/commands/add_note.py (idempotent create)
```python
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
import json
import logging
from myapp.modules.notes.domain.entities import Note
from myapp.modules.notes.domain.ports import NoteRepository
from myapp.shared.clock import Clock
from myapp.shared.errors import DependencyUnavailable
from myapp.shared.events import EventEmitter, EventType
from myapp.shared.ids import IdGenerator

log = logging.getLogger(__name__)

@dataclass(frozen=True, slots=True)
class AddNote:
    author_id: str                 # from authenticated principal, not request body
    content: str
    idempotency_key: str           # stable across retries; bounded/validated at HTTP boundary

def _fingerprint(author_id: str, normalized_content: str) -> str:
    # Canonical inputs only. Include every request field that changes the result.
    payload = json.dumps([author_id, normalized_content], ensure_ascii=False, separators=(",", ":"))
    return sha256(payload.encode("utf-8")).hexdigest()

class AddNoteHandler:
    def __init__(self, notes: NoteRepository, ids: IdGenerator, clock: Clock, events: EventEmitter) -> None:
        self._notes, self._ids, self._clock, self._events = notes, ids, clock, events

    async def __call__(self, cmd: AddNote) -> Note:
        # Normalize before fingerprinting. The storage uniqueness constraint resolves races.
        normalized = cmd.content.strip()
        fingerprint = _fingerprint(cmd.author_id, normalized)
        proposed = Note.create(id=self._ids.new_id(), author_id=cmd.author_id,
                               content=normalized, now=self._clock.now())
        note, created = await self._notes.add_or_get(
            proposed, author_id=cmd.author_id, idempotency_key=cmd.idempotency_key,
            request_fingerprint=fingerprint,
        )
        if created:
            try:
                # Use a stable event ID (for example, `note-added:{note.id}`) so consumers
                # can deduplicate a repeated delivery.
                await self._events.emit(EventType.NOTE_ADDED, cmd.author_id,
                                        event_id=f"note-added:{note.id}", note_id=note.id)
            except DependencyUnavailable:
                # Explicit best-effort policy: the saved note remains successful. A retry
                # returns this same note and does not create a second one; this simple flow
                # will NOT recover a lost event. Log/alert and use an outbox if that loss
                # is unacceptable. Catch only the publisher's documented failure type.
                log.exception("Best-effort NOTE_ADDED publication failed", extra={"note_id": note.id})
        return note
```

The stable idempotency key must be scoped to the authenticated actor and operation, have a bounded format/length, and remain recorded for a documented retention period (or for the resource lifetime). Same-key/same-input retries return the original resource even though `IdGenerator` proposes a fresh ID on each invocation; the unique constraint and fingerprint comparison make the storage result authoritative. Same-key/different-input must fail with conflict. Without this key plus atomic persistence, this create operation is **not safe to retry**.

Direct post-write publication is **best-effort**: persistence can succeed while publication fails, and delivery may also be duplicated. The example logs that loss and returns the persisted result; a retry will not recover the event. If event loss is unacceptable, atomically persist an outbox record with the business write (transaction or a single-document design appropriate to the real store), then dispatch/retry outbox rows with a stable event ID; consumers must be idempotent. Do not claim exactly-once delivery.

A delete handler follows the project's use-case conventions: load -> not-found -> authorize against the authenticated actor -> delete -> best-effort event. Define retry semantics for delete separately; do not infer that every command needs an idempotency key.

## application/queries (bounded reads and authenticated cursors)
```python
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

MAX_NOTES_PAGE = 100

@dataclass(frozen=True, slots=True)
class NoteView:
    id: str
    author_id: str
    content: str
    created_at: datetime

@dataclass(frozen=True, slots=True)
class NotePage:
    items: list[NoteView]
    next_cursor: str | None

class CursorCodec(Protocol):
    def encode(self, *, author_id: str, last_created_at: datetime, last_id: str) -> str: ...
    def decode(self, token: str, *, author_id: str) -> tuple[datetime, str]: ...

class NoteReader(Protocol):
    async def page_by_author(self, author_id: str, *, limit: int, cursor: str | None) -> NotePage: ...

@dataclass(frozen=True, slots=True)
class ListNotes:
    author_id: str
    limit: int
    cursor: str | None

class ListNotesHandler:
    def __init__(self, reader: NoteReader) -> None: self._reader = reader
    async def __call__(self, q: ListNotes) -> NotePage:
        if not 1 <= q.limit <= MAX_NOTES_PAGE:
            raise InvalidNote(f"limit must be between 1 and {MAX_NOTES_PAGE}")
        return await self._reader.page_by_author(q.author_id, limit=q.limit, cursor=q.cursor)
```

Implement `CursorCodec` with a versioned, URL-safe payload and HMAC (or an equivalent authenticated token), verify its signature in constant time, validate expiry/shape, and bind it to the author/filter and sort order. A cursor should carry the keyset position (for example `(created_at, id)`), not an offset. Treat it as opaque at the API boundary and document the format/version, ordering, and expiry for operators; signing is integrity protection, not encryption. Reject tampered, malformed, expired, or cross-filter cursors as an input error. Add tests for round-trip pagination, invalid signature, expiry, and filter mismatch. Enforce the same maximum at the HTTP schema and application boundary so internal callers cannot bypass it.

## Persistence example: Mongo only when it is the actual store

Select the ID format from the existing foundation; do not independently choose an adapter format. For the Mongo example, inject a codec matching the foundation's `IdGenerator` and BSON UUID configuration. ObjectId strings and UUID strings are alternatives:

```python
from typing import Protocol
from uuid import UUID
from bson import ObjectId

class NoteIdCodec(Protocol):
    def to_storage(self, public_id: str) -> ObjectId | UUID | None: ...
    def from_storage(self, stored_id: ObjectId | UUID) -> str: ...

class ObjectIdNoteCodec:
    def to_storage(self, public_id: str) -> ObjectId | None:
        return ObjectId(public_id) if ObjectId.is_valid(public_id) else None
    def from_storage(self, stored_id: ObjectId) -> str:
        return str(stored_id)

class UUIDNoteCodec:
    def to_storage(self, public_id: str) -> UUID | None:
        try:
            return UUID(hex=public_id)  # accepts canonical or 32-character hex UUID
        except (ValueError, AttributeError):
            return None
    def from_storage(self, stored_id: UUID) -> str:
        return str(stored_id)  # configure PyMongo BSON UUID representation as STANDARD
```

Configure this codec consistently with the generator in the actual composition root/foundation (for example, its ObjectId generator or UUID generator). Keep IDs exposed to domain/HTTP as strings, but never pass one representation to a different codec. Add unit tests for each configured codec's encode/decode round trip and malformed IDs; add adapter tests confirming stored BSON type/UUID representation.

```python
from pymongo.errors import DuplicateKeyError
from pymongo.asynchronous.collection import AsyncCollection
from myapp.modules.notes.domain.entities import Note
from myapp.modules.notes.domain.errors import IdempotencyKeyConflict
from myapp.platform.mongo.errors import mongo_guard

@mongo_guard
class MongoNoteRepository:
    def __init__(self, collection: AsyncCollection, ids: NoteIdCodec) -> None:
        self._col, self._ids = collection, ids

    async def add_or_get(self, note: Note, *, author_id: str, idempotency_key: str,
                         request_fingerprint: str) -> tuple[Note, bool]:
        doc = {"_id": self._ids.to_storage(note.id), "author_id": author_id,
               "idempotency_key": idempotency_key, "request_fingerprint": request_fingerprint,
               "content": note.content, "created_at": note.created_at}
        try:
            await self._col.insert_one(doc)  # unique (author_id, idempotency_key) resolves races
            return note, True
        except DuplicateKeyError:
            existing = await self._col.find_one({"author_id": author_id,
                                                 "idempotency_key": idempotency_key})
            if existing is None:
                raise  # e.g. an unrelated _id collision; do not misclassify it as a replay
            if existing["request_fingerprint"] != request_fingerprint:
                raise IdempotencyKeyConflict()
            return _note_from_doc(existing, self._ids), False

    async def get(self, note_id: str) -> Note | None:
        stored_id = self._ids.to_storage(note_id)
        if stored_id is None:
            return None
        doc = await self._col.find_one({"_id": stored_id})
        return None if doc is None else _note_from_doc(doc, self._ids)

def _note_from_doc(doc: dict, ids: NoteIdCodec) -> Note:
    return Note(id=ids.from_storage(doc["_id"]), author_id=doc["author_id"],
                content=doc["content"], created_at=doc["created_at"])
```

Handle `delete` with the same codec and the project's guard/error conventions. Check that `ObjectId` construction and UUID codec options match the installed driver version; adjust imports/API to the inventoried version rather than assuming this snippet's version.

## Mongo indexes (only for the Mongo variant)
```python
NOTES_INDEXES = [
    IndexSpec([("author_id", 1), ("idempotency_key", 1)], essential=True,
              options={"unique": True}),
    IndexSpec([("author_id", 1), ("created_at", -1), ("_id", -1)]),
]
```
The unique compound index makes the key check atomic per actor; fingerprint comparison handles changed payloads. Add the matching keyset query/index for the selected sort. Declare indexes or migrations in the style of the actual project and verify the constraint in an integration test. A check-then-insert without a unique constraint is race-prone.

## HTTP adapter and identity

Keep request DTO validation, dependency injection, response conversion, authentication, and rate limiting aligned with the existing project. The authenticated principal supplies `author_id`; never accept it as authoritative request data. Require a bounded idempotency key through the project's chosen request header/schema convention and return a replay consistently (document whether it uses the original status/body). Do not expose the internal cursor payload.

## Tests to add

- Domain normalization, limits, and errors.
- Idempotency: first call creates; same key/same input returns the same ID with no second record; same key/different input conflicts; concurrent same-key calls create one record.
- Persistence/event boundary: event only considered after commit; publisher failure is explicitly best-effort and logged; retry returns the stored result without creating another ID. If using an outbox, test atomic enqueue and retry/deduplication instead.
- ID codec round trips and malformed input for the chosen UUID/ObjectId representation; adapter-level BSON representation as applicable.
- Pagination maximum, stable keyset ordering, cursor round trip, tampering, expiry, and filter binding.
- Real-store integration tests for uniqueness/atomicity and query shape when an integration environment exists. Report skipped/unavailable dependencies honestly.

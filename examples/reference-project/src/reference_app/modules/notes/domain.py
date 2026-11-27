from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Note:
    id: str
    owner_id: str
    text: str


class NoteNotFound(Exception):
    pass


class IdempotencyConflict(Exception):
    pass

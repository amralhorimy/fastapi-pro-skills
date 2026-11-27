from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Comment:
    id: str
    author_id: str
    text: str


class CommentNotFound(Exception):
    pass

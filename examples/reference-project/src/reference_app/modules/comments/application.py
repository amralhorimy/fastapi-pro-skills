from __future__ import annotations

from typing import Protocol
from uuid import uuid4

from reference_app.modules.comments.domain import Comment, CommentNotFound


class CommentRepository(Protocol):
    async def add(self, comment: Comment) -> None: ...
    async def get(self, comment_id: str) -> Comment | None: ...


class CommentService:
    def __init__(self, repository: CommentRepository) -> None:
        self._repository = repository

    async def create(self, actor_id: str, text: str) -> Comment:
        normalized = text.strip()
        if not normalized or len(normalized) > 500:
            raise ValueError("text must contain 1 to 500 characters")
        comment = Comment(uuid4().hex, actor_id, normalized)
        await self._repository.add(comment)
        return comment

    async def get_owned(self, actor_id: str, comment_id: str) -> Comment:
        comment = await self._repository.get(comment_id)
        if comment is None or comment.author_id != actor_id:
            raise CommentNotFound
        return comment

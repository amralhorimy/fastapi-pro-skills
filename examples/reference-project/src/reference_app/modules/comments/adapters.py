from __future__ import annotations

import asyncio

from reference_app.modules.comments.application import CommentRepository
from reference_app.modules.comments.domain import Comment


class InMemoryCommentRepository(CommentRepository):
    """Test/demo adapter; replace with a durable store for a real service."""

    def __init__(self) -> None:
        self._items: dict[str, Comment] = {}
        self._lock = asyncio.Lock()

    async def add(self, comment: Comment) -> None:
        async with self._lock:
            self._items[comment.id] = comment

    async def get(self, comment_id: str) -> Comment | None:
        return self._items.get(comment_id)

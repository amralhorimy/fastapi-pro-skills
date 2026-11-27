from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from reference_app.modules.comments.application import CommentService
from reference_app.modules.comments.domain import CommentNotFound
from reference_app.platform.auth_dependency import current_actor

router = APIRouter(prefix="/comments", tags=["comments"])


class CommentCreate(BaseModel):
    text: str = Field(min_length=1, max_length=500)


class CommentView(BaseModel):
    id: str
    text: str


def _service(request: Request) -> CommentService:
    return request.app.state.comment_service


@router.post("", response_model=CommentView, status_code=201)
async def create_comment(
    payload: CommentCreate,
    actor_id: str = Depends(current_actor),
    service: CommentService = Depends(_service),
) -> CommentView:
    try:
        comment = await service.create(actor_id, payload.text)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid comment") from None
    return CommentView(id=comment.id, text=comment.text)


@router.get("/{comment_id}", response_model=CommentView)
async def get_comment(
    comment_id: str,
    actor_id: str = Depends(current_actor),
    service: CommentService = Depends(_service),
) -> CommentView:
    try:
        comment = await service.get_owned(actor_id, comment_id)
    except CommentNotFound:
        raise HTTPException(status_code=404, detail="Comment not found") from None
    return CommentView(id=comment.id, text=comment.text)

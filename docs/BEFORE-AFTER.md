# Before / after: adding a resource safely

This is an illustrative review example, not a code template. Its purpose is to show the kind of reasoning the skills should produce.

## Before: one route owns every concern

```python
@router.post("/posts/{post_id}/comments")
async def add_comment(post_id: str, body: dict, request: Request):
    post = await request.app.state.db.posts.find_one({"_id": post_id})
    comment = {"post_id": post_id, "user_id": body["user_id"], "text": body["text"]}
    await request.app.state.db.comments.insert_one(comment)
    await request.app.state.redis.xadd("events", {"type": "comment.created", "post": post_id})
    return comment
```

This route trusts an actor ID supplied in the request body, combines HTTP parsing with persistence and business policy, has no input bounds or stable retry semantics, and publishes an event after the database write without explaining the crash window. A retry can create a second comment. A Redis failure can turn a successful database write into a failed HTTP request, after which a client may repeat the write.

## After: inspect, decide, separate, and prove

The agent first inventories the existing identity source, ID format, database driver, event contract, module boundaries, and test commands. It does not assume this example uses MongoDB or Redis merely because another project did.

The HTTP adapter obtains the actor from the established authentication dependency, validates a bounded request schema, and calls a use case. The use case applies ownership and idempotency policy through explicit ports. A persistence adapter implements the repository contract with the existing database and an atomic uniqueness rule. Event publication is either explicitly best-effort with a documented retry response, or backed by an outbox if event loss is unacceptable. Tests exercise unauthorized access, bounded input, duplicate keys with matching and conflicting fingerprints, persistence failure, event failure, and the repository's architecture rules.

```python
@router.post("/posts/{post_id}/comments", status_code=201)
async def add_comment(
    post_id: PostId,
    payload: CommentCreate,
    actor: Actor = Depends(current_actor),
    use_case: AddComment = Depends(get_add_comment),
):
    return await use_case.execute(
        actor_id=actor.id,
        post_id=post_id,
        text=payload.text,
        idempotency_key=payload.idempotency_key,
    )
```

The short route is not the proof. The evidence is the use-case and adapter tests, the negative architecture test, the actual integration test for the configured database or broker, and a report that distinguishes checks run from checks skipped. A production review must also verify the real authentication and infrastructure configuration; an example alone cannot certify them.

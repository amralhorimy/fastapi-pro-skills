import pytest
from httpx import ASGITransport, AsyncClient

from reference_app.api import create_app
from reference_app.platform.auth import TokenCodec

SECRET = b"local-test-secret-32-bytes-minimum!!"


def app_and_codec():
    app = create_app(SECRET)
    return app, TokenCodec(SECRET)


def test_app_refuses_a_short_signing_secret():
    with pytest.raises(ValueError, match="at least 32 bytes"):
        create_app(b"short")


@pytest.mark.asyncio
async def test_foundation_health_route_and_auth_required():
    app, _ = app_and_codec()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        assert (await client.get("/healthz")).json() == {"status": "ok"}
        response = await client.post("/api/v1/notes", json={"text": "private"}, headers={"Idempotency-Key": "request-001"})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.asyncio
async def test_validation_response_does_not_echo_submitted_value():
    app, codec = app_and_codec()
    headers = {"Authorization": f"Bearer {codec.issue('alice')}", "Idempotency-Key": "create-note-002"}
    sensitive = "TOP-SECRET-SENTINEL"
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/v1/notes", json={"text": "x" * 281 + sensitive}, headers=headers)
    assert response.status_code == 422
    assert sensitive not in response.text


@pytest.mark.asyncio
async def test_note_creation_replay_conflict_and_owner_only_read():
    app, codec = app_and_codec()
    alice = {"Authorization": f"Bearer {codec.issue('alice')}"}
    bob = {"Authorization": f"Bearer {codec.issue('bob')}"}
    headers = {**alice, "Idempotency-Key": "create-note-001"}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        created = await client.post("/api/v1/notes", json={"text": " first note "}, headers=headers)
        note = created.json()
        replay = await client.post("/api/v1/notes", json={"text": "first note"}, headers=headers)
        conflict = await client.post("/api/v1/notes", json={"text": "different"}, headers=headers)
        own_read = await client.get(f"/api/v1/notes/{note['id']}", headers=alice)
        foreign_read = await client.get(f"/api/v1/notes/{note['id']}", headers=bob)
    assert created.status_code == 201 and note["text"] == "first note"
    assert replay.status_code == 200 and replay.json()["id"] == note["id"]
    assert conflict.status_code == 409
    assert own_read.status_code == 200 and foreign_read.status_code == 404


@pytest.mark.asyncio
async def test_added_comments_module_is_wired_and_scoped_to_author():
    app, codec = app_and_codec()
    alice = {"Authorization": f"Bearer {codec.issue('alice')}"}
    bob = {"Authorization": f"Bearer {codec.issue('bob')}"}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        created = await client.post("/api/v1/comments", json={"text": " A comment "}, headers=alice)
        comment_id = created.json()["id"]
        own_read = await client.get(f"/api/v1/comments/{comment_id}", headers=alice)
        foreign_read = await client.get(f"/api/v1/comments/{comment_id}", headers=bob)
    assert created.status_code == 201 and created.json()["text"] == "A comment"
    assert own_read.status_code == 200 and foreign_read.status_code == 404


def test_token_verifier_rejects_expired_and_tampered_tokens():
    codec = TokenCodec(SECRET)
    expired = codec.issue("alice", now=100)
    with pytest.raises(ValueError):
        codec.verify(expired, now=1000)

    token = codec.issue("alice", now=100)
    pieces = token.split(".")
    pieces[1] = codec.issue("mallory", now=100).split(".")[1]
    with pytest.raises(ValueError):
        codec.verify(".".join(pieces), now=101)

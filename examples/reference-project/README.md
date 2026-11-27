# Reference project: notes API + Redis Streams worker

A deliberately small, runnable companion to the skills. It shows a sequence rather than a code generator: start with a FastAPI app factory and architecture checks, add the `notes` and `comments` modules, enforce owner-only reads and stable idempotency keys, then add an independently deployable Redis Streams worker. The sample uses in-memory repositories to keep the API tests deterministic; they are demonstrations, not persistence adapters for production.

## Run the API

Use Python 3.11 or later. From this directory:

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
export APP_TOKEN_SECRET="$(python -c 'import secrets; print(secrets.token_hex(32))')"
uvicorn reference_app.api:create_app --factory --app-dir src --reload
```

The application refuses to start when the HMAC secret is shorter than 32 bytes. The tiny bearer-token codec exists only to make the example runnable. A real service should use its organization's vetted identity provider, key management, revocation/rotation, and authorization policy. Do not use the example token issuer as a production identity system.

Create a demo token in a second shell (with the same secret):

```bash
PYTHONPATH=src APP_TOKEN_SECRET="$APP_TOKEN_SECRET" python - <<'PY'
import os
from reference_app.platform.auth import TokenCodec
print(TokenCodec(os.environ['APP_TOKEN_SECRET'].encode()).issue('alice'))
PY
```

Use that token as `Authorization: Bearer <token>`. Create a note with `POST /api/v1/notes`, a JSON body such as `{"text":"hello"}`, and an `Idempotency-Key` header of at least eight characters. A retry with the same key and same content returns the original note; reusing that key with different content returns 409. The in-memory example store loses data and idempotency records on restart, so it does not demonstrate durable production idempotency.

## Run checks

```bash
pytest -q
```

The unit suite covers API authentication and ownership, idempotency replay and conflict, module wiring, architectural violation detection, and worker ACK/DLQ ordering using fakes. To exercise Redis itself, start a local Redis service and run the opt-in integration test:

```bash
REDIS_TEST_URL=redis://localhost:6379/15 pytest -q -m integration
```

The Redis integration test uses a disposable stream prefix and deletes it. Never point it at production data. The reference worker helpers expose consumer-group creation, `XREADGROUP`, `XAUTOCLAIM`, and per-message ACK/DLQ handling. As always with Redis Streams, delivery is at least once: business handlers need durable idempotency, pending entries need bounded recovery, and DLQ append must succeed before ACK.

## Walkthrough and evaluation

- `notes` is the initial module created alongside the foundation.
- `comments` is the added module; the composition root wires it without importing another module's internals.
- The negative architecture test introduces an illegal adapter import in a temporary tree and proves the checker catches it.
- The endpoint test verifies that another authenticated actor cannot read the note.
- Worker tests prove success ACK, transient failure remains pending, and DLQ append precedes ACK.
- `../../evals/SCENARIOS.md` records the six repeatable agent tasks; `../../evals/RESULTS.md` records the executions and environment limitations.

## Scope limits

This is a teaching reference, not a production scaffold. It has no database, migrations, rate limiter, refresh-token flow, audit store, outbox, deployment manifest, secrets manager, or Redis process supervisor. Those omissions are explicit so the sample stays small and does not imply guarantees it does not test.

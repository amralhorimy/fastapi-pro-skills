# Worker patterns (redis.asyncio + Streams)

> Adapt names to your project's `platform/jobs` and `platform/events` (ports `JobEnqueuer`, `JobRegistry`, `EventPublisher`). These are patterns, not a drop-in implementation: configure Redis socket/command timeouts, validate schemas, and test crash points for the chosen Redis version and application stores.
>
> **Guarantee boundary:** the small enqueue example below does not implement atomic deduplication or a hard queue-capacity limit. Neither `MAXLEN` nor a `SET NX` performed separately from `XADD` provides that contract. If those guarantees are required, implement and test one Lua/function operation that checks capacity, reserves the dedup key, and appends atomically (including rollback of the reservation on rejection), or use a broker with the needed contract. The worker shows a handler timeout, but there is no end-to-end deadline covering Redis, backoff, database writes, and shutdown; those need separately configured bounds. Do not describe these guarantees as present until they are implemented.

## Enqueue (service side)
```python
# platform/redis/keys.py
def stream(name: str) -> str: return f"stream:{name}"
def dlq(name: str) -> str: return f"stream:{name}:dlq"
def job_channel(job_id: str) -> str: return f"jobs:{job_id}:events"
```
```python
async def enqueue(redis, queue: str, envelope: dict, *, maxlen: int = 10_000) -> None:
    # Illustrative best-effort bound on approximate stream length, NOT a hard
    # saturation/503 guarantee or atomic deduplication. Use a tested Lua/function
    # operation for those; surface enqueue failure for commands that must run.
    with redis_errors("queue.enqueue"):
        await redis.xadd(stream(queue), {"data": json.dumps(envelope)},
                         maxlen=maxlen, approximate=True)
```

## Consumer loop (worker side)

The following flow is intentionally explicit about durable disposition. `decode_and_validate` must parse JSON and validate the complete envelope (including a bounded integer `attempt`, identifiers, and schema version). `handle` must not return until its durable effect or terminal state is recorded. Use a separate stream per command queue/consumer contract; do not share a job stream with unrelated consumer groups.

```python
import asyncio, json, logging, random, signal
from redis.exceptions import ResponseError

log = logging.getLogger("worker")


async def ensure_group(redis, queue: str, group: str) -> None:
    try:
        await redis.xgroup_create(stream(queue), group, id="0", mkstream=True)
    except ResponseError as e:
        if "BUSYGROUP" not in str(e):
            raise


async def dead_letter_then_ack(redis, queue: str, group: str, msg_id: str,
                               raw: str, reason: str) -> None:
    # XADD must succeed before ACK. If DLQ is unavailable, leave the source
    # message pending for recovery; never acknowledge a failure without a record.
    await redis.xadd(dlq(queue), {"source_id": msg_id, "data": raw,
                                  "error": reason[:1000]})
    await redis.xack(stream(queue), group, msg_id)


async def process(redis, queue: str, group: str, consumer: str, msg_id: str,
                  fields: dict, handle, *, max_attempts: int,
                  job_timeout_s: float) -> None:
    raw = fields.get("data", "")
    try:
        # Parsing and validation are inside the message failure boundary.
        env = decode_and_validate(raw)
        bind_context(job_id=env["job_id"],
                     correlation_id=env.get("correlation_id"), worker=consumer)
    except (ValueError, TypeError, KeyError, SchemaValidationError) as exc:
        await dead_letter_then_ack(redis, queue, group, msg_id, str(raw),
                                   f"invalid_message: {exc!r}")
        return

    attempt = env["attempt"]  # validated as 1..max_attempts
    try:
        # Bounds handler execution only. Store and Redis clients also need
        # their own finite connect/read/command timeouts.
        async with asyncio.timeout(job_timeout_s):
            await handle(env)  # must persist terminal/effect state; idempotent
    except (TransientError, TimeoutError) as exc:
        if attempt >= max_attempts:
            await dead_letter_then_ack(redis, queue, group, msg_id, raw,
                                       f"attempts_exhausted: {exc!r}")
            log_event(log, "job.dead_lettered", level=logging.ERROR, attempt=attempt)
            return
        delay = min(30.0, 2.0 ** min(attempt, 5)) + random.uniform(0.0, 1.0)
        await asyncio.sleep(delay)  # bounded; included in visibility sizing
        retry_env = {**env, "attempt": attempt + 1}
        # Append retry first, ACK original second. A crash between them can
        # duplicate delivery, so handlers must be idempotent. If append fails,
        # the original remains pending and is eligible for XAUTOCLAIM.
        await redis.xadd(stream(queue), {"data": json.dumps(retry_env)})
        await redis.xack(stream(queue), group, msg_id)
        log_event(log, "job.retry_scheduled", attempt=attempt)
    except PermanentError as exc:
        await dead_letter_then_ack(redis, queue, group, msg_id, raw,
                                   f"permanent_error: {exc!r}")
        log_event(log, "job.dead_lettered", level=logging.ERROR, attempt=attempt)
    except asyncio.CancelledError:
        # Do not ACK on cancellation. Redis retains the pending entry for reclaim.
        raise
    except Exception:
        # Unknown failure is not proof that the message is permanently bad.
        # Leave pending, emit an error, and let bounded recovery retry/alert.
        log.exception("job.processing_failed_unclassified", extra={"message_id": msg_id})
        raise
    else:
        # ACK only after handle has recorded a durable outcome. For jobs that
        # means terminal status/result; for events it means durable consumer effect.
        await redis.xack(stream(queue), group, msg_id)
```

`max_attempts`, `job_timeout_s`, `concurrency`, drain timeout, and Redis client timeouts must be positive, validated settings. Bound the number of outstanding tasks to `concurrency` (do not create a semaphore backlog whose entries age while waiting). Poll/reclaim only as many entries as free slots. Configure `visibility_ms` greater than handler timeout + maximum retry delay + a measured scheduling/network margin, or renew the pending-entry lease while work is running. If work can exceed that bound, lease renewal and its failure behavior must be implemented; otherwise a healthy slow worker can be reclaimed and run concurrently.

Use `XAUTOCLAIM` on a bounded polling interval and a bounded `COUNT` (Redis 6.2+). Continue from its returned cursor when scanning a large PEL. A claimed ID reported as deleted means the stream payload has already been lost: alert and reconcile from the durable job/outbox record; it cannot be reconstructed from the PEL. Do not turn Redis/network errors into ACKs. Give all Redis calls finite client timeouts.

On SIGTERM/SIGINT, stop fetching new entries, wait at most `drain_timeout_s` for in-flight tasks, then cancel remaining tasks and leave their messages pending (no ACK) for later reclaim. Log/report the number of tasks drained and abandoned. Use a bounded blocking read (for example `BLOCK 1000`) so stop latency is finite, and ensure client close has a timeout as well. Install signal handlers only where the event loop/platform supports them. Cancellation is cooperative; a task that suppresses cancellation requires process-level termination and recovery from the PEL.

(`TransientError` is an explicitly classified retryable infrastructure/application error. Do not classify every exception as transient or permanent by default.)

## Handler skeleton: atomic claim + terminal-state guard
```python
async def handle(env: dict) -> None:
    job = await jobs.claim(env["job_id"])  # queued -> running, conditional update
    if job is None:
        # Safe to return only when a durable terminal state or a valid competing
        # lease is confirmed. A transiently unavailable status store must raise.
        if await jobs.is_terminal_or_owned_by_live_lease(env["job_id"]):
            return
        raise TransientError("job claim/state is inconclusive")
    try:
        result = await do_work(job)
        await jobs.finish(job.id, result)  # persist terminal status before return
        await publish(job.id, {"type": "done"})  # ephemeral notification, best effort
    except PermanentError as e:
        await jobs.fail(job.id, code=e.code)  # durable terminal state first
        await publish(job.id, {"type": "failed", "code": e.code})
```

A crash between claim and finish leaves `running`. A bounded sweeper must requeue only jobs whose lease/heartbeat has expired, using a conditional transition or fencing token so a stale worker cannot overwrite a newer attempt. Set the lease above the maximum work interval or renew it. If completion and external side effects cannot be made atomic, use idempotency keys and document the remaining duplicate window.

## Stream deletion, retention, and cleanup

- For a job stream dedicated to exactly one consumer group, `XDEL` an entry only after its durable outcome exists and it has been ACKed by that group. Cleanup may lag; a crash after ACK but before `XDEL` leaves harmless retained data. Never delete an entry still pending.
- For an event stream with independent groups, **never `XDEL` per consumer completion**. Acknowledging one group says nothing about the others. `MAXLEN`/`XTRIM` can still remove entries unread by a slow group; approximate trimming is not a correctness-safe substitute for per-group acknowledgement.
- Choose and document event retention from replay requirements and the maximum supported consumer lag; monitor each group's pending count/lag and alert before the retention horizon. If every group must receive every event, coordinate a retention watermark across all required groups or archive to durable storage before trimming. For unbounded replay, use separate streams or durable per-consumer storage. Redis deletion of a stream key is not a safe cleanup operation while any consumer depends on it.

## Publish progress
```python
async def publish(redis, job_id: str, event: dict) -> None:
    with redis_errors("jobs.publish"):
        await redis.publish(job_channel(job_id), json.dumps(event))
```

Pub/sub is ephemeral: a publish failure or disconnected subscriber can lose progress/final notifications. Persist status/result first; clients can recover by rereading it. If event delivery itself is required for correctness (billing, reputation, audit, cross-service workflow), write the state change and an outbox row in one database transaction, then relay/retry the outbox idempotently. Do not rely on “publish after write” as an atomic operation.

## SSE endpoint (subscribe -> read state -> relay)
```python
def sse(event: str, data: dict, id_: int | None = None) -> str:
    return (f"id: {id_}\n" if id_ is not None else "") + f"event: {event}\ndata: {json.dumps(data)}\n\n"

@router.get("/jobs/{job_id}/events")
async def job_events(job_id: str, request: Request, user=Depends(current_user), svc=Depends(get_job_service)):
    job = await svc.get_for_user(user.id, job_id)  # 404/403 handled by AppError
    redis = request.app.state.redis

    async def stream():
        pubsub = redis.pubsub()
        await pubsub.subscribe(job_channel(job_id))  # subscribe FIRST
        try:
            current = await svc.get_for_user(user.id, job_id)  # then read state
            yield sse("state", {"status": current.status})
            if current.status in TERMINAL:
                return
            while True:
                if await request.is_disconnected():
                    return
                msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=15)
                if msg is None:
                    yield ": keepalive\n\n"
                    continue
                payload = json.loads(msg["data"])
                yield sse(payload["type"], payload)
                if payload["type"] in ("done", "failed"):
                    return
        finally:
            # Put finite timeouts around unsubscribe/close in production.
            await pubsub.unsubscribe(job_channel(job_id))
            await pubsub.aclose()

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
```

The state reread closes the subscribe/read race for durable state, but pub/sub remains lossy; clients needing reliable replay should consume persisted events with IDs/cursors, not assume SSE notification delivery.

## Token streaming in the worker
```python
async def generate(job, llm):
    parts: list[str] = []
    seq = 0
    async for token in llm.stream(job.prompt):
        parts.append(token); seq += 1
        await publish(redis, job.id, {"type": "token", "seq": seq, "text": token})
    text = "".join(parts)
    await jobs.finish(job.id, {"text": text})  # persist ONCE, then announce
    await publish(redis, job.id, {"type": "done", "seq": seq + 1})
```

Bound model-call duration, token/frame size, accumulated result size, and executor/process lifetime separately. Heavy blocking inference (e.g. llama.cpp bindings) runs in a thread/process executor and pushes chunks through a bounded `asyncio.Queue` so a slow subscriber cannot cause unbounded memory growth. Persist final output before publishing `done`.

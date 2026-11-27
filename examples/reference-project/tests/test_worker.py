import pytest

from reference_app.worker import (
    PermanentMessageError,
    claim_stale_batch,
    ensure_consumer_group,
    process_entry,
    process_new_batch,
)


class FakeRedis:
    def __init__(self):
        self.calls = []
        self.new_messages = []
        self.claim_response = ("0-0", [])
        self.fail_dlq = False

    async def xgroup_create(self, **kwargs):
        self.calls.append(("xgroup_create", kwargs))
        if any(name == "xgroup_create" for name, _ in self.calls[:-1]):
            raise RuntimeError("BUSYGROUP Consumer Group name already exists")

    async def xreadgroup(self, **kwargs):
        self.calls.append(("xreadgroup", kwargs))
        stream_name = next(iter(kwargs["streams"]))
        return [(stream_name, self.new_messages)] if self.new_messages else []

    async def xautoclaim(self, **kwargs):
        self.calls.append(("xautoclaim", kwargs))
        return self.claim_response

    async def xadd(self, stream, fields):
        self.calls.append(("xadd", {"stream": stream, "fields": fields}))
        if self.fail_dlq:
            raise RuntimeError("Redis unavailable")
        return "9-0"

    async def xack(self, stream, group, message_id):
        self.calls.append(("xack", {"stream": stream, "group": group, "id": message_id}))
        return 1


@pytest.mark.asyncio
async def test_consumer_group_duplicate_is_the_only_ignored_creation_error():
    redis = FakeRedis()
    await ensure_consumer_group(redis, "jobs", "workers")
    await ensure_consumer_group(redis, "jobs", "workers")
    redis.calls.clear()

    class Broken:
        async def xgroup_create(self, **kwargs):
            raise RuntimeError("connection refused")

    with pytest.raises(RuntimeError, match="connection refused"):
        await ensure_consumer_group(Broken(), "jobs", "workers")


@pytest.mark.asyncio
async def test_new_batch_uses_consumer_group_and_acks_only_after_success():
    redis = FakeRedis()
    redis.new_messages = [("1-0", {"kind": "ok"})]
    handled = []

    async def handler(fields):
        handled.append(fields["kind"])

    results = await process_new_batch(redis, stream="jobs", group="workers", consumer="w1",
                                      dlq_stream="jobs:dead", handler=handler)
    assert results == ["acked"] and handled == ["ok"]
    assert redis.calls[0][0] == "xreadgroup"
    assert redis.calls[0][1]["streams"] == {"jobs": ">"}
    assert [name for name, _ in redis.calls].index("xack") > [name for name, _ in redis.calls].index("xreadgroup")


@pytest.mark.asyncio
async def test_transient_failure_stays_pending_until_delivery_bound():
    redis = FakeRedis()

    async def handler(_fields):
        raise RuntimeError("private exception detail")

    result = await process_entry(redis, stream="jobs", group="workers", dlq_stream="jobs:dead",
                                 message_id="1-0", fields={"kind": "retry"}, handler=handler,
                                 deliveries=2, max_deliveries=3)
    assert result == "pending"
    assert not any(name in {"xadd", "xack"} for name, _ in redis.calls)

    result = await process_entry(redis, stream="jobs", group="workers", dlq_stream="jobs:dead",
                                 message_id="1-0", fields={"kind": "retry"}, handler=handler,
                                 deliveries=3, max_deliveries=3)
    assert result == "dead-lettered"
    assert [name for name, _ in redis.calls[-2:]] == ["xadd", "xack"]
    assert "private exception detail" not in str(redis.calls)


@pytest.mark.asyncio
async def test_permanent_failure_is_dead_lettered_before_ack():
    redis = FakeRedis()

    async def handler(_fields):
        raise PermanentMessageError("do not include this detail in the DLQ")

    result = await process_entry(redis, stream="jobs", group="workers", dlq_stream="jobs:dead",
                                 message_id="1-0", fields={"kind": "bad"}, handler=handler,
                                 deliveries=1)
    assert result == "dead-lettered"
    assert [name for name, _ in redis.calls] == ["xadd", "xack"]
    assert redis.calls[0][1]["fields"]["failure_code"] == "INVALID_MESSAGE"
    assert "do not include" not in str(redis.calls)


@pytest.mark.asyncio
async def test_dlq_failure_prevents_ack_and_stale_entries_use_xautoclaim():
    redis = FakeRedis()
    redis.fail_dlq = True

    async def permanent(_fields):
        raise PermanentMessageError

    with pytest.raises(RuntimeError, match="Redis unavailable"):
        await process_entry(redis, stream="jobs", group="workers", dlq_stream="jobs:dead",
                             message_id="1-0", fields={}, handler=permanent, deliveries=1)
    assert not any(name == "xack" for name, _ in redis.calls)

    redis = FakeRedis()
    redis.claim_response = ("2-0", [("1-0", {"kind": "stale"})])
    cursor, claimed = await claim_stale_batch(redis, stream="jobs", group="workers", consumer="w2",
                                              min_idle_ms=10)
    assert cursor == "2-0" and claimed[0][0] == "1-0"
    assert redis.calls[0][0] == "xautoclaim"

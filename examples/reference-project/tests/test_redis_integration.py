import os
import uuid

import pytest

from reference_app.worker import ensure_consumer_group, process_entry, read_new_batch

pytestmark = [pytest.mark.integration, pytest.mark.skipif(not os.getenv("REDIS_TEST_URL"), reason="set REDIS_TEST_URL to run Redis integration")]


@pytest.mark.asyncio
async def test_real_redis_consumer_group_acknowledges_after_handler():
    redis = pytest.importorskip("redis.asyncio")
    client = redis.from_url(os.environ["REDIS_TEST_URL"], decode_responses=True)
    prefix = f"fastapi-skills-test:{uuid.uuid4().hex}"
    stream, group, dlq = f"{prefix}:jobs", f"{prefix}:workers", f"{prefix}:dead"
    try:
        await client.xadd(stream, {"payload": "safe"})
        await ensure_consumer_group(client, stream, group)
        entries = await read_new_batch(client, stream=stream, group=group, consumer="test-worker")
        assert len(entries) == 1
        message_id, fields = entries[0]
        seen = []

        async def handler(data):
            seen.append(data["payload"])

        await process_entry(client, stream=stream, group=group, dlq_stream=dlq,
                            message_id=message_id, fields=fields, handler=handler, deliveries=1)
        pending = await client.xpending(stream, group)
        assert seen == ["safe"] and pending["pending"] == 0
    finally:
        await client.delete(stream, dlq)
        await client.aclose()

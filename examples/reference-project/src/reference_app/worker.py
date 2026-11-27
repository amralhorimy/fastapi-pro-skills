"""Small Redis Streams worker primitives with explicit at-least-once semantics."""
from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from typing import Any

MessageHandler = Callable[[Mapping[str, str]], Awaitable[None]]


class PermanentMessageError(Exception):
    """A payload is invalid or cannot succeed; its static code is safe for the DLQ."""

    code = "INVALID_MESSAGE"


async def ensure_consumer_group(client: Any, stream: str, group: str) -> None:
    try:
        await client.xgroup_create(name=stream, groupname=group, id="0", mkstream=True)
    except Exception as exc:
        # Redis responds with BUSYGROUP only when the requested group already exists.
        if "BUSYGROUP" not in str(exc):
            raise


async def read_new_batch(client: Any, *, stream: str, group: str, consumer: str,
                         count: int = 10, block_ms: int = 1000) -> list[tuple[str, Mapping[str, str]]]:
    if not 1 <= count <= 100 or not 1 <= block_ms <= 30_000:
        raise ValueError("count or block_ms outside the configured bound")
    response = await client.xreadgroup(groupname=group, consumername=consumer,
                                       streams={stream: ">"}, count=count, block=block_ms)
    return [(message_id, fields) for _stream_name, messages in (response or [])
            for message_id, fields in messages]


async def claim_stale_batch(client: Any, *, stream: str, group: str, consumer: str,
                            min_idle_ms: int, start_id: str = "0-0", count: int = 10
                            ) -> tuple[str, list[tuple[str, Mapping[str, str]]]]:
    if min_idle_ms < 1 or not 1 <= count <= 100:
        raise ValueError("invalid claim bounds")
    response = await client.xautoclaim(name=stream, groupname=group, consumername=consumer,
                                       min_idle_time=min_idle_ms, start_id=start_id, count=count)
    # Redis 6.2 returns cursor + messages; newer versions may append deleted IDs.
    cursor, messages = response[0], response[1]
    return cursor, list(messages)


async def process_entry(client: Any, *, stream: str, group: str, dlq_stream: str,
                        message_id: str, fields: Mapping[str, str], handler: MessageHandler,
                        deliveries: int, max_deliveries: int = 5) -> str:
    """ACK only after success or durable DLQ append; cancellation remains pending."""
    if deliveries < 1 or not 1 <= max_deliveries <= 100:
        raise ValueError("invalid delivery count")
    try:
        await handler(fields)
    except PermanentMessageError as exc:
        await client.xadd(dlq_stream, {"original_id": message_id, "failure_code": exc.code,
                                       **{str(k): str(v) for k, v in fields.items()}})
        await client.xack(stream, group, message_id)
        return "dead-lettered"
    except Exception:
        if deliveries < max_deliveries:
            return "pending"
        await client.xadd(dlq_stream, {"original_id": message_id, "failure_code": "DELIVERY_EXHAUSTED",
                                       **{str(k): str(v) for k, v in fields.items()}})
        await client.xack(stream, group, message_id)
        return "dead-lettered"
    await client.xack(stream, group, message_id)
    return "acked"


async def process_new_batch(client: Any, *, stream: str, group: str, consumer: str,
                            dlq_stream: str, handler: MessageHandler, count: int = 10,
                            block_ms: int = 1000, max_deliveries: int = 5) -> list[str]:
    entries = await read_new_batch(client, stream=stream, group=group, consumer=consumer,
                                   count=count, block_ms=block_ms)
    return [await process_entry(client, stream=stream, group=group, dlq_stream=dlq_stream,
                                message_id=message_id, fields=fields, handler=handler,
                                deliveries=1, max_deliveries=max_deliveries)
            for message_id, fields in entries]

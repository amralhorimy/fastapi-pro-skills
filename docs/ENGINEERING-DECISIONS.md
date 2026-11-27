# Engineering decisions behind the workflow

This project is an engineering workflow for building production-oriented FastAPI backends with AI agents. The skills make trade-offs explicit; they do not prescribe one architecture for every service. Record the decision, constraints, rejected alternative, operational consequence, and a test or metric that would trigger reconsideration.

## Modular monolith before microservices

Start with a modular monolith when one team can deploy and operate the product as one unit and its modules share a transaction boundary. Enforce module ownership and import boundaries so the code can later be split without pretending that process boundaries are free. Choose microservices when independent scaling, release cadence, security boundaries, or team ownership outweigh the costs of network failure, distributed data ownership, observability, and deployment coordination. A module directory alone is not a service boundary; a separately deployable service needs an API or event contract and an explicit data-ownership rule.

## Redis Streams versus FastAPI BackgroundTasks

Use `BackgroundTasks` for short, bounded, best-effort work whose loss on process restart is acceptable and whose result is not a durable business obligation. Use a durable queue or Redis Streams when work must survive process restarts, needs independent worker capacity, retries, consumer groups, or operational visibility. Streams provide at-least-once delivery: handlers must be idempotent, pending entries need bounded recovery, and a poison message must be durably recorded before acknowledgement. Prefer a transactional outbox when losing an event after a database write would violate a business invariant. A queue's existence does not by itself provide exactly-once execution or a hard capacity limit.

## Architecture tests

Treat architecture as executable policy. Import-layer tests catch dependency direction violations before a feature set makes them expensive to remove. Keep a negative test that inserts a deliberately forbidden import and proves the checker fails; otherwise a vacuous checker can pass forever. Test only rules the team intends to enforce and keep the test readable enough to change with the architecture.

## Duplicate processing and idempotency

Assume clients retry requests and workers redeliver messages. For an HTTP create operation, bind a validated idempotency key to the authenticated actor, operation, request fingerprint, and stored result in one atomic persistence operation. Replaying the same key and payload returns the original result; replaying it with a different payload is a conflict. For a worker, persist the business effect and deduplication marker atomically where possible, then acknowledge. A `SET NX` marker separate from a database write can still leave a crash window; state exactly which failure windows remain.

## Audit integrity

An audit record should identify the actor, action, target, outcome, timestamp, request/correlation ID, and the change or a privacy-safe reference to it. Restrict write and read access, define retention, and make failure policy explicit: if the record is compliance-critical, do not silently continue when durable recording fails. A keyed hash chain can make later alteration detectable only if the key is protected, ordering is serialized, checkpoints are retained outside the writable log, and verification is routinely run. A hash chain is not a substitute for access controls, backups, or independent retention, and key rotation requires a documented verification strategy.

## How to write an ADR

Use `docs/adr/` in the application being built. Keep each record focused: context, decision, alternatives, consequences, validation, and conditions for revisiting it. These examples are starting points, not an endorsement of a particular vendor or deployment topology.

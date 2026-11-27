# Backend project rules (drop into the project root as CLAUDE.md or AGENTS.md)

This project follows the `fastapi-pro-skills` workflow. For planning, building, extending, reviewing or documenting backend
code, use the matching `fastapi-*` skill (start with `fastapi-pro-workflow`).

## Architecture (Profile A: hexagonal modular monolith)
- `src/<pkg>/{modules,platform,shared,entrypoints}`; each module = `domain / application / adapters`.
- Imports point inward only: adapters -> application -> domain. Domain/application: stdlib + shared + own module only.
- Modules never import each other: events, or a port the consumer owns + bridge in `entrypoints/bridges.py`.
- One use case per file (Command + Handler). Rules live in entities. Ports are `Protocol`s. Routes are thin.
- Every infrastructure technology has `errors.py` + a guard decorator; adapters wear it.
- Central errors: `DomainError` taxonomy -> one classifier -> log path + RFC 9457 client path. Unique codes in `docs/errors.md`.
- Correlation id + actor on every log line; JSON logs with redaction; propagate the id into jobs/events.
- Settings typed; `production_problems()` refuses unsafe production start; essential indexes stop startup.
- Slow/retried work -> Redis Streams worker (own entrypoint/container); events best-effort, handlers idempotent, counters recounted.

## Always
- Agree scope first; list out-of-scope; split big work into phases. Decide guided vs delivery mode.
- Build inside-out: domain -> use case -> fake tests -> adapter + integration test -> route -> wiring -> docs.
- Add new modules to all import-linter contract lists. Write an ADR when rejecting a real alternative.
- Run `make check` (and integration tests for adapters) and report real output, including what was **not** verified.
- Be honest about gaps and risks, ranked by severity. Never claim more than was run.

## Project specifics (fill in)
- Package name / purpose:
- Stack versions:
- Run / test: `make up`, `make check`, `make test-integration`
- Default delivery mode: guided | delivery
- Current phase / next stage:

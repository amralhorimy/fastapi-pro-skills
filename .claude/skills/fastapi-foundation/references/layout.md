# Profile A layout (hexagonal modular monolith)

The Python package is `app` under `src/app/`; retain that import path consistently throughout the project.

```
project/
├── src/app/                           # canonical import package: app.*
│   ├── modules/                        # one folder per business capability
│   │   └── <module>/
│   │       ├── domain/                 # PURE: stdlib + shared only
│   │       │   ├── entities.py         # frozen dataclasses with rules (Entity.create(...), can_x_by(...))
│   │       │   ├── value_objects.py    # small pure functions/types with rules (slugify, normalize_*)
│   │       │   ├── errors.py           # DomainError subclasses: code + default_detail
│   │       │   └── ports.py            # Protocols: what this module needs from the outside
│   │       ├── application/            # PURE: use cases
│   │       │   ├── commands/           # one use case per file: Command dataclass + CommandHandler
│   │       │   └── queries/            # get_*.py + views.py (what is returned) + readers.py (read ports)
│   │       └── adapters/               # impure: frameworks and drivers live here
│   │           ├── http/               # routes.py (thin) schemas.py (DTOs: from_entity/to_command) deps.py
│   │           ├── persistence/        # mongo_*_repository.py mongo_*_reader.py mappers.py indexes.py
│   │           ├── jobs/ ws/ push/ realtime/ dispatch/   # as needed
│   │           └── wiring.py           # optional: builds handlers for workers/other entrypoints
│   ├── platform/                       # infrastructure, never imports modules
│   │   ├── settings.py  startup.py  context.py  logging.py  redaction.py  ids.py  tasks.py  translation.py
│   │   ├── mongo/   (client.py errors.py indexes.py ids.py transaction.py views.py)
│   │   ├── redis/   (client.py errors.py pubsub.py rate_limit.py)
│   │   ├── storage/ (minio_storage.py errors.py)      auth/ (firebase.py errors.py)
│   │   ├── jobs/    (port.py models.py codec.py limiter.py manager.py redis_stream.py worker.py errors.py)
│   │   ├── events/  (redis_event_stream.py stream_consumer.py)
│   │   ├── errors/  (classify.py reporting.py problem.py http.py ws.py)
│   │   ├── http/    (middleware.py access_log.py auth.py rate_limit.py metrics_*.py security_watch.py client.py)
│   │   ├── metrics/ security/ telemetry/ llm/ embedding/ messaging/ ...   # per technology
│   ├── shared/                         # stdlib only: clock.py ids.py errors.py events.py permissions.py
│   └── entrypoints/                    # COMPOSITION ROOT: the only code that knows everything
│       ├── api.py                      # create_app(), lifespan, mounts routers, builds app.state
│       ├── worker.py  llm_worker.py  event_consumers.py ...   # one per process type
│       ├── bridges.py                  # implements ports owned by module A using module B
│       ├── <feature>_wiring.py         # build_<feature>_wiring(...) used by api AND integration tests
│       ├── debug.py (only if DEBUG_MODE)  admin_cli.py  recount.py ...
├── tests/
│   ├── architecture/ (test_layers.py + policy tests per phase)
│   ├── unit/<module>/   integration/ (marker: real Mongo/Redis)   fakes.py  helpers.py  conftest.py
├── labs/                               # runnable scenarios, benchmarks, load scripts (README.md inside)
├── postman/                            # collections + environment per phase
├── deploy/ (nginx/nginx.conf, monitoring/{prometheus.yml,loki.yml,alloy/})
├── docs/ (adr/, modules/, errors.md, ops-notes.txt)   ARCHITECTURE.md
├── secrets/ (git-ignored; local development only)
├── Dockerfile                         # repository root; installs the src/app package
├── docker-compose.yml                 # local development only; never a production deployment recipe
└── pyproject.toml  Makefile  .env.example  README.md
```

Use `app` consistently as the Python import package (`src/app`, `app.entrypoints.api`, and `app` in
`pyproject.toml`/import-linter); install the project and development tools with `python -m pip install -e ".[dev]"`.
Keep the Docker build context at the repository root and refer to the root
`Dockerfile`; do not add an alternate Dockerfile under `deploy/`. The Compose example is isolated local development only:
put generated credentials in a Git-ignored `.env` (never in Compose or committed files), do not publish dependency
ports, and do not use this file as a production configuration. Production must terminate TLS at a trusted edge and
configure the application to accept forwarded headers only from explicitly trusted proxy IPs/networks; never trust
arbitrary forwarded headers from clients.

## Layer rules (the contract)

| Layer | May import | Must not |
|---|---|---|
| `shared` | stdlib only | anything else |
| `domain` | stdlib, `shared`, own domain | frameworks, drivers, `platform`, other modules |
| `application` | stdlib, `shared`, own domain + application | HTTP, Mongo, `platform`, adapters |
| `adapters` | anything except **other modules' code** | business rules |
| `platform` | its own code, third-party | `modules`, `entrypoints` |
| `entrypoints` | everything | logic (composition only) |
| modules among themselves | nothing | importing each other, ever |

## How modules cooperate

1. **Events**: a module emits one event after a successful write (`EventEmitter`); consumers elsewhere react.
2. **Ports owned by the consumer**: `comments` defines `PostLookup(Protocol)` in *its* `ports.py`; the real
   implementation, which reads the posts module, is built in `entrypoints/bridges.py`. Result: `comments`
   never imports `posts`, and each module keeps its **own read model** of what it needs (`PostRef`).
3. Shared vocabulary that truly belongs to everyone (event types, error taxonomy, clock, ids, permissions)
   lives in `shared/` as stdlib-only code.

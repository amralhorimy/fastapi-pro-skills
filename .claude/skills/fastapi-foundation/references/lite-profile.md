# Profile B - Lite (service/repo) for small or showcase projects

Derived from a small teaching/portfolio project (temporary file sharing used MinIO + Mongo + Redis + workers + SSE + Nginx).
Keep the same safety discipline as Profile A, but include only the infrastructure the actual feature requires; these components
are examples, not prerequisites for every lite project.

```
project/
├── src/app/                       # canonical import package: app.*
│   ├── main.py                    # create_app(): settings, lifespan, middleware, handlers, routers
│   ├── container.py               # builds long-lived objects (clients, services) once
│   ├── deps.py                    # FastAPI dependencies that read from the container
│   ├── modules/<m>/               # routes.py  service.py  repo.py  schemas.py  errors.py (+ domain.py / policy.py)
│   │   └── ...                    # events/ and downloads/ show modules that have no repo
│   ├── platform/
│   │   ├── mongo|redis|minio/     # client.py, errors.py (+ indexes.py, keys.py, scripts.py, jobs.py, events.py)
│   │   └── shared/                # config.py, clock.py, errors.py, handlers.py, logging.py, middleware.py, etc.
│   └── workers/
│       ├── runtime.py             # shared worker loop: signals, graceful stop, retry
│       └── <worker>/              # __main__.py + handler.py; one folder per worker type
├── labs/                          # e2e_smoke.py, race_lab.py (+ small CLI)
├── tests/{unit,api}/
├── deploy/nginx/
├── docs/{en,ar}/{ARCHITECTURE,API,DECISIONS,LEARNING_PATH}.md
├── Dockerfile                     # repository root, installs src/app
├── docker-compose.yml             # repository root, local development only
└── pyproject.toml  Makefile  .env.example  README.md
```

The package is `src/app` in both profiles; the worker files above are `src/app/workers/` and run as
`app.workers.<worker>`. Use the repository-root `Dockerfile` and `docker-compose.yml` paths from Profile A; Compose is
for local development only, uses generated secrets in a Git-ignored `.env`, and is not a production deployment recipe.
Both profiles expose `/healthz` (process liveness) and `/readyz` (dependency readiness). Production requires TLS at a
trusted edge and explicit trusted-proxy configuration for forwarded headers.

## What stays identical to Profile A
Typed settings; pyright as the sole type checker; one error taxonomy with codes + central handlers; `errors.py` per infrastructure technology;
correlation id + structured logs; unique indexes for uniqueness; Redis Streams workers with idempotent handlers;
separate worker containers; Nginx rate limits; labs for races; bilingual docs; honest limitations.

## What is lighter
- `route -> service -> repo` layering **by convention** (no import-linter). Pure rules go in `domain.py`/`policy.py`
  so they stay unit-testable without I/O.
- Services take their repo/clients through the container instead of ports + fakes everywhere.
- Fewer docs: one ARCHITECTURE, one DECISIONS (ADR list), a learning path for beginners.
- The foundation's sample Compose Mongo service is standalone development infrastructure, not a transaction-ready replica set;
  if multi-document transactions are required, configure and test a replica-set profile with authentication and initialization.

## Graduation path to Profile A (when to do it)
Trigger: more than ~5 modules, a second developer, a module imported by another, or logic leaking into routes.
1. Add `tests/architecture` + import-linter first (so the move is guarded).
2. Move one module at a time: `service.py` -> `application/commands|queries/*`, rules -> `domain/entities.py`,
   `repo.py` -> port in `domain/ports.py` + `adapters/persistence/mongo_*_repository.py`, `routes.py` -> `adapters/http/`.
3. Replace cross-module imports with events or consumer-owned ports + `entrypoints/bridges.py`.
4. Keep a **migration map** (old path -> new path) in ARCHITECTURE.md while you move.

# Foundation templates (Profile A)

Use the canonical package `app` under `src/app/`; imports, Docker, Compose and CI below use that layout consistently.

## pyproject.toml - tools and architecture contracts
```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "app"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = ["fastapi", "uvicorn[standard]", "pymongo", "redis", "minio"]

[tool.hatch.build.targets.wheel]
packages = ["src/app"]

[project.optional-dependencies]
dev = ["ruff", "pyright", "import-linter", "pytest", "pytest-asyncio"]

[tool.pytest.ini_options]
pythonpath = ["src", "."]
testpaths = ["tests"]
asyncio_mode = "auto"
markers = ["integration: needs real Mongo/Redis; run with `make test-integration`"]
addopts = "-m 'not integration'"

[tool.ruff]
line-length = 100
target-version = "py312"
src = ["src", "tests"]
[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "ASYNC", "TID"]
ignore = ["E501"]
[tool.ruff.lint.flake8-tidy-imports]
ban-relative-imports = "all"          # absolute imports only
[tool.ruff.lint.isort]
known-first-party = ["app", "tests"]

[tool.pyright]
include = ["src"]
extraPaths = ["src"]
typeCheckingMode = "standard"

# --- Architecture rules: `make arch`; tests/architecture mirrors them as a fast safety net ---
[tool.importlinter]
root_package = "app"
include_external_packages = true

[[tool.importlinter.contracts]]
name = "Inside each module: adapters -> application -> domain"
type = "layers"
layers = ["adapters", "application", "domain"]
containers = ["app.modules.posts", "app.modules.comments"]      # list EVERY module

[[tool.importlinter.contracts]]
name = "Domain and application are framework-free and platform-free"
type = "forbidden"
source_modules = [
  "app.modules.posts.domain", "app.modules.posts.application",
  "app.modules.comments.domain", "app.modules.comments.application",
]
forbidden_modules = ["fastapi", "starlette", "pydantic", "pymongo", "bson", "redis", "minio",
                     "firebase_admin", "app.platform", "app.entrypoints"]

[[tool.importlinter.contracts]]
name = "Modules are independent of each other"
type = "independence"
modules = ["app.modules.posts", "app.modules.comments"]          # list EVERY module

[[tool.importlinter.contracts]]
name = "Platform and shared never know the modules"
type = "forbidden"
source_modules = ["app.platform", "app.shared"]
forbidden_modules = ["app.modules", "app.entrypoints"]
```
**Adding a module = add it to all three lists.** (A module missing from the independence contract once let an
illegal import pass unnoticed - keep a test that every module directory appears in the contracts.)

## Makefile
```make
.PHONY: install up down logs test test-integration lint fmt typecheck arch check
install:           ; python -m pip install -e ".[dev]"
up:                ; docker compose -f docker-compose.yml up --build
down:              ; docker compose down
logs:              ; docker compose logs -f api
test:              ; REQUIRE_ALL_IMPORTS=1 pytest                  # fast: unit + architecture, no Docker
test-integration:  ; pytest -m integration -o addopts=""           # real Mongo+Redis (or MONGO_TEST_URL / REDIS_TEST_URL)
lint:              ; ruff check . && ruff format --check .
fmt:               ; ruff check --fix . && ruff format .
typecheck:         ; pyright
arch:              ; PYTHONPATH=src lint-imports
check: lint typecheck arch test
```

## tests/architecture/test_layers.py (stdlib-only safety net, runs in plain pytest)
```python
"""Layer rules with nothing but the standard library. Mirrors the import-linter contracts."""
from __future__ import annotations

import ast
import sys
import tempfile
import uuid
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src"
PKG = "app"
STDLIB = set(sys.stdlib_module_names)


def _files(root: Path) -> list[Path]:
    return sorted(root.rglob("*.py"))


def _imports(path: Path) -> list[tuple[str, int]]:
    found: list[tuple[str, int]] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), filename=str(path))):
        if isinstance(node, ast.Import):
            found += [(a.name, node.lineno) for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            found.append((f"<relative {node.level}>" if node.level else (node.module or ""), node.lineno))
    return found


def _locate(path: Path, root: Path) -> tuple[str, str | None, str | None]:
    parts = path.relative_to(root).parts
    return ("modules", parts[1], parts[2]) if parts[0] == "modules" and len(parts) >= 3 else (parts[0], None, None)


def _violations(root: Path = SRC / PKG) -> list[str]:
    problems: list[str] = []
    for path in _files(root):
        area, module, layer = _locate(path, root)
        rel = path.relative_to(root.parent)
        for name, line in _imports(path):
            where = f"{rel}:{line} imports '{name}'"
            top = name.split(".")[0]
            third_party = top not in STDLIB and top != PKG
            if name.startswith("<relative"):
                problems.append(f"{where} - use absolute imports"); continue
            if area == "shared" and ((top != PKG and third_party) or (top == PKG and not name.startswith(f"{PKG}.shared"))):
                problems.append(f"{where} - shared: stdlib and shared only")
            if area == "platform" and name.startswith((f"{PKG}.modules", f"{PKG}.entrypoints")):
                problems.append(f"{where} - platform must not know modules/entrypoints")
            if area != "modules":
                continue
            if name.startswith(f"{PKG}.modules."):
                if name.split(".")[2] != module:
                    problems.append(f"{where} - modules must not import each other")
                if layer == "domain" and not name.startswith(f"{PKG}.modules.{module}.domain"):
                    problems.append(f"{where} - domain may only import its own domain")
                if layer == "application" and name.startswith(f"{PKG}.modules.{module}.adapters"):
                    problems.append(f"{where} - application must not import adapters")
            if name.startswith(f"{PKG}.entrypoints"):
                problems.append(f"{where} - modules must not import entrypoints")
            if layer in {"domain", "application"}:
                if third_party:
                    problems.append(f"{where} - {layer} must be framework-free (stdlib only)")
                if name.startswith(f"{PKG}.platform"):
                    problems.append(f"{where} - {layer} must not import platform")
                if top == PKG and not (name.startswith(f"{PKG}.shared") or name.startswith(f"{PKG}.modules.{module}.")):
                    problems.append(f"{where} - {layer} may only import shared and its own module")
    return problems


def test_layer_rules_hold():
    problems = _violations()
    assert not problems, "\n" + "\n".join(problems)


def test_the_checker_actually_detects_violations():
    """Guard against a vacuous pass: a deliberately bad file must be reported."""
    with tempfile.TemporaryDirectory(prefix="app-architecture-guard-") as temporary:
        root = Path(temporary) / PKG
        bad = root / "modules" / "guard_probe" / "domain" / f"bad_{uuid.uuid4().hex}.py"
        bad.parent.mkdir(parents=True)
        with bad.open("x", encoding="utf-8") as stream:  # exclusive create; never overwrite an existing file
            stream.write("import fastapi\n")
        problems = _violations(root)
    assert any("framework-free" in p for p in problems)
```

## platform/startup.py - refuse to start unsafely
```python
from collections.abc import Mapping

class StartupError(RuntimeError):
    """A startup precondition failed (essential index, production settings...)."""

PLACEHOLDER_PREFIXES = ("change-me", "replace-this")

def production_problems(*, environment: str, debug_mode: bool,
                        secrets: Mapping[str, str | None],
                        required_secrets: Mapping[str, int],
                        push_provider: str | None = None) -> list[str]:
    """Return production blockers; pass only secrets required by enabled features and their minimum byte lengths."""
    if environment != "production":
        return []
    problems: list[str] = []
    if debug_mode:
        problems.append("DEBUG_MODE must be false in production (it exposes tracebacks and debug routes)")
    if push_provider is not None and push_provider.lower() == "log":
        problems.append("PUSH_PROVIDER=log is a development stub and cannot deliver production notifications")
    for name, min_bytes in required_secrets.items():
        if type(min_bytes) is not int or min_bytes < 1:
            problems.append(f"{name} has an invalid configured minimum byte length")
            continue
        value = secrets.get(name)
        if not value:
            problems.append(f"{name} must be set in production")
        elif value.lower().startswith(PLACEHOLDER_PREFIXES):
            problems.append(f"{name} is still the example placeholder: generate a real secret")
        elif len(value.encode("utf-8")) < min_bytes:
            problems.append(f"{name} is too short (minimum {min_bytes} bytes)")
    return problems
```
In `Settings.validate_for_runtime()` pass the secrets required by enabled features and their minimum byte lengths (use
cryptographically random values; length alone does not prove entropy), pass `push_provider`, then raise
`StartupError("; ".join(problems))`. Every enabled secret (webhook token, cursor-signing secret, audit HMAC secret,
metrics token) must be checked here and documented in `.env.example`; do not require credentials for disabled features.

## platform/mongo/indexes.py - declarative indexes with a failure policy
```python
import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any
from app.platform.startup import StartupError

logger = logging.getLogger(__name__)

@dataclass(frozen=True, slots=True)
class IndexSpec:
    keys: str | Sequence[tuple[str, int | str]]
    essential: bool = False                    # correctness depends on it (uniqueness): no index, no start
    options: Mapping[str, Any] = field(default_factory=dict)

    def describe(self) -> str:
        return self.keys if isinstance(self.keys, str) else ", ".join(f"{k}:{d}" for k, d in self.keys)

async def apply_indexes(collection: Any, specs: Sequence[IndexSpec], *, label: str) -> None:
    for spec in specs:
        try:
            await collection.create_index(spec.keys, **spec.options)
        except Exception as exc:  # startup boundary: judged by the policy below
            if spec.essential:
                raise StartupError(f"{label}: essential index ({spec.describe()}) failed: {exc}") from exc
            logger.warning("%s: performance index (%s) failed, continuing: %s", label, spec.describe(), exc)
    logger.info("%s indexes verified", label)
```
Rule: **uniqueness is enforced by a unique index, never by read-then-write** (that race is real). The adapter translates
`DuplicateKeyError` into the module's own error (`UsernameTaken`). Registration becomes one round trip instead of three.

## platform/translation.py + per-technology guard
```python
import asyncio, functools, inspect, time
from collections.abc import Awaitable, Callable
from typing import Any, TypeVar
from app.shared.errors import DependencyUnavailable, DomainError

T = TypeVar("T", bound=type)

def translate_exceptions(catch: tuple[type[BaseException], ...], factory: Callable[[BaseException], Exception], *,
                         dependency: str | None = None, observe: Callable[[str, str, float], None] | None = None):
    """Class decorator: every public async method turns driver exceptions into our taxonomy and is timed."""
    def decorate(cls: T) -> T:
        for name, attr in list(vars(cls).items()):
            if name.startswith("_") or not inspect.iscoroutinefunction(attr):
                continue
            setattr(cls, name, _wrap(attr, catch, factory, dependency, observe))
        return cls
    return decorate

def _wrap(fn, catch, factory, dependency, observe):
    @functools.wraps(fn)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        started, outcome = time.perf_counter(), "ok"
        try:
            return await fn(*args, **kwargs)
        except catch as exc:
            translated = factory(exc)
            outcome = "unavailable" if isinstance(translated, DependencyUnavailable) else "ok"
            raise translated from exc
        except DomainError:
            raise                          # a rule of ours speaking, not the dependency failing
        except asyncio.CancelledError:
            outcome = None                 # shutdown/client left: neither success nor failure
            raise
        except Exception:
            outcome = "error"
            raise
        finally:
            if observe and dependency and outcome is not None:
                observe(dependency, outcome, time.perf_counter() - started)
    return wrapper
```
```python
# platform/mongo/errors.py  (same shape for redis, storage, firebase, jobs...)
from pymongo.errors import ConnectionFailure, ExecutionTimeout
from app.platform.translation import translate_exceptions
from app.shared.errors import DependencyUnavailable

class PersistenceUnavailable(DependencyUnavailable):
    code = "DATABASE_UNAVAILABLE"
    default_detail = "Service temporarily unavailable, please retry shortly"

# ConnectionFailure covers AutoReconnect, NetworkTimeout, ServerSelectionTimeoutError, NotPrimaryError.
# Anything else (OperationFailure...) is a bug and must stay a 500.
mongo_guard = translate_exceptions((ConnectionFailure, ExecutionTimeout), lambda exc: PersistenceUnavailable(), dependency="mongo")
```
Usage: `@mongo_guard class MongoPostRepository: ...` - every public async method is protected; callers never see a driver exception.

## entrypoints/api.py - composition root
```python
from contextlib import AsyncExitStack, asynccontextmanager
from fastapi import FastAPI

def _lifespan(settings):
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        async with AsyncExitStack() as stack:        # unwinds in reverse order even if a later step fails
            redis_manager = RedisManager(settings); redis = await redis_manager.connect()
            stack.push_async_callback(redis_manager.close)
            mongo = MongoConnection(settings); stack.push_async_callback(mongo.close); await mongo.connect()
            app.state.db, app.state.redis = mongo.db, redis
            app.state.clock, app.state.ids = SystemClock(), ObjectIdGenerator()
            app.state.events = EventEmitter(RedisEventPublisher(redis), app.state.ids, app.state.clock)
            # bridges: implementations of ports a module owns, built from ANOTHER module's adapter
            app.state.comment_posts = PostCommentTargets(MongoPostReader(mongo.db["posts"]))
            await ensure_posts_indexes(mongo.db); await ensure_comments_indexes(mongo.db)   # essential ones fail startup
            yield
    return lifespan

def create_app() -> FastAPI:
    settings = get_settings()
    settings.validate_for_runtime()                  # production_problems -> StartupError
    configure_logging(settings)
    app = FastAPI(lifespan=_lifespan(settings), docs_url=None if settings.is_production else "/docs")
    app.add_middleware(RequestContextMiddleware)
    # Pure ASGI: correlation id, SSE-safe. It generates an internal ID by default. Configure
    # trusted_proxies only if the ASGI scope still exposes the verified raw proxy peer; some
    # proxy-header middleware rewrites scope.client to the forwarded client address.
    register_error_handlers(app)
    api = APIRouter(prefix="/api/users")
    api.include_router(posts_router); api.include_router(comments_router)
    app.include_router(api)
    return app
# run: uvicorn app.entrypoints.api:create_app --factory
```
Integration tests call the **same** `build_<feature>_wiring(...)` helpers the app uses, so tests exercise the real wiring.

## Dockerfile (repository root)
```dockerfile
FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /srv

FROM base AS deps
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --prefix=/install .

FROM base AS runtime
RUN useradd --create-home --uid 10001 app
COPY --from=deps /install /usr/local
USER app
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=3s --retries=5 \
  CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/healthz')" || exit 1
CMD ["uvicorn", "app.entrypoints.api:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
```
For `/readyz`, report dependency readiness separately from process liveness at `/healthz`. If enabling Uvicorn
`--proxy-headers`, set `--forwarded-allow-ips` to only the exact trusted proxy IP(s)/network; never use `*` in
production. The sample Compose network below fixes the development Nginx address so the API can trust that one proxy.

## `.env.example` and `docker-compose.yml` (local development only)
Copy `.env.example` to the Git-ignored `.env` and replace each placeholder with a locally generated value before running
Compose. Do not commit `.env`, put secrets in the Compose file, publish database/cache/object-store ports, or use this
development-only Compose file as production configuration. Production requires TLS at a trusted edge and a narrowly
configured forwarded-header trust boundary.
```dotenv
APP_SECRET=replace-this-with-a-random-local-secret
MONGO_ROOT_USERNAME=local-app
MONGO_ROOT_PASSWORD=change-me-generate-a-local-password
REDIS_PASSWORD=change-me-generate-a-local-password
MINIO_ROOT_USER=local-admin
MINIO_ROOT_PASSWORD=replace-this-with-a-random-local-password
MINIO_IMAGE_TAG=replace-with-a-tested-fixed-tag
```

```yaml
services:
  nginx:
    image: nginx:1.27-alpine
    ports: ["127.0.0.1:8080:80"] # local development only; no production TLS is configured here
    volumes: ["./deploy/nginx/nginx.conf:/etc/nginx/nginx.conf:ro"]
    depends_on: { api: { condition: service_healthy } }
    networks:
      app-net:
        ipv4_address: 172.29.0.2

  api:
    build: { context: ., dockerfile: Dockerfile }
    env_file: .env
    command: ["uvicorn", "app.entrypoints.api:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "172.29.0.2"]
    depends_on:
      mongo: { condition: service_healthy }
      redis: { condition: service_healthy }
    expose: ["8000"]
    restart: unless-stopped
    networks:
      app-net:
        ipv4_address: 172.29.0.3

  worker-example:
    build: { context: ., dockerfile: Dockerfile }
    command: ["python", "-m", "app.entrypoints.worker"]
    env_file: .env
    depends_on: { redis: { condition: service_healthy }, mongo: { condition: service_healthy } }
    restart: unless-stopped
    stop_grace_period: 30s       # lets the worker finish its current job
    networks: [app-net]

  mongo:                          # local standalone only; this sample does not support multi-document transactions
    image: mongo:7
    environment:
      MONGO_INITDB_ROOT_USERNAME: ${MONGO_ROOT_USERNAME:?Set MONGO_ROOT_USERNAME in local .env}
      MONGO_INITDB_ROOT_PASSWORD: ${MONGO_ROOT_PASSWORD:?Set MONGO_ROOT_PASSWORD in local .env}
    volumes: ["mongo_data:/data/db"]
    healthcheck: { test: ["CMD", "mongosh", "--quiet", "--eval", "db.adminCommand('ping')"], interval: 10s, timeout: 5s, retries: 5 }
    networks: [app-net]

  redis:
    image: redis:7-alpine
    environment:
      REDIS_PASSWORD: ${REDIS_PASSWORD:?Set REDIS_PASSWORD in local .env}
    command: ["sh", "-c", "redis-server --appendonly yes --requirepass \"$$REDIS_PASSWORD\""]
    volumes: ["redis_data:/data"]
    healthcheck: { test: ["CMD-SHELL", "redis-cli -a \"$$REDIS_PASSWORD\" ping | grep PONG"], interval: 10s, timeout: 3s, retries: 5 }
    networks: [app-net]

  minio:
    image: minio/minio:${MINIO_IMAGE_TAG:?Set a tested fixed MinIO image tag in local .env}
    command: server /data --console-address ":9001"
    env_file: .env
    volumes: ["minio_data:/data"]
    networks: [app-net]

volumes: { mongo_data: {}, redis_data: {}, minio_data: {} }

networks:
  app-net:
    ipam:
      config:
        - subnet: 172.29.0.0/24
```

## nginx.conf
```nginx
events {}
http {
  limit_req_zone $binary_remote_addr zone=api:10m rate=20r/s;
  limit_req_zone $binary_remote_addr zone=auth:10m rate=5r/m;
  upstream api { server api:8000; keepalive 32; }

  server {
    listen 80;                                         # development HTTP only; terminate TLS at the production edge
    server_tokens off;
    client_max_body_size 10m;                       # raise only on upload routes

    location / {
      limit_req zone=api burst=40 nodelay;
      proxy_pass http://api;
      proxy_http_version 1.1;
      proxy_set_header Connection "";
      proxy_set_header Host $host;
      proxy_set_header X-Real-IP $remote_addr;
      proxy_set_header X-Forwarded-For $remote_addr;   # do not trust a client-supplied forwarded chain
      proxy_set_header X-Forwarded-Proto $scheme;
      proxy_set_header X-Request-ID $request_id;
    }
    location /auth/ {                               # brute-force protection
      limit_req zone=auth burst=5 nodelay;
      proxy_pass http://api;
      proxy_http_version 1.1;
      proxy_set_header Connection "";
      proxy_set_header Host $host;
      proxy_set_header X-Real-IP $remote_addr;
      proxy_set_header X-Forwarded-For $remote_addr;
      proxy_set_header X-Forwarded-Proto $scheme;
      proxy_set_header X-Request-ID $request_id;
    }
    location ~ ^/.*/events$ {                       # SSE: never buffer
      proxy_pass http://api;
      proxy_http_version 1.1;
      proxy_set_header Connection "";
      proxy_set_header Host $host;
      proxy_set_header X-Real-IP $remote_addr;
      proxy_set_header X-Forwarded-For $remote_addr;
      proxy_set_header X-Forwarded-Proto $scheme;
      proxy_set_header X-Request-ID $request_id;
      proxy_buffering off;
      proxy_cache off;
      proxy_read_timeout 1h;
    }
  }
}
```

## CI (.github/workflows/ci.yml)
```yaml
name: ci
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: python -m pip install -e ".[dev]"
      - run: ruff check . && ruff format --check .
      - run: pyright src
      - run: PYTHONPATH=src lint-imports
      - run: pytest -q
```

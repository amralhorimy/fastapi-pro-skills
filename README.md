# fastapi-pro-skills

[العربية](README.ar.md) · English

**Opinionated agent skills for designing, building, and reviewing substantial FastAPI backends.**
They encode one way of working, distilled from a real production codebase (a hexagonal modular
monolith with 13 modules, Redis-Streams workers, event-driven counters, a personalised feed, an HMAC audit chain,
Prometheus/Loki monitoring) and two smaller showcase projects: plan in phases, define contracts first, build inside-out
with architecture enforced by tests, central error handling, workers and events, security and audit, observability,
evidence-based verification, and honest documentation.
These are adaptable guidance and reference examples, not a turnkey scaffold or a guarantee of production readiness or security.
Review each recommendation against your stack, threat model, and operational requirements, then run the checks for your project.

Works with **Claude Code**, **Claude.ai skills**, and any agent that reads `SKILL.md` folders
(copy the files into the agent's skills directory, or paste a skill's text as instructions).

## The skills

| Skill | Use it to |
|---|---|
| `fastapi-pro-workflow` | Entry point: working agreement, routing to the others, definition of done |
| `fastapi-phase-planning` | Split a big goal into phases/stages with acceptance checks |
| `fastapi-foundation` | Start a project: layout, settings, Docker, Nginx, health, CI |
| `fastapi-contracts-types` | Schemas, errors, events, status machines before logic |
| `fastapi-add-module` | Add one feature end to end (router/service/repository/tests) |
| `fastapi-major-feature` | System design for large features (AI, feeds, pipelines) + design doc |
| `fastapi-errors-logging` | Two-path error system, structured logs, correlation ids, audit |
| `fastapi-security` | Auth, authorization, uploads, rate limits, secrets, HTTPS, hardening |
| `fastapi-observability` | Health, metrics, tracing, alerts, runbooks |
| `fastapi-async-workers` | Queues, workers, retries, pub/sub, SSE, token streaming |
| `fastapi-testing-verification` | Fakes, API/integration tests, labs, failure drills, eval, gates |
| `fastapi-code-upgrade` | Audit and refactor existing code safely |
| `fastapi-docs-release` | README (bilingual), ADRs, CI, publish checklist |

## Install



```bash
REPOSITORY_URL='https://github.com/amralhorimy/fastapi-pro-skills'  # sample value is not a real URL
git clone "$REPOSITORY_URL" && cd fastapi-pro-skills
./scripts/install.sh              # ~/.claude/skills (all projects)
./scripts/install.sh --project    # ./.claude/skills (run inside your project)
python3 scripts/validate_skills.py
```

By default, installation keeps any skill directory that already exists and reports that it was preserved. To replace
existing skills, pass `--force`; the installer first creates a sibling backup named `<skill>.backup.<timestamp>.<pid>`
inside the destination. Unknown or repeated options are rejected. See the [usage guide](docs/USAGE.md) for details.

Optionally copy `templates/CLAUDE.md` into your project root so the agent follows the rules even without
triggering a skill.

## Use

Just talk to your agent in natural language - skills trigger on intent:

- "Start a new FastAPI backend for X" -> planning + foundation
- "Add comments and likes to the API" -> contracts + add-module
- "Design a personalised feed that is cheap to run" -> major-feature -> phases
- "Review my project and make it professional" -> code-upgrade
- "Move this LLM call to a separate worker with streaming" -> async-workers
- "Prepare this for GitHub" -> docs-release

Two delivery modes are built in: **guided** (you write the code, the agent explains and reviews) and
**delivery** (the agent writes the code). Tell it which you prefer once.

## Two profiles

- **Profile A - hexagonal modular monolith** (default): `src/<pkg>/{modules,platform,shared,entrypoints}`, each module
  `domain / application / adapters`, import-linter + AST tests enforce it.
- **Profile B - lite** (small/showcase): `src/app/modules/<m>/{routes,service,repo,...}` with only the platform services and workers the project actually needs.

```
client -> Nginx -> API (adapters/http -> application use case -> domain entity/ports -> adapters/persistence -> platform: Mongo/Redis/MinIO)
use case -> event (Redis Stream) -> consumer groups in worker containers (counters, archive, notifications, ...)
use case -> job (Redis Stream) -> worker -> result -> pub/sub -> SSE -> client
every hop: correlation id, structured logs, metrics, typed errors (one classifier, two paths)
```
Illustrative architecture only: these services are optional examples for some Profile A systems, not dependencies of this skills repository or mandatory choices for every project.

## More

- [Usage guide (Claude Code, Claude.ai, other agents)](docs/USAGE.md)
- [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [Security](SECURITY.md)

## Contributing

Skills are plain Markdown. Keep each `SKILL.md` under 500 lines, put long material in `references/`,
make descriptions specific about *when* to trigger, and run `python3 scripts/validate_skills.py`.



## License

MIT

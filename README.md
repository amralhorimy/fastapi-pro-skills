# fastapi-pro-skills

[العربية](README.ar.md) · English

**An engineering workflow for building production-oriented FastAPI backends with AI agents—not a collection of prompts.**

The 13 skills guide agents through planning, architecture, contracts, implementation, testing, security, observability, and release readiness. They draw on a production hexagonal modular monolith and smaller showcase projects. They are adaptable guidance, not a turnkey scaffold or a guarantee of production readiness or security. Review recommendations against your stack and threat model, then verify them in your own environment.

## Install

The recommended cross-agent installer is [Vercel's Skills CLI](https://github.com/vercel-labs/skills). From the project where the skills should be available:

```bash
npx skills add https://github.com/amralhorimy/fastapi-pro-skills --list
npx skills add https://github.com/amralhorimy/fastapi-pro-skills --agent claude-code --skill fastapi-pro-workflow
```

Replace `claude-code` with `codex` or `cursor` for those agents. Add more `--skill <name>` options to select additional skills. Without `--skill`, the CLI offers an interactive selection; without `-g`, it installs project-locally. Add `-g` only for a user-wide installation. The CLI requires Node.js 22.20 or later. See the [agent compatibility and test matrix](docs/AGENT-COMPATIBILITY.md) and the [usage guide](docs/USAGE.md), including GitHub Copilot instructions.

The repository's `scripts/install.sh` is a **Claude Code-specific fallback** that copies skills into `.claude/skills` or `~/.claude/skills`; it is not the cross-agent installer. Existing skill folders are preserved by default. Use `--force` to back up and replace them.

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

## How to use

Talk to your agent in natural language; skills are intended to activate on relevant tasks:

- “Start a new FastAPI backend for X” → planning + foundation
- “Add comments and likes to the API” → contracts + add-module
- “Design a personalised feed that is cheap to run” → major-feature → phases
- “Review my project and make it professional” → code-upgrade
- “Move this LLM call to a separate worker with streaming” → async-workers
- “Prepare this for GitHub” → docs-release

Choose **guided** mode (you write; the agent explains and reviews) or **delivery** mode (the agent writes) explicitly when it matters.

## Reference project and engineering examples

The runnable [reference project](examples/reference-project/README.md) demonstrates an app factory, `notes` and `comments` modules, ownership checks, idempotency, architecture tests, and Redis Streams worker helpers. Its authentication token codec is explicitly a teaching example, not production identity. The project includes deterministic fake-based tests and an opt-in real-Redis integration test.

- [Before / After refactoring walkthrough](docs/BEFORE-AFTER.md)
- [Engineering decisions and trade-offs](docs/ENGINEERING-DECISIONS.md)
- [Six practical evaluation scenarios](evals/SCENARIOS.md) and [recorded results](evals/RESULTS.md)

## Architecture profiles

- **Profile A — hexagonal modular monolith** (default): `src/<pkg>/{modules,platform,shared,entrypoints}`; each module separates `domain / application / adapters`, with import-linter and AST tests enforcing boundaries.
- **Profile B — lite** (small/showcase): `src/app/modules/<m>/{routes,service,repo,...}` with only the platform services and workers the project needs.

```text
client -> Nginx -> API (HTTP adapter -> application use case -> domain ports -> persistence adapter -> platform)
use case -> event (Redis Stream) -> consumer groups in worker containers
use case -> job (Redis Stream) -> worker -> result -> pub/sub -> SSE -> client
across hops: correlation id, structured logs, metrics, typed errors
```

This is illustrative, not a mandatory stack. Redis, Nginx, MongoDB, and other infrastructure are optional choices, not dependencies of this skills repository.

## Verification status

The repo's skill checks and reference-project test suite run in local validation and CI configuration. Installation was exercised through Skills CLI for Claude Code, Codex, Cursor, and GitHub Copilot target paths; GitHub's `gh skill` preview and Copilot installation were also tested. These checks validate discovery/installation paths, **not execution inside the Claude Code, Codex, Cursor, or Copilot agent applications**. See the compatibility matrix and evaluation results for exact scope and limitations.

## Contributing

Skills are plain Markdown. Keep each `SKILL.md` under 500 lines, put long material in `references/`, make descriptions specific about when they trigger, and run `python3 scripts/validate_skills.py`.

## License

MIT. See [LICENSE](LICENSE).

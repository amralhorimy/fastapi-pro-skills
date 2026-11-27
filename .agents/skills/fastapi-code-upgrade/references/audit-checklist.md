# Audit checklist (tick, write contextual evidence, or mark not applicable)

Use this as a prompt for investigation, not a set of presumed defects. Adapt checks to the project's tree, established architecture, deployment, database, and installed tools. A grep/AST/tool match is a lead: inspect surrounding code, callers, configuration, and behavior before treating it as a finding. Record uncertainty and checks not run.

## 1 Architecture & structure
- [ ] Identify the existing structure and fit: Profile A (domain/application/adapters) only when established or agreed; Profile B (route/service/repository) or the project's coherent alternative otherwise
- [ ] Check dependency direction with the project's existing architecture tests/tools where available; distinguish a confirmed violation from a pattern-match candidate
- [ ] Entrypoints and composition follow the current app/process setup; verify before recommending changes
- [ ] Platform clients, errors, ports, and bridges fit the chosen architecture and project conventions
- [ ] Startup preconditions (e.g. essential indexes, production settings) are proportionate to the deployment and documented

## 2 API design
- [ ] Inspect response models and input constraints on representative/current routes; note exceptions and compatibility requirements
- [ ] Check error body/codes and OpenAPI consistency in context
- [ ] Review pagination bounds, idempotency, and status codes against actual API behavior and clients
- [ ] Versioning/prefix strategy matches the existing service and rollout needs

## 3 Data layer
- [ ] Review indexes against actual query paths, workload/cardinality, and query plans (`explain`) when available; do not prescribe performance indexes from grep or convention alone
- [ ] Assess unbounded arrays/documents and TTL needs using retention and workload requirements
- [ ] Verify concurrency semantics before recommending atomic updates or transactions; use transactions only where needed
- [ ] Review stored-document schema/versioning and migration/backfill needs
- [ ] For any proposed data/schema migration or operationally significant index change, document compatibility and rollout order, backup/snapshot and its verification, staging/dry-run where feasible, monitoring, and rollback or forward-recovery steps
- [ ] Do not run a risky/destructive migration without a suitable recovery plan and explicit authorization

## 4 Async & concurrency
- [ ] Confirm blocking behavior and event-loop impact; a textual match alone is not sufficient
- [ ] Review outbound timeouts and connection pools against client/library behavior and deployment
- [ ] Assess whether heavy/retried work needs workers, idempotent handlers, or bounded queues
- [ ] Check graceful shutdown and task ownership in the actual lifecycle

## 5 Security
- [ ] Verify auth dependencies and object-level checks on non-public routes; inspect deny tests and actual route coverage
- [ ] Investigate injection, filter construction, uploads, and SSRF paths with their callers and validation context
- [ ] Review secrets handling, CORS, headers, HTTPS, and rate limits for this deployment
- [ ] Check dependency/image scanning and container privileges only with tools and deployment context that apply
- [ ] Redact credentials, tokens, personal data, and other secrets from command output, logs, diffs, screenshots, and reports; never repeat a discovered value

## 6 Reliability & observability
- [ ] Review error handling and whether errors are swallowed or deliberately classified
- [ ] Assess structured logs, request/correlation ids, and business events without exposing sensitive values
- [ ] Review live/ready health, metrics, alerts, and runbooks against operational requirements

## 7 Quality
- [ ] Use installed/project-configured type and lint tools (e.g. mypy, ruff); report unavailable or unrun checks rather than imposing tools
- [ ] Review unit/API/integration/failure-path tests and coverage in proportion to the changes
- [ ] Reproducible run setup (Docker, compose, Makefile, `.env.example`) matches actual project needs

## 8 Delivery & docs
- [ ] README, ADRs, runbook, and CI expectations match the current project
- [ ] Versioned releases and changelog follow existing practice
- [ ] Agree scope and profile before structural changes; do not automatically rebuild unused code
- [ ] Inspect and present the diff and test results for review; create a commit only if explicitly requested and authorized

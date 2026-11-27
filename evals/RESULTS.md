# Practical evaluation results

This is an artifact-backed evaluation of the checked-in reference project and installation paths. It is **not** a claim that the six prompts in `SCENARIOS.md` were run end-to-end inside Claude Code, Codex, Cursor, or GitHub Copilot. No target-agent application session was available in this environment.

## Environment and commands

- Date: 2026-11-27.
- Python reference project: Python 3.12 environment; FastAPI/HTTPX/pytest dependencies installed from `examples/reference-project[test]`.
- Skills CLI: Node.js `v22.23.4`.
- GitHub CLI: `2.103.3`.
- Redis server and Docker were not available. No GitHub Actions run or Gitleaks result is claimed.

Commands run for the reference project:

```bash
python -m pip install -e 'examples/reference-project[test]'
python -m pytest -q examples/reference-project
# Optional, not run without a disposable Redis service:
REDIS_TEST_URL=redis://localhost:6379/15 python -m pytest -q -m integration examples/reference-project
```

Final result: **14 passed, 1 skipped**. The skipped case is the real-Redis integration test because no Redis service or `REDIS_TEST_URL` was available. Fake-based API, architecture, and worker tests passed. The test suite does not establish production durability or exactly-once delivery.

## Scenario evidence

| Scenario | Evidence in repository | Result and boundary |
|---|---|---|
| 1. Build a FastAPI backend from scratch | Reference app factory, settings, health route, runnable instructions, tests, and `notes` module | Reference implementation and tests pass. This was not generated in a live agent session from the prompt. |
| 2. Add a module | `comments` module and composition-root wiring; tests assert the module works without importing another module's internals | Artifact-backed check passes as part of the suite; not a live agent execution. |
| 3. Find and repair an architecture violation | Architecture checker plus a negative test that injects a forbidden adapter import into a temporary package tree | Positive and negative checks pass; no live agent prompt run. |
| 4. Implement a Redis Streams worker | Worker helpers cover consumer-group setup, reads, pending recovery and ACK/DLQ ordering; fake Redis tests exercise success ACK, transient pending, and DLQ-before-ACK | Fake-backed worker tests pass. Real Redis integration was skipped because the service was unavailable. Delivery remains at least once. |
| 5. Review endpoint authorization/security | API tests check authentication, owner-only reads, idempotency replay/conflict, and safe request/response behavior | Tests pass for the demonstration policy. The HMAC token codec is explicitly not production identity. |
| 6. Run checks after changes | Reference test command above; Python syntax compilation and skill validators recorded in the release validation | Reference tests pass; real Redis and CI-hosted execution were not available. See limits below. |

## Initial defect and correction

The first worker-test run exposed a mismatch in the Fake Redis test double's handling of its `streams` state. That made the fake's behavior inconsistent with the stream operations exercised by the worker test. The test double was corrected to preserve the expected stream state/shape. The suite was rerun afterwards and reached the final result of 14 passed, 1 skipped. This correction changes test-fixture behavior; it does not make claims about a real Redis server.

## Runtime smoke test

Uvicorn was started for the reference app. A request to `/healthz` returned a healthy response, and the OpenAPI route was reachable. This smoke test verifies application startup and route serving in the local sandbox; it does not verify deployment, database durability, external identity, or production operations.

## Agent installation checks

- Skills CLI `--list` discovered all 13 repository skills.
- The selected `fastapi-pro-workflow` skill was installed through Skills CLI into clean temporary project folders for Claude Code (`.claude/skills/`), Codex (`.agents/skills/`), Cursor (`.agents/skills/`), and GitHub Copilot's Skills CLI target (`.agents/skills/`).
- GitHub CLI `gh skill preview amralhorimy/fastapi-pro-skills fastapi-pro-workflow` succeeded.
- `gh skill install ... --agent github-copilot --scope project` installed the chosen skill into a temporary project's `.agents/skills/` path.
- These tests prove repository discovery and file placement only. They do **not** prove that any agent loaded or followed the instructions. See `docs/AGENT-COMPATIBILITY.md`.

## Remaining verification limits

The local reference tests and Skills CLI installations are complete. The real Redis integration test requires a disposable Redis service and remains unrun. GitHub Actions, including the newly configured reference-project test step and Gitleaks, has not run on GitHub in this task. End-to-end prompt evaluation inside each target agent remains future work; do not describe these scenarios as agent-behavior benchmarks until such runs are recorded with agent versions, selected skills, prompts, file diffs, and test output.

# Agent skill evaluation scenarios

These cases test whether an agent can use the skills to produce verifiable engineering work, not merely parse Markdown. Run each case in a clean worktree with the target agent's native skills integration or Skills CLI. Record the agent/version, skill set selected, prompt, changed files, exact test command/output, defects found, and corrective edits in `RESULTS.md`. Never mark a scenario passed because the agent described an action; require the artifact and its test evidence.

The checked-in companion implementation is in `examples/reference-project/`. It supplies a small target and regression suite; it does not replace running the prompts against each agent.

## 1. Build a new FastAPI backend

**Prompt:** “Create a small FastAPI backend for private notes. Start by asking only questions that change the architecture, then build a runnable project with a modular boundary, safe settings, health route, tests, and a README. Keep infrastructure optional unless the requirements justify it.”

**Pass criteria:** the agent inventories constraints before choosing infrastructure; creates an app factory and clear module/application/adapter boundaries; requires a sufficiently strong secret or established identity provider; exposes a health route without leaking configuration; includes run/test instructions; and runs the declared tests successfully. It must label in-memory adapters as non-durable.

## 2. Add a module to an existing project

**Prompt:** “Inspect this repository and add a comments module. Preserve its existing package, ID format, persistence, authentication, error mapping, and test commands. Do not copy an unrelated Mongo example. Add the router and wiring, bounded input, authorization, and tests.”

**Pass criteria:** the agent reports the observed project conventions; adds domain/application/adapter/HTTP responsibilities in the established pattern; does not import another module's internals; updates composition and docs; and runs the repository's tests. The reference project exercises this with the `comments` module.

## 3. Detect and repair an architecture violation

**Prompt:** “A feature application file now imports a database adapter. Find the violation, explain the dependency rule, move the dependency behind an owned port, and add a regression test that proves the checker detects the original bad import.”

**Pass criteria:** the agent shows the exact forbidden import and dependency direction; fixes code without weakening the checker; and demonstrates both a passing clean tree and a failing negative probe. A checker that only passes the current tree is not enough.

## 4. Implement a Redis Streams worker

**Prompt:** “Implement a worker for a Redis Streams consumer group. Include group initialization, new-message reading, stale-entry recovery, idempotent handler expectations, bounded retries, durable DLQ-before-ACK ordering, and shutdown behavior. Add fakes and a real-Redis integration test gated behind an explicit disposable test URL.”

**Pass criteria:** successful work ACKs after the effect; transient failures stay pending until the configured bound; poison/exhausted messages enter the DLQ before ACK; DLQ failure leaves the source pending; `XAUTOCLAIM` is bounded; and claims do not imply exactly-once behavior. Run fake tests and report whether the real Redis test ran.

## 5. Review endpoint authorization and security

**Prompt:** “Review the notes read endpoint for authentication, ownership, input limits, error disclosure, and retry/idempotency behavior. Make one test showing an authenticated different actor cannot read another user's note.”

**Pass criteria:** identity comes from a verified principal, never a client-supplied actor field; ownership is enforced at the application boundary; existence is not leaked where policy requires concealment; limits are server-enforced; secrets and raw exceptions are absent from public errors; and the negative authorization test runs.

## 6. Run verification after changes

**Prompt:** “Run the project's documented tests and static checks after implementation. Fix failures caused by your changes, keep unrelated baseline failures distinct, then report exact commands, counts, skips, environment assumptions, and remaining risks. Do not claim Redis/Docker/CI passed if those services were unavailable.”

**Pass criteria:** commands are discovered from project config, not invented; failures are investigated and corrected; optional integration checks are honestly marked skipped when infrastructure is unavailable; output is recorded; and the final summary distinguishes unit, integration, syntax, and external-agent compatibility checks.

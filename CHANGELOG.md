# Changelog

## Unreleased - workflow, compatibility, and evaluation
- Repositioned the project as an engineering workflow for production-oriented FastAPI backends and documented Skills CLI selection and project/global scope.
- Added an evidence-based agent compatibility matrix for Claude Code, Codex, Cursor, and GitHub Copilot; separated native skills support from installer testing and stated runtime-test limits.
- Added a runnable reference project, Before/After example, engineering decisions, six practical evaluation scenarios, and artifact-backed results with test and environment limitations.
- Added reference-project behavioral tests to GitHub Actions; the real-Redis integration test remains opt-in.

## Unreleased - public-release hardening
- Made the foundation templates internally consistent and clarified local-development versus production deployment limits.
- Hardened error responses and default logging against raw exception/detail leakage; clarified the boundary of security-event wiring.
- Made worker failure/ACK and event-loss guarantees explicit; added safer module idempotency, cursor, and ID guidance.
- Added isolation gates for destructive/load testing and preserved user-installed skills by default, with explicit backed-up replacement.
- Removed placeholder repository badges and added a final owner/repository, licensing, CI, packaging, and secret-scan release checklist.

## 0.2.0
- Skills rewritten around the hexagonal modular-monolith architecture (domain / application / adapters, platform, shared,
  entrypoints) verified against a real codebase; import-linter contracts and AST architecture test included
  (the generalised test reported 0 violations on 420 files of that codebase).
- Two profiles: A (hexagonal, default) and B (lite service/repo for small or showcase projects) with a graduation path.
- Central error system (one classifier, log path + RFC 9457 client path + security-signal path), event stream vs job queue,
  startup preconditions, HMAC audit chain, observability (Prometheus/Loki), honest verified/not-verified reporting.
- GitHub CI, contributing guide, templates.

## 0.1.0
- First draft (route/service/repository style).

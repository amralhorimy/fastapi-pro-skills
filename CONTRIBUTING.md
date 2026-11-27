# Contributing

Skills are plain Markdown folders. Good contributions come from **real experience**: a pattern that survived production,
a bug class you keep seeing, a rule that should be enforced by a test.

## Rules

1. One skill = one folder in `skills/` with a `SKILL.md` whose frontmatter has `name` (= folder name) and `description`.
2. The **description decides when the skill triggers**: say what it does *and* the situations/words that should invoke it.
3. Keep `SKILL.md` under 500 lines; put long material and code in `references/` and link it from `SKILL.md`.
4. Explain the **why** of each rule; show a minimal code sample when the rule is subtle.
5. Be honest: state trade-offs and when *not* to apply a rule.
6. No real secrets, private project names, or personal data in examples.
7. Run `python3 scripts/validate_skills.py` before opening a PR.

## Adding a skill

Create `skills/fastapi-<topic>/SKILL.md`, add it to the tables in `README.md` and `README.ar.md`, add a line to `CHANGELOG.md`,
and add it to the routing table of `skills/fastapi-pro-workflow/SKILL.md`.

## Improving a skill

Open an issue first if the change alters a core rule (layering, error handling, worker semantics). Include the scenario that
motivated it.


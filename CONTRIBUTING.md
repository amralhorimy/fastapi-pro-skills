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

## Final release checklist

Before publishing a release, confirm all of the following:

- [ ] Set and verify the real GitHub `owner/repo`; replace placeholders and verify the canonical clone URL and repository links. Only add a status badge when its workflow URL has been confirmed.
- [ ] Verify that the license covers the skills and bundled materials, and include required third-party license notices and attribution.
- [ ] Confirm CI is enabled for the intended branches/tags and all required checks pass.
- [ ] Run skill validation, build the `.skill` package, and inspect its contents and release artifacts.
- [ ] Scan the repository and release package for secrets and private data; remove exposures and rotate any committed credentials.

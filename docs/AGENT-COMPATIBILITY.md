# Agent compatibility and installation evidence

`SKILL.md` is the shared skills format, but an installer placing files in a directory does not prove that an agent application loads or follows them. This document distinguishes native format support, documented paths, installation tests, and untested runtime behavior.

## Matrix

| Agent | Native/documented skill path | Installation route | Tested here |
|---|---|---|---|
| Claude Code | `.claude/skills/<name>/SKILL.md`; personal path `~/.claude/skills/<name>/SKILL.md` [1] | Skills CLI (`--agent claude-code`); local `scripts/install.sh` is Claude-only | Skills CLI installed `fastapi-pro-workflow` into a clean temporary project at `.claude/skills/`. Agent runtime not tested. |
| OpenAI Codex | Project `.agents/skills/<name>/SKILL.md`; user `$HOME/.agents/skills/<name>/SKILL.md` [2] | Skills CLI (`--agent codex`) | Skills CLI installed the selected skill into a clean temporary project at `.agents/skills/`. Agent runtime not tested. |
| Cursor | Project `.agents/skills/` or `.cursor/skills/`; user-level paths include `~/.agents/skills/` and `~/.cursor/skills/` [3] | Skills CLI (`--agent cursor`) | Skills CLI installed the selected skill into a clean temporary project at `.agents/skills/`. Agent runtime not tested. |
| GitHub Copilot | GitHub documents `.agents/skills/` and other surface-specific paths [4] | GitHub `gh skill` preview/install; Skills CLI (`--agent github-copilot`) is an alternative | `gh skill preview` succeeded; `gh skill install ... --agent github-copilot --scope project` installed into a clean temporary project at `.agents/skills/`. Skills CLI also installed to its Copilot target path. Copilot runtime not tested. |

The repository also ran `npx skills add https://github.com/amralhorimy/fastapi-pro-skills --list`; it discovered 13 skills. For installation commands, use the exact skill names printed by `--list` and the selected agent ID. Skills CLI is an independent discovery/installation utility; Claude Code, Codex, Cursor, and GitHub Copilot each have their own documented native skills support [1] [2] [3] [4] [5].

GitHub's `gh skill` currently requires GitHub CLI 2.90.0 or later and is in public preview. GitHub recommends previewing an unverified skill before installing it [6]. Its installation test here used a disposable temporary directory and did not modify the user's project or GitHub configuration.

## Repeat the project-scoped tests

```bash
npx skills add https://github.com/amralhorimy/fastapi-pro-skills --list
npx skills add https://github.com/amralhorimy/fastapi-pro-skills \
  --agent claude-code --skill fastapi-pro-workflow
npx skills add https://github.com/amralhorimy/fastapi-pro-skills \
  --agent codex --skill fastapi-pro-workflow
npx skills add https://github.com/amralhorimy/fastapi-pro-skills \
  --agent cursor --skill fastapi-pro-workflow
npx skills add https://github.com/amralhorimy/fastapi-pro-skills \
  --agent github-copilot --skill fastapi-pro-workflow

gh skill preview amralhorimy/fastapi-pro-skills fastapi-pro-workflow
gh skill install amralhorimy/fastapi-pro-skills fastapi-pro-workflow \
  --agent github-copilot --scope project
```

Run each install from a fresh temporary project if you are checking destinations. Review downloaded instructions before use. Do not install all skills unless you intend to enable all 13.

## Scope and limitations

- **Verified:** public repository discovery (13 skills), selected skill installation through Skills CLI for Claude Code, Codex, Cursor, and Copilot target paths, plus GitHub `gh skill` preview and project install for Copilot.
- **Not verified:** actual skill activation, instruction following, or end-to-end task completion inside Claude Code, Codex, Cursor, or Copilot apps/CLI sessions. Those agent applications were not run in this environment.
- **Not implied:** every optional skill feature works identically across agents. Supported locations can differ by product surface and can change.
- **Separate installer scope:** `scripts/install.sh` copies to Claude Code locations only. It is not evidence of compatibility with other agents.
- **Security:** skills are instructions and may include scripts. Inspect the contents and use them according to your repository's security review process.

## References

[1]: https://code.claude.com/docs/en/skills "Claude Code skills documentation"
[2]: https://developers.openai.com/codex/build-skills "OpenAI Codex build skills documentation"
[3]: https://cursor.com/docs/skills "Cursor Agent Skills documentation"
[4]: https://docs.github.com/en/copilot/concepts/customizations/agent-skills "GitHub Copilot Agent Skills overview"
[5]: https://github.com/vercel-labs/skills/blob/main/docs/agents.md "Vercel Skills CLI supported agents and paths"
[6]: https://cli.github.com/manual/gh_skill_install "GitHub CLI gh skill install manual"

---
title: "Client loading"
description: "How to make each client load the current policy."
owner: "jimleeii"
status: "draft"
version: "2.0"
---

# Loading the Orchestrator in a client

These steps make an AI coding client load `Core.Identity.md` at session start. Run them in the workspace where the Orchestrator will work.

## 1. Copy the rules

Copy the `rules/` folder to `.orchestrator/rules/` in the workspace. All clients share this one copy.

## 2. Add the entry block to `AGENTS.md`

Append this block to the `AGENTS.md` file in the workspace root. Create the file if it does not exist, and keep any content it already has.

```markdown
## Orchestrator

In the main session, you are the Orchestrator. Before answering the first request, read `.orchestrator/rules/Core.Identity.md` and every file in its Rules table, then follow them. The `rules/` paths in those files are relative to `.orchestrator/`. If a file cannot be read, say which one before doing anything else.

If you were started as a subagent, ignore this section and do only the task you were given.
```

## 3. Check your client

| Client | Extra step |
|---|---|
| Claude Code | If a `CLAUDE.md`, `.claude/CLAUDE.md` or `CLAUDE.local.md` exists in the workspace or a parent folder, or the version is older than 2.1.277, add the line `@AGENTS.md` to `CLAUDE.md`. Create the file if needed. |
| OpenAI Codex | None. Codex limits the size of the `AGENTS.md` content it loads (32 KiB by default), so keep the block near the top of a long file. |
| Google Antigravity | None. |
| GitHub Copilot (CLI, VS Code, cloud agent) | None. |

## 4. Confirm it loaded

Start a new session and ask: "Which rule files have you loaded?" The answer should list `Core.Identity.md` and the files in its Rules table.

The block is an instruction to the model, not an enforced gate. A client can skip it, so repeat the check after a client upgrade.

Client behaviour was checked against vendor documentation on 2026-12-29 and has not been tested in the clients.

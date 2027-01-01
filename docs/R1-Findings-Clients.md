---
title: R1 findings on the two clients (T24 to T26)
status: draft
---

# R1 findings on the two clients (T24 to T26)

Findings for T24, T25 and T26 of [R1-Tasks.md](R1-Tasks.md), checked on 2026-12-31 on one Windows 11 machine. **[O]** means observed by running the client. **[D]** means only documented (vendor page or text shipped inside the client). **[U]** means unverified.

| Client | Version | Used for |
|---|---|---|
| Claude Code | 2.1.356 | All Claude Code probes |
| Copilot CLI | 1.0.104-3 | `instruction list`, first `skill list`, the first subagent run (general-purpose inheritance and the unavailable-model refusal) |
| Copilot CLI | 1.0.130-23 | All later probes. The client updated itself during the work |

Probes used a throwaway workspace with project-level instruction, agent and skill files, non-interactive mode, small models (Haiku for Claude Code, `auto` for Copilot CLI, which resolved to `mai-code-2-flash`) and no allow-all flag. The user's own global files still loaded: `~/.claude/CLAUDE.md`, and for Copilot CLI its personal instructions, agents, skills and hooks.

The workspace was `%TEMP%\r1-client-probe`, not the scratchpad first asked for: Claude Code refuses to load `CLAUDE.md` from a folder laid out like a session scratchpad **[O]**.

Payloads are in `tests/fixtures/clients/claude-code/` and `tests/fixtures/clients/copilot-cli/`. They are whitelisted extracts of the clients' JSON event streams with paths and ids replaced, not complete streams. The Claude Code report texts have the harness preamble removed.

## For the owner

| No. | Finding | Touches |
|---|---|---|
| F-1 | **Claude Code can ignore project and user agent and skill files.** With the managed setting `strictPluginOnlyCustomization` covering `skills` and `agents`, a project agent was "not found", and neither project nor user agents and skills were listed **[O]**. Only built-in agents and bundled skills loaded. Where that setting is on, the files that T84 generates (D20) are silently ignored, and the T88 load test fails | Appendix B (agent definition, skill folders), D20, D21, T84, T88 |
| F-2 | **Allow rules are ignored too.** With the managed setting `allowManagedPermissionRulesOnly` on, `--allowedTools` for one `python` command and for one outside-workspace read had no effect; `--disallowedTools` did take effect **[O]**. Generated allow rules would not stop the prompt for the `orchestrator` command, and a non-interactive run is refused | D20, T44, T84, T88 |
| F-3 | With the managed setting `allowManagedHooksOnly` on, project and user hooks should not run **[D]**, not tested. Appendix B says a subagent call can be denied before it runs; here that holds for permission deny rules **[O]** but not for our own hooks **[D]** | Appendix B, later enforcement levels |
| F-4 | **A policy file outside the workspace is not readable by default in either client.** A subagent is refused until the folder is granted (`--add-dir`) or a person approves **[O]**. D20 puts the policy tree in per-user files, outside every workspace | D20, T44, T75 |
| F-5 | **Windows PowerShell 5.1 silently replaces non-ASCII with `?`** when piping to a program with its default settings. The JSON stays valid, so the runtime cannot tell | D7, T31, T84 |
| F-6 | A document written inline in the client's shell command (here-document or here-string) is part of a command line. D7 says prompt text never goes in arguments. A native parent cannot pass a 64 KiB command at all (Windows error 206) **[O]** | D7, T31 |
| F-7 | Claude Code did not read `AGENTS.md` in any run, including one with no project `CLAUDE.md` (a user-level `~/.claude/CLAUDE.md` still existed) **[O]**. The `AGENTS.md` that T51 scaffolds may never reach Claude Code | Appendix B (instruction files), T51 |

The tested controls were not worked around. The delivery route for Claude Code where these settings are on is decided in D27 ([R1-Decisions.md](R1-Decisions.md)); no plugin has been tried yet. Managed settings differ between machines, so the adapter descriptor cannot assume either state.

## T24. Claude Code 2.1.356

| Topic | Finding |
|---|---|
| Subagent call | Tool `Agent` (listed as `Task` in the session's tool list), input `subagent_type`, `prompt`, `description`, optional `model` and `run_in_background`. The result carries `status`, `agentType` and `resolvedModel` **[O]** |
| Per-agent model | The per-call `model` was honored (`sonnet` under a Haiku session) **[O]**. The `model` field of an agent file is **[U]** (F-1) |
| Tool list | Built-in agents have different tool sets (`Explore` has no `Edit` or `Write`) **[O]**. The `tools` allow list of an agent file is **[U]** |
| Agent files | `.claude/agents/*.md` is watched but its agents are not loaded here (F-1) **[O]**. Precedence of project over user is **[U]** |
| Skill files | `.claude/skills` is searched, nothing loaded (F-1) **[O]**. `.agents/skills` was not among the searched folders **[O]** |
| Instruction inheritance | A `general-purpose` subagent received the project `CLAUDE.md` and `~/.claude/CLAUDE.md`. The built-in `Explore` subagent received neither **[O]** |
| Nesting | The `general-purpose` subagent had the `Agent` tool; depth was not tested |
| Outside policy file | Refused with "you haven't granted it yet" and listed in `permission_denials`. With `--add-dir` it was read. A `Read(...)` allow rule on the command line had no effect (F-2) **[O]** |
| Refusals recorded | Outside read; shell command needing approval; `Agent(Explore)` deny rule; unknown agent type **[O]** |
| Local model list | `claude --help` offers no command that lists models **[O]** |

## T25. Copilot CLI

| Topic | Finding |
|---|---|
| Subagent call | Tool `task`, arguments `agent_type`, `prompt`, `description`, `name`, `mode`. Events `subagent.started`, `.completed` and `.failed` carry the model and why it was chosen **[O]** |
| Per-agent model | The `model` field of an agent file was applied. An unavailable or unsupported model **fails the call, with no fallback** **[O]**. Which models work depends on the account: `--model` rejected every id tried except `auto` |
| Tool list | `tools: ["view"]` was enforced: asked to run a command, the subagent had no tool for it **[O]** |
| Agent files | `.github/agents/*.agent.md` and `.claude/agents/*.md` both load as project agents; user agents in `~/.copilot/agents` load beside them **[O]**. A Claude-format file keeps `tools: Read` and `model: sonnet`; whether Copilot maps them is **[U]**. "User over project" is **[D]** only (Appendix B) |
| Skill files | `.github/skills`, `.agents/skills` and `.claude/skills` all load. For one name in all three, `.github` won, then `.agents` **[O]** |
| Instruction files | The client lists `.github/copilot-instructions.md`, `AGENTS.md`, `CLAUDE.md` and personal instructions; `.github/instructions/*.instructions.md` also reached the model **[O]** |
| Instruction inheritance | A `general-purpose` subagent received all four repository files. A **custom agent received none** unless its frontmatter says `include-custom-instructions: true`, and then received all four **[O]**. The key is described in the client's own package **[D]** |
| Outside policy file | Refused non-interactively ("no interactive user response was available"); read with `--add-dir`. The system temp folder is allowed by default, so the probe used `--disallow-temp-dir` **[O]** |
| Refusals recorded | Outside read; shell command without permission; subagent model unavailable; subagent model unsupported **[O]** |
| Local model list | Neither the commands in `copilot --help` nor `copilot help providers` offer a listing of local models **[O]**. Local providers are reached through `COPILOT_PROVIDER_BASE_URL` **[D]** |

## Differences from Appendix B

Besides F-1, F-2, F-3 and F-7:

- Instruction files, Copilot: Copilot CLI also reads `CLAUDE.md` and `.github/instructions`.
- Confirmed: Copilot custom subagents get repository instructions only if the definition asks; Copilot reads other clients' agent and skill folders; first found skill wins.
- Not in the register: Claude Code's built-in `Explore` subagent gets no `CLAUDE.md`.
- Not checked: the chat history file row, the Codex and Antigravity columns, and the VS Code harness.

No contradiction with an approved decision was found in D16. Its rule "a client command only where T24 or T25 found one" now means there is none.

## T26. Sending 64 KiB on standard input

The document was exactly 65,536 bytes of UTF-8 JSON with LF line ends and Latin, Chinese, Cyrillic, emoji and shell-special characters. The stub read `sys.stdin.buffer`. "Exact" means the same length and SHA-256 prefix.

| Shell and method | Result |
|---|---|
| Git Bash 5.2: `<` redirect, pipe, here-document in a script | Exact |
| WSL Ubuntu, bash 5.2 and dash: redirect, pipe, here-document | Exact |
| PowerShell 5.1.26100, `Get-Content -Raw -Encoding UTF8` piped, default settings | **Corrupted**: non-ASCII became `?` |
| PowerShell 5.1, same with `$OutputEncoding` set to UTF-8 without BOM | Intact, CRLF appended |
| PowerShell 5.1, `$OutputEncoding = [Text.Encoding]::UTF8` | Intact, BOM added in front and CRLF appended |
| PowerShell 5.1, `Get-Content` without `-Encoding` | **Corrupted**: double encoded |
| PowerShell 7.6.11, piped, default settings | Intact, CRLF appended |
| PowerShell 7.6.11, `$OutputEncoding = [Text.Encoding]::UTF8` | Intact, BOM and CRLF added |
| PowerShell 5.1 and 7: `cmd /c "... < file"`, or `Start-Process -RedirectStandardInput` | Exact |
| Native parent passing the here-document as a `bash -c` or `pwsh -Command` argument | **Fails**, error 206 |

From the clients:

- **Claude Code.** The shell runs above were made through the Bash tool of a Claude Code 2.1.356 session (the one that did this work), which started each other shell as a child **[O]**. A short multi-line non-ASCII here-document typed into that tool arrived exact **[O]**. A nested non-interactive run could not execute the stub at all (F-2).
- **Copilot CLI.** Its shell tool is PowerShell. With `python` allowed, the 64 KiB file piped with `Get-Content` arrived intact with CRLF appended, and a short inline here-string kept its non-ASCII text with CRLF appended **[O]**. This matches PowerShell 7, not 5.1; the command that would have reported the version was refused.

**Fallback and input to T31:**

1. Read bytes, decode as UTF-8 and accept a leading BOM and a trailing CRLF (for example `utf-8-sig`, then parse). Leave headroom in the size bound for those five bytes.
2. Do not rely on Python's standard input text decoding: it was `cp1252` on Windows in every run.
3. For large documents, and for Windows PowerShell 5.1, redirect a file with `cmd /c "... < file"` (exact bytes), or set `$OutputEncoding` to UTF-8 without BOM first. The file holds prompt text, so the adapter text must say where it goes and that it is deleted.

## Effect on later tasks

| Task | Effect |
|---|---|
| T31 | The three points above, and F-6 |
| T40 | Neither client has a command that lists local models. Local sources are only what the plan input reports. With `client-default`, the adapter must send no model at all: Copilot CLI fails the call on an unavailable one |
| T44 | F-1, F-2 and F-4. Copilot CLI also loads `.claude/agents` and `.claude/skills`, so files generated for Claude Code appear in Copilot CLI too; a custom Copilot agent needs `include-custom-instructions: true` or the instructions in the task prompt |
| T45 | Claude Code cannot pass "the agent loads and lists" with generated files where F-1 applies. Recorded deny forms: an error tool result (Claude Code) and a failed `tool.execution_complete` with a message and code (Copilot CLI). These are the clients' refusals; the adapter's own blocked or refused text is still to be written |

## Unverified

- Claude Code agent-file `model`, `tools`, precedence and skill loading with or without managed settings; `--agents` and plugin delivery were deliberately not tried.
- Claude Code: effect of hooks; `AGENTS.md` fallback with no `CLAUDE.md` anywhere; nesting depth; the PowerShell tool; a non-interactive nested run sending standard input.
- Copilot CLI: user-over-project precedence; nesting depth; denying a subagent call before it runs; Git Bash, PowerShell 5.1 or a POSIX shell as its own shell.
- A 64 KiB document typed inline by a model through either client's shell tool.

## Side effect on this machine

Copilot CLI updated itself from 1.0.104-3 to 1.0.130-23 during the probes, and its log records that it removed the cached packages 0.0.421 and 1.0.10. `--no-auto-update` was dropped because it starts the bundled 1.0.61, which rejects `--trust-folder`. No configuration file was edited by these probes.

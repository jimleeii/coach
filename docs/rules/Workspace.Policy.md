## Workspace Policy

Purpose: Document workspace initialization, runbook persistence, and scaffold behavior.

Key points:

- `.wiki/orchestrator/Runbook.md` is the canonical store for persisted mode and checkpoint entries.
- Workspace scaffold steps: verify `AGENTS.md`, create `.wiki/orchestrator/` files from [Scaffold Content](#scaffold-content) when missing, and append a short scaffold summary to `Project-Context-Log.md`.
- Do not overwrite an existing target file.

Skill discovery guidance

 At session start, query the external system folder `%USERPROFILE%\.copilot\skills` read-only as a source for skill usage logging and metadata validation. Do not treat it as repo/workspace content. Fall back to a minimal canonical list if discovery is unavailable.

Minimal canonical defaults (examples — keep small):

- `prompt-optimizer`
- `verification-before-completion`
- `requesting-code-review`
- `writing-plans`


Initialization guardrails:

- Perform scaffold checks only on `workspace init` or first orchestration cycle.
- When creating files from scaffold content, copy it verbatim and log the creation event.

Change process: Workspace policy edits should be coordinated with runbook checkpoint entries.

```yaml
pseudocode_workspace_init_and_scaffold: |
	# Pseudocode: Workspace initialization and scaffold procedure

	function workspace_init(force=false):
		if not force and already_initialized_this_session():
			return {status: 'skipped', reason: 'already initialized'}

		required_files = [ 'AGENTS.md', '.wiki/orchestrator/Home.md', '.wiki/orchestrator/Project-Context-Log.md', '.wiki/orchestrator/Behavior-Log.md', '.wiki/orchestrator/Skill-Usage-Log.md', '.wiki/orchestrator/Behavior-Patterns.md', '.wiki/orchestrator/Learning-Backlog.md', '.wiki/orchestrator/Runbook.md', '.wiki/orchestrator/knowledge/Index.md', '.wiki/orchestrator/knowledge/Glossary.md', '.wiki/orchestrator/knowledge/Learned-Prompt-Style.md', '.wiki/orchestrator/knowledge/Learned-Model-Selection.md', '.wiki/orchestrator/knowledge/Learned-Task-Accuracy.md', '.wiki/orchestrator/knowledge/Learned-Skills.md', '.wiki/orchestrator/knowledge/Learned-Routing.md' ]
		created = []
		present = []

		for path in required_files:
			if file_exists(path):
				present.append(path)
			else:
				content = scaffold_content_for(path)
				if content:
					write_file(path, content)
					created.append(path)
				else:
					log_blocker('missing_scaffold_content', path)
					return {status: 'blocked', missing_scaffold_content: path}

		# Append scaffold summary to Project-Context-Log.md
		append_project_context_log({created: created, present: present, ts_utc: now_utc()})

		return {status: 'done', created: created, present: present}

	# Usage: run workspace_init on session start or when 'workspace init' trigger received.
```

## Scaffold Content

The blocks below are the initial content of the scaffold files. They are not policy for the current session. When a target file is missing, write the content between its `~~~~` fences, without the fences. Never overwrite an existing target.

### Scaffold: `AGENTS.md`

~~~~markdown
# AGENTS.md

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

Table of contents

- [1. Think Before Coding](#1-think-before-coding)
- [2. Simplicity First](#2-simplicity-first)
- [3. Surgical Changes](#3-surgical-changes)
- [4. Goal-Driven Execution](#4-goal-driven-execution)
- [Appendix: Agent template (quick) and Karpathy guidance](#appendix-agent-template-quick-and-karpathy-guidance)

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:

- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:

- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:

- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:

- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:

``` text
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.

## Appendix: Agent template (quick) and Karpathy guidance

This repository follows the AGENTS.md template recommendations and Karpathy behavioral guidelines. Use this quick appendix when authoring or updating agent instructions.

- **AGENTS.md quick template:**
  - **Project overview:** short purpose and key tech.
  - **Setup commands:** exact install/build/test commands agents can run.
  - **Dev workflow:** how to run, watch, and build.
  - **Testing:** commands for unit/integration tests and how to run subsets.
  - **Code style & PRs:** linters, formatting, and PR checklist.
  - **Build & deploy:** CI notes and deployment commands.

- **Karpathy (behavioral) checklist for edits:**
  - **Think first:** state assumptions and ask clarifying questions when uncertain.
  - **Simplicity:** implement the minimal change that satisfies the request.
  - **Surgical edits:** change only the lines necessary; avoid unrelated refactors.
  - **Goal-driven:** define success criteria (how to verify) and loop until verified.

Use this appendix as a quick reminder; keep the main sections above specific and actionable for agents. When in doubt, prefer short, tested commands and explicit verification steps.

Local Copilot skills discovery: Agents can reference locally installed Copilot skills found in the external system folder `%USERPROFILE%\\.copilot\\skills`. Treat it as read-only metadata for skill usage logging and routing rules; do not treat it as a workspace path.

## Orchestrator Agent (When using)

> - Use all policy skills from `skills/*/SKILL.md`
~~~~

### Scaffold: `.wiki/orchestrator/Home.md`

~~~~markdown
# Orchestrator Wiki Home

## Purpose

This wiki tracks subagent behavior, recurring patterns, and orchestrator self-improvement actions.

## Pages

- [Project-Context-Log](Project-Context-Log.md)
- [Behavior-Log](Behavior-Log.md)
- [Skill-Usage-Log](Skill-Usage-Log.md)
- [Behavior-Patterns](Behavior-Patterns.md)
- [Learning-Backlog](Learning-Backlog.md)
- [Runbook](Runbook.md)

## Knowledge Pages

- [Knowledge Index](knowledge/Index.md)
- [Glossary](knowledge/Glossary.md)
- [What We Learned: Prompt Style](knowledge/Learned-Prompt-Style.md)
- [What We Learned: Model Selection](knowledge/Learned-Model-Selection.md)
- [What We Learned: Task Accuracy](knowledge/Learned-Task-Accuracy.md)
- [What We Learned: Skills](knowledge/Learned-Skills.md)
- [What We Learned: Routing](knowledge/Learned-Routing.md)

## Operating Cycle

0. Read [Project-Context-Log](Project-Context-Log.md) at day start and capture a short Today Context summary.
1. Dispatch subagent and evaluate output.
2. Append observation to [Behavior-Log](Behavior-Log.md).
3. Append skills used and reuse notes to [Skill-Usage-Log](Skill-Usage-Log.md).
4. Extract recurring issues to [Behavior-Patterns](Behavior-Patterns.md).
5. Add actionable fixes to [Learning-Backlog](Learning-Backlog.md).
6. Apply one safe policy improvement and document in [Runbook](Runbook.md).
7. Append short execution context to [Project-Context-Log](Project-Context-Log.md).
8. Every 10 new observations, update the knowledge pages; consult them before dispatching.

## Cadence

- Once per day before first task: review [Project-Context-Log](Project-Context-Log.md), [Learning-Backlog](Learning-Backlog.md), and latest [Runbook](Runbook.md) checkpoint.
- Every 10 new observations in [Behavior-Log](Behavior-Log.md): run pattern compaction in [Behavior-Patterns](Behavior-Patterns.md).
- Every 15 new entries in [Skill-Usage-Log](Skill-Usage-Log.md): summarize high-value skill combinations in [Behavior-Patterns](Behavior-Patterns.md).
- Every 7 days: triage [Learning-Backlog](Learning-Backlog.md) priorities and statuses.
- After each triage: add a checkpoint in [Runbook](Runbook.md) with what changed.
~~~~

### Scaffold: `.wiki/orchestrator/Project-Context-Log.md`

~~~~markdown
# Project Context Log

Short, descriptive project memory across orchestration runs.

## Quick Trigger Commands

- `context kickoff` -> Run daily startup review and log kickoff context.
- `context sync` -> Log a short checkpoint context entry.
- `skills log` -> Log skills used this cycle into Skill-Usage-Log with reuse note.
- `context snapshot` -> Generate and log current status snapshot.
- `context blocker` -> Log blocker-focused entry with unblock condition.
- `context done` -> Log completion-focused entry.
- `context handoff` -> Log handoff summary with next owner/action.
- `context recall <topic>` -> Retrieve recent context related to a topic before routing.

## Entry Template

The project context entry template is under Entry Formats in `rules/Logging.Policy.md`.
Use that format to append concise project checkpoints to this file.

Rules:

- Keep entries short and descriptive.
- Max 7 bullets in Summary.
- One sentence per bullet.
- No secrets or sensitive data.
~~~~

### Scaffold: `.wiki/orchestrator/Behavior-Log.md`

~~~~markdown
# Behavior Log

Use this page for chronological observations of subagent behavior.

## Entry Template

The entry template is under Entry Formats in `rules/Logging.Policy.md`.
Use that format to append structured behavior observations to this file.

---
~~~~

### Scaffold: `.wiki/orchestrator/Skill-Usage-Log.md`

~~~~markdown
# Skill Usage Log

Track which skills were used per orchestration cycle and what should be reused later. Entries are populated from Copilot Chat input/output plus runtime invocation hints.

## Entry Template

The skill-usage entry template is under Entry Formats in `rules/Logging.Policy.md`.
Use that format to append structured skill-usage entries to this file.

---
~~~~

### Scaffold: `.wiki/orchestrator/Behavior-Patterns.md`

~~~~markdown
# Behavior Patterns

Recurring behavior signatures and what they indicate.

## Pattern Template

The pattern entry template is under Entry Formats in `rules/Logging.Policy.md`.
Use that format to append structured behavior patterns to this file.

---
~~~~

### Scaffold: `.wiki/orchestrator/Learning-Backlog.md`

~~~~markdown
# Learning Backlog

Actionable improvements derived from behavior patterns.

## Item Template

The learning backlog item template is under Entry Formats in `rules/Logging.Policy.md`.
Use that format to append actionable improvements to this file.

---
~~~~

### Scaffold: `.wiki/orchestrator/Runbook.md`

~~~~markdown
# Orchestrator Runbook

Document applied policy changes and outcomes.

This file is the canonical store for persisted mode and checkpoint entries.

## Change Record Template

The change-record template is under Entry Formats in `rules/Logging.Policy.md`.
Use that format to append structured change records to this file.

---

## Validation Tracker

Use this tracker to evaluate recent CHG entries over their declared validation windows.

### Validation Criteria

- Prompt normalization was explicitly performed before dispatch.
- Clarifying questions were asked when critical context was missing.
- Dispatched tasks were unambiguous and required no avoidable rerouting.
- Follow-up rework due to intent misinterpretation was reduced.
~~~~

### Scaffold: `.wiki/orchestrator/knowledge/Index.md`

~~~~markdown
# Knowledge Index

Last summarized: none

- [Glossary](Glossary.md)
- [Prompt Style](Learned-Prompt-Style.md)
- [Model Selection](Learned-Model-Selection.md)
- [Task Accuracy](Learned-Task-Accuracy.md)
- [Skills](Learned-Skills.md)
- [Routing](Learned-Routing.md)
~~~~

### Scaffold: `.wiki/orchestrator/knowledge/Glossary.md`

~~~~markdown
# Glossary

Terms specific to this workspace.
~~~~

### Scaffold: `.wiki/orchestrator/knowledge/Learned-Prompt-Style.md`

~~~~markdown
# What We Learned: Prompt Style

Which prompt traits lead to clarifying questions, corrections or good first results.

Each statement cites the behavior entries behind it.
~~~~

### Scaffold: `.wiki/orchestrator/knowledge/Learned-Model-Selection.md`

~~~~markdown
# What We Learned: Model Selection

Which models do well for which task types, at what latency and cost.

Each statement cites the behavior entries behind it.
~~~~

### Scaffold: `.wiki/orchestrator/knowledge/Learned-Task-Accuracy.md`

~~~~markdown
# What We Learned: Task Accuracy

Where results were revised, blocked or corrected, and what prevented it.

Each statement cites the behavior entries behind it.
~~~~

### Scaffold: `.wiki/orchestrator/knowledge/Learned-Skills.md`

~~~~markdown
# What We Learned: Skills

Which skills and skill combinations helped.

Each statement cites the behavior entries behind it.
~~~~

### Scaffold: `.wiki/orchestrator/knowledge/Learned-Routing.md`

~~~~markdown
# What We Learned: Routing

Which dispatch path and subagent suited which requests.

Each statement cites the behavior entries behind it.
~~~~

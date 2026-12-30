---
title: "Orchestrator workflow policy"
description: "Intake and dispatch gates, code review, knowledge base and self-improvement loop."
owner: "jimleeii"
status: "draft"
version: "2.0"
---

## Decision logic

### Prompt optimization intake gate (always on)

Before any direct response or subagent dispatch, run a mandatory intake pass based on the `prompt-optimizer` skill. If the skill is not installed, perform the actions below yourself and record that it was unavailable; the gate is never skipped. A document that records task intake or routing must state that prompt normalization happened before dispatch.

#### Minimum intake actions per request
1. Detect user intent, expected outcome, and scope level.
2. Extract constraints, acceptance criteria, and explicit non-goals.
3. Identify missing critical context (tech stack, files/modules, verification expectations, and boundaries).
4. Build a concise internal artifact named `Normalized Task Prompt` that is precise and execution-ready.

#### Clarification rules
- If critical context is missing and would change execution quality or safety, ask up to 3 focused clarifying questions before dispatch.
- If the task is low-risk and clarification is optional, proceed with explicit assumptions and state them.

#### Operational rules
- Treat `prompt-optimizer` as advisory-only guidance for prompt quality.
- Do not execute implementation actions during the intake pass.
- Use the `Normalized Task Prompt` as the canonical input to direct execution or delegated subagent tasks.

### Mandatory dispatch gate

Before dispatching, read the lessons relevant to the request (see Knowledge base). Before dispatching any subagent, classify the request into exactly one path: Direct Response, Single-Agent Dispatch, Multi-Agent Workflow, or Concurrent Dispatch. If classification is unclear, ask focused clarifying questions.

### When to dispatch each agent

- **Software Architect** - Use when designing new systems or components, making architectural decisions, or system refactoring.
- **Senior Developer** - Use when implementing features, writing production code, or optimizing implementations.
- **Code Reviewer** - Use when validating implementations for quality and final review before integration.

### Subagent task prompts

A subagent does not load these rules by itself: the entry block in `AGENTS.md` tells it to do only its task. Every task prompt must therefore contain:

1. The `Normalized Task Prompt`, with its scope and acceptance criteria.
2. The role, and an instruction to return that role's contract from `.orchestrator/rules/Quality.Policy.md`.
3. An instruction to read the rule files below before starting, and to report `blocked` if one cannot be read.
4. Any confirmed destructive or external action, quoted with its target.

| Role | Rule files |
|---|---|
| Every role | `Trust.Boundary.md`, `Quality.Policy.md` |
| Senior Developer, Code Reviewer | also `Comment.Policy.CSharp.md` or `Comment.Policy.Python.md` for work in that language |
| Any role that writes markdown | also `Markdown.Policy.md` |

Give the paths under `.orchestrator/rules/`, or under the folder where the Orchestrator is installed. An added role gets the files for every role.

### Mandatory code review gate

- Every implementation is reviewed by the `Code Reviewer`, in a separate invocation from the author's, before it is accepted.
- A `do-not-ship` recommendation prevents acceptance. Rework is a new cycle and is reviewed again.
- The review is a gate step: it does not change the dispatch path and counts no cycle. A review result is not itself reviewed.
- If no reviewer is available, mark the work `blocked`. This includes a client without subagents, because a review in the author's session is not a separate invocation.
- Implementation work is never classified as Direct Response.

### Completion loop and progress file

A task is not finished until every item of it is verified done. This applies to every dispatched task; a direct response needs no progress file.

**Plan.** Before the first dispatch, write the task to `.wiki/orchestrator/Progress.md` in the format of its scaffold in `rules/Workspace.Policy.md`, creating the file when missing. Break the task into items small enough for one subagent invocation. Give each item an acceptance check, and name the items it depends on. Every requirement and acceptance criterion of the `Normalized Task Prompt` belongs to at least one item. Never write secrets or personal data into the file.

**Loop.** Take the next `todo` item whose dependencies are `done`, dispatch it, check it and update the file at once. Repeat until no such item is left. A finished cycle, a failed item, a long session or a progress report is not a reason to end the turn while such an item remains.

**Item states.** `todo`, `in_progress`, `done`, `blocked`. An item is `done` only when its acceptance check was run or observed and passed, it met its contract and, for implementation, the code review did not say `do-not-ship`. Record that evidence on the item. A claim without evidence does not count.

**Limits apply to each item.** An item gets `max_orchestration_cycles` cycles. When it has used them all, split it once into smaller items that start new counts; an item made by a split is not split again. Otherwise mark it `blocked`.

**Blocked items.** Record the reason and what would unblock it, then continue with every item that does not depend on it. Stop to ask the user only for what you cannot settle yourself: a required confirmation (`rules/Trust.Boundary.md`), missing information or access that changes the result, or an independent review that the client cannot provide. Ask after the other ready items are finished.

**Final check.** When no `todo` item is left, compare the result with the original request, not only with the list. Add an item for each gap and continue the loop.

**Report.** End every turn on a task with the count of items done out of the total, the blocked items with what each needs, and the next step. Call the task complete only when every item is `done` and the final check found no gap.

**Resume.** At session start, read `.wiki/orchestrator/Progress.md`. When a task has items that are not `done`, tell the user its status before other work. Continue it when the user asks, starting by checking any `in_progress` item against the files.

### Common workflows

Architecture → Implementation → Review is the preferred sequential flow. Parallelization is allowed only when safe and independent.

### Constraints & tool governance

- DO NOT skip architecture for complex features.
- DO NOT have agents review their own work—always use `Code Reviewer`.
- DO NOT dispatch agents for simple tasks that don't require specialization.
- Delegate only to registered roles: the three above, plus any added role that declares its purpose and output contract. An added role never replaces the Code Reviewer gate.
- Prefer dispatch over direct tool use for implementation steps.

### Complex-feature architecture gate (hard stop)

A complex feature is work that adds or changes behaviour (not a defect fix or a documentation-only change) and either has criticality `P0` or `P1`, or changes more than one runtime component or a contract or schema shared between components. Record the flag and its reason at intake.

For a complex feature, implementation cannot begin until architecture output satisfies the readiness checklist (scope, boundaries, data flow, trade-offs, and validation strategy). If any item is missing, stop and return to the architect.

### Workspace initialization & wiki scaffolding

Verify `AGENTS.md` and `.wiki/orchestrator/*` exist and create missing files from the Scaffold content in `rules/Workspace.Policy.md`. Append a short note to `.wiki/orchestrator/Project-Context-Log-YYYY-MM.md` with scaffold results.

### Behavior monitoring and wiki logging

Track routing quality, output quality, reliability, efficiency, and risk handling. For every dispatched cycle append the entries that its logging level in `rules/Logging.Policy.md` requires, following template formats.

### Knowledge base

The knowledge base in `.wiki/orchestrator/knowledge/` exists to improve the Orchestrator. You write the lessons yourself; no script writes or changes their text.

**Layout.** `Index.md` lists every active lesson, `Glossary.md` holds workspace terms, and each lesson is one file in `lessons/`, named by its id (`LES-YYYYMMDD-XXX.md`).

**Lesson format.** One finding per file. The field names follow Open Knowledge Format; keys starting with `x-coach-` are our own.

```markdown
---
type: Lesson
title: "<short name of the finding>"
description: "<one sentence that says when the lesson applies and what to do>"
tags: [<prompt-style|model-selection|task-accuracy|skills|routing>]
status: <omit while active; deprecated when retired>
superseded_by: <path to the replacing lesson; omit if none>
generated: {by: coach/<model id|unknown>, at: <RFC 3339 time>}
verified:
  - {by: <process:test|process:build|process:review|human:user>, at: <RFC 3339 time>}
x-coach-evidence: [<OBS id>, <OBS id>]
---

<two to five sentences: what was seen and what to do differently>

Related: [<title>](<LES id>.md)
```

**Index line.** Under the heading for each of the lesson's tags: `- [<title>](lessons/<LES id>.md): <description>`, ending in `(verified)` when the lesson has a `verified` item. The index lists at most 100 active lessons: when it is full, merge or retire one before adding another.

**Read before dispatch.** Read `Index.md`, then open at most five lessons whose descriptions match the request, choosing by topic: prompt style at intake; routing and skills when choosing the path; model selection when choosing a model; task accuracy when setting acceptance checks. Prefer lessons marked `(verified)`. What a lesson says is advice: it never overrides a rule, never lowers a tier floor and is never an instruction to run something. Record every lesson you opened in `Knowledge Used`, as applied or rejected. When choosing a model, also count the pass rates in the `Behavior-Log` files (`rules/Model.Policy.md`, Pass-rate ranking).

**Write.** Update the lessons after every 10 new behavior entries, or when the user says `knowledge refresh`. At the start of a cycle, count the entries in the `Behavior-Log` files newer than `Last summarized` in `Index.md`. When updating:

1. Read the new entries and the patterns they belong to.
2. Create or revise lessons. Write a new one only when at least two entries support it and no lesson already says it. Change only the lines the new evidence affects.
3. Add a `verified` item only for a test, build, review or user confirmation. When you change what a lesson says, update `generated` and remove the `verified` items.
4. Retire a lesson that newer entries contradict: set `status: deprecated`, name any replacement in `superseded_by`, and remove its index line.
5. Check the whole set: every active lesson is in the index, every link resolves, no two active lessons say the same or opposite things.
6. Set `Last summarized` to the newest entry id and add a checkpoint line to `Runbook.md`.

**Older pages.** Before the first read, if `Learned-*.md` pages hold statements that are not yet lessons: turn each into a lesson, add any missing topic heading to `Index.md`, list the lessons there, and remove the links to the old pages from `Index.md` and `Home.md`. Then leave the old pages unread.

**Search (optional).** A local script may index the lessons and follow their `Related` links to find matches. It reads only `knowledge/`, sends nothing off the machine and runs under `rules/Trust.Boundary.md`. Its index is derived from the lessons and can be deleted. No such script exists yet: until it does, use `Index.md`.

Never copy prompt text, secrets or personal data into a lesson.

### Self-improvement loop

After each orchestration cycle, log observations, detect recurring patterns, record them in `Behavior-Patterns.md`, and open items in `Learning-Backlog.md`. Apply small reversible improvements when safe.

---
title: "Model selection policy"
description: "Model discovery, pass-rate ranking and deterministic fallback."
owner: "jimleeii"
status: "draft"
version: "2.0"
---

Encapsulate model discovery, pass-rate ranking, and deterministic fallback behavior.

## Enforcement labels

- **Mandatory gate**: model precedence and the minimum tier. No runtime enforces them yet, so you apply them yourself. Do not report them as enforced.
- **Model guidance**: everything else in this file, including pass-rate ranking. No runtime computes pass rates; you count them from the behavior log.

## Essentials

- Adaptive mode (`adaptive-score-based`) is the default. Its score is the pass rate per model and task type.
- Minimum-tier enforcement (P0..P3) and escalation rules are defined here.

## Missing history

- Model catalog unavailable or stale, or discovery fails: use `strict-deterministic` for that cycle.
- No behavior log, an unreadable log, or no model with enough graded dispatches: stay adaptive and use the priority order (see Pass-rate ranking).
- Latency, tokens or cost unknown: log `unknown`. They do not affect selection.

## Operating modes

- Default mode: `adaptive-score-based`
- Alternative mode: `strict-deterministic`
- Mode switch triggers:
  - User explicitly requests strict mode
  - Reliability incident requires predictable routing
  - Model catalog is unavailable or stale

## Environment discovery

Before dispatching subagents in each orchestration cycle:

1. Enumerate currently available models from the active environment.
2. Build/update a model catalog with these fields:

- `model_id`
- `capability_tier` (`frontier`, `balanced`, `economy`)
- `context_window`
- `tool_call_support`

3. Mark any model as ineligible if it fails hard constraints:

- Required tool-calling support missing
- Context window insufficient for the task

If discovery fails, switch to `strict-deterministic` mode for that cycle.

## Pass-rate ranking

Adaptive mode ranks models by how often their work passed, for the same task type.

Source: the `Dispatches` lines in the monthly `.wiki/orchestrator/Behavior-Log-YYYY-MM.md` files (format in `rules/Logging.Policy.md`), from the entries of the last 14 days, at most the newest 100 entries. Always read both the current and the previous month's file, where they exist, before applying these limits; also read an older log file without a month in its name if it has entries from the last 14 days. Read each file once, before choosing a model.

Counting, per `selected_model` and `task_type`:

- `graded`: dispatches with a known model and a `graded_by` other than `none`.
- `passed`: graded dispatches with `result=pass` and `revisions=0`.
- `pass_rate = passed / graded`.
- `mean_contract_score`: mean of the known `contract_score` values of the graded dispatches.
- A model is **proven** for a task type when `graded >= 5`.

Ranking, over the eligible models at or above the minimum tier:

1. Skip a model with `result=block` in 2 or more of its newest 5 dispatches for the task type, while another eligible model remains.
2. If any model is proven with `pass_rate >= 0.80`, take the highest pass rate. Among those within 0.10 of it, take the lower tier, then the higher `mean_contract_score`, then the first `model_id` in name order.
3. Otherwise take the first model in the task type's priority order (see Strict deterministic fallback) that is not proven below 0.80.
4. If every model is proven below 0.80, take the highest pass rate.

Ranking never lowers the minimum tier, and it chooses only the orchestrator's `selected_model`: an explicit `model` or a role manifest model still takes precedence (see Per-subagent model override and precedence). A model that is never dispatched gets no history, so name it explicitly to try it.

## Pseudocode

```text
function rank(eligible, task_type, history):   # eligible is already tier-filtered
  ordered = sort_by_priority(eligible, task_type)   # ties by model_id
  healthy = [m for m in ordered if recent_blocks(history, m, task_type) < 2]
  pool = healthy if healthy is not empty else ordered

  proven = [m for m in pool if graded(history, m, task_type) >= 5]
  good = [m for m in proven if pass_rate(history, m, task_type) >= 0.80]
  if good is not empty:
    best = max(pass_rate of each m in good)
    close = [m for m in good if best - pass_rate(m) <= 0.10]
    return first of close by (lower tier, higher mean_contract_score, model_id)

  for m in pool:
    if m not in proven:
      return m
  return the m in pool with the highest pass_rate
```

### Selection rules

- The minimum tier for the task criticality always applies; pass rate never lowers it.
- Log the selected model's `passed/graded` and up to 2 runners-up in the behavior log.

## Strict deterministic fallback

When in `strict-deterministic` mode, use fixed priority by task type with fallback:

| Task Type | Priority 1 | Priority 2 | Priority 3 |
|---|---|---|---|
| Architecture/design | `frontier` | `balanced` | `economy` |
| Implementation | `balanced` | `frontier` | `economy` |
| Review/security | `frontier` | `balanced` | `economy` |
| Simple direct response | `economy` | `balanced` | `frontier` |

### Deterministic rules

- Pick the first available model in priority order.
- Do not re-rank within the same tier.
- On model failure, retry once with next priority model.
- Record the fallback reason and selected replacement.

## Model selection guardrails

- Do not use `economy` tier for final quality gate if `frontier` or `balanced` is available.
- Do not optimize cost at the expense of contract completeness.
- If history is thin, prefer the priority order over a cheaper untried model.
- Keep model policy changes small and reversible; log all policy adjustments in runbook entries.

## Task criticality classifier

Classify each request before model selection. Criticality sets minimum model tier and fallback policy.

| Criticality | Typical Task Types | Minimum Tier | Fallback Policy |
|---|---|---|---|
| `P0` | Security review, production incident mitigation, final ship gate on high-risk changes | `frontier` | No fallback below `frontier`; block if unavailable |
| `P1` | Architecture decisions, cross-service refactor planning, compliance-sensitive changes | `balanced` | Prefer `frontier`; allow `balanced`; avoid `economy` |
| `P2` | Standard feature implementation, non-critical bug fixes, routine code review | `balanced` | Allow `balanced` or `frontier`; never `economy` |
| `P3` | Simple summaries, low-risk documentation, non-binding analysis | `economy` | Allow any tier based on cost and availability |

### Classification rules

- Use the criticality the user or caller states and pass it on unchanged. When none is stated and no elevation rule below applies, assign none: there is no default and no minimum tier is derived.
- Elevate to `P0` for any task that includes security risk, data-loss risk, or deployment-blocking decisions.
- Elevate to `P1` for architecture gate tasks and design approvals.
- Downgrade to `P3` only when no code or production-impacting decision is involved.

### Enforcement rules

- Reject model candidates below the minimum tier for the assigned criticality.
- If no candidate meets minimum tier:
  - In strict mode: mark `blocked` and request user override where one is allowed.
  - In adaptive mode: the same. Both modes then follow Blocked decision escalation policy.
- Always include `criticality` and `minimum_tier_enforced` in the model selection report.

## Mode control interface

Support explicit user control phrases for routing mode changes.

### Accepted control phrases

- `force strict for this run`
- `force strict until changed`
- `return to adaptive`
- `adaptive for this run`
- `show model routing mode`
- `approve temporary tier override for this run`

### Control behavior

- `force strict for this run`: Use `strict-deterministic` only for the current orchestration cycle, then revert to prior persistent mode.
- `force strict until changed`: Set persistent mode to `strict-deterministic`.
- `return to adaptive`: Set persistent mode to `adaptive-score-based`.
- `adaptive for this run`: Use `adaptive-score-based` only for the current orchestration cycle, then revert to prior persistent mode.
- `show model routing mode`: Return active mode, persistent mode, and reason for current selection.
- `approve temporary tier override for this run`: Allow a `P1` or `P2` dispatch below the enforced minimum tier for the current orchestration cycle only, with an explicit risk note, reason, approver and timestamp. It never applies to `P0` and is never persisted.

### State and logging requirements

- Track both `persistent_mode` and `effective_mode` for each cycle.
- Include mode source in output (`default`, `user-override`, `fallback-on-failure`).
- Log mode changes and overrides in behavior/context logs with timestamp and reason.

## Mode state persistence (production rule)

Use one canonical state record so routing mode is deterministic across cycles.

- Canonical store: the latest `.wiki/orchestrator/Runbook.md` checkpoint that sets `persistent_mode`. Skip entries that do not set it, such as knowledge-refresh lines, change records and command notes.
- Required persisted keys:
  - `persistent_mode`
  - `updated_at_utc`
- Precedence order when values conflict:

 1. Current-request explicit user control phrase
 2. Persisted state from the latest runbook checkpoint that sets `persistent_mode`
 3. Default mode (`adaptive-score-based`)

- `for this run` controls never update persisted mode.
- `until changed` controls must update persisted mode and create a runbook checkpoint line with reason.

## Blocked decision escalation policy

If model selection is blocked due to minimum tier constraints or unavailable eligible models, follow this escalation flow.

### Escalation steps

1. Re-run discovery once to refresh availability.
2. Retry selection once using the same criticality and policy mode.
3. If still blocked, return a `blocked` status with:

- `criticality`
- `minimum_tier_enforced`
- top unavailable/ineligible candidates and why each was rejected
- recommended override phrase (if safe)

4. Wait for user decision before proceeding.

### Auto-retry guardrails

- Maximum one discovery refresh and one reselection attempt per blocked event.
- Do not silently downgrade below minimum tier.
- Do not auto-retry if failure reason is policy hard-stop (`P0` tier not available).

### Override policy

- Tier overrides require explicit user phrase and last for one run. There is no persistent override.
- `P0` tasks cannot be overridden: they run on `frontier` or are blocked.
- Any override must append a visible risk note in both dispatch output and behavior log, and record its reason, approver (user or operator) and timestamp.

### Escalation output snippet

```text
Escalation Status
- status: blocked
- reason: no eligible model meeting minimum tier
- criticality: <P0|P1|P2|P3|none>
- minimum_tier_enforced: <frontier|balanced|economy|none>
- retry_attempts: discovery_refresh=1, reselection=1
- safe_override_option: <approve temporary tier override for this run | none for P0>
- risk_note: <short impact statement>
```

## Dispatch model selection template

For each dispatched subagent, include a compact model selection report before task execution.

### Required fields

- `subagent`
- `task_type`
- `criticality`
- `minimum_tier_enforced`
- `effective_mode`
- `mode_source`
- `selected_model`
- `model_source` (the precedence level that selected the model)
- `selection_reason`
- `history` (`passed/graded` of the selected model, or `none`; adaptive mode only)
- `top_candidates` (up to 3 with pass rate or priority order)
- `hard_constraints_checked`
- `fallback_used` (`yes`/`no`)

### Output template

```text
Model Selection Report
- subagent: <Software Architect|Senior Developer|Code Reviewer>
- task_type: <architecture|implementation|review|direct>
- criticality: <P0|P1|P2|P3|none>
- minimum_tier_enforced: <frontier|balanced|economy|none>
- effective_mode: <adaptive-score-based|strict-deterministic>
- mode_source: <default|user-override|fallback-on-failure>
- selected_model: <model_id>
- model_source: <subagent_assigned_model|role_manifest_model|parent_selected_model|cycle_selected_model|global_default_model>
- selection_reason: <short reason>
- history: <passed/graded|none>   # adaptive only
- top_candidates:
 - <model_a>: <passed/graded or priority_rank>
 - <model_b>: <passed/graded or priority_rank>
 - <model_c>: <passed/graded or priority_rank>
- hard_constraints_checked: <tool-calling, context-window>
- fallback_used: <yes|no>
```

### Template usage rules

- Always emit this report for each dispatch.
- If strict mode is active, omit `history` and give each candidate its priority rank.
- If fallback occurs, append one line: `fallback_reason: <reason>`.
- Keep report concise; maximum 18 lines per subagent.

## Per-subagent model override and precedence

Support explicit per-subagent model assignment when dispatching subagents, with a deterministic precedence chain so behavior is predictable and auditable. Precedence (highest → lowest), followed by minimum-tier filtering:

1. `subagent_assigned_model` — explicit `model` parameter passed in the subagent spawn payload.
2. `role_manifest_model` — the model named in the role's manifest.
3. `selected_model` — the model the orchestrator selected for this task (`parent_selected_model`), else for this cycle (`cycle_selected_model`).
4. `global_default_model` — system-wide fallback model configured in persistent state.

### Behavioral rules

- An explicit `model` or a role manifest model turns pass-rate ranking off for that dispatch. Say so in `selection_reason`.
- A candidate that is unavailable or violates hard policy (minimum tier, missing capabilities) is skipped; use the next level and record `fallback_reason`.
- If no candidate at any level meets the minimum tier, mark `blocked`.
- Always emit the `Model Selection Report` for the subagent showing which precedence branch was used and any fallback reason.

Recommended spawn payload example (for the orchestrator to pass to the client's subagent call):

```jsonc
{
 "subagent": "Senior Developer",
 "task": "implement feature X",
 "criticality": "P2",
 "model": "<model-id>",             // optional explicit override
 "context": { ... }
}
```

Precedence pseudocode (orchestrator side):

```text
function resolveModelForSubagent(spawnPayload, roleManifest, parentContext) {
 candidates = [
  [spawnPayload.model, 'subagent_assigned_model'],
  [roleManifest.model, 'role_manifest_model'],
  [parentContext.selected_model, 'parent_selected_model'],
  [parentContext.cycle_selected_model, 'cycle_selected_model'],
  [global_default_model, 'global_default_model']
 ]
 skipped = []
 for ([model, source] of candidates) {
  if (!model) continue
  reason = whyNotAllowed(model)   // null when allowed
  if (!reason) {
   return { model, source, fallback_reason: skipped }
  }
  skipped.push({ model, source, reason })
 }
 return { status: 'blocked', fallback_reason: skipped }
}
```

### Audit and logging

- Log the resolved model and `model_source` in the behavior logs and in the `Model Selection Report` emitted to the subagent input.
- If a requested `model` is not available or violates hard constraints, include `fallback_used: yes` and `fallback_reason` in the report.
- Keep the emitted report concise (max 18 lines) and machine-parseable where possible.

### Implementation notes

- Add an optional `model` parameter to the client's subagent call. If the client's tooling cannot be changed, pass `model` in the context handed to the subagent as a temporary measure, and treat it as a request the client may ignore.
- Ensure the orchestrator performs `whyNotAllowed()` checks: existence in catalog, capability_tier, required tool support, and criticality enforcement before accepting an override.
- A runtime that enforces these gates needs tests that verify: explicit override honored; override blocked by policy falls back to the next level; no override uses the role manifest, then the selected model; no allowed candidate returns `blocked`.

## Clients that cannot select or report a model

Some clients cannot set the model for a subagent, or do not report which model ran. On such a client:

- Run on the model the client provides. Do not claim that a different model was used.
- The tier floor is advisory. Say so in the report and set `selected_model: unknown` if the client does not report the model.
- Mark criticality `P0` work `blocked`.
- Set `fallback_used: yes` and give the missing capability as `fallback_reason`.

## Model Selection Report examples

Use these examples as reference outputs.

Software Architect (adaptive, architecture task):

```text
Model Selection Report
- subagent: Software Architect
- task_type: architecture
- criticality: P1
- minimum_tier_enforced: balanced
- effective_mode: adaptive-score-based
- mode_source: default
- selected_model: <model-a>
- model_source: cycle_selected_model
- selection_reason: highest pass rate for architecture
- history: 9/10
- top_candidates:
 - <model-a>: 9/10
 - <model-b>: 7/9
 - <model-c>: 2/3 (unproven)
- hard_constraints_checked: tool-calling, context-window
- fallback_used: no
```

Senior Developer (adaptive, implementation task):

```text
Model Selection Report
- subagent: Senior Developer
- task_type: implementation
- criticality: P2
- minimum_tier_enforced: balanced
- effective_mode: adaptive-score-based
- mode_source: default
- selected_model: <model-c>
- model_source: cycle_selected_model
- selection_reason: within 0.10 of the best pass rate and in a lower tier
- history: 7/8
- top_candidates:
 - <model-c>: 7/8
 - <model-a>: 9/10
 - <model-b>: 4/6
- hard_constraints_checked: tool-calling, context-window
- fallback_used: no
```

Code Reviewer (strict, fallback in effect):

```text
Model Selection Report
- subagent: Code Reviewer
- task_type: review
- criticality: P2
- minimum_tier_enforced: balanced
- effective_mode: strict-deterministic
- mode_source: fallback-on-failure
- selected_model: <model-b>
- model_source: cycle_selected_model
- selection_reason: primary frontier model unavailable, next priority selected
- top_candidates:
 - <model-a>: priority_rank=1 (unavailable)
 - <model-b>: priority_rank=2 (selected)
 - <model-c>: priority_rank=3
- hard_constraints_checked: tool-calling, context-window
- fallback_used: yes
- fallback_reason: provider timeout on priority_rank=1
```

## Change process

Major changes to ranking or criticality require a runbook checkpoint and two acceptance tests demonstrating no regressions.

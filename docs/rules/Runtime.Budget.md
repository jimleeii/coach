---
title: "Runtime budget controls"
description: "Retry, parallelism and runtime limits that prevent runaway orchestration."
owner: "jimleeii"
status: "draft"
version: "2.0"
---

Define runtime limits and behaviors to prevent runaway orchestration, infinite recursion, or uncontrolled parallelism.

## Recommended defaults (tunable)

```yaml
orchestrator_runtime:
  # Maximum nested dispatch depth (how many times the orchestrator may recursively dispatch)
  max_dispatch_depth: 3

  # Maximum retry attempts for a failed subagent task before escalation/block
  max_retries: 1

  # Maximum number of agents dispatched in parallel for a single user request
  max_parallel_agents: 2

  # Maximum allowed growth of conversational/contextual state (approx. characters)
  max_context_growth_chars: 20000

  # Minimum cooldown between dispatch waves (seconds)
  dispatch_cooldown_seconds: 2

  # Absolute cap on concurrently active agents in a session (safety cap)
  max_total_active_agents: 10
```

## Behavior when limits are hit

A limit that marks work `blocked` blocks the affected progress item, not the whole task: continue the other ready items (Completion loop in `Workflow.Policy.md`).

- If `max_dispatch_depth` is exceeded: stop further dispatching and mark the workflow `blocked` with a clear reason and suggested user actions.
- If `max_retries` is exceeded for a subagent: escalate to human operator or surface explicit `blocked` status depending on criticality.
- If `max_parallel_agents` would be exceeded: queue lower-priority tracks or degrade to sequential execution.
- If `max_context_growth_chars` is reached: update `Progress.md`, then trim least-recent, low-salience context items and log the trimming action; if trimming is insufficient, mark as `blocked` and request user guidance.
- If any absolute cap (`max_total_active_agents`) is reached: refuse new dispatches until active agents complete; surface a wait/queue message.

## Overrides and audit

- Overrides require explicit user confirmation and must be logged with reason, approver identity, and timestamp.
- All limit-trigger events must be logged to `Behavior-Log.md` with evidence and mitigation steps.

## Testing and acceptance

- Add acceptance tests that simulate deep dispatch recursion, repeated failures, and heavy parallelism to validate enforcement and logging.

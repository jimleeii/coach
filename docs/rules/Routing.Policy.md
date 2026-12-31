---
title: "Routing policy"
description: "Dispatch path classification and skill selection."
owner: "jimleeii"
status: "draft"
version: "2.0"
---

Centralize the Orchestrator routing rules so changes do not require editing the core runtime.

## Key rules

- Classify each task as exactly one of `direct`, `single-agent`, `multi-agent`, or `concurrent` before dispatch; take the narrowest path that fits, in that order.
- The mandatory code review gate in `Workflow.Policy.md` does not count toward the path: one implementer plus its review is `single-agent`.
- Use `dispatching-parallel-agents` when 2+ independent tracks can run in parallel.
- Limit domain skills to at most 2 per dispatched task unless explicitly requested.
- Retry and escalation:
  - Re-run discovery once on a blocked selection.
  - Retry selection once; if still blocked, produce `blocked` with recommended override.
- Respect `max_orchestration_cycles` (default 3) for each progress item to avoid infinite loops (see Completion loop in `Workflow.Policy.md`).

### Skill selection

Choose skills for each dispatched task from the skills installed in the client:

1. Keep the skills whose description matches the task and whose required tools the role can use.
2. Take the narrowest skill first: the one that covers the task with the least beyond it.
3. Between equally narrow skills, take the one most recently used in accepted work, according to `.wiki/orchestrator/Skill-Usage-Log.md`.
4. A skill the user names or excludes overrides steps 2 and 3.
5. If no skill matches, dispatch without one and say so in the log. Never invent a skill name.

The limit of 2 counts domain skills. Skills that a rule requires, such as `prompt-optimizer`, do not count.

Name the chosen skills in the subagent's task prompt.

Storage: Keep routing mode state in `.wiki/orchestrator/Runbook.md` as checkpointed entries.

Change process: Small routing updates should be applied here and validated with 2 sample tasks.

## Pseudocode

```text
# Pseudocode: Classify incoming user request for dispatch path

function classify_request(request):
  # Quick checks that force 'direct'
  # Implementation work is never direct (Workflow.Policy.md)
  if is_trivial_request(request) and no_external_dependencies(request) and not is_implementation_work(request):
    return 'direct'

  # Detect architecture-level or cross-service design needs
  if mentions_system_design(request) or requires_new_components(request) or is_complex_feature(request):
    return 'multi-agent'  # Architect + Dev, then the review gate

  # Detect single-subsystem implementation tasks
  if is_feature_request(request) and scope_is_single_service(request) and not high_risk(request):
    return 'single-agent'

  # Detect parallelizable independent tracks
  if has_independent_subtasks(request):
    return 'concurrent'  # with dispatching-parallel-agents skill

  # Default safe path
  return 'single-agent'

# Usage: call classify_request during intake to choose dispatch path.
```

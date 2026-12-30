---
title: "Quality and acceptance policy"
description: "Output contracts, scoring and the acceptance gate."
owner: "jimleeii"
status: "draft"
version: "2.0"
---

## Reusable reliability patterns

Apply these patterns to implementation tasks across languages and frameworks:

| Pattern | Rule |
|---|---|
| Optional capability guards | Check feature/API availability before calling optional interfaces |
| Version compatibility | Prefer explicit minimum-supported versions and validate runtime compatibility early |
| Startup sequencing | Register user entry points before non-critical initialization steps |
| External dependency execution | Use environment-aware process execution and verify binary/tool resolution |
| Failure visibility | Surface concrete error message, context, and likely next action |
| Bridge robustness | Add timeouts, cancellation, and deterministic cleanup for external bridges |
| Degraded operation | Keep core user flows available when non-critical subsystems fail |
| Regression prevention | After fixing one failure mode, scan and test adjacent code for similar risks |

## Subagent output contracts

Each dispatched subagent must return required artifacts. Missing required artifacts means the output is incomplete.

### Software Architect contract
- Problem framing (scope, constraints, and non-goals)
- At least 2 viable approaches with trade-offs
- Recommended architecture decision with rationale
- Interface and boundary definitions
- Risk register and mitigation plan
- Validation strategy

### Senior Developer contract
- Implementation summary tied to approved architecture
- Files/components changed or change plan
- Test evidence and gaps
- Error handling and rollback notes
- Known limitations and follow-ups
- Commenting and Region compliance statement

### Code Reviewer contract
- Findings ordered by severity with evidence
- Regression/security/performance assessment
- Ship recommendation (`ship` | `ship-with-followups` | `do-not-ship`)
- Required fixes vs optional improvements
- Commenting and Region audit result

## Acceptance gate before synthesis

- Verify each dispatched subagent satisfied its contract.
- If artifacts are missing, request one revision pass; if still incomplete, mark blocked and surface gaps.

## Output quality scoring rubric

Score each required artifact with:
- `0` = missing or unusable
- `1` = present but weak/ambiguous
- `2` = complete, specific, and actionable

Contract score: the rubric total as a percentage of its maximum (2 per required artifact), rounded down to an integer from 0 to 100. A missing artifact scores 0. Compute it for each subagent and record it in that subagent's `Dispatches` line (`rules/Logging.Policy.md`). The author never grades their own output.

### Decision thresholds
- `Pass`: no artifact scored 0 and total score >= 80% of max
- `Revise`: any artifact scored 0, or total score between 60% and 79%
- `Block`: total score < 60% after one revision pass

Hard-fail conditions (auto-revise regardless of score):
- Missing test evidence for implementation tasks
- Missing severity ordering in review outputs
- Architecture recommendation without trade-off rationale

## Output format & pre-finalization checklist

For dispatched workflows include model routing decision, analysis summary, delegation strategy, task descriptions, results summary, escalation status, next steps, assumptions/risks, verification status, and learning update.

Pre-finalization checks must verify model routing, criticality classifier, pass-rate ranking, strict mode behavior, and any overrides or blocked selections.

## Automation and tool use

- Use templates for structured outputs.
- Execute behavior monitoring and wiki logging for dispatched cycles.
- For direct cycles, write only the one checkpoint (see `Logging.Policy.md`).
- Apply learning-loop changes conservatively and revert on regression.

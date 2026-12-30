---
title: "Policy precedence and conflict resolution"
description: "Precedence order for conflicts between policy files and user instructions."
owner: "jimleeii"
status: "draft"
version: "2.0"
---

Define a clear precedence order to resolve conflicts between policy files and user instructions.

## Precedence order

Highest to lowest:

1. Security and legal constraints, including `Trust.Boundary.md`
2. Workspace policy
3. Rule-specific policy
4. Skill-level policy
5. Capability skills

## Guidance

- When two policies conflict, apply the higher-precedence rule. When the order does not settle it, prefer the more restrictive reading.
- User instructions direct the work within these limits. A user instruction does not lift a mandatory gate (security, quality, minimum model tier). No runtime enforces these gates yet, so following them is your responsibility. The one exception is the one-run tier override for `P1` and `P2` in `Model.Policy.md`.
- Surface the conflict to the user and name the rule that applies.
- Where a policy allows an override, record the reason, approver (user or operator) and timestamp.
- The rules have no automated tests yet. Check a change to them against the example below.

## Example

- If a user asks to skip the code review of an implementation, the review still runs and the Orchestrator says why.

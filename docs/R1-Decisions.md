---
title: R1 design decisions (T31 to T50 and the risk findings)
status: approved
---

# R1 design decisions (T31 to T50 and the risk findings)

Decisions for the items that [R1-Tasks.md](R1-Tasks.md) lists under group B. The owner approved D7 to D26 on 2026-12-31 by accepting every recommendation. The numbering continues from [R0-Decisions.md](R0-Decisions.md).

D27 to D31, at the end, answer what the risk tasks raised. D28 and D31 are written into the PRD and SAD.

D7 to D26 are not yet written into [SAD-SDD.md](SAD-SDD.md) or [PRD-SRS.md](PRD-SRS.md). Until they are, this file records the owner's choice where those documents say otherwise or say nothing.

Two of them change the scope of R1: D20 brings the absolute-path clause for client files forward from R2, and D21 brings NFR-POR-05 forward for the two R1 clients.

## T31. D7

**Question.** How plan and complete are called. The SAD names the phases and result fields but no input.

**Decision D7.** `request plan` and `request complete`, `--workspace <dir>`, one JSON document on standard input, validated against `request.schema.json`, size-bounded, read as UTF-8. The R0 `request` form stays. Prompt text never goes in arguments. New operations: `score`, `close`, `roles`, `skills match`, `skills index`, `models refresh`, `clients generate`. Define `signalTags` (named by FR-CLI-03, defined nowhere) as a list of fixed short strings.

Traces to: FR-CLI-01, FR-CLI-03, FR-CLI-05.

## T32. D8

**Question.** What one ticket covers. The SAD ledger has one item per ticket, but its sequence shows one ticket for two concurrent items.

**Decision D8.** One ticket is one subagent invocation for one progress item, and one cycle. A plan issues one ticket, or two for `concurrent`. `multi-agent` is a chain of plan calls under one task key. The runtime checks the proposed class for consistency: `direct` and `single-agent` have one item, `direct` never an implement role; `concurrent` has two or more items.

Traces to: FR-DSP-02, FR-DSP-03, FR-DSP-05, FR-DSP-12, FR-DSP-15.

## T33. D9

**Question.** What `direct` means at run time. PRD and SAD give it one subagent call; `rules/Routing.Policy` and `rules/Workflow.Policy` let the coordinator answer itself, which FR-DSP-01 forbids for deliverables.

**Decision D9.** Follow PRD and SAD: any deliverable takes a ticket. A reply that delivers nothing (a clarifying question, a status answer) needs no cycle. Fix the rules text when seeding.

Traces to: FR-DSP-01, FR-PER-01.

## T34. D10

**Question.** When grades arrive. The grade comes from the reviewer (A-35) and no grades means fail (FR-CTR-06), yet SAD section 6.6 passes the gate before the review exists.

**Decision D10.** Completing a work ticket checks sections, missing artifacts, hard-fail conditions and evidence, then holds the result. The score and verdict are computed when the review or challenger ticket completes with grades. Results that need no review take the coordinator's grades at completion. The one revision pass starts from either point.

Traces to: FR-CTR-03, FR-CTR-04, FR-CTR-06, FR-DSP-07, FR-DSP-13.

## T35. D11

**Question.** The handoff and evidence format, and where checklists live. FR-ROL-01 puts the checklist in the manifest; FR-CTR-01 and SAD C-08 put it in one quality policy.

**Decision D11.** Handoffs are JSON in the complete input, with artifacts keyed by id. The manifest owns the ids, rubric and evidence types; the quality policy skill owns each item's wording under the same id; a test fails when the id sets differ. Evidence artifact references resolve only inside the workspace or the log store.

Traces to: FR-CTR-01, FR-CTR-02, FR-CTR-08, FR-ROL-01, FR-ROL-03.

## T36. D12

**Question.** Who challenges a design. Capabilities are only design, implement, review and plan, and gates may not use role names.

**Decision D12.** Challenger: a holder of both design and review (the Architect manifest declares both). Code review: a holder of review without design, else any holder of review. Then explicit request, priority, id.

Traces to: FR-DSP-07, FR-DSP-13, FR-ROL-04.

## T37. D13

**Question.** Retry counting. FR-DSP-14 allows one retry and says the revision pass is it; SAD section 6.6 lets a do-not-ship rework run until the third cycle.

**Decision D13.** The one retry covers a failed, missing or revise result. A do-not-ship rework counts only against the 3-cycle budget.

Traces to: FR-DSP-05, FR-DSP-13, FR-DSP-14.

## T38. D14

**Question.** The canonical policy tree. `rules/` is current policy; FR-SKL-01 allows one tree and PRD Appendix C.3 leaves the choice open.

**Decision D14.** Move the policy into `skills/<name>/SKILL.md`, one skill per domain, marked as policy so it is never matched as a capability skill. Remove `docs/rules/` in the same change and update `check_package.py`, `INSTALL.md` and `docs/README.md`.

Traces to: FR-SKL-01, FR-SKL-02.

## T39. D15

**Question.** The closed skill-tag list (FR-SKL-11 says it is not chosen) and which capability skills ship.

**Decision D15.** Tags: `architecture`, `implementation`, `testing`, `review`, `security`, `debugging`, `documentation`, `planning`, `python`, `csharp`, `markdown`. Ship no capability skill in R1; prove matching with test-package fixtures. `self-check` stays a probe and is not indexed.

Traces to: FR-SKL-11, FR-SKL-13, FR-SKL-04.

## T40. D16

**Question.** Model inputs the design does not place: the global default, the cycle or task model, local sources, and a role model (FR-MDL-01 has it; FR-ROL-01 and the SAD manifest have no field).

**Decision D16.** Add an optional `model` field to the manifest. The global default is in a per-user file, never the workspace. The task model arrives in the plan input. Local sources are what the plan input reports as available, plus a client command only where T24 or T25 found one. With no candidate and no floor, dispatch proceeds with model `client-default`.

Traces to: FR-MDL-01, FR-MDL-04.

## T41. D17

**Question.** Providers and "provider configuration", which the SAD relies on but never defines; the tier table format.

**Decision D17.** Anthropic and OpenAI in R1, each with a fixed endpoint and one credential variable name held in C-10. No configurable endpoint. Tier table `tiers.toml` in the per-user data folder. Other providers are added later.

Traces to: FR-MDL-05, NFR-SEC-02.

## T42. D18

**Question.** What `roles` add, update and remove mean when only shipped manifests load (FR-ROL-02 against the R1 order constraint), and where that state lives.

**Decision D18.** State in the per-user data folder. `validate`, `enable`, `disable` and `remove` work on shipped roles. `add` and `update` accept only a manifest byte-identical to a shipped one; anything else is refused, naming R4.

Traces to: FR-ROL-02.

## T43. D19

**Question.** Reporting "advisory". FR-PER-20, FR-DSP-16, FR-DSP-17, FR-SEC-15 and FR-SEC-16 say the status operation reports it, but that operation is FR-HST-06, in R2.

**Decision D19.** Every request result carries `enforcementLevels`, which meets these criteria in R1. R2 reports the same table from status. List the guarantees once, in C-10.

Traces to: FR-HST-04, FR-PER-20.

## T44. D20

**Question.** Client files before install exists. A bare `orchestrator` name is found in the current folder first on Windows, so a cloned repository could supply the program (T-E-14). The absolute-path rule is scheduled for R2.

**Decision D20.** `clients generate --entry <absolute path>` is required and writes per-user files and the policy tree they point to; nothing generated is committed except test fixtures with a placeholder path. This brings the absolute-path clause forward into R1.

Traces to: FR-HST-03.

## T45. D21

**Question.** Whether R1 declares the two clients supported, and what "deny form" means with no hooks (NFR-POR-06).

**Decision D21.** Run and record the R-CHK-1 load test for both in R1, then declare them supported. This brings NFR-POR-05 forward for two clients. Deny form is the text the adapter gives the coordinator for a blocked or refused result.

Traces to: FR-HST-01, NFR-POR-06.

## T46. D22

**Question.** Store format: checkpoint pages, mode state, and growth. A dedupe index and a usage page that grow with history break NFR-PRF-03.

**Decision D22.** Monthly `Behavior-Log-YYYY-MM.md` and `Skill-Usage-Log-YYYY-MM.md`, the names the policy already uses. Mode state and ledger are JSON. Store format version 1; an R0 store is version 0 and is migrated after a backup. Keep the newest 1,000 fingerprints; read only the last 64 KiB of the usage page.

Traces to: FR-PER-02, FR-PER-14, FR-PER-12, NFR-OPS-01.

## T47. D23

**Question.** The secret shapes of A-39, named only by category.

**Decision D23.** PEM private-key blocks; `ghp_`, `gho_`, `ghs_`, `github_pat_`, `sk-`, `sk-ant-`, `AKIA`, `xox` and `AIza` tokens; values assigned to names containing password, secret, token or api key; the values of the provider credential variables.

Traces to: NFR-PRV-01, NFR-SEC-02.

## T48. D24

**Question.** The lock. SAD and PRD D-3 expect a declared cross-platform lock library; R0 built its own, non-waiting, and the runtime has no dependencies.

**Decision D24.** Extend `foundation/locking.py` with a bounded wait (2 s, then deny) on the resolved path, add no dependency, and amend D-3 before R3. The Windows mutex name is per logon session; record that as a residual.

Traces to: FR-DSP-12, NFR-MNT-01.

## T49. D25

**Question.** A ledger or mode file shipped inside a cloned repository could carry accepted designs or settings.

**Decision D25.** The ledger and mode state record a random per-user installation id; a file with another id is unreadable, so planning is denied with the file named.

Traces to: FR-DSP-08, FR-DSP-12, NFR-SEC-01.

## T50. D26

**Question.** Exit status 3 is required by FR-CLI-02 and D6 "from R1", but nothing rejects a record until the placeholder check of FR-PER-04 (R3).

**Decision D26.** Ship the status and its mapping in R1, tested with an injected writer rejection; R3 adds the trigger.

Traces to: FR-CLI-02.

## Decisions from the risk findings

The owner accepted the recommendations that followed T24 to T30 on 2026-12-31. The findings are in [R1-Findings-Clients.md](R1-Findings-Clients.md) and [R1-Findings-Build.md](R1-Findings-Build.md).

**Decision D27: delivery to Claude Code where only plugins may add agents and skills.** First try a plugin in a small experiment, after confirming that the managed policy allows it. Until the experiment has a result, T84 and T88 stay open for Claude Code. This qualifies D20 and D21.

**Decision D28: `SYSTEM` keeps access.** On Windows the user-only access list holds the user, `SYSTEM` and the administrators. This amends NFR-PRV-02 and the expected result of T28.

**Decision D29: other accounts lose access in R1.** Access is tightened as NFR-PRV-02 says, also where another tool had added an account or group. A sandboxed client may then be unable to read the store or data folder; that is decided for Codex in R2.

**Decision D30: the start-up result of T30 is accepted.** One set of 20 runs on a busy machine had a median over 400 ms; all others were under it. Nothing changes before slice 3.

**Decision D31: Linux needs the system CA certificates.** The `ca-certificates` package or its equivalent is a requirement of model refresh on Linux. The product ships no certificate bundle.


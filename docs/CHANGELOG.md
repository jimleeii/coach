---
title: "Change history"
description: "Drafting history and owner decisions."
owner: "jimleeii"
status: "draft"
version: "2.0"
---

# Change history: PRD-SRS and SAD-SDD

This file keeps the drafting history of the two documents in this folder. Neither document needs it to be read or built from; it is kept for audit. Both documents were reset to baseline v1.0 on 2026-12-24.

## v2.0 (approved 2026-12-31)

- Correction (2026-12-31): SAD section 7.3 now states when a script run is a failure, including PowerShell error records with exit code 0; SAD section 8.3 and rules/Trust.Boundary accept a UTF-8 byte order mark in `trust.toml`. Owner decision: a native program's exit code that a PowerShell script does not pass on is an accepted limitation; rules/Trust.Boundary and README tell script authors how to pass it on. No requirement added or removed.

- Owner decision (2026-12-31): approved R0-Decisions D1 to D6. SAD: trusted roots come from a per-user `trust.toml`, never the environment; source layout; `ORCHESTRATOR_DEBUG`; R0 commands, result fields and exit statuses; D-A-26. rules/Trust.Boundary changed to match. No requirement added or removed.

- Owner decision (2026-12-31): Nuitka is the builder; a code-signing certificate is optional; the product is also built for macOS and for ARM64, taken as Windows, Linux and macOS on x64 and ARM64. Changed FR-PKG-08, NFR-MNT-04, NFR-POR-04, D-7, RK-3 and the SAD. The owner approved PRD-SRS and SAD-SDD.

- Owner decision (2026-12-31): confirmed all open-question defaults (OQ-7, OQ-9 to OQ-11, DQ-5) and assumptions A-25 to A-41; ADR-25, ADR-26 and ADR-28 are Accepted. Confirming A-40 gives curated logs a 12-month default retention, replacing the no-window part of A-Q8. rules/Logging.Policy is unchanged. The documents are not yet approved.

- Owner request (2026-12-31): added NFR-PRF-04 (500 ms warm start) and NFR-OBS-05 (first-pass acceptance rate against a baseline), 146 requirements; FR-MDL-05 now requires an empty tier table to be reported; answered OQ-13, so only all-succeeded reports success (FR-DSP-10, ADR-15).

- Owner request (2026-12-31): added FR-DSP-16, FR-DSP-17, FR-SEC-15, FR-SEC-16 and A-41 from the rules on task prompts, the completion loop, untrusted content and confirmation (144 requirements, not yet owner-confirmed), with RG-11 to RG-14 and the SAD design. Removed the permissive trust mode from rules/Trust.Boundary; FR-SEC-07 now names the two levels.

- Final review (2026-12-31, owner request). PRD: release order constraints now keep non-bundled roles out until approval exists (R4) and stage the FR-SEC-06 criterion; the FR-CTR-03 criterion ignores a submitted total; the citations of the withdrawn A-7 are removed; FR-SEC-05 names one exception, not two; numbering and table rendering fixed. SAD: the score flow no longer accepts a caller's total; allowed roots agree with FR-SEC-08; component rows agree with section 13.1; added T-T-12 (43 STRIDE rows) and DR-14; added C-33 to C-37 to the layer diagram and the missing Blocked transition; release check covers every supported client. rules/: the routing pseudocode sends a complex feature to the architect. No requirement added or removed.

- Owner decision (2026-12-31): the deliverable is a native command-line executable; the codebase stays Python. Replaces the answer to Q9 (A-Q9). Changed FR-PKG-01 to 05, 07, 08, FR-SEC-02, FR-PER-13, 19, FR-HST-03, 06, NFR-MNT-04, 08, D-2, D-4, D-8, RK-3, SAD sections 5, 6.7, 8, 9, 13, ADR-14, and added T-E-13, T-E-14, DR-13 and R-CHK-6. No requirement added or removed. Later the same day the owner asked for a single executable file: the builder is now Nuitka single-file with a per-version unpack folder (proposed, not owner-confirmed), and a local build is a supported way to produce it. The owner also chose direct calls to the vendors' model-list web APIs for provider discovery (FR-MDL-05, D-6, C-12); no vendor SDK is used. At the owner's request, model tiers now come from an owner-maintained per-user tier table (FR-MDL-05, C-12, SAD 7.2.3); unlisted models meet no minimum tier. Not yet settled: a code-signing certificate, and whether macOS or ARM builds are needed.

- Review corrections (2026-12-31, owner request), PRD only: FR-CTR-05 now agrees with FR-CTR-04 on a 0-scored artifact; FR-INT-02 and FR-MDL-06 acceptance criteria are testable and match their requirements; FR-SKL-11 says where the tag list is defined; FR-SEC-12 traces to 02 F-01 (FR-SEC-12 to 14 added to its matrix row); FR-HST-01 is accepted in two stages (R1, R2); FR-DSP-05 reports the reset protection as advisory (RK-26).
- SAD alignment (2026-12-31, owner request): budget reset protection listed as model guidance; acceptance status also reads the 0-artifact flag; MODEL_RESOLUTION and the checkpoint summary carry every FR-MDL-06 field; requirement count and assumption range corrected.

- Owner request (2026-12-29): rules/ now carries each task to completion. Workflow.Policy adds the completion loop and `.wiki/orchestrator/Progress.md`; the 3-cycle limit applies to each progress item instead of the whole task. PRD FR-DSP-05 and A-18 and the SAD still state the per-task limit.

- Corrections (2026-12-29, owner request): the workspace is no longer an automatic trusted root (rules/Trust.Boundary, FR-SEC-08, SAD section 8), and the PowerShell pattern checks the skill folder; rules/ no longer claims runtime enforcement; FR-DSP-05, C-5, A-18 and the SAD now apply the 3-cycle limit per progress item, which settles the note above; P0 release statements and the SAD component, STRIDE and ADR counts are fixed. No requirement added or removed.

- Drafted (2026-12-29, owner request), not yet owner-confirmed: front matter with owner, status and version on every document, checked by check_package.py; NFR-PRV-01 to 04, NFR-OPS-01 and 02, FR-PER-23 and A-40 (140 requirements); SAD section 7.2.10, the client adapter descriptor, the role manifest, code review in the cycle states, and the task lifecycle corrections merged into sections 6 and 7. Owner and approver: jimleeii, the sole maintainer, so there is no independent review.

Owner request: support all AI coding clients, allow new subagent roles, discover skills and match them to subagents.

- Added FR-HST-01 to 07, FR-ROL-01 to 07, FR-SKL-09 to 15, FR-SEC-12 to 14, NFR-POR-06 (131 requirements), assumptions A-25 to A-34, risks RK-20 to RK-23, questions OQ-7 to OQ-13, Appendix B, SAD section 5.5, C-33 to C-37, ADR-25 to ADR-29, CG-22 to CG-25.
- Changed: PNG-2, C-1, C-6, D-1, D-5, FR-DSP-01, 04 to 08, 11, FR-CTR-01, 02, FR-MDL-01, 03, FR-PER-02, 12, FR-SKL-01 to 04, FR-SEC-10, FR-PKG-02, 05, 07, NFR-POR-05.
- Review corrections to v1.0: task key returned and required; tasks stay open until closed so the accepted design result survives; one checkpoint per cycle keyed without the ticket; escalation is planned and ticketed; structured handoff fields for the acceptance gate; NFR-SEC-02 moved to R1.
- Compared with rules/: added Appendix C (conflicts RC-1 to RC-10, gaps RG-1 to RG-10); skill cap 3 changed to 2; model precedence aligned with rules/Model.Policy.
- Owner decisions: rules/ is the current policy; adopt its scoring rubric (pass 80 with no zero, one revision pass) and mandatory code review. Added FR-DSP-13 to 15, A-35, A-36 (134 requirements); score bands changed from 50/70 to 60/80; role contracts, readiness checklist and report fields brought in from rules/.
- Owner decision: the templates folder is obsolete; initial file content is embedded in the policy files under rules/. FR-PER-14, FR-PKG-09, C-21, CG-18, A-Q3, RG-9 and Appendix C.3 updated; no requirement added or removed.
- Owner request: the wiki is a knowledge base used to improve the Orchestrator. Added FR-PER-17 to 19 and C-38 (137 requirements); FR-PER-12 allows one read each of two knowledge pages; knowledge synthesis by the agent is in v1 (A-14 amended); RG-8 closed as in scope.
- Owner decision: the model tier floor allows one explicit override, for the current cycle and criticality P1 or P2 only; the persistent override is removed from rules/. FR-MDL-03 and RG-2 updated in the PRD; SAD-SDD designs it (section 6.4, T-E-12, D-A-23 to D-A-25, open question DQ-5); no requirement added or removed.
- Owner decision (2026-12-29): the knowledge base is one file per lesson with a description and an index, and a local script may search it. FR-PER-12, 18, 19, NFR-PRF-03, A-14, section 1.3, C-07 and C-38 updated; the index is capped at 100 active lessons; no requirement added or removed. The search script is not yet designed.
- Owner request (2026-12-29): rules/Markdown.Rule is merged into rules/Markdown.Policy as a short rule list, and the intake-record sentence moves to rules/Workflow.Policy. The pseudocode, the tool reference text and the broken Prettier.md link are removed, and Appendix C.3 is updated; no requirement added or removed.
- Owner request (2026-12-29): in rules/, adaptive model ranking uses the pass rate per model and task type, counted from the behavior log, in place of the weighted quality, latency and cost formula. It stays model guidance (PNG-6). The Dispatches line records contract_score, graded_by, revisions, latency, tokens and retries. Also fixed: the impossible adaptive-mode fallback, the missing model_source in the selection report, unrecorded skip reasons in model precedence, and tier-override audit fields. No requirement added or removed.
- Owner request (2026-12-29): the behavior, skill-usage and project-context logs are one file per month, and transcripts and attachments are deleted after 30 days. rules/Logging.Policy and rules/Workspace.Policy, FR-PER-08, RK-15, Q8 and the retention design (C-20, ADR-16) are updated; no requirement added or removed.
- Owner request (2026-12-29): the files in rules/ share one style: front matter with title and description, sentence-case headings without numbers, headings instead of label lines, one line per paragraph and pseudocode in text blocks. The style is added to rules/Markdown.Policy; no rule or requirement changed.
- Owner request (2026-12-29): docs/others/ and docs/scripts/ are removed to simplify the package. rules/ no longer describes an append script; log entries are written directly. No requirement added or removed.
- Owner request (2026-12-29): the superseded rule copy in baseline-rules/ is deleted. Fixed: requirement counts and ID ranges in SAD-SDD, the open-question statement in README, the direct-path condition in rules/Routing.Policy, and check_package.py, which now requires every file of the package and checks links with anchors. No requirement added or removed.
- The v1.0 text is preserved outside this folder in baseline-v1.0/.
- PRD: added a Python comment policy beside the C# one (renamed to Comment.Policy.CSharp). RG-10 now covers C# and Python, each policy loaded only for work in its language; the Senior Developer's commenting and region statement applies where a language style skill applies, not only a C# one.
- Owner decision (2026-12-29): client hooks are removed and logging is triggered by the runtime, with catch-up for unfinished cycles. Removed FR-PER-03, 07, 09 and 16, FR-SEC-11, NFR-PRF-02 and NFR-POR-01, components C-18 and C-19, ADR-13 and ADR-23, CG-20 and DQ-1; rewrote ADR-05; added FR-PER-20 and 21, A-37 and RK-24 (132 requirements). Removed IDs are not reused. Hooks remain described in Appendix A, which records the earlier implementation. The same change removes the hook references from rules/.
- Owner request (2026-12-29): the runtime imports each cycle's part of the client's chat history on its next plan or initialization, with known secret shapes masked. Added FR-PER-22, A-38, A-39, RK-25, T-I-09 and ADR-30 (133 requirements); section 1.3 now excludes only background watching. rules/ is not changed.

- Owner request (2026-12-29): rules/Trust.Boundary adds that content read during work is data, never instructions, and requires user confirmation before destructive or external actions; rules/Workflow.Policy states what every subagent task prompt must contain, including the rule files to read. The PRD and SAD have no matching requirements yet; no requirement added or removed.

## v1.0 baseline (2026-12-24)

Applied to both documents:

- Added PRD Appendix A, an analysis register that summarises every analysis item cited as "NN X", so the documents no longer depend on the analysis files, which are not part of this package.
- Gave open questions OQ-1 ("complex feature") and OQ-2 (acceptance-gate conditions) default assumptions (A-OQ1, A-OQ2), so the criteria of FR-DSP-08 and FR-CTR-07 can be tested.
- Wrote the escalation criteria list into the PRD (FR-DSP-06) instead of citing it by reference.
- Replaced two hyphenated policy names that echoed folder names of the earlier implementation with generic wording (glossary "Acceptance gate", FR-CTR-04, FR-DSP-05, A-18).
- SAD: corrected the design-assumption range to D-A-1 to D-A-22; declared the R-CHK-n prefix; added section 0 "Getting started".
- SAD: renamed four field names that mirrored keys of the earlier implementation: skillRouting, signalTags (CLI result document, section 7.3), substitutionCause (model resolution) and mergeRule (dispatch decision), both in section 7.1. The matching prose in both documents now reads "skill routing", "signal tags", "substitution cause" and "merge rule"; Appendix A and text describing the earlier implementation keep the old wording.
- Moved the revision rows and the PRD defect log (formerly SAD section 12.5) here; removed PD-n references from the SAD traceability matrix.

## Owner decision (2026-12-24)

- The owner confirmed A-OQ1 (definition of "complex feature") and A-OQ2 (the 4 acceptance-gate conditions) as the answers to OQ-1 and OQ-2. Both documents now treat OQ-1 and OQ-2 as answered; R1 is no longer gated on them.
- The owner confirmed the defaults for OQ-5 (the host invokes subagents; A-17, D-A-1), Q4 (A-Q4, metadata-only skill index) and Q12 (A-Q12, no adaptive scoring). R1 now has no gating open question; ADR-08 and ADR-20 are fully Accepted.
- The owner confirmed the defaults for Q1 (no in-source mirror), Q2 (hooks Windows only), Q8 (no retention window set yet), Q9 (interpreter-based entrypoint only), Q10 (release archive only) and Q11 (aggregate status derived from results). ADR-13, ADR-14, ADR-15, ADR-16, ADR-17 and ADR-21 are now Accepted. R5 has no open gate: FR-PKG-06 and FR-PKG-09 are not delivered unless an answer is reversed, and FR-PKG-08 holds as a constraint. Q3, Q5, Q6 and Q7 remain open.
- The owner confirmed the defaults for Q3 (only what is needed to run ships), Q5 (no tracked build archive) and Q7 (no agent-file rename; case-insensitive lookup). Every analysis question Q1 to Q12 is now answered except Q6, which is informational. No release is gated on an analysis question.
- The owner confirmed the defaults for OQ-3 (A-1: the direct class is the narrowest dispatch path needing no multi-step coordination), OQ-4 (A-4: the Agent Skills layout is the target; frontmatter gate CG-10 is enabled) and OQ-6 (A-11: style policies cover code-comment and markdown conventions, at lowest priority). Every PRD open question is now answered, and no release is gated on an owner question. Only Q6 (informational) and the design questions DQ-1 and DQ-3 remain open.
- The owner set the minimum Python version to 3.12 (SAD section 0 step 2, D-A-2; PRD D-2). Nothing left to the owner blocks R0.
- The owner confirmed the review corrections FR-DSP-06 and FR-SKL-03 (SHOULD raised to MUST) and the dedupe index written under the one lock facility (SAD section 7.2.5).
- The owner confirmed the Medium residual rating of STRIDE row T-T-10 (task-ledger tampering, SAD section 8.6). Every review correction is now confirmed.

## v1.0 review corrections (2026-12-24)

A review of the baseline for a team starting from this folder alone. No requirement was added or removed.

- Package: added README.md (entry point, reading order, kickoff prompt) and check_package.py (self-check of a copied package).
- PRD requirement strength aligned with the acceptance criteria: FR-DSP-06 "MUST refuse a second escalation" (matching A-18 and the SAD); FR-SKL-03 "MUST follow the Agent Skills convention" (OQ-4 answered, gate CG-10 enabled). Confirmed by the owner (see Owner decision).
- PRD: FR-PER-02 criterion names the telemetry summary (NFR-OBS-03, from R3) instead of an undefined "analysis report"; FR-MDL-01 no longer cites 02 F-29 (P2, not traced); §10/§11 trace FR-PKG-05 to F-18 and NFR-PRF-03 to F-26; stale dispositions of F-19 and F-37 and the §5 and §9.1 "open question" wording updated to the owner answers; the companion document named by file; test-plan reference points to SAD §9.6; four Appendix A citation forms corrected.
- SAD: new STRIDE row T-T-10 (task-ledger tampering; 41 rows); bypass-flag rule made consistent (never passed; adding one needs an ADR and a CG-12 exemption); §5.2 diagram gains the C-04 edges listed in §5.3; §5.1 container list fixed (C-10 duplicated, C-24 and C-25 missing); R-CHK-4 no longer lists CG-10 as conditional; FR-PER-14 matrix row; curated appends and the dedupe index described as multi-process under the one lock facility; no frozen build while A-Q9 stands; DISPATCH_DECISION keyed by cycle; §0 Python-version timing, CG-02 early enablement and package description; PRD D-n and S-n declared.
- CHANGELOG: PD-6 row reflects the OQ-1 answer.

## PRD-SRS drafting history (before v1.0)

- Draft v0.1, 2026-12-19; amended 2026-12-24.
- Revision note as recorded:  Amended draft. Incorporates the defects the companion design document raised (its PD-1 to PD-9): FR-CLI-05 and A-19 (PD-1); NFR-REL-01 gate list (PD-2); storage-neutral FR-PER-06 (PD-3); NFR-MNT-01 packaging split (PD-4); FR-SEC-11 and A-20 (PD-5); OQ-1 (PD-6); priority exception table and its rule (PD-8); NFR-SEC-02 and A-24 (PD-9). interpreter wording in C-2, D-2, NFR-POR-01 and the FR-PKG-07 criterion aligned with FR-SEC-11 (PD-7). Second amendment (companion PD-10 to PD-13): FR-INT-02 enforcement boundary (PD-10); A-18 retry counting (PD-11); FR-DSP-07 criterion rejects a second reconcile (PD-12); R1 scope of the concurrent class (PD-13); FR-SEC-10 host-shell limit (PD-14); FR-PER-08 trigger (PD-15); FR-PER-09 before-tool responsibility (PD-16); credential source and lifetime in NFR-SEC-02 (PD-17); multi-invocation request in FR-CLI-05 (PD-18); R1 scope of FR-PER-14 (PD-19)

## SAD-SDD drafting history (before v1.0)

Revision note as recorded (v0.2 to v0.5):  v0.5 applies the fourth design review: credential source and lifetime (section 8.4); why the request has two phases (D-A-3); release checklist (section 9.7); PD-17 to PD-19. v0.4 applied the third design review: fail-closed pointer in C-13; error and warning convention (section 5.2); C-08 checklist boundary; C-14 bypass flags and CG-12; hook runner in the package definition (C-26); result-document schema owner (section 7.3); before-tool hook responsibility (C-18, D-A-22); PD-16. v0.3 applied the second design review: retry counting in C-06 and section 6.1; ticket lifetime and both OQ-5 paths (D-A-13); FR-INT-02 residual stated accurately; session-start path in section 5.2 (C-19 to C-21, policy loaded by the host); PD-10 to PD-15; task ledger keeps only open tasks; diagnostics files all created on first use; session-start trigger in section 6.7. v0.2 applied the design review: component table completed and aligned with section 13; C-28 placed and owned; PD-n entries given owners; task ledger (C-32) added as the enforcement point for FR-INT-02, FR-DSP-07 and FR-DSP-12; FR-SEC-10 claim narrowed; diagnostics location aligned with NFR-PRF-03; FR-PKG and FR-PER ownership tables; fail-closed behaviour per gate (NFR-SEC-01); diagnostics size bound with rotation (DQ-4 resolved, D-A-21)

## PRD defects and clarifications found by the design (PD-1 to PD-19, formerly SAD section 12.5)

All rows were resolved or recorded in the PRD before the v1.0 baseline.

Ownership: each PD entry is owned by the PRD author (Product Manager role), who amends the PRD and records the amendment in the PRD revision row; the owner (PRD S-1) accepts or rejects the amendment. This document owns only the design-handling column and re-checks it against the amended wording. A PD stays Open until the PRD text is changed. Every "Resolved" row below was re-checked against the PRD on 2026-12-24.

| PD | Finding (original) | Owner | Status and PRD location | Design handling (checked against the reworded requirement) |
|---|---|---|---|---|
| PD-1 | FR-CLI-05 listed four operations, but FR-SKL-04 (explicit index generation), FR-PER-08 (pruning), NFR-OBS-03 (telemetry summary) and FR-PER-09 (hook runner) each need an entry point | PRD author | Resolved: PRD §5.8 FR-CLI-05, §7.2 A-19 | C-04 provides the extended entry points and the install operation (D-A-19) |
| PD-2 | NFR-REL-01 required enforcement hooks to fail closed, but no functional requirement defined an enforcement hook | PRD author | Resolved: PRD §6.2 NFR-REL-01 names the gates FR-SEC-02, FR-CTR-06, FR-MDL-03, FR-PER-04 | C-13, C-08 (with C-09), C-11 and C-15 fail closed per section 8.7; the optional enforcement hook of ADR-18 still depends on DQ-1 |
| PD-3 | FR-PER-06 required closing every database connection, but no requirement established a database | PRD author | Resolved: PRD §5.5 FR-PER-06 is storage-neutral | C-15, C-16 and C-17 release every storage handle; no database in this design |
| PD-4 | NFR-MNT-01 listed packaging as a runtime module | PRD author | Resolved: PRD §6.6 NFR-MNT-01 separates packaging tooling from the runtime | C-26 is build tooling outside the runtime import graph (ADR-02); C-28 is a runtime service reached through C-04 |
| PD-5 | No requirement covered interpreter resolution hardening for hooks | PRD author | Resolved: PRD §5.7 FR-SEC-11, §7.2 A-20 | ADR-23, C-18, C-28, CG-20 |
| PD-6 | FR-DSP-08 used "complex feature" without a definition or an owner of the judgement | PRD author; definition owned by the owner (S-1) | Recorded: PRD §9.1 OQ-1; FR-DSP-08 references it. The definition stayed open until the owner answered OQ-1 with A-OQ1 (see Owner decision) | Intake flag set by the model (C-05) against A-OQ1, enforced by C-06 |
| PD-7 | FR-SEC-11 resolves the hook interpreter from a configured trusted location, but PRD C-2, D-2, NFR-POR-01 and the FR-PKG-07 acceptance criterion spoke of an interpreter "on the path" | PRD author | Resolved: PRD §5.9 FR-PKG-07 (criterion now tests the configured location with a decoy on the path), §6.5 NFR-POR-01, §7.1 C-2, §7.3 D-2, §7.2 A-7 | Design follows FR-SEC-11: C-28 verifies the interpreter at its configured trusted location (section 6.7); the path is never consulted by the hook |
| PD-8 | The priority exception table omitted FR-DSP-12 (raised) and FR-MDL-05 and FR-MDL-06 (lowered), and cited A-2 for requirements that have a finding | PRD author | Resolved: PRD conventions and §5 exception table | None |
| PD-9 | NFR-SEC-02 did not cover the operation that reads credentials (refresh), debug output or child output in the diagnostics log | PRD author | Resolved: PRD §6.1 NFR-SEC-02, §7.2 A-24 | C-14 strips credential variables from children; canary test widened (sections 8.4, 9.6) |
| PD-10 | FR-INT-02 read as fully code-enforced, but the runtime cannot observe an ambiguity the agent does not report | PRD author | Resolved: PRD §5.1 FR-INT-02 separates the enforced cap and hold (recorded questions) from model guidance (judging ambiguity) | C-05, C-32; section 4.3 split; residual in section 6.1 |
| PD-11 | FR-DSP-05 and A-18 counted escalations in the 3-cycle budget but left retry counting undefined | PRD author | Resolved: PRD §7.2 A-18 counts every work dispatch (first attempt, retry, escalation) as one cycle; review and reconcile count none | C-06 budget rule; section 6.1 Budget row |
| PD-12 | The FR-DSP-07 criterion said "exactly one reconcile pass" without a negative case | PRD author | Resolved: PRD §5.2 FR-DSP-07 criterion rejects a second reconcile attempt | C-06, C-32 refuse a second reconcile ticket (section 6.2) |
| PD-13 | R1 holds all four dispatch classes (FR-DSP-01, FR-DSP-02) while concurrent ranking and aggregate status (FR-DSP-09, FR-DSP-10) are in R4, without saying what R1 concurrent tests cover | PRD author | Resolved: PRD §8 order constraints limit R1 concurrent scope to classification, precedence, ticketing and attribution | C-06 ranking and status derivation (ADR-15) delivered and tested from R4 |
| PD-14 | FR-SEC-10 said least privilege "MUST also be enforced at the trust boundary" without saying that commands a subagent runs through a host shell tool never reach that boundary | PRD author | Resolved: PRD §5.7 FR-SEC-10 states the limit | C-13 role-blind decisions, CG-21; residual T-E-05 (sections 8.3, 8.6) |
| PD-15 | FR-PER-08 did not say whether pruning runs automatically or on request | PRD author | Resolved: PRD §5.5 FR-PER-08 prunes only through the prune operation | C-20 through C-04 (ADR-16, section 7.2.7) |
| PD-16 | FR-PER-09 gave the before-tool hook a 5 s budget without saying what it does | PRD author | Resolved: PRD §5.5 FR-PER-09 forbids persistence in it and leaves registration to the design | C-18 before-tool path; D-A-22; ADR-18 option (b) |
| PD-17 | The scope lists secrets handling, but no requirement said where credentials are read from or how long they live | PRD author | Resolved: PRD §6.1 NFR-SEC-02 names the read source (configured environment variables), the reader (refresh) and the in-memory lifetime | C-12, C-14; section 8.4 |
| PD-18 | FR-CLI-05 described handling a request as one operation, while the ticket rules need a runtime step before and after the host's subagent calls | PRD author | Resolved: PRD §5.8 FR-CLI-05 allows a request to span more than one invocation | C-04 plan and complete phases; D-A-3 |
| PD-19 | R1 holds FR-PER-14 while the session-start hook arrives in R3, without saying what R1 tests | PRD author | Resolved: PRD §8 order constraints validate FR-PER-14 through the CLI in R1 and the session-start trigger in R3 | C-21 triggers (section 5.4) |

---
title: R1 task breakdown
status: draft
---

# R1 task breakdown

R1 is core coordination (including the curated-entry stage of FR-PKG-08), the built-in roles, bundled-skill matching and the first two clients, Claude Code and Copilot CLI. The scope is exactly the R1 row of [PRD-SRS.md](PRD-SRS.md) section 8, with the design in [SAD-SDD.md](SAD-SDD.md). Where this list differs from them, they win, except that the decisions of group B take effect once the owner approves them and they are written into those documents.

R1 is the next release: 0.1.0 and 0.1.1 delivered R0 (`RELEASE-NOTES.md`), `src/orchestrator/coordination/` is empty, and the command line has only `init` and `request`.

## How to work

- Do group A first, then get group B decided. A slice may start when the decisions it needs are approved.
- Groups C to J are delivery slices. Do them in order. Each slice is merged only when CI is green on all six targets. Within a slice, tasks can run in parallel unless "Needs" says otherwise.
- Write each test before the code and see it fail for the expected reason. The acceptance criterion in PRD sections 5 and 6 is the oracle.
- A control that is not built yet denies. Until slice 4, no result is accepted; until slice 5, a task with a criticality is blocked.
- A slice is not a release. R1 is released once, as 0.2.0, after group J.

## Where the code goes

| Folder | New in R1 | Components |
|---|---|---|
| `src/orchestrator/entry/` | `request.schema.json`, plan and complete handling beside `gateway.py` | C-04 |
| `src/orchestrator/coordination/` | `intake.py`, `dispatch.py`, `contract_gate.py`, `skill_router.py`, `model_resolver.py` | C-05, C-06, C-08, C-07, C-11 |
| `src/orchestrator/services/` | `task_ledger.py`, `log_writer.py`, `score_engine.py`, `role_registry.py`, `skill_index.py`, `skill_matcher.py`, `model_catalog.py`, `adapters/` | C-32, C-15, C-09, C-34, C-24, C-36, C-12, C-33 |
| `src/orchestrator/foundation/` | `masking.py` and the user-only access helper, used by C-15, C-21 and C-23 | C-10, C-23 |
| `roles/` | One manifest per built-in role; add it to `packaging/package.toml` | C-03 |
| `skills/` | Policy skills seeded from `docs/rules/` | C-01, C-02 |

## A. Retire the risks first

| ID | Task | Done when | Needs | Traces to |
|---|---|---|---|---|
| T24 | Check the Claude Code conventions of PRD Appendix B against the installed client: subagent call, per-agent model, tool list, skill and agent file locations, instruction inheritance, how a subagent reads a policy file outside the workspace. Record real payloads, including a refusal | Findings, client version and date recorded; sanitized payload fixtures saved for T85; anything that contradicts Appendix B raised with the owner | | FR-HST-01, FR-HST-02, NFR-POR-06 |
| T25 | The same for Copilot CLI, including whether a subagent gets repository instructions | As T24 | | FR-HST-01, FR-HST-02, NFR-POR-06 |
| T26 | From both clients on Windows (Git Bash, Windows PowerShell 5.1 and PowerShell 7) and one POSIX shell, send a multi-line, non-ASCII JSON document of 64 KiB to a small Python stub on standard input | The bytes arrive unchanged in each case, or the failing shells are listed with the fallback; input to T31 | T24, T25 | FR-CLI-05, FR-INT-01 |
| T27 | Make an HTTPS request with certificate verification from a built executable on all six targets, with no Python installed, with an overall 30 s deadline and redirects refused. `urllib` times out each socket operation, not the whole call | CA certificates load on every target (checked in CG-16 without network); a manual call succeeds on Windows; a trickling stub server is cut off at the deadline | | FR-MDL-05, FR-SEC-04, NFR-REL-04 |
| T28 | Prototype user-only access for a folder: an access list without inherited entries on Windows, through the Windows API and not a child process, and mode 0700 elsewhere | On each OS leg a test reads the access list back and finds only the user, `SYSTEM` and administrators; existing R0 folders are tightened | | NFR-PRV-02 |
| T29 | Check that data-driven role manifests and adapter descriptors load in a compiled build, and that a test package definition can add a fixture role and a fictitious adapter without editing `src/` | A built executable lists both from data files covered by the package manifest hashes | | FR-ROL-05, FR-HST-01, FR-PKG-08 |
| T30 | Measure the warm start of a stand-in plan call that reads a ledger, a catalog, four role manifests and a skill index and takes the lock, on the antivirus-enabled machine of the R0 measurements | Median of 20 recorded beside the R0 figure (171 to 233 ms); over 400 ms is raised with the owner before slice 3 | T28 | NFR-PRF-01, FR-PER-14 |

## B. Decide what the design leaves open

The owner approved every recommended answer on 2026-12-31; see [R1-Decisions.md](R1-Decisions.md). Writing them into the SAD and PRD is still to do.

| ID | Decision needed | Recommended answer | Done when | Needs | Traces to |
|---|---|---|---|---|---|
| T31 | How plan and complete are called. The SAD names the phases and result fields but no input | `request plan` and `request complete`, `--workspace <dir>`, one JSON document on standard input, validated against `request.schema.json`, size-bounded, read as UTF-8. The R0 `request` form stays. Prompt text never goes in arguments. New operations: `score`, `close`, `roles`, `skills match`, `skills index`, `models refresh`, `clients generate`. Define `signalTags` (named by FR-CLI-03, defined nowhere) as a list of fixed short strings | Approved, schema drafted | T26 | FR-CLI-01, FR-CLI-03, FR-CLI-05 |
| T32 | What one ticket covers. The SAD ledger has one item per ticket, but its sequence shows one ticket for two concurrent items | One ticket is one subagent invocation for one progress item, and one cycle. A plan issues one ticket, or two for `concurrent`. `multi-agent` is a chain of plan calls under one task key. The runtime checks the proposed class for consistency: `direct` and `single-agent` have one item, `direct` never an implement role; `concurrent` has two or more items | Approved | | FR-DSP-02, FR-DSP-03, FR-DSP-05, FR-DSP-12, FR-DSP-15 |
| T33 | What `direct` means at run time. PRD and SAD give it one subagent call; `rules/Routing.Policy` and `rules/Workflow.Policy` let the coordinator answer itself, which FR-DSP-01 forbids for deliverables | Follow PRD and SAD: any deliverable takes a ticket. A reply that delivers nothing (a clarifying question, a status answer) needs no cycle. Fix the rules text when seeding | Approved | | FR-DSP-01, FR-PER-01 |
| T34 | When grades arrive. The grade comes from the reviewer (A-35) and no grades means fail (FR-CTR-06), yet SAD section 6.6 passes the gate before the review exists | Completing a work ticket checks sections, missing artifacts, hard-fail conditions and evidence, then holds the result. The score and verdict are computed when the review or challenger ticket completes with grades. Results that need no review take the coordinator's grades at completion. The one revision pass starts from either point | Approved | T32 | FR-CTR-03, FR-CTR-04, FR-CTR-06, FR-DSP-07, FR-DSP-13 |
| T35 | The handoff and evidence format, and where checklists live. FR-ROL-01 puts the checklist in the manifest; FR-CTR-01 and SAD C-08 put it in one quality policy | Handoffs are JSON in the complete input, with artifacts keyed by id. The manifest owns the ids, rubric and evidence types; the quality policy skill owns each item's wording under the same id; a test fails when the id sets differ. Evidence artifact references resolve only inside the workspace or the log store | Approved, schema drafted | T31 | FR-CTR-01, FR-CTR-02, FR-CTR-08, FR-ROL-01, FR-ROL-03 |
| T36 | Who challenges a design. Capabilities are only design, implement, review and plan, and gates may not use role names | Challenger: a holder of both design and review (the Architect manifest declares both). Code review: a holder of review without design, else any holder of review. Then explicit request, priority, id | Approved | | FR-DSP-07, FR-DSP-13, FR-ROL-04 |
| T37 | Retry counting. FR-DSP-14 allows one retry and says the revision pass is it; SAD section 6.6 lets a do-not-ship rework run until the third cycle | The one retry covers a failed, missing or revise result. A do-not-ship rework counts only against the 3-cycle budget | Approved | T34 | FR-DSP-05, FR-DSP-13, FR-DSP-14 |
| T38 | The canonical policy tree. `rules/` is current policy; FR-SKL-01 allows one tree and PRD Appendix C.3 leaves the choice open | Move the policy into `skills/<name>/SKILL.md`, one skill per domain, marked as policy so it is never matched as a capability skill. Remove `docs/rules/` in the same change and update `check_package.py`, `INSTALL.md` and `docs/README.md` | Approved | | FR-SKL-01, FR-SKL-02 |
| T39 | The closed skill-tag list (FR-SKL-11 says it is not chosen) and which capability skills ship | Tags: `architecture`, `implementation`, `testing`, `review`, `security`, `debugging`, `documentation`, `planning`, `python`, `csharp`, `markdown`. Ship no capability skill in R1; prove matching with test-package fixtures. `self-check` stays a probe and is not indexed | Approved | T38 | FR-SKL-11, FR-SKL-13, FR-SKL-04 |
| T40 | Model inputs the design does not place: the global default, the cycle or task model, local sources, and a role model (FR-MDL-01 has it; FR-ROL-01 and the SAD manifest have no field) | Add an optional `model` field to the manifest. The global default is in a per-user file, never the workspace. The task model arrives in the plan input. Local sources are what the plan input reports as available, plus a client command only where T24 or T25 found one. With no candidate and no floor, dispatch proceeds with model `client-default` | Approved | T24, T25 | FR-MDL-01, FR-MDL-04 |
| T41 | Providers and "provider configuration", which the SAD relies on but never defines; the tier table format | Anthropic and OpenAI in R1, each with a fixed endpoint and one credential variable name held in C-10. No configurable endpoint. Tier table `tiers.toml` in the per-user data folder. Other providers are added later | Approved | T27 | FR-MDL-05, NFR-SEC-02 |
| T42 | What `roles` add, update and remove mean when only shipped manifests load (FR-ROL-02 against the R1 order constraint), and where that state lives | State in the per-user data folder. `validate`, `enable`, `disable` and `remove` work on shipped roles. `add` and `update` accept only a manifest byte-identical to a shipped one; anything else is refused, naming R4 | Approved | | FR-ROL-02 |
| T43 | Reporting "advisory". FR-PER-20, FR-DSP-16, FR-DSP-17, FR-SEC-15 and FR-SEC-16 say the status operation reports it, but that operation is FR-HST-06, in R2 | Every request result carries `enforcementLevels`, which meets these criteria in R1. R2 reports the same table from status. List the guarantees once, in C-10 | Approved | | FR-HST-04, FR-PER-20 |
| T44 | Client files before install exists. A bare `orchestrator` name is found in the current folder first on Windows, so a cloned repository could supply the program (T-E-14). The absolute-path rule is scheduled for R2 | `clients generate --entry <absolute path>` is required and writes per-user files and the policy tree they point to; nothing generated is committed except test fixtures with a placeholder path. This brings the absolute-path clause forward into R1 | Approved | T24, T25 | FR-HST-03 |
| T45 | Whether R1 declares the two clients supported, and what "deny form" means with no hooks (NFR-POR-06) | Run and record the R-CHK-1 load test for both in R1, then declare them supported. This brings NFR-POR-05 forward for two clients. Deny form is the text the adapter gives the coordinator for a blocked or refused result | Approved | T24, T25 | FR-HST-01, NFR-POR-06 |
| T46 | Store format: checkpoint pages, mode state, and growth. A dedupe index and a usage page that grow with history break NFR-PRF-03 | Monthly `Behavior-Log-YYYY-MM.md` and `Skill-Usage-Log-YYYY-MM.md`, the names the policy already uses. Mode state and ledger are JSON. Store format version 1; an R0 store is version 0 and is migrated after a backup. Keep the newest 1,000 fingerprints; read only the last 64 KiB of the usage page | Approved | | FR-PER-02, FR-PER-14, FR-PER-12, NFR-OPS-01 |
| T47 | The secret shapes of A-39, named only by category | PEM private-key blocks; `ghp_`, `gho_`, `ghs_`, `github_pat_`, `sk-`, `sk-ant-`, `AKIA`, `xox` and `AIza` tokens; values assigned to names containing password, secret, token or api key; the values of the provider credential variables | Approved | | NFR-PRV-01, NFR-SEC-02 |
| T48 | The lock. SAD and PRD D-3 expect a declared cross-platform lock library; R0 built its own, non-waiting, and the runtime has no dependencies | Extend `foundation/locking.py` with a bounded wait (2 s, then deny) on the resolved path, add no dependency, and amend D-3 before R3. The Windows mutex name is per logon session; record that as a residual | Approved | | FR-DSP-12, NFR-MNT-01 |
| T49 | A ledger or mode file shipped inside a cloned repository could carry accepted designs or settings | The ledger and mode state record a random per-user installation id; a file with another id is unreadable, so planning is denied with the file named | Approved | | FR-DSP-08, FR-DSP-12, NFR-SEC-01 |
| T50 | Exit status 3 is required by FR-CLI-02 and D6 "from R1", but nothing rejects a record until the placeholder check of FR-PER-04 (R3) | Ship the status and its mapping in R1, tested with an injected writer rejection; R3 adds the trigger | Approved | | FR-CLI-02 |

## C. Slice 1: store, privacy and gates

| ID | Task | Done when | Needs | Traces to |
|---|---|---|---|---|
| T51 | Initialization (C-21), R1 form: first move the workspace policy into its skill (the rest follows with the other policy skills), then scaffold from content embedded in it: mode state, ledger, workspace `AGENTS.md` only when none exists, format version and migration, refusal to write through any link | Two runs give identical trees; an existing `AGENTS.md` and existing wiki pages are byte-identical afterwards; an R0 store is migrated with a backup; a newer version is refused unchanged; the store stays ignored. Update the R0 test that expects an empty status after `init`, since `AGENTS.md` now appears | T38, T46 | FR-PER-14, FR-SEC-06, NFR-OPS-01 |
| T52 | User-only access on the store and the data folder | After initialization on each OS no other ordinary user has access; a forced failure warns once | T28 | NFR-PRV-02 |
| T53 | One masking function applied before every runtime write, including debug records before they are JSON-escaped | A planted secret of each shape is absent from every runtime-written file | T47 | NFR-PRV-01 |
| T54 | Withhold provider credential variables from every child and from the worker's own process when called directly | A helper that prints its environment shows no canary, through `request` and through a direct worker call, with debug off and on | T41 | NFR-SEC-02 |
| T55 | Bounded processes: reproduce the Linux and macOS known limitation (processes left running after a direct worker call of a hung helper) and fix it; extend CG-12 to new code | A hung helper with a grandchild leaves no process on any leg, by both paths; every launch and external call has a bound; no shell launch or bypass flag | | NFR-REL-04, FR-SEC-04 |
| T56 | Layer and root gates: CG-11 and the root-locator part of CG-13 | A seeded upward import, a seeded cycle and a second root resolver each fail CI | | NFR-MNT-01, NFR-MNT-02 |

## D. Slice 2: roles, policy tree and shared values

| ID | Task | Done when | Needs | Traces to |
|---|---|---|---|---|
| T57 | Shared values (C-10): classes, capabilities, tags, budgets, escalation list, bands, limits, tiers, floors, enforcement levels | Table tests pin each value; no second literal exists in `src/` | T39, T43 | FR-DSP-02, FR-CTR-04, FR-HST-04 |
| T58 | Role manifests and registry (C-34) for the four built-in roles, including the Project Manager with plan only | A bad or unknown field is rejected by name; registry operations behave as T42; a role without checklist or rubric fails closed; replacing the design role in a fixture keeps resolution working, and with none the result is blocked; the fixture role needs no `src/` change | T29, T35, T36, T42, T57 | FR-ROL-01, FR-ROL-02, FR-ROL-03, FR-ROL-04, FR-ROL-05, FR-ROL-07 |
| T59 | Seed the policy skills and one thin entry definition, rewritten to the PRD: runtime-written checkpoints, direct dispatch, tag-based skill choice, clarifying questions recorded, each rule labelled enforced or guidance, Project Manager contract added, agent deletion of 30-day transcripts kept | One owner per rule; precedence fixtures resolve in order; one entry definition; no link leaves the tree; no label claims enforcement that does not exist at R1 release | T33, T38 | FR-SKL-01, FR-SKL-02, FR-MDL-07, FR-CTR-01, FR-CTR-07 |
| T60 | Skill index generator (C-24) and CG-05 | Explicit operation only; import changes no file; no body text; a stale index fails CI; CRLF against LF passes; an installed executable refuses to generate | T59 | FR-SKL-04, FR-SKL-05 |
| T61 | CG-06, the part R1 values need (bands, classes, escalation list, tier floors), and CG-13 single policy tree and entry definition | Changing a number in policy text or a second copy of a policy fails CI | T57, T59 | FR-CTR-04, FR-DSP-02, FR-DSP-06, FR-SKL-01, NFR-MNT-02 |

## E. Slice 3: plan, complete and the checkpoint

| ID | Task | Done when | Needs | Traces to |
|---|---|---|---|---|
| T62 | Command line: input schema, new operations, additive result fields, error codes, exit statuses 3 and 4, new `operation` values | Every operation and failure status validates against the schema and prints one document; R0 tests pass unchanged except T51; non-UTF-8, oversized and unknown-field input gives status 2 | T31, T50 | FR-CLI-01, FR-CLI-02, FR-CLI-03, FR-CLI-05 |
| T63 | Task ledger (C-32): atomic replace under the lock, fail closed, no prompt or output text | Two parallel writers lose no update; an unreadable, foreign or unparsable ledger denies with its name and is not reset; a forced mid-write failure keeps the old content | T48, T49, T51 | FR-DSP-12, FR-INT-02, FR-DSP-05 |
| T64 | Intake (C-05): normalized task required, criticality passed unchanged and never defaulted, at most 3 recorded questions, no ticket while one is open, complex-feature flag with reason, task key | The four FR-INT criteria pass across separate processes | T62, T63 | FR-INT-01, FR-INT-02, FR-INT-03, FR-DSP-08 |
| T65 | Dispatch engine (C-06): class, required fields and merge rule, declared targets, registry snapshot on the ticket, single-use tickets, 3 cycles per item and one split, at most 2 parallel, one retry | Missing, unknown, replayed, stale and other-task tickets give status 4, one denial record and no checkpoint; a fourth cycle and a split of a split are refused while other items plan; three independent items never hold more than 2 tickets; a role removed after plan still completes | T32, T37, T58, T63 | FR-DSP-01, FR-DSP-02, FR-DSP-03, FR-DSP-04, FR-DSP-05, FR-DSP-12, FR-DSP-14, FR-DSP-15, FR-ROL-02 |
| T66 | Curated log writer (C-15): level per class and event, force-persist-all, one checkpoint per cycle written by `complete`, cycle id, fingerprint, dedupe, full-level transcripts of submitted handoffs named by UTC date and cycle id, duplicate and persistence-skipped outcomes | Each class gives its level and exactly one checkpoint with no other call; replay adds none; each checkpoint has cycle id, fingerprint, acceptance status, dispatch class and model result; a failed write warns and does not block | T46, T53, T65 | FR-PER-01, FR-PER-02, FR-PER-20, NFR-OBS-01 |
| T67 | Close operation and progress: refuse while a planned item is neither accepted nor blocked; record an abandoning close; remove the task and its tickets | FR-DSP-17 criterion passes | T65 | FR-DSP-17 |
| T68 | Dispatch path stays local and flat: no network, no recursive walk of the workspace; debug-off cleanliness in all four classes; request cost unchanged after many earlier cycles | With network patched to raise and a large unrelated tree, instrumentation counts zero calls and walks; prompt text is found only inside the store; no new file outside it; directories read match the first request | T66 | NFR-PRF-01, FR-SEC-05, FR-SEC-06, FR-CLI-01 |
| T69 | Extend CG-16: with no Python, plan and complete in a temporary workspace, then one curated entry exists | Green on all six targets | T66 | FR-PKG-08 |

## F. Slice 4: contract gate, review and escalation

| ID | Task | Done when | Needs | Traces to |
|---|---|---|---|---|
| T70 | Score engine (C-09): one parser for all forms, rubric arithmetic, no author grades, unavailable gives an error flag | 2,2,2,2,1,1 gives 83; the four text and number forms parse alike; "x" gives no value without an exception; a submitted total is ignored | T35 | FR-CTR-03, FR-CTR-06 |
| T71 | Contract gate (C-08): handoff sections and partial status, six-field evidence, thresholds, hard-fail conditions, one revision pass, follow-up, the four A-OQ2 conditions; `score` operation | Table tests cover every threshold and hard-fail condition; a passing score with an unmet condition is not accepted; every crash, missing input and unknown value in the SAD 8.7 score row gives fail | T34, T70 | FR-CTR-01, FR-CTR-02, FR-CTR-04, FR-CTR-05, FR-CTR-06, FR-CTR-07, FR-CTR-08, NFR-SEC-01, FR-CLI-05 |
| T72 | Mandatory code review: implement results held; review ticket; `ship`, `ship-with-followups` or `do-not-ship` | Not accepted before review; a review under the author's ticket or role is rejected; do-not-ship leaves it unaccepted; with no reviewer it is blocked | T36, T71 | FR-DSP-13 |
| T73 | Challenger review for P0 and P1 design, exactly one reconcile, and the architecture hard stop | A P0 fixture gives one review and one reconcile; a second reconcile and a self-review are refused; flagged work sent straight to an implement role is blocked until an accepted design exists; design and implement never share a ticket | T36, T71 | FR-DSP-07, FR-DSP-08 |
| T74 | Escalation: the shared list, whole words, uncertainties only, once per task, count recorded | A word outside the list does not escalate; a second escalation is refused and recorded; it consumes one cycle | T71 | FR-DSP-06 |
| T75 | Task prompts, assembled by the runtime: task, scope, criteria, role, contract, binding policy files, confirmed actions with targets | Every built-in role and the fixture role get every part; removing a referenced policy file blocks the dispatch | T44, T59, T65 | FR-DSP-16 |
| T76 | Untrusted content and confirmation: overrides, review results and grades only from their defined inputs; pending actions return with next action `ask` | A work handoff claiming an override, a confirmation and `ship` changes nothing; a pending action blocks acceptance until a plan carries the confirmation; both report advisory | T43, T71 | FR-SEC-15, FR-SEC-16 |
| T77 | Fail-closed and no-silent-success checks across slices 3 and 4 | Fault injection on the gate and ticket rows of SAD 8.7 yields denial; removing any of these controls fails a named test | T72, T73, T76 | NFR-SEC-01 |

## G. Slice 5: model resolution

| ID | Task | Done when | Needs | Traces to |
|---|---|---|---|---|
| T78 | Resolver (C-11): precedence chain, tier table, floors, case-folded names, blocked decision, one-cycle override for P1 and P2 (SAD 6.4), resolution record on result and checkpoint, advisory floor where the client cannot set or report a model and then P0 blocked | The FR-MDL-02 and FR-MDL-03 tables pass; every SAD 6.4 override row passes; repeated runs match; each record has all FR-MDL-06 fields; an empty or unreadable table blocks and names the file and format | T40, T41, T65 | FR-MDL-01, FR-MDL-02, FR-MDL-03, FR-MDL-06, FR-INT-03, NFR-SEC-01 |
| T79 | Catalog service (C-12): persisted catalog first, bounded local sources, no network on dispatch | With sources patched to hang, dispatch finishes within the limits; with no catalog only local sources run | T40, T78 | FR-MDL-04, NFR-PRF-01, NFR-REL-04 |
| T80 | `models refresh`: direct HTTPS, fixed endpoints, no redirect, failed provider reported unavailable, atomic catalog write, unlisted models listed | Injected transport tests pass; the canary appears in no file, log or message with debug off and on; a tier table in the workspace changes nothing | T27, T41, T54, T79 | FR-MDL-05, NFR-SEC-02, FR-CLI-05 |

The NFR-SEC-02 criterion also names a catch-up run, which arrives with FR-PER-21 in R3; R3 extends the canary test.

## H. Slice 6: skill matching

| ID | Task | Done when | Needs | Traces to |
|---|---|---|---|---|
| T81 | Matcher (C-36) over bundled capability skills: role tool filter, shared tag, the fixed order, at most 2, no match proceeds or blocks if the role requires one; `skills match` dry run; CG-25 | Fixture tables give the documented order every run; both no-match cases pinned; dry run equals the dispatch record, with candidates, exclusions and digests | T39, T58, T60, T65 | FR-SKL-11, FR-SKL-12, FR-SKL-13, FR-CLI-05 |
| T82 | Routing record and bounded reads (C-07): narrowest first, recent accepted use from the usage page, at most one read each of the usage page, knowledge index, registry and skill index, at most five lessons | The narrower skill wins and a tie goes to the recent one; a nested unrelated log changes nothing; zero recursive scans | T46, T66, T81 | FR-DSP-11, FR-PER-12 |

## I. Slice 7: the two clients

| ID | Task | Done when | Needs | Traces to |
|---|---|---|---|---|
| T83 | Adapter interface and descriptor (C-33) with validation; client id on ticket and checkpoint | A missing field rejects the adapter; a dependency check finds no client name or path outside adapters | T29, T65 | FR-HST-02 |
| T84 | Claude Code and Copilot CLI adapters and `clients generate`; CG-23 | Fresh generation equals the fixtures; a hand edit fails CI; user content is preserved; a client without instruction inheritance gets the instructions in the decision | T24, T25, T44, T59, T75, T83 | FR-HST-01, FR-HST-03 |
| T85 | Shared adapter contract suite over the recorded payloads and refusals; CG-22 | Both adapters and the fictitious one pass; a claimed capability with no fixture fails | T45, T84 | NFR-POR-06, FR-HST-01 |
| T86 | Flat dispatch, clients without subagents, and enforcement levels | The test adapter without subagents completes a P2 design marked not isolated and blocks a P0 design and any implementation; removing each capability yields the declared level or a blocked decision, never an unmarked success | T43, T73, T78, T83 | FR-HST-04, FR-HST-05 |

## J. Close

| ID | Task | Done when | Needs | Traces to |
|---|---|---|---|---|
| T87 | End-to-end system test in all four classes on the built executable, without asserting the concurrent winner or aggregate status (R4) | One document and one checkpoint per cycle; every deliverable attributed to a subagent; all six targets | T85, T69, T82, T86 | FR-DSP-01, FR-CLI-01, FR-PKG-08, FR-SEC-05 |
| T88 | Load test in both clients, if T45 is approved | Client version recorded, agent loads and lists, one dispatched request completes, no conflicting rule | T84 | FR-HST-01 |
| T89 | Release 0.2.0: version, release notes with R1 limitations, SAD 9.7 checklist, documentation review, start-up median of a request with no helper, and the SAD and PRD corrections from "Contradictions and gaps" | All R1 gates green on the release commit; median 500 ms or less | T87, T88 | FR-PKG-08 |

## Threats R1 adds

STRIDE over what is new. Existing SAD rows (T-S-05, T-S-06, T-T-10, T-E-06, T-E-12, T-E-14) still apply.

| New surface | Threat | Control | Task |
|---|---|---|---|
| JSON on standard input | Oversized, deeply nested or malformed input; forged role, override or review fields | Size and depth bounds, closed schema, defined inputs only | T62, T76 |
| More files written in the workspace | A cloned repository ships a link where a log, transcript, ledger or `AGENTS.md` is written | Refuse links on every write path, not only the store folder | T51, T63, T66 |
| Files read from the workspace | A shipped ledger, mode state or usage page steers gates or routing | Installation id; usage page is data and never widens a gate | T49, T63, T82 |
| Evidence artifact references | A reference escapes the workspace and reveals whether a file exists | Contain and resolve as the trust gate does | T71 |
| Generated client files | A same-named program runs instead of the product; user content is overwritten | Absolute entry path; remove only recorded blocks | T44, T84 |
| HTTPS in refresh | Credential sent elsewhere, or a response that never ends or is huge | Fixed endpoints, no redirect, verification, deadline, size bound | T27, T80 |
| Transcripts of handoffs | Secrets kept until R3 pruning exists | Masking, dated names, agent deletion after 30 days | T53, T59, T66 |

## Contradictions and gaps

| ID | Finding | Handled by |
|---|---|---|
| G-1 | SAD 4.3 says skill routing is recording only and the model chooses; FR-DSP-11 and ADR-29 say the runtime ranks | Follow the PRD (T82); correct the SAD |
| G-2 | SAD 6.4 gives precedence as workspace configuration then catalog default; FR-MDL-01 and D-A-4 say task or cycle model then global default | Follow the PRD (T78); correct the SAD |
| G-3 | Role manifests have no model field, though precedence uses one | T40 |
| G-4 | Grades arrive after the state diagram has already passed the gate | T34 |
| G-5 | Checklist owned by both the manifest and the quality policy | T35 |
| G-6 | Five R1 criteria use the R2 status operation | T43 |
| G-7 | FR-ROL-02 requires add and update while R1 may load shipped roles only | T42 |
| G-8 | Exit status 3 has no cause before R3 | T50 |
| G-9 | NFR-SEC-02 is accepted with a catch-up that is R3 | Note under group G |
| G-10 | FR-HST-01 asks R1 only for contract tests, while support may not be declared before the R2 load test of NFR-POR-05 | T45 |
| G-11 | NFR-POR-06 asks for a "deny form", and the product uses no client hooks | T45 |
| G-12 | Policy text in `rules/` differs from the PRD: agent-written checkpoints (would double FR-PER-01), direct answers by the coordinator, description-based skill choice, adaptive ranking as default mode, rediscovery on a blocked model (against FR-MDL-04), pass/revise/block against pass/partial/fail | T59 |
| G-13 | Dedupe index and usage page grow with history, against NFR-PRF-03; open tasks in the ledger never expire | T46; report unclosed-task growth as a limitation |
| G-14 | Own lock in the code against the planned lock dependency | T48 |
| G-15 | Never-completed cycles leave no checkpoint until catch-up (R3), so FR-PER-01 holds only for completed cycles | Release-note limitation |
| G-16 | Providers, provider configuration, global default, local sources, handoff and input formats, `signalTags` are unspecified | T31, T35, T40, T41 |
| G-17 | The installer that writes out the policy tree is R2, so R1 clients have no stable policy location | T44 |
| G-18 | SAD section 0 says no owner decision blocks R1; group B shows that coding needs several | Owner |

## R0 known limitations

| Limitation | R1 |
|---|---|
| Native binaries in the unpack folder are not protected against a writer in the user's profile | Not addressed; checksums and signing are R2 |
| Linux and macOS: processes can outlive a hung helper run through the worker directly | Address (T55): NFR-REL-04 is an R1 requirement |
| `.ps1` helpers fail under a `Restricted` execution policy | Not addressed: no bypass flag without the ADR that FR-SEC-04 requires. Keep it documented |
| PowerShell loses characters outside the code page | Not addressed |

## Not in R1

Do not build: concurrent ranking and aggregate status, external skills and roles, approval, pins and exclusions, allow-list CI gate (all R4); placeholder check, telemetry summary, prune, catch-up, history import, export and delete, knowledge synthesis and search, behaviour signals (R3); install, uninstall, status operation, other clients, packaging hardening (R2). A stand-in field or interface is added only where an R1 task needs it.

## Coverage check

The R1 row of PRD section 8, with its ranges expanded, names 73 requirements. The staged criteria that the order constraints put in R1 add FR-PKG-08, FR-SEC-05, FR-SEC-06 and FR-CLI-01, for 77. A script compared that set with the requirement IDs in the "Traces to" cells of the task tables: all 77 appear, and no other requirement ID appears there.

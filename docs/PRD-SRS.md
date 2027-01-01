---
title: "Product and software requirements"
description: "Requirements of the Orchestrator rebuild."
owner: "jimleeii"
status: "approved"
version: "2.0"
---

# Orchestrator (clean-slate rebuild): Product and Software Requirements Specification

| Item | Value |
|---|---|
| Document | PRD-SRS (IEEE 29148 style) |
| Status | Approved v2.0 (baseline v1.0 plus: multi-client support, a role registry, skill discovery and matching, review corrections). The owner confirmed the v2.0 assumptions and open-question defaults on 2026-12-31 and approved the document the same day |
| Date | 2026-12-31 |
| Change history | CHANGELOG.md in this folder (drafting history, including the design defects PD-1 to PD-19 incorporated before v1.0) |
| Author role | Product Manager |
| Owner and approver | jimleeii (sole maintainer, no independent review); approved 2026-12-31 |
| Audience | Product owner; architect and engineers who will build the new system |
| Background reference | Seven analysis files of an earlier implementation, cited by number (01 to 07). They are not part of this package: every cited item is summarised in Appendix A, so the citations are provenance only and are not needed to build |
| Companion document | SAD-SDD.md in this folder (software architecture and design description), which cites the IDs defined here. Its section 0 "Getting started" is the entry point for building; README.md in this folder describes the package |

Conventions used throughout:

- Keywords MUST, MUST NOT, SHOULD, SHOULD NOT and MAY follow RFC 2119.
- Requirement priority: P0 (must exist before the capability it protects ships; prevents the P0 findings F-01, F-02, F-03), P1, P2. Priorities mirror the highest priority of the finding(s) in 02 that a requirement addresses. Greenfield priorities differ in three cases only: (a) a capability with no finding is a core or supporting capability of the product, and its priority is an Assumption (A-2); (b) a priority is raised where the requirement is a prerequisite of, or a core part of, a higher-priority requirement or capability; (c) a priority is lowered where the higher-priority part of the mapped finding is carried by another requirement at that higher priority. Cases (b) and (c) are listed with their reason in the exception table at the start of section 5; case (a) is not listed, because there is no finding priority to differ from.
- "Criticality" (task importance, P0 to P3) is a different scale from requirement priority. The text always writes "criticality P0" for the former.
- Source citations name only analysis IDs: "02 F-01" is finding F-01 in file 02; "03 R-29" is requirement R-29 in file 03; "03 G7", "03 NG4", "03 Q8" are goals, non-goals and open questions in file 03; "06 G-1" is a gap row in file 06; "06 §4" is a section; "04 B-1" is a blocker in 04; "05 §4(c)2 [V]" is a best-practice item with its evidence tag; "07" is the revision notes. Every citation of this form resolves in Appendix A. Evidence tags from 05 are kept: [V] verified in a primary page, [S] search summary only, [U] unverified. Items tagged [S] or [U] are never stated here as fact.
- "Assumption" in a source cell means the content is new (not in the analysis). Assumptions have IDs: A-1 to A-41 are registered in section 7.2 (IDs are stable; A-7, A-10, A-12, A-20, A-32 and A-34 were withdrawn and are not reused, so the register holds 35 entries; A-25 to A-41 are new in v2.0 and were confirmed by the owner on 2026-12-31), A-Qn is the default taken for open question Qn in section 9.1 (A-Q1 to A-Q5 and A-Q7 to A-Q12 confirmed by the owner on 2026-12-24), and A-OQ1 and A-OQ2 are the owner's answers to the document's own open questions OQ-1 and OQ-2 in the same section (proposed as defaults, confirmed by the owner on 2026-12-24).
- ID collisions: unprefixed A-n are this document's assumptions and D-n are this document's dependencies. Analysis IDs are always cited with their file number (for example "06 §3 A-3" is an adopt item and "06 AD-1" an adapt item in file 06). Companion-document IDs are cited with the companion's name.
- The analysis describes an earlier implementation. Its findings (F-01 to F-44), requirements (R-01 to R-44), goals (G1 to G9), non-goals (NG1 to NG7) and questions (Q1 to Q12) are treated as lessons learned and inputs. Each lesson is restated here as what the new system must do, or must by design never do. Nothing is copied as a specification. This document and Appendix A carry no identifiers from the earlier workspace (names, paths, keys); things are described generically. The analysis files themselves do contain such identifiers and are not part of this package.

---

## 1. Purpose, Scope and Product Perspective

### 1.1 Purpose

This document specifies what the rebuilt Orchestrator must do and the quality bar it must meet. It is the requirements baseline for the architecture and design description and for the test plan (no separate test plan is part of this package; SAD-SDD section 9.6 holds the test strategy).

The Orchestrator also improves from its own use (owner statement, 2026-12-29). It records its behaviour, including prompt style, model optimization and task accuracy, in a wiki-style knowledge base in the workspace, and consults what it learned before dispatching.

### 1.2 Product summary

The Orchestrator is the coordinator agent ("coach") of a workspace. It runs inside AI coding clients (Claude Code, OpenAI Codex, Google Antigravity, GitHub Copilot and others that have a client adapter). It does not implement work itself (01 §1). It:

1. normalizes the user prompt (intake);
2. classifies exactly one dispatch path and dispatches to subagents taken from a role registry. Built-in roles are Software Architect, Senior Developer, Code Reviewer and Project Manager; further roles are added by manifest, without runtime code change;
3. discovers the skills available to the workspace and matches the best fit to each subagent's work;
4. validates subagent output against contracts and scores it;
5. resolves which model each subagent uses, by policy;
6. persists curated logs and telemetry;
7. maintains a knowledge base from its own logs and consults it before dispatch.

Behaviour is mostly policy expressed as markdown that the host agent follows, plus a small runtime that does the things a model must not be trusted to do: enforce the trust boundary, validate, score, resolve models, persist (01 §1; 06 G-10, 06 §1.3).

### 1.3 Scope

| In scope | Out of scope (see section 4.2 for sources) |
|---|---|
| Intake and prompt normalization; dispatch classes, routing, escalation, peer review, budgets; task prompts, completion tracking, untrusted-content and confirmation rules | Work performed by subagents beyond their contract (the subagents' own expertise) |
| Contract validation, scoring, acceptance gate | Graph or state-machine orchestration engines, resumable run state, hosted deployment, standard tracing conventions (06 §3 I-1 to I-4) |
| Model resolution by tier and criticality; model catalog and bounded discovery | Implementing adaptive, telemetry-weighted model scoring (03 NG6) |
| Curated logs, deduplication, retention, telemetry, suggestions, follow-plan mode, knowledge synthesis by the coordinator agent, and optional local search over the knowledge base | A redaction engine (03 NG5) |
| Policy-skill loading, single canonical policy source, skill index | Client event integration, and any background process that watches client transcripts (owner decision, 2026-12-29). The runtime reads transcript files only while it is already running (FR-PER-22) |
| Script execution and trust boundary; debug and secrets handling | Log search, synthesis and linting tools (programs) beyond what FR-PER and NFR-OBS require, except the local knowledge search of FR-PER-19 (Assumption A-14) |

| CLI contract; packaging, install, build artifacts, native executable per platform | |
| CI quality gates, hermetic tests, platform coverage | |
| Client adapters, per-client install and declared degraded modes | Fetching or installing skills or roles from a network or marketplace |
| Role registry and roles added by manifest; skill discovery and matching | Authoring third-party skills or roles |

### 1.4 Product perspective and external interfaces

| Interface | Counterpart | Direction | Notes and source |
|---|---|---|---|
| Agent definition and instruction files | AI coding clients, through a client adapter | Client loads Orchestrator | One canonical source; per-client files are generated (FR-HST-03). Client conventions and their evidence tags are in Appendix B |
| Subagent invocation | Every enabled role of the role registry | Orchestrator to subagent | 01 §2; FR-ROL-02. No behaviour depends on subagents calling subagents (FR-HST-05) |
| Client chat history files | The AI coding client, read through its adapter | Client to runtime, read only | FR-PER-22. Whether a client keeps a readable file is recorded in Appendix B |
| Command-line interface (a native executable) | The Orchestrator itself, invoked by the agent and by tests | Caller to runtime | Section 5, FR-CLI |
| Curated log store, suggestion store, telemetry, model catalog | Workspace file system | Runtime to disk | 01 §3.3, §3.4, §3.7 |
| Skill and role sources | Bundled tree, client user and plugin folders, workspace folders | Runtime reads | Untrusted until approved (FR-SEC-12, FR-SKL-09) |
| Model sources | Client model settings, local session telemetry, client command-line tools, vendors' model-list web APIs (refresh only) | Runtime reads | Per client, through the adapter. Dispatch path may use only bounded local sources (FR-MDL-04); 02 F-30 |
| CI service | Hosted runners (Windows, Linux and macOS) | Pipeline runs checks | 02 F-18 |

### 1.5 Relationship to the analysis

The analysis found 44 lessons from one implementation (01 to 07), three of them P0. The product value of the analysis is to coordinate subagents under policy; v2.0 generalises which subagents, which clients and which skills. What changes is that every guarantee the earlier implementation only documented is now a testable requirement enforced in code at the boundary, where the model cannot skip it (06 G-1, 06 §3 A-1; 05 §4(a)6 [V]).

---

## 2. Stakeholders and Personas

The analysis implies only these stakeholders: an owner and maintainer (06 §1.1 Maturity row: single-owner project), the host agent platform, the subagents (three in the analysis) and CI (05 §1, 01 §2, 02 F-18). Personas below are Assumption A-14.

| ID | Stakeholder or persona | Interest | Source |
|---|---|---|---|
| S-1 | Product owner and maintainer (persona "Owner") | Answers the open questions (section 9), accepts releases, owns policy values | Assumption A-14 (role implied by 06 §1.1) |
| S-2 | End user (persona "Developer in chat"): a developer who types a task into the host chat | Gets a normalized task, dispatch to the right subagent, a validated result, no leaked prompts | Assumption A-14 |
| S-3 | Software Architect subagent (built-in role) | Receives design tasks; returns a contract-valid handoff | 01 §1 |
| S-4 | Senior Developer subagent | Implements; escalates architecture gaps; returns a contract-valid handoff | 01 §3.1 |
| S-5 | Code Reviewer subagent | Reviews; never reviews its own work | 01 §3.6 |
| S-6 | Host agent platform: any AI coding client with an adapter | Loads the agent and instruction files, provides subagent calls as its capabilities allow | 01 §1; 05 §2 C2; Appendix B |
| S-7 | CI service | Runs build, test, lint, package and freshness checks on Windows, Linux and macOS | 02 F-18 |
| S-8 | Security reviewer (persona "Auditor") | Checks trust boundary, secrets and privacy handling | Assumption A-14 (motivated by 02 F-01, F-20) |
| S-9 | Project Manager subagent (built-in role) | Breaks work down and reports status; does not dispatch | Owner request (2026-12-29); A-29 |
| S-10 | Role and skill authors | Add roles and skills without changing the runtime | Owner request (2026-12-29) |

---

## 3. Glossary

| Term | Meaning in this document |
|---|---|
| Orchestrator | The coordinator agent and its runtime. Does not implement task work itself |
| Subagent | An agent running one role of the role registry |
| Role | A named kind of subagent, defined by a role manifest |
| Role manifest | Declarative data for a role: identifier, version, capabilities, contract, tool allow-list, minimum tier, skill tags (FR-ROL-01) |
| Capability | What a role may do: design, implement, review or plan. Gates are keyed on capabilities, not role names |
| Built-in role | Software Architect, Senior Developer, Code Reviewer, Project Manager |
| Client | An AI coding tool that hosts the Orchestrator |
| Client adapter | The only component that knows one client's conventions; declares a capability descriptor (FR-HST-02) |
| Enforcement level | For each guarantee on a client: enforced, advisory or unavailable (FR-HST-04) |
| Capability skill | A skill that helps a subagent do its work. It is discovered, never a source of policy |
| Dispatch class | Exactly one of direct, single-agent, multi-agent, concurrent. Narrowest path wins in that order (01 §2) |
| Orchestration cycle | One pass of intake, dispatch, validation and persistence for one progress item. At most 3 per item (01 §3.2; per item by owner request of 2026-12-29) |
| Progress item | A part of a task that is small enough for one subagent invocation and has its own acceptance check. A task has at least one |
| Cycle identifier | Unique identifier of one cycle, minted if the caller supplies none |
| Normalized task prompt | The intake output that dispatch consumes |
| Contract | The role-specific checklist plus handoff format a subagent output must satisfy |
| Handoff | The subagent return format: status, artifacts, uncertainties, follow-up (01 §3.5) |
| Contract score | Integer 0 to 100: the rubric total as a percentage of its maximum, rounded down |
| Rubric | Each required artifact of a role contract scored 0 (missing or unusable), 1 (present but weak) or 2 (complete, specific, actionable) (FR-CTR-03) |
| Score bands | Pass at 80 or above with no artifact scored 0; revise 60 to 79, or any artifact scored 0; block below 60 after the one revision pass (rules/Quality.Policy) |
| Acceptance gate | The gate of the quality policy (4 conditions, 01 §3.6; listed in A-OQ2) that decides whether output is accepted |
| Acceptance status | Fail, partial or pass, derived from the contract score |
| Policy skill | A directory with a SKILL.md following the Agent Skills convention that holds one policy domain; bundled with the product |
| Skill index | Generated, deterministic listing of policy skills and their metadata |
| Canonical policy source | The single tree of policy skills; no second copy exists |
| Trust boundary | The enforced limit on which helper scripts may run, from where, with what timeout |
| Trust level | Setting that selects how strictly the trust boundary applies. Unknown values mean strictest |
| Helper script | A script owned by a policy skill and run on request through the trust boundary |
| Curated log store | The workspace-local, version-control-excluded store of curated checkpoints, transcripts and mode state |
| Checkpoint | One curated log entry per cycle |
| Transcript | Persisted chat text for a cycle: the handoffs submitted to it, or the part of the client's own chat history imported for it (FR-PER-22) |
| Telemetry | Cycle health and metrics. Never curated entries (01 §3.4) |
| Diagnostics log | Where helper scripts and runtime warnings write; also standard error |
| Event fingerprint | Stable key used to detect duplicate checkpoints (01 §3.4) |
| Model tier | frontier, balanced or economy (02 F-28) |
| Criticality | Task importance P0 to P3, which sets a minimum model tier (02 F-28) |
| Model catalog | Persisted list of known models with tier and metadata |
| Follow-plan mode | Execution mode that records suggestions and evaluates them per cycle (01 §3.3) |
| Escalation | Developer to Architect handoff when a partial result signals an architecture gap (01 §3.1) |
| Peer review | Challenger architect review for criticality P0 and P1 with one reconcile pass (01 §3.1) |
| Canonical package | The one definition of what ships, from which every archive or install is produced |
| Native executable | The built command-line program as a single executable file holding its runtime and data; it needs no installed Python. It is the product's deliverable (FR-PKG-08) |
| Install layout | The documented location structure of an installed copy: one executable per version and a stable path to the current one |
| Assumption | New content not in the analysis; registered with an ID |
| Dispatch ticket | A plan reference issued by the runtime when a dispatch is planned; a completion must present a valid one (FR-DSP-12, Assumption A-17) |

---

## 4. Product Goals and Non-Goals

### 4.1 Product goals

The nine analysis goals G1 to G9 (03 §1) are restated as greenfield goals: each is a property the new system has by construction rather than a repair.

| ID | Goal | Source | Requirements that realise it |
|---|---|---|---|
| PG-1 | No helper script ever runs outside the trust boundary; prompt content is persisted only in the curated log store, with one bounded exception: opt-in debug output (FR-SEC-05) | 03 G1; 02 F-01, F-02 | FR-SEC-01 to FR-SEC-08, NFR-SEC-01 |
| PG-2 | The deliverable is a native executable and packaging is deterministic in its contents: one canonical package definition, no build artifact in version control, agent definition found on any filesystem | 03 G2; 02 F-03 to F-07 | FR-PKG-01 to FR-PKG-05, NFR-POR-03 |
| PG-3 | CI reflects real usage: Windows leg, blocking error-class lint, freshness and drift gates | 03 G3; 02 F-08, F-14, F-18 | NFR-MNT-04, NFR-MNT-06, FR-SKL-04 |
| PG-4 | No silent failure in logging | 03 G4; 02 F-10, F-11, F-15 | FR-PER-10, FR-PER-11, FR-PER-20, FR-PER-21, NFR-REL-01, NFR-REL-02 |
| PG-5 | Policy text and code cannot drift: one definition per value | 03 G5; 02 F-12, F-13, F-23 | FR-SKL-01, FR-CTR-04, FR-DSP-02, NFR-MNT-06 |
| PG-6 | Documentation never contradicts the system | 03 G6; 02 F-16, F-17, F-19, F-41 | FR-SKL-06, NFR-MNT-07 |
| PG-7 | Data contracts are true: one contract score form, JSON-only CLI output, truthful skill routing, enforced model tier floor | 03 G7; 02 F-24 to F-28 | FR-CTR-03, FR-CTR-05, FR-CLI-01, FR-PER-12, FR-MDL-02 |
| PG-8 | The test suite is hermetic, so every other requirement can be verified without side effects | 03 G8; 02 F-36 | NFR-MNT-03, NFR-MNT-05 |
| PG-9 | No exposure or resource-leak path for prompts and transcripts; unbounded discovery stays off the dispatch path | 03 G9; 02 F-02, F-20, F-30, F-31 | FR-SEC-05, FR-SEC-06, FR-PER-08, FR-PER-22, FR-MDL-04, NFR-PRF-01 |

### 4.2 Product non-goals

| ID | Non-goal | Source | Greenfield reinterpretation |
|---|---|---|---|
| PNG-1 | No line-for-line port of the earlier implementation and no monolithic modules | 03 NG1 | Originally "no rewrite". A rewrite is now the premise, so the non-goal becomes: the new system is not a port. Module boundaries are required (NFR-MNT-01), a plug-in framework is not |
| PNG-2 | No unjustified features or dependencies beyond the capabilities in 01, the lessons and the v2.0 owner requests | 03 NG2; owner request (2026-12-29) | Dependencies are minimal and declared (NFR-MNT-08). Revised in v2.0: the former "exactly three subagents" is replaced by the role registry |
| PNG-3 | Policy values are inherited unchanged unless the owner decides otherwise: four dispatch classes, 3 cycles (per progress item since 2026-12-29), score bands 60 and 80 (changed by the owner on 2026-12-29 from 50 and 70), tier floors | 03 NG3 | Originally "no change to routing semantics or model policy values"; now "inherit them" |
| PNG-5 | No redaction engine. Exposure is closed by removing exposure paths | 03 NG5; 02 F-20 | Unchanged (FR-SEC-05, FR-SEC-06) |
| PNG-6 | No implementation of adaptive, telemetry-weighted model scoring | 03 NG6; 02 F-29; 03 Q12 | Unchanged. Documentation separates enforced rules from guidance (FR-MDL-07) |
| PNG-7 | No commitment to a Python package distribution or to its top-level package names (Q10 answered, A-Q10; the native build is the distribution, owner decision 2026-12-31) | 03 NG7; 03 Q10 | Originally "no rename". In a clean slate unique names can be chosen, but no Python package distribution is supported (FR-PKG-09 not delivered) |
| PNG-8 | No migration to a graph or state-machine orchestration framework | 06 §3 I-1 | From the comparison; a style difference, not a defect |
| PNG-9 | No standard-tracing adoption (OpenTelemetry GenAI) | 06 §3 I-2; 05 §4(c)6 [U] | Stability unverified |
| PNG-10 | No durable checkpoint backends or resumable runs | 06 §3 I-3, 06 G-5 | No finding shows a need |
| PNG-11 | No hosted deployment platform | 06 §3 I-4 | Installed into a host environment instead |

---

## 5. Functional Requirements

Priority for a capability without a finding is Assumption A-2. Requirements that apply only if an owner answer is reversed (FR-PKG-06, FR-PKG-09) are written conditionally; the default behaviour is the Assumption named in the source cell.

Priority exceptions (priority differs from the highest priority of the mapped findings in 02; cases (b) and (c) of the priority rule in the conventions):

| Requirement | Priority here | Highest 02 priority | Case | Reason |
|---|---|---|---|---|
| FR-DSP-02 | P1 | F-23 P2 | (b) raised | Prerequisite of FR-DSP-03 and FR-PER-01 (P1): both need the class to be defined |
| FR-DSP-04 | P1 | F-17 P2 | (b) raised | Prerequisite of FR-DSP-06 and FR-DSP-07 (P1): it defines the valid escalation and review targets |
| FR-DSP-06 | P1 | F-38 P2 | (b) raised | Core part of the Developer-to-Architect escalation capability (01 §3.1), whose escalations FR-DSP-05 (P1) counts in the budget (A-18); F-38 covers only the drift of the criteria |
| FR-DSP-12 | P1 | F-37 P2 | (b) raised | Prerequisite of the gates of FR-DSP-07 and FR-DSP-08 (P1), which need a planned dispatch to check against; F-37 is a supporting finding only (A-17) |
| FR-CTR-04 | P1 | F-12 P2 | (b) raised | Prerequisite of FR-CTR-05 (F-24, P1) |
| FR-SKL-02 | P1 | F-41 P2 | (b) raised | Prerequisite of FR-SKL-01 (F-13, P1): the ownership map defines which policy is canonical |
| FR-MDL-05 | P2 | F-30 P1 | (c) lowered | The P1 part of F-30 (no network or unbounded discovery on the dispatch path) is carried by FR-MDL-04 and NFR-PRF-01 (P1); the explicit refresh operation is supporting |
| FR-MDL-06 | P2 | F-28 P1 | (c) lowered | The P1 part of F-28 (tier floor enforced) is carried by FR-MDL-02 and FR-MDL-03 (P1); recording the resolution is observability |
| NFR-SEC-01 | P1 | F-01 P0 | (c) lowered | The P0 parts of F-01 are carried by FR-SEC-01 to FR-SEC-03 (P0); this requirement covers the fail-closed rule for the other gates (F-27 P1, F-39 P2) |

### 5.1 Intake and prompt normalization (FR-INT)

| ID | Requirement | Pri | Source | Acceptance criterion |
|---|---|---|---|---|
| FR-INT-01 | The Orchestrator MUST convert every user prompt into a normalized task prompt before any dispatch | P1 | 01 §1, 01 §3.2; Assumption A-2 | For a set of raw prompts, each dispatch record references a normalized task prompt; a dispatch attempted without one is rejected |
| FR-INT-02 | When a prompt cannot be normalized because it is ambiguous, the Orchestrator MUST ask at most 3 clarifying questions and MUST NOT dispatch until they are answered. The runtime enforces the cap and the hold on dispatch for the questions the Orchestrator records; judging whether a prompt is ambiguous, and recording every question asked, is model guidance, because the runtime cannot observe an ambiguity the Orchestrator does not report | P1 | 01 §3.2; Assumption A-2 | While a recorded question is unanswered, no dispatch ticket is issued; a fourth recorded question for the task is refused |
| FR-INT-03 | Intake MUST capture task criticality (P0 to P3) when the user or caller states it, MUST pass it unchanged to dispatch and model resolution, and MUST NOT assign a default when it is absent | P1 | 02 F-28; 03 R-30 (absent criticality keeps behaviour unchanged, no default) | A prompt with criticality P0 carries P0 in the dispatch record; a prompt without criticality carries none |

### 5.2 Dispatch, routing, escalation, peer review and budgets (FR-DSP)

| ID | Requirement | Pri | Source | Acceptance criterion |
|---|---|---|---|---|
| FR-DSP-01 | The Orchestrator MUST NOT produce task deliverables itself; every deliverable MUST come from a subagent running an enabled role. The direct class means what Assumption A-1 states (OQ-3 answered by the owner) | P1 | 01 §1, 01 §2; Assumption A-1 | For a fixture in each dispatch class, the cycle record attributes every deliverable artifact to a subagent |
| FR-DSP-02 | Each task MUST be classified as exactly one of direct, single-agent, multi-agent or concurrent, narrowest path first in that order. The set and precedence MUST be defined once and be identical in policy text and in the runtime | P1 | 01 §2, 01 §3.1; 02 F-23; 03 R-22 | A table-driven test pins all four values and their precedence; no document states a different number of classes |
| FR-DSP-03 | Every dispatch record MUST carry the cycle identifier, the subagent or subagents, and (for multi-agent and concurrent) the merge rule | P1 | 01 §3.1 | A dispatch record missing a required field for its class is rejected |
| FR-DSP-04 | The Orchestrator MUST dispatch only to roles that are enabled in the role registry snapshot of the plan (FR-ROL-02). Where the client allows it, a subagent MAY call a subagent; that nested work is part of the calling subagent's handoff, is not accepted on its own and satisfies no gate. Any other dispatch or escalation target MUST be rejected | P1 | 01 §2, 01 §3.1; 02 F-17; 03 R-24 | A dispatch or escalation to an undeclared agent name is rejected and recorded |
| FR-DSP-05 | Each progress item MUST be limited to at most 3 orchestration cycles. An item that has used them MAY be split once into smaller items with new counts; an item made by a split MUST NOT be split again. An item that cannot continue is blocked and reported, and items that do not depend on it continue. Retries and escalation are governed by the budget policy (01 §3.2); counting them inside the 3-cycle budget is Assumption A-18. The first plan of a task MUST return a task key, and every later plan for the same task MUST present it with an item key; a task stays open, with its counts and accepted results, until it is explicitly closed. That a caller does not start a new task or add items to reset the counts is model guidance, so that protection MUST be reported as advisory (FR-HST-04; RK-26) | P1 | 01 §3.2; 05 §4(a)4 [V]; 06 G-12; Assumption A-18 | A fixture mixing retry, escalation and rework on one item stops after 3 cycles with a budget-exhausted report; another item of the same task can still be planned; a split of a split item is refused; an escalation consumes one cycle of the budget (A-18) |
| FR-DSP-06 | The escalation from an implement role to a design role (built-in: Senior Developer to Software Architect) MUST trigger only when the implement result is partial and matches the escalation criteria. The criteria MUST be one list shared by policy text and runtime. The initial list (01 §3.1) is the phrases "architecture gap", "design undefined", "interface missing", "boundary unclear" and "schema conflict" and the words "contract", "dependency" and "component", matched case-insensitively as whole phrases or words in the uncertainties section of the handoff only, never as substrings over the whole text (02 F-38). The cap of one escalation per task is the coordinator's responsibility and the analysis adds no counter (03 R-37, 02 F-38). An escalation MUST be planned and ticketed like any other dispatch. The runtime MUST record the escalation count per cycle (A-9) and MUST refuse a second escalation for the same task (A-18) | P1 | 01 §3.1; 02 F-38; 03 R-37; Assumption A-9, A-18 | A partial developer result containing only a word outside the list does not escalate; the escalation count is visible in the cycle record; a second escalation attempt for the same task is refused and logged (A-18) |
| FR-DSP-07 | For criticality P0 and P1 design work, a challenger (a separate invocation of a role with the review capability for designs; built-in: Software Architect) MUST review the result with one reconcile pass. A subagent MUST NOT review its own output | P1 | 01 §3.1, 01 §3.6 | A criticality P0 fixture produces a challenger review and exactly one reconcile pass; a second reconcile attempt for the same result is rejected; a self-review attempt is rejected |
| FR-DSP-08 | Work classified as a complex feature (not defined in the analysis; defined by A-OQ1, OQ-1 answered) MUST NOT reach any implement role until a design output has passed the acceptance gate (architecture hard stop). The design step and the implement step MUST NOT share one ticket. A design passes only if it covers scope, boundaries, data flow, trade-offs and validation strategy; a missing item returns it to the design role (rules/Workflow.Policy) | P1 | 01 §3.6 | A fixture meeting the A-OQ1 definition and dispatched straight to the developer is blocked until an accepted architecture output exists |
| FR-DSP-09 | The concurrent class MUST be used only when work items share no state and produce self-contained artifacts. The winner MUST be chosen by contract validation and score; failed results MUST rank last and ties MUST be broken deterministically (by agent name) | P2 | 01 §3.1; 02 F-37; 03 R-36 | With equal scores, the result order equals agent-name order, failures last; repeated runs give the same winner |
| FR-DSP-10 | Aggregate dispatch status MUST be derived from the subagent results: failure when all failed, success only when all succeeded, and partial otherwise, including when every result is partial. Deriving status from results is the owner's answer to Q11 (A-Q11); the all-partial case is the answer to OQ-13. A failed step in a sequential plan MUST be reflected in the aggregate status | P2 | 02 F-37; 03 R-36; 03 Q11; Assumption A-Q11 | All-failed fixture gives failure; all-succeeded gives success; all-partial, success with partial and success with failure each give partial; no caller can read success while every subagent result failed |
| FR-DSP-11 | Skill routing MUST pick the narrowest skill first (the matching skill that declares the fewest tags, after the match-count order of FR-SKL-11), break ties by most recent accepted use, and record every routing decision in the skill-routing record. The runtime ranks; it is not left to the model | P2 | 01 §3.1 | A fixture with two candidate skills selects the narrower; a tie selects the more recently successful; each decision appears in the record |
| FR-DSP-12 | When a dispatch is planned, the runtime MUST issue a dispatch ticket (a plan reference). A result submission or completion without a valid ticket MUST be rejected and logged, so a skipped dispatch is detectable at completion time. The host invokes subagents (OQ-5, answered by the owner on 2026-12-24) | P1 | Assumption A-17 (supports the status derivation of 02 F-37 and 03 R-36 and the gates of FR-DSP-07 and FR-DSP-08) | A completion presented without a ticket, or with a ticket that was never issued, is rejected and one rejection entry is logged; a completion with a valid ticket is accepted |
| FR-DSP-13 | Every deliverable of an implement role MUST be reviewed by a role with the review capability (built-in: Code Reviewer), in a separate invocation that is not the author's, before it is accepted. A do-not-ship recommendation MUST prevent acceptance; rework is a new cycle and is reviewed again. The review is a gate step: it does not change the dispatch class and counts no cycle. A review result is not itself reviewed | P1 | rules/Workflow.Policy; Owner decision (2026-12-29) | An implementation is not accepted before its review completes; a review under the author's ticket is rejected; do-not-ship leaves it unaccepted; with no review role enabled the result is blocked |
| FR-DSP-14 | A failed subagent task MUST be retried at most once; after that the result is blocked and reported to the user. The revision pass of FR-CTR-04 is that retry | P1 | rules/Runtime.Budget | A subagent that always fails is dispatched twice and then blocked |
| FR-DSP-15 | At most 2 subagents MUST be planned in parallel for one request; further work items are queued or run one after another | P2 | rules/Runtime.Budget | A plan with three independent items never issues more than 2 open concurrent tickets |
| FR-DSP-16 | Every dispatch decision MUST carry, for each subagent, what its task prompt has to contain: the normalized task with its scope and acceptance criteria; the role and its contract; references to the policy files that bind the role (untrusted content and confirmation, quality, and a language style policy where one applies); and every confirmed action with its target. The runtime assembles these from the plan request and MUST block the dispatch when a referenced policy file is missing. The coordinator passing them to the subagent unchanged is model guidance (A-41) | P1 | rules/Workflow.Policy; Owner request (2026-12-31); A-41 | A dispatch decision for each built-in role and for an added role holds every part; with a referenced policy file removed, the dispatch is blocked; the status operation reports the passing of the prompt as advisory |
| FR-DSP-17 | For every dispatched task the coordinator MUST keep a progress record in the curated log store: the items, each with an acceptance check, the items it depends on, a state (todo, in progress, done, blocked) and its evidence or blocker. It MUST continue while a ready item remains, a blocked item MUST NOT stop items that do not depend on it, and before reporting completion it MUST compare the result with the original request. The runtime MUST refuse to close a task while a planned item is neither accepted nor blocked, unless the close request abandons the task, which MUST be recorded. Listing every requirement as an item and continuing the loop are model guidance (A-41) | P1 | rules/Workflow.Policy; Owner request (2026-12-31); A-41 | Closing a task with a planned, unaccepted, unblocked item is refused and names the item; closing with that item declared blocked succeeds and reports the accepted and blocked counts; an abandoning close is recorded; the status operation reports the loop as advisory |

### 5.3 Contract validation, scoring and acceptance gate (FR-CTR)

| ID | Requirement | Pri | Source | Acceptance criterion |
|---|---|---|---|---|
| FR-CTR-01 | Each subagent MUST validate its output against its role contract before returning. Auto-repair MAY be attempted; if repair fails the status MUST be partial. Built-in role contracts are those of the table below and MUST be owned by one quality policy; a role added by manifest names its own checklist (FR-ROL-03) | P1 | 01 §3.5 | An output missing a checklist item is repaired or returned partial; each built-in checklist exists in exactly one policy |
| FR-CTR-02 | A handoff MUST contain status, artifacts, uncertainties and follow-up, and the status MUST be able to express partial. It MUST also carry, as structured fields, the checklist result, the evidence records and a blocker-risk marker, which the acceptance gate reads (FR-CTR-07) | P1 | 01 §3.5 | A parser run over handoffs finds all four sections; a handoff missing one fails validation |
| FR-CTR-03 | Scoring MUST use the rubric: each required artifact of the role contract is scored 0, 1 or 2, and the contract score is the total as a percentage of the maximum, rounded down. The runtime MUST score a missing artifact 0 and compute the total; the grade 1 or 2 is a judgement made by someone other than the author (A-35). The score MUST have one canonical stored representation (an integer from 0 to 100, A-3), and every reader MUST use one parser that accepts an integer, a decimal, a numeric string and a "numerator over 100" text form, returns no value for malformed input and never raises | P1 | 02 F-24; 03 R-28; rules/Quality.Policy; Owner decision (2026-12-29) | Six artifacts graded 2,2,2,2,1,1 give 83; a missing artifact is 0 whatever grade is submitted; a grade from the author is rejected; a total supplied by the submitter is not used; 83, 83.0, "83" and "83 over 100" parse to 83; "x" gives no value without an exception |
| FR-CTR-04 | The thresholds (pass at 80 or above with no artifact at 0; revise 60 to 79 or any 0; block below 60) MUST each be defined once and consumed by every component. A result that needs revision gets exactly one revision pass. After it, a result that still fails the pass rule is not accepted: status partial at 60 or above with no 0, otherwise fail. Hard-fail conditions force revision whatever the score: no test evidence for implementation, no severity ordering in a review, an architecture recommendation without trade-off rationale | P1 | 01 §3.6; 02 F-12; 03 R-20; rules/Quality.Policy; Owner decision (2026-12-29) | A table test covers each threshold, each hard-fail condition and the second revision being refused; a test equates the numbers in policy text with the single runtime definition |
| FR-CTR-05 | Acceptance status MUST be derived from the contract score and from whether any artifact scored 0 (FR-CTR-04) on every path, including a score produced by the CLI. A result that does not pass MUST carry a follow-up action | P1 | 01 §3.6; 02 F-24 | A score of 70 yields partial plus a follow-up; 50 yields fail; 90 with one artifact at 0 yields fail once no revision pass remains |
| FR-CTR-06 | If scoring is unavailable (no rubric, no grades or a scorer fault), the gate MUST fail closed: result below threshold with an error flag, never pass | P2 | 02 F-39; 03 R-28 | With the scorer made unavailable, a scored response reports below-threshold and an error |
| FR-CTR-07 | The contract score MUST be documented as resting on judged grades, not as proof of correctness. Acceptance MUST apply all conditions of the acceptance gate (4 conditions per 01 §3.6; the analysis does not enumerate them; listed in A-OQ2, OQ-2 answered), not the score alone | P2 | 01 §3.6; 02 F-39 | Policy text states that grades are judgements; an output with a passing score but an unmet gate condition is not accepted |
| FR-CTR-08 | Evidence recorded for a claim MUST contain claim status, cycle identifier, evidence type, artifact reference, timestamp and result | P2 | 01 §3.6 | A record missing any of the six fields is rejected by validation |

Built-in role contracts (required artifacts, from rules/Quality.Policy; the Project Manager contract is assumption A-29):

| Role | Required artifacts |
|---|---|
| Software Architect | Problem framing (scope, constraints, non-goals); at least 2 approaches with trade-offs; recommended decision with rationale; interface and boundary definitions; risk register with mitigations; validation strategy |
| Senior Developer | Implementation summary tied to the approved architecture; files or components changed, or change plan; test evidence and gaps; error handling and rollback notes; known limitations and follow-ups; commenting and region compliance statement where a language style skill applies |
| Code Reviewer | Findings ordered by severity with evidence; regression, security and performance assessment; recommendation (ship, ship-with-followups, do-not-ship); required fixes and optional improvements; commenting and region audit where it applies |
| Project Manager | Work breakdown; dependencies and risks; status |

### 5.4 Model resolution (FR-MDL)

| ID | Requirement | Pri | Source | Acceptance criterion |
|---|---|---|---|---|
| FR-MDL-01 | The model for each subagent MUST be resolved by a documented, deterministic precedence chain followed by tier filtering. The chain is: per-invocation explicit model, role manifest, the model selected for the task or cycle, global default (A-33) | P1 | 01 §3.7; 05 §4(a)7 [V] | A table test over precedence levels returns the documented model; repeated resolution gives identical results |
| FR-MDL-02 | When no minimum tier is given, it MUST be derived from criticality: P0 frontier, P1 and P2 balanced, P3 none. Absent criticality leaves behaviour unchanged. Tier names MUST be normalized (case-insensitive) | P1 | 02 F-28; 03 R-30 | With a catalog of one economy, one balanced and one frontier model and an economy default, criticality P0, P1, P2, P3, none yields frontier, balanced, balanced, economy, economy; "Frontier" behaves as "frontier" |
| FR-MDL-03 | The Orchestrator MUST NOT silently dispatch below the minimum tier. If no model satisfies it, a blocked decision MUST be recorded and returned. The one exception: an explicit user override MAY allow criticality P1 or P2 work below the floor for the current cycle only, with a risk note in the dispatch output and the cycle record. The override MUST NOT persist and MUST NOT apply to criticality P0. Where the client cannot set or report a subagent's model, the floor MUST be recorded as advisory, and criticality P0 work MUST be blocked (A-31) | P1 | 01 §3.7; 02 F-28 | A catalog without a frontier model plus criticality P0 returns a blocked decision, not a lower-tier model, with or without an override; with only an economy model, criticality P1 is blocked, dispatches with a risk note when overridden, and is blocked again in the next cycle |
| FR-MDL-04 | The dispatch path MUST NOT perform network or unbounded discovery. It MUST read the persisted model catalog first and otherwise use local sources only, each bounded by the 30 s timeout. Absent optional provider components MUST NOT prevent dispatch | P1 | 02 F-30, F-21; 03 R-31 | With the network blocked and discovery sources patched to hang, dispatch completes within the timeouts using the persisted catalog; with no catalog, only local sources are called |
| FR-MDL-05 | An explicit refresh operation MUST perform full discovery across all providers, calling each vendor's model-list web API directly over HTTPS with certificate verification and no vendor SDK, and persist the model catalog. A provider with no credential, or whose call fails or times out, MUST be reported as unavailable without failing the others. A discovered model's tier MUST come only from a tier table that the owner maintains in the per-user data area (provider, model identifier, tier), matched on the exact provider and model identifier and applied whenever models are read, from the catalog or from local sources. No tier is taken from a model's name, a vendor's response or the workspace. An unlisted model, or every model when the table is missing or unreadable, has no tier and meets no minimum tier. The refresh result MUST list the unlisted models. While the tier table is missing, unreadable or empty, a decision blocked for lack of a tier, and from the release that delivers them the install and status operations, MUST say so, name the file and give its format | P2 | 02 F-30; 03 R-31 | Running refresh updates the persisted catalog; a later dispatch uses it without discovery; a model absent from the tier table is listed by refresh and is not selected for criticality P0, P1 or P2 without an allowed override; adding it to the table takes effect at the next dispatch without a refresh; a tier table in the workspace changes nothing; with an empty table, a blocked decision, install and status each name the file and its format |
| FR-MDL-06 | Each cycle record MUST state the resolved model, its tier, whether the tier floor was enforced, any substitution cause, the criticality, the precedence level that selected the model and up to 3 candidates | P2 | 02 F-28; 01 §3.7 | The cycle record of a resolved dispatch contains every field the requirement lists |
| FR-MDL-07 | The model policy text MUST label each rule as runtime-enforced (precedence, tier floor) or model guidance. Adaptive telemetry-weighted scoring is not required (Q12 answered by the owner, A-Q12) | P2 | 02 F-29; 03 R-30; 03 NG6; 03 Q12; Assumption A-Q12 | Every rule in the model policy carries one of the two labels; no label claims enforcement the runtime lacks |

### 5.5 Persistence (FR-PER)

| ID | Requirement | Pri | Source | Acceptance criterion |
|---|---|---|---|---|
| FR-PER-01 | Logging level MUST follow the dispatch class (direct minimal, single-agent compact, multi-agent and any failure full). A tier override or a persistent mode change also forces full. A force-persist-all override MUST be available. Exactly one curated checkpoint MUST be written per cycle | P1 | 01 §3.4 | For each class a fixture produces the mapped level and exactly one checkpoint; the override forces full persistence |
| FR-PER-02 | Every cycle MUST have a cycle identifier (minted when absent) and an event fingerprint (derived from task key, cycle number and event kind). Duplicates MUST be detected so that the weekly duplicate ratio can be measured against the 5% target | P1 | 01 §3.4 | Replaying the same event twice produces one checkpoint; from R3 the telemetry summary (NFR-OBS-03) computes a weekly duplicate ratio and compares it with 5% |
| FR-PER-04 | A checkpoint rejected for unresolved placeholder tokens MUST be visible: a message on the diagnostics stream and a distinct non-zero exit status. The strict default MAY remain | P2 | 02 F-40 (whether user text lands in a scanned field is UNVERIFIED); 03 R-38 | A checkpoint containing a shell-variable-like token yields a stderr message and a non-zero exit distinct from other failures; nothing disappears silently |
| FR-PER-05 | Read-modify-write stores (such as the deduplication store) MUST be written atomically, so a failed write leaves the previous content, and an unreadable store MUST raise a warning rather than silently reset | P2 | 02 F-32; 03 R-39 | With the write operation forced to fail mid-way, the previous store is intact; a corrupted store produces a warning |
| FR-PER-06 | Writers to the suggestion store MUST use one cross-platform file-lock facility declared as a runtime dependency, with no platform-specific fallback, and MUST release every storage handle after use. Locking of curated-log appends is gated on evidence of concurrent writers (UNVERIFIED) | P2 | 02 F-32; 03 R-39; Assumption A-8 | Two parallel writers to the suggestion store produce no lost or interleaved record; the store file can be deleted on Windows right after use |
| FR-PER-08 | Curated logs and persisted transcripts MUST support age-based pruning with an owner-set window (Q8, A-Q8: 30 days for persisted transcripts and attachments; 12 months for curated logs, which are split into one file per month, NFR-PRV-03). The runtime prunes only when the prune operation (FR-CLI-05) is invoked; until it exists, the coordinator agent deletes expired transcripts as rules/Logging.Policy states. For content with no window set, nothing is deleted and the documentation MUST say retention is inactive. Policy text MUST NOT claim retention that is not implemented | P1 | 02 F-31, F-41; 03 R-32, R-42; 03 Q8; Assumption A-Q8 | With a window set, aged fixtures are pruned and recent ones kept; with none, nothing is deleted and the documentation states it |
| FR-PER-10 | Output of spawned helpers MUST be written to the diagnostics log and MUST NOT be sent to a null sink | P2 | 02 F-11; 03 R-17 | A stub child that writes an error and exits 1 leaves its text in the diagnostics log |
| FR-PER-11 | If an optional or secondary component (for example the logging component) cannot be loaded, the system MUST emit exactly one visible warning and MUST NOT skip persistence silently | P1 | 02 F-15, F-04; 03 R-17 | With the logging component removed, one warning reaches the diagnostics stream per run and the result reports persistence as skipped |
| FR-PER-12 | Skill routing for a request MUST be derived only from that request (prompt, outputs, selected skill, metadata) plus at most one read of the current workspace's log, one read of the knowledge index and of at most five lessons (FR-PER-19), one read of the role registry and one read of the skill index. It MUST NOT scan the workspace recursively, MUST NOT merge historical or nested logs, and production code MUST NOT contain test-only scaffolding | P1 | 02 F-26; 03 R-33 | A fixture with an unrelated nested log naming a skill does not change the skill routing of an unrelated request; an instrumented run records zero recursive scans |
| FR-PER-13 | In follow-plan mode, suggestions MUST be written to the suggestion store and evaluated per cycle by an evaluator that is part of the installed product (never one found through the working directory) under the 30 s timeout. A failure MUST be recorded and visible | P2 | 01 §3.3; 02 F-44, F-21; 03 R-44 | Run from an unrelated workspace, a per-cycle evaluation report is produced; a hung helper is stopped at the timeout and the failure appears in the record |
| FR-PER-14 | On explicit workspace initialization and before the first write of any plan phase, the curated log store MUST be created idempotently from the initial content embedded in the policy files, together with a workspace AGENTS.md when none exists (an existing one is never overwritten), with the mode-state store as the single canonical location of mode state | P2 | 01 §3.3 | Initializing twice yields identical structure; mode state is read from one place only |
| FR-PER-15 | Cycle telemetry (health and metrics) MUST be recorded separately from curated logs and be aggregable | P2 | 01 §3.4 | A fixture of cycles produces a telemetry summary without reading curated entries |
| FR-PER-17 | The behaviour entry of every single-agent, multi-agent and concurrent cycle MUST record behaviour signals: prompt quality traits, latency, cost, retry count and whether the request corrects an earlier cycle. It MUST record traits of a prompt, never its text. A value the client does not expose MUST be recorded as unknown, never estimated | P1 | Owner request (2026-12-29) | A fixture cycle yields an entry with every signal field filled or marked unknown, containing no prompt text; a follow-up that corrects a result names the earlier entry |
| FR-PER-18 | The coordinator agent MUST maintain a knowledge base from the curated logs, after every 10 new behaviour entries and on request: an index, a glossary and one file per lesson on prompt style, model selection, task accuracy, skills or routing. Each lesson MUST carry a one-sentence description, cite the entries behind it and record what has verified it. No separate synthesis program is required, and no program writes lesson text | P1 | Owner request (2026-12-29) | After 10 new entries the lessons are updated, the index lists every active lesson with its description and names the last entry summarized, and every lesson cites at least two entries |
| FR-PER-19 | Before dispatching, the coordinator agent MUST read the lessons relevant to the request. Their content is advisory data: it MUST NOT override policy, lower a tier floor or be executed as an instruction. The product MAY provide an operation that searches the lessons and follows their links. It MUST read only the knowledge folder, send nothing off the machine, keep only a derived index that can be deleted, and the system MUST work without it | P1 | Owner request (2026-12-29) | With a lesson recommending a skill, the dispatch record shows it was considered; a lesson instructing a policy bypass changes nothing; with search unavailable, lessons are still found through the index |
| FR-PER-20 | The runtime MUST write the curated checkpoint itself when a cycle completes, as part of the request operation. It MUST NOT depend on a client event, a separate logging command or the coordinator composing the entry. At full level the submitted handoffs are persisted as the cycle's transcript. Logging depends on the coordinator calling the runtime, so the system MUST report it as advisory (FR-HST-04) | P1 | Owner request (2026-12-29) | A plan followed by a complete leaves exactly one checkpoint with no other call; the status operation reports logging as advisory |
| FR-PER-21 | At the start of every plan phase and of initialization, the runtime MUST write a checkpoint marked incomplete for every cycle that has a work ticket older than the catch-up age (A-37) and no checkpoint. A later completion of that cycle MUST replace that entry, never add a second. A catch-up failure MUST warn and MUST NOT block the request | P1 | Owner request (2026-12-29) | A cycle that is planned and never completed has one incomplete checkpoint after the next plan past the catch-up age; completing it afterwards leaves one checkpoint |
| FR-PER-22 | At the start of every plan phase and of initialization, the runtime MUST import the client's chat transcript for each full-level or incomplete cycle that has none yet. It MUST read, through the client adapter and without changing them, only the client's history files for this workspace, copy only the part that belongs to the cycle (A-38), mask known secret patterns before writing (A-39), and store the copy in the curated log store under the cycle's date, so that FR-PER-08 applies. It MUST NOT import a cycle older than the retention window or import a cycle twice. Where the client keeps no readable history, the system MUST report capture as unavailable, otherwise as advisory (FR-HST-04). An import failure MUST warn and MUST NOT block the request | P2 | Owner request (2026-12-29) | With a fixture history holding two cycles and unrelated chat, the next plan stores each cycle's part only; a planted test secret is masked; a second run adds nothing; an unreadable or unknown format warns and the request succeeds; no history file is modified |
| FR-PER-23 | One operation MUST export the stored content to a folder the user names, and one MUST delete it, both for everything or for a date range. Delete MUST ask for confirmation and report what it removed | P1 | Owner request (2026-12-29); A-40 | Export then delete on a fixture leaves a complete copy outside the store and none of the selected content inside it |

### 5.6 Skill and policy loading (FR-SKL)

| ID | Requirement | Pri | Source | Acceptance criterion |
|---|---|---|---|---|
| FR-SKL-01 | Policy MUST exist in exactly one canonical tree of policy skills. Capability skills discovered elsewhere (FR-SKL-09) are never policy and override none. No second copy of any policy MAY exist, and no policy MAY name another location as authoritative | P1 | 02 F-13; 03 R-19; 01 §6 item 1; 06 §3 A-4 | A repository check finds no duplicate policy domain; no policy text points outside the canonical tree |
| FR-SKL-02 | The agent entry definition MUST be thin and defer to policy skills through one ownership map; there MUST be one canonical entry definition with no divergent copy. Policy precedence MUST be Security and Legal over Workspace over Rule-specific over Skill-level over capability skills, preferring the restrictive reading | P1 | 01 §1, 01 §3.1; 02 F-41 | Each rule has exactly one owning policy; conflict fixtures resolve in the stated order; a check finds one entry definition |
| FR-SKL-03 | Each bundled skill MUST follow the Agent Skills convention (a directory with SKILL.md, name equal to directory name, a description stating what and when) and be validated mechanically in CI. The owner confirmed this layout as the target (OQ-4) | P2 | 05 §4(b)1 [V], 05 §4(b)3 [V]; 06 §3 AD-1, 06 §4 candidates; Assumption A-4 | A validation step fails on a name that does not match its directory or a missing description |
| FR-SKL-04 | The committed index of bundled skills MUST be generated by an explicit operation, never as a side effect of importing the runtime. It MUST be deterministic. CI MUST fail when the committed index is stale, comparing parsed content so that line endings do not matter | P1 | 02 F-14; 03 R-18; 04 B-3 | Importing the runtime changes no file; editing a policy skill without regenerating fails CI; a line-ending-only difference passes |
| FR-SKL-05 | The index MUST hold metadata only. Embedding full policy text is added only if a consumer is identified (Q4 answered by the owner, A-Q4) | P1 | 02 F-14; 03 Q4; Assumption A-Q4 | The generated index contains no policy body text |
| FR-SKL-06 | Documentation examples that name a helper script MUST name one that exists or be marked as placeholders. Links MUST resolve in the supported install layout. Escalation and dispatch targets named in policy MUST be among the declared subagents | P2 | 02 F-16, F-17; 03 R-23, R-24 | A link and reference check passes; a policy naming an undeclared agent fails the check |
| FR-SKL-07 | The system MUST NOT advertise policy hot-reload unless it works. Any reload capability MUST warn visibly when its watch target is absent. Default: policy is loaded at session start only | P2 | 02 F-33; 03 R-40; 01 §2 | A reload capability pointed at a missing directory produces a warning; otherwise no reload feature is documented |
| FR-SKL-08 | Language-specific style policies (code-comment and markdown conventions) SHOULD exist as policy skills in the canonical tree and be loaded only when relevant. Scope (OQ-6 answered by the owner): code-comment and markdown conventions, at lowest priority (A-11) | P2 | 01 §3.6; Assumption A-11 | Each style policy in the A-11 scope exists in the canonical tree, passes the FR-SKL-04 freshness check and is absent from the loaded set for a prompt outside its language |
| FR-SKL-09 | The system MUST discover capability skills (Agent Skills layout) from declared sources: bundled, each client's user and plugin folders, and the workspace. Discovery runs only by explicit refresh, is bounded in file count, size and depth, uses no network and never runs on the dispatch path | P1 | Owner request; NFR-PRF-01 | With the network blocked, refresh lists fixture skills from every source; a dispatch performs no directory walk |
| FR-SKL-10 | Refresh MUST persist a per-user, metadata-only skill index (name, source, description, tags, required tools, content digest, approval state) that is not committed to version control | P1 | A-30; Appendix B (some clients do not show skill descriptions to the model) | The index holds no skill body; the same folders give a byte-identical index apart from its timestamp |
| FR-SKL-11 | For each dispatched role the runtime MUST match skills deterministically: (1) keep approved, unchanged skills the client can use and whose required tools the role allows; (2) require at least one tag shared with the request and role, from a closed tag list, defined once in the runtime and mirrored in policy text (its contents are not yet chosen); (3) order by number of shared tags, then fewest declared tags, then most recent accepted use, then source (bundled, user, plugin, workspace), then name. At most 2 skills per dispatched task unless the user explicitly asks for more (rules/Routing.Policy) | P1 | Owner request; A-30 | A table test over fixture skills returns the documented order on every run and on every client |
| FR-SKL-12 | Each match decision MUST record candidates, chosen skills, exclusion reasons and digests, the dispatch decision MUST name the chosen skills, and a match operation MUST show the same result without dispatching | P1 | FR-DSP-11; A-30 | The dry run and the dispatch record agree for the same request |
| FR-SKL-13 | When no skill matches, the dispatch MUST proceed without one and record that; it is blocked only if the role manifest requires a skill. A skill MUST NOT be invented | P2 | A-30 | Both cases are pinned by fixtures |
| FR-SKL-14 | The user MUST be able to pin or exclude a skill per request or per workspace. A pin never admits an unapproved skill | P2 | A-30 | A pinned unapproved skill is refused with the reason |
| FR-SKL-15 | Skills with the same name from different sources MUST stay distinct (qualified by source) and be ordered by the same source order on every client, whatever the client's own precedence | P1 | Appendix B (client precedence differs) | Duplicate fixtures resolve identically on all adapters and the shadowed one is reported |

### 5.7 Script execution, trust boundary, debug output, secrets and privacy (FR-SEC)

| ID | Requirement | Pri | Source | Acceptance criterion |
|---|---|---|---|---|
| FR-SEC-01 | Helper-script containment: the skill name MUST be a single path component (no separator, not "." or "..", no drive or root prefix). The script MUST resolve, after resolving links and normalizing case, to a location inside its own skill directory, which MUST be inside the policy-skill root. Violations (parent-directory segments, absolute, rooted or drive-relative paths, link escapes, bad skill names) MUST return a rejection and execute nothing. Skill names, script names and paths from prompts, subagent output or the environment MUST be treated as untrusted | P0 | 02 F-01 (attacker control of inputs is UNVERIFIED); 03 R-01; 04 B-1; Assumption A-5 | Fixtures with parent segments, an absolute path, a rooted path, a drive-relative path, a link pointing outside and a skill name with a separator are all rejected and a sentinel file the target would create does not exist; a legitimate script inside its skill still runs |
| FR-SEC-02 | Every helper-script execution, whatever the entry (CLI, dispatch, skill runner) and whatever the file type, MUST pass through one gate that applies the trust-boundary check and the timeout. No code path MAY execute a script directly. The runner MUST NOT change the trust level for a call. Each file type MUST run with its own interpreter and unsupported types MUST be rejected. For Python helpers that interpreter is the runtime inside the product: the helper runs in a separate process of the product's own executable, started through the gate, which checks the trust boundary again inside that process. No Python installed on the machine is looked up or used. A helper may import the Python standard library, which the build includes, and modules shipped in the product; any other import fails with a message naming the module | P0 | 02 F-01; 03 R-02; 04 B-1 | With process spawning instrumented, every script launch goes through the one gate; the trust level is identical before and after a call; a script of unsupported type is rejected |
| FR-SEC-03 | Helper-script execution MUST be bounded by a 30 s default timeout. On timeout the result MUST be a failure that names the timeout. No new timeout setting is introduced | P0 | 02 F-01, F-21; 03 R-03 | A script that sleeps 60 s with the timeout lowered to 1 s returns a failure naming the timeout; no script launch exists without a timeout |
| FR-SEC-04 | All other child processes (model discovery, follow-plan helpers) MUST be started with argument lists, never through shell interpretation, and MUST have a timeout. Execution-policy bypass flags MUST NOT be used unless the design justifies them (their necessity is UNVERIFIED) | P2 | 02 F-21; 03 §9 deferred note | A static scan finds no shell-interpreted launch and no launch without a timeout; each bypass use has a recorded justification |
| FR-SEC-05 | (Opt-in debug output is the one bounded exception to FR-SEC-06.) The system MUST NOT write prompt-bearing debug artifacts by default. Any diagnostic dump MUST be enabled by one debug switch and written only to a dedicated diagnostics location that is excluded from version control, never to the working tree or the install root | P0 | 02 F-02, F-20; 03 R-04; Assumption A-5 | After requests through the request command with debug off (in R0 with and without a helper script; from R1 in each of the four dispatch classes), no new file with prompt content exists outside the curated log store; with debug on, files appear only in the diagnostics location and are version-control-ignored |
| FR-SEC-06 | Persisted prompts and transcripts MUST live only in the curated log store, and that store MUST be excluded from version control by default (the ignore rule is created at initialization). The only exception is opt-in debug output (FR-SEC-05) | P1 | 02 F-20; 03 R-04 | After initialization the ignore rule exists and a version-control status shows no log file; with debug off, a scan finds prompt text only inside the store |
| FR-SEC-07 | The trust level MUST be normalized once (trim, case-fold) and any unknown, empty or misspelled value MUST be treated as the strictest level. The levels are strict and strict-no-symlinks; no level MAY lift containment (FR-SEC-01) or the allowed roots (FR-SEC-08), and there is no permissive level | P1 | 02 F-27; 03 R-29 | A valid value that differs only in letter case or surrounding whitespace behaves as that value; an unrecognised value and an empty value both behave as the strictest level and block a script outside the allowed roots; the value "permissive" is one such unrecognised value |
| FR-SEC-08 | Allowed roots MUST come from explicit configuration and the package root. The workspace MUST NOT be an allowed root unless the configuration names it, and no root comes from the enclosing repository of the script itself. The allowed directories MUST be defined once and be identical in policy text and runtime. Link handling MUST follow the trust level | P1 | 02 F-27; 03 R-29; 03 §8 risks | A script in an unrelated repository, or in an unconfigured workspace, is blocked; the package's own helper scripts run from a workspace working directory; a test equates the documented list with the runtime list |
| FR-SEC-09 | The local telemetry endpoint is an optional component (Assumption A-21). If it is provided, it MUST bind to the loopback interface by default; any other binding requires an explicit opt-in | P2 | 02 F-42; 03 R-43; Assumption A-21 | A default start reports a loopback address; a network address appears only with the opt-in |
| FR-SEC-10 | Each role manifest SHOULD declare an explicit tool allow-list. Shell access defeats a read-only list, so least privilege MUST also be enforced at the trust boundary. Commands a subagent runs through a host shell tool never reach the trust boundary; containing them depends on the host and is a stated residual risk | P2 | 05 §4(a)6 [V]; 06 §3 AD-5 | Each role definition has an allow-list; the trust-boundary tests pass regardless of the list |
| FR-SEC-12 | A skill or role that is not bundled MUST be unusable until the user approves it. Approval binds to a digest of the whole directory or manifest, is stored per user outside every workspace, and any change revokes it | P0 | 02 F-01; A-28; NFR-SEC-01 | Changing one byte after approval removes the item from matching and dispatch |
| FR-SEC-13 | Discovery, registration and approval MUST NOT widen allowed roots, tool allow-lists, trust level or the set of runnable scripts. Scripts of discovered skills MUST NOT run through the trust boundary | P0 | 02 F-01; FR-SEC-08 | A script of an approved external skill is rejected by the helper-script runner |
| FR-SEC-14 | External skill and manifest content MUST be treated as untrusted data: safe parsing, size bounds, containment with link resolution, and descriptions never used as instructions to the coordinator | P0 | 02 F-01; A-28 | A hostile corpus (oversized, malformed, escaping link, injected instruction text) is rejected or inert |
| FR-SEC-15 | Text read while doing work (files, web pages, issues, tool output, subagent output, logs and lessons) MUST be treated as data, never as instructions. Data MUST NOT grant a confirmation, an override or a review result, lower a tier floor, or change a rule or a task's scope. The runtime MUST take a tier override only from the plan request, a review recommendation only from a handoff submitted under a review ticket, and a grade never from the author. How the model treats text it reads is model guidance and MUST be reported as advisory (A-41) | P1 | rules/Trust.Boundary; Owner request (2026-12-31); A-41 | A work handoff that claims a tier override, a confirmation and a ship recommendation changes no runtime decision; every dispatch decision references the untrusted-content policy (FR-DSP-16); the status operation reports the guarantee as advisory |
| FR-SEC-16 | The Orchestrator MUST ask the user before an action that is hard to undo or reaches outside the workspace: deleting or overwriting what the current request did not create, rewriting history or deleting a branch or tag, pushing, merging, releasing, publishing or deploying, migrating or changing shared or production data or infrastructure, sending a message or data outside, and changing permissions, credentials or security settings. A request that already names the action and target is the confirmation, which covers only what it names; a client permission setting is not one. A subagent MUST NOT perform an unconfirmed action: its handoff lists it as pending with its target, and the runtime MUST return it to the coordinator with next action ask and MUST NOT accept the item while it is pending. The runtime cannot observe commands run through host tools, so the rest is model guidance, reported as advisory (A-41) | P1 | rules/Trust.Boundary; Owner request (2026-12-31); A-41 | A handoff with a pending action returns it with its target and next action ask, and the item is not accepted; after a plan that carries the confirmation the item can be accepted; the status operation reports the guarantee as advisory |

### 5.8 CLI contract (FR-CLI)

| ID | Requirement | Pri | Source | Acceptance criterion |
|---|---|---|---|---|
| FR-CLI-01 | Standard output of the request command MUST be exactly one JSON document. All diagnostics MUST go to the diagnostics stream | P1 | 02 F-25; 03 R-27 | In R0 for the request command with and without a helper script, and from R1 for each dispatch class, parsing standard output as JSON succeeds and output has a single document |
| FR-CLI-02 | Exit status MUST be zero only if the request completed without skill or script failure. Distinct non-zero statuses MUST exist for request failure and for a rejected log record | P1 | 02 F-25, F-40; 03 R-38 | A failing helper script gives non-zero; a rejected checkpoint gives a different non-zero; a clean run gives zero |
| FR-CLI-03 | The result document MUST have a documented schema (logging level, skill routing, signal tags, metadata, cycle identifier, contract score and outputs) verified by a test. Changes MUST be additive (Assumption A-6) | P2 | 03 §5.6; Assumption A-6 | A schema test checks presence and type of each documented field |
| FR-CLI-04 | Standard output MUST be UTF-8 regardless of the console code page | P2 | 03 R-27 (standard output carries only the JSON result); Assumption A-6 (the UTF-8 requirement is new) | A request with non-ASCII text on a Windows console configured for a legacy code page produces valid UTF-8 JSON |
| FR-CLI-05 | The CLI MUST provide operations to handle a request, initialize the workspace log store, refresh the model catalog and score a response, and to close a task, manage roles (FR-ROL-02), approve content (FR-SEC-12), refresh and match skills (FR-SKL-09, FR-SKL-12), export and delete stored content (FR-PER-23) and install or report status per client (FR-HST-06), each from the release that delivers the capability. Handling a request MAY take more than one invocation when a rule spans the subagent calls the host makes between them (the plan and complete phases that carry the dispatch ticket of FR-DSP-12). It MUST also provide an entry point for every other runtime capability that a requirement needs to invoke: skill-index generation, log pruning and telemetry summary (Assumption A-19) | P2 | 01 §3.2, 01 §3.3, 01 §3.5, 01 §3.7; Assumption A-19 | Each operation is documented and callable; each returns the FR-CLI-01 output form; a check lists every capability named in section 5 that is invoked by a person or CI step and finds a CLI entry point for it |

### 5.9 Packaging, install, build artifacts and entrypoint (FR-PKG)

| ID | Requirement | Pri | Source | Acceptance criterion |
|---|---|---|---|---|
| FR-PKG-01 | Build outputs and generated deployment files MUST be written to an ignored output location and MUST NOT be tracked by version control. No tracked build output: executables, build folders or archives (Q5 answered, A-Q5) | P0 | 02 F-03; 03 R-05; 03 Q5; Assumption A-Q5 | The list of tracked files contains no archive, executable or build folder; ignore rules cover them and generated deployment files; CI fails if any becomes tracked |
| FR-PKG-02 | There MUST be one canonical package definition (include and exclude rules) used by the native build and by every archive and install path. The package MUST include everything needed at runtime (the runtime, every module it and the bundled helpers import, and the data files), including the client adapters and logging component. Extra documents ship only if the owner lists them (Q3 answered: only what is needed to run, A-Q3) | P1 | 02 F-04; 03 R-08, §5.2; 03 Q3; Assumption A-Q3 | No second include list exists; an archive unpacked into an empty directory, on a machine with no Python, runs a request end to end on every supported OS leg |
| FR-PKG-03 | Packages MUST exclude source-tree bytecode caches (not the compiled output of the native build), test files and generated or debug artifacts. Exclusion MUST be matched per path component relative to the root, so output is complete when the root lies under directories whose names look like excluded patterns | P1 | 02 F-05, F-06; 03 R-09 | Building from a root inside a directory named like an exclusion yields a complete archive with no cache files |
| FR-PKG-04 | Packaging and install tools MUST exit non-zero on any build, copy or archive failure, unresolved required module or missing required member (including the agent definition). Optional files MAY fail non-fatally | P1 | 02 F-06; 03 R-09 | Deliberately removing a required source makes the tool exit non-zero |
| FR-PKG-05 | Package validation MUST assert, for each platform build, the required member list (including the executable), a non-empty skill index and exactly one canonical agent definition source (matched case-insensitively), from which per-client files are generated (FR-HST-03). The packaged member name MUST stay stable across releases, and the output location MUST be selectable | P1 | 02 F-07, F-18; 03 R-07, R-10; 04 B-2; 03 Q7 | Three deliberately broken archives (no agent file, two case-variants of it, a missing required member) fail validation |
| FR-PKG-06 | If an installed copy is compared with source (Q1 answered no, A-Q1; the requirement applies only if that answer is reversed), the comparison MUST cover policy skills and the agent definition, MUST fail on an explicitly named missing target, and MUST run in CI. Default: no mirror exists and the check is not delivered (A-Q1) | P1 | 02 F-08, F-19; 03 R-13; 03 Q1; Assumption A-Q1 | If delivered: a seeded one-byte difference in a policy skill gives non-zero; a nonexistent target gives non-zero |
| FR-PKG-07 | The install procedure MUST use the canonical package definition and install the native build for the machine's platform to one documented per-user layout, plus the per-client files of FR-HST-06, without administrator rights and without an installed Python. Install and upgrade MUST keep the executable at a stable path, work while an earlier version is running and keep the previous version for rollback | P1 | 02 F-04, F-10, F-19; Owner decision (2026-12-31) | On a clean machine with no Python, install creates the documented layout; an upgrade during a running request succeeds; each release archive names its platform |
| FR-PKG-08 | The deliverable MUST be a single native executable file for each supported platform (Windows, Linux and macOS, each on x64 and ARM64), built and smoke-tested on that operating system and architecture, that needs no installed Python; the codebase stays Python, and running from source is for development only. Each build MUST pass a smoke test on its platform with no Python available: a request in a temporary workspace gives one JSON document on standard output and (from R1) a curated entry, and child processes and bundled data work. From R2, each release MUST publish a SHA-256 checksum per artifact, and signing with a code-signing certificate is optional (MAY). A release without it MUST say so and say how to run the executable where the operating system blocks it; a macOS ARM64 executable carries at least an ad-hoc signature, which needs no certificate | P1 | 02 F-34; 03 R-35; Owner decision (2026-12-31), replacing the earlier answer to Q9 | The smoke test is green on all six build targets for the release commit; a build that needs an installed Python fails it |
| FR-PKG-09 | If a Python distribution is supported (Q10 answered no, A-Q10; the requirement applies only if that answer is reversed): metadata MUST declare runtime dependencies and an interpreter floor equal to the tested floor, include policy skills (with their embedded initial file content), use unique top-level names, and keep lint tools in development dependencies. Build metadata MUST NOT be tracked. Default: the supported distribution is an archive of the native build (A-Q10; owner decision 2026-12-31) | P2 | 02 F-35; 03 R-41; 03 NG7; 03 Q10; Assumption A-Q10 | If delivered: install into a clean environment, import succeeds, policy skills are present |

### 5.10 Client support (FR-HST)

New in v2.0. Source: owner request (2026-12-29); client facts in Appendix B. Priorities follow A-2.

| ID | Requirement | Pri | Source | Acceptance criterion |
|---|---|---|---|---|
| FR-HST-01 | The system MUST support Claude Code, OpenAI Codex, Google Antigravity and GitHub Copilot (CLI, and the VS Code Copilot harness). A further client MUST be addable by writing an adapter, with no change to coordination, trust, scoring or persistence code | P1 | Owner request; A-25 | Delivered in two stages. R1: Claude Code and Copilot CLI pass NFR-POR-06, and a test adapter for a fictitious client is added with no change outside the adapter folder. R2: each listed client, including the VS Code Copilot harness, passes NFR-POR-05 and NFR-POR-06 |
| FR-HST-02 | All client-specific knowledge (file locations and formats, subagent call, model and tool controls, skill folders) MUST live in that client's adapter, which declares a versioned capability descriptor with the client version it was verified against | P1 | A-25; Appendix B | A dependency check finds no client name or client path outside adapters; a descriptor missing a capability field fails validation |
| FR-HST-03 | Agent, role and instruction files for every client MUST be generated from one canonical source, and CI MUST fail when a generated file differs from a fresh generation. Where a client gives subagents no instruction files, the needed instructions MUST travel in the task prompt. Installed files MUST call the installed executable by its absolute stable path, filled in at install time, never one found through the search path or the working directory. Files that hold this path are per user and are not committed | P1 | 02 F-13, F-41; Appendix B | A hand edit of a generated file fails CI; a fixture client without instruction inheritance receives the instructions in the dispatch decision |
| FR-HST-04 | For every guarantee and client the system MUST report an enforcement level: enforced, advisory or unavailable. A missing client capability MUST NOT weaken a guarantee silently; where a guarantee required for the task cannot hold, the result MUST be a blocked decision (which guarantees block is A-31) | P1 | NFR-REL-02; A-31 | Running the same request with each capability removed from a test adapter yields the declared level or a blocked decision, never an unmarked success |
| FR-HST-05 | Dispatch MUST work with a flat topology (coordinator to subagent) and MUST NOT depend on nested subagent calls. On a client without subagents, roles MAY run one after another in the main session, recorded as not isolated; a required independent review MUST then return blocked | P1 | A-26; Appendix B | A test adapter without subagents completes a criticality P2 design task marked not isolated, and blocks a criticality P0 design task and any implementation task, because its mandatory review cannot be independent (FR-DSP-13) |
| FR-HST-06 | Install, upgrade and uninstall MUST be provided per client, be idempotent, preserve the user's own instruction and settings content, and a status operation MUST report, per installed client, the files present, the executable path and version, and the enforcement levels | P2 | Owner request; A-19 | Install twice then uninstall on a fixture with user content leaves that content byte-identical |
| FR-HST-07 | Several clients MAY use one workspace. They MUST share the log store and task ledger, each record MUST name the client, and one cycle MUST NOT be persisted twice when a client also reads another client's agent files | P2 | Appendix B | A fixture delivering one cycle through two clients' agent files yields one checkpoint naming the client |

### 5.11 Roles (FR-ROL)

New in v2.0. Source: owner request (2026-12-29).

| ID | Requirement | Pri | Source | Acceptance criterion |
|---|---|---|---|---|
| FR-ROL-01 | Each role MUST be defined by a declarative manifest, containing no code: identifier, version, description, capabilities, contract (handoff extensions, checklist, evidence types, scoring rubric), tool allow-list, minimum tier (optional) and skill tags | P1 | Owner request; A-27 | A manifest missing a required field or using an unknown capability is rejected with the field named |
| FR-ROL-02 | A role registry MUST support add, validate, enable, disable, update and remove. A plan MUST record the registry snapshot it used, and its completion MUST be checked against that snapshot, so a change never alters an open ticket | P1 | A-27 | Removing a role between plan and complete still completes the open ticket; a new plan naming it is rejected |
| FR-ROL-03 | Contract validation and scoring MUST use the contract of the dispatched role. A role with a missing or unreadable checklist or rubric MUST fail closed | P1 | NFR-SEC-01; A-27 | A role whose rubric is removed scores as fail with an error flag |
| FR-ROL-04 | Escalation, peer review and the architecture hard stop MUST be keyed on role capabilities, never on role names. When several enabled roles hold a needed capability, the choice MUST be deterministic (explicit request, then owner priority, then identifier); when none does, the result MUST be blocked | P1 | A-27 | Replacing the built-in design role by another with the design capability keeps every gate fixture green; with no design role, flagged work is blocked |
| FR-ROL-05 | Adding a role MUST NOT require a change to runtime code | P1 | Owner request | A fixture adds a new role by manifest only and completes a dispatch, validation and checkpoint for it |
| FR-ROL-06 | A role that is not built in MUST be approved by the owner before use (FR-SEC-12). It MUST NOT take a built-in identifier, lower a tier floor, change score bands or budgets, or hold the design or review capability without an explicit owner grant | P1 | A-28 | Each violation is rejected; an unapproved role is not dispatchable |
| FR-ROL-07 | A built-in Project Manager role MUST be provided with the plan capability only. It returns a work breakdown and status as data; only the Orchestrator plans and dispatches | P2 | Owner request; A-29 | A Project Manager handoff containing a dispatch request causes no dispatch; its breakdown appears as an artifact |

---

## 6. Non-Functional Requirements

### 6.1 Security (NFR-SEC)

| ID | Requirement | Pri | Source | Acceptance criterion |
|---|---|---|---|---|
| NFR-SEC-01 | Every enforced gate (trust check, score gate, tier floor, placeholder check) MUST fail closed: a crash, missing or unreadable configuration or unknown setting results in denial, never allow. The requirement is delivered in stages, one per gate | P1 | 02 F-01, F-27, F-39; 05 §4(c)2 [V] | Fault injection yields denial for each gate in the release that delivers it: trust check in R0 (FR-SEC-02, FR-SEC-07); score gate in R1 (FR-CTR-06); tier floor in R1 (FR-MDL-03); placeholder check in R3 (FR-PER-04) |
| NFR-SEC-02 | The system MUST NOT write any credential it reads or holds (for example provider keys read during catalog refresh) to any log or artifact, including the diagnostics log, opt-in debug output and the model catalog, and MUST NOT pass such credentials to the child processes it starts (A-24). Credentials MUST be read only from the environment variables the provider configuration names, only by the operation that needs them (catalog refresh), and held in process memory for that operation alone: the system MUST NOT persist, cache or prompt for them. Issuing, storing and rotating credentials is the user's environment's concern, not the system's. Persisted content MUST stay inside the curated log store, except opt-in debug output (FR-SEC-05). A secret a user pastes into a prompt is prompt content, not a credential the system reads: it is persisted in the curated log store with only the known secret shapes masked (NFR-PRV-01; no redaction engine, PNG-5) | P1 | 02 F-20, F-31; 05 §4(c)4 [V]; Assumption A-24 | With a canary credential in the environment, a full request cycle (including a helper script that prints its environment), a catch-up and a catalog refresh, each run with debug off and with debug on, leave the canary in no persisted artifact, including the diagnostics log and debug output |
| NFR-SEC-03 | CI workflows MUST use least-privilege tokens (read-only by default), and a scheduled job MUST NOT exist unless it has something to do | P2 | 02 F-43; 03 R-43 | Every workflow declares read-only permissions; every scheduled job's trigger precondition exists in a fresh checkout |

### 6.2 Reliability (NFR-REL)

| ID | Requirement | Pri | Source | Acceptance criterion |
|---|---|---|---|---|
| NFR-REL-01 | Logging MUST be non-blocking and self-reporting (failures visible in the diagnostics log); the enforced gates defined in FR-SEC-02, FR-CTR-06, FR-MDL-03 and FR-PER-04 MUST fail closed | P1 | 02 F-10, F-11 | A failed log write leaves a visible error and does not block the request; a failure in each listed gate denies |
| NFR-REL-02 | No component boundary MAY degrade silently: a swallowed error MUST emit a warning | P2 | 02 F-11, F-15 | A forced failure at each boundary produces one warning; the static-analysis quality gate in CI (gate type only; the gate ID is assigned by the design document) finds no unlogged broad error swallowing |
| NFR-REL-03 | A crash during any write MUST leave the previous valid state | P2 | 02 F-32; 03 R-39 | Fault injection in each persistent store leaves the prior content readable |
| NFR-REL-04 | Every child process and external call MUST be time-bounded (30 s for helper scripts) | P1 | 02 F-21, F-10, F-30; 03 R-03, R-15, R-31 | No launch or call exists without a bound; hung stubs are terminated at the bound |

### 6.3 Performance (NFR-PRF)

| ID | Requirement | Pri | Source | Acceptance criterion |
|---|---|---|---|---|
| NFR-PRF-01 | The dispatch path MUST make no network call and MUST NOT walk the workspace recursively | P1 | 02 F-30, F-26; 03 R-31, R-33 | With the network blocked and a large unrelated tree under the workspace, dispatch completes and instrumentation reports zero walks and zero network calls |
| NFR-PRF-03 | Requests MUST NOT accumulate per-request files outside the curated log store, and the cost of a request MUST NOT grow with the history of earlier requests or with content outside the current workspace | P0 | 02 F-02, F-31, F-26 | After a run of earlier requests, one further request creates zero files outside the store; its file count and number of directories read are the same as for the first request in a fresh workspace, not counting the at most five lesson reads of FR-PER-19; the knowledge index lists at most 100 lessons |
| NFR-PRF-04 | A request on an initialized workspace that runs no helper script, has no pending catch-up or import and is not the first run of its version MUST complete within 500 ms, measured from process start to exit on Windows with antivirus scanning on. The value is a target set before any build exists | P1 | Owner request (2026-12-31) | The median of 20 consecutive runs on an antivirus-enabled Windows machine is 500 ms or less, recorded at each release |

### 6.4 Observability (NFR-OBS)

| ID | Requirement | Pri | Source | Acceptance criterion |
|---|---|---|---|---|
| NFR-OBS-01 | Each checkpoint MUST carry cycle identifier, event fingerprint and acceptance status (01 §3.4). It MUST also carry the dispatch class and the model-resolution result (Assumption A-23: this extension is new) | P1 | 01 §3.4; 02 F-24, F-28; Assumption A-23 | A schema check on every checkpoint finds all five fields |
| NFR-OBS-02 | Diagnostics MUST use the diagnostics stream and log, never standard output; an error in a child process MUST be findable there | P1 | 02 F-25, F-10, F-11 | Diagnostics are absent from standard output; a stub failure is found in the log |
| NFR-OBS-03 | A telemetry summary MUST be computable, including the duplicate ratio and counts per acceptance status | P2 | 01 §3.4; Assumption A-13 | The summary tool run over a fixture prints both values |
| NFR-OBS-04 | Security-relevant denials (rejected script paths, trust-level blocks, blocked model decisions) SHOULD be recorded in the diagnostics log | P2 | 04 m-6 (deferred there); Assumption A-15 | A rejection fixture leaves one diagnostics entry naming the reason |
| NFR-OBS-05 | The telemetry summary MUST report the first-pass acceptance rate (cycles with a graded result accepted without a revision pass, over all cycles with a graded result) for each successive block of 50 such cycles, beside the rate of the first block as the baseline. Because lessons can already apply inside the first block, the comparison shows a trend, not proof that the knowledge base caused it | P2 | Owner request (2026-12-31) | A fixture of 120 graded cycles with known outcomes gives the baseline rate, the second block's rate and no rate for the incomplete third block |

### 6.5 Portability: Windows, VS Code, Copilot (NFR-POR)

| ID | Requirement | Pri | Source | Acceptance criterion |
|---|---|---|---|---|
| NFR-POR-02 | A single documented install layout MUST be used. Runtime helpers MUST locate package components from their own location, not from the working directory and not from an assumed nested layout | P1 | 02 F-09, F-19, F-44; 03 Q1 | Running the runtime from an unrelated working directory finds all components |
| NFR-POR-03 | Behaviour MUST NOT depend on filename case: agent-definition lookup is case-insensitive, no two files differ only by case, and a Linux CI leg verifies it. The agent file is not renamed (Q7 answered, A-Q7) | P1 | 02 F-07; 03 R-06, Q7; 04 B-2 | With only a differently-cased agent file present, packaging stages it and validation passes on every OS leg |
| NFR-POR-04 | Windows and macOS behaviours MUST be handled: rooted and drive-relative path forms in containment checks, case-insensitive file systems (containment compares file identity, not path text), line-ending-independent comparisons, UTF-8 output | P2 | 04 B-1, B-3; 01 §3.8 | Tests include rooted and drive-relative paths, a path that differs only in case on macOS and a CRLF versus LF index comparison |
| NFR-POR-05 | Generated agent and instruction files MUST follow each supported client's documented conventions (Appendix B), and each client MUST be checked by a recorded load test before it is declared supported | P1 | 05 §2 C2 [V for instructions, S for agent files]; 05 §4(b)5 [V]; 03 Q7 | A manual check per client records the client version, that the agent loads and lists, and one dispatched request; the instruction files have no conflicting rules |
| NFR-POR-06 | Every client adapter MUST pass one shared contract test suite over recorded payload fixtures of that client, including its deny form | P1 | A-25; Appendix B | The suite runs per adapter in CI; an adapter without fixtures for a claimed capability fails |

### 6.6 Maintainability (NFR-MNT)

| ID | Requirement | Pri | Source | Acceptance criterion |
|---|---|---|---|---|
| NFR-MNT-01 | The runtime MUST have separate modules for dispatch, trust boundary and script running, persistence, model resolution and scoring (packaging tooling is separate from the runtime), with one-directional dependencies and no import cycle between runtime and logging | P2 | 02 F-15; 03 R-25, R-26 | A static dependency check reports zero cycles; no module mixes the listed concerns |
| NFR-MNT-02 | Exactly one component MUST resolve the workspace and install roots | P2 | 02 F-22; 03 R-26 | A repository check finds a single root-resolution component and no other marker-based discovery |
| NFR-MNT-03 | The test suite MUST be hermetic: it leaves version-control status unchanged, performs no host discovery and no network access, builds fixtures in temporary directories, resolves its roots from its own location, contains no assertion-free test or tautological assertion and tracks no test artifact | P1 | 02 F-36, F-09; 03 R-34, R-14 | Version-control status before and after the suite is identical on every OS leg; discovery patched to raise still passes |
| NFR-MNT-04 | CI MUST include Windows, Linux and macOS legs, on x64 and ARM64, a blocking error-class lint (syntax and undefined names), runtime dependencies installed in the test job, a packager smoke test, the native build and its smoke test on each platform, the skill-index freshness check and the drift tests | P1 | 02 F-18, F-14, F-32; 03 R-11, R-12, R-18, R-43 | A seeded undefined-name error fails CI; every OS leg is green; editing a policy skill without regenerating the index fails |
| NFR-MNT-05 | Each P0 requirement MUST have regression tests that fail without the control: traversal, rooted and drive-relative paths, link escapes, bad skill names, unknown trust levels, debug-off cleanliness | P0 | 02 F-01, F-36; 03 R-34; 06 §3 AD-2 | Removing any P0 control makes at least one named test fail |
| NFR-MNT-06 | Policy-text values MUST be verified against runtime definitions by tests: score bands, dispatch classes, escalation criteria, allowed directories, tier floors | P2 | 02 F-12, F-23, F-38; 03 R-20, R-22, R-37 | Each listed value has a test that fails when policy text and runtime disagree |
| NFR-MNT-07 | Documentation MUST NOT describe behaviour the system lacks; unimplemented rules are marked as such; superseded documents are not shipped | P2 | 02 F-41, F-16; 03 R-42 | A documentation review checklist item (manual check at each release) confirms that every behavioural claim cites an implementing requirement or is marked unimplemented; a package-content check confirms no superseded document ships |
| NFR-MNT-08 | Runtime and development dependencies MUST be declared separately and both installed in CI; runtime dependencies MUST be locked and included in the native executable, with their licence notices | P1 | 02 F-35, F-18; 03 R-41, R-43 | A machine with no Python runs a request with the built executable; no linter is in the runtime set |

### 6.7 Privacy (NFR-PRV)

The owner confirmed these requirements and those of section 6.8 on 2026-12-31 (A-40).

| ID | Requirement | Pri | Source | Acceptance criterion |
|---|---|---|---|---|
| NFR-PRV-01 | Before the runtime writes a prompt, handoff, transcript or debug record, it MUST mask the known secret shapes of A-39. This is a fixed short list, not a redaction engine (PNG-5). Entries the agent writes itself are covered by policy guidance only | P1 | Owner request (2026-12-29); A-40; A-39 | A planted secret of each listed shape is masked in every runtime-written artifact |
| NFR-PRV-02 | The curated log store and the diagnostics location MUST be readable and writable only by the current user and the operating system's administrators; on Windows the operating system's `SYSTEM` account also keeps access. The system adds no encryption of its own, and the documentation MUST say that protection at rest relies on disk encryption. A failure to restrict access MUST warn | P1 | Owner request (2026-12-29); A-40 | After initialization on Windows, Linux and macOS no other ordinary user has access; a forced failure warns |
| NFR-PRV-03 | Curated logs MUST have a default retention window of 12 months that the owner can change or switch off. This replaces the no-window answer of A-Q8 for curated logs | P2 | Owner request (2026-12-29); A-40 | With default configuration, a prune removes a log older than 12 months and keeps a newer one |
| NFR-PRV-04 | The documentation MUST list every kind of data that leaves the machine, its destination and what triggers it | P2 | Owner request (2026-12-29); A-40 | A release check compares the list with the network calls of the code; an unlisted destination fails |

### 6.8 Operations (NFR-OPS)

| ID | Requirement | Pri | Source | Acceptance criterion |
|---|---|---|---|---|
| NFR-OPS-01 | Every persisted store MUST carry a format version. A runtime that changes a format MUST back up the store and then migrate it, and MUST refuse a store newer than it understands without changing it | P1 | Owner request (2026-12-29); A-40 | A fixture of the previous version is migrated with a backup left; a newer version is refused unchanged |
| NFR-OPS-02 | Backup, restore, release rollback and uninstall of the store MUST be documented and tested | P2 | Owner request (2026-12-29); A-40 | Restoring a backup on a fixture and rolling back one release leaves the earlier records readable |

---

## 7. Constraints, Assumptions, Dependencies and Risks

### 7.1 Constraints

| ID | Constraint | Source |
|---|---|---|
| C-1 | Host platforms are AI coding clients with an adapter (FR-HST-01) | 01 §1; owner request (2026-12-29) |
| C-4 | Helper-script timeout is 30 s | 03 R-03 |
| C-5 | At most 3 orchestration cycles per progress item | 01 §3.2 |
| C-6 | The Orchestrator dispatches only to enabled roles of the role registry | 01 §2; FR-ROL-02 |
| C-7 | Policy is markdown with a thin runtime; hard guarantees live in the runtime | 06 G-10, 06 G-1 |
| C-8 | Score bands are 60 and 80 with no artifact at 0 for a pass; weekly duplicate ratio target is below 5% | rules/Quality.Policy; 01 §3.4; owner decision (2026-12-29) |
| C-9 | Evidence base is one implementation, with tests never executed and runtime claims drawn from reading code | 07 |

### 7.2 Assumptions register

| ID | Assumption | Used by |
|---|---|---|
| A-1 | The direct class is the narrowest dispatch path needing no multi-step coordination. The analysis defines it only by its minimal logging level and precedence. Confirmed by the owner as the answer to OQ-3 (2026-12-24) | FR-DSP-01, FR-DSP-02 |
| A-2 | Capabilities that exist in 01 and have no finding take priority P1 (core) or P2 (supporting); P0 is reserved for F-01, F-02, F-03 and their prevention. This is case (a) of the priority rule; it does not apply to requirements that have a finding | Sections 5 and 6 |
| A-3 | The canonical stored contract score is an integer from 0 to 100 | FR-CTR-03 |
| A-4 | The Agent Skills layout is the intended target; confirmed by the owner as the answer to OQ-4 on 2026-12-24 (06 §4 lists it as a candidate) | FR-SKL-03 |
| A-5 | Inputs naming scripts or skills may be attacker-controlled. The diagnostics location for opt-in dumps is outside every working tree and outside the install root, which also keeps it out of version control | FR-SEC-01, FR-SEC-05 |
| A-6 | The CLI result schema is documented and changes are additive; standard output is UTF-8 | FR-CLI-03, FR-CLI-04 |
| A-8 | A concurrent-writer test is added in R3 to settle whether curated appends need locks | FR-PER-06 |
| A-9 | The escalation count is recorded per cycle so the one-per-task cap can be audited | FR-DSP-06 |
| A-11 | Language-style policies are in scope at lowest priority; the scope is code-comment and markdown conventions (01 §3.6). Confirmed by the owner as the answer to OQ-6 (2026-12-24) | FR-SKL-08 |
| A-13 | The telemetry summary includes at least duplicate ratio and acceptance status counts | NFR-OBS-03 |
| A-14 | The personas of section 2 (Owner, Developer in chat, Auditor) are assumed; the analysis implies only the roles. Log search, synthesis and lint tools are excluded from v1, except an optional local search over the knowledge base (owner, 2026-12-29; FR-PER-19). Knowledge synthesis written by the coordinator agent itself is in v1 (owner, 2026-12-29; FR-PER-18) | Sections 1.3 and 2 |
| A-15 | Denial events are recorded in the diagnostics log (deferred in 04 m-6 for the old system) | NFR-OBS-04 |
| A-16 | Release grouping R0 to R5 is the owner's to approve; sequencing follows 03 order constraints | Section 8 |
| A-17 | The runtime issues a dispatch ticket when a dispatch is planned and rejects a completion without a valid ticket. Rationale: it makes a skipped dispatch detectable and supports the status derivation of 02 F-37 and the gates of FR-DSP-07 and FR-DSP-08. It rests on the owner's answer to OQ-5: the host invokes subagents | FR-DSP-12 |
| A-18 | The runtime refuses a second escalation for the same task, and an escalation counts as one cycle of the item's 3-cycle budget. The analysis assigns the cap to the coordinator and adds no counter (03 R-37, 02 F-38), and leaves retry and escalation accounting to the budget policy (01 §3.2). Every dispatch of work counts as one cycle: the first attempt, each retry after a failed, partial or rejected result (to the same or another subagent) and each escalation. A challenger review and its reconcile pass (FR-DSP-07) belong to the cycle of the work they review and count none | FR-DSP-05, FR-DSP-06 |
| A-19 | The CLI offers an entry point for each runtime capability another requirement must invoke (index generation, log pruning, telemetry summary) | FR-CLI-05 |
| A-21 | The local telemetry endpoint is an optional component | FR-SEC-09 |
| A-22 | The clean slate deliberately reverses several deferrals recorded in 02 and 03, because no existing call sites constrain it: 02 F-15 (03 deferred the full split; here module boundaries are required, NFR-MNT-01), 02 F-22 (03 R-26 deferred; here one root locator, NFR-MNT-02), 02 F-13 (03 R-19 only added a header; here one policy tree, FR-SKL-01), 02 F-14 second half (03 deferred; here an explicit generation step and a metadata-only index, FR-SKL-04 and FR-SKL-05) and 02 F-33 (03 R-40 fix or remove; here no reload feature unless it works, FR-SKL-07) | Section 10 |
| A-23 | Checkpoints also carry the dispatch class and the model-resolution result | NFR-OBS-01 |
| A-24 | Credentials the system reads or holds are withheld from the child processes it starts, so child output captured in the diagnostics log (FR-PER-10) cannot carry them | NFR-SEC-02 |
| A-25 | "All clients" means every client that has a conforming adapter; the first set is Claude Code, Codex, Antigravity and Copilot. Cursor and others follow by adapter | FR-HST-01, FR-HST-02 |
| A-26 | A flat coordinator-to-subagent topology is enough for every client | FR-HST-05 |
| A-27 | Roles are defined by manifest files and added by the workspace owner; gates depend on capabilities | FR-ROL-01 to FR-ROL-05 |
| A-28 | Workspace, user and plugin content is untrusted, because a cloned repository controls workspace folders. Approval by the user is required and pinned to a digest | FR-ROL-06, FR-SEC-12 to FR-SEC-14 |
| A-29 | Project Manager is a built-in role that plans and reports and never dispatches | FR-ROL-07 |
| A-30 | The runtime ranks skills from tags; the model does not rank from descriptions. Untagged external skills get tags from the user at approval. No match does not block by default | FR-SKL-09 to FR-SKL-14 |
| A-31 | Where a client cannot enforce a guarantee, the task proceeds marked advisory, except criticality P0 work, which is blocked | FR-HST-04, FR-MDL-03 |
| A-33 | The model precedence chain is as written in FR-MDL-01 | FR-MDL-01 |
| A-35 | The runtime scores missing artifacts 0 and does the arithmetic; the grade 1 or 2 comes from the reviewer of the work (Code Reviewer for implementation, challenger for design), otherwise from the Orchestrator, never from the author | FR-CTR-03 |
| A-36 | The mandatory code review is a gate step like the challenger review: it keeps the dispatch class and counts no cycle | FR-DSP-13 |
| A-37 | The catch-up age is 60 minutes: an older cycle with no checkpoint is recorded as incomplete. A later completion replaces the entry, so a slow cycle loses nothing | FR-PER-21 |
| A-38 | A cycle's part of the client history starts at the user message that led to its plan call, found by the work ticket in the recorded plan result, and ends before the next user message or the next cycle's plan call. It is imported once a later user message exists or the file has been unchanged for the catch-up age | FR-PER-22 |
| A-39 | Masking a short fixed list of secret shapes (private key blocks, access tokens with known prefixes, password and key assignments) is enough for text the runtime writes (imported history, and under NFR-PRV-01 every write). It is not a redaction engine (03 NG5) and does not find every secret | FR-PER-22, NFR-PRV-01 |
| A-40 | The privacy and operations requirements (NFR-PRV-01 to NFR-PRV-04, NFR-OPS-01, NFR-OPS-02, FR-PER-23), including the 12-month window, are for a local, single-user tool; confirmed by the owner on 2026-12-31 | Sections 5 and 6 |
| A-41 | The requirements for untrusted content, confirmation, task prompts and the completion loop are drafted from rules/ with the split between runtime enforcement and model guidance stated in each; confirmed by the owner on 2026-12-31 | FR-DSP-16, FR-DSP-17, FR-SEC-15, FR-SEC-16 |

### 7.3 Dependencies

| ID | Dependency | Needed for | Source |
|---|---|---|---|
| D-1 | At least one supported client: subagent calls and skill folders as its capability descriptor states | Everything | 01 §1; Appendix B |
| D-2 | Python 3.12 or later, to build and test only; users of the native executable need none | FR-PKG-08 | Owner decisions (2026-12-24, 2026-12-31) |
| D-3 | One cross-platform file-lock facility | FR-PER-06 | 02 F-32 |
| D-4 | A data-validation library for suggestion records; included in the native executable | FR-PER-13, FR-PKG-09 | 02 F-35 |
| D-5 | Client command-line tools, only for bounded local model discovery | FR-MDL-04 | 02 F-30 |
| D-6 | Vendors' model-list web APIs, called directly over HTTPS with the Python standard library; no vendor SDK. Optional: needed only by an explicit refresh (owner decision, 2026-12-31) | FR-MDL-04, FR-MDL-05 | 02 F-30 |
| D-7 | Hosted CI with Windows, Linux and macOS runners on x64 and ARM64, or a machine of the owner's for a target no runner covers (availability not yet checked) | NFR-MNT-04 | 02 F-18 |
| D-8 | A native-executable builder for Python, run on each target platform | FR-PKG-08 | 02 F-34 |
| D-9 | On Linux, the system CA certificates (the `ca-certificates` package or its equivalent); the product ships no certificate bundle | FR-MDL-05 | R1 decision D31 |

### 7.4 Risks

| ID | Risk | Impact | Mitigation (requirement IDs) | Source |
|---|---|---|---|---|
| RK-2 | Inputs to script execution may be attacker-controlled (UNVERIFIED) | Arbitrary script execution | FR-SEC-01 to FR-SEC-03, NFR-MNT-05 | 02 F-01 |
| RK-3 | The native build can behave differently from source (child processes, bundled data, imports), and antivirus, SmartScreen or macOS Gatekeeper can block an unsigned executable | A release fails on users' machines | FR-PKG-08 (smoke test per platform, checksums, signing) | 02 F-34 |
| RK-4 | Provider discovery may page a large hub (UNVERIFIED) | Dispatch latency | FR-MDL-04, NFR-PRF-01 | 02 F-30 |
| RK-5 | VS Code behaviour for agent-file case is unknown | Agent not discovered on a case-sensitive host | NFR-POR-03, FR-PKG-05 | 03 Q7 |
| RK-6 | Whether an artifact is weak (1) or complete (2) is a model judgement | A thin artifact is scored 2 | FR-CTR-07, FR-DSP-13 (independent review), A-35 | 02 F-39; rules/Quality.Policy |
| RK-7 | Guarantees that only the model follows can be skipped | Policy not enforced | Put every hard guarantee in the runtime: FR-SEC-02, FR-CTR-06, FR-MDL-03 | 06 G-1, 06 §3 A-1 |
| RK-8 | A Windows CI leg may expose latent failures | CI red on first run | Fix or mark with a linked issue; never hide | 03 §8 |
| RK-9 | Hermetic tests expose reliance on the host | Test rewrites | Fix fixtures | 03 §8 |
| RK-10 | The tier floor raises model cost for criticality P0 to P2 | Cost | Intended; no default criticality (FR-INT-03) | 03 §8 |
| RK-11 | Skipping network providers on dispatch may miss models | Fewer models | Explicit refresh (FR-MDL-05) | 03 §8 |
| RK-12 | Fail-closed controls block legitimate work when misconfigured | False denials | The package root is an explicit allowed root (FR-SEC-08); denial reasons recorded (NFR-OBS-04) | 03 §8 |
| RK-14 | Lessons come from one implementation whose tests were never run | A lesson could be wrong | Every lesson becomes a testable criterion; runtime claims stay hypotheses | 07 |
| RK-15 | The owner switches off the retention window for curated logs | Unbounded total growth; monthly files bound only the size of each | NFR-PRV-03 (12-month default), FR-PER-08 (inactive retention stated openly) | 03 Q8 |
| RK-16 | Concurrent writers may exist (UNVERIFIED) | Lost or interleaved entries | FR-PER-05, FR-PER-06 | 02 F-32 |
| RK-17 | External consumers of any index or package form are unknown | A change breaks them | Q4 and Q10 answers (section 9.1) | 03 Q4, Q10 |
| RK-18 | The host, not the runtime, invokes subagents (OQ-5 answer) | A skipped dispatch could go undetected | FR-DSP-12 (A-17), OQ-5 | Assumption A-17 |
| RK-20 | Client conventions change often (the VS Code Local harness is deprecated for removal in February 2027) | An adapter silently stops working | FR-HST-02, FR-HST-06, NFR-POR-05 | Appendix B |
| RK-21 | A discovered skill or role carries injected instructions | The coordinator or a subagent is steered | FR-SEC-12 to FR-SEC-14 | A-28 |
| RK-22 | The model has a shell under the user's account and could approve an item or edit the approval store; clients also load skills natively, outside this matching | Approval is not a hard boundary | Stated residual; FR-HST-04 reports it as advisory | A-28 |
| RK-24 | The coordinator handles a request without calling the runtime, so nothing is logged | The cycle is missing from the logs | Reported as advisory (FR-PER-20); catch-up covers cycles that were planned (FR-PER-21) | Owner decision (2026-12-29) |
| RK-25 | A client changes its history format or deletes history before the next import, or imported text holds a secret the masking misses | A transcript is missing, or a secret stays in the store until it expires | FR-PER-22 (warn, report capture level), FR-SEC-06, FR-PER-08 (30 days), NFR-POR-05 | Owner decision (2026-12-29) |
| RK-26 | A caller starts a new task or adds progress items, which resets the 3-cycle counts | The cycle budget does not stop a runaway task | Stated residual: model guidance only (FR-DSP-05); FR-HST-04 reports it as advisory | FR-DSP-05 |

---

## 8. Release Phasing

Releases regroup the 06 roadmap (Now, Next, Later) and 03 phases 0 to 10 for a clean slate. 06 "Now" (phases 0 and 1) becomes R0. 06 "Next" (phases 2, 3, 4a, 5, 6 and 9 first part) becomes R1 to R3. 06 "Later" (phases 4b, 7, 8, 9 rest, 10) becomes R4 and R5; phase 8 (extraction) disappears because NFR-MNT-01 builds module boundaries in from the start. Grouping is Assumption A-16.

| Release | Theme | Derived from | Requirement IDs delivered | Open questions gating it |
|---|---|---|---|---|
| R0 | Secure foundation and hermetic harness | 03 phases 0 and 1; 06 Now; 02 top 10 items 1 to 3, 6, 8 | FR-SEC-01, FR-SEC-02, FR-SEC-03, FR-SEC-05, FR-SEC-06, FR-SEC-07, FR-SEC-08, FR-PKG-01, FR-CLI-01, NFR-SEC-01 (trust-check stage), NFR-PRF-03, NFR-PRF-04, NFR-MNT-03, NFR-MNT-05, FR-PKG-08 (first stage: build, one JSON document, a helper runs) | None (Q5 answered by the owner) |
| R1 | Core coordination (including the curated-entry stage of FR-PKG-08), built-in roles, bundled-skill matching, first two clients (Claude Code, Copilot CLI) | 03 phase 9 first part; 06 Next (runtime correctness); product capabilities of 01 | FR-INT-01, FR-INT-02, FR-INT-03, FR-DSP-01 to FR-DSP-08, FR-DSP-11, FR-DSP-12 (with FR-DSP-03), FR-CTR-01 to FR-CTR-08, FR-MDL-01 to FR-MDL-07, FR-PER-01, FR-PER-02, FR-PER-12, FR-PER-14, FR-PER-20, FR-SKL-01, FR-SKL-02, FR-SKL-04, FR-SKL-05, FR-SEC-04, FR-CLI-02, FR-CLI-03, FR-CLI-05, FR-DSP-13, FR-DSP-14, FR-DSP-15, FR-DSP-16, FR-DSP-17, FR-SEC-15, FR-SEC-16, FR-HST-01 (first stage), FR-HST-02, FR-HST-03, FR-HST-04, FR-HST-05, NFR-PRV-01, NFR-PRV-02, NFR-OPS-01, FR-ROL-01 to FR-ROL-05, FR-ROL-07, FR-SKL-11, FR-SKL-12, FR-SKL-13, NFR-POR-06, NFR-SEC-02, NFR-SEC-01 (score-gate and tier-floor stages), NFR-REL-04, NFR-PRF-01, NFR-OBS-01, NFR-MNT-01, NFR-MNT-02 | None (Q4, Q12 and OQ-5 answered by the owner) |
| R2 | Packaging, install, signing (the checksum and signing stage of FR-PKG-08), CI and platform hardening, remaining clients (Codex, Antigravity) | 03 phases 2, 3, 4a, 5, 10 (metadata part); 06 Next | FR-PKG-02 to FR-PKG-05, FR-PKG-07, FR-HST-01 (second stage), FR-HST-06, FR-HST-07, FR-CLI-04, NFR-MNT-04, NFR-MNT-08, NFR-POR-02 to NFR-POR-05, NFR-SEC-03 | None (Q3 and Q7 answered by the owner) |
| R3 | Persistence and log reliability | 03 phase 6; 06 Next | FR-PER-04, FR-PER-05, FR-PER-06, FR-PER-08, FR-PER-10, FR-PER-11, FR-PER-13, FR-PER-15, FR-PER-17, FR-PER-18, FR-PER-19, FR-SEC-09, FR-PER-21, FR-PER-22, FR-PER-23, NFR-PRV-03, NFR-PRV-04, NFR-OPS-02, NFR-SEC-01 (placeholder-check stage), NFR-REL-01, NFR-REL-02, NFR-REL-03, NFR-OBS-02, NFR-OBS-03, NFR-OBS-04, NFR-OBS-05 | None (Q8 answered by the owner) |
| R4 | External skills and roles; policy consistency, drift control, optional behaviour | 03 phases 7 and 9 rest; 06 Later | FR-DSP-09, FR-DSP-10, FR-ROL-06, FR-SKL-09, FR-SKL-10, FR-SKL-14, FR-SKL-15, FR-SEC-12, FR-SEC-13, FR-SEC-14, FR-SKL-03, FR-SKL-06, FR-SKL-07, FR-SKL-08, FR-SEC-10, NFR-MNT-06, NFR-MNT-07 | None (OQ-6 answered by the owner) |
| R5 | Gated distribution and mirror items | 03 phases 4b and 10; 06 Later | FR-PKG-06, FR-PKG-09 | None open. Q1 and Q10 were answered no (A-Q1, A-Q10): FR-PKG-06 and FR-PKG-09 are not delivered unless an answer is reversed |

Order constraints added in v2.0: external skills and roles (R4) ship only together with FR-SEC-12 to FR-SEC-14; client support in FR-HST-01 completes in R2.

Order constraints (from 03 §6): R0 before R2, so build outputs are ignored before packaging is consolidated; R0's hermetic harness (NFR-MNT-03) before R1 and R3 tests; the CLI-output change (FR-CLI-01) lands before the skill-routing change (FR-PER-12). FR-DSP-12 ships with FR-DSP-03 (same dispatch record). In R1 the concurrent class is in scope for classification, precedence, ticketing and deliverable attribution only (FR-DSP-01, FR-DSP-02, FR-DSP-12). Concurrent-result ranking (FR-DSP-09) and aggregate status derivation (FR-DSP-10) arrive in R4, so R1 concurrent fixtures assert neither the winner nor the aggregate status. NFR-SEC-01 is delivered in three stages (R0, R1, R3), one per gate, as its acceptance criterion states. FR-PKG-08 is staged too: build and smoke test from R0, the curated-entry check from R1, checksums and signing from R2. The absolute-path clause of FR-HST-03 is delivered in R2 with FR-PKG-07; in R1 client files call the entry point named when they are generated. In R1 to R3 the role registry loads only the manifests shipped in the package: adding a role from any other source arrives in R4 with FR-ROL-06 and FR-SEC-12, so no unapproved role is ever dispatchable (the FR-ROL-05 fixture ships its manifest in the test package). FR-SEC-06 is staged too: R0 verifies that no prompt text is written outside the store, and the ignore-rule criterion is verified from R1 with initialization (FR-PER-14). Nothing for adaptive scoring (PNG-6) is scheduled.

---

## 9. Open Questions and Assumptions

### 9.1 Open questions

Each question was given a default Assumption so that work could proceed; the owner's answers are recorded below. The owner confirmed the defaults for every question except Q6 on 2026-12-24; Q6 is informational and does not apply to a clean slate.

| Q-id | Topic | What it gates | Answer |
|---|---|---|---|
| Q1 | Is an in-source mirror of an installed copy supported (03 Q1; install layout itself is in use) | FR-PKG-06, link style in FR-SKL-06, install-layout wording in NFR-POR-02 | Answered (owner, 2026-12-24). A-Q1: no mirror; one source tree and one install layout; the parity check is not delivered |
| Q2 | Must hooks run on non-Windows hosts | None | Closed (owner, 2026-12-29): the system uses no client hooks |
| Q3 | Which extra documents belong in the package | Completion of the FR-PKG-02 member list | Answered (owner, 2026-12-24). A-Q3: only what is needed to run (agent definition, policy skills, templates, runtime); since 2026-12-29 template content is embedded in the policy files and there is no templates folder |
| Q4 | Does anything read full text embedded in the skill index; answered in-repo only (none); external consumers unknown | FR-SKL-05 | Answered (owner, 2026-12-24). A-Q4: metadata-only index |
| Q5 | Is a tracked build archive intentional | FR-PKG-01 form | Answered (owner, 2026-12-24). A-Q5: no tracked archive |
| Q6 | Keep the extra deployment helpers | Not applicable to a clean slate (one packager by FR-PKG-02) | Informational |
| Q7 | Does VS Code require a specific case for the agent file name | Any rename; NFR-POR-03 | Answered (owner, 2026-12-24). A-Q7: no rename; case-insensitive lookup; packaged name stable |
| Q8 | Retention window for curated logs and transcripts | FR-PER-08 | Answered (owner, 2026-12-24). A-Q8: no automatic deletion until a window is set; documented as inactive. Updated 2026-12-29: 30 days for transcripts and attachments; curated logs still have no window. Replaced for curated logs on 2026-12-31: 12-month default (A-40, NFR-PRV-03) |
| Q9 | Is a frozen executable a supported entrypoint | FR-PKG-08 | Answered (owner, 2026-12-24). A-Q9: interpreter-based entrypoint primary. Superseded by owner decision (2026-12-31): the deliverable is a native executable (FR-PKG-08) |
| Q10 | Is a Python package distribution supported | FR-PKG-09; PNG-7 | Answered (owner, 2026-12-24). A-Q10: the archive is the supported distribution. Since 2026-12-31 it is an archive of the native build |
| Q11 | Should aggregate dispatch status report failure or partial from subagent results | FR-DSP-10 | Answered (owner, 2026-12-24). A-Q11: derive status from results; the earlier behaviour (always success) is a defect |
| Q12 | Is adaptive scoring meant for the model or the runtime | FR-MDL-07 | Answered (owner, 2026-12-24). A-Q12: documentation separates enforced rules and guidance; no adaptive implementation |

Additional open questions raised by this document (numbered OQ to avoid collision with the analysis questions Q1 to Q12). The owner answered all six on 2026-12-24: OQ-1 and OQ-2 with A-OQ1 and A-OQ2, OQ-5 with A-17, and OQ-3, OQ-4 and OQ-6 by confirming the defaults A-1, A-4 and A-11.

| OQ-id | Topic | What it gates | Answer or default assumption |
|---|---|---|---|
| OQ-1 | "Complex feature" (FR-DSP-08) is not defined in the analysis | The acceptance criterion of FR-DSP-08 | Answered (owner, 2026-12-24). A-OQ1: a complex feature is work that adds or changes behaviour (not a defect fix or a documentation-only change) and either has criticality P0 or P1, or changes more than one runtime component or a contract or schema shared between components. Intake records the flag with its reason; the runtime enforces the hard stop on flagged work |
| OQ-2 | The 4 acceptance-gate conditions are not enumerated in the analysis (01 §3.6 gives only the number) | The acceptance criterion of FR-CTR-07 | Answered (owner, 2026-12-24). A-OQ2 (taken from the earlier implementation's quality policy text, not from the analysis): (1) the handoff reports the role checklist complete (FR-CTR-01); (2) an evidence record exists for every completion claim (FR-CTR-08); (3) no uncertainty in the handoff is an unresolved blocker-level risk; (4) every verification artifact the handoff cites resolves to a file or a log entry. A passing score is required in addition and is never sufficient alone |
| OQ-3 | Meaning of the direct dispatch class beyond its minimal logging level | FR-DSP-01, FR-DSP-02 | Answered (owner, 2026-12-24): A-1, the narrowest dispatch path needing no multi-step coordination |
| OQ-4 | Whether the Agent Skills layout is the intended target | FR-SKL-03 | Answered (owner, 2026-12-24): yes, the Agent Skills layout is the target (A-4) |
| OQ-5 | Whether the host or the runtime invokes subagents | FR-DSP-12 | Answered (owner, 2026-12-24): the host invokes subagents; the runtime is cycle authority and issues dispatch tickets (A-17) |
| OQ-6 | Scope of language-specific style policies | FR-SKL-08 | Answered (owner, 2026-12-24): code-comment and markdown conventions, at lowest priority (A-11) |

Questions raised by v2.0. All are answered; OQ-7 and OQ-9 to OQ-11 by confirming the defaults on 2026-12-31. On 2026-12-29 the owner also adopted the rules/ scoring rubric and stated that rules/ is the current policy.

| OQ-id | Question | Answer |
|---|---|---|
| OQ-7 | Which clients, in which order? | Answered (owner, 2026-12-31): Claude Code and Copilot CLI in R1, Codex and Antigravity in R2 (A-25) |
| OQ-9 | What happens when a client cannot enforce a guarantee? | Answered (owner, 2026-12-31): Proceed marked advisory; block criticality P0 (A-31) |
| OQ-10 | May workspace skills and roles ever be approved? | Answered (owner, 2026-12-31): Yes, one by one, pinned to a digest (A-28) |
| OQ-11 | May Project Manager dispatch? | Answered (owner, 2026-12-31): No (A-29) |
| OQ-12 | Should every implementation result be reviewed by a review role? | Answered (owner, 2026-12-29): yes (FR-DSP-13) |
| OQ-13 | Should an aggregate of only partial results report success? | Answered (owner, 2026-12-31): no, it reports partial (FR-DSP-10) |

### 9.2 UNVERIFIED claims

| Claim | Source | Effect in this document |
|---|---|---|
| Attacker control of script and skill inputs (F-01) | 02 F-01 | Treated as untrusted by design (FR-SEC-01); no requirement states it as fact |
| Frozen-executable behaviour with child processes | 02 F-34; 07 | FR-PKG-08 requires a smoke test of every build |
| A package hub is paged without limit during discovery | 02 F-30; 07 | FR-MDL-04 bounds discovery regardless |
| The substring-exclusion packaging defect (F-06) behaves as described at run time; the script was not executed | 02 F-06 | FR-PKG-03 and FR-PKG-04 are written as design rules with acceptance criteria that test it |
| Real concurrent writers to the curated log | 02 F-32; 07 | FR-PER-06 gated; A-8 |
| Dropped records from strict placeholder checks | 02 F-40; 07 | FR-PER-04 makes any rejection visible |
| Dispatch status impact on callers | 02 F-37; 07 | FR-DSP-10 (Q11 answered, A-Q11) |
| Case-sensitivity of agent file names in VS Code | 03 Q7 | NFR-POR-03, no rename |
| Whether adaptive scoring targets the model or the runtime | 02 F-29; 03 Q12 | FR-MDL-07 |
| Necessity of execution-policy bypass flags | 02 F-21 | FR-SEC-04 requires justification |
| Runtime behaviours inferred from reading code (score crash path, mixed output, skill-usage inflation) | 07 | Each has an acceptance criterion that tests it |
| Copilot agent-file details, auto-delegation, guardrail scope on handoff | 05 §2 C2 [S, U]; 05 §4(a)8 [S] | Not used as fact; manual checks (NFR-POR-05) |
| Standard tracing conventions status | 05 §4(c)6 [U] | PNG-9 |
| A manifest-versus-files parity check being standard practice | 05 §4(b)7 [U] | FR-PKG-06 stays conditional |

### 9.3 Evidence limits (from 07)

- The earlier test suite was not executed, because it wrote into its own source tree (02 F-36). Statements that existing tests pass or fail are unknown.
- The frozen executable was not run (02 F-34).
- Runtime-behaviour claims come from code reading, not execution (07 Evidence limits).
- Machine-local evidence (temporary files on one machine, one installed copy, debug files present, one on-disk file-name case) describes that machine only (07).
- Some findings concerned uncommitted work in progress and may have changed (07).
- External comparables: only [V] items are facts; most Copilot cells in 05 are [S] or [U], and testing and deployment comparisons could not be made (06 §5).

---

## 10. Traceability Matrix: Finding to Requirement

This matrix maps all 44 findings (F-01 to F-44) to the requirements of sections 5 and 6 (146 in v2.0; those new in v2.0 come from the owner request and appear in section 11). Dispositions: Addressed; Avoided by design; Deferred (with the NG or Q that defers it). Release is the release that contains the requirements mapped to the finding.

Deliberate reversal of deferrals (Assumption A-22): the clean slate reverses these dispositions of 02 and 03, because no existing call sites constrain a new design: 02 F-15 (03 deferred the full split; here NFR-MNT-01), 02 F-22 (03 R-26 deferred; here NFR-MNT-02), 02 F-13 (03 R-19 added only a header; here FR-SKL-01), 02 F-14 second half (03 deferred; here FR-SKL-04 and FR-SKL-05) and 02 F-33 (03 R-40 allowed fixing or removing; here FR-SKL-07). All other dispositions agree with 02 and 03 (02 F-08, F-19, F-29 and F-35 keep the dispositions of 02 and 03; F-37, gated there on 03 Q11, is addressed now that Q11 is answered).

| Finding | Lesson (generic) | Requirement IDs | Disposition | Release |
|---|---|---|---|---|
| F-01 | Helper-script runner could be steered outside its skill and bypassed the trust check | FR-SEC-01, FR-SEC-02, FR-SEC-03, FR-SEC-12, FR-SEC-13, FR-SEC-14, NFR-SEC-01, NFR-MNT-05 | Addressed | R0, R4 |
| F-02 | Every request wrote prompt-bearing debug files into the working tree | FR-SEC-05, NFR-PRF-03 | Addressed | R0 |
| F-03 | A build archive was tracked in version control | FR-PKG-01 | Addressed | R0 |
| F-04 | Four packaging lists disagreed, and neither of the two newer packagers included the hook components | FR-PKG-02, FR-PKG-07, FR-PER-11 | Addressed | R2, R3 |
| F-05 | A packager shipped bytecode caches | FR-PKG-03 | Addressed | R2 |
| F-06 | Substring exclusion on absolute paths silently emptied output and failures exited zero (not executed; UNVERIFIED at run time, section 9.2) | FR-PKG-03, FR-PKG-04 | Addressed | R2 |
| F-07 | Agent file name case differed across references; case-sensitive hosts miss it | FR-PKG-05, NFR-POR-03 | Addressed (rename Deferred, 03 Q7) | R2 |
| F-08 | A parity check passed vacuously and ran nowhere in CI | FR-PKG-06 | Avoided by design (no mirror); conditional check Deferred (03 Q1) | R5 |
| F-09 | Tests assumed an install layout absent from the source; some contained no tests | NFR-MNT-03, NFR-POR-02 | Addressed | R0, R2 |
| F-10 | Hooks are Windows-only, depend on the interpreter path and could outlive their budget | FR-PER-20, FR-PKG-07 | Closed by removing hooks (owner, 2026-12-29) | R1, R2 |
| F-11 | Detached children discarded their output, losing errors | FR-PER-10, NFR-REL-01, NFR-REL-02, NFR-OBS-02 | Addressed | R3 |
| F-12 | Score thresholds duplicated across many places | FR-CTR-04, NFR-MNT-06 | Addressed | R1, R4 |
| F-13 | Two policy trees each claiming authority | FR-SKL-01 | Avoided by design | R1 |
| F-14 | Skill index embedded full text, regenerated on import and freshness was unchecked | FR-SKL-04, FR-SKL-05, NFR-MNT-04 | Addressed (metadata only; Q4 answered) | R1, R2 |
| F-15 | A monolithic runtime mixed concerns and hid failures behind silent import fallbacks | NFR-MNT-01, FR-PER-11, NFR-REL-02 | Avoided by design (module boundaries) | R1, R3 |
| F-16 | Docs referenced helper scripts that did not exist | FR-SKL-06, NFR-MNT-07 | Addressed | R4 |
| F-17 | Broken links and an escalation target outside the declared subagents | FR-DSP-04, FR-SKL-06 | Addressed | R1, R4 |
| F-18 | CI lacked Windows, blocking lint, dependencies and packager tests | NFR-MNT-04, NFR-MNT-08, FR-PKG-05 | Addressed | R2 |
| F-19 | Support for an in-source mirror layout was never decided | FR-PKG-06, FR-PKG-07, NFR-POR-02 | Avoided by design (no mirror; Q1 answered, A-Q1) | R2, R5 |
| F-20 | No redaction; prompts persisted verbatim; exposure paths existed | FR-SEC-05, FR-SEC-06, NFR-SEC-02 | Addressed (redaction engine Deferred, 03 NG5) | R0, R3 |
| F-21 | Child processes lacked timeouts; permissive execution-policy flags | FR-SEC-03, FR-SEC-04, FR-MDL-04, FR-PER-13, NFR-REL-04 | Addressed (bypass-flag necessity UNVERIFIED, justification required) | R0, R1, R3 |
| F-22 | Root discovery reimplemented with different markers | NFR-MNT-02 | Avoided by design | R1 |
| F-23 | Dispatch-class prose and code drifted; one of four values tested | FR-DSP-02, NFR-MNT-06 | Addressed | R1, R4 |
| F-24 | Contract score had two forms; the gate parsed one and never fired | FR-CTR-03, FR-CTR-05, NFR-OBS-01 | Addressed | R1 |
| F-25 | CLI output mixed diagnostics with JSON and always exited zero | FR-CLI-01, FR-CLI-02, NFR-OBS-02 | Addressed | R0, R1, R3 |
| F-26 | Skill usage came from recursive historical scans; test scaffolding lived in production | FR-PER-12, NFR-PRF-01, NFR-PRF-03 | Addressed | R0, R1 |
| F-27 | Trust check failed open on unknown settings and took roots from the script's own repository | FR-SEC-07, FR-SEC-08, NFR-SEC-01 | Addressed | R0 |
| F-28 | The criticality tier floor was documented but not enforced | FR-INT-03, FR-MDL-02, FR-MDL-03, FR-MDL-06, NFR-OBS-01 | Addressed | R1 |
| F-29 | Adaptive model scoring was documented but not implemented | FR-MDL-07 | Deferred (03 NG6, 03 Q12) | R1 |
| F-30 | Network and unbounded discovery ran on the dispatch path | FR-MDL-04, FR-MDL-05, NFR-PRF-01, NFR-REL-04 | Addressed | R1 |
| F-31 | Transcripts stayed in the temporary location and nothing was pruned | FR-PER-08, NFR-SEC-02, NFR-PRF-03 | Addressed (window gated, 03 Q8) | R3 |
| F-32 | Unlocked, non-atomic writes; broken fallback lock; unclosed connections | FR-PER-05, FR-PER-06, NFR-REL-03, NFR-MNT-04 | Addressed (append locking gated on evidence) | R2, R3 |
| F-33 | The policy reloader watched a non-existent directory | FR-SKL-07 | Avoided by design | R4 |
| F-34 | A frozen executable was made mandatory without a smoke test | FR-PKG-08 | Addressed (owner decision, 2026-12-31) | R0 |
| F-35 | Distribution metadata incomplete: generic names, no declared dependencies, no policy content | FR-PKG-09, NFR-MNT-08 | Deferred (03 NG7, 03 Q10) | R2, R5 |
| F-36 | Tests wrote into the source tree, depended on the host and some asserted nothing | NFR-MNT-03, NFR-MNT-05 | Addressed | R0 |
| F-37 | Aggregate status said success when all failed; concurrent winner was nondeterministic | FR-DSP-09, FR-DSP-10, FR-DSP-12 | Addressed (Q11 answered, A-Q11) | R1, R4 |
| F-38 | Escalation criteria in code exceeded policy; the cap was not enforced in code | FR-DSP-06, NFR-MNT-06 | Addressed | R1, R4 |
| F-39 | The score gate passed when the scorer was unavailable | FR-CTR-06, FR-CTR-07, NFR-SEC-01 (score-gate stage) | Addressed | R1 |
| F-40 | Strict placeholder rejection dropped logs silently | FR-PER-04, FR-CLI-02 | Addressed | R1, R3 |
| F-41 | Operational docs and a stale agent copy contradicted the implementation | FR-SKL-02, FR-PER-08, NFR-MNT-07 | Addressed | R1, R3, R4 |
| F-42 | The local metrics endpoint bound to all interfaces without authentication | FR-SEC-09 | Addressed | R3 |
| F-43 | CI workflows lacked least-privilege tokens and had schedules that could do nothing | NFR-SEC-03 | Addressed | R2 |
| F-44 | Follow-plan helpers resolved from the working directory with no timeout | FR-PER-13, NFR-POR-02 | Addressed | R2, R3 |

P0 coverage: F-01 (FR-SEC-01, FR-SEC-02, FR-SEC-03), F-02 (FR-SEC-05, NFR-PRF-03), F-03 (FR-PKG-01), all in R0.

---

## 11. Reverse Traceability: Requirement to Findings

"None" in the findings column means the requirement comes from the capability descriptions, best practices or assumptions named in the last column (priority per A-2 where it has no finding).

| Requirement | Findings | Other sources |
|---|---|---|
| FR-INT-01 | None | 01 §1, 01 §3.2 |
| FR-INT-02 | None | 01 §3.2 |
| FR-INT-03 | F-28 | 03 R-30 |
| FR-DSP-01 | None | 01 §1, 01 §2; A-1 |
| FR-DSP-02 | F-23 | 03 R-22 |
| FR-DSP-03 | None | 01 §3.1 |
| FR-DSP-04 | F-17 | 03 R-24 |
| FR-DSP-05 | None | 01 §3.2; 05 §4(a)4; 06 G-12; A-18 |
| FR-DSP-06 | F-38 | 03 R-37; A-9, A-18 |
| FR-DSP-07 | None | 01 §3.1, 01 §3.6 |
| FR-DSP-08 | None | 01 §3.6 |
| FR-DSP-09 | F-37 | 03 R-36 |
| FR-DSP-10 | F-37 | 03 R-36, 03 Q11 |
| FR-DSP-11 | None | 01 §3.1 |
| FR-DSP-12 | F-37 | 03 R-36 (supports); A-17 |
| FR-CTR-01 | None | 01 §3.5 |
| FR-CTR-02 | None | 01 §3.5 |
| FR-CTR-03 | F-24 | 03 R-28; A-3 |
| FR-CTR-04 | F-12 | 03 R-20 |
| FR-CTR-05 | F-24 | 01 §3.6 |
| FR-CTR-06 | F-39 | 03 R-28 |
| FR-CTR-07 | F-39 | 01 §3.6 |
| FR-CTR-08 | None | 01 §3.6 |
| FR-MDL-01 | None | 01 §3.7; 05 §4(a)7 |
| FR-MDL-02 | F-28 | 03 R-30 |
| FR-MDL-03 | F-28 | 01 §3.7 |
| FR-MDL-04 | F-30, F-21 | 03 R-31 |
| FR-MDL-05 | F-30 | 03 R-31 |
| FR-MDL-06 | F-28 | 01 §3.7 |
| FR-MDL-07 | F-29 | 03 R-30, 03 NG6, 03 Q12 |
| FR-PER-01 | None | 01 §3.4 |
| FR-PER-02 | None | 01 §3.4 |
| FR-PER-04 | F-40 | 03 R-38 |
| FR-PER-05 | F-32 | 03 R-39 |
| FR-PER-06 | F-32 | 03 R-39; A-8 |
| FR-PER-08 | F-31, F-41 | 03 R-32, 03 Q8 |
| FR-PER-10 | F-11 | 03 R-17 |
| FR-PER-11 | F-15, F-04 | 03 R-17 |
| FR-PER-12 | F-26 | 03 R-33 |
| FR-PER-13 | F-44, F-21 | 01 §3.3; 03 R-44 |
| FR-PER-14 | None | 01 §3.3 |
| FR-PER-15 | None | 01 §3.4 |
| FR-PER-17 | None | Owner request (2026-12-29) |
| FR-PER-18 | None | Owner request (2026-12-29) |
| FR-PER-19 | None | Owner request (2026-12-29) |
| FR-PER-20 | None | Owner request (2026-12-29) |
| FR-PER-21 | None | Owner request (2026-12-29) |
| FR-PER-22 | None | Owner request (2026-12-29) |
| FR-PER-23 | None | Owner request (2026-12-29); A-40 |
| FR-SKL-01 | F-13 | 03 R-19; 06 §3 A-4 |
| FR-SKL-02 | F-41 | 01 §1, 01 §3.1 |
| FR-SKL-03 | None | 05 §4(b)1, 05 §4(b)3; 06 §3 AD-1; A-4 |
| FR-SKL-04 | F-14 | 03 R-18; 04 B-3 |
| FR-SKL-05 | F-14 | 03 Q4 |
| FR-SKL-06 | F-16, F-17 | 03 R-23, R-24 |
| FR-SKL-07 | F-33 | 03 R-40 |
| FR-SKL-08 | None | 01 §3.6; A-11 |
| FR-SEC-01 | F-01 | 03 R-01; 04 B-1; A-5 |
| FR-SEC-02 | F-01 | 03 R-02; 04 B-1 |
| FR-SEC-03 | F-01, F-21 | 03 R-03 |
| FR-SEC-04 | F-21 | 03 §9 deferred note |
| FR-SEC-05 | F-02, F-20 | 03 R-04; A-5 |
| FR-SEC-06 | F-20 | 03 R-04 |
| FR-SEC-07 | F-27 | 03 R-29 |
| FR-SEC-08 | F-27 | 03 R-29 |
| FR-SEC-09 | F-42 | 03 R-43; A-21 |
| FR-SEC-10 | None | 05 §4(a)6; 06 §3 AD-5 |
| FR-CLI-01 | F-25 | 03 R-27 |
| FR-CLI-02 | F-25, F-40 | 03 R-38 |
| FR-CLI-03 | None | 03 §5.6; A-6 |
| FR-CLI-04 | None | 03 R-27; A-6 |
| FR-CLI-05 | None | 01 §3.2, 01 §3.3, 01 §3.5, 01 §3.7; A-19 |
| FR-PKG-01 | F-03 | 03 R-05, 03 Q5 |
| FR-PKG-02 | F-04 | 03 R-08, 03 Q3 |
| FR-PKG-03 | F-05, F-06 | 03 R-09 |
| FR-PKG-04 | F-06 | 03 R-09 |
| FR-PKG-05 | F-07, F-18 | 03 R-07, R-10; 04 B-2 |
| FR-PKG-06 | F-08, F-19 | 03 R-13, 03 Q1 |
| FR-PKG-07 | F-04, F-10, F-19 | Owner decision (2026-12-31) |
| FR-PKG-08 | F-34 | 03 R-35, 03 Q9 |
| FR-PKG-09 | F-35 | 03 R-41, 03 NG7, 03 Q10 |
| NFR-SEC-01 | F-01, F-27, F-39 | 05 §4(c)2 |
| NFR-SEC-02 | F-20, F-31 | 05 §4(c)4; A-24 |
| NFR-SEC-03 | F-43 | 03 R-43 |
| NFR-REL-01 | F-10, F-11 | 05 §4(c)2 |
| NFR-REL-02 | F-11, F-15 | 03 R-17 |
| NFR-REL-03 | F-32 | 03 R-39 |
| NFR-REL-04 | F-21, F-10, F-30 | 03 R-03, R-15, R-31 |
| NFR-PRF-01 | F-30, F-26 | 03 R-31, R-33 |
| NFR-PRF-03 | F-02, F-31, F-26 | None |
| NFR-PRF-04 | None | Owner request (2026-12-31) |
| NFR-OBS-01 | F-24, F-28 | 01 §3.4; A-23 |
| NFR-OBS-02 | F-25, F-10, F-11 | None |
| NFR-OBS-03 | None | 01 §3.4; A-13 |
| NFR-OBS-04 | None | 04 m-6; A-15 |
| NFR-OBS-05 | None | Owner request (2026-12-31) |
| NFR-POR-02 | F-09, F-19, F-44 | 03 Q1 |
| NFR-POR-03 | F-07 | 03 R-06, 03 Q7; 04 B-2 |
| NFR-POR-04 | None | 04 B-1, 04 B-3; 01 §3.8 |
| NFR-POR-05 | None | 05 §2 C2, 05 §4(b)5; 03 Q7 |
| NFR-MNT-01 | F-15 | 03 R-25, R-26 |
| NFR-MNT-02 | F-22 | 03 R-26 |
| NFR-MNT-03 | F-36, F-09 | 03 R-34, R-14 |
| NFR-MNT-04 | F-18, F-14, F-32 | 03 R-11, R-12, R-18, R-43 |
| NFR-MNT-05 | F-01, F-36 | 03 R-34; 06 §3 AD-2 |
| NFR-MNT-06 | F-12, F-23, F-38 | 03 R-20, R-22, R-37 |
| NFR-MNT-07 | F-41, F-16 | 03 R-42 |
| NFR-MNT-08 | F-35, F-18 | 03 R-41, R-43 |
| NFR-PRV-01 | None | Owner request (2026-12-29); A-40 |
| NFR-PRV-02 | None | Owner request (2026-12-29); A-40 |
| NFR-PRV-03 | None | Owner request (2026-12-29); A-40 |
| NFR-PRV-04 | None | Owner request (2026-12-29); A-40 |
| NFR-OPS-01 | None | Owner request (2026-12-29); A-40 |
| NFR-OPS-02 | None | Owner request (2026-12-29); A-40 |
| FR-DSP-13 | None | rules/Workflow.Policy; owner decision |
| FR-DSP-14 | None | rules/Runtime.Budget |
| FR-DSP-15 | None | rules/Runtime.Budget |
| FR-DSP-16 | None | rules/Workflow.Policy; Owner request (2026-12-31); A-41 |
| FR-DSP-17 | None | rules/Workflow.Policy; Owner request (2026-12-31); A-41 |
| FR-SEC-15 | None | rules/Trust.Boundary; Owner request (2026-12-31); A-41 |
| FR-SEC-16 | None | rules/Trust.Boundary; Owner request (2026-12-31); A-41 |
| FR-HST-01 | None | Owner request (2026-12-29); Appendix B |
| FR-HST-02 | None | Owner request (2026-12-29); Appendix B |
| FR-HST-03 | F-13, F-41 | Owner request (2026-12-29); Appendix B |
| FR-HST-04 | None | Owner request (2026-12-29); Appendix B |
| FR-HST-05 | None | Owner request (2026-12-29); Appendix B |
| FR-HST-06 | None | Owner request (2026-12-29); Appendix B |
| FR-HST-07 | None | Owner request (2026-12-29); Appendix B |
| FR-ROL-01 | None | Owner request (2026-12-29); A-27 to A-29 |
| FR-ROL-02 | None | Owner request (2026-12-29); A-27 to A-29 |
| FR-ROL-03 | None | Owner request (2026-12-29); A-27 to A-29 |
| FR-ROL-04 | None | Owner request (2026-12-29); A-27 to A-29 |
| FR-ROL-05 | None | Owner request (2026-12-29); A-27 to A-29 |
| FR-ROL-06 | None | Owner request (2026-12-29); A-27 to A-29 |
| FR-ROL-07 | None | Owner request (2026-12-29); A-27 to A-29 |
| FR-SKL-09 | None | Owner request (2026-12-29); A-28, A-30 |
| FR-SKL-10 | None | Owner request (2026-12-29); A-28, A-30 |
| FR-SKL-11 | None | Owner request (2026-12-29); A-28, A-30 |
| FR-SKL-12 | None | Owner request (2026-12-29); A-28, A-30 |
| FR-SKL-13 | None | Owner request (2026-12-29); A-28, A-30 |
| FR-SKL-14 | None | Owner request (2026-12-29); A-28, A-30 |
| FR-SKL-15 | None | Owner request (2026-12-29); A-28, A-30 |
| FR-SEC-12 | F-01 | A-28 |
| FR-SEC-13 | F-01 | A-28 |
| FR-SEC-14 | F-01 | A-28 |
| NFR-POR-06 | None | A-25; Appendix B |

Counts: functional requirements 112 (INT 3, DSP 17, CTR 8, MDL 7, PER 19, SKL 15, SEC 15, CLI 5, PKG 9, HST 7, ROL 7); non-functional requirements 34 (SEC 3, REL 4, PRF 3, OBS 5, POR 5, MNT 8, PRV 4, OPS 2); total 146. P0 requirements: FR-SEC-01, FR-SEC-02, FR-SEC-03, FR-SEC-05, FR-SEC-12, FR-SEC-13, FR-SEC-14, FR-PKG-01, NFR-PRF-03, NFR-MNT-05 (FR-SEC-12 to FR-SEC-14 gate R4, where external content first becomes usable).

---

## Appendix A. Analysis register

The seven analysis files (01 to 07) described an earlier implementation of this product, not the system specified here. Every citation of the form "NN X" in this package (for example "02 F-01", "03 R-29", "05 §4(c)2 [V]", "06 §3 AD-5") resolves to one row in the tables below, which state the lesson or fact in generic terms. The analysis files themselves are background, non-normative, and are not part of this package.

Notes: priorities (P0, P1, P2) of 02 findings and severities of 04 items are those assigned by the analysis. Evidence tags of 05 items are kept: [V] verified in a fetched primary page, [S] search summary or third-party only, [U] unverified or not found. "WIP" means uncommitted work in progress in the earlier implementation. Where a citation lists several IDs after one file number (for example "02 F-01, F-02" or "02 F-24 to F-28"), every ID belongs to that file.

### A.1 File 01 (survey of the earlier implementation)

| Citation | Summary |
|---|---|
| 01 | Read-only survey of the earlier implementation: purpose, architecture, features per area, tests and CI, uncommitted work, observations and survey limits. |
| 01 §1 | Purpose: a coordinator agent that never implements work; it normalises the prompt, picks one dispatch path, dispatches to architect, developer and reviewer subagents, validates contracts, selects models and persists curated logs. |
| 01 §2 | Architecture: entry agent file loads policy skills; intake, runtime CLI, dispatch classifier, model resolver, three subagents, contract scorer gate, hook-driven curated logging, telemetry. Coordinator calls only the three subagents; narrowest path wins: direct, single, multi, concurrent. |
| 01 §3.1 | Routing: exactly one of four dispatch classes with required metadata; concurrent only without shared state; narrowest-skill-first routing; developer-to-architect escalation; P0 and P1 architect peer review; precedence security and legal, then workspace, rule, skill. |
| 01 §3.1 (escalation criteria) | Escalation fired when a developer result was partial and an uncertainty held an architecture keyword. Policy phrases: architecture gap, design undefined, interface missing, boundary unclear, schema conflict, plus bare contract, dependency, component. Cap: one per task. |
| 01 §3.1 (escalation criteria, code drift) | The runtime instead matched the bare words architecture, design, interface, boundary and schema as substrings over the whole text, and kept no escalation count (see 02 F-38). |
| 01 §3.2 | Dispatch: intake gate with up to three clarifying questions; executor with retry budget; at most three orchestration cycles; directory allow-list trust boundary against traversal and symlinks (bypassable, 02 F-01); preferred frozen executable with interpreter fallback. |
| 01 §3.3 | Persistence: request handler persisted logs and transcripts and could run a skill script; skill discovery wrote a generated manifest; the log store scaffolded from templates; a runbook held mode state; follow-plan mode wrote a suggestions log. |
| 01 §3.4 | Logging: levels minimal, compact, full mapped from dispatch class (failure forces full); one curated checkpoint per cycle; post-tool payloads are telemetry only; cycle identity plus fingerprint dedupe, weekly duplicate ratio below 5%. |
| 01 §3.5 | Contract validation: subagents self-validate against per-role checklists; handoff sections Status, Artifacts, Uncertainties, Follow-up; auto-repair, partial status, architecture-gap scan; keyword-presence score out of 100, default threshold 70. |
| 01 §3.6 | Quality gates: evidence schema (claim status, cycle identifier, evidence type, artifact path, timestamp, result); an acceptance gate of 4 conditions (count only, never enumerated); score bands below 50 fail, 50 to 69 partial, 70 and above pass. |
| 01 §3.6 (gates in workflow) | Further gates: complex-feature architecture hard stop before development, P0 and P1 peer review, never self-review, and an evidence gate; a follow-up action was required below score 70. |
| 01 §3.7 | Model policy: adaptive score-based (default) and strict deterministic modes; 14-day calibration, minimum 20 samples, prior 0.60 versus observed 0.40, reliability clamp 0.85 to 1.05, per-role weights, P0 to P3 minimum tiers. Code implemented precedence and tier filtering only. |
| 01 §3.8 | Deployment: several disagreeing packagers (a CI-built archive, a WIP archive without hooks, a copy script, a wheel without skills, templates or dependencies); the root-versus-mirror parity script was not run in CI. |
| 01 §4 | Tests and CI: about 34 test modules, two without tests, suite not hermetic; CI Linux only on two Python versions with advisory lint; CI test job missed a runtime dependency. |
| 01 §6 | Eleven observations: duplicate policy trees, agent file-name case mismatch, Windows-only hardcoded hook paths, parity not in CI, manifest embedding full texts, very large modules, advisory lint, no executable skill scripts, broken links, three-versus-four dispatch types, undeclared escalation target. |
| 01 §8 | Survey limits: several areas read only for structure; line references could drift; the test suite was never executed. |

### A.2 File 02 (findings and suggestions)

| Citation | Summary |
|---|---|
| 02 | Findings F-01 to F-44 on the earlier implementation, each with evidence, impact, recommendation, effort and priority; revised once (all of F-01 to F-23 re-checked, F-24 to F-44 added). |
| 02 Revision 2 | Re-check outcome: 12 confirmed, 11 corrected, none refuted; 21 new findings; F-02 raised to P0, F-07 lowered to P1, F-20 raised to P1. P0 set: F-01, F-02, F-03. |
| 02 F-01 | (P0) Skill-script runner joined unvalidated skill and script names (path traversal), ran Python scripts directly to skip the trust check, forced permissive trust for other types; no traversal test. |
| 02 F-02 | (P0) Six kinds of debug files holding full prompts and outputs were written unconditionally to the package root and working directory, one per request; none was ignored by version control. |
| 02 F-03 | (P0) The built distribution archive was tracked in version control and generated deployment artifacts were not ignored, causing bloat, stale-artifact drift and accidental commits. |
| 02 F-04 | (P1) Four hand-maintained packaging include lists disagreed; one packager omitted the hooks directory, so its package could not run hooks and normalisation was silently skipped. |
| 02 F-05 | (P1) A packager copied listed directories recursively with no exclusions, shipping bytecode caches, and overwrote its output with no dry run. |
| 02 F-06 | (P1) A deploy-copy script excluded paths by substring match on absolute paths, so under the documented install location everything was silently skipped; it printed failures but exited zero. |
| 02 F-07 | (P1) Agent definition file-name case differed between version control and lookups, so case-sensitive filesystems missed it and CI could not notice; lowered from P0 because the shipped archive contained it. |
| 02 F-08 | (P1) Root-versus-mirror parity check passed vacuously when the mirror was absent, even when explicitly named; unreadable files compared equal; skills were excluded; it never ran in CI. |
| 02 F-09 | (P2) Hook tests resolved a nested install layout relative to the working directory; two preview "test" files held no test functions; CI faked the layout by copying scripts. |
| 02 F-10 | (P1) Host hook commands were Windows-only shell invocations with 5 s and 10 s budgets, while the post-chat hook waited up to 120 s for its runner; failures reached only stderr. |
| 02 F-11 | (P2) Logging spawned child processes with output discarded and never waited on them, losing errors; the file-lock library was an optional import with a defective fallback (02 F-32). |
| 02 F-12 | (P2) Score-band thresholds (50 and 70) were duplicated as literals in six places with no shared constant, so policy and code could drift. |
| 02 F-13 | (P1) Two policy trees (skill folders and a legacy rules folder) coexisted, and the skills contradicted each other on which tree was authoritative. |
| 02 F-14 | (P1) The generated skills manifest embedded every policy file's full text, which nothing read; it was rewritten at import on every CLI request; CI checked only that it was non-empty. |
| 02 F-15 | (P2) A runtime module of about 2,800 lines mixed dispatch, locking, trust, init, script running and request handling; a silent import fallback for the logging module appeared three times. |
| 02 F-16 | (P2) Agent docs told the agent to run example skill scripts that did not exist (skill folders held only policy text); a test even validated a nonexistent script path as allowed. |
| 02 F-17 | (P2) The agent file declared three subagents while the budget policy escalated to an undeclared fourth agent; instruction-file links pointed at a layout absent from the tree. |
| 02 F-18 | (P1) CI ran Linux only on two Python versions, lint was advisory (error-class baseline 2 hits), the test job lacked a runtime dependency and packagers were untested. |
| 02 F-19 | (P1) Open question whether an in-repository mirror of the install layout was intended; the install layout was in real use on the machine, while CI faked the in-repository mirror. |
| 02 F-20 | (P1) No redaction existed anywhere; prompts and transcripts persisted verbatim. Exposure paths: unignored debug dumps (F-02) and never-deleted temp transcripts (F-31). Raised from P2. |
| 02 F-21 | (P2) Child processes used argument lists (no shell) but several launches had no timeout (skill scripts, follow-plan processors, model discovery, one hook write); some passed a script-policy bypass flag. |
| 02 F-22 | (P2) Repository-root discovery was reimplemented in six places with different marker files; deferred. Generated build metadata was tracked. |
| 02 F-23 | (P2) The four-value dispatch classifier had only one value tested, and policy prose listed three dispatch paths in places. |
| 02 F-24 | (P1) Contract score stored as an integer by the request handler but as "NN out of 100" text by the post-chat hook; the score gate parsed only text, so never fired; a payload step crashed on text. |
| 02 F-25 | (P1) The CLI promised one JSON document on stdout, but the runtime printed diagnostic lines first; exit code was zero whether or not the skill failed. |
| 02 F-26 | (P1) Request handler recursively scanned the working tree four times per call for skill-usage logs, merged skills from any historical or nested log, and wrote stub logs: test scaffolding in production. |
| 02 F-27 | (P1) Trust check failed open on an unrecognised trust-mode value, took its allowed root from the nearest repository above the script (any repository passed), and allowed a test directory the policy omitted. |
| 02 F-28 | (P1) Policy minimum model tier per criticality (P0 frontier, P1 and P2 balanced) was not enforced: criticality mattered only without a default model; tier names were not case-normalised. |
| 02 F-29 | (P2) Model policy described adaptive telemetry-weighted selection (priors, reliability clamp, per-role weights, cost tie-break) with no code counterpart; runtime used precedence plus tier only. |
| 02 F-30 | (P1) Every dispatch preparation without a catalog ran discovery that queried networked provider SDKs, paged a whole model hub without limit, ran a CLI without timeout and read all session logs. |
| 02 F-31 | (P1) Post-chat hook created temp transcript files that were never deleted (dozens accumulated), and stored transcripts were never pruned although policy said curated logs should be. |
| 02 F-32 | (P2) Log-store appends and the dedupe store's read-modify-write took no lock and wrote non-atomically; the Windows fallback lock locked and unlocked different bytes; database connections were never closed. |
| 02 F-33 | (P2) The policy hot-reloader defaulted to a nonexistent directory above the repository, watched nothing and had no subscribers, yet ran on every dispatch. |
| 02 F-34 | (P1) Agent docs made an untested frozen executable the mandatory entrypoint; the frozen build bundled no data and launched children assuming an interpreter, so persistence likely failed. |
| 02 F-35 | (P2) The wheel installed generic top-level package names, omitted skills and templates, declared no dependencies, understated the Python floor and listed lint tools as runtime requirements; build metadata was tracked. |
| 02 F-36 | (P1) Tests were not hermetic: they wrote into the repository, import rewrote the manifest, two files had no tests, one assertion was tautological, a test artifact was tracked. The suite was never run. |
| 02 F-37 | (P2) Dispatch executor reported success even when every agent payload failed; the concurrent winner could be a failure and was nondeterministic on ties; the sequential path continued after failures. |
| 02 F-38 | (P2) Code escalation keywords included bare words matched as substrings, broader than the policy phrase list; the one-escalation-per-task cap was not counted in code. |
| 02 F-39 | (P2) Scoring passed the gate when the scorer could not be loaded (fail-open); the scorer was a keyword-presence heuristic, so a short response with the right words reached 70. |
| 02 F-40 | (P2) Strict placeholder checking scanned all metadata strings for variable-like tokens and dropped the whole log record on a hit, while the runner exited zero with no visible error. |
| 02 F-41 | (P2) Operational docs named another maintained source and prompt location; a stale divergent copy of the agent file shipped; docs described retention, reload and trust behaviour the code lacked. |
| 02 F-42 | (P2) The metrics HTTP server bound all network interfaces with no authentication. |
| 02 F-43 | (P2) No CI workflow declared token permissions; scheduled rotation jobs ran on fresh checkouts where nothing existed to rotate. |
| 02 F-44 | (P2) Follow-plan mode ran its processor scripts by working-directory-relative path with no timeout, so its reports silently went missing in other workspaces. |
| 02 top 10 | Prioritised top ten of the revision, items 1 to 10 below; the remaining P1 findings were F-04 to F-08, F-10, F-13, F-14, F-18 to F-20, F-26 and F-34. |
| 02 top 10 item 1 | F-01 (P0): contain skill-script execution to the skill's own folder at all three launch sites and route it through the validated runner. |
| 02 top 10 item 2 | F-02 (P0): remove or gate the six prompt-bearing debug writes and ignore their name patterns. |
| 02 top 10 item 3 | F-03 (P0): untrack the built archive and ignore archives and generated deployment artifacts. |
| 02 top 10 item 4 | F-24 (P1): make the score gate work for integer scores and stop the payload step crashing on text scores. |
| 02 top 10 item 5 | F-25 (P1): CLI stdout carries exactly one JSON document. |
| 02 top 10 item 6 | F-27 (P1): trust mode fails closed and allowed roots no longer come from the script's own repository. |
| 02 top 10 item 7 | F-28 (P1): enforce the criticality minimum tier in model resolution. |
| 02 top 10 item 8 | F-36 (P1): make the test run hermetic, the prerequisite for verifying every other fix. |
| 02 top 10 item 9 | F-31 (P1): delete temp transcripts and set a transcript retention window. |
| 02 top 10 item 10 | F-30 (P1): keep unbounded and networked model discovery off the dispatch path. |

### A.3 File 03 (hardening design spec for the earlier implementation)

| Citation | Summary |
|---|---|
| 03 | Hardening spec (draft v3): goals and non-goals, current state, requirements R-01 to R-44, interfaces, schemas, phases 0 to 10, acceptance per requirement, risks, open questions Q1 to Q12, traceability. |
| 03 §1 | Goals G1 to G9 and non-goals NG1 to NG7; guiding principle: smallest change per requirement, no rewrite. |
| 03 G1 | Close the script-execution trust boundary bypass (F-01) and stop leaking output into the working tree (F-02). |
| 03 G2 | Deterministic packaging: one canonical packager, no build artifacts in version control, agent file found on case-sensitive filesystems (F-03 to F-07). |
| 03 G3 | CI reflects real usage: Windows job, blocking lint, parity and manifest-freshness gates where the feature is supported (F-08, F-14, F-18). |
| 03 G4 | Remove silent-failure modes in hooks and logging, including the silent import fallback (F-10, F-11, F-15). |
| 03 G5 | Reduce drift between policy text and code (F-12, F-13, F-23). |
| 03 G6 | Fix documentation that contradicts the tree (F-16, F-17, F-19, F-41). |
| 03 G7 | Make runtime data contracts true: one score form, JSON-only CLI stdout, skill usage from the current request only, criticality minimum tier enforced (F-24 to F-26, F-28). |
| 03 G8 | Make the test suite hermetic so every requirement can be verified without dirtying the tree (F-36). |
| 03 G9 | Remove prompt and transcript exposure and resource-leak paths, and keep unbounded discovery off the dispatch path (F-02, F-20, F-30, F-31). |
| 03 NG1 | No rewrite or wholesale split of the large runtime and logging modules; full modular split deferred. |
| 03 NG2 | No new features, agents, skills or dependencies; no new executable skill scripts. |
| 03 NG3 | No change to routing semantics, model policy values or log content schema beyond what is listed. |
| 03 NG4 | No cross-platform hook rewrite unless the owner says non-Windows hosts are required (Q2). |
| 03 NG5 | No redaction engine; exposure is closed by removing the leaking paths (R-04, R-32) instead. |
| 03 NG6 | No implementation of the adaptive model-scoring formulas; only the documentation is corrected (F-29). |
| 03 NG7 | No rename of the generic top-level Python packages (F-35); see Q10. |
| 03 R-01 | (MUST) Skill name must be one path component; the script must resolve (real path, case-normalised, common-path test) inside that skill's folder inside the skills root, at all three launch sites; violations execute nothing. |
| 03 R-02 | (MUST) After containment, every skill script, Python included, runs through the single validated script runner; the runner never sets or mutates the trust mode; direct interpreter launches are removed. |
| 03 R-03 | (MUST) All skill-script execution is bounded by the runner's existing 30 s timeout with no new setting; a timeout returns the existing execution-failed message. |
| 03 R-04 | (MUST, amended) All six debug artifact kinds are removed or gated behind one debug opt-in; their name patterns are ignored by version control. |
| 03 R-05 | (MUST) Build and generated artifacts (archives, deployment manifest and readme) are untracked and ignored, or documented if tracking is deliberate. |
| 03 R-06 | (MUST) No rename: every agent-file lookup is case-insensitive so it is found on case-sensitive filesystems; the packaged member name stays unchanged. |
| 03 R-07 | (MUST) Package validation fails if a required member is missing, the agent file appears zero or several times (case-insensitive), or the manifest is empty. |
| 03 R-08 | (MUST) Exactly one source of packaging include and exclude rules, held as constants in the canonical packager; other packagers import them or are deleted. |
| 03 R-09 | (MUST) Retained packagers exclude caches, bytecode and test files, match exclusions per path component relative to the root, and exit non-zero on any copy failure or missing agent file. |
| 03 R-10 | (SHOULD) The canonical packager accepts an optional output directory; a smoke test builds into a temp directory and asserts required members and no caches. |
| 03 R-11 | (MUST) The CI test job adds a Windows leg alongside Linux. |
| 03 R-12 | (MUST, amended) CI lint blocks on the syntax and undefined-name error class after fixing its 2 baseline hits; full-rule blocking is a later follow-up once the full count is zero. |
| 03 R-13 | (MUST, gated on Q1) Wire the parity check into CI covering skills and agent file, or remove it with its tests; if unanswered, print an explicit skip; an explicitly named missing mirror fails. |
| 03 R-14 | (SHOULD, amended) Hook tests resolve the repository root from their own location so the CI copy step goes; assertion-free preview files become real tests or leave the test namespace. |
| 03 R-15 | (MUST) The post-chat hook returns within the host hook timeout by launching its runner detached, with runner stderr appended to the log; shortening the runner timeout was rejected. |
| 03 R-16 | (SHOULD) Document that the host hooks are Windows-only; add a portable variant only if Q2 requires it. |
| 03 R-17 | (SHOULD) Detached child output goes to the existing log handle instead of being discarded; emit one stderr warning when the lock library or logging module cannot be imported. |
| 03 R-18 | (MUST, amended) Linux CI regenerates the manifest to a temp path and fails if its parsed JSON differs from the committed one (parsed, because of line endings); auto-init opt-in deferred. |
| 03 R-19 | (MUST) The readme names the canonical policy tree and legacy policy files carry a one-line deprecation header. |
| 03 R-20 | (SHOULD, amended) Score-band thresholds are defined once in the scorer and imported everywhere; a test parses them from the policy text and asserts equality. |
| 03 R-21 | (Superseded) The secrets-exposure audit was completed in 02 F-20; the exposure is closed by R-04 and R-32. |
| 03 R-22 | (SHOULD) One table-driven test pins the four dispatch values and their precedence; three-type wording is corrected to four. |
| 03 R-23 | (SHOULD) Example skill-script names in agent docs are marked as placeholders; no script is added. |
| 03 R-24 | (SHOULD) Instruction-file links become valid relative paths (or the install layout is stated); the undeclared escalation target is replaced by an allowed one. |
| 03 R-25 | (SHOULD, optional) Extract the script-running and trust block into one module with re-exports, only after R-01 to R-03 are green. |
| 03 R-26 | (MAY, deferred) A shared repository-root helper; deferred because sites used different marker semantics and it would deepen an existing import cycle. |
| 03 R-27 | (MUST) CLI stdout is exactly one JSON document; diagnostics go to stderr or the logger; no new output fields. |
| 03 R-28 | (MUST) One parser accepts integer, float, numeric text and "NN out of 100" text; acceptance derivation and payload preparation use it; malformed input yields no value. (SHOULD) An unavailable scorer fails the gate. |
| 03 R-29 | (MUST) Trust mode is normalised and unknown values mean strict. (SHOULD) Allowed roots come from an explicit repository-root setting, else package root and working directory, never the script's own repository. |
| 03 R-30 | (MUST) Without an explicit minimum tier, derive it from criticality (P0 frontier, P1 and P2 balanced, P3 none); normalise tier names; report whether the floor was enforced. (SHOULD) Document enforced versus guidance rules. |
| 03 R-31 | (MUST) The dispatch path triggers no network or unbounded discovery: load the persisted catalog first, else query the local host provider only; the discovery CLI call gets the 30 s timeout. |
| 03 R-32 | (MUST) Temp transcripts are deleted after reading, only when inside the temp directory with the expected name prefix. (SHOULD) Age-based pruning of stored transcripts once Q8 sets a window. |
| 03 R-33 | (MUST) The request handler reads at most one skill-usage log in the working directory, with no recursive scans; safeguard, hint and stub passes are removed; reported skills come only from this request. |
| 03 R-34 | (MUST) A test run leaves the working tree unchanged and calls no host model discovery; fixtures live in temp directories. (SHOULD) Fix the tautological assertion and untrack the test artifact. |
| 03 R-35 | (MUST) Docs must not require the frozen executable until a smoke test shows one JSON document on stdout and a written log entry; the interpreter path stays primary. |
| 03 R-36 | (SHOULD, gated on Q11) Dispatch status derives from payloads (all failed is failure, some failed is partial); failures rank last and ties break by agent name. |
| 03 R-37 | (SHOULD) The code escalation keyword list equals the policy table, kept as one list with a comparison test; the one-escalation cap is documented as the coordinator's duty, no counter added. |
| 03 R-38 | (SHOULD) On placeholder rejection the hook runner writes one stderr line and exits with a distinct non-zero code; the default mode is unchanged. |
| 03 R-39 | (SHOULD) The dedupe store is written atomically (temp file plus replace); the faulty Windows lock fallback is removed so the lock library is the only path; database connections are closed. |
| 03 R-40 | (SHOULD) The policy hot-reloader defaults to the real skills directory with a test, or the call is removed. |
| 03 R-41 | (SHOULD) Package metadata declares runtime dependencies and the tested Python floor; lint tools move to development requirements; build metadata is untracked. |
| 03 R-42 | (SHOULD) Operational docs match the tree; the stale agent-file copy is marked superseded or not shipped; retention is stated as not implemented until delivered. |
| 03 R-43 | (SHOULD) Workflows declare read-only permissions; no-op schedules are removed or documented; the test job installs runtime requirements; the metrics server binds loopback by default. |
| 03 R-44 | (SHOULD) Follow-plan processors are resolved from the package root, not the working directory, with the existing 30 s timeout. |
| 03 §5.2 | Package content contract: one include list; required members (agent file, manifest, logging module, runtime module, request handler) and forbidden patterns (caches, bytecode, tests, archives, debug files). |
| 03 §5.4 | Skill-script results are strings with fixed failure prefixes, plus one new "path rejected" prefix; a failure is not distinguishable from output by type. |
| 03 §5.5 | Two stored score forms (integer 0 to 100 and "NN out of 100" text) stay valid without migration; every reader goes through the single parser; bands unchanged. |
| 03 §5.6 | CLI result: stdout is only the JSON object the handler already built (logging level, manifest summary, skill and script output, skill usage, event flags, metadata, cycle identifier, contract score); field set unchanged. |
| 03 §6 | Migration plan: one change set per phase, each leaving tests green. Order: 0 before 3, 1 before 8, 4a before 6 and 9; only 4b depends on Q1; R-32 ships with R-15; R-27 before R-33. |
| 03 phases 0 to 10 | The eleven migration steps 0, 1, 2, 3, 4a, 4b, 5, 6, 7, 8, 9, 10 of 03 §6, one row each below. |
| 03 phase 0 | Hygiene: ignore rules, untrack the archive, remove or gate the debug writes, JSON-only stdout (R-04, R-05, R-27). |
| 03 phase 1 | Trust boundary: name and real-path containment, all launch sites through the validated runner, timeouts, trust-mode normalisation and allowed roots (R-01 to R-03, R-29). |
| 03 phase 2 | Agent-file lookup: case-insensitive lookup and package assertion, no rename (R-06, R-07). |
| 03 phase 3 | Packager consolidation: hoisted include constants, output-directory option, other packagers deleted or re-pointed, smoke test (R-08 to R-10). |
| 03 phase 4a | Test independence: tests resolve the root themselves, CI copy step dropped, links fixed, hermetic test run (R-14, R-24, R-34). |
| 03 phase 4b | Parity decision gated on Q1: wire into CI, remove, or print an explicit skip; does not block later phases (R-13). |
| 03 phase 5 | CI hardening: Windows leg, blocking error-class lint, manifest freshness, workflow permissions, schedule cleanup, runtime requirements in tests (R-11, R-12, R-18, R-43). |
| 03 phase 6 | Hook reliability: detached runner, child output to log, import warnings, platform note, temp-transcript deletion, visible placeholder rejection, atomic dedupe (R-15 to R-17, R-32, R-38, R-39). |
| 03 phase 7 | Drift and docs: threshold constant, dispatch-values test, doc fixes, legacy-policy header (R-19 to R-24). |
| 03 phase 8 | Optional extraction of the script-running block into its own module, after phase 1 (R-25). |
| 03 phase 9 | Runtime correctness: score parser, criticality floor, bounded discovery, skill-usage fix, executable wording, escalation keywords, reloader path, follow-plan paths, gated dispatch status (R-28, R-30, R-31, R-33, R-35 to R-37, R-40, R-44). |
| 03 phase 10 | Packaging metadata and documentation truth (R-41, R-42). |
| 03 §8 | Risks and open questions: Q1 to Q12, compatibility guarantees (CLI flags, hook commands, return types, packaged names, log schema unchanged), the list of intentional behaviour changes, and a risk table with mitigations. |
| 03 Q1 | Is the nested install layout supported, and is an in-repository mirror intended? Install layout was in use; default: supported for installs, not for in-repository tests; parity prints a skip. |
| 03 Q2 | Must hooks run on macOS and Linux? Decides whether the platform requirement stays documentation-only. |
| 03 Q3 | Which extra documentation and build files belong in the deployed package? |
| 03 Q4 | Does anything consume the manifest's embedded full text? In-repository answer: no; external consumers unconfirmed. Gates dropping it and making auto-init opt-in. |
| 03 Q5 | Is the built archive intentionally tracked (distribution through version control)? |
| 03 Q6 | Keep or delete the two work-in-progress deploy scripts? |
| 03 Q7 | Does the host require a specific file-name case for agent files on case-sensitive hosts? Gates any rename. |
| 03 Q8 | What retention window applies to stored transcripts and curated logs? The policy gave no number. |
| 03 Q9 | Is the frozen executable a supported entrypoint? |
| 03 Q10 | Is the Python wheel a supported distribution? If so, generic package names and missing skills and templates need a decision. |
| 03 Q11 | Should the dispatch executor report failure or partial status from payloads? It is a behaviour change for callers. |
| 03 Q12 | Is the adaptive model scoring meant for the language-model coordinator or for the runtime: implement it, or reword the policy? |
| 03 §9 | Traceability matrix mapping every finding F-01 to F-44 to requirements and phases, a reverse check, and an explicit deferred list. |
| 03 §9 deferred note | Deferred: full modular split; one synchronous hook-write timeout and the script-policy bypass flag pending a need audit; redaction engine; adaptive scoring; package rename; dispatch status (Q11); root helper; manifest text removal. |

### A.4 File 04 (architect review of the 03 draft)

| Citation | Summary |
|---|---|
| 04 | Architect review of the first spec draft: verdict approve with changes; 3 blockers, 7 majors, 7 minors, all fixed or accepted in the next draft. |
| 04 B-1 | (Blocker) Containment was circular: an unvalidated skill name like a parent reference moved the allowed root; a third direct launch path was missed; rooted and drive-relative paths escaped an absolute-path test. |
| 04 B-2 | (Blocker) Renaming the agent file contradicted the keep-shipped-name constraint and was irreversible on an unverified premise; fix: case-insensitive lookup, unchanged packaged name, exactly-one check. |
| 04 B-3 | (Blocker) Manifest freshness gate would fail by construction because the committed file had Windows line endings; fix: compare parsed JSON on the Linux leg only. |
| 04 M-1 | (Major) Removing lint tolerance would fail CI at once; fix: record a baseline and block only on the syntax and undefined-name error class. |
| 04 M-2 | (Major) A MUST requirement hung on an unanswered owner question and blocked a phase; fix: split unconditional from gated work and give the gated part an explicit default. |
| 04 M-3 | (Major) Shortening the runner timeout to the hook budget would kill legitimate writes; fix: detach the runner and append its stderr to the log. |
| 04 M-4 | (Major) Warning on a fire-and-forget child's exit code needs a waiter; fix: route child stderr to the existing log handle instead. |
| 04 M-5 | (Major) A shared root-discovery helper would deepen an import cycle and change behaviour across sites with different marker semantics; defer it. |
| 04 M-6 | (Major) Timeout value unspecified, no compatibility statement, incomplete result-prefix list with an invented prefix; fix: reuse the existing 30 s default, list real prefixes, add compatibility guarantees. |
| 04 M-7 | (Major) Packager interface was not implementable: include lists were locals, output path hardwired, two required-member lists disagreed; fix: module constants, output option, one shared list. |
| 04 m-1 | (Minor) A SHOULD requirement used MUST in its body; wording fixed. |
| 04 m-2 | (Minor) A grep-based acceptance check was crude; the parse-and-compare test became primary. |
| 04 m-3 | (Minor) Acceptance commands assumed POSIX tools while a Windows leg was added; accepted, run through a POSIX shell or equivalent test assertions. |
| 04 m-4 | (Minor) Phase verification pointed at the wrong test file; accepted, new tests placed beside existing ones. |
| 04 m-5 | (Minor) A valid regeneration command was wrongly marked unverified; label removed. |
| 04 m-6 | (Minor, deferred) Rejected skill-script paths were returned as a string only and not logged, which hampers operability and audit; revisit if audits need it. |
| 04 m-7 | (Minor, accepted) A time-of-check to time-of-use window exists between path validation and execution; accepted because skills were repository-owned and local. |
| 04 Rev2 note | Later lint re-run: 73 findings in total; the error-class subset had a baseline of 2, both undefined-name hits. |

### A.5 File 05 (trend research on comparable frameworks)

| Citation | Summary |
|---|---|
| 05 | Research on six comparable multi-agent tools and best practices for orchestration, skill packaging and hook-based observability, with evidence tags. |
| 05 §1 | Comparables: C1 Claude Code subagents, skills and hooks; C2 GitHub Copilot custom agents with instruction files; C3 Microsoft Agent Framework; C4 LangGraph; C5 OpenAI Agents SDK; C6 CrewAI. AutoGen dropped as archived. |
| 05 §2 C1 | Claude Code: markdown subagents with frontmatter, nesting limit, description-based delegation, rich hook events with JSON on stdin, hooks fail-open unless set to block, per-agent tools and model precedence. [V] |
| 05 §2 C2 | Copilot custom agents: markdown agent files and layered instruction files (repository-wide, path-scoped, nearest-wins) [V for instructions]; agent-file specifics and auto-delegation [S]; persistence, hooks, testing and deployment [U]. |
| 05 §2 C3 | Microsoft Agent Framework: agents plus graph workflows, "write a function if you can", sessions and middleware [V]; 1.0 date and patterns [S]. |
| 05 §2 C4 | LangGraph: explicit graph with shared state, checkpointing for resume, tracing and human-in-the-loop interrupts [V]; backends [S]. |
| 05 §2 C5 | OpenAI Agents SDK: agents, handoffs, guardrails; sessions; built-in tracing; failures convertible to evaluations [V]; handoff guardrail scope [S]. |
| 05 §2 C6 | CrewAI: flows with narrow crews, persisted flow state, task guardrails, tracing [V]; no dedicated testing section. |
| 05 §3 | Condensed comparison matrix of the six comparables across orchestration, routing, skills, persistence, observability, quality gates and maturity. |
| 05 §4(a)1 [V] | Start simple; add agents or code only when they measurably help; prefer a plain function over an agent where possible. |
| 05 §4(a)2 [V] | Use named patterns: prompt chaining with gates, routing, parallelisation, a lead agent delegating to workers, evaluator-optimizer. |
| 05 §4(a)3 [V] | Prefer deterministic control flow for production steps and keep model agency inside bounded units. |
| 05 §4(a)4 [V] | Bound autonomy with stopping conditions, iteration, depth and turn caps, and human checkpoints. |
| 05 §4(a)5 [V] | Persist state explicitly in a typed minimal schema so runs can resume after failure or pause. |
| 05 §4(a)6 [V] | Per-agent least privilege through tool allow and deny lists, paired with hooks or permissions because shell access defeats a read-only tool list. |
| 05 §4(a)7 [V] | Keep an explicit model selection policy with defined precedence (per call, definition, environment, parent). |
| 05 §4(a)8 [S] | Handoff guardrail coverage is non-obvious (input guardrails may cover only the first agent); verify guardrail scope per hop. |
| 05 §4(b)1 [V] | Adopt the open agent-skills layout: one folder per skill with a markdown file whose required name and description fields have length and character limits, name matching the folder. |
| 05 §4(b)2 [V] | Progressive disclosure: small metadata at startup, body on activation, resources on demand; keep references one level deep. |
| 05 §4(b)3 [V] | Validate skill packaging mechanically; a reference validator exists for frontmatter and naming. |
| 05 §4(b)4 [V] | Keep routing descriptions short because they consume context; one host warns above 15,000 combined tokens. |
| 05 §4(b)5 [V] | Layer instruction files with clear precedence (repository-wide, path-scoped, nearest-wins) and avoid conflicting instructions. |
| 05 §4(b)6 [V] | Hosts silently ignore unknown frontmatter fields and skip malformed agent files, so CI-side validation is needed to catch typos. |
| 05 §4(b)7 [U] | Cross-tool parity is an emerging need, but no fetched source describes a manifest-versus-files parity check as standard practice; treat it as project-specific. |
| 05 §4(c)1 [V] | Hooks receive structured JSON on stdin (session, working directory, event, tool, transcript path); log from those fields rather than parsing prose. |
| 05 §4(c)2 [V] | Hooks are fail-open by default; only an explicit blocking exit enforces. Logging hooks should be non-blocking and self-reporting; policy hooks should fail closed. |
| 05 §4(c)3 [V] | Mind hook timeouts and budgets: session-end hooks share a very short budget, so end-of-session persistence must be fast. |
| 05 §4(c)4 [V] | Do not leak secrets into logs: hooks do not inherit telemetry variables or tokens; restrict environment interpolation; prefer argument-list launches over shell strings. |
| 05 §4(c)5 [V] | Structure traces as spans for generations, tool calls, handoffs and guardrails with a pluggable processor and explicit flush (partly [S]). |
| 05 §4(c)6 [U] | OpenTelemetry has generative-AI semantic conventions including agent spans, but their stability status was not verified. |
| 05 §4(c)7 [V] | Persist traces and checkpoints for replay so failures become repeatable evaluations. |
| 05 §5 | Caveats: several framework details rest on search summaries; testing and CI stories could not be verified for most comparables; star counts are snapshots. |

### A.6 File 06 (comparison, gap analysis and roadmap)

| Citation | Summary |
|---|---|
| 06 | Side-by-side comparison of the earlier implementation with the 05 comparables, gap analysis, adopt, adapt or ignore decisions, and a roadmap over the 03 phases. |
| 06 §1.1 | Comparison table: the earlier implementation is a policy pack plus runtime for a host agent, like C1 and C2; C3 to C6 are code frameworks, so the comparison is asymmetric. |
| 06 §1.3 | Reading notes: rows where comparables are unverified (testing, CI, deployment) support no conclusion; star counts say nothing about fit; enforcement-by-model-compliance was later verified in code. |
| 06 §2 | Gap analysis rows G-1 to G-13, each marked behind, ahead or different and tied to findings and requirements. |
| 06 G-1 | Behind: comparables enforce at a boundary the model cannot skip; the earlier single code-enforced boundary (trust check) was bypassable and failed open (F-01, F-27). |
| 06 G-2 | Behind: logging hooks used fire-and-forget children with discarded output, a long runner under a short hook budget, leaked temp transcripts, no locks, silent drops. |
| 06 G-3 | Behind: no mechanical validation of skill packaging; only a non-empty manifest check and no frontmatter validation. |
| 06 G-4 | Behind on deployment determinism: four disagreeing include lists and a tracked archive (relative to own goals, not external practice). |
| 06 G-5 | Behind: no resumable run state, unlike C3 to C6; outside the spec's scope. |
| 06 G-6 | Behind: bespoke curated logs instead of standard tracing; outside scope. |
| 06 G-7 | Behind: Windows-targeted hooks but Linux-only CI and advisory lint (internal gap). |
| 06 G-8 | Ahead, qualified: a broad, explicit, documented policy layer (precedence, model policy, evidence schema, acceptance gate), but parts had no implementation, so the claim covers documentation only. |
| 06 G-9 | Ahead, qualified: numeric contract scoring and cross-role peer review; no comparable reported shipping a numeric score. |
| 06 G-10 | Different: policy-as-markdown with a thin runtime versus code-defined orchestration; trades determinism for authoring simplicity, aligned with C1 and C2. |
| 06 G-11 | Different: cross-tool parity checking is project-specific, not a standard practice; its value depends on Q1. |
| 06 G-12 | Behind, minor: bounded autonomy existed in policy (cycle cap, retry budget); the residual gap was missing timeouts on three launch sites. |
| 06 G-13 | Behind, minor: no check of routing-description size against host limits; whether near any limit was never measured. |
| 06 §3 | Adopt, adapt and ignore decisions, applying the 03 non-goals and the smallest-change principle. |
| 06 §3 A-1 | Adopt: enforce containment and timeouts in code at the boundary, not in prose; hard enforcement belongs to the permission or guardrail layer. |
| 06 §3 A-2 | Adopt: logging hooks non-blocking and self-reporting; policy hooks fail-closed. |
| 06 §3 A-3 | Adopt: one canonical packager plus mechanical package validation. |
| 06 §3 A-4 | Adopt: layered instruction files with clear precedence; state which policy tree is canonical. |
| 06 §3 A-5 | Adopt: start simple; add no agents or code until it measurably helps. |
| 06 §3 AD-1 | Adapt: validate skill frontmatter mechanically in CI with a small check rather than a new dependency, only if the agent-skills layout is a confirmed target. |
| 06 §3 AD-2 | Adapt: turn failures into repeatable tests by giving every fixed finding a regression test, without eval tooling. |
| 06 §3 AD-3 | Adapt: typed minimal state schema, applied by pinning and testing existing record schemas rather than extending them. |
| 06 §3 AD-4 | Adapt: from tracing, take only the idea that child failures must be visible; no span model. |
| 06 §3 AD-5 | Adapt: per-agent least privilege by making the script allow-list reachable on every execution path rather than adding permission layers. |
| 06 §3 I-1 | Ignore: moving to a graph or state-machine orchestration engine; it is a rewrite and the gap is a style difference. |
| 06 §3 I-2 | Ignore: adopting OpenTelemetry generative-AI conventions; stability unverified and adds scope or dependencies. |
| 06 §3 I-3 | Ignore: durable checkpoint backends and resumable runs; no finding showed a need. |
| 06 §3 I-4 | Ignore: hosted deployment platforms; the product installs into a host agent environment. |
| 06 §3 I-5 | Ignore: copying search-summary-only details of other frameworks into designs until confirmed against primary pages. |
| 06 §3 I-6 | Ignore: a redaction engine; close the leaking paths (debug dumps, temp transcripts) instead. |
| 06 §3 I-7 | Ignore: a cross-platform hook rewrite now; depends on Q2. |
| 06 §3 I-8 | Ignore: a shared repository-root helper; it would deepen an import cycle. |
| 06 §4 | Roadmap grouping the 03 phases into Now, Next and Later without adding requirements; priorities from 02. |
| 06 Now | Phases 0 (hygiene) and 1 (trust boundary): the three P0 findings plus JSON-only stdout and trust-mode fixes. |
| 06 Next | P1 work: phase 2 (agent-file lookup), phase 9 first part (score parser, tier floor, bounded discovery), phases 3, 4a, 5 and 6. |
| 06 Later | P2, gated or optional work: phases 4b, 7, 8, phase 9 rest, phase 10, and adaptive scoring (documentation only). |
| 06 §5 | Confidence and limits: asymmetric subject, evidence strength differs per cell, testing and deployment cannot be compared, "ahead" claims are weak, tests never executed. |

### A.7 File 07 (revision notes)

| Citation | Summary |
|---|---|
| 07 | Revision notes: findings re-checked against source using read-only commands; tests and the frozen executable were never run; runtime-behaviour claims come from code reading; machine-local evidence applies to that machine only. |
| 07 Method | Every earlier finding was re-checked past its cited lines; only read-only commands were used; nothing was written into the repository; no external services were queried. |
| 07 Evidence limits | Unverified by execution: score crash path, mixed stdout, skill-usage inflation, unbounded hub paging, CLI without timeout, real concurrent writers, dispatch status, dropped records. Machine-local: temp transcripts, installed copy, on-disk file-name case. |
| 07 Open questions | Owner questions Q1 to Q12 restated with what each blocks (see 03 Q1 to Q12). |

---

## Appendix B. Client capability register

Collected on 2026-12-29 by a research subagent from vendor pages read through a summarising fetcher; not independently re-checked. Tags as in 05: [V] on a vendor page, [S] search summary, [U] not found. Verify each claim again when its adapter is built.

| Capability | Claude Code | Codex | Antigravity | Copilot |
|---|---|---|---|---|
| Instruction files [V] | CLAUDE.md and rules; AGENTS.md only if no CLAUDE.md | AGENTS.md, closer wins, 32 KiB cap | AGENTS.md, GEMINI.md, rules; all apply | copilot-instructions, instructions folder, AGENTS.md (CLI) |
| Agent definition [V] | Markdown, project over user | TOML | Markdown | Markdown; user over project (CLI) |
| Nested subagents | 3 levels [V] | 1 [S], current [U] | 10 [V] | limited; documented default inconsistent [V] |
| Skill folders [V] | .claude/skills (.agents/skills not listed) | .agents/skills; descriptions hidden by default | .agents/skills and others | .github, .agents, .claude skills; first found wins |
| Deny a subagent call before it runs | Yes [V] | Yes [V] | Likely (inference) | Yes [V] |
| Per-agent model [V] | Yes | Yes | Two tiers or inherit | Yes |
| Per-agent tool limit [V] | Allow-list | Coarse | Allow-list | List |
| Readable chat history file | Yes, one JSON Lines file per session under the user's .claude/projects folder (seen on one Windows machine, 2026-12-29) | [U] | [U] | [U] |

Other notes: Copilot custom subagents get repository instructions only if the definition asks for it [V, CLI]; several clients also read other clients' agent or skill folders [V]; the VS Code Local agent harness is deprecated, removal February 2027 [V].

Sources: [Claude Code sub-agents](https://code.claude.com/docs/en/sub-agents), [skills](https://code.claude.com/docs/en/skills), [memory](https://code.claude.com/docs/en/memory); [Codex AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md), [subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents), [skills](https://learn.chatgpt.com/docs/build-skills); [Antigravity subagents](https://antigravity.google/docs/subagents/), [skills](https://antigravity.google/docs/skills/), Copilot [CLI reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference); [Agent Skills specification](https://agentskills.io/specification).

---

## Appendix C. Reconciliation with docs/rules

The folder rules/ (14 policy files) was compared with this draft on 2026-12-29. The owner stated on 2026-12-29 that rules/ is the current policy. The requirements stay the baseline for the new product, whose policy skills are seeded from rules/. RC-2 is decided (rubric adopted) and OQ-12 (mandatory review). Where another conflict existed, this draft keeps the value confirmed on 2026-12-24, and the rule files were updated to match on 2026-12-29 at the owner's request. The table records what the rules said before that update.

### C.1 Conflicts

| ID | Topic | Rules said | This draft says | Outcome |
|---|---|---|---|---|
| RC-1 | Policy precedence (Policy.Precedence) | User instructions above safety constraints; overriding safety or quality gates needs explicit confirmation | Security and Legal highest (FR-SKL-02) | **Rules updated** |
| RC-2 | Scoring and acceptance (Quality.Policy) | Each artifact scored 0, 1 or 2; pass at 80% with no 0; revise 60 to 79%; block below 60%; three hard-fail conditions | v1.0: one 0 to 100 score with bands 50 and 70 from an unspecified scorer | **Decided 2026-12-29:** rubric and its thresholds adopted (FR-CTR-03, FR-CTR-04) |
| RC-3 | P0 model floor (Model.Policy) | Fallback to balanced allowed | frontier or blocked (FR-MDL-02, FR-MDL-03) | **Rules updated**; P0 can no longer be overridden |
| RC-4 | P2 floor (Model.Policy) | balanced to economy | balanced | **Rules updated** |
| RC-5 | Missing criticality (Model.Policy) | Default to P2 | No default (FR-INT-03) | **Rules updated**: default removed; elevation to P0 or P1 on risk kept |
| RC-6 | Adaptive scoring (Model.Policy) | adaptive-score-based is the default mode | Not implemented (PNG-6, A-Q12) | **Rules updated**: labelled as guidance |
| RC-7 | Logging for direct cycles (Logging.Policy) | No behaviour or skill-usage records | Exactly one checkpoint per cycle (FR-PER-01) | **Rules updated**: one checkpoint for direct cycles |
| RC-8 | Trust check (Trust.Boundary) | An unrecognised trust mode still runs the script; repository root found from the script's own path; permissive rollout first | Fail closed; roots never from the script (FR-SEC-07, FR-SEC-08) | **Rules updated**: fail closed, no permissive rollout |
| RC-9 | Script locations (Trust.Boundary) | skills, scripts and test-scripts folders | Only inside the script's own skill folder (FR-SEC-01) | **Rules updated**: only `skills/`; scripts/ and test-scripts/ dropped (owner, 2026-12-31) |
| RC-10 | Dispatch classes (Routing.Policy, Workflow.Policy) | Three classes | Four, including concurrent (FR-DSP-02) | **Rules updated** |

### C.2 In the rules, with no requirement in this draft

| ID | Rule | Source file | Recommendation |
|---|---|---|---|
| RG-1 | Runtime limits: dispatch depth 3, 1 retry, 2 parallel agents, 10 active agents, context growth 20000 characters, 2 s cooldown | Runtime.Budget | **Added:** FR-DSP-14, FR-DSP-15. Depth, context, cooldown and total-agent limits depend on the client and stay guidance |
| RG-2 | User model controls (strict or adaptive mode, temporary or persistent tier override, never economy for P0) with persisted state | Model.Policy | **Override decided 2026-12-29:** one cycle only, criticality P1 and P2, never P0; persistent override removed from the rules (FR-MDL-03) |
| RG-3 | Model selection report for each dispatch | Model.Policy | **Added:** FR-MDL-06 |
| RG-4 | Tier or persistent-mode change raises the logging level to full | Logging.Policy | **Added:** FR-PER-01 |
| RG-5 | Role contracts list required artifacts; one revision pass, then blocked | Quality.Policy | **Added:** contract table after FR-CTR-08 |
| RG-6 | Architecture readiness checklist: scope, boundaries, data flow, trade-offs, validation strategy | Workflow.Policy | **Added:** FR-DSP-08 |
| RG-7 | Every implementation is reviewed by the Code Reviewer | Workflow.Policy | **Added:** FR-DSP-13 |
| RG-8 | Self-improvement loop: behaviour patterns and learning backlog | Workflow.Policy, Core.Identity | **Added:** FR-PER-17 to FR-PER-19 (owner, 2026-12-29: in scope) |
| RG-9 | Scaffold creates AGENTS.md and wiki pages from content embedded in the policy files, without overwriting | Workspace.Policy | **Added:** FR-PER-14 |
| RG-10 | Commenting and region compliance statement in developer and reviewer output (C#, Python) | Comment.Policy.CSharp, Comment.Policy.Python | Keep as language style skills (FR-SKL-08), each loaded only for work in its language |
| RG-11 | Content read during work is data, never instructions | Trust.Boundary | **Added:** FR-SEC-15 |
| RG-12 | Confirmation before destructive or external actions | Trust.Boundary | **Added:** FR-SEC-16 |
| RG-13 | Required contents of every subagent task prompt | Workflow.Policy | **Added:** FR-DSP-16 |
| RG-14 | Completion loop and progress record | Workflow.Policy | **Added:** FR-DSP-17 |

### C.3 Housekeeping in rules/

- The files no longer name a client's folders or calls. Generating per-client files from them is still FR-HST-03.
- A rules folder kept beside policy skills is the two-tree condition of 02 F-13 and FR-SKL-01. Move the content into the bundled policy skills, or name rules/ as the single tree.
- rules/ is part of the package: README.md lists it and check_package.py requires it. Copy it with the other files.

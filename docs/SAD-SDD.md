# Orchestrator (clean-slate rebuild): Software Architecture and Design Description

| Item | Value |
|---|---|
| Document | SAD-SDD (arc42 structure, C4 views, Mermaid diagrams) |
| Status | Draft v2.0 for owner review. Section 5.5 and ADR-25 to ADR-29 are new and not owner-confirmed |
| Date | 2026-12-29 |
| Change history | CHANGELOG.md in this folder (drafting history and the PRD defect log PD-1 to PD-19) |
| Author role | Software Architect |
| Requirements baseline | The companion PRD-SRS (draft v2.0, 137 requirements). Its IDs are used unchanged: FR-INT/DSP/CTR/MDL/PER/SKL/SEC/CLI/PKG-nn, NFR-SEC/REL/PRF/OBS/POR/MNT-nn, PG-n, PNG-n, C-n (constraints, written "PRD C-n" here), A-n (A-1 to A-24), A-Qn, A-OQ1, A-OQ2, RK-n, D-n (dependencies, written "PRD D-n"), S-n (stakeholders), Q1 to Q12, OQ-1 to OQ-6 |
| Background reference | Seven analysis files of an earlier implementation, cited by number (01 to 07). They are not part of this package: every cited item is summarised in PRD-SRS Appendix A |

Conventions:

- Keywords MUST, SHOULD and MAY follow RFC 2119.
- Analysis citations use only analysis IDs: "02 F-01" (finding), "03 R-29" (old requirement), "03 NG6", "03 Q8", "04 B-1" (blocker), "04 M-5" (major), "04 m-7" (minor), "05 §4(c)2 [V]", "06 G-10" (gap row), "06 §3 AD-5" (adapt row), "06 §3 I-1" (ignore row), "06 §3 A-1" (adopt row), "07". Evidence tags from 05 are kept: [V] verified, [S] search summary only, [U] unverified. [S] and [U] items are never stated as fact.
- Prefixes introduced here: C-nn component; ADR-nn decision; CG-nn CI gate; AST-nn asset; TB-n trust boundary; T-S/T-T/T-R/T-I/T-D/T-E-nn STRIDE threat; AD-nn avoided debt; DR-nn design risk; D-A-n design assumption; DQ-n design question; R-CHK-n release checklist item (section 9.7). PD-n (PRD defect found during drafting) appears only in CHANGELOG.md. "PRD C-n" always means a PRD constraint, never a component. AD-nn here always means an avoided-debt row of section 11.3; the analysis's "adapt" items are always cited with their file number ("06 §3 AD-5") and are distinct.
- "Assumption" marks content that is new (not in the analysis or the PRD). Design assumptions are registered in section 12.3 as D-A-1 to D-A-25. The PRD's register (A-1 to A-24, A-Qn) is referenced, not extended.
- The analysis describes an earlier implementation. Its findings (F-01 to F-44) are lessons. No identifier from the earlier workspace (paths, file names, function names, configuration keys, environment variables, field names) appears here; the analysis files, which do contain such identifiers, are not part of this package. Component and field names are new to this design.

---

## 0. Getting started

This section is the entry point for a team starting from the documents in this folder alone: this document and PRD-SRS.md. README.md describes the package and how to copy it; CHANGELOG.md is history only and is not needed to build.

| Step | What to do | Where it is defined |
|---|---|---|
| 1. Read | PRD-SRS sections 1, 4, 5 and 8, then this document's sections 4, 5.3 and 9.5. Analysis citations ("02 F-01") are provenance; look them up in PRD Appendix A only when the reason for a requirement matters | PRD-SRS; this document |
| 2. Language | The runtime is Python (D-A-2). The minimum version is Python 3.12 (owner decision, 2026-12-24): the R0 CI gates of step 4 test on it from the start, and the package definition (C-26) records it when FR-PKG-02 lands in R2 | D-A-2; PRD D-2 |
| 3. Build R0 first | R0 is the secure foundation and hermetic harness: FR-SEC-01, FR-SEC-02, FR-SEC-03, FR-SEC-05 to FR-SEC-08, FR-PKG-01, FR-CLI-01, NFR-SEC-01 (trust-check stage), NFR-PRF-03, NFR-MNT-03, NFR-MNT-05. The P0 requirements are all in R0 | PRD §8 |
| 4. First CI gates | Turn on with R0: CG-01 error-class lint, CG-02 tests, CG-03 hermeticity, CG-04 P0 regression set, CG-08 no tracked build artifacts, CG-12 launch scan. CG-01, CG-02 and CG-12 are enabled early as foundation gates, ahead of the releases of their source requirements (NFR-MNT-04 in R2; NFR-POR-01 in R3; FR-SEC-04 and NFR-REL-04 in R1). Add the others as their requirements land (section 9.5 names the requirement of each gate) | Section 9.5 |
| 5. Owner decisions before R1 | None outstanding. The owner answered OQ-1 (A-OQ1), OQ-2 (A-OQ2), OQ-5 (host invokes; A-17, D-A-1), Q4 (A-Q4, metadata-only skill index) and Q12 (A-Q12, no adaptive scoring) on 2026-12-24. OQ-3, OQ-4 and OQ-6 were answered the same day by confirming PRD A-1, A-4 and A-11. Only Q6 (informational) and the design questions DQ-1, DQ-3 and DQ-5 remain; none blocks R0 or R1 (DQ-5 is designed with the restrictive default) | PRD §9.1; section 12 |
| 6. Release | Each release passes every applicable CI gate and the manual release checklist | Section 9.7 |

---

## 1. Introduction and Goals

### 1.1 Requirements overview

The Orchestrator is a coordinator agent for AI coding clients (Claude Code, Codex, Antigravity, GitHub Copilot and others with a client adapter). It does not implement task work itself. It normalizes the prompt, classifies exactly one dispatch path, dispatches to subagents from a role registry (built-in: Software Architect, Senior Developer, Code Reviewer, Project Manager), matches discovered skills to them, validates and scores their output against contracts, resolves the model for each subagent and persists curated logs and telemetry (PRD §1.2; 01 §1). The requirement set is PRD §5 (106 functional) and PRD §6 (28 non-functional), 134 in total.

The architectural premise, taken from the analysis, is that the earlier system documented guarantees that only the model was asked to follow, and that most defects sat in the gap between documentation and enforcement (06 G-1, 06 §3 A-1; 05 §4(a)6 [V]; PRD §1.5). This design therefore separates a markdown policy layer the host model follows from a small runtime that enforces every hard guarantee at a boundary the model cannot skip (ADR-01).

### 1.2 Quality goals (ranked)

The ranking follows the priority of the lessons in 02 (P0 first) and the PRD product goals. It is an architect judgement, not an analysis fact (Assumption D-A-1, second sentence).

| Rank | Quality goal | Product goals | Driving lessons | Primary approach (section 4) |
|---|---|---|---|---|
| 1 | Security and privacy: no script runs outside the trust boundary; no prompt content persists outside the curated log store | PG-1, PG-9 | 02 F-01, F-02, F-20, F-27, F-31 (F-01 and F-02 are P0) | One Trust Gate (ADR-03); no debug dumps by default (ADR-22) |
| 2 | Reliability: no silent failure; every child bounded | PG-4 | 02 F-10, F-11, F-15, F-21, F-32, F-40 | Detached runner with visible failures (ADR-05); bounded launcher; atomic writes (ADR-19) |
| 3 | Correctness of data contracts and policy values | PG-5, PG-7 | 02 F-12, F-23, F-24, F-25, F-26, F-28, F-38, F-39 | Shared Policy Values; canonical score parser (ADR-09); JSON-only CLI (ADR-04); tier floor (ADR-08) |
| 4 | Deterministic packaging and portability | PG-2, PG-3 | 02 F-03 (P0), F-04 to F-07, F-18 | One packager and package definition (ADR-06); case-insensitive lookup; Windows and Linux CI legs |
| 5 | Maintainability and verifiability | PG-6, PG-8 | 02 F-13, F-15, F-16, F-17, F-22, F-36, F-41 | Acyclic module layers (ADR-10); hermetic tests (ADR-12); drift and documentation checks |

### 1.3 Stakeholders

Stakeholders and personas are defined in PRD §2 (S-1 to S-8) and are not repeated. Architecture-relevant expectations:

| Stakeholder (PRD §2) | Expectation of this document |
|---|---|
| S-1 Owner | Every open-question dependency is visible as a gated ADR with a default (section 10, 12) |
| S-2 Developer in chat | One validated result per cycle; no leaked prompt files (sections 6, 8) |
| S-3 to S-5 Subagents | A stable handoff contract and score gate (section 6.5, 7) |
| S-6 Host platform | Agent files that follow host conventions; hooks that return within budget (sections 6.3, 9) |
| S-7 CI service | Defined gates per platform leg (section 9.5) |
| S-8 Auditor | Trust boundaries, STRIDE table and denial records (section 8) |

---

## 2. Constraints

### 2.1 Technical and platform constraints

| ID | Constraint | Source | Design consequence |
|---|---|---|---|
| PRD C-1 | Host platforms are AI coding clients with an adapter | PRD §7.1; 01 §1 | Client knowledge is confined to C-33 (ADR-25) |
| PRD C-2 | Hooks are Windows-only (shell wrapper and an interpreter at a configured trusted location) | PRD §7.1; 02 F-10 | ADR-13; C-18 and the hook-configuration step of C-28 are Windows-specific; the rest of C-28 runs on every OS leg. The interpreter is resolved from a configured trusted location, not the path (FR-SEC-11) |
| PRD C-3 | Hook budgets 10 s (after-tool) and 5 s (before-tool); host enforcement UNVERIFIED | PRD §7.1; 02 F-10 | Hook Entry never waits on persistence (ADR-05) |
| PRD C-4 | Helper-script timeout 30 s | PRD §7.1; 03 R-03 | Single default in Shared Policy Values, applied by the launcher (C-14) |
| PRD C-5 | At most 3 orchestration cycles per task | PRD §7.1; 01 §3.2 | Budget check in the Dispatch Engine (C-06) |
| PRD C-6 | Only enabled registry roles are callable | PRD §7.1; 01 §2 | Targets come from the C-34 registry snapshot |
| PRD C-7 | Policy is markdown with a thin runtime; hard guarantees live in the runtime | PRD §7.1; 06 G-10, 06 G-1 | ADR-01 |
| PRD C-8 | Score bands 60 and 80, no artifact at 0 for a pass; weekly duplicate ratio target below 5% | PRD §7.1; rules/Quality.Policy | Defined once in C-10; ratio computed by C-16 |
| PRD C-9 | Evidence comes from one implementation; tests never executed | PRD §7.1; 07 | Every lesson becomes a regression test (section 9.6); runtime claims stay hypotheses |
| PL-1 | Generated agent and instruction files follow each client's conventions | PRD Appendix B | Per-client load check (NFR-POR-05); no design depends on [S] or [U] details |
| PL-2 | Policy skills follow the Agent Skills layout (owner confirmed, PRD OQ-4) | 05 §4(b)1 [V]; PRD A-4 | Frontmatter gate CG-10 is enabled |

### 2.2 Organizational constraints

| ID | Constraint | Source |
|---|---|---|
| OC-1 | Single owner and maintainer answers open questions and accepts releases | 06 §1.1 (maturity row); PRD S-1 |
| OC-2 | No unjustified dependencies; roles are data, not code | PRD PNG-2; FR-ROL-05 |
| OC-3 | Policy values are inherited unless the owner decides otherwise (four classes, 3 cycles, bands 60 and 80, tier floors) | PRD PNG-3; 03 NG3 |
| OC-4 | Not a port of the earlier implementation; no graph engine, no standard-tracing adoption, no durable run state, no hosted deployment | PRD PNG-1, PNG-8 to PNG-11; 06 §3 I-1 to I-4 |
| OC-5 | No redaction engine; exposure closed by removing paths | PRD PNG-5; 03 NG5 |
| OC-6 | No adaptive model scoring implementation | PRD PNG-6; 03 NG6 |
| OC-7 | Release grouping R0 to R5 is the owner's to approve | PRD §8; PRD A-16 |

### 2.3 Conventions

- Runtime language: Python, consistent with the interpreter dependency (PRD D-2) and the conditional Python distribution (FR-PKG-09). This is Assumption D-A-2.
- Diagrams use Mermaid flowchart, sequenceDiagram, erDiagram and stateDiagram-v2 only. C4 levels are drawn as flowcharts.

---

## 3. Context and Scope

### 3.1 Business context (C4 level 1)

```mermaid
flowchart LR
    dev["Developer in chat"]
    owner["Owner and maintainer"]
    host["AI coding client<br/>Claude Code, Codex, Antigravity, Copilot"]
    orch["Orchestrator<br/>policy layer plus enforced runtime"]
    subs["Subagents<br/>enabled roles of the registry"]
    models["Model sources<br/>host picker state, local session telemetry,<br/>Copilot command-line tool, optional provider SDKs"]
    fs[("File system<br/>workspace, per-user data area, temp location")]
    ci["CI service<br/>Windows and Linux runners"]
    dev -->|"prompt"| host
    host -->|"loads agent and policy, raises hook events"| orch
    orch -->|"asks host to invoke"| host
    host -->|"invokes"| subs
    subs -->|"handoffs"| host
    orch -->|"bounded local reads, explicit refresh"| models
    orch -->|"curated logs, telemetry, catalog, diagnostics"| fs
    ci -->|"build, test, package, validate"| orch
    owner -->|"answers open questions, accepts releases"| orch
```

| External actor | Interface | Direction | Source |
|---|---|---|---|
| Developer in chat | Prompt in host chat; receives the validated result | In and out | PRD S-2 |
| Host agent platform | Loads agent and instruction files; performs subagent invocation; raises hook events (before-tool, after-tool, session) | Both | PRD §1.4; 01 §1. Hook payload format is [U] (05 §2 C2) |
| Subagents | Receive normalized tasks; return handoffs (status, artifacts, uncertainties, follow-up) | Via host | PRD §1.4; 01 §3.5 |
| Model sources | Read-only; local and bounded on the dispatch path; all providers only in explicit refresh | Out | FR-MDL-04, FR-MDL-05; 02 F-30 |
| File system | Curated log store (per workspace), per-user data area, temp location | Out | PRD §1.4; Assumption D-A-7 for the per-user area |
| CI service | Runs gates on Windows and Linux legs | In | PRD S-7; 02 F-18 |

### 3.2 Technical context and the invocation assumption

The analysis does not say how subagents are invoked mechanically. This design assumes the host platform performs every subagent invocation at the agent's request, and the runtime cannot invoke host subagents itself (Assumption D-A-1). The runtime is therefore the cycle authority: it plans and validates each dispatch, scores results, decides the next action and records the cycle; the agent carries out the calls. Whether a host mechanism exists that would let the runtime invoke or gate subagent calls directly is design question DQ-1 and DQ-3 (section 12.4). ADR-18 records how dispatch guarantees are enforced under this assumption.

### 3.3 Scope

In and out of scope follow PRD §1.3. Log search, synthesis and lint programs are out (PRD A-14), except an optional local search over the knowledge base (FR-PER-19); knowledge synthesis is coordinator-agent behaviour (C-38, FR-PER-18). The design adds no capability beyond PRD §5 and §6.

---

## 4. Solution Strategy

### 4.1 Key principles

| # | Principle | Source |
|---|---|---|
| P-1 | Every hard guarantee (trust check, timeouts, score gate, tier floor, budget, declared targets) is enforced in runtime code at a boundary. Policy text is guidance and states which rules are enforced | 06 G-1, 06 §3 A-1, 06 G-10; 05 §4(a)6 [V]; PRD RK-7 |
| P-2 | One definition per value: classes, bands, thresholds, escalation list, allowed directories, tier floors, type-to-interpreter table, timeouts | 02 F-12, F-23, F-38, F-27; PRD PG-5 |
| P-3 | Fail closed at enforcement points; logging is non-blocking and self-reporting | 05 §4(c)2 [V]; NFR-SEC-01, NFR-REL-01 |
| P-4 | Nothing is silent: every swallowed error emits exactly one warning to the diagnostics channel; standard output carries only the result document | 02 F-11, F-15, F-25, F-40 |
| P-5 | Remove exposure paths rather than redact | 03 NG5; 02 F-20; PRD PNG-5 |
| P-6 | Start simple: no graph engine, no plug-in framework, no adaptive scoring | 05 §4(a)1 [V]; 06 §3 A-5, I-1; PRD PNG-1, PNG-6, PNG-8 |
| P-7 | Generated things are generated explicitly and checked for freshness; build outputs are never tracked | 02 F-03, F-14 |
| P-8 | Components find each other from their own install location, never from the working directory | 02 F-09, F-19, F-44; NFR-POR-02 |

### 4.2 Quality goal to approach

| Quality goal (rank) | Approach | Components | ADRs |
|---|---|---|---|
| 1 Security and privacy | One Trust Gate on every script path with containment, normalized trust level, allowed roots, per-type interpreter and timeout; hook interpreter and runner resolved from a configured trusted location; no prompt-bearing debug output by default; transcript snapshots deleted after read; store excluded from version control; loopback-only optional endpoint; read-only CI token | C-13, C-14, C-18, C-19, C-21, C-23, C-25, C-28, C-29 | ADR-03, ADR-22, ADR-05, ADR-23 |
| 2 Reliability | Hook returns within 10 s (5 s for before-tool events) and starts a detached runner whose output goes to the diagnostics log; atomic replace for read-modify-write stores; one lock facility; every launch bounded | C-14, C-15, C-17, C-18, C-19, C-23 | ADR-05, ADR-19 |
| 3 Correctness | Shared Policy Values consumed by runtime and tested against policy text; canonical score parser; JSON-only CLI; tier floor and blocked decisions; derived aggregate status; cross-invocation task state (tickets, budget, clarification, review) in one ledger | C-04, C-05, C-06, C-08, C-09, C-10, C-11, C-32 | ADR-04, ADR-08, ADR-09, ADR-15, ADR-24 |
| 4 Packaging and portability | One package definition and packager; per-component exclusion; case-insensitive agent lookup; non-zero exit on any missing member; Windows and Linux legs | C-26, C-27, C-28, C-29 | ADR-06, ADR-13, ADR-14, ADR-17, ADR-21 |
| 5 Maintainability | Layered modules with acyclic dependencies and no higher-layer dependencies; one root locator; hermetic harness; drift, link and documentation checks | C-22, C-30, C-31 | ADR-10, ADR-12, ADR-07 |

### 4.3 Policy-as-markdown versus code-enforced split

The earlier system documented rules that no code enforced (02 F-28, F-29, F-38, F-41); the comparison classifies policy-as-markdown with a thin runtime as a style difference, not a defect (06 G-10). The split below is the design's answer. Each policy rule carries one of the two labels in policy text (FR-MDL-07). Whether adaptive model-selection prose is meant for the model or the runtime was answered by the owner (Q12, PRD A-Q12): such prose, if any is kept, is labelled model guidance and nothing implements it (03 NG6; PRD A-Q12).

| Rule | Code-enforced (component) | Model guidance (policy skill) | Source |
|---|---|---|---|
| Helper-script containment, trust level, allowed roots, interpreter, timeout | Yes (C-13, C-14) | Explains when to request a script | FR-SEC-01 to FR-SEC-03, FR-SEC-07, FR-SEC-08; 02 F-01, F-27 |
| Dispatch class set, precedence, required record fields, declared targets | Yes, validation of the proposed decision (C-06, C-10) | Choosing the class for a task (judgement) | FR-DSP-02 to FR-DSP-04; 02 F-17, F-23 |
| 3-cycle budget | Yes (C-06, C-10) | None | FR-DSP-05; 01 §3.2 |
| Escalation criteria list and escalation count | Criteria list shared by policy text and runtime (C-10); count recorded per cycle (C-06, PRD A-9). Refusing a second escalation and counting an escalation inside the budget are Assumptions (PRD A-18), not analysis-backed: 03 R-37 and 02 F-38 leave the one-per-task cap to the coordinator and add no counter | Writing the escalation task; honouring the cap | FR-DSP-05, FR-DSP-06; 02 F-38; 03 R-37 |
| Dispatch ticket issued at plan, required at completion | Yes: single-use tickets recorded in the task ledger and checked at completion (C-06, C-32) | Presenting the ticket | FR-DSP-12; PRD A-17, OQ-5 |
| Peer review for criticality P0 and P1; no self-review | Yes: review and reconcile tickets in the task ledger; the architecture result is not accepted until both complete; a review under the author's own ticket is rejected (C-06, C-32; D-A-17) | Conducting the review | FR-DSP-07 |
| Architecture hard stop for complex features | Enforced by C-06 on work flagged as a complex feature. The flag is set at intake by the model against the PRD definition A-OQ1 (owner answer to OQ-1) and recorded with its reason | Classifying a task as a complex feature | FR-DSP-08; PRD OQ-1 |
| Concurrent ranking and aggregate status | Yes (C-06) | Deciding that items share no state | FR-DSP-09, FR-DSP-10; 02 F-37 |
| Prompt normalization and clarifying questions | Yes for what the runtime sees: no ticket without a normalized task; recorded questions capped at 3 per task; no ticket while a recorded question is unanswered (C-05, C-32) | Judging ambiguity; content of the normalized prompt and the questions; recording every question it asks | FR-INT-01, FR-INT-02 |
| Subagent tool allow-lists | Presence checked in CI (C-31, CG-21); never relied on for enforcement; C-13 decides without reading the requesting role | Which tools each role uses | FR-SEC-10 |
| Handoff format, score parsing, bands, fail-closed scorer | Yes (C-08, C-09, C-10): missing artifacts score 0, arithmetic and thresholds. The grade 1 or 2 is judgement (PRD A-35) | Self-validation and auto-repair by each subagent before returning | FR-CTR-01 to FR-CTR-06, FR-CTR-08; 02 F-24, F-39 |
| Acceptance gate (4 conditions, 01 §3.6) | Enforced by C-08 using the PRD list A-OQ2 (owner answer to OQ-2): C-08 checks the evidence records, the blocker-risk marker and artifact resolution; the role checklist stays self-validation (C-08 row, section 5.3) | Applying the gate wording in the quality policy | FR-CTR-07; PRD OQ-2 |
| Model precedence and tier floor | Yes (C-11) | None | FR-MDL-01 to FR-MDL-03; 02 F-28 |
| Adaptive or telemetry-weighted model selection | No (PNG-6) | Only if kept, and labelled guidance (Q12 answered, PRD A-Q12) | FR-MDL-07; 02 F-29 |
| Skill routing (narrowest first, recent success tie-break) | Recording only (C-07) | Choosing the skill | FR-DSP-11 |
| Logging level per class, one checkpoint per cycle, placeholder check | Yes (C-15) | None | FR-PER-01, FR-PER-04 |
| Policy precedence (Security and Legal over Workspace over Rule-specific over Skill-level) | Partially: security rules that matter are enforced by C-13 regardless of text | Resolving conflicts between policy texts | FR-SKL-02 |
| Code-comment and markdown style policies | No | Yes, code-comment and markdown conventions only (PRD A-11; OQ-6 answered) | FR-SKL-08 |

### 4.4 Technology decisions in brief

- Runtime: one interpreter-based command-line program (D-A-2, ADR-14). No frozen executable is supported (Q9 answered, PRD A-Q9); FR-PKG-08 keeps it behind a Windows smoke gate if that answer is reversed.
- Persistence: plain files in the workspace (curated log store) and in a per-user data area (D-A-6, D-A-7). No database is required by this design; FR-PER-06 is storage-neutral (it requires releasing every storage handle).
- Dependencies: one cross-platform file-lock facility and one data-validation library at runtime (PRD D-3, D-4); everything else in development dependencies (NFR-MNT-08).

---

## 5. Building Block View

### 5.1 Level 2: containers

```mermaid
flowchart TB
    subgraph host["AI coding client - files generated per client"]
        entry["C-01 Agent Entry Definition"]
        policy["C-02 Canonical Policy Tree"]
        roles["C-03 Subagent Role Definitions"]
    end
    subgraph rt["Enforced runtime - local process per call"]
        gw["C-04 Command Gateway"]
        coord["Coordination services<br/>C-05 to C-09, C-11, C-12, C-24, C-25 optional"]
        guard["C-13 Trust Gate<br/>C-14 Bounded Process Launcher"]
        pers["Persistence services<br/>C-15 to C-17, C-20, C-21, C-32"]
        found["Foundation<br/>C-10, C-22, C-23"]
        inst["C-28 Installer<br/>install operation, run from the unpacked archive"]
    end
    subgraph hk["Hook channel - Windows only"]
        hook["C-18 Hook Entry"]
        runner["C-19 Detached Log Runner"]
    end
    store[("Curated log store<br/>per workspace, version-control ignored<br/>checkpoints, transcripts, task ledger")]
    udata[("Per-user data area<br/>model catalog, diagnostics files")]
    subgraph bld["Build and CI"]
        pkg["C-26 Canonical Packager<br/>C-27 Package Validator"]
        cip["C-29 CI Quality Pipeline<br/>C-30 Test Harness, C-31 Consistency Checks"]
    end
    entry -->|"defers to"| policy
    entry -->|"argument list, one JSON document back"| gw
    gw --> coord
    coord --> guard
    gw --> pers
    pers --> store
    coord --> udata
    hook -->|"starts detached"| runner
    runner --> pers
    found -.->|"used by all runtime containers"| gw
    pkg -->|"archive with runtime, hook, policy and package manifest"| rt
    gw -->|"install operation"| inst
    inst -->|"writes hook configuration, Windows only"| hk
    cip --> pkg
```

C-28 ships inside the archive as part of the runtime and is reached only through the install operation of C-04, so the archive needs no second program and FR-CLI-05 gets its entry point. It installs exactly the members named in the package manifest that C-26 writes into the archive from the one package definition (ADR-06); it keeps no list of its own. C-26 and C-27 stay build tooling outside the runtime import graph (ADR-02).

### 5.2 Level 3: runtime components and dependency layers

Dependencies are acyclic and never point to a higher layer (ADR-02). Same-layer edges exist (for example C-06 to C-11) and are covered by the acyclicity check (CG-11). Persistence never imports coordination, which removes the runtime-to-logging cycle seen before (04 M-5; 02 F-15).

```mermaid
flowchart TB
    subgraph L3["Layer 3 - entry points"]
        gw["C-04 Command Gateway"]
        hook["C-18 Hook Entry"]
        runner["C-19 Detached Log Runner"]
        tep["C-25 Local Telemetry Endpoint"]
    end
    subgraph L2["Layer 2 - coordination"]
        intake["C-05 Intake Normalizer"]
        disp["C-06 Dispatch Engine"]
        router["C-07 Skill Router and Usage Recorder"]
        cgate["C-08 Contract Gate"]
        mres["C-11 Model Resolver"]
    end
    subgraph L1["Layer 1 - domain services"]
        score["C-09 Score Engine"]
        cat["C-12 Model Catalog Service"]
        trust["C-13 Trust Gate"]
        logw["C-15 Curated Log Writer"]
        tel["C-16 Telemetry Recorder"]
        sug["C-17 Suggestion Store and Evaluator"]
        prune["C-20 Retention Pruner"]
        init["C-21 Workspace Initializer"]
        idx["C-24 Skill Index Generator"]
        inst["C-28 Installer"]
        ledger["C-32 Task Ledger"]
    end
    subgraph L0["Layer 0 - foundation"]
        vals["C-10 Shared Policy Values"]
        roots["C-22 Root Locator"]
        diag["C-23 Diagnostics Channel"]
        launch["C-14 Bounded Process Launcher"]
    end
    gw --> intake
    gw --> disp
    gw --> cgate
    gw --> logw
    disp --> mres
    disp --> router
    mres --> cat
    cgate --> score
    disp --> trust
    hook --> launch
    runner --> logw
    runner --> tel
    tep --> tel
    trust --> launch
    cat --> launch
    sug --> launch
    logw --> diag
    init --> roots
    score --> vals
    gw --> init
    gw --> inst
    inst --> roots
    intake --> ledger
    disp --> ledger
    gw --> tel
    gw --> cat
    gw --> trust
    gw --> sug
    gw --> prune
    gw --> idx
    gw --> router
    runner --> init
```

Edges inside layer 1 to layer 0 are shown for the main users only; every layer 1 component may use any layer 0 component.

Error and warning convention (NFR-REL-02, NFR-OBS-04, principle P-4). Every component in layers 1 to 3 uses C-23, so the diagram omits those edges. The rule has three parts. (1) A component that handles an error without re-raising it emits exactly one warning through C-23 naming the component and the fault. (2) A gate denial (C-13 trust denial, C-11 blocked model decision, C-08 fail, C-15 rejected record, C-06 rejected ticket) is written as one denial record through C-23 and returned to C-04 as an outcome, never as a swallowed exception; C-04 maps it to the result document and exit status (D-A-8). (3) Nothing else writes to standard error or a file for diagnostics. CG-19 enforces (1) statically; the fault-injection tests of section 9.6 enforce (2).

Session start (FR-PER-14, FR-SKL-07). The hook-to-runner step is a detached process start through C-14, not an import, so the diagram shows it as `hook --> launch`. On the session-start event, C-18 starts C-19, and C-19 calls C-21 (`runner --> init`). On every OS, C-04 also calls C-21 for the initialize operation and before the first write of every plan phase (`gw --> init`), so the store exists even where no hook runs. No runtime component loads policy: the host reads the policy tree C-02 at session start, which is the FR-SKL-07 default, and no reload feature exists (ADR-07).

### 5.3 Component table

| C-nn | Name | Responsibility | Interfaces | Requirements satisfied |
|---|---|---|---|---|
| C-01 | Agent Entry Definition | Thin host-loaded agent definition: role, ownership map (one owning policy per rule), policy precedence statement, how to call the runtime, including the instruction to record every clarifying question through the plan phase. One canonical copy | Host agent-file convention; calls C-04 with argument lists | FR-SKL-02, FR-DSP-01, FR-INT-02, NFR-POR-05 |
| C-02 | Canonical Policy Tree | The only tree of policy skills (intake, workflow, routing, quality with role checklists, model, logging, trust, workspace; code-comment and markdown style policies, PRD A-11). Each rule labelled enforced or guidance | Agent Skills layout (PRD A-4); read by host; values mirrored by C-10 and tested by C-31 | FR-SKL-01, FR-SKL-03, FR-SKL-07, FR-SKL-08, FR-CTR-01, FR-CTR-07, FR-MDL-07 |
| C-03 | Subagent Role Definitions | Role manifests of the built-in roles (generated per client by C-33), with definitions with explicit tool allow-lists and the handoff contract they must return. The allow-lists are declared and their presence is checked (CG-21); they are not an enforcement mechanism (FR-SEC-10, section 8.3) | Host agent-file convention | FR-SEC-10, FR-CTR-01, FR-DSP-07, NFR-POR-05 |
| C-04 | Command Gateway | The single command-line program. Operations: request (plan and complete phases, D-A-3), initialize workspace, refresh catalog, score, install (C-28, D-A-19), plus the extended entry points of FR-CLI-05 (PRD A-19): generate index, prune, telemetry summary, hook run. Calls C-21 before the first write of a plan phase. Maps component outcomes to the result document and exit statuses: rejected ticket and rejected record as distinct statuses; persistence skipped; a duplicate outcome from C-15 recorded as a cycle metric through C-16. Writes exactly one JSON document to standard output, UTF-8; diagnostics to C-23 | Argument list in; one JSON document out; exit status classes (D-A-8) | FR-CLI-01, FR-CLI-02, FR-CLI-03, FR-CLI-04, FR-CLI-05, FR-INT-01, FR-DSP-12, FR-PER-02, FR-PER-04, FR-PER-11, NFR-OBS-02, NFR-POR-04 |
| C-05 | Intake Normalizer | Validates the normalized task record supplied by the agent (normalized prompt present; criticality P0 to P3 carried unchanged, absent stays absent, any other value rejected); records clarifying questions against the task in C-32, at most 3 per task across all plan calls; refuses a plan while a recorded question is unanswered; records the complex-feature flag and its reason (model judgement against PRD A-OQ1); mints the task key on the first plan of a task and returns it; later plans must present it | Called by C-04 plan phase; uses C-32 | FR-INT-01, FR-INT-02, FR-INT-03, FR-DSP-08 |
| C-06 | Dispatch Engine | Validates the proposed dispatch class against the single class table and precedence; checks required record fields and declared targets; enforces the 3-cycle budget from the cycle count in C-32 (every work ticket counts one cycle, whether it is a first attempt, a retry to the same or another subagent, or an escalation; challenger-review and reconcile tickets count none; PRD A-18); applies the shared escalation criteria and records the escalation count (refusal of a second escalation and in-budget counting per PRD A-18); issues single-use tickets at plan and validates them at completion (section 6.1, D-A-18); for criticality P0 and P1 work targeting a design role, withholds acceptance until one challenger-review ticket and exactly one reconcile ticket have completed, and rejects a review submitted under the author's ticket (section 6.2, D-A-17); hard stop on work flagged as a complex feature (PRD A-OQ1); holds every implement result until a review by another role completes (FR-DSP-13); allows one retry per subagent task and at most 2 parallel tickets; ranks concurrent results; derives aggregate status | Called by C-04; uses C-10, C-11, C-07, C-13, C-32 | FR-DSP-01, FR-DSP-02, FR-DSP-03, FR-DSP-04, FR-DSP-05, FR-DSP-06, FR-DSP-07, FR-DSP-08, FR-DSP-09, FR-DSP-10, FR-DSP-12, FR-DSP-13, FR-DSP-14, FR-DSP-15 |
| C-07 | Skill Router and Usage Recorder | Records each skill-routing decision made by C-36 (candidates, chosen, reason) and derives skill routing only from the current request plus at most one read of the current workspace's usage page, the knowledge index, at most five lessons, the role registry and the skill index | Called by C-06 and C-04 | FR-DSP-11, FR-PER-12, NFR-PRF-01 |
| C-08 | Contract Gate | The score gate. Validates handoff sections and partial status; validates evidence records (six fields); derives acceptance status from the canonical score; applies the one revision pass and hard-fail conditions; adds a follow-up to any result that does not pass; applies the 4 acceptance-gate conditions of PRD A-OQ2; fails closed (section 8.7). Does not check role-checklist items: the checklists live in policy text (C-02) as judgement criteria with no machine-checkable form, so completing them is the subagent's self-validation (FR-CTR-01, model guidance, section 4.3). A handoff that reports passed with a checklist item unmet is not detected by C-08; the score gate and, for P0 and P1 architecture work, the challenger review (FR-DSP-07) are the runtime's checks on such output | Called by C-04 (complete phase, score operation); uses C-09, C-10 | FR-CTR-01, FR-CTR-02, FR-CTR-05, FR-CTR-07, FR-CTR-08, NFR-SEC-01, NFR-REL-01 |
| C-09 | Score Engine | Canonical score parser (integer, decimal, numeric string, "numerator over 100"; no value on malformed input; never raises); computes the rubric score from the artifact list of the role contract and the submitted grades, rejecting grades from the author; reports "unavailable" with an error flag when the scorer cannot run, which C-08 turns into fail | Pure functions; called by C-08, C-15, C-11 readers | FR-CTR-03, FR-CTR-05, FR-CTR-06, NFR-SEC-01, NFR-REL-01 |
| C-10 | Shared Policy Values | Single runtime definition of: dispatch classes and precedence, capability names and closed skill-tag list, cycle budget, escalation criteria, score bands 60 and 80, retry and parallel limits, tier order and criticality floors, allowed-directory rules, type-to-interpreter table, timeouts (30 s, 10 s, 5 s), diagnostics file size bound (10 MiB, D-A-21) | Read-only constants; mirrored in policy text; equality tested by C-31 | FR-CTR-04, FR-DSP-02, FR-DSP-04, FR-DSP-05, FR-DSP-06, FR-SEC-03, FR-SEC-08, FR-MDL-02, NFR-MNT-06 |
| C-11 | Model Resolver | Deterministic precedence chain (D-A-4), tier floor from explicit minimum tier or criticality, case-folded tier names, blocked decision when nothing meets the floor, one-cycle tier override for criticality P1 and P2 (section 6.4), resolution record. Fails closed: an unreadable catalog, an entry with an unknown tier label or an exception during resolution gives a blocked decision for any task with a floor (section 8.7) | Called by C-06; uses C-12, C-10 | FR-INT-03, FR-MDL-01, FR-MDL-02, FR-MDL-03, FR-MDL-06, NFR-SEC-01, NFR-REL-01 |
| C-12 | Model Catalog Service | Reads the persisted catalog first; without it, queries local sources only, each bounded by 30 s, skipping absent optional components; explicit refresh queries all providers and persists the catalog atomically | Called by C-11 and by the refresh operation; uses C-14 | FR-MDL-04, FR-MDL-05, NFR-PRF-01, NFR-SEC-02 |
| C-13 | Trust Gate | The only path to run a helper script: skill-name check, link-resolved and case-normalized containment, trust-level normalization (unknown means strictest), allowed roots, type-to-interpreter lookup, launch through C-14 with the 30 s timeout, denial record. Fails closed: a crash, a missing or unreadable trust configuration or allowed-root list, or an unknown file type denies the launch (section 8.7). Decides without reading the requesting role, so no role definition widens or narrows what may run (FR-SEC-10) | Called by C-06 or C-04 only; never bypassed | FR-SEC-01, FR-SEC-02, FR-SEC-03, FR-SEC-07, FR-SEC-08, FR-SEC-10, NFR-SEC-01, NFR-REL-01, NFR-OBS-04, NFR-POR-04 |
| C-14 | Bounded Process Launcher | Starts every child process from an argument list, never through shell interpretation, always with a timeout; passes no execution-policy bypass flag, because the interpreter table in C-10 names interpreters that need none (CG-12 scans for both); removes the credential variables named in the provider configuration from every child's environment (PRD A-24); appends child output to the diagnostics log; supports detached start for the hook | Used by C-13, C-12, C-17, C-18 | FR-SEC-02, FR-SEC-03, FR-SEC-04, FR-MDL-04, FR-PER-10, FR-PER-13, NFR-REL-04, NFR-SEC-02 |
| C-15 | Curated Log Writer | Logging level per class with force-persist-all override (D-A-20); exactly one checkpoint per cycle; cycle identifier minting; event fingerprint and dedupe, returning a duplicate outcome instead of a second checkpoint; placeholder check with visible rejection, where an exception in the check is a rejection (section 8.7); atomic replace for the dedupe index; persists transcripts only inside the store; releases every storage handle after use | Called by C-04 and C-19 | FR-PER-01, FR-PER-02, FR-PER-04, FR-PER-05, FR-PER-06, FR-SEC-06, NFR-OBS-01, NFR-REL-01, NFR-REL-03, NFR-PRF-03, NFR-SEC-01 |
| C-16 | Telemetry Recorder | Records after-tool payloads and cycle metrics (including duplicate outcomes) separately from curated entries, with no write path to curated pages; computes the summary (weekly duplicate ratio, counts per acceptance status); releases every storage handle after use | Called by C-19, C-04; read by C-25 | FR-PER-02, FR-PER-03, FR-PER-06, FR-PER-15, NFR-OBS-03 |
| C-17 | Suggestion Store and Evaluator | Writes suggestions in follow-plan mode under the single lock facility; evaluates them per cycle with a helper resolved from the install location under the 30 s timeout; records failures | Called by C-04; uses C-14, C-22 | FR-PER-06, FR-PER-13 |
| C-18 | Hook Entry | Windows hook command: the hook configuration names the interpreter and the runner by their configured trusted location, never by ambient search path; reads the payload, snapshots any transcript to a per-run temp file, starts C-19 detached through C-14 and returns within the budget (10 s after-tool, 5 s before-tool). After-tool: the logging path above. Before-tool: no responsibility in the accepted design; it reads and discards the payload and returns allow, with no persistence and no child start. It exists as the entry point of the ticket-checking enforcement hook of ADR-18 option (b), gated on DQ-1, so C-28 registers it only if that option is adopted; until then no before-tool hook runs and the 5 s budget (FR-PER-09) applies from the release that registers it (D-A-22). On the session-start event it starts C-19 to run C-21 | Host hook configuration written by C-28; standard input payload (Copilot shape [U]) | FR-PER-07, FR-PER-09, FR-PER-16, FR-SEC-11, NFR-PRF-02, NFR-POR-01, NFR-REL-01, NFR-REL-04 |
| C-19 | Detached Log Runner | Uses structured payload fields when the verified host payload shape provides them, otherwise the transcript (FR-PER-16 is gated on verifying the Copilot shape); reads and then deletes the per-run transcript snapshot it was given (only inside the temp location); hands after-tool payloads to C-16 only; writes transcripts through C-15; emits exactly one warning and reports persistence skipped when the logging component cannot be loaded; reports every failure to the diagnostics log; on the session-start event calls C-21 | Started by C-18; uses C-15, C-16, C-21, C-23 | FR-PER-03, FR-PER-07, FR-PER-09, FR-PER-10, FR-PER-11, FR-PER-16, NFR-REL-01, NFR-PRF-03 |
| C-20 | Retention Pruner | Age-based pruning of curated logs and transcripts with owner-set windows (30 days for transcripts); inactive for content with no window, and says so | Prune operation of C-04 | FR-PER-08 |
| C-21 | Workspace Initializer | Idempotent creation of the curated log store from the initial content embedded in the policy files, the single mode-state location, the task ledger and the version-control ignore rule. Triggered by the initialize operation, by the session-start hook event on Windows and by every plan phase before its first write, so the ignore rule exists before anything is persisted | Initialize operation, session start, plan phase | FR-PER-14, FR-SEC-06 |
| C-22 | Root Locator | The only component that resolves the install root (from its own location) and the workspace root, and the location of install-relative helpers | Used by all runtime components including C-28 | FR-SEC-08, FR-PER-13, NFR-MNT-02, NFR-POR-02 |
| C-23 | Diagnostics Channel | Standard error plus a fixed set of diagnostics files in the per-user data area: one diagnostics log and one debug file, each with one previous generation, all four created together on first use; the debug file is written only while the single debug switch is on. All are append-only, never one file per request and never read on the request path; a file is rotated to its previous generation when it reaches the size bound in C-10 (section 7.2.8, D-A-21). Refuses a location inside a working tree or the install root: it then writes to standard error only, keeps debug output off and warns. Denial records; one-warning rule for degraded components | Used by all runtime components | FR-SEC-05, FR-PER-11, NFR-OBS-02, NFR-OBS-04, NFR-REL-02, NFR-SEC-02, NFR-PRF-03 |
| C-24 | Skill Index Generator | Explicit, deterministic generation of the metadata-only skill index; never runs on import | Generate-index operation; checked by CG-05 | FR-SKL-04, FR-SKL-05, NFR-POR-04 |
| C-25 | Local Telemetry Endpoint (optional, PRD A-21) | Optional component, not required by any other requirement. If provided: serves the telemetry summary from C-16 only; binds to loopback unless explicitly opted in | Local HTTP; reads C-16 | FR-SEC-09 |
| C-26 | Canonical Packager | Builds every archive from one package definition (include, exclude, required members; the required members include the hook entry C-18, the detached runner C-19 and the logging components they load, FR-PKG-02) and writes that definition's required-member list into the archive as the package manifest C-28 installs from; per-component exclusion relative to the root; output to an ignored location chosen by parameter; non-zero on any failure. Produces no distribution metadata and no frozen build while the owner's answers to Q10 and Q9 stand | Build tool, outside the runtime import graph (NFR-MNT-01: packaging tooling is separate from the runtime) | FR-PKG-01, FR-PKG-02, FR-PKG-03, FR-PKG-04, FR-PKG-05, FR-PKG-08, FR-PKG-09, NFR-MNT-01, NFR-MNT-08 |
| C-27 | Package Validator | Asserts required members, non-empty index, exactly one agent definition matched case-insensitively, stable member names | Build tool; CG-07 | FR-PKG-05, NFR-POR-03 |
| C-28 | Installer | Layer 1 service reached only through the install operation of C-04, run from the unpacked archive. Installs exactly the members in the archive's package manifest to the one documented layout; exits non-zero on any copy failure or missing required member; on Windows writes the hook configuration with the configured trusted locations of the interpreter and runner and verifies both resolve there, reporting and stopping if not; documents Windows-only hooks and runtime dependencies. Not on the request path | Install operation of C-04; uses C-22, C-23 | FR-PKG-02, FR-PKG-04, FR-PKG-07, FR-SEC-11, FR-CLI-05, NFR-POR-01, NFR-POR-02, NFR-MNT-08 |
| C-29 | CI Quality Pipeline | Windows and Linux legs and the gates in section 9.5, including conditional gates for Q1, Q9 and Q10 and the frontmatter gate CG-10 (PRD A-4) | Hosted CI | NFR-MNT-04, NFR-SEC-03, FR-SKL-03, FR-PKG-06, FR-PKG-08 |
| C-30 | Hermetic Test Harness | Temporary-directory fixtures, roots from its own location, discovery and network patched to raise, version-control status unchanged, named P0 regression tests, canary-credential test | Test runner | NFR-MNT-03, NFR-MNT-05, NFR-SEC-02 |
| C-31 | Consistency Checks | Policy-text versus Shared Policy Values tests; single policy tree and single entry definition; link and reference check; superseded-document package check plus the release documentation review checklist (manual); dependency-graph acyclicity; static launch scan; static error-swallowing scan; single root-locator check; role allow-list presence (CG-21); install-parity comparison only if the owner's Q1 answer is reversed (CG-17) | Run in CI, checklist at each release | NFR-MNT-01, NFR-MNT-06, NFR-MNT-07, NFR-REL-02, FR-SKL-01, FR-SKL-02, FR-SKL-06, FR-SEC-02, FR-SEC-10, FR-PKG-06 |
| C-32 | Task Ledger | Per-workspace coordination state that spans the separate plan and complete invocations: per task its criticality, clarification state (questions recorded and answered, at most 3), cycle count, escalation count and review state; per ticket its identifier, task, cycle, purpose (work, challenger review, reconcile), targets, reviewed ticket and state (issued, consumed). Holds no prompt or output text. Fails closed: an unreadable ledger denies planning and completion with a warning naming the file, and is never reset silently | Called by C-05 and C-06; single JSON document in the curated log store, atomic replace under the one lock facility (section 7.2.9) | FR-INT-02, FR-DSP-05, FR-DSP-06, FR-DSP-07, FR-DSP-12, NFR-REL-03 |
| C-33 | Client Adapters | One adapter per client: capability descriptor, file generation, install and status, subagent-call and hook payload translation, deny form, model and tool mapping, skill folders. The only place with client knowledge | Called by C-04, C-12, C-18, C-19, C-28, C-35 | FR-HST-01, FR-HST-02, FR-HST-03, FR-HST-04, FR-HST-05, FR-HST-06, FR-HST-07, NFR-POR-06 |
| C-34 | Role Registry | Validates manifests; add, enable, disable, update, remove; resolves capability to role deterministically; supplies the snapshot and role contracts | Called by C-05, C-06, C-08 | FR-ROL-01, FR-ROL-02, FR-ROL-03, FR-ROL-04, FR-ROL-05, FR-ROL-06, FR-ROL-07 |
| C-35 | Skill Discovery | Explicit bounded refresh over declared sources; safe parsing; writes the per-user index | Refresh operation of C-04; uses C-33 | FR-SKL-09, FR-SKL-10, FR-SKL-15, FR-SEC-14 |
| C-36 | Skill Matcher | Filters and orders index entries per dispatched role; dry-run match operation; overrides | Called by C-06 and C-04 | FR-SKL-11, FR-SKL-12, FR-SKL-13, FR-SKL-14 |
| C-37 | Approval Store | Per-user approvals bound to content digests, outside every workspace; re-checks digests at plan time; fails closed | Called by C-34, C-35, C-36 | FR-SEC-12, FR-SEC-13 |
| C-38 | Knowledge Keeper (agent behaviour; optional search script not yet designed) | The coordinator agent records behaviour signals, writes one file per lesson and the index from the curated logs, and reads the relevant lessons before dispatch; lesson content is advisory data. A local script may search the lessons and keeps only a derived index | Coordinator agent, following the workflow policy; reads and writes the curated log store | FR-PER-17, FR-PER-18, FR-PER-19 |

Count: 38 components. Every component maps to at least one requirement (reverse check in section 13.2).

### 5.4 Requirement ownership: packaging (FR-PKG) and persistence (FR-PER)

Each requirement has one owning component, accountable for the acceptance criterion; contributors supply a part. Where a requirement covers two tools, each tool owns its own part.

| Requirement | Owner | Contributors | Mechanism | Verified by |
|---|---|---|---|---|
| FR-PKG-01 | C-26 | C-29 | Writes only to the ignored output location chosen by parameter; no tracked archive | CG-08 |
| FR-PKG-02 | C-26 | C-27, C-28 | One package definition; C-26 writes its required-member list into the archive as the package manifest; C-28 installs only what that manifest lists | CG-07 |
| FR-PKG-03 | C-26 | None | Exclusion matched per path component relative to the root | CG-07 |
| FR-PKG-04 | C-26 for packaging; C-28 for install | None | Each tool exits non-zero on any copy or archive failure or missing required member; optional files may fail with a warning | CG-07 (packaging and install into a temporary layout) |
| FR-PKG-05 | C-27 | C-26 (selectable output location) | Required members, non-empty index, exactly one agent definition matched case-insensitively, stable member name | CG-07 |
| FR-PKG-06 | C-31 (not delivered: Q1 answered no; only if reversed) | C-29 runs it | Compares policy skills and agent definition; fails on a named missing target | CG-17 |
| FR-PKG-07 | C-28 | C-22, C-04 (install operation) | Installs to the one documented layout from the manifest; on Windows writes and verifies the configured trusted interpreter and runner locations | CG-07, CG-20 |
| FR-PKG-08 | C-26 (frozen build; none while the Q9 answer stands) | C-14 (child launch in a frozen build), C-29, C-31 (documentation wording, CG-09 manual part) | No documentation prefers the frozen build until the smoke gate is green | CG-16 |
| FR-PKG-09 | C-26 (not delivered: Q10 answered no; only if reversed) | C-29 | Distribution metadata from the same package definition | CG-18 |

| Requirement | Owner | Mechanism detail | Store and trigger |
|---|---|---|---|
| FR-PER-01 | C-15 | Level from the dispatch class (C-10); full on any failure; the force-persist-all override is a request-operation flag or a mode-state setting, either forcing full (D-A-20); one checkpoint per transition into Recorded (section 6.6) | Checkpoint pages; complete phase |
| FR-PER-02 | C-15 | Cycle identifier minted when absent; fingerprint is a stable digest of task key, cycle number and event kind; a repeated fingerprint returns a duplicate outcome and writes nothing; C-04 records each checkpoint and each duplicate as a cycle metric through C-16, so C-16 computes the weekly ratio as duplicates over all checkpoint attempts | Dedupe index; telemetry; complete phase |
| FR-PER-03 | C-16 | C-19 hands after-tool payloads to C-16 only; C-16 has no write path to curated pages | Telemetry; after-tool hook |
| FR-PER-04 | C-15 | Placeholder check before append; rejection goes to C-23 and returns a rejected outcome that C-04 maps to the rejected-record exit status; an exception in the check is a rejection | Complete phase |
| FR-PER-05 | C-15 | Temporary file in the same directory, then atomic replace; an unreadable dedupe index is left untouched, raises a warning and the checkpoint is written with dedupe reported skipped in the result's signal tags. The same write rule applies to C-12 (catalog), C-21 (mode state) and C-32 (ledger, which fails closed instead) | Dedupe index |
| FR-PER-06 | C-17 | The one cross-platform lock facility (PRD D-3) for the suggestion store and the task ledger; no platform fallback; C-15, C-16 and C-17 close every handle before returning | Suggestion store |
| FR-PER-07 | C-19 | C-18 writes the per-run snapshot; C-19 checks the name is its own per-run file inside the temp location, reads it, then deletes it | Temp location; after-tool hook |
| FR-PER-08 | C-20 | Prune operation only; window from workspace configuration; reports "retention inactive" for content with no window | Curated pages and transcripts; prune operation |
| FR-PER-09 | C-18 | Detached start through C-14 and immediate return; the before-tool path has no responsibility and is registered only with ADR-18 option (b) (D-A-22) | Hook events |
| FR-PER-10 | C-14 | Child standard output and standard error appended to the fixed diagnostics log (C-23) | Diagnostics log |
| FR-PER-11 | C-23 | One warning per missing component per process; C-04 (request path) and C-19 (hook path) report persistence skipped in their result | Diagnostics stream |
| FR-PER-12 | C-07 | One read each of the current workspace's usage page, the knowledge index, the role registry and the skill index, and at most five lessons; no directory walk; no test-only code path (instrumented component test with a nested-log fixture, AD-15) | Usage page; request |
| FR-PER-13 | C-17 | Helper located by C-22 from the install location and launched by C-14 with the 30 s timeout; failure recorded as state failed | Suggestion store; complete phase in follow-plan mode |
| FR-PER-14 | C-21 | Idempotent creation; triggers: initialize operation, session-start hook event (Windows) and every plan phase before its first write | Curated log store |
| FR-PER-15 | C-16 | Cycle metrics recorded by C-04 at completion; summary operation reads telemetry only | Telemetry |
| FR-PER-16 | C-19 | Structured payload fields only once the Copilot shape is verified; transcript otherwise | After-tool hook |
| FR-PER-17 | C-38 | Signal fields in the behaviour entry format; unknown when the client exposes no value | Curated log store |
| FR-PER-18 | C-38 | Lessons updated every 10 new behaviour entries or on request; index lists active lessons and holds the last entry summarized | Lessons and index |
| FR-PER-19 | C-38 | Bounded read of the index and relevant lessons before dispatch; advisory only; search script optional | Lessons and index; before dispatch |

### 5.5 Clients, roles and skills (new in v2.0)

C-33 is in layer 1; C-34 to C-37 are in layer 1 and use only layer 0 and each other without cycles (CG-11).

**Client adapters.** Each adapter declares a descriptor: instruction and agent file formats, skill folders, subagent call (none, flat, nested), hook events, deny support, hook failure behaviour, model control, tool restriction, verified client version. The core reads only the descriptor.

| Client capability | Enforcement level reported | Behaviour |
|---|---|---|
| Subagents and a deny-capable before-tool hook | Enforced at completion; hook as second line | Ticket check in C-06; hook denies unticketed calls |
| Subagents, no usable hook | Enforced at completion only | As in v1.0 |
| No subagents | Advisory; not isolated | Roles run in turn; independent review is blocked |
| Cannot set or report a subagent model | Tier floor advisory | Criticality P0 blocked |

**Roles.** A manifest holds: id, version, description, capabilities (design, implement, review, plan), contract (handoff extensions, checklist, evidence types, rubric), tools, minTier, requiredSkill, skillTags. Plan records the registry digest and role ids in the ledger. Escalation goes from an implement role to a design role; the hard stop holds implement roles; review needs a review-capable invocation other than the author's.

**Discovery and matching.** Sources: bundled, client user folders, plugin folders, workspace folders. All but bundled start unapproved. Matching follows FR-SKL-11 and uses tags only, so descriptions never influence rank. The dispatch decision names the chosen skills and the agent passes them to the subagent. Clients may also load skills on their own, which this design cannot prevent (PRD RK-22).

**Scoring and review (owner decisions, 2026-12-29).** The contract score is the rubric of PRD FR-CTR-03 and FR-CTR-04. Every implement result takes a review ticket, issued like the challenger review of section 6.2, before acceptance (FR-DSP-13). This replaces keyword scoring wherever section 6.5 or ADR-09 implies it.

**Task lifecycle corrections (v2.0 review).** (1) The result document carries taskKey; later plans present it. (2) A task stays open in the ledger, with its accepted design result, until a close operation or an owner clear; a completed cycle no longer removes it. (3) Each cycle has one checkpoint keyed by task key and cycle number; review and reconcile completions update that cycle's entry. (4) An escalation is a new plan with its own ticket; the agent never calls the design role directly from a next action. These supersede any contrary wording in sections 6.1, 6.2, 6.6 and 7.2.9.

---

## 6. Runtime View

### 6.1 Dispatch (all four classes, budget, blocked model)

The request operation has two phases in one CLI operation (Assumption D-A-3). Plan turns a normalized task into a dispatch decision with a ticket; complete takes the ticket and the handoffs, validates, aggregates and records. Direct and single-agent use the same mechanics and differ only in logging level, as PRD A-1 states (OQ-3 answered; Assumption D-A-9).

```mermaid
sequenceDiagram
    autonumber
    actor U as Developer
    participant AG as Orchestrator agent
    participant GW as Command Gateway
    participant IN as Intake Normalizer
    participant DE as Dispatch Engine
    participant MR as Model Resolver
    participant LG as Task Ledger
    participant SUB as Subagents via host
    participant CG as Contract Gate
    participant LW as Curated Log Writer
    U->>AG: raw prompt
    AG->>AG: normalize per intake policy, judge ambiguity
    opt prompt ambiguous
        AG->>GW: request plan with status needs-clarification and question count
        GW->>IN: record questions
        IN->>LG: add to task question count, mark open
        alt task total would exceed 3
            IN-->>GW: rejected, question cap
        else within cap
            IN-->>GW: next action ask, no ticket
        end
        GW-->>AG: one JSON document
        AG->>U: clarifying questions
        U->>AG: answers
        AG->>GW: request plan with answers received
        GW->>IN: mark questions answered in LG
    end
    AG->>GW: request plan with normalized task and proposed class
    GW->>IN: validate normalized task record
    IN->>LG: any recorded question still open
    alt question open
        IN-->>GW: plan refused, clarification pending
    else none open
        IN-->>GW: task key, criticality or none
        GW->>DE: plan cycle
        DE->>LG: read cycle count
        alt cycle budget of 3 exhausted
            DE-->>GW: stop with budget-exhausted report
        else budget available
            DE->>DE: check class, precedence, required fields, declared targets
            DE->>MR: resolve model per target
            MR-->>DE: resolution or blocked decision
            DE->>LG: issue single-use ticket, cycle count plus one
            DE-->>GW: dispatch decision with ticket or blocked report
        end
    end
    GW-->>AG: one JSON document
    alt direct or single-agent
        AG->>SUB: one subagent call
    else multi-agent
        AG->>SUB: sequential calls in plan order
    else concurrent
        par work item A
            AG->>SUB: call for item A
        and work item B
            AG->>SUB: call for item B
        end
    end
    SUB-->>AG: handoffs
    AG->>GW: request complete with ticket and handoffs
    GW->>DE: validate ticket
    DE->>LG: ticket issued, same task and cycle, not consumed, handoff agents within its targets
    alt ticket invalid or missing
        DE-->>GW: rejected ticket
        GW->>GW: one denial record, rejected-ticket exit status, no checkpoint
    else ticket valid
        DE->>LG: mark ticket consumed
    end
    GW->>CG: validate and score each handoff
    CG-->>GW: scores, acceptance status, error flags
    GW->>DE: aggregate, rank concurrent results, decide next action
    DE-->>GW: aggregate status and next action
    GW->>LW: exactly one checkpoint for the cycle
    GW-->>AG: one JSON document with next action
```

Rules shown: one class per task from the single table (FR-DSP-02; 02 F-23); required fields per class (FR-DSP-03); declared targets only (FR-DSP-04; 02 F-17); budget (FR-DSP-05; 05 §4(a)4 [V]; 06 G-12); blocked model decision is returned, not downgraded (FR-MDL-03); concurrent ranking by score with failures last and ties by agent name (FR-DSP-09; 02 F-37); aggregate status derived from results (FR-DSP-10, Q11 answered, ADR-15); one checkpoint (FR-PER-01). The host invokes subagents (PRD OQ-5, answered by the owner; D-A-1).

Enforcement across invocations. Plan and complete are separate processes, so every rule that spans them reads and writes the task ledger C-32 (section 7.2.9; ADR-24):

| Rule | Mechanism | Requirement |
|---|---|---|
| Ticket issued at plan | C-06 creates a random, unguessable identifier, records it in C-32 with task key, cycle number, purpose and targets, state issued | FR-DSP-12; D-A-18 |
| Ticket required at completion | C-06 accepts a completion only if the ticket exists in C-32, belongs to the same task and cycle, is not yet consumed and every handoff comes from one of its targets; it then marks the ticket consumed, so a replay is rejected | FR-DSP-12; T-S-05 |
| Rejection is logged | One denial record through C-23 naming the reason; the request-failure class with a distinct rejected-ticket status (D-A-8); no checkpoint is written for an invalid ticket | FR-DSP-12, NFR-OBS-04 |
| No dispatch before answers | A plan with status needs-clarification records the question count and returns next action ask without a ticket; a plan while any recorded question is open is refused; questions recorded for a task never exceed 3 in total | FR-INT-02 |
| Budget | C-32 holds the cycle count per task; each issued work or escalation ticket adds one. A retry, whether after a failed, partial or rejected result and whether to the same subagent or another one, is a new plan that issues a new work ticket, so it adds one. Challenger-review and reconcile tickets belong to the cycle of the work they review and add none. The fourth is refused with the budget-exhausted report | FR-DSP-05; PRD A-18 |
| Ticket lifetime | Tickets live in the on-disk ledger, so they survive process restarts; there is no in-memory copy. They have no wall-clock expiry, so the design does not depend on the clock. An unconsumed ticket goes stale when its task plans a later cycle or reaches Recorded, and a stale ticket is rejected like an unknown one. Ticket rows are removed together with their task entry when the task reaches Recorded (section 7.2.9) | FR-DSP-12; D-A-13 |

Residual: the runtime sees only what the agent submits. A subagent call the agent never reports is detected only when its results arrive without a valid ticket (T-R-03, DR-01). The ticket rules make the guarantee checkable at completion; they cannot stop a host call (ADR-18). A clarifying question is different: if the agent never declares a prompt ambiguous, it receives a valid ticket and the runtime cannot detect the omission. For FR-INT-02 the runtime enforces the cap of 3 and the hold on dispatch only for questions the agent records; judging ambiguity and recording each question are model guidance (section 4.3).

### 6.2 Escalation, peer review, hard stop and self-review

```mermaid
sequenceDiagram
    autonumber
    participant AG as Orchestrator agent
    participant GW as Command Gateway
    participant DE as Dispatch Engine
    participant ARC as Software Architect
    participant CHL as Challenger architect
    participant DEV as Senior Developer
    AG->>GW: complete with developer handoff, status partial
    GW->>DE: decide next action
    alt partial and matches shared escalation list and task escalation count is 0
        DE-->>AG: next action escalate, count becomes 1
        AG->>ARC: architecture gap task
        ARC-->>AG: architecture handoff
    else escalation count already 1
        DE-->>AG: second escalation refused and logged, PRD A-18
    end
    AG->>GW: plan developer work flagged as complex feature
    Note over DE: hard stop applies to work flagged complex (PRD A-OQ1)
    alt no accepted architecture output yet
        DE-->>AG: blocked by architecture hard stop
    else accepted architecture output exists
        DE-->>AG: dispatch decision for Senior Developer
        AG->>DEV: implementation task
    end
    opt criticality P0 or P1 architecture work
        DE-->>AG: architecture result held, next action challenger review with review ticket R referencing author ticket A
        AG->>CHL: review architect output, separate invocation under ticket R
        CHL-->>AG: review
        AG->>GW: complete with ticket R
        alt R equals A, or R does not reference A
            DE-->>AG: review rejected as self-review, logged
        else valid review
            DE-->>AG: next action reconcile with ticket C
            AG->>ARC: exactly one reconcile pass under ticket C
            AG->>GW: complete with ticket C
            DE-->>AG: architecture result may now be accepted
        end
        Note over DE: a second reconcile ticket for the same author ticket is refused
    end
```

Sources: escalation only on partial plus the single criteria list shared by policy and runtime (FR-DSP-06; 02 F-38; 03 R-37); escalation count recorded per cycle (PRD A-9). The analysis leaves the one-per-task cap to the coordinator and adds no counter (03 R-37; 02 F-38); the runtime refusal of a second escalation and counting an escalation as one cycle of the 3-cycle budget are Assumptions (PRD A-18; FR-DSP-05, FR-DSP-06). Peer review and no self-review (FR-DSP-07; 01 §3.1, §3.6). The challenger is a separate invocation of a design-review role (built-in: Software Architect), and "its own output" means output of the same invocation: a review is self-review when it is submitted under the author's ticket, or, on the code-review path, when the reviewer role equals the author role (D-A-17). C-32 records for each held architecture result its author ticket, the review ticket and the single reconcile ticket; C-06 does not report the result accepted, and the hard stop of FR-DSP-08 does not release, until both have completed. That the challenger works from a fresh context cannot be observed by the runtime (residual, DR-01). Hard stop (FR-DSP-08; 01 §3.6): "complex feature" is undefined in the analysis; the PRD defines it in A-OQ1 (owner answer to OQ-1).

### 6.3 Logging (hook to detached runner to store, failure visibility)

```mermaid
sequenceDiagram
    autonumber
    participant H as Host platform
    participant HE as Hook Entry
    participant LN as Bounded Process Launcher
    participant DR as Detached Log Runner
    participant TR as Telemetry Recorder
    participant LW as Curated Log Writer
    participant DG as Diagnostics log
    Note over H,HE: hook command names the configured interpreter and runner location, never the search path
    H->>HE: after-tool event payload on standard input
    HE->>HE: snapshot referenced transcript to a per-run temp file
    HE->>LN: start runner detached, output appended to the fixed diagnostics log
    HE-->>H: return within the 10 s budget, 5 s for before-tool events
    LN->>DR: start with payload and per-run temp file name
    DR->>DR: use structured fields if the verified payload shape has them, else the transcript
    DR->>TR: record after-tool telemetry, never a curated entry
    opt per-run snapshot exists inside the temp location
        DR->>LW: persist transcript inside the curated log store
        DR->>DR: delete the snapshot it was given
    end
    alt logging component cannot be loaded
        DR->>DG: exactly one warning, persistence reported skipped
    else runner error or crash
        DR->>DG: error text from the child output
    end
```

Checkpoint path (synchronous, from the request complete phase, not under the hook budget):

```mermaid
sequenceDiagram
    autonumber
    participant GW as Command Gateway
    participant LW as Curated Log Writer
    participant DX as Dedupe index
    participant DG as Diagnostics Channel
    GW->>LW: checkpoint for cycle with level from dispatch class
    LW->>LW: mint cycle identifier if absent, compute event fingerprint
    LW->>LW: placeholder check
    alt unresolved placeholder token
        LW->>DG: rejection message
        LW-->>GW: rejected record
        GW->>GW: exit with rejected-record status
    else clean
        LW->>DX: fingerprint seen before
        alt duplicate
            DX-->>LW: yes, no second checkpoint
        else new
            LW->>LW: append checkpoint page entry
            LW->>DX: write index by atomic replace
        end
        LW-->>GW: persisted
    end
```

Sources: detached runner, after-tool hook returns within 10 s and before-tool hook within 5 s, runner work never shortened (FR-PER-09, NFR-REL-04, NFR-PRF-02; 02 F-10; 04 M-3; 05 §4(c)2 [V, Claude Code hooks page; Copilot behaviour [U]]); interpreter and runner resolved from the configured trusted location (FR-SEC-11; ADR-23); child output to the diagnostics log, no null sink, no waiter thread (FR-PER-10; 02 F-11; 04 M-4); one warning when a component is missing (FR-PER-11; 02 F-15, F-04); structured fields when available (FR-PER-16; 05 §4(c)1 [V] for the Claude Code hooks page only; the Copilot payload shape is [U], 05 §2 C2, so the transcript path stays the default until that shape is verified); after-tool payloads are telemetry only (FR-PER-03); snapshot deleted after read and only inside the temp location (FR-PER-07; 02 F-31); visible placeholder rejection with a distinct exit status (FR-PER-04, FR-CLI-02; 02 F-40); dedupe and atomic replace (FR-PER-02, FR-PER-05; 02 F-32). That the host kills a hook at 10 s is UNVERIFIED (02 F-10); the design does not depend on it. The hook payload format is [U] (05 §2 C2); the runner treats every payload field as untrusted (Assumption D-A-12).

### 6.4 Model resolution (precedence, tier floor, bounded discovery)

```mermaid
sequenceDiagram
    autonumber
    participant DE as Dispatch Engine
    participant MR as Model Resolver
    participant SV as Shared Policy Values
    participant CS as Model Catalog Service
    participant LN as Bounded Process Launcher
    DE->>MR: resolve for subagent with criticality and optional minimum tier
    MR->>SV: tier order and criticality floors
    MR->>MR: floor is the explicit minimum tier, else derived from criticality, names case-folded
    MR->>CS: get catalog
    alt persisted catalog present
        CS-->>MR: persisted catalog
    else no persisted catalog
        CS->>LN: query local sources only, each bounded by 30 s
        LN-->>CS: results, timeouts or absent components skipped
        CS-->>MR: local catalog
    end
    MR->>MR: walk precedence chain, take first candidate at or above floor
    alt candidate found in chain
        MR-->>DE: model, tier, floor enforced, no fallback
    else chain candidates below floor
        MR->>MR: lowest catalog tier at or above floor, ties by model name
        MR-->>DE: model, tier, floor enforced, substitution cause
    else nothing meets floor, override requested, criticality P1 or P2
        MR->>MR: apply one-cycle override (rules below)
        MR-->>DE: model, tier, override applied, risk note
    else nothing meets floor
        MR-->>DE: blocked decision with reason
    end
    Note over CS: network discovery happens only in the explicit refresh operation
```

Floors: P0 frontier; P1 and P2 balanced; P3 none; absent criticality means no floor and unchanged behaviour (FR-MDL-02; 02 F-28; 03 R-30). Precedence levels (Assumption D-A-4): per-invocation explicit model, then the subagent role definition, then workspace configuration, then the catalog default; the pattern follows 05 §4(a)7 [V]. Fallback selection rule (lowest tier at or above floor, ties by name) is Assumption D-A-5; it satisfies the FR-MDL-02 acceptance table and keeps cost bounded (PRD RK-10). No network call and no recursive walk on this path (FR-MDL-04, NFR-PRF-01; 02 F-30). The cycle record carries model, tier, floor-enforced flag and substitution cause (FR-MDL-06).

**Tier override (FR-MDL-03).** The one exception to the floor. The user states it; the agent passes it as the `tierOverride` flag on the plan call (Assumption D-A-23). The flag is never written to mode state or to the task entry, so there is nothing to clear and a later plan, including a retry, must carry it again. A challenger-review or reconcile plan belongs to the cycle of the work it reviews and may carry the flag again; it never inherits it.

| Condition | Result with the flag |
|---|---|
| Criticality P1 or P2, and no candidate or catalog entry meets the floor | Override applied: walk the precedence chain again without the criticality floor; if the chain yields no model, take the highest catalog tier, ties by model name |
| A model at or above the floor exists | Flag has no effect; normal resolution |
| Criticality P0 | Flag refused; blocked decision whose reason names the refusal |
| Criticality P3 or absent | Flag has no effect; there is no criticality floor to lower beyond any explicit one |
| An explicit or role minimum tier is also set | That tier still applies; the flag lowers only the criticality-derived floor (Assumption D-A-24) |
| Unreadable catalog or floor table, or an exception | Blocked decision; the flag changes no fault outcome (section 8.7). An entry with an unknown tier label is never selected |

When the override is applied, the resolution has `overrideApplied` true and `floorEnforced` false, the dispatch ticket records it so that completion can see it, the CLI result carries a `riskNote`, C-23 receives one record at plan time (a ticket that is never completed leaves no checkpoint), and the checkpoint names the override in `modelSummary` and is logged at depth full (FR-PER-01). A blocked decision for P1 or P2 names the flag as the available option; a P0 decision does not. Where the client cannot set a subagent's model the floor is already advisory (A-31) and the flag changes nothing.

### 6.5 Contract validation (both score forms, fail-closed scorer)

```mermaid
sequenceDiagram
    autonumber
    participant AG as Orchestrator agent
    participant GW as Command Gateway
    participant CG as Contract Gate
    participant SE as Score Engine
    participant SV as Shared Policy Values
    AG->>GW: score operation or complete phase with handoff and role
    GW->>CG: validate handoff
    CG->>CG: status, artifacts, uncertainties, follow-up present, status may be partial
    alt score supplied by caller
        CG->>SE: canonical parse of supplied value
    else no score supplied
        CG->>SE: score handoff for role
        alt rubric and grades available
            SE-->>CG: raw score
            CG->>SE: canonical parse of raw score
        else rubric, grades or scorer unavailable
            SE-->>CG: below threshold with error flag
        end
    end
    Note over SE: parser accepts integer, decimal, numeric string, numerator over 100, returns no value on malformed input, never raises
    SE-->>CG: integer 0 to 100, or no value
    CG->>SV: bands 60 and 80
    alt no value
        CG->>CG: acceptance status fail, error flag set
    else integer
        CG->>CG: pass at 80 with no artifact at 0, else revise once, then partial at 60 or above with no 0, else fail
    end
    CG->>CG: a result that does not pass gets a follow-up action
    CG->>CG: score alone never accepts, all 4 gate conditions of PRD A-OQ2 apply
    CG-->>GW: acceptance status, stored integer score, error flag
    GW-->>AG: one JSON document
```

Sources: one stored form (integer 0 to 100, PRD A-3) and one parser for every reader (FR-CTR-03; 02 F-24; 03 R-28); status derived on every path including CLI-supplied scores (FR-CTR-05); fail-closed scorer (FR-CTR-06, NFR-SEC-01; 02 F-39); judged rubric grades plus 4-condition gate (FR-CTR-07; 01 §3.6 gives only the number of conditions, so the PRD lists them in A-OQ2, the owner answer to OQ-2); bands defined once (FR-CTR-04; 02 F-12). Treating "no value" as fail with an error flag is the fail-closed reading of NFR-SEC-01 (Assumption D-A-14).

### 6.6 Cycle state

```mermaid
stateDiagram-v2
    [*] --> Intake
    Intake --> Clarifying: ambiguous prompt
    Clarifying --> Intake: answers received
    Intake --> Planned: normalized task accepted
    Planned --> Blocked: blocked model decision or hard stop
    Planned --> Dispatched: ticket issued
    Dispatched --> Validating: handoffs submitted
    Validating --> Accepted: gate passed, no review required
    Validating --> InReview: gate passed, criticality P0 or P1 architecture result
    InReview --> Reconciling: challenger review completed under its own ticket
    Reconciling --> Accepted: exactly one reconcile pass completed
    Validating --> Escalated: partial and escalation allowed
    Validating --> Planned: retry within budget
    Validating --> Exhausted: third cycle used
    Escalated --> Planned
    Accepted --> Recorded
    Blocked --> Recorded
    Exhausted --> Recorded
    Recorded --> [*]
```

Each transition into Recorded writes exactly one checkpoint (FR-PER-01). Budget and escalation rules as in 6.1 and 6.2. The task's state between invocations (clarification, cycle count, escalation count, review state, tickets) is held in C-32.

### 6.7 Install and workspace initialization

```mermaid
sequenceDiagram
    autonumber
    actor O as Owner or developer
    participant GW as Command Gateway, from the unpacked archive
    participant IS as Installer
    participant RL as Root Locator
    participant WI as Workspace Initializer
    participant DG as Diagnostics Channel
    O->>GW: install operation
    GW->>IS: install
    IS->>RL: archive root and target layout
    IS->>IS: read package manifest written by the packager
    loop each manifest member
        IS->>IS: copy into the documented layout
    end
    alt copy failure or missing required member
        IS->>DG: failure naming the member
        IS-->>GW: failed, non-zero exit
    else all members present
        opt Windows
            IS->>IS: check interpreter and runner exist at the configured trusted locations
            alt location missing
                IS->>DG: report, no hook configuration written
                IS-->>GW: failed, non-zero exit
            else both resolve
                IS->>IS: write hook configuration naming both locations, exec form where supported
            end
        end
        IS-->>GW: installed
    end
    GW-->>O: one JSON document
    Note over GW,WI: later, per workspace
    GW->>WI: initialize operation, or plan phase before its first write
    Note over WI: on the session-start hook event (Windows), C-19, started detached by C-18, calls WI instead (section 5.2)
    WI->>WI: create store, mode state, task ledger and ignore rule if absent, idempotent
```

Sources: one package definition used by every install path (FR-PKG-02, ADR-06); non-zero on failure (FR-PKG-04); one documented layout and interpreter verification (FR-PKG-07, PRD A-7); configured trusted location (FR-SEC-11, ADR-23); install entry point (FR-CLI-05); idempotent initialization with the ignore rule in place before any write (FR-PER-14, FR-SEC-06).

---

## 7. Data Model and Persistence

### 7.1 Entity model

Field names are new to this design (Assumption D-A-6). The field cycleKey holds the cycle identifier, logDepth the logging level and verdict the acceptance status of the PRD glossary (PRD §3). Storage locations: curated log store per workspace; per-user data area for the catalog and diagnostics (Assumption D-A-7); skill index in the canonical policy tree.

```mermaid
erDiagram
    NORMALIZED_TASK ||--o{ CYCLE_RECORD : "drives"
    NORMALIZED_TASK ||--o{ DISPATCH_TICKET : "issues"
    CYCLE_RECORD ||--|| DISPATCH_DECISION : "has"
    DISPATCH_DECISION ||--|{ DISPATCH_TICKET : "authorised by"
    DISPATCH_DECISION ||--|{ MODEL_RESOLUTION : "resolves"
    CYCLE_RECORD ||--o{ HANDOFF_RESULT : "collects"
    HANDOFF_RESULT ||--o{ EVIDENCE_RECORD : "supports"
    CYCLE_RECORD ||--|| CHECKPOINT : "persisted as"
    CHECKPOINT ||--|| DEDUPE_ENTRY : "keyed by"
    CYCLE_RECORD ||--o{ TRANSCRIPT : "has"
    CYCLE_RECORD ||--o{ TELEMETRY_EVENT : "emits"
    CYCLE_RECORD ||--o{ SKILL_USAGE_RECORD : "records"
    CYCLE_RECORD ||--o{ SUGGESTION : "yields"
    CATALOG_ENTRY ||--o{ MODEL_RESOLUTION : "selected from"
    SKILL_INDEX_ENTRY ||--o{ SKILL_USAGE_RECORD : "names"
    NORMALIZED_TASK {
        string taskKey PK
        text normalizedPrompt
        string criticality "P0 to P3 or empty"
        int clarifyingQuestions "at most 3 per task"
        bool clarificationOpen
        bool complexFeature
        int cycleCount "0 to 3"
        int escalationCount
    }
    DISPATCH_TICKET {
        string ticketId PK "random, single use"
        string taskKey FK
        int cycleNumber
        string purpose "work, challenger review, reconcile"
        string targets
        string reviewedTicket "for review and reconcile"
        string state "issued or consumed"
        bool overrideApplied
    }
    CYCLE_RECORD {
        string cycleKey PK
        string taskKey FK
        int cycleNumber "1 to 3"
        int escalationCount "recorded per PRD A-9"
        string dispatchTicket
        string aggregateStatus
    }
    DISPATCH_DECISION {
        string cycleKey PK "one decision per cycle"
        string dispatchClass
        string targets
        string mergeRule
    }
    MODEL_RESOLUTION {
        string subagent
        string model
        string tier
        bool floorEnforced
        string substitutionCause
        bool blocked
        bool overrideApplied
    }
    HANDOFF_RESULT {
        string cycleKey FK
        string subagent
        string status
        int score "0 to 100"
        string verdict
        bool scorerError
    }
    EVIDENCE_RECORD {
        string claimState
        string cycleKey FK
        string evidenceKind
        string artifactRef
        datetime recordedAt
        string outcome
    }
    CHECKPOINT {
        string cycleKey FK
        string fingerprint
        string dispatchClass "Assumption PRD A-23"
        string logDepth
        string verdict
        string modelSummary "Assumption PRD A-23"
        string dispatchTicket
    }
    DEDUPE_ENTRY {
        string fingerprint PK
        string cycleKey
        datetime firstSeen
    }
    TRANSCRIPT {
        string cycleKey FK
        string storedRef
        datetime storedAt
    }
    TELEMETRY_EVENT {
        string eventKind
        string cycleKey
        datetime occurredAt
        string metrics
    }
    SKILL_USAGE_RECORD {
        string cycleKey FK
        string chosenSkill
        string candidates
        string reason
    }
    SUGGESTION {
        string suggestionKey PK
        string cycleKey FK
        string state
        string evaluation
    }
    CATALOG_ENTRY {
        string model PK
        string provider
        string tier
        string source
    }
    SKILL_INDEX_ENTRY {
        string skillName PK
        string description
        string location
        string contentDigest
    }
```

### 7.2 Stores and schemas

Formats (Assumption D-A-6): curated pages are append-only markdown; telemetry and suggestions are JSON Lines; the dedupe index, model catalog, mode state, task ledger and skill index are single JSON documents replaced atomically. NORMALIZED_TASK counters and DISPATCH_TICKET rows are persisted in the task ledger (section 7.2.9); the other entities are persisted as listed below.

#### 7.2.1 Curated log store (human-readable markdown log pages, per workspace)

| Item | Design | Source |
|---|---|---|
| Location | One workspace-local directory, created by C-21 from content embedded in the policy files; ignore rule created at initialization | FR-PER-14, FR-SEC-06; 01 §3.3; 02 F-20 |
| Content | Checkpoint pages, transcript area, skill-routing page, knowledge index, glossary and lesson files, mode-state document (single canonical location) | 01 §3.3, §3.4; FR-PER-14 |
| Writer | C-15 only (C-19 writes transcripts through C-15); lessons, the knowledge index and signal fields are written by the agent (C-38) | NFR-MNT-01; FR-PER-18 |
| Append safety | Appends may come from more than one process (gateway complete phases, detached runners); append locking is added only if the concurrent-writer test planned in PRD A-8 shows a need (UNVERIFIED) | FR-PER-06; 02 F-32 |
| Exclusive prompt location | Prompts and transcripts are persisted nowhere else, with exactly two bounded exceptions: opt-in debug output in the diagnostics location (C-23, FR-SEC-05) and the short-lived per-run transcript snapshot, deleted after it is read (C-18, C-19, FR-PER-07) | PG-1, FR-SEC-06, NFR-SEC-02, NFR-PRF-03 |

Checkpoint fields:

| Field | Type | Rule | Source |
|---|---|---|---|
| cycleKey | text | Minted when absent | FR-PER-02 |
| fingerprint | text | Stable digest of the event identity | FR-PER-02; 01 §3.4 |
| dispatchClass | enum of 4 | From C-10. Carrying it on the checkpoint is Assumption PRD A-23 (01 §3.4 names only cycle identifier, fingerprint and acceptance status) | FR-DSP-02, NFR-OBS-01; PRD A-23 |
| logDepth | enum minimal, compact, full | From class; full on any failure; override forces full | FR-PER-01 |
| verdict | enum fail, partial, pass | Derived from score via C-09 and C-10 | FR-CTR-05, NFR-OBS-01 |
| score | integer 0 to 100 or empty | Stored only in canonical form | FR-CTR-03; 02 F-24 |
| followUp | text | Required when the result does not pass | FR-CTR-05 |
| modelSummary | text | Model, tier, floor enforced, substitution cause per subagent. Carrying it on the checkpoint is Assumption PRD A-23 | FR-MDL-06, NFR-OBS-01; PRD A-23 |
| escalationCount | integer | Recorded per cycle so the cap can be audited (PRD A-9); the runtime refusal of a second escalation is Assumption PRD A-18 | FR-DSP-06; PRD A-9, A-18 |
| dispatchTicket | text | Links to the plan phase | FR-DSP-12; PRD A-17; ADR-18; D-A-13 |

#### 7.2.2 Telemetry (per workspace)

| Field | Type | Rule | Source |
|---|---|---|---|
| eventKind | enum after-tool, cycle-metric, health | Never a curated entry | FR-PER-03, FR-PER-15 |
| cycleKey | text or empty | Links when known | FR-PER-15 |
| occurredAt | timestamp | | FR-PER-15 |
| metrics | object | No prompt text; only counts, durations, statuses | NFR-SEC-02 |

The summary (C-16) computes the weekly duplicate ratio against the 5% target and counts per acceptance status (FR-PER-02, NFR-OBS-03; PRD A-13).

#### 7.2.3 Manifests and indexes

| Artifact | Fields | Rules | Source |
|---|---|---|---|
| Skill index (committed in the policy tree) | skillName, description, location, contentDigest | Metadata only; generated only by the explicit operation; deterministic order; freshness gate compares parsed content so line endings do not matter; embedding full text only if Q4 finds a consumer | FR-SKL-04, FR-SKL-05; 02 F-14; 04 B-3; 03 Q4 |
| Package definition (one, in the build tooling) | includeRules, excludeRules, requiredMembers, agentDefinitionName | Used by every archive and install path; exclusion matched per path component relative to the root | FR-PKG-02, FR-PKG-03; 02 F-04, F-06; 04 M-7 |
| Model catalog (per-user data area) | header: generatedAt, sources; entries: model, provider, tier, source | Persisted by refresh with atomic replace; read first on dispatch | FR-MDL-04, FR-MDL-05; 02 F-30 |

Freshness lesson (02 F-14): the index is never written as a side effect of importing the runtime, and CI fails when the committed index differs in parsed content from a fresh generation (CG-05).

#### 7.2.4 Suggestions (follow-plan mode)

| Field | Type | Rule | Source |
|---|---|---|---|
| suggestionKey | text | Unique | FR-PER-13 |
| cycleKey | text | | FR-PER-13 |
| text | text | Validated by the data-validation library | PRD D-4 |
| state | enum recorded, evaluated, failed | Failure recorded and visible | FR-PER-13; 02 F-44 |
| evaluation | text | Per-cycle report written inside the curated log store | FR-PER-13 |

Writers use the one cross-platform lock facility, no platform-specific fallback (FR-PER-06; 02 F-32). The evaluator helper is resolved by C-22 from the install location and launched by C-14 with the 30 s timeout (FR-PER-13; 02 F-44, F-21).

#### 7.2.5 Dedupe store

| Field | Type | Rule | Source |
|---|---|---|---|
| fingerprint | text | Key | FR-PER-02 |
| cycleKey | text | | FR-PER-02 |
| firstSeen | timestamp | | FR-PER-02 |

Atomic write lesson (02 F-32): every read-modify-write store (dedupe index, catalog, mode state, task ledger) is written to a temporary file in the same directory and then atomically replaced, so a failed write leaves the previous content. The dedupe index, like the task ledger, is read, changed and replaced under the one lock facility, so concurrent completions in one workspace do not lose a fingerprint. An unreadable store raises a warning through C-23 and is not silently reset (FR-PER-05, NFR-REL-03).

#### 7.2.6 Transcript temp handling

| Step | Rule | Source |
|---|---|---|
| Snapshot | C-18 writes the referenced transcript to a uniquely named per-run file in the user temp location and passes only that name to C-19 | FR-PER-07; Assumption D-A-15 |
| Read | C-19 verifies the name is inside the temp location and matches the per-run name it was given | FR-PER-07; D-A-12 |
| Persist | Transcript text goes to the transcript area of the curated log store | FR-SEC-06 |
| Delete | C-19 deletes the snapshot after reading; it never deletes a path outside the temp location or not created by this run | FR-PER-07; 02 F-31; 03 R-32 |
| Release order | Snapshot deletion ships together with the detached runner | PRD §8 order constraints |
| Status of the snapshot | One of the two bounded exceptions to store-only prompt persistence (the other is opt-in debug output); it exists only between snapshot and deletion | PG-1, FR-SEC-06, NFR-SEC-02 |

#### 7.2.7 Retention

| Item | Design | Source |
|---|---|---|
| Scope | Curated checkpoints and persisted transcripts | FR-PER-08 |
| Window | Owner-set: 30 days for transcripts and attachments; none for curated logs (PRD A-Q8) | 03 Q8 |
| Default | No automatic deletion of curated logs; documentation and the prune operation state that their retention is inactive | PRD A-Q8; FR-PER-08 |
| Mechanism when set | C-20 prunes by age; prune runs only by explicit operation. Until it exists, the agent deletes expired transcripts (rules/Logging.Policy) | ADR-16 |
| Honesty rule | Policy text never claims retention that is not active | FR-PER-08; 02 F-41 |

#### 7.2.8 Diagnostics location

| Item | Design | Source |
|---|---|---|
| Location | Per-user data area, outside every working tree and outside the install root (D-A-7) | FR-SEC-05; PRD A-5; D-A-7 |
| Version control | Excluded by location: the location is not inside any repository, so no ignore rule is needed. C-23 checks this at start: if the resolved location is inside the workspace, the install root or a directory with version-control metadata above it, C-23 writes to standard error only, keeps debug output off and emits one warning (fail closed) | FR-SEC-05, NFR-SEC-01 |
| Files | A fixed set of exactly four, all created together (empty) on first use, once per user: one diagnostics log and one debug file (written only while the debug switch is on), each with a previous-generation file. Switching debug on later therefore creates no file. Every write is an append to a current file. No file is created per request, per cycle or per hook run | NFR-PRF-03, FR-SEC-05 |
| Content | Diagnostics log: warnings, child output, denial records. Debug file: opt-in debug dumps (one debug switch, off by default), which may hold prompt text and are one of the two bounded exceptions to store-only persistence | FR-SEC-05, FR-SEC-06, FR-PER-10, NFR-OBS-04 |
| Request cost | Nothing on the request path reads these files, so request cost does not grow with their size | NFR-PRF-03 |
| Concurrent writers | Several processes may append at once (gateway, detached runners); each write is one complete record appended in append mode, so records are not interleaved within a line | FR-PER-10 |
| Growth bound | Each current file is bounded at 10 MiB, defined once in C-10 (D-A-21). When an append would take it past the bound, the writer rotates: it renames the current file over its previous generation (atomic replace), and the next append recreates the current file. At most one previous generation is kept, so the diagnostics location never holds more than about 40 MiB and the oldest records are the ones dropped. Rotation is attempted under the one lock facility without waiting; if the lock is held or the rename fails (for example a file still open by another process on Windows), the writer appends anyway and retries at the next write, so the bound is soft by at most the records written meanwhile. Logging never blocks or fails because of rotation | NFR-PRF-03, NFR-REL-01; DQ-4 |
| Debug file rotation | Rotation of the debug file discards the oldest prompt-bearing dumps; nothing is copied elsewhere | FR-SEC-05, FR-SEC-06 |
| Never | Standard output; the working tree; the install root; the curated log store | FR-CLI-01, FR-SEC-05; 02 F-02, F-25 |

Relationship with NFR-PRF-03. The criterion "one further request creates zero files outside the store" is met because the diagnostics files already exist after the first request, every later write appends to them, rotation renames within the set (the previous-generation files exist from the start), and the per-run transcript snapshot is deleted by C-19 (section 7.2.6). The count is taken after the detached runner has exited; between snapshot and deletion the snapshot exists by design (FR-PER-07). Atomic-replace temporary files live in the directory of their target and are gone when the write returns. The criterion holds with the debug switch on as well, because debug output appends to the one debug file. The model catalog is written only by the explicit refresh operation, never by a request.

#### 7.2.9 Task ledger (per workspace)

| Item | Design | Source |
|---|---|---|
| Purpose | The one place where state that spans separate plan and complete invocations lives: clarification state, cycle count, escalation count, review state and tickets | FR-INT-02, FR-DSP-05, FR-DSP-06, FR-DSP-07, FR-DSP-12; ADR-24 |
| Location | Inside the curated log store (version-control ignored), created by C-21 | FR-SEC-06, FR-PER-14 |
| Owner | C-32 only; C-05 and C-06 call it | NFR-MNT-01 |
| Content | Per task: taskKey, criticality, clarifyingQuestions, clarificationOpen, cycleCount, escalationCount, held architecture result with its author ticket. Per ticket: the DISPATCH_TICKET fields of section 7.1. No prompt, question or output text | NFR-SEC-02 |
| Write rule | Read, change and atomic replace under the one cross-platform lock facility, so concurrent tasks in one workspace do not lose updates | FR-PER-05, FR-PER-06, NFR-REL-03 |
| Failure | An unreadable or unparsable ledger denies planning and completion with one warning naming the file; it is never reset silently. Recovery is a manual owner action (DR-12) | NFR-SEC-01, NFR-REL-02 |
| Size | When a task reaches Recorded, C-32 removes its entry and its ticket rows in the same atomic replace; its checkpoint already carries the ticket and the final status (FR-PER-01). The ledger therefore holds only open tasks, so reading it does not grow with the history of earlier requests (NFR-PRF-03). A replayed ticket of a removed task is rejected as unknown. Entries of tasks that are abandoned before Recorded remain until the owner clears the ledger (DR-12) | FR-PER-08, NFR-PRF-03 |

### 7.3 CLI result document

One JSON document on standard output per call (FR-CLI-01). Fields (FR-CLI-03; PRD A-6; names new): logDepth, skillRouting, signalTags, metadata, cycleKey, score, outputs, plus for the request operation taskKey, enforcementLevels, matchedSkills, dispatchTicket, riskNote (present only when a tier override is applied), aggregateStatus and nextAction (including ask, review and reconcile). The plan call of the request operation accepts an optional boolean input `tierOverride`, default false (section 6.4). Changes are additive. Exit status classes: success, request failure (skill, script or validation failure, with a distinct status for a rejected ticket), rejected log record, invalid invocation; numeric values are fixed in the schema document (Assumption D-A-8; FR-CLI-02).

Schema location and validation (FR-CLI-03). The canonical schema is one JSON Schema document shipped in the package next to C-04, which owns it; the field names, operation variants and exit-status values are defined there and nowhere else. A contract test in CG-02 runs every operation (including each failure status) and validates its standard output against that document. Adding a field changes the document in the same change; removing or retyping one fails the test, which keeps changes additive (PRD A-6).

---

## 8. Security Architecture

Method: STRIDE per element and per trust boundary (threat-modeling skill), applied to the containers in section 5 and the flows in section 6. Every threat cites its lesson and the requirements that mitigate it. No likelihood or impact numbers are assigned: the analysis contains no incident or likelihood data, so residual risk is stated qualitatively.

### 8.1 Security model, assets and actors

| Item | Statement | Source |
|---|---|---|
| Deployment shape | Local tool running as the developer's OS account; no server; no listener by default | PRD C-1; 06 §3 I-4 |
| Trust anchor | OS account and profile access control; no authentication between local processes; no encryption at rest | Assumption D-A-10 |
| Untrusted inputs | Skill names, script names, paths, trust settings, hook payload fields and any text from prompts, subagent output or the environment. Attacker control is UNVERIFIED and not assumed absent | 02 F-01; PRD A-5; D-A-12 |
| Failure stance | Enforcement fails closed; logging is non-blocking and self-reporting | 05 §4(c)2 [V]; NFR-SEC-01, NFR-REL-01 |
| Hook program resolution | The host runs hook commands; the interpreter and the hook runner are named by a configured trusted location written at install, never found through an ambient search path. A missing configured location makes the hook report the problem and run nothing | FR-SEC-11; PRD A-20; 02 F-10; ADR-23 |
| Out of scope | Redaction engine, network authentication, hosted deployment | PRD PNG-5, PNG-11 |

| AST-nn | Asset | Why it matters | Source |
|---|---|---|---|
| AST-01 | Prompts, outputs, transcripts | May contain pasted secrets; persisted verbatim by design | 02 F-20, F-02, F-31 |
| AST-02 | Provider credentials read at refresh | Must never reach an artifact | 02 F-20; NFR-SEC-02 |
| AST-03 | Policy tree and skill index | Decide routing and gates | 02 F-13, F-14 |
| AST-04 | Trust configuration and allowed roots | Decide what may run | 02 F-27 |
| AST-05 | Helper scripts | Executable code | 02 F-01; 04 B-1 |
| AST-06 | Curated log store | Audit trail | 01 §3.4 |
| AST-07 | Dedupe, suggestion and telemetry stores | Metrics integrity | 02 F-32 |
| AST-08 | Model catalog | Drives the tier floor | 02 F-28, F-30 |
| AST-09 | Canonical package and release archive | What users install | 02 F-03, F-04 |
| AST-10 | CI workflow token | Repository write access if over-privileged | 02 F-43 |

Threat actors (Assumption D-A-11; the analysis names none): injected instructions in content the model reads; an untrusted workspace opened by the user; the accidental insider (blanket staging commands); another local process; the supply chain (dependencies, CI).

### 8.2 Trust boundaries

```mermaid
flowchart LR
    subgraph TB1["TB-1 Host chat - user and model"]
        U["Developer"]
        AG["Orchestrator agent<br/>policy followed by the model"]
        SUB["Subagents"]
    end
    subgraph TB2["TB-2 Runtime enforcement boundary"]
        GW["C-04 Command Gateway"]
        TG["C-13 Trust Gate"]
        CORE["C-06, C-08, C-11<br/>dispatch, contract, model"]
        LW["C-15 Curated Log Writer"]
    end
    subgraph TB3["TB-3 Child processes"]
        HS["Helper scripts"]
        FP["Follow-plan evaluator"]
        LD["Local model discovery"]
    end
    subgraph TB4["TB-4 Hook channel"]
        HE["C-18 Hook Entry"]
        DR["C-19 Detached Log Runner"]
    end
    subgraph TB5["TB-5 File system"]
        ST[("Curated log store")]
        UD[("Per-user data area")]
        TMP[("Temp snapshots")]
        TS[("Telemetry store<br/>no prompt text")]
    end
    PROV["TB-6 Provider SDKs<br/>refresh only"]
    TEP["TB-7 C-25 Telemetry Endpoint<br/>loopback by default"]
    CI["TB-8 CI and packaging"]
    U -->|"prompt"| AG
    AG <-->|"tasks and handoffs via host"| SUB
    AG -->|"argument list"| GW
    GW --> CORE
    GW --> TG
    TG -->|"interpreter per type, 30 s"| HS
    CORE -->|"bounded launch"| FP
    CORE -->|"bounded launch"| LD
    CORE -.->|"explicit refresh only"| PROV
    GW --> LW
    HE -->|"detached start"| DR
    DR -->|"read then delete own file"| TMP
    DR --> LW
    LW --> ST
    CORE --> UD
    DR -->|"C-16 telemetry"| TS
    TS -->|"summary only"| TEP
    CI -.->|"builds and validates the installed runtime"| GW
```

| TB | Boundary | What crosses | Control |
|---|---|---|---|
| TB-1 to TB-2 | Model to runtime | Argument lists, one JSON document back | All inputs untrusted; validation fails closed (C-04 to C-13) |
| TB-2 to TB-3 | Runtime to child | Script launches, discovery, evaluator | Only through C-13 (scripts) and C-14 (all children): argument lists, timeouts |
| Host to TB-4 | Hook command | Which interpreter and runner run | Configured trusted location only, no ambient search path (FR-SEC-11, ADR-23) |
| Host to TB-4 | Hook payload | Event fields, transcript reference (Copilot shape [U]) | Structured fields only when the verified shape provides them; payload untrusted; snapshot by unique name |
| TB-2/TB-4 to TB-5 | Persistence | Curated entries, transcripts, telemetry | Store-only persistence, atomic replace, ignore rule |
| TB-2 to TB-6 | Network | Provider queries | Refresh operation only; never on dispatch |
| TB-5 to TB-7 | Local network | Telemetry summary from the telemetry store (C-16), never curated entries | Optional endpoint (PRD A-21); loopback unless opt-in |
| TB-8 | Build and CI | Workflow token, archive | Read-only token; ignored output location |

### 8.3 Script allow-listing design (Trust Gate, C-13)

Lessons: the earlier runner joined an unvalidated name onto the skill directory, executed some scripts directly to skip the trust check, relaxed the trust level per call and ran every type through one interpreter (02 F-01; 04 B-1); the trust check failed open on unknown settings and took allowed roots from the script's own enclosing repository (02 F-27); children had no timeouts (02 F-21).

```mermaid
flowchart TD
    A["Execution request<br/>skill name and script name"] --> B{"Skill name is one path component,<br/>not dot or dot-dot, no drive or root?"}
    B -->|"no"| R["Reject, execute nothing,<br/>denial record to diagnostics"]
    B -->|"yes"| C["Resolve links and normalize case"]
    C --> D{"Inside own skill directory<br/>and inside policy-skill root?"}
    D -->|"no"| R
    D -->|"yes"| E["Normalize trust level once,<br/>unknown or empty means strictest"]
    E --> F{"Inside an allowed root?<br/>configuration, package root, workspace"}
    F -->|"no"| R
    F -->|"yes"| G{"Link handling allowed<br/>at this trust level?"}
    G -->|"no"| R
    G -->|"yes"| H{"File type in the<br/>type-to-interpreter table?"}
    H -->|"no"| R
    H -->|"yes"| I["C-14 launch with own interpreter,<br/>argument list, 30 s timeout"]
    I --> J{"Finished in time?"}
    J -->|"no"| K["Terminate, failure naming the timeout"]
    J -->|"yes"| L["Return result and exit status"]
```

| Design rule | Detail | Requirements | Lesson |
|---|---|---|---|
| One gate | C-13 is the only code that may request a script launch; C-31's static launch scan and a spawn-instrumentation test prove it | FR-SEC-02 | 02 F-01; 04 B-1 fix (b); 06 §3 A-1, AD-5 |
| Containment | Single-component skill name; final path compared after link resolution and case normalization against the skill directory, which is itself checked against the policy-skill root; parent segments, absolute, rooted and drive-relative forms rejected | FR-SEC-01, NFR-POR-04 | 04 B-1 fix (a) |
| Fail-closed modes | Trust level normalized once (trim, case-fold); unknown, empty or misspelled means strictest; any exception inside the gate means deny | FR-SEC-07, NFR-SEC-01 | 02 F-27 |
| Allowed roots | Explicit configuration, package root (from C-22) and workspace only, never the script's own enclosing repository; defined once in C-10 and tested against policy text | FR-SEC-08, NFR-MNT-06 | 02 F-27 |
| Trust level immutability | The gate never changes the trust level for a call | FR-SEC-02 | 02 F-01 |
| Per-type interpreter | Type-to-interpreter table in C-10; unsupported types rejected. Initial entries: the runtime interpreter and the Windows shell interpreter (Assumption D-A-16) | FR-SEC-02 | 02 F-01 |
| Timeouts | 30 s default from C-10; timeout result names the timeout; no new timeout setting | FR-SEC-03 | 02 F-21; 04 M-6 |
| Symlink handling | Links resolved before containment; following links allowed only at non-strict levels | FR-SEC-01, FR-SEC-08 | 04 B-1 |
| Time-of-check window | Accepted residual: skills are local and owned by the install | 04 m-7 | 04 m-7 |
| Execution-policy bypass flags | Never passed: the C-10 interpreter table names interpreters that need none, and CG-12 fails on any bypass flag. Adding one needs an ADR recording the justification FR-SEC-04 requires and a matching CG-12 exemption (necessity UNVERIFIED) | FR-SEC-04 | 02 F-21 |
| Denial record | Reason recorded in the diagnostics log | NFR-OBS-04; PRD A-15 | 04 m-6 |
| Least privilege beyond tool lists | What is enforced: (1) each role definition declares an explicit allow-list, checked for presence by CG-21; (2) C-13 decides from the request alone and never reads the requesting role, so a role's list cannot widen what a helper script may do, and the trust-boundary tests give identical results for every role and for a permissive list. What is not enforced: commands a subagent runs through a host shell tool never reach the runtime, so the trust boundary does not constrain them; this is host-dependent and stays a residual (T-E-05) | FR-SEC-10 | 05 §4(a)6 [V]; 06 §3 AD-5 |

### 8.4 Secrets and privacy

| Rule | Design element | Requirements | Lesson |
|---|---|---|---|
| No prompt-bearing debug artifact by default; one debug switch; dumps appended to the one debug file in the diagnostics location, which is outside every working tree and the install root and so outside version control; a location that fails this check disables debug output (section 7.2.8) | C-23 | FR-SEC-05, NFR-PRF-03 | 02 F-02 (P0) |
| Prompts and transcripts persist only in the curated log store, except the two bounded exceptions (opt-in debug output; the short-lived transcript snapshot deleted after read); ignore rule created at initialization | C-15, C-21, C-23, C-19 | PG-1, FR-SEC-06, NFR-SEC-02 | 02 F-20 |
| Transcript snapshot deleted after read, only inside temp, only own per-run file | C-18, C-19 | FR-PER-07 | 02 F-31 |
| Credentials are read only from the environment variables named in the provider configuration, only by the refresh operation (C-12), and live in process memory until it exits; nothing persists, caches or prompts for them, and issuing and rotating them is left to the user's environment. They are never written to any log, the catalog, the diagnostics log or debug output; no schema has a credential field; children start without the credential variables named in the provider configuration, so child output captured in the diagnostics log cannot carry them; canary test over request (with a helper script that prints its environment), hook cycle and refresh, with debug off and on | C-12, C-14, C-23, C-30 | NFR-SEC-02; PRD A-24 | 02 F-20; 05 §4(c)4 [V] |
| Secrets a user pastes into a prompt are prompt content: persisted verbatim in the curated log store only (and in the debug file if the switch is on) | Design rule | NFR-SEC-02, PNG-5 | 03 NG5 |
| Children started from argument lists only | C-14 | FR-SEC-04 | 02 F-21; 05 §4(c)4 [V] |
| No redaction engine; exposure closed by removing paths; prompts stay verbatim inside the store (residual T-I-05) | Design rule | PNG-5 | 03 NG5; 06 §3 I-6; 02 F-20 |
| Retention inactive for content with no window (Q8 answer), stated openly | C-20 | FR-PER-08 | 02 F-31, F-41 |
| No per-request files outside the store for any number of requests: the diagnostics location is a fixed set of append-only files; the snapshot is deleted after read; counted after the detached runner exits (section 7.2.8) | C-15, C-18, C-19, C-23 | NFR-PRF-03 | 02 F-02, F-31 |

### 8.5 Local exposure and CI token

- Local exposure (02 F-42): C-25 is optional (PRD A-21) and no other component depends on it; if provided it binds to loopback by default, and any other binding needs an explicit opt-in (FR-SEC-09). It serves only the telemetry summary, which holds no prompt text (section 7.2.2).
- CI token (02 F-43): every workflow declares read-only permissions; no scheduled job exists unless its trigger precondition exists in a fresh checkout (NFR-SEC-03; gate CG-14).

### 8.6 STRIDE threat table

| ID | Asset/boundary | Threat | STRIDE category | Mitigation (design element) | Requirement IDs | Residual risk |
|---|---|---|---|---|---|---|
| T-S-01 | TB-1 to TB-2, dispatch targets | A handoff or injected text names an undeclared agent as a dispatch or escalation target | Spoofing | C-06 rejects targets not in C-10's declared list and records the rejection | FR-DSP-04, NFR-OBS-04 | Low: list is closed; source 02 F-17 |
| T-S-02 | AST-04, allowed roots | A script in an unrelated repository is trusted because its own enclosing repository is taken as an allowed root | Spoofing | C-13 allowed roots only from configuration, package root and workspace (C-22) | FR-SEC-08 | Low; source 02 F-27 |
| T-S-03 | Score gate | A thin artifact is graded as complete and the output reaches the pass band | Spoofing | C-08 never accepts on score alone; all 4 gate conditions of PRD A-OQ2 apply; grades never from the author; independent code review | FR-CTR-07 | Medium: grading is model judgement (PRD RK-6; 02 F-39) |
| T-S-04 | Host to TB-4, hook payload | A malformed or unexpected payload ([U] format) is misread, logging the wrong cycle or trusting a path field | Spoofing | C-19 prefers structured fields and treats all fields as untrusted; manual payload check | FR-PER-16, NFR-POR-05 | Medium until the payload format is verified (05 §2 C2 [U]; PRD RK-13) |
| T-S-05 | Dispatch ticket | A complete call presents a ticket from another task, a consumed ticket, a guessed ticket or no ticket | Spoofing | C-06 accepts only random tickets recorded in C-32 for the same task and cycle, not yet consumed, with handoffs from its targets; mismatch rejected and logged | FR-DSP-12 | Low; PRD A-17; detail D-A-13, D-A-18 |
| T-S-06 | Peer review | A review submitted under the author's own ticket, or by the author role on the code-review path, is counted as independent review | Spoofing | C-06 requires a separate review ticket that references the author ticket, then exactly one reconcile ticket, before acceptance; self-review rejected and logged | FR-DSP-07 | Medium: the runtime cannot see whether the challenger used a fresh context (D-A-17, DR-01) |
| T-S-07 | Role registry | A workspace manifest poses as a built-in or claims the design or review capability | Spoofing | C-34 reserves built-in identifiers; capability grant and approval required | FR-ROL-06, FR-SEC-12 | Medium: see RK-22 |
| T-T-01 | AST-05, TB-2 to TB-3 | Parent segments, rooted or drive-relative forms, or a separator in the skill name escape the skill directory | Tampering | C-13 single-component name and link-resolved, case-normalized containment; P0 regression tests | FR-SEC-01, NFR-POR-04, NFR-MNT-05 | Low; source 02 F-01 (P0), 04 B-1; attacker control UNVERIFIED |
| T-T-02 | AST-05 | A link inside a skill directory points outside, or the file is swapped between check and launch | Tampering | C-13 resolves links before containment; link following only at non-strict levels | FR-SEC-01, FR-SEC-08 | Low: time-of-check window accepted (04 m-7) |
| T-T-03 | AST-03 | A second, stale policy copy is treated as authoritative and overrides security rules | Tampering | One canonical tree (C-02); C-31 checks for duplicates and external authority pointers; precedence Security first | FR-SKL-01, FR-SKL-02, NFR-MNT-06 | Low; source 02 F-13, F-41 |
| T-T-04 | AST-03, skill index | Importing the runtime rewrites the committed index, letting unreviewed changes in | Tampering | C-24 runs only by explicit operation; CG-05 freshness gate | FR-SKL-04 | Low; source 02 F-14 |
| T-T-05 | AST-09 | A stale or incomplete archive ships: build output tracked, packagers disagree, partial copy exits zero | Tampering | C-26 one package definition, ignored output location, per-component exclusion, non-zero on failure; C-27 validation; CG-08 | FR-PKG-01, FR-PKG-02, FR-PKG-03, FR-PKG-04, FR-PKG-05 | Low; source 02 F-03 (P0), F-04, F-05, F-06 |
| T-T-06 | AST-08 | A mislabelled or tampered catalog tier lets a criticality P0 task run below the floor | Tampering | C-11 tier floor with blocked decision; resolution recorded; catalog written only by refresh with atomic replace | FR-MDL-02, FR-MDL-03, FR-MDL-06 | Medium: catalog integrity relies on OS access control (D-A-10); source 02 F-28 |
| T-T-07 | AST-07 | Concurrent writers or a crash mid-write corrupt the dedupe or suggestion store; an unreadable store resets silently | Tampering | C-15 atomic replace and warning on unreadable store; C-17 single lock facility | FR-PER-05, FR-PER-06, NFR-REL-03 | Low; concurrent writers UNVERIFIED (02 F-32) |
| T-T-08 | Host to TB-4, hook runner | A planted program of the same name earlier on the ambient search path replaces the hook runner | Tampering | C-18 names the runner by its configured trusted location; C-28 writes that location at install; CG-20 decoy test | FR-SEC-11 | Low; PRD A-20, RK-19 |
| T-T-09 | TB-5, temp cleanup | A crafted payload path makes cleanup delete a file outside the temp location | Tampering | C-19 deletes only the per-run file inside the temp location it was given | FR-PER-07 | Low; D-A-12; 03 R-32 |
| T-T-10 | Task ledger (C-32), TB-5 | The agent under injected instructions, or another local process, reads ticket identifiers from the ledger file or edits it (resets cycle or escalation counts, marks questions answered, adds or un-consumes tickets), because it sits in the workspace under the OS account the host's file tools also use | Tampering | C-32 sole writer with atomic replace; an unparsable ledger fails closed (section 7.2.9); checkpoints carry the ticket for audit | FR-DSP-12, FR-DSP-05, FR-INT-02 | Medium: integrity relies on OS access control (D-A-10), which does not separate the model's host tools from the runtime |
| T-T-11 | Approved skill or manifest | Content changes after approval, or the approval store is edited | Tampering | C-37 digests re-checked at plan time; store outside workspaces | FR-SEC-12 | Medium: the agent's shell shares the account |
| T-R-01 | Diagnostics | Rejected script paths, trust blocks and blocked model decisions leave no record | Repudiation | C-23 denial records with reason from C-13, C-11, C-06 | NFR-OBS-04 | Low; source 04 m-6; PRD A-15 |
| T-R-02 | AST-06 | A checkpoint is dropped silently by placeholder rejection, discarded child output or a missing component | Repudiation | C-15 visible rejection and distinct exit; C-14 child output to diagnostics; one warning rule in C-23 | FR-PER-04, FR-PER-10, FR-PER-11, NFR-REL-02 | Low; source 02 F-40, F-11, F-15 |
| T-R-03 | AST-06, dispatch | The model invokes a subagent without a runtime plan, so the cycle record does not reflect what ran | Repudiation | Ticket required by the complete phase; a completion without a valid ticket is rejected and logged; checkpoint carries the ticket | FR-DSP-12, FR-PER-01 | Medium: the runtime cannot see host calls it was not told about (ADR-18; PRD OQ-5, RK-18; DQ-1) |
| T-R-04 | AST-06, escalation | Escalations beyond one per task cannot be audited | Repudiation | Escalation count recorded per cycle (PRD A-9); C-06 refuses and logs a second escalation (PRD A-18) | FR-DSP-06 | Low; the analysis assigns the cap to the coordinator (03 R-37, 02 F-38) |
| T-I-01 | AST-01, working tree | Debug files holding the full prompt are written to the working tree or install root on every request | Information disclosure | C-23 debug off by default, one switch, diagnostics location only; CG-04 debug-off cleanliness test | FR-SEC-05, NFR-PRF-03, NFR-MNT-05 | Low; source 02 F-02 (P0) |
| T-I-02 | AST-01, version control | Prompt-bearing logs are committed by a blanket staging command | Information disclosure | C-21 creates the ignore rule; C-15 store-only persistence | FR-SEC-06 | Low; source 02 F-20 |
| T-I-03 | AST-01, temp location | Transcript snapshots accumulate in the user temp directory | Information disclosure | C-19 deletes its own snapshot after read | FR-PER-07 | Low; source 02 F-31 |
| T-I-04 | AST-02 | A provider credential read during refresh lands in a log, the catalog or a dump | Information disclosure | No credential fields in any schema (section 7); canary test in C-30 | NFR-SEC-02 | Low; 05 §4(c)4 [V] |
| T-I-05 | AST-01, curated log store | Secrets pasted into prompts persist verbatim in the store | Information disclosure | Store-only persistence, ignore rule, 30-day retention for transcripts | FR-SEC-06, FR-PER-08 | Medium: accepted by PNG-5 (03 NG5); window open (03 Q8) |
| T-I-06 | TB-7 | The telemetry endpoint is reachable from the network without authentication | Information disclosure | C-25 loopback by default, explicit opt-in for other bindings | FR-SEC-09 | Low; source 02 F-42 |
| T-I-07 | AST-02, diagnostics log | A helper script or other child prints an inherited provider credential, and its output lands in the diagnostics log | Information disclosure | C-14 removes the credential variables named in the provider configuration from every child's environment; canary test with an environment-printing script | NFR-SEC-02, FR-PER-10 | Low; credentials held under other names are not known to the runtime (PRD A-24) |
| T-I-08 | AST-01, diagnostics location | The per-user data area sits inside a repository (for example a tracked profile directory), so debug output becomes committable | Information disclosure | C-23 checks the resolved location is outside the workspace, the install root and any version-controlled directory; otherwise debug output stays off and one warning is emitted | FR-SEC-05, NFR-SEC-01 | Low |
| T-D-01 | TB-2 to TB-3 | A hung helper script, discovery call or evaluator blocks the request | Denial of service | C-14 timeout on every launch; C-13 30 s default | FR-SEC-03, FR-SEC-04, NFR-REL-04 | Low; source 02 F-21, F-30, F-44 |
| T-D-02 | TB-4 | A hook that outlives the host budget is killed mid-write and loses data | Denial of service | C-18 returns within 10 s (after-tool) or 5 s (before-tool); C-19 detached; atomic writes | FR-PER-09, NFR-PRF-02, NFR-REL-03 | Low; host enforcement of the budgets UNVERIFIED (02 F-10) |
| T-D-03 | Dispatch path | Unbounded or networked discovery, or recursive workspace walks, stall dispatch | Denial of service | C-12 catalog first, local bounded sources; C-07 bounded reads (one usage page, the knowledge index, at most five lessons) | FR-MDL-04, NFR-PRF-01, FR-PER-12 | Low; hub paging UNVERIFIED (02 F-30); source 02 F-26 |
| T-D-04 | AST-06, disk | Per-request files and logs grow without limit | Denial of service | No per-request files outside the store (C-23, C-19); diagnostics files bounded by rotation at the C-10 size bound (D-A-21); C-20 once a window is set | NFR-PRF-03, FR-PER-08 | Medium until the owner sets a retention window for the curated logs (PRD RK-15); Low for the diagnostics location |
| T-E-01 | TB-2 to TB-3 | A second code path runs scripts directly or relaxes the trust level for a call | Elevation of privilege | C-13 is the only path; trust level immutable; static scan and spawn instrumentation (C-31, C-30) | FR-SEC-02, NFR-MNT-05 | Low; source 02 F-01 (P0), 04 B-1 |
| T-E-02 | AST-04 | A misspelled, differently cased or empty trust level fails open | Elevation of privilege | C-13 normalizes once; unknown means strictest; exceptions deny | FR-SEC-07, NFR-SEC-01 | Low; source 02 F-27 |
| T-E-03 | TB-2 to TB-3 | Shell interpretation or execution-policy bypass flags widen what crafted arguments can do | Elevation of privilege | C-14 argument lists only; no bypass flag passed (CG-12) | FR-SEC-04 | Low; necessity of bypass flags UNVERIFIED (02 F-21) |
| T-E-04 | Score gate | The gate passes when the scorer is unavailable or the score form differs between paths | Elevation of privilege | C-09 fail-closed with error flag; canonical parser for every reader | FR-CTR-03, FR-CTR-06, NFR-SEC-01 | Low; source 02 F-39, F-24 |
| T-E-05 | C-03 role definitions | A read-only tool list is defeated by shell access | Elevation of privilege | Allow-lists declared and checked for presence (CG-21); C-13 never reads the requesting role, so helper scripts run under the same boundary for every role | FR-SEC-10 | Medium: shell commands a subagent runs through host tools bypass the runtime entirely; containment there depends on the host (05 §4(a)6 [V]; 06 §3 AD-5) |
| T-E-06 | TB-1 | Injected instructions make the coordinator skip a policy step or request a crafted script | Elevation of privilege | Every hard guarantee is in the runtime (ADR-01, ADR-03, ADR-09, ADR-08); 3-cycle cap | FR-SEC-02, FR-CTR-06, FR-MDL-03, FR-DSP-04, FR-DSP-05 | Medium: steps only the model performs remain model-dependent (PRD RK-7); handoff guardrail scope is [S] (05 §4(a)8) and not relied on |
| T-E-07 | AST-10 | CI runs with a default, over-privileged token | Elevation of privilege | C-29 read-only permissions declared per workflow; CG-14 | NFR-SEC-03 | Low; source 02 F-43 |
| T-E-08 | TB-3, evaluator | The follow-plan helper is resolved from the working directory, so a same-named file in an untrusted workspace would run | Elevation of privilege | C-22 resolves the helper from the install location; C-14 bounded launch | FR-PER-13, NFR-POR-02 | Low; the hijack angle is an inference from 02 F-44 (D-A-11) |
| T-E-09 | Install, hook interpreter | A planted interpreter earlier on the ambient search path runs the hook with the user's rights | Elevation of privilege | C-18 hook command names the interpreter by its configured trusted location; C-28 writes and verifies it; CG-20 decoy test | FR-SEC-11, FR-PKG-07 | Low; PRD A-20, RK-19; Copilot hook-command behaviour [U] (05 §2 C2) |
| T-E-10 | Discovered content | Injected instructions in skill or role text steer the coordinator or widen what runs | Elevation of privilege | Approval, tag-only ranking, no widening of roots or tools | FR-SEC-13, FR-SEC-14 | Medium: an approved skill body still reaches the subagent |
| T-E-11 | Client hooks | A hook crashes or times out and the client lets the call through | Elevation of privilege | Hooks are a second line only; ticket check at completion | FR-DSP-12, FR-HST-04 | Medium: the call itself is not prevented |
| T-E-12 | TB-1 | The agent sets the tier override without the user asking, for example on injected instructions | Elevation of privilege | Never applies to P0; one plan call only, never persisted; risk note in the result, diagnostics record and full-depth checkpoint | FR-MDL-03, FR-PER-01 | Medium: the runtime cannot verify that the user asked (PRD RK-7) |

Category notes: T-S-03 is kept as Spoofing because the output impersonates contract compliance; T-E-04 is kept as Elevation of privilege because a fail-open gate grants acceptance the output has not earned; the former denial-of-service row on temp cleanup is now T-T-09, since deleting an arbitrary file is an integrity breach first.

Totals: Spoofing 7, Tampering 11, Repudiation 4, Information disclosure 8, Denial of service 4, Elevation of privilege 12; 46 rows.

### 8.7 Fail-closed behaviour per enforced gate (NFR-SEC-01)

NFR-SEC-01 names four gates and four fault classes: a crash, missing configuration, unreadable configuration and an unknown setting. "Fail closed" means the gate produces its denial outcome below for each fault and never its allow outcome. Denial is always visible: a record through C-23 and a non-success result. Rows marked "design" extend the same rule to enforcement points this design adds.

| Gate | Owner | Allow outcome | Denial outcome | Crash inside the gate | Missing or unreadable configuration or input | Unknown setting or value | Release (PRD §8) |
|---|---|---|---|---|---|---|---|
| Trust check | C-13 | Script launched through C-14 | Nothing executes; denial record; request-failure status | Deny | Missing or unreadable trust configuration or allowed-root list: deny | Unknown, empty or misspelled trust level: strictest level; unknown file type: deny | R0 |
| Score gate | C-08 with C-09 | Acceptance status from the canonical score | Status fail (below threshold) with error flag and follow-up | Fail with error flag | Scorer unavailable, missing bands: fail with error flag | Score that parses to no value: fail with error flag (D-A-14) | R1 |
| Tier floor | C-11 | Model at or above the floor, or an applied override for P1 or P2 (section 6.4) | Blocked decision with reason; no dispatch | Blocked | Unreadable catalog or floor table: blocked for any task with a floor; a task without criticality has no floor and is unaffected (FR-MDL-02) | Unknown tier label on a catalog entry: entry treated as below every floor; unknown criticality value: rejected at intake by C-05 | R1 |
| Placeholder check | C-15 | Checkpoint appended | Record rejected; message through C-23; rejected-record exit status | Reject | Not applicable (no configuration) | Not applicable | R3 |
| Dispatch ticket (design) | C-06 with C-32 | Completion accepted | Rejected ticket; denial record; rejected-ticket status | Reject | Unreadable ledger: deny plan and completion | Unknown ticket: reject | R1 |
| Diagnostics location (design) | C-23 | Debug output written to the debug file | Debug output off; standard error only; one warning | Debug off | Location not resolvable: standard error only | Location inside a working tree, the install root or a version-controlled directory: debug off | R0 |

Gates are fail-closed; logging is not a gate. Logging paths (C-18, C-19, C-16) are non-blocking and self-reporting instead (NFR-REL-01): their faults produce a warning and "persistence skipped", never a blocked host action.

---

## 9. Deployment, Packaging, CI/Quality Gates and Test Strategy

### 9.1 Deployment view

```mermaid
flowchart TB
    subgraph ws["Developer workstation - Windows"]
        subgraph ide["VS Code with GitHub Copilot"]
            agentfiles["C-01, C-03 agent files<br/>C-02 policy tree"]
        end
        inst["Install location - one documented per-user layout<br/>runtime, hook entry, policy tree"]
        interp["Interpreter at configured trusted location"]
        wsp[("Workspace<br/>curated log store, version-control ignored")]
        udata[("Per-user data area<br/>model catalog, diagnostics log")]
        tmp[("User temp location<br/>per-run transcript snapshots")]
    end
    subgraph ci["Hosted CI"]
        win["Windows leg"]
        lin["Linux leg"]
        out[("Ignored output location<br/>release archive")]
    end
    repo[("Source repository<br/>no build artifact tracked")]
    repo --> win
    repo --> lin
    win -->|"C-26 package, C-27 validate"| out
    out -->|"C-28 install"| inst
    inst -->|"hook configuration"| ide
    ide -->|"runs gateway and hook"| interp
    interp --> inst
    inst --> wsp
    inst --> udata
    inst --> tmp
```

The install layout is one documented per-user location chosen by the installer (Assumption D-A-7); no in-source mirror exists by default (PRD A-Q1; ADR-21). Hook configuration and runtime locate components from their own location through C-22 (NFR-POR-02; 02 F-09, F-19, F-44). The hook configuration written by C-28 names the interpreter and runner by configured trusted location, never through the user's search path (FR-SEC-11; ADR-23); C-28 still verifies at install that the interpreter resolves (FR-PKG-07).

### 9.2 Packaging

| Rule | Design | Requirements | Lesson |
|---|---|---|---|
| Build artifacts untracked | Every archive and generated deployment file goes to an ignored output location; CG-08 fails if an archive becomes tracked; no tracked archive (Q5 answered) | FR-PKG-01 | 02 F-03 (P0); 03 Q5, PRD A-Q5 |
| Single canonical packager | C-26 is the only packager; its package definition is the only include list and is used by the installer too | FR-PKG-02 | 02 F-04; 06 §3 A-3 |
| Complete runtime | Required members include the hook entry, runner and logging component; an unpacked archive runs a request end to end on every OS leg; it runs the hook runner on Windows only (hooks are Windows-only, NFR-POR-01, Q2 answered) and on Linux the hook-runner files are checked for presence (CG-07) | FR-PKG-02 | 02 F-04 |
| Extra documents | Only what is needed to run (Q3 answered; more only if the owner lists it later) | FR-PKG-02 | 03 Q3, PRD A-Q3 |
| Exclusions | Bytecode caches, tests, generated and debug artifacts; matched per path component relative to the root | FR-PKG-03 | 02 F-05, F-06 |
| Failure exit | Non-zero on any copy or archive failure or missing required member | FR-PKG-04 | 02 F-06 |
| Case-insensitive file handling | Agent definition located case-insensitively; exactly one member matches case-insensitively; packaged member name stays stable; no two files differ only by case; Linux leg verifies; no rename (Q7 answered) | FR-PKG-05, NFR-POR-03 | 02 F-07; 04 B-2; 03 Q7 |
| Selectable output | Output location is a parameter so tests build into temporary directories | FR-PKG-05 | 04 M-7 |

### 9.3 Entrypoint policy (Q9 answered)

Owner answer (PRD A-Q9): the interpreter-based command-line program is the only supported entrypoint. No frozen executable is built while this answer stands (C-26); if one is built after a reversal, no documentation may prefer or require it until CG-16 is green on the Windows leg: a request in a temporary workspace, exactly one JSON document on standard output, an existing curated entry, correct child-process launching and bundled data in the frozen build (FR-PKG-08; 02 F-34). ADR-14.

### 9.4 Distribution (Q10 answered)

Owner answer (PRD A-Q10): the release archive is the supported distribution. If that answer is ever reversed, C-26 also produces distribution metadata that declares runtime dependencies and an interpreter floor equal to the tested floor, includes policy skills (with their embedded initial file content), uses unique top-level names and keeps lint tools in development dependencies; build metadata is never tracked; CG-18 installs it in a clean environment (FR-PKG-09; 02 F-35; 03 NG7). ADR-17.

### 9.5 CI quality gates

| Gate | What it enforces | Platform | Source |
|---|---|---|---|
| CG-01 Error-class lint | Syntax errors and undefined names block the build | Windows and Linux | NFR-MNT-04; 02 F-18; 04 M-1 |
| CG-02 Tests | Unit, component, contract and system tests | Windows and Linux for everything except hook tests; hook tests on Windows only (ADR-13, Q2 answered) | NFR-MNT-04, NFR-POR-01; 02 F-18 |
| CG-03 Hermeticity | Version-control status identical before and after the suite; discovery and network patched to raise | Windows and Linux | NFR-MNT-03; 02 F-36 |
| CG-04 P0 regression set | Named tests for traversal, rooted and drive-relative paths, link escapes, bad skill names, unknown trust levels, debug-off cleanliness; each fails when its control is removed | Windows and Linux | NFR-MNT-05; 02 F-01, F-02; 06 §3 AD-2 |
| CG-05 Index freshness | Fresh generation equals committed index by parsed comparison | Linux (line endings irrelevant by construction) | FR-SKL-04; 02 F-14; 04 B-3 |
| CG-06 Drift | Policy text equals C-10 for bands, classes, escalation list, allowed directories, tier floors | Linux | NFR-MNT-06; 02 F-12, F-23, F-38 |
| CG-07 Package smoke and validation | C-26 builds into a temporary location; C-27 asserts required members, non-empty index, one agent definition case-insensitively; the install operation (C-28) installs from the archive's package manifest into a temporary layout and exits non-zero when a manifest member is removed; the installed copy runs a request on both legs; it runs the hook runner on Windows and checks the hook-runner files are present on Linux | Windows and Linux (hook configuration and hook-runner execution Windows only) | FR-PKG-02 to FR-PKG-05, FR-PKG-07, NFR-POR-03; 02 F-04, F-07, F-18 |
| CG-08 No tracked build artifacts | Fails if an archive or build metadata is tracked | Linux | FR-PKG-01; 02 F-03, F-35 |
| CG-09 Documentation and links | Automated: links resolve in the install layout; named helper scripts exist or are marked placeholders; named agents are declared; no superseded document in the package. Manual (release documentation review checklist, recorded at each release): every behavioural claim cites an implementing requirement or is marked unimplemented; the release is blocked until the checklist is recorded | Linux (automated part); release review (manual part) | FR-SKL-06, NFR-MNT-07; 02 F-16, F-17, F-41 |
| CG-10 Skill frontmatter (PRD A-4; OQ-4 answered) | Name equals directory, description present | Linux | FR-SKL-03; 05 §4(b)1, (b)3 [V]; 06 §3 AD-1 |
| CG-11 Dependency graph | Runtime layer rules hold; zero import cycles | Linux | NFR-MNT-01; 02 F-15; 04 M-5 |
| CG-12 Launch scan | No shell-interpreted launch; every launch bounded; no execution-policy bypass flag; only C-13 launches helper scripts | Linux | FR-SEC-02, FR-SEC-04, NFR-REL-04; 02 F-01, F-21 |
| CG-13 Single root locator and single policy tree | One root-resolution component; one policy tree; one entry definition | Linux | NFR-MNT-02, FR-SKL-01, FR-SKL-02; 02 F-13, F-22, F-41 |
| CG-14 Workflow permissions | Read-only token declared; no idle scheduled job | Linux | NFR-SEC-03; 02 F-43 |
| CG-15 Dependency sets | Runtime set installed in the test job; runtime set holds no linter | Windows and Linux | NFR-MNT-08; 02 F-18, F-35 |
| CG-16 Frozen entrypoint smoke (conditional on Q9) | See section 9.3 | Windows | FR-PKG-08; 02 F-34 |
| CG-17 Install parity (conditional on Q1; not delivered by default) | Compares policy skills and agent definition; fails on an explicitly named missing target | Windows and Linux | FR-PKG-06; 02 F-08, F-19 |
| CG-18 Distribution install (conditional on Q10) | Clean install, import, policy skills present | Linux | FR-PKG-09; 02 F-35 |
| CG-19 Error-swallowing scan | Static analysis finds no broad error handler that neither re-raises nor emits a warning through C-23 | Linux | NFR-REL-02; 02 F-11, F-15 |
| CG-20 Hook program resolution | With a decoy interpreter and a decoy runner placed earlier on the search path, the hook runs the configured ones; with the configured location missing, the hook reports and runs nothing | Windows | FR-SEC-11; PRD A-20 |
| CG-21 Role allow-lists | Each subagent role definition declares an explicit tool allow-list; shell-capable entries are listed in the gate report for review. The trust-boundary tests run once per role and once with a permissive list and give identical results | Linux | FR-SEC-10; 05 §4(a)6 [V] |
| CG-22 Adapter contracts | Each adapter passes the shared suite over recorded payloads and deny forms; no client name outside C-33 | Windows and Linux | NFR-POR-06, FR-HST-02 |
| CG-23 Generated client files | Fresh generation equals committed files | Linux | FR-HST-03 |
| CG-24 Hostile content | Oversized, malformed, escaping and injected skill and manifest fixtures are rejected or inert; changed content loses approval | Windows and Linux | FR-SEC-12 to FR-SEC-14 |
| CG-25 Match determinism | Fixed fixtures give the documented order on every adapter | Linux | FR-SKL-11, FR-SKL-15 |

### 9.6 Test strategy

| Layer | Scope | Examples | Requirements |
|---|---|---|---|
| Unit (pure) | C-09 parser, C-10 values, C-13 path logic, C-11 tables, C-06 classification and ranking | 83, 83.0, "83", "83 over 100" all give 83; "x" gives no value; floor table P0 to P3 and none; override table of section 6.4, including P0 refused and a second plan without the flag blocked; tie order by agent name | FR-CTR-03, FR-MDL-02, FR-DSP-02, FR-DSP-09, FR-SEC-01 |
| Component | Stores in temporary directories; launcher with stub children; gate with fixtures | Forced mid-write failure leaves previous dedupe index; stub child error appears in diagnostics log; hung stub terminated at bound | FR-PER-05, FR-PER-10, NFR-REL-04 |
| Component (task ledger) | C-05, C-06 and C-32 across separate plan and complete processes | Completion without a ticket, with a never-issued, consumed or other-task ticket is rejected with one denial record; a fourth recorded clarifying question is rejected; plan with an open question issues no ticket; a review under the author's ticket is rejected; a second reconcile ticket is refused; a P0 architecture result is not accepted before review and reconcile; an unreadable ledger denies; two parallel writers lose no update | FR-INT-02, FR-DSP-05, FR-DSP-07, FR-DSP-12, NFR-SEC-01 |
| Component (diagnostics rotation) | C-23 with the size bound lowered in a fixture | Appends past the bound rotate the current file to its previous generation and drop the older one; the file count stays at the fixed set; with the lock held or the file kept open, appends still succeed and rotation happens at a later write | NFR-PRF-03, NFR-REL-01 |
| Fault injection (section 8.7) | Each gate with a crash, missing configuration, unreadable configuration and unknown setting | Every cell of the section 8.7 table yields its denial outcome | NFR-SEC-01, NFR-REL-01 |
| Contract | CLI document and exit statuses | One JSON document per class; distinct statuses for request failure and rejected record; UTF-8 under a legacy code page | FR-CLI-01 to FR-CLI-04 |
| System and smoke | Unpacked archive; hook with a stub runner that sleeps 30 s; request in all four classes | After-tool hook returns under 10 s, before-tool hook under 5 s (Windows leg); a further request after earlier ones creates no file outside the store and reads the same number of directories as the first request in a fresh workspace, counted after the detached runner exits, with debug off and again with debug on; a canary credential in the environment appears in no artifact after a request with an environment-printing helper script, a hook cycle and a refresh | FR-PER-09, NFR-PRF-02, NFR-PRF-03, NFR-SEC-02, FR-PKG-02 |
| Manual acceptance | Agent loads in each supported client; hook payload shape | Recorded check | NFR-POR-05 |

Hermetic rules (02 F-36; ADR-12): fixtures only in temporary directories; roots from the test's own location (02 F-09); host discovery and network patched to raise; explicit catalogs passed in; no assertion-free or tautological test; no tracked test artifact; CG-03 proves it on both legs.

Regression test per lesson: every AD-nn row in section 11.3 names the test layer that pins its lesson; P0 lessons have named tests in CG-04 (NFR-MNT-05). Windows leg (02 F-18): latent failures it exposes are fixed or marked with a linked issue, never hidden (PRD RK-8).

Acceptance: each requirement's acceptance criterion in PRD §5 and §6 is the test oracle; section 13 maps each requirement to the element that the test exercises.


### 9.7 Release checklist

CI gates (section 9.5) run on every change. The items below are manual, are recorded at each release in the release notes, and block the release until recorded.

| Item | Check | Gate or source | Requirements |
|---|---|---|---|
| R-CHK-1 Agent loads | The agent and instruction files load in VS Code with Copilot; the agent is listed and answers one request; the instruction files show no conflicting rule | Manual acceptance (section 9.6) | NFR-POR-05; PL-1 |
| R-CHK-2 Hook payload | One after-tool event (and a before-tool event once D-A-22 registers that hook) is captured and its shape compared with what C-19 expects (Windows) | Manual acceptance (section 9.6); DR-02 | FR-PER-16, NFR-POR-05 |
| R-CHK-3 Documentation review | Every behavioural claim in shipped documentation cites an implementing requirement or is marked unimplemented; no superseded document ships | CG-09 manual part | NFR-MNT-07, FR-SKL-06 |
| R-CHK-4 Gated answers | Each open question answered since the last release has its gated ADR moved to Accepted or Rejected, and its conditional gate (CG-16, CG-17, CG-18) enabled or left off accordingly | Sections 10, 12 | NFR-MNT-07 |
| R-CHK-5 CI green | Every section 9.5 gate passed on both legs for the release commit; any Windows-leg failure is fixed or linked to an issue (DR-10) | C-29 | NFR-MNT-04 |

---

## 10. Architecture Decisions

Format: ADR-nn | Title | Status | Context | Options considered | Decision | Consequences | Findings and requirements addressed. Statuses: Accepted; or "Proposed - gated on Qn" where the choice genuinely depends on an open question, with the default in force until answered.

### ADR-01 Policy-as-markdown with a thin enforced runtime

| Field | Content |
|---|---|
| Status | Accepted |
| Context | The earlier system put almost all behaviour in markdown and enforced little in code; the gaps became findings (02 F-28, F-29, F-38, F-41). The comparison calls policy-as-markdown a style difference aligned with host-side agents, and calls hard enforcement at a boundary the gap (06 G-10, G-1) |
| Options | (a) Code-defined orchestration engine (graph or state machine): deterministic, but a rewrite into a framework, ignored by 06 §3 I-1, PRD PNG-8. (b) Pure markdown: simplest authoring, but guarantees are skippable (PRD RK-7). (c) Markdown policy plus a thin runtime that enforces every hard guarantee and labels each rule (06 §3 A-1 adopt; 05 §4(a)3, (a)6 [V]) |
| Decision | (c). The enforced and guidance split is section 4.3. Adaptive model-selection prose is guidance at most (03 NG6), as the owner decided for Q12 (PRD A-Q12) |
| Consequences | Easier: authoring and host alignment. Harder: two artifacts must agree, so C-10 plus CG-06 drift tests are mandatory |
| Addresses | 02 F-28, F-29, F-38, F-41; 06 G-1, G-10; FR-MDL-07, NFR-SEC-01, NFR-MNT-06; PRD C-7 |

### ADR-02 Layered runtime with acyclic dependencies

| Field | Content |
|---|---|
| Status | Accepted |
| Context | A monolithic runtime mixed dispatch, trust, persistence and scoring, and runtime and logging imported each other (02 F-15; 04 M-5). Root discovery was reimplemented with different markers (02 F-22) |
| Options | (a) One module (fast start, repeats 02 F-15). (b) Microservice-style processes (isolation, but no scaling need; violates 05 §4(a)1 [V] start simple). (c) One process, four layers with acyclic dependencies, no dependency on a higher layer, and a single root locator |
| Decision | (c): layers 0 to 3 as in section 5.2; persistence never imports coordination; C-22 is the only root resolver; packaging is build tooling outside the runtime graph |
| Consequences | Easier: testing in isolation, CG-11 can prove acyclicity. Harder: entry points compose services explicitly |
| Addresses | 02 F-15, F-22 (avoided by design, a deliberate reversal of the 03 deferral, PRD A-22); 04 M-5; NFR-MNT-01, NFR-MNT-02; PNG-1 |

### ADR-03 Single Trust Gate for all script execution

| Field | Content |
|---|---|
| Status | Accepted |
| Context | Three direct execution paths bypassed the trust check, relaxed the trust level and used one interpreter for all types (02 F-01; 04 B-1); the check failed open (02 F-27); no timeouts (02 F-21) |
| Options | (a) Validate at each call site (duplicated, already failed). (b) Rely on role tool allow-lists (defeated by shell access, 05 §4(a)6 [V]). (c) One gate component that every path must call, with containment, normalized trust level, allowed roots, per-type interpreter and timeout (06 §3 A-1, AD-5) |
| Decision | (c) as C-13 with the flow in section 8.3; C-14 is the only launcher; CG-12 proves no other path |
| Consequences | Easier: one place to test (CG-04). Harder: fixtures must place scripts inside a skill directory (03 §8 risk) |
| Addresses | 02 F-01, F-21, F-27; 04 B-1; FR-SEC-01 to FR-SEC-04, FR-SEC-07, FR-SEC-08, FR-SEC-10, NFR-SEC-01, NFR-MNT-05 |

### ADR-04 Single JSON standard-output CLI contract

| Field | Content |
|---|---|
| Status | Accepted |
| Context | Standard output mixed diagnostics and JSON, and the exit status was always zero (02 F-25); rejected log records exited zero (02 F-40) |
| Options | (a) Keep human-readable output with JSON at the end (breaks strict parsing). (b) Structured output via a file (adds a path and a leak surface). (c) Exactly one JSON document on standard output, diagnostics on standard error and the diagnostics log, distinct exit-status classes |
| Decision | (c); schema per section 7.3; UTF-8 regardless of code page |
| Consequences | Easier: agent and tests parse output strictly. Harder: every component must use C-23, never print |
| Addresses | 02 F-25, F-40; FR-CLI-01 to FR-CLI-05, NFR-OBS-02 |

### ADR-05 Detached logging runner with visible failures

| Field | Content |
|---|---|
| Status | Accepted |
| Context | A long runner sat under a 10 s hook budget (02 F-10); the PRD also sets a 5 s budget for before-tool events (FR-PER-09, NFR-PRF-02, PRD C-3); children discarded output (02 F-11); temp transcripts stayed (02 F-31). Logging hooks should be non-blocking and self-reporting (05 §4(c)2 [V]) |
| Options | (a) Synchronous persistence in the hook (risks the budget). (b) Shorten the runner to fit the budget (truncation, rejected in 04 M-3). (c) Detached runner with a waiter thread to report exit codes (complexity, rejected in 04 M-4). (d) Detached runner whose output goes to the diagnostics log, hook returns immediately |
| Decision | (d) as C-18 and C-19; the runner deletes its own transcript snapshot; checkpoints are written synchronously by the gateway, outside the hook budget |
| Consequences | Easier: hook never blocks the host. Harder: the hook cannot report runner exit codes; visibility is through the diagnostics log only |
| Addresses | 02 F-10, F-11, F-31, F-15; 04 M-3, M-4; 06 §3 A-2; FR-PER-07, FR-PER-09, FR-PER-10, FR-PER-11, NFR-REL-01, NFR-PRF-02 |

### ADR-06 Single canonical packager and package definition

| Field | Content |
|---|---|
| Status | Accepted |
| Context | Four disagreeing include lists; neither of the two in-progress packagers included the hook components (02 F-04); bytecode shipped (02 F-05); substring exclusion emptied output and exited zero (02 F-06); a build archive was tracked (02 F-03); agent-file case (02 F-07) |
| Options | (a) Several packagers sharing a constant (still several tools). (b) Installer copies from the source tree directly (second list). (c) One packager and one package definition used by every archive and install path, output to an ignored location, validated by C-27 (06 §3 A-3) |
| Decision | (c) as C-26, C-27, C-28. C-26 writes the definition's required-member list into the archive as the package manifest; C-28 runs from the unpacked archive through the install operation of C-04 and installs exactly that manifest |
| Consequences | Easier: one place to change contents. Harder: the installer must consume the manifest, never its own list |
| Addresses | 02 F-03, F-04, F-05, F-06, F-07; 04 B-2, M-7; FR-PKG-01 to FR-PKG-05, FR-PKG-07, NFR-POR-03 |

### ADR-07 One canonical policy tree and one entry definition

| Field | Content |
|---|---|
| Status | Accepted |
| Context | Two policy trees each claimed authority (02 F-13); a stale divergent agent copy was shipped (02 F-41); the policy reloader watched a non-existent directory (02 F-33); docs referenced missing scripts and undeclared agents (02 F-16, F-17) |
| Options | (a) Keep a legacy tree with a deprecation header (still two trees). (b) Generate policy text from code (loses authoring simplicity, ADR-01). (c) One tree, one entry definition, no external authority pointers, load at session start, checks in CI |
| Decision | (c) as C-01, C-02 with CG-09, CG-13; no hot-reload is advertised (FR-SKL-07) |
| Consequences | Easier: one source of truth. Harder: policy edits require index regeneration (CG-05) |
| Addresses | 02 F-13, F-16, F-17, F-33, F-41 (F-13 and F-33 addressed now, a deliberate reversal of the 03 deferral, PRD A-22); 06 §3 A-4; FR-SKL-01, FR-SKL-02, FR-SKL-06, FR-SKL-07, NFR-MNT-07 |

### ADR-08 Model resolution is precedence plus tier floor, no adaptive weighting

| Field | Content |
|---|---|
| Status | Accepted, including the guidance label for any adaptive prose (Q12 answered by the owner, PRD A-Q12) |
| Context | The tier floor was documented but not enforced (02 F-28); adaptive weighting was documented but not implemented (02 F-29); explicit model precedence is a best practice (05 §4(a)7 [V]) |
| Options | (a) Implement adaptive telemetry-weighted scoring (excluded by 03 NG6, PNG-6). (b) Precedence only (repeats 02 F-28). (c) Deterministic precedence chain plus tier floor from explicit minimum tier or criticality, blocked decision when unmet |
| Decision | (c) per section 6.4; precedence levels Assumption D-A-4; fallback rule D-A-5; one-cycle override for criticality P1 and P2 (owner decision 2026-12-29; D-A-23, D-A-24, D-A-25) |
| Consequences | Easier: deterministic, testable table. Harder: higher model cost for criticality P0 to P2 (PRD RK-10, intended). The floor for P1 and P2 is only as strong as the agent's honest use of the override flag (T-E-12) |
| Addresses | 02 F-28, F-29; 03 R-30, NG6, Q12; FR-MDL-01 to FR-MDL-03, FR-MDL-06, FR-MDL-07, FR-INT-03 |

### ADR-09 Canonical score parser and fail-closed gate

| Field | Content |
|---|---|
| Status | Accepted |
| Context | The score had two stored forms and the gate parsed only one, so it never fired; one reader crashed on the other form (02 F-24); the gate passed when the scorer was unavailable (02 F-39); thresholds were copied in many places (02 F-12) |
| Options | (a) Accept both stored forms indefinitely with ad hoc readers (repeats 02 F-24). (b) Store text and parse on read everywhere (more readers, more drift). (c) Store one canonical integer, one parser for every reader that accepts all input forms and never raises, bands defined once, fail closed on scorer absence or malformed input |
| Decision | (c) as C-09 with C-10 and C-08 |
| Consequences | Easier: the gate always fires. Harder: grading is model judgement (PRD RK-6), mitigated by independent review and the 4-condition gate |
| Addresses | 02 F-12, F-24, F-39; 03 R-28; FR-CTR-03 to FR-CTR-07, NFR-SEC-01, NFR-OBS-01 |

### ADR-10 Shared Policy Values as the single runtime definition

| Field | Content |
|---|---|
| Status | Accepted |
| Context | Dispatch classes drifted between prose and code (02 F-23); escalation criteria in code exceeded policy (02 F-38); thresholds duplicated (02 F-12); allowed directories differed (02 F-27) |
| Options | (a) Parse values from policy text at runtime (couples runtime to prose formatting). (b) Constants scattered per module (repeats the lesson). (c) One read-only values component consumed by all runtime code, with tests comparing it to policy text |
| Decision | (c) as C-10 with CG-06 |
| Consequences | Easier: one change point. Harder: a policy-value change touches text and C-10 together, by design |
| Addresses | 02 F-12, F-23, F-27, F-38; FR-CTR-04, FR-DSP-02, FR-DSP-06, FR-SEC-08, NFR-MNT-06 |

### ADR-11 Persisted catalog first, bounded discovery

| Field | Content |
|---|---|
| Status | Accepted |
| Context | Network and unbounded discovery ran on the dispatch path; one local tool call had no timeout (02 F-30, F-21) |
| Options | (a) Discover on every dispatch (latency, network, host-dependent tests). (b) Persisted catalog only, failing without it (fragile first run). (c) Persisted catalog first; without it, local sources only, each bounded by 30 s; full discovery only in explicit refresh |
| Decision | (c) as C-12 |
| Consequences | Easier: dispatch is offline and fast. Harder: models only providers list are missed until refresh (PRD RK-11) |
| Addresses | 02 F-21, F-30; FR-MDL-04, FR-MDL-05, NFR-PRF-01, NFR-REL-04 |

### ADR-12 Hermetic test harness

| Field | Content |
|---|---|
| Status | Accepted |
| Context | Tests wrote into the source tree, depended on the host and some asserted nothing; the earlier suite was never run for that reason (02 F-36, F-09; 07) |
| Options | (a) Run tests in a disposable checkout only (hides the problem). (b) Mark host-dependent tests as skipped (loses coverage). (c) Temporary-directory fixtures, roots from own location, discovery and network patched to raise, version-control status check in CI |
| Decision | (c) as C-30 with CG-03 and CG-04 |
| Consequences | Easier: every other requirement is verifiable. Harder: explicit fixtures and catalogs in every test |
| Addresses | 02 F-09, F-36; 06 §3 AD-2; NFR-MNT-03, NFR-MNT-05 |

### ADR-13 Platform stance: Windows-only hooks

| Field | Content |
|---|---|
| Status | Accepted (Q2 answered by the owner, PRD A-Q2: Windows only, documented). Multi-client support reopens the question as PRD OQ-8 |
| Context | Hooks depend on a Windows shell wrapper and an interpreter on the path (02 F-10); cross-platform hooks are a non-goal unless Q2 says yes (03 NG4) |
| Options | (a) Portable hooks now (reopens NG4; no demand evidenced). (b) Windows-only hooks, documented, with a Linux CI leg for everything that is not a hook (06 §3 I-7). (c) No hooks, logging only from the gateway (loses after-tool telemetry and transcripts) |
| Decision | (b), per the owner's answer to Q2. If that answer is ever reversed, C-18 gains a second launcher variant and CG-02 runs hook tests on Linux |
| Consequences | Easier: one hook shell to test. Harder: non-Windows users get no hook logging |
| Addresses | 02 F-10, F-18; 03 NG4, Q2; NFR-POR-01, FR-PKG-07 |

### ADR-14 Entrypoint: interpreter-based program first

| Field | Content |
|---|---|
| Status | Accepted (Q9 answered by the owner, PRD A-Q9) |
| Context | A frozen executable was made the required entrypoint without a smoke test, while children were launched in a way a frozen build likely breaks (02 F-34, UNVERIFIED) |
| Options | (a) Frozen executable preferred now (untested). (b) Interpreter-based program only, no frozen build. (c) Interpreter-based program primary; frozen build allowed but never preferred until CG-16 is green |
| Decision | (c) |
| Consequences | Easier: one supported path. Harder: users need an interpreter (PRD D-2); for the hook it must sit at the configured trusted location, verified by C-28 |
| Addresses | 02 F-34; 03 Q9; FR-PKG-08 |

### ADR-15 Dispatch status semantics

| Field | Content |
|---|---|
| Status | Accepted (Q11 answered by the owner, PRD A-Q11) |
| Context | Aggregate status said success when every subagent failed; the concurrent winner was nondeterministic; a sequential plan continued after a failed step (02 F-37, UNVERIFIED at runtime) |
| Options | (a) Always success with per-item details (callers miss total failure). (b) Derive failure, partial or success from results; rank failures last; ties by agent name; failed sequential step reflected in status |
| Decision | (b) as the default in C-06. If the owner answers otherwise, only the derivation rule in C-06 changes; ranking stays deterministic |
| Consequences | Easier: callers can trust the status. Harder: a behaviour change for any caller expecting constant success |
| Addresses | 02 F-37; 03 Q11; FR-DSP-09, FR-DSP-10 |

### ADR-16 Retention

| Field | Content |
|---|---|
| Status | Accepted (Q8 answered by the owner, PRD A-Q8). Updated 2026-12-29: the owner set 30 days for transcripts |
| Context | Curated logs and transcripts were never pruned while documentation said they should be (02 F-31, F-41) |
| Options | (a) Pick a window now (invents a value). (b) Automatic pruning on every run once set (side effect on the hot path). (c) Pruner by explicit operation; inactive until the owner sets a window; documentation says so |
| Decision | (c) as C-20 |
| Consequences | Easier: no invented number; no surprise deletion. Harder: curated logs grow until the owner sets a window (PRD RK-15) |
| Addresses | 02 F-31, F-41; 03 Q8; FR-PER-08 |

### ADR-17 Distribution form

| Field | Content |
|---|---|
| Status | Accepted (Q10 answered by the owner, PRD A-Q10) |
| Context | A package distribution shipped generic top-level names, no declared dependencies and no policy content; build metadata was tracked (02 F-35) |
| Options | (a) Package distribution as the primary form now (03 NG7 defers it). (b) Release archive only. (c) Archive primary; distribution metadata produced by C-26 from the same package definition only if Q10 is yes |
| Decision | (c) |
| Consequences | Easier: one supported install path. Harder: no package-manager install |
| Addresses | 02 F-35; 03 NG7, Q10; FR-PKG-09, NFR-MNT-08 |

### ADR-18 Dispatch enforcement point

| Field | Content |
|---|---|
| Status | Accepted for the ticket design. The hook-enforced variant is Proposed - gated on DQ-1 |
| Context | Subagent invocation is performed by the host (D-A-1), so the runtime cannot physically stop the model from calling a subagent; hooks are fail-open by default in a comparable host (05 §4(c)2 [V]); Copilot hook details are [U] (05 §2 C2) |
| Options | (a) Trust the model to call the runtime (repeats 06 G-1). (b) A before-tool enforcement hook that denies subagent calls without a valid ticket (strong, but depends on unverified host semantics). (c) Runtime-minted dispatch ticket required by the complete phase; handoffs without a ticket are rejected and recorded; checkpoints carry the ticket |
| Decision | (c) now, with random single-use tickets recorded in the task ledger (ADR-24, section 6.1); (b) added if DQ-1 confirms the host can deny a subagent call, in which case the hook fails closed (NFR-REL-01) |
| Consequences | Easier: no dependency on unverified host behaviour. Harder: unplanned host calls are detected only when results are submitted (residual T-R-03) |
| Addresses | 06 G-1; FR-DSP-12; PRD A-17, OQ-5, RK-7, RK-18; FR-PER-01, NFR-REL-01 |

### ADR-19 Atomic persistence and one lock facility

| Field | Content |
|---|---|
| Status | Accepted (curated-append locking gated on the PRD A-8 evidence test) |
| Context | Unlocked appends, non-atomic read-modify-write, a broken platform-specific fallback lock and unclosed connections (02 F-32) |
| Options | (a) Platform-specific lock with fallback (repeats the defect). (b) Database for everything (new dependency, no evidenced need). (c) Atomic replace for read-modify-write stores; one declared cross-platform lock facility for multi-writer stores; append locking only if concurrency is shown |
| Decision | (c) |
| Consequences | Easier: crash leaves prior state. Harder: one runtime dependency (PRD D-3) |
| Addresses | 02 F-32; FR-PER-05, FR-PER-06, NFR-REL-03, NFR-MNT-04 |

### ADR-20 Skill index: explicit, metadata-only, parsed comparison

| Field | Content |
|---|---|
| Status | Accepted: metadata only (Q4 answered by the owner, PRD A-Q4). Embedding full text needs a new decision if a consumer appears |
| Context | The index embedded full text, was rewritten on import and its freshness was unchecked; byte comparison would fail on line endings (02 F-14; 04 B-3) |
| Options | (a) No committed index (consumers generate). (b) Committed index regenerated on import (side effect). (c) Committed metadata-only index generated by an explicit operation, freshness checked by parsed comparison |
| Decision | (c) as C-24 with CG-05 |
| Consequences | Easier: small diffs, deterministic. Harder: contributors must run the generator |
| Addresses | 02 F-14 (second half addressed now, a deliberate reversal of the 03 deferral, PRD A-22); 04 B-3; 03 Q4; FR-SKL-04, FR-SKL-05, NFR-POR-04 |

### ADR-21 Single install layout, no in-source mirror

| Field | Content |
|---|---|
| Status | Accepted (Q1 answered by the owner, PRD A-Q1) |
| Context | Support for an in-source mirror was never decided; a parity check passed vacuously and ran nowhere; tests and helpers assumed a nested layout (02 F-08, F-09, F-19, F-44) |
| Options | (a) Support a mirror with a parity gate (05 §4(b)7 [U]: not standard practice). (b) One source tree and one install layout; every component locates others from its own location; no parity check |
| Decision | (b). If the Q1 answer is ever reversed, CG-17 is delivered and fails on a named missing target |
| Consequences | Easier: no layout assumptions in tests. Harder: none known |
| Addresses | 02 F-08, F-09, F-19, F-44; 03 Q1; FR-PKG-06, NFR-POR-02, FR-PER-13 |

### ADR-22 Diagnostics channel and debug output

| Field | Content |
|---|---|
| Status | Accepted |
| Context | Six kinds of prompt-bearing debug files were written to the working tree on every request with errors swallowed (02 F-02); no redaction existed (02 F-20) |
| Options | (a) Keep dumps but ignore them in version control (still leaks to disk). (b) Redaction engine (excluded, PNG-5). (c) No dumps by default; one switch; dumps only in the per-user diagnostics location; all diagnostics through one channel |
| Decision | (c) as C-23, with a fixed set of append-only diagnostics files (one log and one debug file, each rotated at the size bound to one previous generation) and a start-up check that the location is outside every working tree, the install root and version control (section 7.2.8) |
| Consequences | Easier: zero new files outside the store per request, with debug off or on (NFR-PRF-03). Harder: debugging needs the switch; rotation at the size bound drops the oldest diagnostics and debug records (D-A-21) |
| Addresses | 02 F-02, F-20; FR-SEC-05, NFR-PRF-03, NFR-OBS-02, NFR-OBS-04, NFR-REL-02 |

### ADR-23 Hook interpreter and runner resolved from a configured trusted location

| Field | Content |
|---|---|
| Status | Accepted |
| Context | Hook commands that name an interpreter by bare name are resolved through the ambient search path, so a decoy earlier on the path would run with the user's rights (PRD RK-19; T-T-08, T-E-09). Hooks run on Windows only (Q2, ADR-13); the hook budget context is 02 F-10. A comparable host recommends the exec form for hook commands to avoid shell injection (05 §4(c)4 [V]); the Copilot hook details are [U] (05 §2 C2) |
| Options | (a) Ambient search path (simple, hijackable). (b) Absolute interpreter and runner location written into the hook configuration by the installer from a configured trusted location. (c) A wrapper launcher that searches for the interpreter at run time (one more program, same search problem) |
| Decision | (b) as C-28 writing the configuration and C-18 using it, in exec form where the host supports it; a missing configured location is reported to the diagnostics log and nothing runs (FR-SEC-11 acceptance) |
| Consequences | Easier: no dependency on the user's search path. Harder: moving the interpreter requires re-running the installer |
| Addresses | FR-SEC-11; PRD A-20, RK-19; 02 F-10; 05 §4(c)4 [V]; Copilot hook semantics [U]; CG-20 |

### ADR-24 Task ledger for cross-invocation coordination state

| Field | Content |
|---|---|
| Status | Accepted |
| Context | Plan and complete are separate processes (D-A-3). The ticket check (FR-DSP-12), the 3-cycle budget (FR-DSP-05), the escalation count (FR-DSP-06), "no dispatch before answers" (FR-INT-02) and review and reconcile tracking (FR-DSP-07) all need state that outlives one process. Without a defined store these rules could only be checked against what the agent re-sends, which the agent controls (06 G-1) |
| Options | (a) Agent re-sends the state in each call (no enforcement: the model controls it). (b) Signed stateless tickets (needs a key store and still cannot count cycles or questions). (c) One per-workspace ledger document, owned by one component, atomic replace under the one lock facility, failing closed when unreadable |
| Decision | (c) as C-32, stored in the curated log store (section 7.2.9) |
| Consequences | Easier: every cross-invocation rule has one enforcement point and one test fixture. Harder: an unreadable ledger blocks dispatch in that workspace until the owner repairs it (DR-12); the ledger is one more file under the lock facility |
| Addresses | 06 G-1; FR-INT-02, FR-DSP-05, FR-DSP-06, FR-DSP-07, FR-DSP-12, NFR-SEC-01, NFR-REL-03; PRD A-9, A-17, A-18 |

### ADR-25 Client adapters around a client-neutral core

| Field | Content |
|---|---|
| Status | Proposed - gated on OQ-7 to OQ-9 |
| Context | Clients differ in formats, precedence, hooks and failure behaviour (PRD Appendix B) |
| Options | (a) One build per client (drifts). (b) Rely on shared folders such as AGENTS.md and .agents/skills (not read by all clients, no enforcement). (c) Neutral canonical source plus adapters with descriptors |
| Decision | (c) as C-33 |
| Consequences | Easier: one core. Harder: each adapter needs fixtures and re-verification as clients change |
| Addresses | FR-HST-01 to FR-HST-07, NFR-POR-06 |

### ADR-26 Capability-based gates and a role registry

| Field | Content |
|---|---|
| Status | Proposed - gated on OQ-11 |
| Context | Gates in v1.0 named the three subagents |
| Options | (a) Add names to code per role. (b) Roles without gates. (c) Declarative manifests with gates keyed on capability |
| Decision | (c) as C-34. Supersedes the fixed-three rationale of D-A-17; the separate-invocation rule stays |
| Consequences | Easier: roles are data. Harder: each role needs a contract and rubric |
| Addresses | FR-ROL-01 to FR-ROL-07 |

### ADR-27 Policy skills and capability skills are separate

| Field | Content |
|---|---|
| Status | Accepted in this draft |
| Context | ADR-07 requires one policy tree; discovery brings in many other skills |
| Options | (a) One merged tree. (b) Policy stays bundled and single; discovered skills can never set policy |
| Decision | (b) |
| Consequences | Easier: ADR-07 and CG-13 stand. Harder: two indexes |
| Addresses | FR-SKL-01, FR-SKL-02, FR-SKL-09, FR-SKL-10 |

### ADR-28 Approval pinned to content digest

| Field | Content |
|---|---|
| Status | Proposed - gated on OQ-10 |
| Context | A cloned repository controls workspace folders; skill text can carry instructions |
| Options | (a) Trust discovered content. (b) Bundled only (fails the request). (c) Per-item approval bound to a digest, stored per user |
| Decision | (c) as C-37 |
| Consequences | Easier: changes are noticed. Harder: users re-approve updates. Residual: the agent's shell shares the user account |
| Addresses | FR-ROL-06, FR-SEC-12 to FR-SEC-14 |

### ADR-29 The runtime ranks skills from tags

| Field | Content |
|---|---|
| Status | Accepted in this draft |
| Context | In v1.0 the model chose a skill and the runtime only recorded it, so FR-DSP-11 could not be tested |
| Options | (a) Model ranks from descriptions (not repeatable, injectable). (b) Embedding search (new dependency). (c) Deterministic filter and order over tags |
| Decision | (c) as C-36 |
| Consequences | Easier: same result on every client. Harder: skills need tags |
| Addresses | FR-DSP-11, FR-SKL-11 to FR-SKL-14 |

ADR count: 29.

---

## 11. Risks and Technical Debt Avoided

### 11.1 P0 coverage

| P0 lesson | Design elements | Requirements | Gate or test |
|---|---|---|---|
| 02 F-01 script runner escaped its skill and bypassed the trust check | C-13 Trust Gate, C-14 launcher, ADR-03, section 8.3 | FR-SEC-01, FR-SEC-02, FR-SEC-03, NFR-MNT-05 | CG-04, CG-12; T-T-01, T-E-01 |
| 02 F-02 prompt-bearing debug files in the working tree | C-23 Diagnostics Channel, ADR-22, section 8.4 | FR-SEC-05, NFR-PRF-03 | CG-04 debug-off cleanliness; T-I-01 |
| 02 F-03 tracked build archive | C-26 Canonical Packager, ignored output location, ADR-06, section 9.2 | FR-PKG-01 | CG-08; T-T-05 |

### 11.2 Design risks

| DR-nn | Risk | Mitigation | Source |
|---|---|---|---|
| DR-01 | Steps only the model performs (normalization quality, class choice, whether it calls the runtime) remain skippable | Ticket design (FR-DSP-12, ADR-18); hard guarantees in runtime (ADR-01); DQ-1 | PRD RK-7, RK-18, OQ-5; 06 G-1 |
| DR-02 | Host payload and agent-file details are [S] or [U] | Structured-field preference, untrusted payload handling, manual check | 05 §2 C2; PRD RK-13; NFR-POR-05 |
| DR-03 | The host may kill hooks at 10 s (UNVERIFIED) | Hook never waits; atomic writes | 02 F-10; PRD RK-1 |
| DR-04 | Fail-closed controls deny legitimate work on misconfiguration | Package root is an allowed root; denial reasons recorded | PRD RK-12; 03 §8 |
| DR-05 | Rubric grades are model judgement | 4-condition gate | 02 F-39; PRD RK-6 |
| DR-06 | Two artifacts (policy text and C-10) must agree | CG-06 drift tests | ADR-01, ADR-10 |
| DR-07 | Tier floor raises cost | Intended; no default criticality | PRD RK-10; FR-INT-03 |
| DR-08 | No window for curated logs means growth | Stated openly; Q8 | PRD RK-15 |
| DR-09 | Lessons come from one implementation whose tests never ran | Every lesson pinned by a test (section 11.3) | 07; PRD RK-14 |
| DR-10 | Windows leg exposes latent failures on first run | Fix or link an issue; never hide | PRD RK-8 |
| DR-11 | Interpreter or runner hijack through the search path | Now covered by FR-SEC-11: configured trusted location (ADR-23), decoy test CG-20; formerly DQ-2 | PRD RK-19, A-20; T-T-08, T-E-09 |
| DR-12 | An unreadable task ledger blocks all planning and completion in that workspace (fail closed) | Warning names the file; atomic replace makes corruption by a crash unlikely; recovery is a documented owner action (move the file aside, which ends open tasks and restarts their budgets) | ADR-24; NFR-SEC-01 |

### 11.3 Avoided debt

| AD-nn | Old-project lesson category | Findings | Design rule that prevents it | Test layer |
|---|---|---|---|---|
| AD-01 | Enforcement bypass at the script boundary | F-01, F-21, F-27 | One Trust Gate, fail-closed trust level, allowed roots from fixed sources, bounded launcher (ADR-03) | Unit and component, CG-04, CG-12 |
| AD-02 | Prompt leakage and resource leaks | F-02, F-20, F-31, F-42 | No debug dumps by default, store-only persistence, snapshot deletion, loopback endpoint (ADR-22, ADR-05) | System, CG-04 |
| AD-03 | Build outputs and metadata in version control | F-03, F-35 | Ignored output location, untracked build metadata (ADR-06, ADR-17) | CG-08 |
| AD-04 | Multiple disagreeing packagers (neither of the two in-progress packagers included the hooks) and exclusion bugs | F-04, F-05, F-06 (F-06 UNVERIFIED at runtime) | One packager and definition, per-component exclusion, non-zero exit (ADR-06) | CG-07 |
| AD-05 | Filename-case dependence | F-07 | Case-insensitive lookup, stable member name, Linux leg, no rename (Q7 answered) | CG-07 |
| AD-06 | Undecided layouts and vacuous parity checks | F-08, F-09, F-19, F-44 | One install layout, location from own position, parity only if Q1 (ADR-21) | Component, CG-17 conditional |
| AD-07 | Hooks over budget and silent child failures | F-10, F-11, F-40 | Detached runner, output to diagnostics, visible rejection (ADR-05, ADR-04) | System and component |
| AD-08 | Duplicated policy values and drift | F-12, F-23, F-38 | Shared Policy Values plus drift tests (ADR-10) | CG-06 |
| AD-09 | Two policy trees and stale copies | F-13, F-41 | One tree, one entry definition (ADR-07); F-13 addressed now, a deliberate reversal of the 03 deferral (PRD A-22) | CG-13 |
| AD-10 | Generated index with side effects and no freshness check | F-14 | Explicit generation, metadata only, parsed comparison (ADR-20); second half of F-14 addressed now, a deliberate reversal of the 03 deferral (PRD A-22) | CG-05 |
| AD-11 | Monolith, import cycles, duplicate root discovery, silent import fallbacks | F-15, F-22 | Avoided by design, a deliberate reversal of the 03 deferral (PRD A-22): layered modules, single root locator, one-warning rule (ADR-02) | CG-11, CG-13 |
| AD-12 | Documentation describing absent behaviour | F-16, F-17, F-33, F-41 | Link and reference check, unmarked-claim check, no hot-reload claim (ADR-07); F-33 addressed now, a deliberate reversal of the 03 deferral (PRD A-22) | CG-09 |
| AD-13 | Weak CI | F-18, F-43 | Windows and Linux legs, blocking error-class lint, dependency sets, read-only token (section 9.5) | CG-01, CG-14, CG-15 |
| AD-14 | Broken data contracts in scoring and CLI | F-24, F-25, F-39 | Canonical parser, fail-closed gate, JSON-only output (ADR-09, ADR-04) | Unit and contract |
| AD-15 | Telemetry inflated by recursive historical scans; test scaffolding in production | F-26 | One usage-page read, request-only derivation (C-07) | Component with nested-log fixture |
| AD-16 | Documented but unenforced model policy | F-28, F-29 | Tier floor with blocked decision; enforced and guidance labels (ADR-08) | Unit table |
| AD-17 | Network discovery on the hot path | F-30 | Catalog first, bounded local sources (ADR-11) | Component with network patched to raise |
| AD-18 | Non-atomic and unlocked persistence | F-32 | Atomic replace, one lock facility (ADR-19) | Component fault injection |
| AD-19 | Untested frozen entrypoint | F-34 | Smoke gate before preference (ADR-14) | CG-16 conditional |
| AD-20 | Non-hermetic tests | F-36 | Hermetic harness (ADR-12) | CG-03 |
| AD-21 | Misleading aggregate status and nondeterministic winner | F-37 | Derived status, deterministic ranking (ADR-15) | Unit |

Coverage check: F-01 to F-44 each appear in this table (F-01 to F-44 inclusive, 44 of 44) and in section 13 through their requirements.

---

## 12. Open Questions and Assumptions

### 12.1 Open questions Q1 to Q12 (all answered by the owner except Q6, which is informational)

| Q | Topic | Design default (assumption) | What changes if the answer differs |
|---|---|---|---|
| Q1 | In-source mirror of an installed copy (answered) | No mirror; one install layout (PRD A-Q1); ADR-21 | CG-17 delivered; C-31 link style may change |
| Q2 | Hooks on non-Windows hosts (answered) | Windows only (PRD A-Q2); ADR-13 | C-18 second launcher variant; hook tests on Linux leg; NG4 reopened |
| Q3 | Extra documents in the package (answered) | Only what is needed to run (PRD A-Q3) | Package definition required-member list grows; CG-07 list updated |
| Q4 | Consumers of full text in the index (answered) | Metadata only (PRD A-Q4); ADR-20 | C-24 adds an embedding mode; CG-05 compares it |
| Q5 | Tracked build archive intended (answered) | No tracked archive (PRD A-Q5) | CG-08 exempts the documented archive; FR-PKG-01 form changes |
| Q6 | Extra deployment helpers | Not applicable: one packager (ADR-06) | None |
| Q7 | Required agent-file case in VS Code (answered) | No rename; case-insensitive lookup (PRD A-Q7) | A rename becomes possible; C-27 member name updated |
| Q8 | Retention window (answered: 30 days for transcripts; none for curated logs) | Curated logs inactive, stated openly (PRD A-Q8); ADR-16 | C-20 prunes by the window |
| Q9 | Frozen executable supported (answered) | Interpreter-based primary (PRD A-Q9); ADR-14 | CG-16 required; frozen child-launch handling in C-14 |
| Q10 | Package distribution supported (answered) | Archive only (PRD A-Q10); ADR-17 | C-26 emits metadata; CG-18 active |
| Q11 | Aggregate dispatch status semantics (answered) | Derived from results (PRD A-Q11); ADR-15 | C-06 derivation rule changes |
| Q12 | Adaptive scoring for model or runtime (answered) | Guidance label at most; no implementation (PRD A-Q12); ADR-08 | Policy wording only, unless the owner also lifts PNG-6 |

PRD open questions OQ-1 to OQ-6 (all answered by the owner on 2026-12-24: OQ-1, OQ-2 and OQ-5 as PRD A-OQ1, A-OQ2 and A-17; OQ-3, OQ-4 and OQ-6 by confirming PRD A-1, A-4 and A-11):

| OQ | Topic | Design default (assumption) | What changes if the answer differs |
|---|---|---|---|
| OQ-1 | Definition of "complex feature" (answered) | Intake flag set by model judgement against PRD A-OQ1 (C-05); C-06 applies the hard stop only to flagged work | C-05 gains a rule; C-06 hard-stop trigger and its test change |
| OQ-2 | The 4 acceptance gate conditions (answered) | Score alone never accepts (C-08 fail-closed); the 4 conditions of PRD A-OQ2 apply | C-08 condition list, section 6.5 and CG-06 drift test |
| OQ-3 | Meaning of the direct class (answered) | D-A-9: direct and single-agent classes share mechanics (PRD A-1) | C-06 class handling and logging level |
| OQ-4 | Agent Skills layout as target (answered: yes) | PRD A-4; CG-10 enabled | C-01 layout and C-27 member list |
| OQ-5 | Who invokes subagents (answered: the host) | D-A-1: the host invokes, the runtime is cycle authority with tickets (FR-DSP-12, ADR-18) | If the runtime can invoke (DQ-3), tickets become internal and T-R-03 residual drops |
| OQ-6 | Scope of the style policy (answered) | Code-comment and markdown conventions (PRD A-11); C-02 carries the policy text only | C-02 scope and its check |

### 12.2 UNVERIFIED claims and evidence-tagged items

| Claim | Source | Design treatment |
|---|---|---|
| Attacker control of script and skill inputs | 02 F-01 | Inputs treated as untrusted (C-13, D-A-12) |
| Host kills hooks at 10 s | 02 F-10 | Hook never waits (ADR-05) |
| Host enforcement of the 5 s before-tool budget | PRD C-3, FR-PER-09, NFR-PRF-02 | Treated as a hard limit; the before-tool path does no persistence (C-18, section 6.3) |
| Substring exclusion emptied the package output | 02 F-06 (Not executed; UNVERIFIED at runtime) | Per-component exclusion and non-zero exit tested regardless (ADR-06, CG-07) |
| Hook payload shape | Claude Code [V] (05 §4(c)1); Copilot [U] (05 §2 C2) | Structured fields used only when the verified shape provides them, else the transcript snapshot (FR-PER-16, C-19) |
| Frozen executable child-process behaviour | 02 F-34; 07 | Smoke gate (ADR-14) |
| Unbounded hub paging during discovery | 02 F-30; 07 | Bounded regardless (ADR-11) |
| Real concurrent writers to curated logs | 02 F-32; 07 | Append locking gated on PRD A-8 test (ADR-19) |
| Dropped records from strict placeholder checks | 02 F-40; 07 | Rejection made visible either way (C-15) |
| Caller impact of dispatch status | 02 F-37; 07 | Q11 answered (ADR-15) |
| Agent-file case sensitivity in VS Code | 03 Q7 | No rename (section 9.2) |
| Whether adaptive scoring targets model or runtime | 02 F-29; 03 Q12 | ADR-08 |
| Necessity of execution-policy bypass flags | 02 F-21 | None passed; adding one needs an ADR with a recorded justification (section 8.3) |
| Runtime behaviours inferred from code reading | 07 | Each has a test (section 11.3) |
| Copilot agent-file details, auto-delegation, hook payloads | 05 §2 C2 [S, U] | Not used as fact; manual check; DQ-1, DQ-3 |
| Handoff guardrail scope per hop | 05 §4(a)8 [S] | Not relied on (T-E-06) |
| Standard tracing conventions status | 05 §4(c)6 [U] | Not adopted (PNG-9); OpenTelemetry was considered only as an alternative and rejected for that reason |
| Manifest-versus-files parity as standard practice | 05 §4(b)7 [U] | Parity conditional on Q1 (ADR-21) |

### 12.3 Design assumptions

| ID | Assumption | Used by |
|---|---|---|
| D-A-1 | The host performs every subagent invocation at the agent's request; the runtime cannot invoke host subagents and acts as cycle authority (PRD OQ-5, answered by the owner on 2026-12-24). The quality-goal ranking in section 1.2 is an architect judgement following 02 priorities | Sections 1.2, 3.2, 6.1; ADR-18 |
| D-A-2 | The runtime is written in Python, minimum version 3.12 (owner decision, 2026-12-24; consistent with PRD D-2 and FR-PKG-09) | Section 2.3; ADR-14 |
| D-A-3 | The request operation has two phases, plan and complete, each returning one JSON document. The split is required, not a convenience: the host makes the subagent calls (D-A-1) between the runtime's decisions, so the runtime must be invoked before them (to validate the dispatch, apply the budget and issue the ticket, FR-DSP-05, FR-DSP-12, FR-INT-02) and after them (to check the ticket, score and record, FR-CTR-05, FR-PER-01). A single invocation could only see results it never planned. If the OQ-5 answer is ever reversed to "runtime invokes", the phases merge into one invocation (D-A-13) | C-04, section 6.1 |
| D-A-4 | Precedence levels: per-invocation explicit model, subagent role definition, model selected for the task or cycle, global default (PRD A-33) (pattern from 05 §4(a)7 [V]) | C-11, section 6.4 |
| D-A-5 | When chain candidates are below the floor, choose the lowest catalog tier at or above the floor, ties by model name | C-11, section 6.4 |
| D-A-6 | Field names and storage formats in section 7 (markdown pages, JSON Lines, single JSON documents) | Section 7 |
| D-A-7 | Model catalog and diagnostics files live in a per-user data area outside any working tree and the install root; the diagnostics files are a fixed, append-only set (one log and one debug file, each with one previous generation, D-A-21); the install location is one per-user layout chosen by the installer | Sections 7, 9.1 |
| D-A-8 | Exit-status classes: success, request failure, rejected log record, invalid invocation; numeric values fixed in the schema document | C-04, section 7.3 |
| D-A-9 | Direct and single-agent classes share mechanics and differ only in logging level, as PRD A-1 states (owner confirmed A-1 as the answer to PRD OQ-3 on 2026-12-24) | C-06, section 6.1 |
| D-A-10 | OS account is the trust anchor; no inter-process authentication; no encryption at rest | Section 8.1 |
| D-A-11 | Threat actor set (injected instructions, untrusted workspace, accidental insider, local process, supply chain), including the hijack reading of 02 F-44 | Section 8.1, T-E-08 |
| D-A-12 | Hook payload fields, including transcript references, are untrusted input | C-18, C-19, T-S-04, T-T-09 |
| D-A-13 | Design detail of FR-DSP-12 and PRD A-17: tickets minted by the plan phase and required by the complete phase. Storage: the per-workspace task ledger C-32 on disk (section 7.2.9), so tickets survive process restarts. Lifetime: single use; no wall-clock expiry; stale once the task plans a later cycle or is Recorded; removed with the task entry when the task is Recorded (sections 6.1, 7.2.9). OQ-5 host invokes (owner answer, D-A-1): the agent presents the ticket at completion, and the runtime detects an unplanned call only when results arrive without one (T-R-03); if DQ-1 confirms that a before-tool hook can deny a subagent call, a fail-closed hook also checks the ticket before the call (ADR-18 option b). If OQ-5 were reversed to runtime invokes (DQ-3): C-06 makes the call itself, so the ticket becomes internal, the complete phase is no longer a separate invocation and the T-R-03 residual drops | C-06, C-32, ADR-18 |
| D-A-14 | A score that parses to no value is treated as fail with an error flag | C-08, section 6.5 |
| D-A-15 | The hook snapshots the referenced transcript to a uniquely named per-run temp file and passes only that name to the runner | C-18, section 7.2.6 |
| D-A-16 | Initial type-to-interpreter table: the runtime interpreter and the Windows shell interpreter; other types need an ADR | C-10, C-13 |
| D-A-17 | The challenger architect is a separate invocation of the Software Architect (or of another role holding the review capability for designs). "Its own output" means output of the same invocation, identified by ticket; on the code-review path the reviewer role must also differ from the author role | C-06, C-32, section 6.2, T-S-06 |
| D-A-18 | State spanning plan and complete is kept in one per-workspace task ledger; tickets are random, unguessable and single use | C-32, ADR-24, section 6.1 |
| D-A-19 | Installation is an operation of C-04 run from the unpacked archive; C-28 installs only what the archive's package manifest lists | C-04, C-28, section 6.7 |
| D-A-20 | The force-persist-all override is a request-operation flag or a mode-state setting | C-15, section 5.4 |
| D-A-21 | Each diagnostics file (log, debug file) is bounded at 10 MiB with one previous generation kept, so the diagnostics location holds at most four files and about 40 MiB. The value is a default chosen by the architect, defined once in C-10; the owner may change it there | C-10, C-23, section 7.2.8 |
| D-A-22 | The before-tool hook carries no work in the accepted design. A registered hook that only returns allow would add a process start to every tool call for no benefit, so the installer registers it only when ADR-18 option (b) is adopted after DQ-1. FR-PER-09's 5 s budget then binds that hook | C-18, C-28, ADR-18 |
| D-A-23 | The tier override is an input flag on the plan call, not a mode-state setting, so it cannot outlast its cycle | C-04, C-11, section 6.4 |
| D-A-24 | The override lowers only the criticality-derived floor; an explicit or role minimum tier still applies | C-11, section 6.4 |
| D-A-25 | An override is used only when resolution would otherwise be blocked, and picks as close to the floor as the chain and catalog allow | C-11, section 6.4 |

### 12.4 Design questions (new, for the owner)

| DQ | Question | Gates |
|---|---|---|
| DQ-1 | Can a before-tool hook deny a subagent call reliably (fail-closed enforcement hook)? PRD Appendix B: denial exists on several clients, but error or timeout lets the call through on most | Hook variant of ADR-18; residual T-R-03; linked to PRD OQ-5 |
| DQ-2 | Should the installer record and pin the resolved hook interpreter location to prevent path hijack? | Resolved in the PRD by FR-SEC-11; designed as ADR-23 (history kept) |
| DQ-3 | Does the host offer a programmatic subagent invocation the runtime could use? (05 §2 C2 [S]) | D-A-1; linked to PRD OQ-5 |
| DQ-4 | What size bound, if any, applies to the append-only diagnostics files, and what happens at the bound? | Resolved: 10 MiB per file with rotation to one previous generation (D-A-21, section 7.2.8); history kept |
| DQ-5 | Should the tier override also lower a minimum tier declared by a role or caller, not only the criticality floor? | Open. Designed as no (D-A-24), the more restrictive reading |

### 12.5 Evidence limits (from 07)

- The earlier tests were never executed (02 F-36; 07); no design choice relies on their outcome.
- The frozen executable was never run (02 F-34).
- Runtime-behaviour claims (score crash path, mixed output, skill-usage inflation, discovery paging, concurrent writers, dispatch status, dropped records) come from code reading (07); each is pinned by a test here.
- Machine-local evidence (temp-file counts, the installed copy, debug files, on-disk name case) describes one machine (07).
- Some findings concerned uncommitted work in progress (07).
- Only [V] items from 05 are used as facts; testing and deployment comparisons could not be made (06 §5).

---

## 13. Traceability Matrix: Requirement to Design Element

### 13.1 Forward matrix

| Requirement | Design element(s) | Section |
|---|---|---|
| FR-INT-01 | C-05, C-04; section 6.1 | 5.3, 6.1 |
| FR-INT-02 | C-05, C-32 (recorded questions, cap of 3, no ticket while open), C-01 (guidance); state Clarifying | 4.3, 5.3, 6.1, 6.6, 7.2.9 |
| FR-INT-03 | C-05, C-11; ADR-08; NORMALIZED_TASK | 5.3, 6.4, 7.1 |
| FR-DSP-01 | C-06, C-01; ADR-18 | 4.3, 5.3 |
| FR-DSP-02 | C-06, C-10; ADR-10; CG-06 | 5.3, 6.1, 9.5 |
| FR-DSP-03 | C-06; DISPATCH_DECISION; T-S-05 | 6.1, 7.1, 8.6 |
| FR-DSP-04 | C-06, C-10; T-S-01 | 6.1, 8.6 |
| FR-DSP-05 | C-06, C-10, C-32 (cycle count; retries and escalations count one cycle each); state Exhausted; 3-cycle budget enforced by the runtime | 6.1, 6.6, 7.2.9 |
| FR-DSP-06 | C-06, C-10, C-32; escalationCount recorded (PRD A-9); refusal of a second escalation is PRD A-18; T-R-04 | 6.2, 7.1, 7.2.9 |
| FR-DSP-07 | C-06, C-32 (review and reconcile tickets; second reconcile refused), C-03; D-A-17; T-S-06 | 6.2, 6.6, 7.2.9, 8.6 |
| FR-DSP-08 | C-06, C-05; PRD A-OQ1 (answer to OQ-1) | 6.2, 12.1 |
| FR-DSP-09 | C-06; ADR-15 | 6.1, 10 |
| FR-DSP-10 | C-06; ADR-15 (Q11 answered) | 6.1, 10 |
| FR-DSP-11 | C-07; SKILL_USAGE_RECORD | 5.3, 7.1 |
| FR-DSP-12 | C-06, C-32 (single-use tickets, lifetime per D-A-13), C-04 (rejected-ticket status); ADR-18, ADR-24; checkpoint dispatchTicket; T-S-05, T-R-03; PRD A-17, OQ-5, RK-18 | 6.1, 7.2.1, 7.2.9, 8.6, 8.7, 10 |
| FR-CTR-01 | C-02, C-03, C-08 | 4.3, 5.3 |
| FR-CTR-02 | C-08; runtime view 6.5 | 6.5 |
| FR-CTR-03 | C-09; ADR-09; HANDOFF_RESULT score | 6.5, 7.2.1 |
| FR-CTR-04 | C-10; ADR-10; CG-06 | 5.3, 9.5 |
| FR-CTR-05 | C-08, C-09; ADR-09 | 6.5 |
| FR-CTR-06 | C-09; ADR-09; T-E-04 | 6.5, 8.6 |
| FR-CTR-07 | C-08, C-02; T-S-03; PRD A-OQ2 (answer to OQ-2) | 6.5, 8.6, 12.1 |
| FR-CTR-08 | C-08; EVIDENCE_RECORD | 7.1 |
| FR-MDL-01 | C-11; ADR-08; D-A-4 | 6.4 |
| FR-MDL-02 | C-11, C-10; ADR-08 | 6.4 |
| FR-MDL-03 | C-11; T-T-06, T-E-12; D-A-23 to D-A-25 | 6.4, 7.3, 8.6, 8.7 |
| FR-MDL-04 | C-12, C-14; ADR-11; T-D-03 | 6.4, 8.6 |
| FR-MDL-05 | C-12; ADR-11; catalog store | 6.4, 7.2.3 |
| FR-MDL-06 | C-11; MODEL_RESOLUTION; checkpoint modelSummary | 7.1, 7.2.1 |
| FR-MDL-07 | C-02; ADR-01, ADR-08; section 4.3 | 4.3, 10 |
| FR-PER-01 | C-15; checkpoint logDepth; state Recorded | 6.3, 7.2.1 |
| FR-PER-02 | C-15, C-16, C-04 (duplicate outcome recorded as a cycle metric); DEDUPE_ENTRY | 5.4, 6.3, 7.2.5 |
| FR-PER-03 | C-16, C-19; telemetry store | 6.3, 7.2.2 |
| FR-PER-04 | C-15, C-04; T-R-02 | 6.3, 8.6 |
| FR-PER-05 | C-15; ADR-19; T-T-07 | 7.2.5, 8.6 |
| FR-PER-06 | C-15, C-16, C-17 (storage-neutral handle release); ADR-19 | 7.2.4, 10 |
| FR-PER-07 | C-18, C-19; section 7.2.6; T-I-03, T-T-09 | 7.2.6, 8.6 |
| FR-PER-08 | C-20; ADR-16 (Q8 answered) | 7.2.7, 10 |
| FR-PER-09 | C-18, C-19; ADR-05; 10 s and 5 s before-tool budgets; T-D-02 | 6.3, 10 |
| FR-PER-10 | C-14, C-19; ADR-05 | 6.3 |
| FR-PER-11 | C-23, C-04, C-19 | 6.3, 5.3 |
| FR-PER-12 | C-07; T-D-03; AD-15 | 5.3, 11.3 |
| FR-PER-13 | C-17, C-22, C-14; T-E-08 | 7.2.4, 8.6 |
| FR-PER-14 | C-21 (triggered by the gateway's initialize operation and plan phase and, on session start, by the hook entry through the detached runner); curated log store | 5.2, 5.4, 7.2.1 |
| FR-PER-15 | C-16; TELEMETRY_EVENT | 7.2.2 |
| FR-PER-16 | C-19, C-18; T-S-04; Claude Code shape [V], Copilot shape [U] | 6.3, 8.6, 12.2 |
| FR-PER-17 | C-38 | 5.3, 7.2.1 |
| FR-PER-18 | C-38 | 5.3, 7.2.1 |
| FR-PER-19 | C-38 | 5.3, 7.2.1 |
| FR-SKL-01 | C-02, C-31; ADR-07; CG-13 | 5.3, 10 |
| FR-SKL-02 | C-01, C-31; ADR-07; T-T-03 | 5.3, 8.6 |
| FR-SKL-03 | C-02, C-29; CG-10 (PRD A-4) | 9.5 |
| FR-SKL-04 | C-24; ADR-20; CG-05; T-T-04 | 7.2.3, 9.5 |
| FR-SKL-05 | C-24; ADR-20 (metadata only, Q4 answered) | 7.2.3 |
| FR-SKL-06 | C-31; CG-09; ADR-07 | 9.5 |
| FR-SKL-07 | C-02; ADR-07 | 10 |
| FR-SKL-08 | C-02; section 4.3; scope per PRD A-11 | 4.3, 12.1 |
| FR-SEC-01 | C-13; ADR-03; section 8.3; T-T-01, T-T-02 | 8.3, 8.6 |
| FR-SEC-02 | C-13, C-14, C-31; ADR-03; CG-12; T-E-01 | 8.3, 9.5 |
| FR-SEC-03 | C-13, C-14, C-10; T-D-01 | 8.3, 8.6 |
| FR-SEC-04 | C-14; CG-12; T-E-03 | 8.3, 8.6 |
| FR-SEC-05 | C-23; ADR-22; T-I-01 | 7.2.8, 8.4 |
| FR-SEC-06 | C-15, C-21; T-I-02 | 7.2.1, 8.4 |
| FR-SEC-07 | C-13; T-E-02 | 8.3, 8.6 |
| FR-SEC-08 | C-13, C-10, C-22; T-S-02 | 8.3, 8.6 |
| FR-SEC-09 | C-25 (optional, PRD A-21); T-I-06 | 8.5, 8.6 |
| FR-SEC-10 | C-03, C-13 (role-blind decisions), C-31 (CG-21); T-E-05 | 4.3, 8.3, 8.6, 9.5 |
| FR-SEC-11 | C-18, C-28; ADR-23; CG-20; T-T-08, T-E-09; PRD A-20, RK-19 | 6.3, 8.1, 8.6, 9.1, 10 |
| FR-CLI-01 | C-04; ADR-04; section 7.3 | 7.3, 10 |
| FR-CLI-02 | C-04; D-A-8 | 7.3 |
| FR-CLI-03 | C-04; section 7.3 | 7.3 |
| FR-CLI-04 | C-04 | 5.3 |
| FR-CLI-05 | C-04 (extended entry points, PRD A-19), C-28 (install operation, D-A-19) | 5.3, 6.7 |
| FR-PKG-01 | C-26; ADR-06; CG-08; T-T-05 | 9.2, 9.5 |
| FR-PKG-02 | C-26 (owner), C-28 (installs from the package manifest); package definition; CG-07 (request on every leg, hook runner on Windows, hook files present elsewhere) | 5.4, 7.2.3, 9.2, 9.5 |
| FR-PKG-03 | C-26 | 9.2 |
| FR-PKG-04 | C-26 (packaging), C-28 (install); CG-07 | 5.4, 6.7, 9.2 |
| FR-PKG-05 | C-27 (owner), C-26 (selectable output); CG-07 | 5.4, 9.2 |
| FR-PKG-06 | C-31 (comparison, owner), C-29; CG-17; ADR-21 (Q1 answered) | 5.4, 9.5, 10 |
| FR-PKG-07 | C-28; ADR-06; T-E-09 | 9.1, 8.6 |
| FR-PKG-08 | C-26 (frozen build, owner), C-29; CG-16; ADR-14 (Q9 answered) | 5.4, 9.3 |
| FR-PKG-09 | C-26; CG-18; ADR-17 (Q10 answered) | 9.4 |
| NFR-SEC-01 | C-13, C-08, C-09, C-11, C-15 (the four gates); principle P-3; staged R0, R1, R3 | 4.1, 8.3, 8.7 |
| NFR-SEC-02 | C-23, C-12, C-14 (credential variables withheld from children), C-30 (canary test); PRD A-24; T-I-04, T-I-07 | 8.4, 8.6, 9.6 |
| NFR-SEC-03 | C-29; CG-14; T-E-07 | 8.5, 9.5 |
| NFR-REL-01 | C-18, C-19 (logging hooks); C-13, C-08, C-09, C-11, C-15 (gates FR-SEC-02, FR-CTR-06, FR-MDL-03, FR-PER-04); ADR-05, ADR-18 | 6.3, 8.7, 10 |
| NFR-REL-02 | C-23, C-31; one-warning rule; CG-19 static error-swallowing scan | 4.1, 6.3, 9.5 |
| NFR-REL-03 | C-15, C-32; ADR-19, ADR-24 | 7.2.5, 7.2.9 |
| NFR-REL-04 | C-14, C-18; CG-12 | 5.3, 9.5 |
| NFR-PRF-01 | C-12, C-07; ADR-11 | 6.4 |
| NFR-PRF-02 | C-18; ADR-05 | 6.3 |
| NFR-PRF-03 | C-23, C-15, C-19; ADR-22; D-A-21 (diagnostics size bound); T-D-04 | 7.2.8, 8.4, 8.6 |
| NFR-OBS-01 | C-15; checkpoint fields | 7.2.1 |
| NFR-OBS-02 | C-23, C-04; ADR-04 | 7.2.8 |
| NFR-OBS-03 | C-16 | 7.2.2 |
| NFR-OBS-04 | C-23, C-13; T-R-01 | 8.3, 8.6 |
| NFR-POR-01 | C-18, C-28; ADR-13 (Q2 answered) | 9.1, 10 |
| NFR-POR-02 | C-22, C-28; ADR-21 | 9.1 |
| NFR-POR-03 | C-27; CG-07 | 9.2 |
| NFR-POR-04 | C-13, C-24, C-04 | 8.3, 7.2.3 |
| NFR-POR-05 | C-01, C-03; manual acceptance; release checklist R-CHK-1, R-CHK-2 | 9.6, 9.7 |
| NFR-MNT-01 | C-31, C-26 (packaging tooling outside the runtime); ADR-02; CG-11 | 5.2, 10 |
| NFR-MNT-02 | C-22; CG-13 | 5.3, 9.5 |
| NFR-MNT-03 | C-30; ADR-12; CG-03 | 9.6 |
| NFR-MNT-04 | C-29; section 9.5 | 9.5 |
| NFR-MNT-05 | C-30; CG-04 | 9.5, 11.1 |
| NFR-MNT-06 | C-10, C-31; ADR-10; CG-06 | 9.5, 10 |
| NFR-MNT-07 | C-31; CG-09 (automated checks plus the manual release documentation review checklist); release checklist R-CHK-3, R-CHK-4 | 9.5, 9.7 |
| NFR-MNT-08 | C-26, C-28; CG-15 | 9.5 |
| FR-DSP-13 | C-06, C-32 | 5.5 |
| FR-DSP-14 | C-06, C-10 | 5.5 |
| FR-DSP-15 | C-06, C-10 | 5.5 |
| FR-HST-01 | C-33; ADR-25 | 5.5 |
| FR-HST-02 | C-33; ADR-25 | 5.5 |
| FR-HST-03 | C-33; ADR-25; CG-23 | 5.5 |
| FR-HST-04 | C-33; ADR-25 | 5.5 |
| FR-HST-05 | C-33; ADR-25 | 5.5 |
| FR-HST-06 | C-33; ADR-25 | 5.5 |
| FR-HST-07 | C-33; ADR-25 | 5.5 |
| FR-ROL-01 | C-34; ADR-26 | 5.5 |
| FR-ROL-02 | C-34; ADR-26 | 5.5 |
| FR-ROL-03 | C-34; ADR-26 | 5.5 |
| FR-ROL-04 | C-34; ADR-26 | 5.5 |
| FR-ROL-05 | C-34; ADR-26 | 5.5 |
| FR-ROL-06 | C-34; ADR-26 | 5.5 |
| FR-ROL-07 | C-34; ADR-26 | 5.5 |
| FR-SKL-09 | C-35; ADR-27 | 5.5 |
| FR-SKL-10 | C-35; ADR-27 | 5.5 |
| FR-SKL-15 | C-35; ADR-27; CG-25 | 5.5 |
| FR-SKL-11 | C-36; ADR-29; CG-25 | 5.5 |
| FR-SKL-12 | C-36; ADR-29 | 5.5 |
| FR-SKL-13 | C-36; ADR-29 | 5.5 |
| FR-SKL-14 | C-36; ADR-29 | 5.5 |
| FR-SEC-12 | C-37; ADR-28; CG-24 | 5.5 |
| FR-SEC-13 | C-37; ADR-28; CG-24 | 5.5 |
| FR-SEC-14 | C-35; ADR-28; CG-24 | 5.5 |
| NFR-POR-06 | C-33; CG-22 | 5.5, 9.5 |

Counts: 109 functional and 28 non-functional requirements, 137 rows, matching the PRD requirement tables and PRD §11.

### 13.2 Reverse check: components without a requirement

| Component | Requirements (from section 5.3) |
|---|---|
| C-01 to C-38 | Every component lists at least one PRD requirement in section 5.3 and appears in the forward matrix above; the component set named for each requirement in section 13.1 equals the set of components whose section 5.3 row lists it |

No component lacks a requirement. No component exists only by assumption: the components whose detail is assumption-driven (C-04 two-phase request D-A-3, C-06 ticket D-A-13, C-18 snapshot D-A-15, C-32 ledger D-A-18, C-28 install operation D-A-19) each serve listed requirements (FR-CLI-05, FR-DSP-12, FR-PER-07, FR-INT-02, FR-PKG-07). C-25 is optional (PRD A-21) and serves FR-SEC-09 when present.

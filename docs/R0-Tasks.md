---
title: R0 task breakdown
status: draft
---

# R0 task breakdown

R0 is the secure foundation and hermetic harness. The requirements are defined in [PRD-SRS.md](PRD-SRS.md) and the design in [SAD-SDD.md](SAD-SDD.md). Where this list differs from them, they win.

Do the groups in order. Within a group, tasks can run in parallel unless "Needs" says otherwise.

## A. Retire the risks first

| ID | Task | Done when | Needs | Traces to |
|---|---|---|---|---|
| T01 | Build an empty Nuitka `onefile` program on all six targets (Windows, Linux and macOS, x64 and ARM64) in CI | Six green builds, each run on its own OS and architecture with no Python available | | FR-PKG-08, NFR-MNT-04 |
| T02 | Measure start-up of the T01 build on Windows with antivirus on, with a per-version unpack folder | Median of 20 consecutive runs recorded; if it is over 500 ms, or leaves too little margin, raise it with the owner before group C | T01 | NFR-PRF-04, ADR-14 |
| T03 | Check the Nuitka licence (done 2026-12-31: free; AGPL-3.0 with a runtime exception for compiled output) | Result recorded in ADR-14 | | ADR-14 |

## B. Decide what the design leaves open

| ID | Task | Done when | Needs | Traces to |
|---|---|---|---|---|
| T04 | Specify the trust configuration: file format, location, how allowed roots and the trust level are set | Done: D1, SAD section 8.3 | | FR-SEC-07, FR-SEC-08 |
| T05 | Fix the source layout, the policy-skill root and the name of the debug switch | Done: D2 and D3, SAD sections 5 and 7.2.8 | | FR-SEC-01, FR-SEC-05 |
| T06 | Write the result-document JSON Schema and the numeric exit statuses | Decided (D4 to D6, SAD section 7.3); the schema file is still to write | | FR-CLI-01, D-A-8 |

## C. Harness and foundation

| ID | Task | Done when | Needs | Traces to |
|---|---|---|---|---|
| T07 | Project skeleton with the four layers (Python 3.12), and ignore rules for build output | No archive, executable or build folder can be committed by accident | T05 | FR-PKG-01, ADR-02 |
| T08 | Hermetic test harness (C-30): temporary fixtures, roots from the test's own location, discovery and network patched to raise | Version-control status is the same before and after the suite | T07 | NFR-MNT-03 |
| T09 | First CI gates on every target: CG-01 lint, CG-02 tests, CG-03 hermeticity, CG-08 no tracked build output | A seeded undefined name and a seeded tracked archive each fail CI | T07, T08 | NFR-MNT-03, FR-PKG-01 |
| T10 | Shared policy values (C-10) and root locator (C-22) | Roots are never taken from the search path or working directory | T07 | FR-SEC-08 |
| T11 | Diagnostics channel (C-23): per-user files, debug switch off by default, rotation at 10 MiB, refuses a location inside a working tree or the install root | Rotation and refusal tests pass | T10 | FR-SEC-05, NFR-PRF-03 |

## D. Trust boundary (P0)

Write each test before the control, and check that it fails without it.

| ID | Task | Done when | Needs | Traces to |
|---|---|---|---|---|
| T12 | Bounded process launcher (C-14): argument list only, 30 s timeout, no bypass flag, clean child environment | A 60 s script with a 1 s test timeout fails and names the timeout | T10 | FR-SEC-03 |
| T13 | Containment in the trust gate (C-13): skill-name check, link-resolved and case-normalized paths | Parent, absolute, rooted, drive-relative, link-escape and bad-name fixtures are rejected, with no sentinel file created; a legitimate script runs | T10 | FR-SEC-01 |
| T14 | Trust level and allowed roots in C-13 | Unknown, empty and `permissive` values behave as the strictest level; a script in an unconfigured workspace is blocked; documented and runtime directory lists are equal | T04, T13 | FR-SEC-07, FR-SEC-08 |
| T15 | Type-to-interpreter table and launch through C-14; denial records; fail closed | Unsupported types are rejected; fault injection (crash, missing, unreadable, unknown) always denies | T11, T12, T14 | FR-SEC-02, NFR-SEC-01 |
| T16 | Hidden worker mode for Python helpers, which repeats the gate checks | A direct call is checked and time-limited; no installed Python is looked up; a missing module is named | T15 | FR-SEC-02, FR-SEC-03 |

## E. Command line and store

| ID | Task | Done when | Needs | Traces to |
|---|---|---|---|---|
| T17 | Workspace initializer (C-21): store location and ignore rule | After initialization, version-control status shows no store file | T10 | FR-SEC-06 |
| T18 | Command gateway (C-04), R0 form: initialize and request, with and without a helper script | Standard output parses as exactly one JSON document matching T06, including on failures; diagnostics go elsewhere | T06, T15, T17 | FR-CLI-01 |
| T19 | Debug-off cleanliness and no per-request files | With debug off, no prompt text outside the store; a later request creates no file outside it and reads no more directories than the first | T11, T18 | FR-SEC-05, FR-SEC-06, NFR-PRF-03 |

## F. Package and close

| ID | Task | Done when | Needs | Traces to |
|---|---|---|---|---|
| T20 | Packager, first stage (C-26): one package definition, output to an ignored, selectable location | A build from a clean checkout leaves version-control status unchanged | T01, T18 | FR-PKG-01, FR-PKG-08 |
| T21 | CG-16 native build smoke on all six targets | With no Python: one JSON document, a Python helper runs, bundled data is read, and a second run unpacks no new file | T16, T20 | FR-PKG-08 |
| T22 | CG-04 P0 regression set and CG-12 launch scan, plus a spawn-instrumentation test | Removing any P0 control fails a named test; every script launch goes through C-13 | T16, T19 | NFR-MNT-05, FR-SEC-02 |
| T23 | Release check: record the start-up median on the real build and complete the R0 release checklist (SAD section 9.7) | All R0 gates green; median 500 ms or less | T02, T21, T22 | NFR-PRF-04 |

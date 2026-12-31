---
title: "Starter package"
description: "Contents of the package and how to start from it."
owner: "jimleeii"
status: "draft"
version: "2.0"
---

# Orchestrator clean-slate rebuild: starter package

This folder is a self-contained specification package for building the Orchestrator (a coordinator agent for AI coding clients: Claude Code, Codex, Antigravity, GitHub Copilot) from scratch. The product is written in Python and delivered as a native command-line executable. This folder contains no product code. Copy it into a new, empty repository to start the project.

## Contents

| File | What it is |
|---|---|
| PRD-SRS.md | Requirements: 146 requirements (112 functional, 34 non-functional), client capability register (Appendix B), release phasing R0 to R5 (section 8), open questions and their answers (section 9.1), analysis register (Appendix A) |
| SAD-SDD.md | Architecture and design: section 0 "Getting started", components (section 5.3), CI gates (section 9.5), test strategy (section 9.6), release checklist (section 9.7), decisions (section 10), traceability (section 13) |
| rules/ | The current policy of the existing setup; the new policy skills are seeded from it (PRD-SRS Appendix C) |
| INSTALL.md | How to make each client load the current policy in rules/ |
| Knowledge-Search-Design.md | Proposed design of the knowledge search script; not built |
| CHANGELOG.md | Drafting history and owner decisions. Not needed to build |
| check_package.py | Self-check for a copied package (Python standard library only) |
| README.md | This file |

The seven analysis files cited as "01" to "07" are not part of the package and are not needed: every cited item is summarised in PRD-SRS Appendix A.

## Reading order

1. This README.
2. SAD-SDD section 0 (Getting started).
3. PRD-SRS sections 1, 4, 5 and 8.
4. SAD-SDD sections 4, 5.3 and 9.5.
5. Look up "02 F-01"-style citations in PRD-SRS Appendix A only when the reason for a requirement matters.

## Starting in a new workspace

1. Create an empty repository and copy this folder into it, for example as `docs/new-project/`. Keep the files together: they refer to each other by file name and "in this folder".
2. Run `python check_package.py` from the copied folder. It must print `Package OK.`
3. Prerequisites:
   - Python 3.12 or later, to build and test (users of the built executable need none); the minimum version (SAD-SDD section 0, step 2; PRD-SRS D-2). CI tests on 3.12.
   - git.
   - Hosted CI with Windows, Linux and macOS runners (PRD-SRS D-7).
   - At least one supported client (PRD-SRS D-1, FR-HST-01).
4. Follow SAD-SDD section 0, steps 1 to 6. Build R0 first. No open owner question gates a release (PRD-SRS section 8). The v2.0 questions are answered (PRD-SRS section 9.1). PRD-SRS.md and SAD-SDD.md were approved on 2026-12-31; the other files are still draft.
5. Each release passes every applicable CI gate (SAD-SDD section 9.5) and the manual release checklist (SAD-SDD section 9.7).

## Kickoff prompt for an AI coding agent

> You are starting release R0 of a new project specified in docs/new-project/.
> Read README.md, then SAD-SDD.md section 0, then PRD-SRS.md sections 1, 4, 5 and 8.
> The scope is exactly the R0 row of PRD-SRS section 8. Do not implement requirements of later releases. The R0 build must produce a native executable that passes CG-16.
> The minimum Python version is 3.12 (SAD-SDD section 0, step 2): target it and test on it in CI.
> Use the component names of SAD-SDD section 5.3 and the gates CG-01, CG-02, CG-03, CG-04, CG-08, CG-12 and CG-16 of SAD-SDD section 9.5.
> Treat each requirement's acceptance criterion in PRD-SRS sections 5 and 6 as the test oracle (SAD-SDD section 9.6). Write a failing test first.
> Report, per R0 requirement, the test that proves it and its result.

## Copy-complete checklist

- [ ] `python check_package.py` prints `Package OK.` (it checks that the files, including those in rules/, are present, and checks key headings, the 146 requirements, front matter, their traceability into SAD-SDD, the version label and relative links).
- [ ] Python 3.12 or later is installed, and CI is configured to test on 3.12.

# Orchestrator clean-slate rebuild: starter package

> **Superseded.** This is the archived v1.0 baseline. Do not build from it: the current package is in the `docs/` folder of the source repository.

This folder is a self-contained specification package for building the Orchestrator (a coordinator agent for VS Code and GitHub Copilot custom agents) from scratch. It contains no product code. Copy it into a new, empty repository to start the project.

## Contents

| File | What it is |
|---|---|
| PRD-SRS.md | Requirements: 106 requirements (79 functional, 27 non-functional), release phasing R0 to R5 (section 8), open questions and their answers (section 9.1), analysis register (Appendix A) |
| SAD-SDD.md | Architecture and design: section 0 "Getting started", components (section 5.3), CI gates (section 9.5), test strategy (section 9.6), release checklist (section 9.7), decisions (section 10), traceability (section 13) |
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
   - Python 3.12 or later, the minimum version (SAD-SDD section 0, step 2; PRD-SRS D-2). CI tests on 3.12.
   - git.
   - Hosted CI with Windows and Linux runners (PRD-SRS D-7).
   - A Windows machine for hook tests (CG-02).
   - VS Code with GitHub Copilot, the host platform (PRD-SRS D-1).
4. Follow SAD-SDD section 0, steps 1 to 6. Build R0 first. No owner decision blocks R0 or R1; only Q6 (informational) and the design questions DQ-1 and DQ-3 remain open (SAD-SDD section 12.4).
5. Each release passes every applicable CI gate (SAD-SDD section 9.5) and the manual release checklist (SAD-SDD section 9.7).

## Kickoff prompt for an AI coding agent

> You are starting release R0 of a new project specified in docs/new-project/.
> Read README.md, then SAD-SDD.md section 0, then PRD-SRS.md sections 1, 4, 5 and 8.
> The scope is exactly the R0 row of PRD-SRS section 8. Do not implement requirements of later releases.
> The minimum Python version is 3.12 (SAD-SDD section 0, step 2): target it and test on it in CI.
> Use the component names of SAD-SDD section 5.3 and the gates CG-01, CG-02, CG-03, CG-04, CG-08 and CG-12 of SAD-SDD section 9.5.
> Treat each requirement's acceptance criterion in PRD-SRS sections 5 and 6 as the test oracle (SAD-SDD section 9.6). Write a failing test first.
> Report, per R0 requirement, the test that proves it and its result.

## Copy-complete checklist

- [ ] `python check_package.py` prints `Package OK.` (it checks the files, key headings, the 106 requirements, their traceability into SAD-SDD, the baseline label and links).
- [ ] Python 3.12 or later is installed, and CI is configured to test on 3.12.

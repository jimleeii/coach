---
title: R0 design decisions (T04 to T06)
status: approved
---

# R0 design decisions (T04 to T06)

Decisions for the items that [R0-Tasks.md](R0-Tasks.md) lists under group B. The owner approved D1 to D6 on 2026-12-31, and they are written into [SAD-SDD.md](SAD-SDD.md), which wins where the two differ.

## T04. Trust configuration

[rules/Trust.Boundary.md](rules/Trust.Boundary.md) sets the roots and the mode with `ORCHESTRATOR_REPO_ROOT` and `ORCHESTRATOR_TRUST_MODE`. A repository's client settings can set environment variables in some clients, so a cloned repository could name itself a trusted root.

**Decision D1: roots come from a per-user file, never from the environment.**

The file is `trust.toml` in the per-user data area:

```toml
mode = "strict"          # or "strict-no-symlinks"
roots = []               # absolute paths, in addition to the package root
```

| Case | Result |
|---|---|
| File absent | Initialization, and the first plan, create it with the content above. If it still cannot be read, deny |
| File unreadable, not valid TOML, or with an unknown key | Deny every script, with a warning naming the file |
| A root that is relative, or `roots` that is not a list of strings | Deny every script |
| A root that does not exist | Ignore that root and warn |
| `mode` missing, empty or unknown | `strict-no-symlinks` |
| `ORCHESTRATOR_TRUST_MODE` set | May only tighten the mode, never loosen it |
| `ORCHESTRATOR_REPO_ROOT` set | Ignored, with one warning |

The per-user data area is found through the operating system, not through `HOME` or `LOCALAPPDATA`:

| Platform | Folder |
|---|---|
| Windows | The local application data known folder, then `Orchestrator` |
| Linux | The account's home from the user database, then `.local/share/orchestrator` |
| macOS | The account's home from the user database, then `Library/Application Support/Orchestrator` |

**Effect:** `rules/Trust.Boundary.md` changes to match. Anyone who uses `ORCHESTRATOR_REPO_ROOT` moves that path into `trust.toml`.

## T05. Source layout and debug switch

**Decision D2: source layout.**

```text
src/orchestrator/
  entry/          # layer 3
  coordination/   # layer 2
  services/       # layer 1
  foundation/     # layer 0
skills/           # policy-skill root, one folder per skill
tests/            # test-only scripts and fixtures are built in temporary folders
packaging/        # package definition and packager
build/  dist/     # ignored output
```

The package root is the folder that holds `skills/`. In the built executable it is the unpack folder of that version.

Narrowed by the owner on 2026-12-31: for R0, scripts run only from `skills/`. The `scripts/` and `test-scripts/` folders came from an old project and are no longer allowed.

**Decision D3: the debug switch is `ORCHESTRATOR_DEBUG`.** Only the value `1` turns it on. It is off otherwise. A repository that sets it can cause prompt text to be written to the per-user debug file, but never to the working tree.

## T06. Result document and exit statuses

**Decision D4: the R0 command line.**

```text
orchestrator init    --workspace <dir>
orchestrator request --workspace <dir> [--skill <name> --script <file> [-- <args>...]]
```

**Decision D5: the R0 result document.** The schema is `src/orchestrator/entry/result.schema.json`.

| Field | Type | Meaning |
|---|---|---|
| `operation` | string | `init` or `request` |
| `status` | string | `success`, `failure` or `invalid` |
| `outputs` | array | For a script run: skill, script, exit code, standard output |
| `errors` | array | Each with a `code` and a `message`; empty on success |
| `metadata` | object | Product version |

The other fields in SAD section 7.3 are added, as additive changes, by the release that produces them.

**Decision D6: exit statuses.**

| Status | Meaning |
|---|---|
| 0 | Success |
| 1 | Request failure: script failure, denial, timeout, validation failure or internal error |
| 2 | Invalid invocation |
| 3 | Rejected log record (from R1) |
| 4 | Rejected ticket (from R1) |

Every status, including a crash that the gateway catches, produces one JSON document on standard output.

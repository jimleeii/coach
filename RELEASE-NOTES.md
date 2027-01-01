# Release notes

## Unreleased

### Fixed

- A PowerShell helper script that displays an error, for example from `Write-Error` or an unknown command, is now reported as failed even when it exits with 0. A script that means to continue past an error must catch or silence it, without writing the whole error record to standard error. A program's redirected error output does not count when the script exits with 0.
- The message for a failed PowerShell helper script now holds the error message, not the `FullyQualifiedErrorId` line.
- A `trust.toml` saved with a UTF-8 byte order mark no longer makes every script be denied.

### Known limitations

- The exit code of a native program that a PowerShell script starts is not seen. A helper must check it after the call (`if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }`) or end with `exit $LASTEXITCODE`; otherwise it reports success, even after `cmd /c exit 7`.
- An error inside a child `powershell { }` block is not seen, so the script is reported as successful when it exits with 0.
- A script that sets `$ErrorView = 'CategoryView'` hides the lines by which an error is recognised.

### Changed

- The trust policy (`docs/rules/Trust.Boundary.md`) no longer allows `scripts/` or `test-scripts/`. A client that applies the policy itself must block scripts there; move them into a skill folder, `skills/<skill_name>/`. The policy's code samples now also reject a file directly in `skills/`. The program already did both.

## 0.1.1 (R0 fixes)

### Fixed since 0.1.0

- **Windows on ARM64:** PowerShell helper scripts no longer time out. Each PowerShell start took about 22 s longer than it should, because of the order of the module folders. The system folder now comes first, so a module in `Program Files` can also no longer stand in for a built-in system command.
- PowerShell output that is not UTF-8 is read in the console's code page. Characters that the code page lacks are still lost inside PowerShell.
- An empty `--workspace`, or one with a blank or dots-only part, is refused.
- Records of a refused script name only skills and scripts that exist, so they no longer hold names that may be prompt text.
- A script whose interpreter has no command, and a script that is not Python and is given to the worker, are refused and recorded.
- The build adds to `package_manifest.py` and no longer replaces it.

Release commit: `1b5cf11a9656e3ee5d9370454818fdde5a9796a7` (merge of pull request #4). The executable timed below was built from its parent commit `e842341e49b8820493dd35a64b162a7636b75c56`, which has the same files.

### Release checklist (SAD section 9.7)

| Item | Result | Record |
|---|---|---|
| R-CHK-1 Agent loads | Not applicable | As for 0.1.0 |
| R-CHK-3 Documentation review | Done | No documentation changed since 0.1.0, apart from these notes |
| R-CHK-4 Gated answers | Done | No change since 0.1.0 |
| R-CHK-5 CI green | Done | [CI run 53078964420](https://github.com/jimleeii/coach/actions/runs/53078964420) on the release commit passed on all six targets |
| R-CHK-6 Release artifacts | Start-up time done; checksums and signing not due | As for 0.1.0. Median below |

### Start-up time (NFR-PRF-04, limit 500 ms)

Measured on 2026-12-31 with the Windows x64 executable that CI built (SHA-256 `08a4d01062600260fcb16ea149b624cefbfb09b805b894bc5679e479ccbb8539`), on the same machine as 0.1.0, with Microsoft Defender real-time protection on.

| Measure | Time |
|---|---|
| First run of the version (unpacks) | 2483 ms |
| Median of 20 consecutive `request` runs, set 1 | 197 ms |
| Set 2 | 220 ms |
| Set 3 | 233 ms |
| Slowest of the 60 runs | 362 ms |

For comparison, the CI machines (antivirus state not controlled) in [the run that built it](https://github.com/jimleeii/coach/actions/runs/53077554350) reported medians from 61 to 172 ms.

### Known limitations

- Both limitations listed for 0.1.0 still apply.
- On Windows, `.ps1` helper scripts fail where the PowerShell execution policy blocks scripts, such as the default `Restricted` policy. The executable does not override the policy.

## 0.1.0 (R0: secure foundation and hermetic harness)

Release commit: `db296eeac7e021cc2418f81d78128bd08b67ecd4` (merge of pull request #1).

R0 provides the `init` and `request` commands, the trust gate for helper scripts, per-user diagnostics and a native executable for Windows, Linux and macOS on x64 and ARM64. It ships no client agent or instruction files.

### Release checklist (SAD section 9.7)

| Item | Result | Record |
|---|---|---|
| R-CHK-1 Agent loads | Not applicable | R0 declares no supported client; client support starts in R1 |
| R-CHK-3 Documentation review | Done | The package ships no documentation. The Development section of `README.md` was reviewed. `docs/` is the requirements and design, and describes later releases too |
| R-CHK-4 Gated answers | Done | No decision is pending. CG-17 and CG-18 stay off (Q1 and Q10 answered no) |
| R-CHK-5 CI green | Done | [CI run 53056567831](https://github.com/jimleeii/coach/actions/runs/53056567831) on the release commit passed on all six targets. It runs the gates R0 delivers: CG-01, CG-02, CG-03, CG-04, CG-08, CG-12 and CG-16 |
| R-CHK-6 Release artifacts | Start-up time done; checksums and signing not due | Median below. Published checksums and certificate signing start in R2 (FR-PKG-08). The executables are not signed with a certificate |

### Start-up time (NFR-PRF-04, limit 500 ms)

Measured on 2026-12-31 with the Windows x64 executable that CI built from the release commit (SHA-256 `f06cd174dec831b4b124e9234f780f9c4f35d9c376c833def76fcfc6258a5971`).

Machine: Windows 11 (10.0.26300), Intel Core Ultra 7 265U, Microsoft Defender with real-time protection on.

| Measure | Time |
|---|---|
| First run of the version (unpacks) | 2223 ms |
| Median of 20 consecutive `request` runs, set 1 | 195 ms |
| Set 2 | 203 ms |
| Set 3 | 171 ms |
| Slowest of the 60 runs | 252 ms |

For comparison, the CI machines (antivirus state not controlled) on the same run reported medians from 58 to 154 ms.

### Known limitations

- The executable checks the files it unpacks, but nothing protects the native binaries themselves against being changed or redirected by someone who can write to the user's profile or set the caller's environment.
- On Linux and macOS, when a helper script is run by calling the worker directly and it hangs, processes it started can be left running.

---
title: "Trust boundary policy for script execution"
description: "Which scripts the Orchestrator may run, and how they are validated."
---

Define boundaries for script execution to reduce operational and security risk when the Orchestrator runs scripts.

## Scope

This policy applies to every skill script and orchestration helper script, whatever tool runs it: a dedicated script tool, a shell or a terminal. The names `run_skill_script()` and `run_script()` below stand for the client's way of running a skill script and any other helper script. A client that lacks those functions is still bound by this policy. The build, test and lint commands that the project itself defines are outside it; the client's permission settings govern them.

Where the client cannot run the validation below as code, check the resolved path against the allowlist before running the script, and do not run it if the path cannot be resolved. That check is advisory, not enforced, so say so when reporting it.

## Threat model

- **Scenario 1**: Malicious or corrupted script path injection via user input or external source
- **Scenario 2**: Path traversal or escape attempts (e.g., `../../../etc/passwd`)
- **Scenario 3**: Execution of scripts from untrusted locations (e.g., `/tmp`, `/var/tmp`, user desktop)
- **Scenario 4**: Symlink attacks or TOCTOU races on script paths

## Trust boundaries

### Allowed script locations (allowlist)

Scripts may be executed from **only** the following paths, relative to a trusted root (see Validation Logic):

1. **Skills directory**: `skills/<skill_name>/` (primary use case via `run_skill_script()`; the script must resolve inside its own skill folder)
2. **Scripts directory**: `scripts/` (internal orchestration helpers)
3. **Test scripts directory**: `test-scripts/` (for development and CI validation)

### Blocked script locations (deny)

The allowlist decides. A trusted root may sit under a home directory (a repository checkout or a client's user-level skills folder), and a script in its allowlisted folders may run. Outside those folders, scripts **must NOT** be executed, including from:

- System paths (`/bin`, `/usr/bin`, `/usr/local/bin`, etc. on Unix; `C:\Windows`, `C:\Program Files`, etc. on Windows)
- User home directories (`~`, `$HOME`, `%USERPROFILE%`, etc.)
- Temporary directories (`/tmp`, `/var/tmp`, `C:\Temp`, etc.)
- Absolute paths outside every trusted root
- Network-mounted or non-existent paths

## Validation logic

When `run_script(path)` is invoked:

1. **Read the trust mode** once: trim and lower-case it. Any unknown, empty, or misspelled value means the strictest mode, `strict-no-symlinks`.
2. **Take the trusted roots** from explicit configuration (`ORCHESTRATOR_REPO_ROOT`), the package root, and the workspace. Never derive a root from the script's own path or its enclosing repository.
3. **Normalize** the path: resolve `.`, `..`, and links to an absolute canonical form.
4. **Check the allowlist**: permit only if the resolved path is inside `skills/`, `scripts/`, or `test-scripts/` of a trusted root.
5. **Links**: in `strict-no-symlinks`, reject any path that passes through a link. The PowerShell pattern rejects links in every mode, because Windows PowerShell cannot resolve link targets reliably.

For `run_skill_script()`, also require that the skill name is a single path component and that the script resolves inside that skill's folder.

## Implementation

### Python implementation pattern

```python
import os
from pathlib import Path

ALLOWED = ("skills", "scripts", "test-scripts")
MODES = ("strict", "strict-no-symlinks", "permissive")


def trust_mode() -> str:
    mode = os.environ.get("ORCHESTRATOR_TRUST_MODE", "strict").strip().lower()
    return mode if mode in MODES else "strict-no-symlinks"


def validate_script_path(
    script_path: str, roots: list[Path], skill_name: str | None = None
) -> tuple[bool, str]:
    """roots: configured, package, and workspace roots. Never derived from script_path."""
    try:
        given = Path(script_path).absolute()
        resolved = given.resolve(strict=True)
    except (OSError, ValueError) as e:
        return False, f"Invalid path: {e}"

    if trust_mode() == "strict-no-symlinks" and os.path.normcase(str(given)) != os.path.normcase(str(resolved)):
        return False, f"Path uses a link or is not canonical: {given}"

    folders = ALLOWED
    if skill_name is not None:  # run_skill_script()
        if skill_name in ("", ".", "..") or Path(skill_name).name != skill_name:
            return False, f"Skill name is not a single path component: {skill_name}"
        folders = (f"skills/{skill_name}",)

    for root in roots:
        for name in folders:
            if resolved.is_relative_to(root.resolve() / name):
                return True, ""

    return False, f"Script path outside allowed locations: {resolved}"
```

### PowerShell implementation pattern

```powershell
function Test-ScriptPath {
    param (
        [string]$ScriptPath,
        [string[]]$Roots  # configured, package, and workspace roots; never derived from $ScriptPath
    )

    $Mode = "$env:ORCHESTRATOR_TRUST_MODE".Trim().ToLowerInvariant()
    if (-not $env:ORCHESTRATOR_TRUST_MODE) { $Mode = "strict" }
    if ($Mode -notin "strict", "strict-no-symlinks", "permissive") { $Mode = "strict-no-symlinks" }

    $Item = Get-Item -LiteralPath $ScriptPath -ErrorAction SilentlyContinue
    if (-not $Item) { return @{ Valid = $false; Reason = "Invalid path" } }

    # Windows PowerShell cannot resolve link targets reliably, so reject links in every mode
    $Full = $Roots | ForEach-Object { [IO.Path]::GetFullPath($_).TrimEnd('\', '/') }
    $Node = $Item
    while ($Node -and ($Full -notcontains $Node.FullName.TrimEnd('\', '/'))) {
        if ($Node.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            return @{ Valid = $false; Reason = "Path passes through a link" }
        }
        $Node = if ($Node -is [IO.FileInfo]) { $Node.Directory } else { $Node.Parent }
    }

    $Sep = [IO.Path]::DirectorySeparatorChar
    foreach ($Root in $Roots) {
        foreach ($Name in "skills", "scripts", "test-scripts") {
            $Dir = [IO.Path]::GetFullPath((Join-Path $Root $Name)) + $Sep
            if ($Item.FullName.StartsWith($Dir, [StringComparison]::OrdinalIgnoreCase)) {
                return @{ Valid = $true; Reason = "" }
            }
        }
    }

    return @{ Valid = $false; Reason = "Script path outside allowed locations: $($Item.FullName)" }
}
```

## Configuration

### Environment variables

- `ORCHESTRATOR_REPO_ROOT`: Explicit trusted root, in addition to the package root and the workspace
- `ORCHESTRATOR_TRUST_MODE`: Optional explicit mode control, case-insensitive:
  - `"strict"` (default when unset): Enforce allowlist rigorously
  - `"strict-no-symlinks"`: Strict + reject links; also used for any unrecognised value
  - `"permissive"`: Log warnings but allow execution (explicit opt-in only; not for production)

### Activation

Where the script tool can be changed or wrapped, add validation before execution. For example, in a `run_script()` function:

```python
def run_script(path: str, args: Optional[List[str]] = None, timeout: int = 30) -> str:
    """Run a script file with trust-boundary validation."""
    is_valid, reason = validate_script_path(path, trusted_roots())
    if not is_valid:
        if trust_mode() != "permissive":
            return f"Script execution blocked: {reason}"
        print(f"WARNING: {reason}", file=sys.stderr)

    # ... rest of script execution ...
```

## Exceptions and explicit trusted mode

For CI/CD pipelines or special workflows that need to run scripts outside the standard allowlist:

1. Set `ORCHESTRATOR_TRUST_MODE=permissive` in the CI environment
2. Document the exception with rationale in the CI configuration
3. Log all permissive-mode executions to an audit trail (optional but recommended)
4. Review permissive-mode logs periodically for anomalies

## Testing

Tests MUST validate:

1. ✓ Allowed paths (within `skills/`, `scripts/`, `test-scripts/`) execute successfully
2. ✓ Blocked absolute paths outside the repository are rejected
3. ✓ Path traversal attempts (e.g., `scripts/../../../etc/passwd`) are rejected
4. ✓ User home directory paths outside the allowlist are rejected
5. ✓ Temporary directory paths outside the allowlist are rejected
6. ✓ Relative paths that resolve outside the allowlist are rejected
7. ✓ Symlink resolution behavior is as documented (if strict-no-symlinks mode is implemented)
8. ✓ An unknown or empty trust mode blocks a script outside the allowlist
9. ✓ A script in an unrelated repository is rejected

See `hooks/test_trust_boundary.py` for comprehensive test coverage.

## Rollout

`strict` is the default from the first release. There is no permissive-by-default phase. Review blocked calls and fix false positives by moving the script or configuring a root.

## Backwards compatibility

- Existing uses of `run_skill_script()` and `run_script()` within `skills/`, `scripts/`, and `test-scripts/` require **no changes**.
- Legacy calls from outside those directories will see warnings in `permissive` mode or failures in `strict` mode.

## Related policies

- `Placeholder.Validation.md` — Validates template tokens in append-capable logging commands
- `Logging.Policy.md` — Defines logging level semantics

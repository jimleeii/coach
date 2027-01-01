# Orchestrator specification

Specification of a coordinator agent for AI coding clients.

| Folder | What it is |
|---|---|
| [docs/](docs/README.md) | Current package, v2.0 (requirements and design approved). Start here |
| [baseline-v1.0/](baseline-v1.0/README.md) | Archived v1.0 baseline, superseded |

## PowerShell helper scripts

**A PowerShell helper must pass on a native program's failure itself.** After a native call, check `$LASTEXITCODE`, or end the script with `exit $LASTEXITCODE`. Otherwise the request reports success, even if the script's last line is `cmd /c exit 7`.

```powershell
git fetch --quiet
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }   # without this line a failed fetch reports success

git merge --ff-only origin/main
exit $LASTEXITCODE                                # after the last call, pass its result on
```

Some programs, such as `robocopy`, return a non-zero code on success; test for the codes that mean failure.

An error that PowerShell displays, for example from `throw`, `Write-Error` or an unknown command, needs nothing extra: the request reports failure. Catch or silence an error that the script means to pass over.

## Development

Requires Python 3.12. The runtime has no third-party dependencies; the development tools are in the `dev` dependency group.

```
python -m venv .venv
.venv\Scripts\activate          # Windows (macOS/Linux: source .venv/bin/activate)
python -m pip install --group dev  # pytest and ruff (pip 25.1 or later)
```

| Task | Command |
|---|---|
| Run the tests | `python -m pytest` |
| Lint | `ruff check .` |
| Run from source | `python -I <checkout>/src/orchestrator/__main__.py <command>` |
| Build the native package | `python packaging/build.py --output-dir dist` |

Always run from source with `-I` and the file path. `python -m orchestrator` is unsafe in untrusted folders: it imports from the current folder and honours `PYTHONPATH`.

Build output goes to `dist/` (ignored by git). Nuitka is in the `build` dependency group.

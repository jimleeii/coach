# Orchestrator specification

Specification of a coordinator agent for AI coding clients.

| Folder | What it is |
|---|---|
| [docs/](docs/README.md) | Current package, v2.0 (requirements and design approved). Start here |
| [baseline-v1.0/](baseline-v1.0/README.md) | Archived v1.0 baseline, superseded |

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

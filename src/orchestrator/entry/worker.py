"""Hidden worker mode: runs one Python helper in this process (FR-SEC-02, FR-SEC-03).

It takes a skill name and a script name, never a path, passes the trust gate again and
enforces the timeout itself, so a direct call is checked and bounded too.
"""

import faulthandler
import runpy
import sys
import threading
import traceback
from collections.abc import Sequence
from pathlib import Path

from orchestrator.foundation import import_guard, locator, process_tree, values
from orchestrator.foundation.diagnostics import Diagnostics
from orchestrator.foundation.values import Interpreter
from orchestrator.services import trust_gate

_FAILED = 1
_USAGE_ERROR = 2
_BACKSTOP_SECONDS = 1


def main(argv: Sequence[str]) -> int:
    sys.dont_write_bytecode = True  # a helper's imports must add no file to the package
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    if len(argv) < 2:
        print("worker mode takes a skill name and a script name", file=sys.stderr)
        return _USAGE_ERROR
    skill, script, *args = argv
    diagnostics = Diagnostics.open(Path.cwd())
    try:
        process_tree.contain_current_process()
    except OSError as error:
        diagnostics.warn("worker", f"child processes may outlive a timeout: {error}")
    decision = trust_gate.authorize(skill, script, diagnostics=diagnostics, report_warnings=False)
    if isinstance(decision, trust_gate.Denial):
        return _FAILED  # the gate has written the denial record
    if decision.interpreter is not Interpreter.PRODUCT_WORKER:
        print("denied: the worker runs Python helpers only", file=sys.stderr)
        return _FAILED
    locator.remove_build_tool_variables()
    # The gate has verified a package skill, so its own modules may be imported.
    import_guard.allow(locator.package_root() / values.SKILLS_DIRECTORY / skill)
    _bound(values.SCRIPT_TIMEOUT_SECONDS)
    return _run(decision.path, args)


def _bound(timeout: float) -> None:
    """Never cancelled: it also covers threads the helper leaves running."""

    def expire() -> None:
        print(f"helper timed out after {timeout:g} s", file=sys.stderr, flush=True)
        process_tree.exit_tree(_FAILED)

    timer = threading.Timer(timeout, expire)
    timer.daemon = True
    timer.start()
    # Works even when the helper holds the interpreter lock.
    faulthandler.dump_traceback_later(timeout + _BACKSTOP_SECONDS, exit=True)


def _run(path: Path, args: Sequence[str]) -> int:
    sys.argv = [str(path), *args]
    sys.path.insert(0, str(path.parent))
    try:
        runpy.run_path(str(path), run_name="__main__")
    except ModuleNotFoundError as error:
        print(f"missing module '{error.name}': not part of the product", file=sys.stderr)
        return _FAILED
    except Exception:  # noqa: BLE001 - the helper's own failure, reported to its caller
        traceback.print_exc()
        return _FAILED
    finally:
        sys.stdout.flush()
    return 0

"""Command Gateway (C-04), R0: ``init`` and ``request``. One JSON document per call."""

import argparse
import contextlib
import json
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from orchestrator.entry import worker
from orchestrator.entry.result import Error, ErrorCode, Result, ScriptOutput, Status
from orchestrator.foundation import locator, powershell_errors, values
from orchestrator.foundation.diagnostics import Diagnostics
from orchestrator.foundation.values import Interpreter
from orchestrator.services import initializer, trust_gate

_COMPONENT = "gateway"
_OPERATIONS = ("init", "request")
_USAGE = (
    "usage: orchestrator init --workspace <dir> | "
    "orchestrator request --workspace <dir> [--skill <name> --script <file> [-- <args>...]]"
)


@dataclass(frozen=True)
class Invocation:
    operation: str
    workspace: Path
    skill: str | None = None
    script: str | None = None
    args: tuple[str, ...] = ()


class UsageError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise UsageError(message)


def parse(argv: Sequence[str]) -> Invocation:
    """Validate the command line; everything after ``--`` belongs to the script."""
    head, separator, args = list(argv), False, []
    if "--" in head:
        cut = head.index("--")
        head, separator, args = head[:cut], True, head[cut + 1 :]
    if not head or head[0] not in _OPERATIONS:
        raise UsageError("expected 'init' or 'request'")
    operation = head[0]
    parser = _Parser(add_help=False, allow_abbrev=False)
    parser.add_argument("--workspace", required=True)
    if operation == "request":
        parser.add_argument("--skill")
        parser.add_argument("--script")
    options = parser.parse_args(head[1:])
    skill, script = getattr(options, "skill", None), getattr(options, "script", None)
    if (skill is None) != (script is None):
        raise UsageError("--skill and --script go together")
    if separator and script is None:
        raise UsageError("script arguments need --skill and --script")
    try:
        workspace = locator.workspace_root(options.workspace)
    except (OSError, ValueError) as error:
        raise UsageError("--workspace is not an existing folder") from error
    return Invocation(operation, workspace, skill, script, tuple(args))


def main(argv: Sequence[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)
    if argv[:1] == [values.WORKER_COMMAND]:
        return worker.main(argv[1:])
    # Nothing but the result document may reach standard output (FR-CLI-01).
    with contextlib.redirect_stdout(sys.stderr):
        result = _execute(argv)
    _write(result)
    return result.exit_status


def _execute(argv: list[str]) -> Result:
    operation = argv[0] if argv and argv[0] in _OPERATIONS else "request"
    diagnostics = None
    try:
        try:
            invocation = parse(argv)
        except UsageError as error:
            message = f"{error}. {_USAGE}"
            return _failed(operation, ErrorCode.INVALID_INVOCATION, message, Status.INVALID)
        diagnostics = Diagnostics.open(invocation.workspace)
        diagnostics.debug(_COMPONENT, json.dumps(argv))
        return _perform(invocation, diagnostics)
    except (Exception, KeyboardInterrupt) as error:  # noqa: BLE001 - still one document
        fault = type(error).__name__
        if diagnostics is None:
            print(f"orchestrator warning [{_COMPONENT}] crashed: {fault}", file=sys.stderr)
        else:
            diagnostics.warn(_COMPONENT, f"crashed: {fault}")
        return _failed(operation, ErrorCode.INTERNAL_ERROR, f"internal error: {fault}")


def _perform(invocation: Invocation, diagnostics: Diagnostics) -> Result:
    operation = invocation.operation
    # A name added to _OPERATIONS needs its own handling here, never a silent success.
    if operation not in ("init", "request"):
        raise NotImplementedError(f"no handling for operation '{operation}'")
    # Every plan phase initializes before anything could be persisted (FR-SEC-06).
    try:
        initializer.initialize(invocation.workspace, diagnostics=diagnostics)
    except initializer.InitializationError as error:
        diagnostics.warn(_COMPONENT, str(error))
        return _failed(operation, ErrorCode.INITIALIZATION_FAILED, str(error))
    if invocation.skill is None or invocation.script is None:
        return Result(operation)

    outcome = trust_gate.run_script(
        invocation.skill,
        invocation.script,
        invocation.args,
        cwd=invocation.workspace,
        diagnostics=diagnostics,
    )
    if isinstance(outcome, trust_gate.Denial):
        return _failed(operation, ErrorCode.SCRIPT_DENIED, outcome.reason)
    launch = outcome.launch
    if launch.timed_out:
        message = f"the script exceeded the {outcome.timeout:g} s timeout"
        diagnostics.warn(_COMPONENT, message)
        return _failed(operation, ErrorCode.SCRIPT_TIMEOUT, message)
    diagnostics.debug(_COMPONENT, json.dumps([launch.stdout, launch.stderr]))
    output = ScriptOutput(invocation.skill, invocation.script, launch.exit_code, launch.stdout)
    message = _script_failure(outcome)
    if message is None:
        return Result(operation, outputs=(output,))
    error = Error(ErrorCode.SCRIPT_FAILED, message)
    return Result(operation, Status.FAILURE, (output,), (error,))


def _script_failure(outcome: trust_gate.Completion) -> str | None:
    """Why a finished script failed, or None. The text is returned, not logged."""
    launch = outcome.launch
    reported = None
    if outcome.interpreter is Interpreter.WINDOWS_SHELL:
        # A successful script may redirect a program's warnings, which is not its failure.
        ignore = launch.exit_code == 0
        reported = powershell_errors.reported_error(launch.stderr, ignore_native=ignore)
    if launch.exit_code == 0:
        return None if reported is None else f"the script reported an error: {reported.message}"
    # The last error line names a missing module; PowerShell's ends with an error record.
    detail = launch.stderr.strip().rsplit("\n", 1)[-1]
    if reported is not None and reported.ends_output:
        detail = reported.message
    return f"the script exited with {launch.exit_code}" + (f": {detail}" if detail else "")


def _failed(
    operation: str, code: ErrorCode, message: str, status: Status = Status.FAILURE
) -> Result:
    return Result(operation, status, errors=(Error(code, message),))


def _write(result: Result) -> None:
    """UTF-8 whatever the console code page is."""
    text = json.dumps(result.to_document(), ensure_ascii=False) + "\n"
    data = text.encode("utf-8", errors="backslashreplace")
    sys.stdout.flush()
    sys.stdout.buffer.write(data)
    sys.stdout.buffer.flush()

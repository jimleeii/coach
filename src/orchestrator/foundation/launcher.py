"""Bounded Process Launcher (C-14): the only code that starts a process.

Argument lists only, never a shell, always a timeout, no execution-policy flag.
"""

import os
import subprocess
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from orchestrator.foundation.process_tree import ProcessTree

# Build-tool, Python and .NET runtime variables; the last four can inject code.
_REMOVED_PREFIXES = ("NUITKA_", "PYTHON", "COR_", "CORECLR_", "COMPLUS_", "DOTNET_")
_DRAIN_SECONDS = 5


@dataclass(frozen=True)
class LaunchResult:
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool


def clean_environment(
    environment: Mapping[str, str], overrides: Mapping[str, str] | None = None
) -> dict[str, str]:
    """The child environment without build-tool or runtime variables, then ``overrides``."""
    overrides = overrides or {}
    replaced = {name.upper() for name in overrides}
    kept = {
        name: value
        for name, value in environment.items()
        if not name.upper().startswith(_REMOVED_PREFIXES) and name.upper() not in replaced
    }
    return {**kept, **overrides}


def run(
    argv: Sequence[str],
    *,
    timeout: float,
    cwd: Path,
    overrides: Mapping[str, str] | None = None,
) -> LaunchResult:
    """Run ``argv`` to completion or kill its whole process tree at ``timeout``.

    Raises OSError when the program cannot be started.
    """
    if isinstance(argv, str):
        raise TypeError("argv must be a list of arguments, not a command line")
    if Path(argv[0]).suffix.lower() in (".bat", ".cmd"):
        raise ValueError("batch files are run by a shell and are not allowed")
    if not timeout or timeout <= 0:
        raise ValueError("a positive timeout is required")
    # No ``with`` block: leaving it closes the pipes, which waits for whoever holds them.
    process = subprocess.Popen(
        list(argv),
        shell=False,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=cwd,
        env=clean_environment(os.environ, overrides or {}),
        **ProcessTree.OPTIONS,
    )
    tree = None
    drained = True
    try:
        tree = ProcessTree(process)
        try:
            out, err = process.communicate(timeout=timeout)
            timed_out = False
        except subprocess.TimeoutExpired:
            timed_out = True
            tree.kill()
            try:
                out, err = process.communicate(timeout=_DRAIN_SECONDS)
            except subprocess.TimeoutExpired:
                # Something outside the tree holds the pipes; their readers stay behind.
                drained = False
                out, err = b"", b""
                process.wait(timeout=_DRAIN_SECONDS)
    finally:
        if tree is not None:
            tree.kill()
        elif process.poll() is None:
            process.kill()
        if drained:
            process.stdout.close()
            process.stderr.close()
    return LaunchResult(process.returncode, _text(out), _text(err), timed_out)


def _text(data: bytes) -> str:
    return data.decode("utf-8", errors="replace").replace("\r\n", "\n")

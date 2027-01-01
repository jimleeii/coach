"""CG-12: every process launch in shipped code goes through the reviewed launcher module."""

from __future__ import annotations

import ast
import re
from collections.abc import Iterator
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCANNED_DIRS = ("src", "scripts", "skills")
LAUNCHER = "src/orchestrator/foundation/launcher.py"

SUBPROCESS_CHECKED = frozenset({"run", "call", "check_call", "check_output"})
WAIT_METHODS = frozenset({"communicate", "wait"})
PROCESS_MODULES = frozenset({"subprocess", "multiprocessing", "pty", "_winapi", "_posixsubprocess"})
OS_MODULES = frozenset({"os", "posix", "nt"})
LAUNCHER_MODULE = "orchestrator.foundation.launcher"
LAUNCH_RUN = f"{LAUNCHER_MODULE}.run"
PROCESS_POOL = "concurrent.futures.ProcessPoolExecutor"
LOOP_METHODS = frozenset({"subprocess_exec", "subprocess_shell"})
TRUST_GATE = "src/orchestrator/services/trust_gate.py"
POWERSHELL_PATTERNS = (re.compile(r"-executionpolicy", re.IGNORECASE), re.compile(r"\bBypass\b"))


def _is_forbidden_os_name(name: str) -> bool:
    return name in {"system", "popen", "startfile", "fork", "forkpty"} or name.startswith(
        ("spawn", "posix_spawn", "exec")
    )


def _is_forbidden_module(name: str) -> bool:
    """Modules that start processes; only the launcher may import them."""
    top = name.split(".")[0]
    return top in PROCESS_MODULES or name == "asyncio.subprocess" or name == PROCESS_POOL


def _module_of(node: ast.ImportFrom, relpath: str) -> str:
    """The absolute module an ``from ... import`` names."""
    if not node.level:
        return node.module or ""
    parts = relpath.removeprefix("src/").removesuffix(".py").split("/")[: -node.level]
    return ".".join([*parts, node.module] if node.module else parts)


def _aliases(tree: ast.AST, relpath: str) -> dict[str, str]:
    """Local name to imported dotted name, for every import in the module."""
    names: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    names[alias.asname] = alias.name
                else:
                    top = alias.name.split(".")[0]
                    names[top] = top
        elif isinstance(node, ast.ImportFrom):
            module = _module_of(node, relpath)
            for alias in node.names:
                names[alias.asname or alias.name] = f"{module}.{alias.name}"
    return names


def _dotted_name(node: ast.expr, aliases: dict[str, str]) -> str | None:
    """The imported name an expression refers to, with aliases resolved."""
    if isinstance(node, ast.Name):
        return aliases.get(node.id)
    if isinstance(node, ast.Attribute):
        owner = _dotted_name(node.value, aliases)
        return f"{owner}.{node.attr}" if owner else None
    return None


def _is_bounded(call: ast.Call) -> bool:
    """A ``timeout=`` that is not literally None."""
    return any(
        kw.arg == "timeout" and not (isinstance(kw.value, ast.Constant) and kw.value.value is None)
        for kw in call.keywords
    )


def _is_call_to(node: ast.AST, *builtins: str) -> bool:
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in builtins
        and len(node.args) >= 2
    )


def _attribute_owners(tree: ast.AST) -> set[int]:
    """Nodes only read through: ``x`` in ``x.name``, ``getattr(x, ...)``, ``hasattr(x, ...)``."""
    owners: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            owners.add(id(node.value))
        elif _is_call_to(node, "getattr", "hasattr"):
            owners.add(id(node.args[0]))
    return owners


def scan_source(source: str, relpath: str) -> list[str]:
    """Return a list of launch-policy violations found in one Python module."""
    try:
        tree = ast.parse(source, filename=relpath)
    except SyntaxError as exc:
        return [f"{relpath}:{exc.lineno}: syntax error"]

    is_launcher = relpath == LAUNCHER
    problems: list[str] = []

    def report(node: ast.AST, message: str) -> None:
        problems.append(f"{relpath}:{getattr(node, 'lineno', 0)}: {message}")

    aliases = _aliases(tree, relpath)
    owners = _attribute_owners(tree)

    def check_launch_reference(node: ast.AST, dotted: str) -> None:
        if dotted == LAUNCH_RUN and relpath != TRUST_GATE:
            report(node, "launcher.run outside the trust gate")

    for node in ast.walk(tree):
        if isinstance(node, ast.Name | ast.Attribute):
            dotted = _dotted_name(node, aliases) or ""
            check_launch_reference(node, dotted)
            if dotted == "importlib.import_module":
                report(node, "importlib.import_module is forbidden")
            if dotted in OS_MODULES | {LAUNCHER_MODULE} and id(node) not in owners:
                if isinstance(node.ctx, ast.Load):
                    report(node, f"{dotted} used as a value")
        if (isinstance(node, ast.Name) and node.id == "__import__") or (
            isinstance(node, ast.Attribute) and node.attr == "__import__"
        ):
            report(node, "__import__ is forbidden")

        if isinstance(node, ast.Attribute) and not is_launcher:
            owner = _dotted_name(node.value, aliases)
            if owner and node.attr in OS_MODULES | {"subprocess"}:
                report(node, f"{node.attr} reached through another module ({owner})")
            if node.attr in LOOP_METHODS:
                report(node, f"{node.attr} outside the launcher module")
            if _dotted_name(node, aliases) == PROCESS_POOL:
                report(node, f"{PROCESS_POOL} outside the launcher module")

        if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant):
            wanted = str(node.slice.value)
            if _dotted_name(node.value, aliases) == "sys.modules" and (
                wanted in OS_MODULES | {LAUNCHER_MODULE} or _is_forbidden_module(wanted)
            ):
                report(node, f"sys.modules[{wanted!r}] is forbidden")

        if _is_call_to(node, "getattr") and len(node.args) >= 2:
            target = _dotted_name(node.args[0], aliases)
            if target in OS_MODULES | {LAUNCHER_MODULE}:
                wanted = node.args[1]
                if not isinstance(wanted, ast.Constant):
                    report(node, f"getattr on {target} with a computed name")
                elif target in OS_MODULES and _is_forbidden_os_name(str(wanted.value)):
                    report(node, f"{target}.{wanted.value} is forbidden")
                else:
                    check_launch_reference(node, f"{target}.{wanted.value}")

        if isinstance(node, ast.Call):
            for kw in node.keywords:
                if kw.arg == "shell" and not (
                    isinstance(kw.value, ast.Constant) and kw.value.value is False
                ):
                    report(node, "shell= must be absent or False")
            func = node.func
            owner, _, name = (_dotted_name(func, aliases) or "").rpartition(".")
            if owner == "subprocess" and name in SUBPROCESS_CHECKED:
                if not _is_bounded(node):
                    report(node, f"subprocess.{name} without timeout=")
            if f"{owner}.{name}" == LAUNCH_RUN and not _is_bounded(node):
                report(node, "launcher.run without timeout=")
            if is_launcher and isinstance(func, ast.Attribute) and func.attr in WAIT_METHODS:
                if not _is_bounded(node):
                    report(node, f"launcher {func.attr} without timeout=")

        elif isinstance(node, ast.Attribute):
            owner, _, name = (_dotted_name(node, aliases) or "").rpartition(".")
            if owner in OS_MODULES and _is_forbidden_os_name(name):
                report(node, f"{owner}.{name} is forbidden")
            if owner == "asyncio" and name.startswith("create_subprocess") and not is_launcher:
                report(node, f"asyncio.{name} outside the launcher module")
            if owner == "subprocess" and name == "Popen" and not is_launcher:
                report(node, "subprocess.Popen outside the launcher module")

        elif isinstance(node, ast.Import):
            for alias in node.names:
                if _is_forbidden_module(alias.name) and not is_launcher:
                    report(node, f"{alias.name} imported outside the launcher module")

        elif isinstance(node, ast.ImportFrom):
            module = _module_of(node, relpath)
            for alias in node.names:
                full = f"{module}.{alias.name}"
                check_launch_reference(node, full)
                if module in OS_MODULES and (
                    alias.name == "*" or _is_forbidden_os_name(alias.name)
                ):
                    report(node, f"{full} is forbidden")
                if is_launcher:
                    continue
                if full == "subprocess.Popen":
                    report(node, "subprocess.Popen outside the launcher module")
                elif full.startswith("asyncio.create_subprocess"):
                    report(node, f"{full} outside the launcher module")
                elif _is_forbidden_module(module) or _is_forbidden_module(full):
                    report(node, f"{full} imported outside the launcher module")

        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            if any(pattern.search(node.value) for pattern in POWERSHELL_PATTERNS):
                report(node, "PowerShell execution-policy bypass text")

    return problems


def _scanned_files() -> Iterator[Path]:
    for directory in SCANNED_DIRS:
        base = ROOT / directory
        if base.is_dir():
            yield from sorted(base.rglob("*.py"))


@pytest.mark.parametrize(
    ("source", "relpath", "expected"),
    [
        (
            "import subprocess\nsubprocess.run(['git'], shell=True, timeout=5)\n",
            "src/orchestrator/a.py",
            "shell=",
        ),
        ("import os\nos.system('dir')\n", "src/orchestrator/a.py", "os.system"),
        ("import os\nos.popen('dir')\n", "src/orchestrator/a.py", "os.popen"),
        ("import os\nos.spawnv(0, 'x', ['x'])\n", "src/orchestrator/a.py", "os.spawnv"),
        ("import os\nos.execv('x', ['x'])\n", "src/orchestrator/a.py", "os.execv"),
        ("import os\nos.startfile('x.txt')\n", "src/orchestrator/a.py", "os.startfile"),
        ("from os import system\n", "src/orchestrator/a.py", "os.system"),
        (
            "import subprocess\nsubprocess.run(['x'])\n",
            "src/orchestrator/a.py",
            "subprocess.run without timeout",
        ),
        (
            "import subprocess\nsubprocess.check_output(['x'])\n",
            "src/orchestrator/a.py",
            "subprocess.check_output without timeout",
        ),
        (
            "import subprocess\np = subprocess.Popen(['x'])\n",
            "src/orchestrator/a.py",
            "subprocess.Popen outside",
        ),
        ("from subprocess import Popen\n", "scripts/a.py", "subprocess.Popen outside"),
        ("CMD = ['powershell', '-ExecutionPolicy', 'Bypass']\n", "scripts/a.py", "PowerShell"),
        (
            "import subprocess\np = subprocess.Popen(['x'])\np.communicate()\n",
            LAUNCHER,
            "communicate without timeout",
        ),
        (
            "import subprocess\np = subprocess.Popen(['x'])\np.wait()\n",
            LAUNCHER,
            "wait without timeout",
        ),
        ("import subprocess as sp\nsp.run(['x'])\n", "src/orchestrator/a.py", "subprocess"),
        ("from subprocess import run\nrun(['x'])\n", "src/orchestrator/a.py", "subprocess"),
        ("import subprocess\n", "skills/a/b.py", "subprocess imported outside"),
        ("import multiprocessing as mp\n", "scripts/a.py", "multiprocessing imported outside"),
        ("from multiprocessing import Process\n", "scripts/a.py", "multiprocessing"),
        ("import os as o\no.system('dir')\n", "src/orchestrator/a.py", "os.system"),
        ("import os.path\nos.system('dir')\n", "src/orchestrator/a.py", "os.system"),
        (
            "import asyncio\nasyncio.create_subprocess_exec('x')\n",
            "src/orchestrator/a.py",
            "asyncio.create_subprocess_exec",
        ),
        (
            "import asyncio as a\na.create_subprocess_shell('x')\n",
            "src/orchestrator/a.py",
            "asyncio.create_subprocess_shell",
        ),
        (
            "from asyncio import create_subprocess_exec as go\n",
            "src/orchestrator/a.py",
            "asyncio.create_subprocess_exec",
        ),
        (
            "from asyncio import subprocess\n",
            "src/orchestrator/a.py",
            "asyncio.subprocess",
        ),
        (
            "import subprocess as sp\np = sp.Popen(['x'])\np.wait()\n",
            LAUNCHER,
            "wait without timeout",
        ),
        (
            "import subprocess as sp\nsp.run(['x'])\n",
            LAUNCHER,
            "subprocess.run without timeout",
        ),
        # Unbounded launches
        (
            "import subprocess\nsubprocess.run(['x'], timeout=None)\n",
            LAUNCHER,
            "subprocess.run without timeout",
        ),
        (
            "import subprocess\np = subprocess.Popen(['x'])\np.communicate(timeout=None)\n",
            LAUNCHER,
            "communicate without timeout",
        ),
        (
            "from orchestrator.foundation import launcher\n"
            "launcher.run(['x'], timeout=None, cwd=c)\n",
            "src/orchestrator/services/trust_gate.py",
            "launcher.run without timeout",
        ),
        # Only the trust gate (C-13) launches helper scripts
        (
            "from orchestrator.foundation import launcher\nlauncher.run(['x'], timeout=5)\n",
            "src/orchestrator/services/a.py",
            "outside the trust gate",
        ),
        (
            "from orchestrator.foundation.launcher import run\n",
            "src/orchestrator/services/a.py",
            "outside the trust gate",
        ),
        (
            "from ..foundation import launcher as go\ngo.run(['x'], timeout=5)\n",
            "src/orchestrator/services/a.py",
            "outside the trust gate",
        ),
        (
            "import orchestrator.foundation.launcher\n"
            "orchestrator.foundation.launcher.run(['x'], timeout=5)\n",
            "src/orchestrator/services/a.py",
            "outside the trust gate",
        ),
        # Other ways to start a process
        ("import os\nos.posix_spawn('x', ['x'], {})\n", "src/orchestrator/a.py", "os.posix_spawn"),
        ("from os import posix_spawnp\n", "src/orchestrator/a.py", "os.posix_spawnp"),
        ("import os\nos.fork()\n", "src/orchestrator/a.py", "os.fork"),
        ("import os\nos.forkpty()\n", "src/orchestrator/a.py", "os.forkpty"),
        ("import posix\nposix.system('x')\n", "src/orchestrator/a.py", "posix.system"),
        ("import pty\npty.spawn('x')\n", "src/orchestrator/a.py", "pty imported outside"),
        ("from os import *\n", "src/orchestrator/a.py", "os.*"),
        # Indirect access
        ("__import__('os').system('x')\n", "src/orchestrator/a.py", "__import__"),
        (
            "import importlib\nimportlib.import_module('subprocess')\n",
            "src/orchestrator/a.py",
            "import_module",
        ),
        (
            "from importlib import import_module as load\nload(name)\n",
            "src/orchestrator/a.py",
            "import_module",
        ),
        ("import os\ngetattr(os, 'system')('x')\n", "src/orchestrator/a.py", "os.system"),
        ("import os\ngetattr(os, name)('x')\n", "src/orchestrator/a.py", "getattr"),
        ("import os\nf = os\nf.system('x')\n", "src/orchestrator/a.py", "os used as a value"),
        (
            "from orchestrator.foundation import launcher\nlauncher.subprocess.run(['x'])\n",
            "src/orchestrator/a.py",
            "through another module",
        ),
        ("import os\nos.path.os.system('x')\n", "src/orchestrator/a.py", "through another module"),
        (
            "import asyncio\nasyncio.subprocess.create_subprocess_exec('x')\n",
            "src/orchestrator/a.py",
            "through another module",
        ),
        (
            "import asyncio\nasyncio.get_running_loop().subprocess_exec(p, 'x')\n",
            "src/orchestrator/a.py",
            "subprocess_exec",
        ),
        ("loop.subprocess_shell(p, 'x')\n", "src/orchestrator/a.py", "subprocess_shell"),
        (
            "import concurrent.futures\nconcurrent.futures.ProcessPoolExecutor()\n",
            "src/orchestrator/a.py",
            "ProcessPoolExecutor",
        ),
        (
            "from concurrent import futures\nfutures.ProcessPoolExecutor()\n",
            "src/orchestrator/a.py",
            "ProcessPoolExecutor",
        ),
        (
            "import builtins\nbuiltins.__import__('os').system('x')\n",
            "src/orchestrator/a.py",
            "__import__",
        ),
        ("import sys\nsys.modules['os'].system('x')\n", "src/orchestrator/a.py", "sys.modules"),
        (
            "from sys import modules\nmodules['subprocess'].run(['x'])\n",
            "src/orchestrator/a.py",
            "sys.modules",
        ),
    ],
)
def test_seeded_bad_source_is_flagged(source: str, relpath: str, expected: str) -> None:
    problems = scan_source(source, relpath)
    assert any(expected in problem for problem in problems), problems


@pytest.mark.parametrize(
    ("source", "relpath"),
    [
        (
            "import subprocess\nsubprocess.run(['x'], timeout=5, check=True)\n",
            LAUNCHER,
        ),
        ("import os\nos.path.join('a', 'b')\n", "src/orchestrator/a.py"),
        (
            "import subprocess\np = subprocess.Popen(['x'])\n"
            "p.communicate(timeout=30)\np.wait(timeout=30)\n",
            LAUNCHER,
        ),
        ("import subprocess\nsubprocess.Popen(['x'])\n", LAUNCHER),
        (
            "from orchestrator.foundation import launcher\n"
            "launcher.run(['x'], timeout=5, cwd=c)\nlauncher.console_encoding()\n",
            "src/orchestrator/services/trust_gate.py",
        ),
        (
            "from orchestrator.foundation import launcher\nlauncher.clean_environment({})\n",
            "src/orchestrator/services/a.py",
        ),
        ("import os\ngetattr(os, 'O_BINARY', 0)\nos.environ.get('A')\n", "src/orchestrator/a.py"),
        ("import os\nif hasattr(os, 'getuid'):\n    os.getuid()\n", "src/orchestrator/a.py"),
        (
            "import sys\nsys.modules.get(__name__)\nsys.modules['orchestrator']\n",
            "src/orchestrator/a.py",
        ),
        (
            "import concurrent.futures\nconcurrent.futures.ThreadPoolExecutor()\n",
            "src/orchestrator/a.py",
        ),
    ],
)
def test_seeded_good_source_passes(source: str, relpath: str) -> None:
    assert scan_source(source, relpath) == []


def test_shipped_tree_passes_launch_scan() -> None:
    problems: list[str] = []
    for path in _scanned_files():
        relpath = path.relative_to(ROOT).as_posix()
        problems.extend(scan_source(path.read_text(encoding="utf-8"), relpath))
    assert problems == []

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
PROCESS_MODULES = frozenset({"subprocess", "multiprocessing", "_winapi", "_posixsubprocess"})
POWERSHELL_PATTERNS = (re.compile(r"-executionpolicy", re.IGNORECASE), re.compile(r"\bBypass\b"))


def _is_forbidden_os_name(name: str) -> bool:
    return name in {"system", "popen", "startfile"} or name.startswith(("spawn", "exec"))


def _is_forbidden_module(name: str) -> bool:
    """Modules that start processes; only the launcher may import them."""
    top = name.split(".")[0]
    return (
        top in PROCESS_MODULES
        or name == "asyncio.subprocess"
        or name == "concurrent.futures.ProcessPoolExecutor"
    )


def _aliases(tree: ast.AST) -> dict[str, str]:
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
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            for alias in node.names:
                names[alias.asname or alias.name] = f"{node.module}.{alias.name}"
    return names


def _dotted_name(node: ast.expr, aliases: dict[str, str]) -> str | None:
    """The imported name an expression refers to, with aliases resolved."""
    if isinstance(node, ast.Name):
        return aliases.get(node.id)
    if isinstance(node, ast.Attribute):
        owner = _dotted_name(node.value, aliases)
        return f"{owner}.{node.attr}" if owner else None
    return None


def _has_keyword(call: ast.Call, name: str) -> bool:
    return any(kw.arg == name for kw in call.keywords)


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

    aliases = _aliases(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            for kw in node.keywords:
                if kw.arg == "shell" and not (
                    isinstance(kw.value, ast.Constant) and kw.value.value is False
                ):
                    report(node, "shell= must be absent or False")
            func = node.func
            owner, _, name = (_dotted_name(func, aliases) or "").rpartition(".")
            if owner == "subprocess" and name in SUBPROCESS_CHECKED:
                if not _has_keyword(node, "timeout"):
                    report(node, f"subprocess.{name} without timeout=")
            if is_launcher and isinstance(func, ast.Attribute) and func.attr in WAIT_METHODS:
                if not _has_keyword(node, "timeout"):
                    report(node, f"launcher {func.attr} without timeout=")

        elif isinstance(node, ast.Attribute):
            owner, _, name = (_dotted_name(node, aliases) or "").rpartition(".")
            if owner == "os" and _is_forbidden_os_name(name):
                report(node, f"os.{name} is forbidden")
            if owner == "asyncio" and name.startswith("create_subprocess") and not is_launcher:
                report(node, f"asyncio.{name} outside the launcher module")
            if owner == "subprocess" and name == "Popen" and not is_launcher:
                report(node, "subprocess.Popen outside the launcher module")

        elif isinstance(node, ast.Import):
            for alias in node.names:
                if _is_forbidden_module(alias.name) and not is_launcher:
                    report(node, f"{alias.name} imported outside the launcher module")

        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                full = f"{node.module}.{alias.name}"
                if node.module == "os" and _is_forbidden_os_name(alias.name):
                    report(node, f"os.{alias.name} is forbidden")
                if is_launcher:
                    continue
                if full == "subprocess.Popen":
                    report(node, "subprocess.Popen outside the launcher module")
                elif full.startswith("asyncio.create_subprocess"):
                    report(node, f"{full} outside the launcher module")
                elif _is_forbidden_module(node.module or "") or _is_forbidden_module(full):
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

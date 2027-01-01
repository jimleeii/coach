"""Regressions for defects found in the independent review of R0."""

import os
import signal
import subprocess
import sys
import time
import types
from pathlib import Path

import bootstrap
import pytest
from harness import document

from orchestrator.foundation import launcher, locator

_REAL_USER_DATA_DIR = locator.user_data_dir  # captured before the per-test redirection
CANARY = "PROMPT-CANARY-55d1e0"
MAIN = bootstrap.SRC / "orchestrator" / "__main__.py"


def guarded(code: str) -> str:
    """Child code that installs the test guard first."""
    setup = f"import sys; sys.path.append({str(bootstrap.SUPPORT)!r}); "
    return setup + "import guard; guard.install()\n" + code


# 1. ignore rule ------------------------------------------------------------


@pytest.mark.parametrize(
    "shipped",
    [b"x\r*", b"x\x0c*", "x\u2028*".encode(), b"*\n!*.md\n", b"*", b"\xff\xfe"],
    ids=["cr", "form-feed", "line-separator", "re-include", "no-newline", "not-utf8"],
)
def test_ignore_file_is_rewritten_to_exactly_ignore_all(product, shipped):
    subprocess.run(["git", "init", "-q"], cwd=product.workspace, check=True)
    store = product.workspace / ".wiki" / "orchestrator"
    store.mkdir(parents=True)
    (store / ".gitignore").write_bytes(shipped)
    assert product.run("init", "--workspace", str(product.workspace)).returncode == 0
    (store / "x").write_text("prompt", encoding="utf-8")
    (store / "Runbook.md").write_text("prompt", encoding="utf-8")
    assert (store / ".gitignore").read_bytes() == b"*\n"
    status = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all"],
        cwd=product.workspace,
        capture_output=True,
        text=True,
        check=True,
    )
    assert status.stdout == ""
    assert sorted(p.name for p in store.iterdir()) == [".gitignore", "Runbook.md", "x"]


# 2. concurrent appends -----------------------------------------------------


def test_concurrent_processes_lose_no_record(tmp_path):
    writers, records = 6, 500
    code = guarded(
        f"sys.path.insert(0, {str(bootstrap.SRC)!r})\n"
        "from pathlib import Path\n"
        "from orchestrator.foundation.diagnostics import Diagnostics\n"
        "channel = Diagnostics(Path(sys.argv[1]))\n"
        "sys.stdin.read()\n"
        f"for index in range({records}):\n"
        "    channel.warn('writer', f'{sys.argv[2]}:{index}')\n"
    )
    processes = [
        subprocess.Popen(
            [sys.executable, "-I", "-B", "-c", code, str(tmp_path), str(number)],
            stdin=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        for number in range(writers)
    ]
    for process in processes:
        process.stdin.close()  # start them together
    assert [process.wait(timeout=60) for process in processes] == [0] * writers
    lines = (tmp_path / "diagnostics.log").read_bytes().splitlines()
    assert len(lines) == writers * records
    assert all(line.startswith(b"{") and line.endswith(b"}") for line in lines)


# 3. safe source invocation -------------------------------------------------


def test_isolated_script_invocation_ignores_the_workspace(tmp_path):
    hostile = tmp_path / "hostile"
    sentinel = tmp_path / "sentinel"
    body = f"open({str(sentinel)!r}, 'w').close()\n"
    for name in ("argparse.py", "json.py", "orchestrator/__init__.py"):
        (hostile / name).parent.mkdir(parents=True, exist_ok=True)
        (hostile / name).write_text(body, encoding="utf-8")
    code = guarded(
        "import runpy\n"
        f"sys.argv = [{str(MAIN)!r}, 'nonsense']\n"
        f"runpy.run_path({str(MAIN)!r}, run_name='__main__')\n"
    )
    completed = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code],
        cwd=hostile,
        env={**os.environ, "PYTHONPATH": str(hostile)},
        capture_output=True,
        encoding="utf-8",
        timeout=60,
    )
    assert completed.returncode == 2
    assert document(completed)["status"] == "invalid"
    assert not sentinel.exists()


@pytest.mark.parametrize("name", ["__main__.py docstring", "README.md"])
def test_unsafe_module_invocation_is_documented(name):
    path = MAIN if name.startswith("__main__") else bootstrap.SRC.parent / "README.md"
    text = path.read_text(encoding="utf-8")
    assert "python -I" in text
    assert "src/orchestrator/__main__.py" in text
    assert "untrusted" in text


# 4. the workspace and package root are forbidden locations -----------------


@pytest.mark.parametrize("inside", ["workspace", "package"])
def test_data_folder_inside_a_forbidden_root_keeps_debug_off(product, inside):
    product.script("skills/demo/echo.py", "import sys\nprint(*sys.argv[1:])\n")
    product.data = getattr(product, inside) / "data"
    product.configure()
    completed = product.request("demo", "echo.py", CANARY, env={"ORCHESTRATOR_DEBUG": "1"})
    assert document(completed)["status"] == "success"
    assert "diagnostics location" in completed.stderr
    assert [p.name for p in product.data.iterdir()] == ["trust.toml"]
    assert CANARY.encode() not in (product.data / "trust.toml").read_bytes()


# 6. bounded drain ----------------------------------------------------------


def test_a_pipe_holder_outside_the_tree_does_not_stall_the_launcher(tmp_path):
    """Simulates an escaped process by making the tree kill end the direct child only."""
    pid_file = tmp_path / "pid"
    child = (
        "import subprocess, sys, time\n"
        "p = subprocess.Popen([sys.executable, '-I', '-S', '-c', 'import time; time.sleep(30)'])\n"
        f"open({str(pid_file)!r}, 'w').write(str(p.pid))\n"
        "time.sleep(30)\n"
    )
    code = guarded(
        f"sys.path.insert(0, {str(bootstrap.SRC)!r})\n"
        "from pathlib import Path\n"
        "from orchestrator.foundation import launcher\n"
        "class Leaky(launcher.ProcessTree):\n"
        "    def kill(self):\n"
        "        if sys.platform == 'win32' and self._job is not None:\n"
        "            import ctypes\n"
        "            from ctypes import wintypes\n"
        "            class Flags(ctypes.Structure):\n"
        "                _fields_ = [('raw', ctypes.c_byte * 16), ('flags', wintypes.DWORD),\n"
        "                            ('rest', ctypes.c_byte * 124)]\n"
        "            empty = Flags()\n"
        "            set_info = ctypes.windll.kernel32.SetInformationJobObject\n"
        "            set_info.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p,\n"
        "                                 wintypes.DWORD]\n"
        "            assert set_info(self._job, 9, ctypes.byref(empty), ctypes.sizeof(empty))\n"
        "            self._job = None\n"
        "        self._process.kill()\n"
        "launcher.ProcessTree = Leaky\n"
        "launcher._DRAIN_SECONDS = 1\n"
        f"argv = [sys.executable, '-I', '-S', '-c', {child!r}]\n"
        "result = launcher.run(argv, timeout=3, cwd=Path.cwd())\n"
        "print(result.timed_out)\n"
    )
    started = time.monotonic()
    try:
        completed = subprocess.run(
            [sys.executable, "-I", "-B", "-c", code],
            cwd=tmp_path,
            stdout=(tmp_path / "out").open("w"),
            stderr=subprocess.DEVNULL,
            timeout=60,
        )
        elapsed = time.monotonic() - started
    finally:
        if pid_file.exists():
            try:
                os.kill(int(pid_file.read_text()), signal.SIGTERM)
            except OSError:
                pass  # already gone
    assert completed.returncode == 0
    assert (tmp_path / "out").read_text().strip() == "True"
    assert elapsed < 15


# 7. child environment ------------------------------------------------------


@pytest.mark.parametrize(
    "name", ["COR_PROFILER", "CORECLR_PROFILER", "COMPlus_Version", "DOTNET_STARTUP_HOOKS"]
)
def test_dotnet_injection_variables_do_not_reach_children(name):
    assert launcher.clean_environment({name: "x", "PATH": "p"}) == {"PATH": "p"}


@pytest.mark.skipif(sys.platform != "win32", reason="Windows shell only")
def test_windows_shell_gets_the_system_module_path(product, monkeypatch):
    from orchestrator.foundation.diagnostics import Diagnostics
    from orchestrator.services import trust_gate

    product.script("skills/demo/x.ps1", "Write-Output 'x'\n")
    product.trust('mode = "strict"')
    monkeypatch.setenv("PSModulePath", str(product.workspace))
    seen = {}
    real = subprocess.Popen

    def spy(argv, **kwargs):
        seen.update(kwargs["env"])
        return real([sys.executable, "-I", "-S", "-c", "pass"], **kwargs)

    monkeypatch.setattr(launcher.subprocess, "Popen", spy)
    outcome = trust_gate.run_script(
        "demo", "x.ps1", [], cwd=product.workspace, diagnostics=Diagnostics(None)
    )
    assert isinstance(outcome, trust_gate.Completion)
    values = [value for key, value in seen.items() if key.upper() == "PSMODULEPATH"]
    assert len(values) == 1
    folders = [Path(part) for part in values[0].split(os.pathsep)]
    # First the system's own modules: a faster start on ARM64, and they cannot be shadowed.
    assert folders[0] == locator.windows_shell().parent / "Modules"
    assert all(folder.is_absolute() for folder in folders)
    assert all("WindowsPowerShell" in folder.parts for folder in folders)
    assert not any(folder.is_relative_to(product.base) for folder in folders)


# 9. unknown account ----------------------------------------------------------


def test_unknown_account_is_an_os_error(monkeypatch):
    def missing(uid):
        raise KeyError(uid)

    monkeypatch.setitem(sys.modules, "pwd", types.SimpleNamespace(getpwuid=missing))
    monkeypatch.setattr(os, "getuid", lambda: 4242, raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    with pytest.raises(OSError):
        _REAL_USER_DATA_DIR()


# PowerShell output and worker refusals ---------------------------------------


@pytest.mark.skipif(sys.platform != "win32", reason="Windows shell only")
def test_powershell_output_in_the_console_code_page_is_decoded(product):
    from orchestrator.foundation.diagnostics import Diagnostics
    from orchestrator.services import trust_gate

    product.script("skills/demo/e.ps1", "Write-Output ([string][char]0x00E9)\n")
    product.trust('mode = "strict"')
    outcome = trust_gate.run_script(
        "demo", "e.ps1", [], cwd=product.workspace, diagnostics=Diagnostics(None)
    )
    assert outcome.launch.stdout == "\u00e9\n"


def test_worker_refusal_of_a_non_python_script_is_recorded(product):
    product.script("skills/demo/x.ps1", "Write-Output 'ran'\n")
    product.trust('mode = "strict"')
    completed = product.worker("demo", "x.ps1")
    assert completed.returncode == 1
    assert "ran" not in completed.stdout
    log = (product.data / "diagnostics.log").read_text(encoding="utf-8")
    assert log.count('"denial"') == 1

"""A timeout ends everything a helper started, not only the helper (FR-SEC-03)."""

import json
import sys
import time
from pathlib import Path

import pytest
from harness import document

from orchestrator.foundation import launcher, locator

#: Not the virtual environment's redirector, which has its own rules for child processes.
_PYTHON = getattr(sys, "_base_executable", sys.executable)
#: Generous for a cold start on a slow runner. The grandchild waits longer than this.
_TIMEOUT = 15
_DELAY = 20


def late_writer(folder: Path) -> tuple[Path, Path, Path]:
    """A script that notes that it started, then leaves a sentinel if it is still alive."""
    script, started, sentinel = folder / "late.py", folder / "started", folder / "survived"
    script.write_text(
        f"import time\nopen({str(started)!r}, 'w').close()\ntime.sleep({_DELAY})\n"
        f"open({str(sentinel)!r}, 'w').close()\n",
        encoding="utf-8",
    )
    return script, started, sentinel


def assert_killed(started: Path, sentinel: Path) -> None:
    assert started.exists(), "the grandchild never ran, so the test proves nothing"
    # Wait until well after the grandchild would have written, had it lived.
    time.sleep(max(0, started.stat().st_mtime + _DELAY + 1 - time.time()))
    assert not sentinel.exists(), "the grandchild outlived the timeout"


def test_launcher_timeout_kills_grandchildren(tmp_path):
    script, started, sentinel = late_writer(tmp_path)
    parent = (
        "import subprocess, time\n"
        f"subprocess.Popen([{_PYTHON!r}, '-I', {str(script)!r}],\n"
        "                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n"
        "time.sleep(60)\n"
    )
    result = launcher.run([_PYTHON, "-I", "-c", parent], timeout=_TIMEOUT, cwd=tmp_path)
    assert result.timed_out
    assert_killed(started, sentinel)


def run_directly(script: Path) -> launcher.LaunchResult:
    """The script under PowerShell as the gate starts it, with its whole error output."""
    shell = [str(locator.windows_shell()), "-NoProfile", "-NonInteractive", "-File"]
    return launcher.run(
        [*shell, str(script), "there"],
        timeout=_TIMEOUT,
        cwd=script.parent,
        overrides={"PSModulePath": locator.windows_module_path()},
    )


@pytest.fixture
def powershell(product, monkeypatch):
    """The real Windows PowerShell under the machine's own execution policy."""
    if sys.platform != "win32":
        pytest.skip("Windows only")
    monkeypatch.delenv("PSExecutionPolicyPreference", raising=False)
    hello = product.script("skills/demo/hello.ps1", "Write-Output \"hello $($args[0])\"\n")
    completed = product.request("demo", "hello.ps1", "there")
    product.hello = document(completed)
    if completed.returncode != 0:
        direct = run_directly(hello)
        # The product returns only the last error line. The help topic is not translated,
        # and the message is wrapped, so line breaks are dropped.
        if "about_Execution_Policies" in direct.stderr.replace("\n", ""):
            pytest.skip("this machine's execution policy blocks scripts")
        pytest.fail(f"PowerShell helper failed: {json.dumps(product.hello)}\ndirect run: {direct}")
    return product


def test_powershell_helper_runs(powershell):
    assert powershell.hello["status"] == "success"
    assert powershell.hello["outputs"][0]["standardOutput"].strip() == "hello there"


def test_powershell_timeout_kills_grandchildren(powershell, tmp_path):
    script, started, sentinel = late_writer(tmp_path)
    powershell.script(
        "skills/demo/spawn.ps1",
        f"Start-Process -WindowStyle Hidden -FilePath '{_PYTHON}' "
        f"-ArgumentList '-I', '\"{script}\"'\nStart-Sleep -Seconds 60\n",
    )
    powershell.configure(timeout=_TIMEOUT)
    result = document(powershell.request("demo", "spawn.ps1"))
    assert result["errors"][0]["code"] == "script_timeout", result
    assert started.exists(), f"PowerShell did not reach the grandchild in {_TIMEOUT} s: {result}"
    assert_killed(started, sentinel)

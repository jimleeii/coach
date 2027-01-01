"""Root locator, launcher and shared values (C-22, C-14, C-10)."""

import os
import sys
import types
from pathlib import Path

import pytest

from orchestrator.foundation import launcher, locator, process_tree, values

ROOT = Path(__file__).resolve().parents[2]
_REAL_USER_DATA_DIR = locator.user_data_dir  # captured before the per-test redirection


def test_roots_come_from_the_source_not_the_working_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PATH", str(tmp_path))
    assert locator.package_root() == ROOT
    assert locator.install_root() == ROOT


def test_source_worker_is_isolated_from_site_packages():
    argv = locator.product_argv()
    assert argv[0] == sys.executable
    assert {"-I", "-S"} <= set(argv)
    assert Path(argv[-1]) == ROOT / "src" / "orchestrator" / "__main__.py"


def test_compiled_worker_is_the_named_binary_not_sys_executable(tmp_path, monkeypatch):
    name = "orchestrator.exe" if sys.platform == "win32" else "orchestrator"
    (tmp_path / name).write_bytes(b"")
    marker = types.SimpleNamespace(containing_dir=str(tmp_path))
    monkeypatch.setattr(locator, "_compiled", lambda: marker)
    monkeypatch.setattr(sys, "argv", ["orchestrator"])  # as found on a search path
    assert locator.product_argv() == [str(tmp_path / name)]
    assert locator.install_root() == tmp_path.resolve()
    assert locator.package_root() == ROOT / "src"  # the folder holding orchestrator/
    (tmp_path / name).unlink()
    with pytest.raises(FileNotFoundError):
        locator.product_argv()


def test_user_data_folder_ignores_the_environment(monkeypatch):
    """Computes the real path only; nothing is opened (the guard would raise)."""
    before = _REAL_USER_DATA_DIR()
    for name in ("HOME", "USERPROFILE", "LOCALAPPDATA", "APPDATA", "XDG_DATA_HOME"):
        monkeypatch.setenv(name, str(ROOT / "evil"))
    assert _REAL_USER_DATA_DIR() == before
    assert before.name.lower() == "orchestrator"


def test_child_environment_drops_build_tool_and_runtime_variables():
    given = {"NUITKA_ONEFILE_PARENT": "1", "PythonPath": "x", "PATH": "p"}
    assert launcher.clean_environment(given) == {"PATH": "p"}


def test_build_tool_variables_leave_the_process_environment(monkeypatch):
    monkeypatch.setenv("NUITKA_ONEFILE_PARENT", "1")
    monkeypatch.setenv("LD_LIBRARY_PATH", "mine")
    locator.remove_build_tool_variables()
    assert "NUITKA_ONEFILE_PARENT" not in os.environ
    assert os.environ["LD_LIBRARY_PATH"] == "mine"


@pytest.mark.parametrize(
    ("group", "compiled", "ours"),
    [(100, False, True), (50, False, False), (50, True, True), (7, True, False)],
)
def test_a_onefile_worker_stays_in_the_group_its_bootstrap_leads(
    group, compiled, ours, monkeypatch
):
    """POSIX rule, checked on every platform: own pid 100, parent (the bootstrap) 50."""
    monkeypatch.setattr(process_tree.os, "getpgrp", lambda: group, raising=False)
    monkeypatch.setattr(process_tree.os, "getpid", lambda: 100)
    monkeypatch.setattr(process_tree.os, "getppid", lambda: 50)
    monkeypatch.setattr(locator, "is_compiled", lambda: compiled)
    assert process_tree._group_is_ours() is ours


@pytest.mark.parametrize(
    ("argv", "timeout", "error"),
    [("cmd /c x", 1, TypeError), (["x.cmd"], 1, ValueError), (["x"], 0, ValueError)],
)
def test_launcher_refuses_shell_forms_and_unbounded_launches(argv, timeout, error, tmp_path):
    with pytest.raises(error):
        launcher.run(argv, timeout=timeout, cwd=tmp_path)


def test_launcher_bounds_a_hung_child(tmp_path):
    argv = [sys.executable, "-I", "-S", "-c", "import time; time.sleep(60)"]
    result = launcher.run(argv, timeout=1, cwd=tmp_path)
    assert result.timed_out
    assert result.exit_code != 0


def test_fixed_policy_values():
    assert values.SCRIPT_TIMEOUT_SECONDS == 30
    assert values.DIAGNOSTICS_MAX_BYTES == 10 * 1024 * 1024
    assert dict(values.INTERPRETERS) == {".py": "product-worker", ".ps1": "windows-shell"}
    assert list(values.TrustMode) == ["strict", "strict-no-symlinks"]


def test_unpack_folder_ignores_the_environment(monkeypatch):
    """The expected folder comes from the account, as the data folder does."""
    monkeypatch.setattr(locator.package_manifest, "UNPACK_PARTS", ("orchestrator-runtime", "1"))
    before = locator.unpack_root()
    for name in ("HOME", "USERPROFILE", "LOCALAPPDATA", "XDG_CACHE_HOME"):
        monkeypatch.setenv(name, str(ROOT / "evil"))
    assert locator.unpack_root() == before
    assert before.parts[-2:] == ("orchestrator-runtime", "1")


def test_output_that_is_not_utf8_is_read_in_the_fallback_encoding(tmp_path):
    """One UTF-8 line and one code-page line, as a script and its child program may write."""
    code = "import sys; sys.stdout.buffer.write(b'\\xc3\\xa9\\r\\n\\x82\\r\\n')"
    argv = [sys.executable, "-I", "-S", "-c", code]
    result = launcher.run(argv, timeout=30, cwd=tmp_path, fallback_encoding="cp437")
    assert result.stdout == "\u00e9\n\u00e9\n"
    assert launcher.run(argv, timeout=30, cwd=tmp_path).stdout == "\u00e9\n\ufffd\n"

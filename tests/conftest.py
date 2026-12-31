"""Hermetic harness (C-30): temporary fixtures, no network, no real user data, clean tree."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests" / "support")]

import guard  # noqa: E402
from harness import Product  # noqa: E402

from orchestrator.foundation import locator  # noqa: E402

guard.install()


def _status() -> str:
    return subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def pytest_sessionstart(session: pytest.Session) -> None:
    session.config._status_before = _status()


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    before, after = session.config._status_before, _status()
    if before != after:
        changed = sorted(set(before.splitlines()) ^ set(after.splitlines()))
        print(f"\nHERMETICITY FAILURE: version-control status changed: {changed}", file=sys.stderr)
        session.exitstatus = pytest.ExitCode.TESTS_FAILED


@pytest.fixture(autouse=True)
def _isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """No test sees the real data folder or a product variable of this machine."""
    monkeypatch.setattr(locator, "user_data_dir", lambda: tmp_path / "data")
    for name in [n for n in os.environ if n.upper().startswith("ORCHESTRATOR_")]:
        monkeypatch.delenv(name)


@pytest.fixture
def product(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Product:
    built = Product.create(tmp_path)
    built.patch_in_process(monkeypatch)
    return built

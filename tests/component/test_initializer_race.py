"""First requests may start together in one workspace; on Windows their replaces collide."""

import os
from pathlib import Path

import pytest

from orchestrator.foundation.diagnostics import Diagnostics
from orchestrator.services import initializer

_REPLACE = os.replace


def _initialize(workspace: Path) -> Path:
    return initializer.initialize(workspace, diagnostics=Diagnostics(workspace))


def _store_files(store: Path) -> list[str]:
    return sorted(path.name for path in store.iterdir())


def test_losing_the_race_to_another_process_is_success(tmp_path, monkeypatch):
    def other_process_wins(source, target):
        Path(target).write_bytes(b"*\n")
        raise PermissionError("in use")

    monkeypatch.setattr(initializer.os, "replace", other_process_wins)
    store = _initialize(tmp_path)

    assert (store / ".gitignore").read_bytes() == b"*\n"
    assert _store_files(store) == [".gitignore"]


def test_a_passing_access_error_is_retried(tmp_path, monkeypatch):
    failures = [PermissionError("in use"), PermissionError("in use")]

    def busy_then_free(source, target):
        if failures:
            raise failures.pop()
        _REPLACE(source, target)

    monkeypatch.setattr(initializer.os, "replace", busy_then_free)
    store = _initialize(tmp_path)

    assert (store / ".gitignore").read_bytes() == b"*\n"
    assert _store_files(store) == [".gitignore"]


def test_a_lasting_access_error_still_fails(tmp_path, monkeypatch):
    def denied(source, target):
        raise PermissionError("denied")

    monkeypatch.setattr(initializer.os, "replace", denied)

    with pytest.raises(initializer.InitializationError, match="denied"):
        _initialize(tmp_path)
    assert _store_files(tmp_path / ".wiki" / "orchestrator") == []

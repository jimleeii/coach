"""Diagnostics channel (C-23): files, rotation, refusal and the debug switch."""

import json
import threading

import pytest

from orchestrator.foundation import locking
from orchestrator.foundation.diagnostics import FILES, Diagnostics


def names(folder) -> list[str]:
    return sorted(path.name for path in folder.iterdir())


def messages(path) -> list[str]:
    return [json.loads(line)["message"] for line in path.read_text().splitlines()]


def test_four_files_are_created_together_and_debug_is_off(tmp_path):
    channel = Diagnostics(tmp_path / "d")
    channel.debug("t", "prompt")
    assert names(tmp_path / "d") == sorted(FILES)
    assert (tmp_path / "d" / "debug.log").read_bytes() == b""


@pytest.mark.parametrize("name", ["diagnostics.log", "debug.log"])
def test_rotation_keeps_one_previous_generation(tmp_path, name):
    channel = Diagnostics(tmp_path, debug=True, max_bytes=300)
    write = channel.debug if name == "debug.log" else channel.warn
    for index in range(20):
        write("t", f"record-{index}")
    assert names(tmp_path) == sorted(FILES)
    assert (tmp_path / name).stat().st_size <= 300
    assert (tmp_path / f"{name}.1").stat().st_size <= 300
    assert messages(tmp_path / name)[-1] == "record-19"
    assert "record-0" not in messages(tmp_path / f"{name}.1")


def test_default_bound_is_10_mib(tmp_path):
    channel = Diagnostics(tmp_path)
    log = tmp_path / "diagnostics.log"
    log.write_bytes(b" " * (10 * 1024 * 1024 - 50))
    channel.warn("t", "over")
    assert messages(log) == ["over"]
    assert log.with_name("diagnostics.log.1").stat().st_size == 10 * 1024 * 1024 - 50


def test_append_succeeds_while_the_lock_is_held_and_rotates_later(tmp_path):
    channel = Diagnostics(tmp_path, max_bytes=100)
    channel.warn("t", "first")
    held, release = threading.Event(), threading.Event()

    def hold() -> None:
        with locking.try_lock(tmp_path) as obtained:
            if obtained:
                held.set()
                release.wait(10)

    holder = threading.Thread(target=hold)
    holder.start()
    try:
        assert held.wait(10)
        channel.warn("t", "second")
        assert messages(tmp_path / "diagnostics.log") == ["first", "second"]
    finally:
        release.set()
        holder.join()
    channel.warn("t", "third")
    assert messages(tmp_path / "diagnostics.log") == ["third"]


def test_append_succeeds_while_the_file_is_held_open(tmp_path):
    channel = Diagnostics(tmp_path, max_bytes=100)
    channel.warn("t", "first")
    with (tmp_path / "diagnostics.log").open("rb"):
        channel.warn("t", "second")  # Windows cannot rename an open file
    channel.warn("t", "third")
    current = messages(tmp_path / "diagnostics.log")
    assert current[-1] == "third"
    assert "second" in current + messages(tmp_path / "diagnostics.log.1")


def test_multiline_message_stays_one_record(tmp_path):
    Diagnostics(tmp_path).warn("t", "a\nb")
    assert messages(tmp_path / "diagnostics.log") == ["a\nb"]


@pytest.mark.parametrize("where", ["inside-root", "under-version-control", "is-a-file"])
def test_unsafe_location_writes_to_stderr_only(tmp_path, capsys, where):
    folder = tmp_path / "root" / "data"
    forbidden = []
    if where == "inside-root":
        forbidden = [tmp_path / "root"]
    elif where == "under-version-control":
        (tmp_path / ".git").mkdir()
    else:
        folder.parent.mkdir()
        folder.write_text("")
    channel = Diagnostics(folder, forbidden=forbidden, debug=True)
    channel.debug("t", "prompt")
    channel.denial("t", "reason")
    assert not channel.debug_enabled
    assert not folder.is_dir()
    error = capsys.readouterr().err
    assert error.count("diagnostics location") == 1
    assert "reason" in error

"""Diagnostics Channel (C-23): standard error plus four per-user files.

Logging is not a gate: a fault here never blocks or fails the caller.
"""

import json
import os
import sys
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path

from orchestrator.foundation import locator, locking, values

LOG_FILE = "diagnostics.log"
DEBUG_FILE = "debug.log"
PREVIOUS_SUFFIX = ".1"
FILES = tuple(name + end for name in (LOG_FILE, DEBUG_FILE) for end in ("", PREVIOUS_SUFFIX))
_VERSION_CONTROL = (".git", ".hg", ".svn")


class Diagnostics:
    """Writes warnings, denial records and opt-in debug dumps."""

    def __init__(
        self,
        directory: Path | None,
        *,
        forbidden: Iterable[Path] = (),
        debug: bool = False,
        max_bytes: int = values.DIAGNOSTICS_MAX_BYTES,
    ) -> None:
        self._max_bytes = max_bytes
        self._directory: Path | None = None
        self._debug = False
        problem = "not resolvable"
        if directory is not None:
            try:
                problem = _unsafe_location(directory, forbidden)
                if problem is None:
                    _create_files(directory)
                    self._directory, self._debug = directory, debug
            except (OSError, ValueError) as error:
                problem = f"unusable ({type(error).__name__})"
        if problem:
            self.warn("diagnostics", f"diagnostics location {problem}; writing to stderr only")

    @classmethod
    def open(cls, workspace: Path | None = None) -> "Diagnostics":
        """The channel for this user; debug output only when the switch is exactly ``1``."""
        try:
            directory = locator.user_data_dir()
        except OSError:
            directory = None
        roots = [locator.package_root(), locator.install_root()]
        return cls(
            directory,
            forbidden=[*roots, *([workspace] if workspace else [])],
            debug=os.environ.get(values.DEBUG_VARIABLE) == "1",
        )

    @property
    def debug_enabled(self) -> bool:
        return self._debug

    def warn(self, component: str, message: str) -> None:
        self._report("warning", component, message)

    def denial(self, component: str, message: str) -> None:
        self._report("denial", component, message)

    def debug(self, component: str, message: str) -> None:
        """Dump that may hold prompt text: written only to the debug file, only when on."""
        if self._debug:
            self._append(DEBUG_FILE, "debug", component, message)

    def _report(self, kind: str, component: str, message: str) -> None:
        try:
            print(f"orchestrator {kind} [{component}] {message}", file=sys.stderr)
        except (OSError, ValueError):
            pass  # a closed or broken standard error leaves the file record
        self._append(LOG_FILE, kind, component, message)

    def _append(self, name: str, kind: str, component: str, message: str) -> None:
        if self._directory is None:
            return
        record = {
            "time": datetime.now(UTC).isoformat(),
            "kind": kind,
            "component": component,
            "message": message,
        }
        data = (json.dumps(record) + "\n").encode("ascii")
        path = self._directory / name
        try:
            self._rotate(path, len(data))
            _append_record(path, data)
        except OSError as error:
            print(f"orchestrator warning [diagnostics] not written: {error}", file=sys.stderr)

    def _rotate(self, path: Path, incoming: int) -> None:
        """Keep one previous generation. If the lock or rename fails, retry next write."""
        try:
            if path.stat().st_size + incoming <= self._max_bytes:
                return
            with locking.try_lock(path.parent) as held:
                if held and path.stat().st_size + incoming > self._max_bytes:
                    os.replace(path, path.with_name(path.name + PREVIOUS_SUFFIX))
        except OSError:
            return  # the append still happens; the bound is soft until a later write


def _append_record(path: Path, data: bytes) -> None:
    """Append one record in a single write that other processes cannot overwrite."""
    if sys.platform == "win32":
        descriptor = _open_for_append(path)
    else:
        descriptor = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        os.write(descriptor, data)
    finally:
        os.close(descriptor)


def _open_for_append(path: Path) -> int:
    """Windows: the C runtime emulates O_APPEND as seek then write, which loses records.

    A handle with only FILE_APPEND_DATA access makes the file system append atomically.
    """
    import ctypes
    import msvcrt
    from ctypes import wintypes

    file_append_data, share_all, open_always, attribute_normal = 0x0004, 0x0007, 4, 0x80
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateFileW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.LPVOID,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    ]
    kernel32.CreateFileW.restype = wintypes.HANDLE
    handle = kernel32.CreateFileW(
        str(path), file_append_data, share_all, None, open_always, attribute_normal, None
    )
    if handle == wintypes.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    return msvcrt.open_osfhandle(handle, 0)  # closing the descriptor closes the handle


def _unsafe_location(directory: Path, forbidden: Iterable[Path]) -> str | None:
    resolved = directory.resolve()
    if any(locator.is_within(resolved, root.resolve()) for root in forbidden):
        return "is inside the workspace or the install root"
    for folder in (resolved, *resolved.parents):
        if any((folder / marker).exists() for marker in _VERSION_CONTROL):
            return "is inside a version-controlled directory"
    return None


def _create_files(directory: Path) -> None:
    """All four files together on first use, so later requests create none."""
    directory.mkdir(parents=True, exist_ok=True)
    if all((directory / name).exists() for name in FILES):
        return
    for name in FILES:
        os.close(os.open(directory / name, os.O_WRONLY | os.O_CREAT, 0o600))

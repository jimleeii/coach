"""A non-blocking cross-process lock that creates no file."""

import hashlib
import os
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def try_lock(directory: Path) -> Iterator[bool]:
    """Lock ``directory`` without waiting; yield whether the lock was obtained."""
    if sys.platform == "win32":
        yield from _windows_mutex(directory)
    else:
        yield from _flock(directory)


def _windows_mutex(directory: Path) -> Iterator[bool]:
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel32.ReleaseMutex.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    digest = hashlib.sha256(os.path.normcase(directory).encode()).hexdigest()[:32]
    handle = kernel32.CreateMutexW(None, False, f"Local\\orchestrator-{digest}")
    if not handle:
        yield False
        return
    wait_object_0, wait_abandoned = 0, 0x80
    held = kernel32.WaitForSingleObject(handle, 0) in (wait_object_0, wait_abandoned)
    try:
        yield held
    finally:
        if held:
            kernel32.ReleaseMutex(handle)
        kernel32.CloseHandle(handle)


def _flock(directory: Path) -> Iterator[bool]:
    import fcntl

    descriptor = os.open(directory, os.O_RDONLY)
    try:
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            yield False
        else:
            yield True
    finally:
        os.close(descriptor)

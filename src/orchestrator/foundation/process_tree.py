"""Ends a child together with everything it started.

Windows uses a job object that kills its members when closed; POSIX a process group.
"""

import os
import signal
import sys
from typing import Protocol

from orchestrator.foundation import locator

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    _KILL_ON_JOB_CLOSE = 0x2000
    _EXTENDED_LIMIT_INFORMATION = 9
    _CREATE_SUSPENDED = 0x0004

    class _Basic(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_int64),
            ("PerJobUserTimeLimit", ctypes.c_int64),
            ("LimitFlags", wintypes.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD),
        ]

    class _Extended(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", _Basic),
            ("IoInfo", ctypes.c_uint64 * 6),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t),
        ]

    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _kernel32.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
    _kernel32.CreateJobObjectW.restype = wintypes.HANDLE
    _kernel32.SetInformationJobObject.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        wintypes.LPVOID,
        wintypes.DWORD,
    ]
    _kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    _kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    _kernel32.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    _kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    _ntdll = ctypes.WinDLL("ntdll")
    _ntdll.NtResumeProcess.argtypes = [wintypes.HANDLE]

    def _job_holding(process: int) -> int:
        job = _kernel32.CreateJobObjectW(None, None)
        if not job:
            raise ctypes.WinError(ctypes.get_last_error())
        limits = _Extended()
        limits.BasicLimitInformation.LimitFlags = _KILL_ON_JOB_CLOSE
        if not _kernel32.SetInformationJobObject(
            job, _EXTENDED_LIMIT_INFORMATION, ctypes.byref(limits), ctypes.sizeof(limits)
        ) or not _kernel32.AssignProcessToJobObject(job, process):
            error = ctypes.WinError(ctypes.get_last_error())
            _kernel32.CloseHandle(job)
            raise error
        return job


class Child(Protocol):
    """What is needed of the started process; only the launcher creates one."""

    pid: int
    _handle: int  # Windows only: the process handle that Popen holds

    def kill(self) -> None: ...


class ProcessTree:
    """A started child and its descendants; start it with ``ProcessTree.OPTIONS``."""

    #: Windows starts suspended: the child joins the job before it can start anything.
    OPTIONS: dict = (
        {"creationflags": _CREATE_SUSPENDED}
        if sys.platform == "win32"
        else {"start_new_session": True}
    )

    def __init__(self, process: Child) -> None:
        self._process = process
        self._job = None
        if sys.platform == "win32":
            handle = int(process._handle)
            self._job = _job_holding(handle)  # on failure the launcher kills the child
            if _ntdll.NtResumeProcess(handle) < 0:
                self.kill()
                raise OSError("cannot resume the child process")

    def kill(self) -> None:
        """End every process of the tree; safe to call more than once."""
        if sys.platform == "win32":
            if self._job is not None:
                # Closing alone would end the members with exit code 0.
                _kernel32.TerminateJobObject(self._job, 1)
                _kernel32.CloseHandle(self._job)
                self._job = None
            self._process.kill()
        else:
            try:
                os.killpg(self._process.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):  # macOS: only zombies left
                pass  # the group has already ended


def _group_is_ours() -> bool:
    """POSIX: whether this process group holds only this product's process tree.

    A onefile executable runs us as the child of its bootstrap. When the launcher started
    that bootstrap, it leads the group; leaving the group would hide us from its kill.
    """
    group = os.getpgrp()
    return group == os.getpid() or (locator.is_compiled() and group == os.getppid())


def contain_current_process() -> None:
    """Make a later ``exit_tree`` take this process's descendants with it.

    Failure is reported by raising OSError.
    """
    if sys.platform == "win32":
        _job_holding(_kernel32.GetCurrentProcess())  # the handle lives as long as we do
    elif not _group_is_ours():
        os.setpgid(0, 0)


def exit_tree(code: int) -> None:
    """End this process and what it started. Call ``contain_current_process`` first."""
    if sys.platform != "win32" and _group_is_ours():
        os.killpg(0, signal.SIGKILL)
    os._exit(code)

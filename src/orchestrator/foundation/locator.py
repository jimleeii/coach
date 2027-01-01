"""Root Locator (C-22): the only place that resolves roots or detects a compiled build.

No root comes from the search path, the working directory or an environment variable.
Callers use ``locator.name()`` so that tests can replace a function.
"""

import os
import re
import string
import sys
from pathlib import Path

from orchestrator.foundation import package_manifest, values

_PACKAGE_DIRECTORY = Path(__file__).resolve().parents[1]  # .../orchestrator


def _compiled() -> object | None:
    """Nuitka's ``__compiled__`` marker, or None when running from source."""
    return globals().get("__compiled__")


def is_compiled() -> bool:
    return _compiled() is not None


def remove_build_tool_variables() -> None:
    """Take the build tool's variables out of this process's own environment (C-14).

    The onefile bootstrap adds them to every instance it starts, so the worker must drop
    them again before a helper can see or pass them on. Nuitka leaves the library-path
    variables alone and restores PATH and the Python variables itself (CG-16 checks this).
    """
    for name in [n for n in os.environ if n.upper().startswith(values.BUILD_TOOL_PREFIX)]:
        del os.environ[name]


def package_root() -> Path:
    """Folder that holds ``skills/`` and ``scripts/``.

    Source: the checkout (``<root>/src/orchestrator``). Compiled: the unpack folder, which
    holds ``orchestrator/`` and the data folders side by side.
    """
    return _PACKAGE_DIRECTORY.parent if _compiled() else _PACKAGE_DIRECTORY.parents[1]


def unpack_root() -> Path:
    """Where a compiled program must be unpacked, derived without the environment.

    The onefile bootstrap derives its folder from USERPROFILE on Windows and from
    XDG_CACHE_HOME or HOME elsewhere, so a caller can redirect it; this cannot be.
    """
    if not package_manifest.UNPACK_PARTS:
        raise OSError("the program was built without a manifest")
    if sys.platform == "win32":
        cache = _windows_local_app_data()
    else:
        cache = _account_home() / ".cache"
    return cache.joinpath(*package_manifest.UNPACK_PARTS)


def install_root() -> Path:
    """Folder of the running program: the executable's folder, or the checkout."""
    compiled = _compiled()
    return Path(compiled.containing_dir).resolve() if compiled else package_root()


def product_argv() -> list[str]:
    """Argument prefix that starts a fresh instance of this product.

    A onefile build's ``sys.executable`` is not the original binary, so the path is the
    folder Nuitka reports plus the program name, never a search-path lookup. A source run
    uses an isolated interpreter without site-packages.
    """
    compiled = _compiled()
    if compiled is None:
        main_file = str(_PACKAGE_DIRECTORY / "__main__.py")
        return [sys.executable, "-I", "-S", "-B", "-X", "utf8", main_file]
    name = Path(getattr(compiled, "original_argv0", None) or sys.argv[0]).name
    if sys.platform == "win32" and not name.lower().endswith(".exe"):
        name += ".exe"
    binary = Path(compiled.containing_dir) / name
    if not binary.is_file():
        raise FileNotFoundError(f"cannot locate the product executable: {binary}")
    return [str(binary)]


def user_data_dir() -> Path:
    """Per-user data folder, found through the operating system (D-A-26)."""
    if sys.platform == "win32":
        return _windows_local_app_data() / "Orchestrator"
    home = _account_home()
    if sys.platform == "darwin":
        return home / "Library" / "Application Support" / "Orchestrator"
    return home / ".local" / "share" / "orchestrator"


def _account_home() -> Path:
    """POSIX home folder from the user database, not from HOME."""
    import pwd

    try:
        return Path(pwd.getpwuid(os.getuid()).pw_dir)
    except KeyError as error:
        raise OSError("the current account is not in the user database") from error


def _windows_local_app_data() -> Path:
    """The local application data folder without consulting the environment.

    The shell's known-folder calls expand ``%USERPROFILE%`` from the process environment,
    so the registry value is read and expanded with the profile folder of the user's token.
    """
    import winreg

    key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
    profile = _windows_profile()
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as handle:
            value, _ = winreg.QueryValueEx(handle, "Local AppData")
    except FileNotFoundError:
        return Path(profile) / "AppData" / "Local"
    prefix = "%userprofile%"
    if value.lower().startswith(prefix):
        value = profile + value[len(prefix) :]
    if "%" in value or not Path(value).is_absolute():
        raise OSError(f"cannot find the local application data folder: {value}")
    return Path(value)


def _windows_profile() -> str:
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    userenv = ctypes.WinDLL("userenv", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    advapi32.OpenProcessToken.argtypes = [
        wintypes.HANDLE,
        wintypes.DWORD,
        ctypes.POINTER(wintypes.HANDLE),
    ]
    userenv.GetUserProfileDirectoryW.argtypes = [
        wintypes.HANDLE,
        wintypes.LPWSTR,
        ctypes.POINTER(wintypes.DWORD),
    ]
    token = wintypes.HANDLE()
    token_query = 0x0008
    if not advapi32.OpenProcessToken(
        kernel32.GetCurrentProcess(), token_query, ctypes.byref(token)
    ):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        size = wintypes.DWORD(32768)
        buffer = ctypes.create_unicode_buffer(size.value)
        if not userenv.GetUserProfileDirectoryW(token, buffer, ctypes.byref(size)):
            raise ctypes.WinError(ctypes.get_last_error())
        return buffer.value
    finally:
        kernel32.CloseHandle(token)


def windows_shell() -> Path:
    """Windows PowerShell by absolute system path (D-A-16)."""
    import ctypes

    buffer = ctypes.create_unicode_buffer(32768)
    if not ctypes.windll.kernel32.GetSystemDirectoryW(buffer, len(buffer)):
        raise OSError("cannot find the Windows system folder")
    return Path(buffer.value) / "WindowsPowerShell" / "v1.0" / "powershell.exe"


def windows_module_path() -> str:
    """The system's PowerShell module folders, so no inherited one can supply a command."""
    import winreg

    key = r"SOFTWARE\Microsoft\Windows\CurrentVersion"
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as handle:
        program_files, _ = winreg.QueryValueEx(handle, "ProgramFilesDir")
    # The system folder first: with Program Files first, every start of PowerShell took 22 s
    # longer on Windows ARM64, and a system command could be supplied from there.
    modules = (
        windows_shell().parent / "Modules",
        Path(program_files) / "WindowsPowerShell" / "Modules",
    )
    return os.pathsep.join(str(folder) for folder in modules)


def workspace_root(given: str) -> Path:
    """Canonical form of the workspace the caller named; it must be an existing folder."""
    # Windows drops trailing dots and spaces, so such a part means the folder before it,
    # and in first place the working directory.
    blank = "." + string.whitespace
    parts = re.split(r"[\\/]", os.path.splitdrive(given)[1])  # "C:..." is blank too
    if not given or any(p not in ("", ".", "..") and not p.strip(blank) for p in parts):
        raise NotADirectoryError(given)
    root = Path(given).resolve(strict=True)
    if not root.is_dir():
        raise NotADirectoryError(given)
    return root


def is_within(path: Path, parent: Path) -> bool:
    """True when path is parent or below it. Both must already be link-resolved."""
    return Path(os.path.normcase(path)).is_relative_to(os.path.normcase(parent))


def is_link(path: Path) -> bool:
    """True for a symbolic link or a Windows junction."""
    return path.is_symlink() or path.is_junction()

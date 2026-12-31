"""Audit-hook guard: tests never touch the network or the real per-user data folder."""

import os
import sys
from pathlib import Path

_NETWORK = ("socket.connect", "socket.getaddrinfo", "socket.gethostbyname", "socket.sendto")
_FILE = ("open", "os.mkdir", "os.rename", "os.remove", "os.rmdir", "os.scandir", "os.listdir")


def _real_data_dirs() -> tuple[str, ...]:
    """Where the older product keeps the user's files (test code may read the environment)."""
    home = os.path.expanduser("~")
    found = [
        Path(home, "AppData", "Local", "Orchestrator"),
        Path(home, ".local", "share", "orchestrator"),
        Path(home, "Library", "Application Support", "Orchestrator"),
    ]
    if local := os.environ.get("LOCALAPPDATA"):
        found.append(Path(local, "Orchestrator"))
    return tuple(os.path.normcase(str(path)) for path in found)


def install() -> None:
    forbidden = _real_data_dirs()

    def hook(event: str, args: tuple) -> None:
        if event in _NETWORK:
            raise RuntimeError(f"test guard: network access ({event})")
        if event in _FILE:
            for value in args[:2]:
                if isinstance(value, str | os.PathLike):
                    path = os.path.normcase(os.path.abspath(os.fspath(value)))
                    if isinstance(path, str) and any(
                        path == bad or path.startswith(bad + os.sep) for bad in forbidden
                    ):
                        raise RuntimeError(f"test guard: real user data folder ({event})")

    sys.addaudithook(hook)

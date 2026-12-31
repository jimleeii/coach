"""Stops imports from files in the unpack folder (part of C-13).

The built program's modules are compiled in, yet its packages still search the unpack folder
for submodules they were not built with, so a planted file there would be imported. This path
hook gives every folder under the package root an empty finder, except the folders allowed
for the helper that passed the trust gate.

It cannot cover native libraries or files the program loads before this module runs.
"""

import os
import sys
from pathlib import Path

from orchestrator.foundation import locator

_allowed: list[Path] = []


class _FindsNothing:
    def find_spec(self, name: str, target: object = None) -> None:
        return None


def install(package_root: Path) -> None:
    root = Path(os.path.realpath(package_root))

    def hook(entry: str) -> _FindsNothing:
        folder = Path(os.path.realpath(entry))  # also expands Windows short names
        if locator.is_within(folder, root) and not any(
            locator.is_within(folder, allowed) for allowed in _allowed
        ):
            return _FindsNothing()
        raise ImportError("not guarded")  # the next hook handles this entry

    sys.path_hooks.insert(0, hook)
    sys.path_importer_cache.clear()


def allow(folder: Path) -> None:
    _allowed.append(Path(os.path.realpath(folder)))
    sys.path_importer_cache.clear()

"""Workspace Initializer (C-21), R0 form: the store folder, its ignore rule, trust file."""

import os
import tempfile
import time
from pathlib import Path

from orchestrator.foundation import locator
from orchestrator.foundation.diagnostics import Diagnostics
from orchestrator.services import trust_config

STORE = (".wiki", "orchestrator")
IGNORE_FILE = ".gitignore"
_IGNORE_ALL = b"*\n"
_ATTEMPTS = 10
_PAUSE_SECONDS = 0.01


class InitializationError(Exception):
    """The store cannot be created safely."""


def initialize(workspace: Path, *, diagnostics: Diagnostics) -> Path:
    """Create what is missing and return the store folder. Idempotent.

    The ignore rule lives inside the store, so no file of the user's is edited.
    """
    store = workspace.joinpath(*STORE)
    ignore = store / IGNORE_FILE
    # A cloned repository can ship links that would redirect these writes.
    for path in (store.parent, store, ignore):
        if locator.is_link(path):
            raise InitializationError(f"refusing to write through a link: {path}")
    try:
        store.mkdir(parents=True, exist_ok=True)
        _write_ignore_rule(ignore)
    except OSError as error:
        raise InitializationError(f"cannot create the store: {error}") from error
    try:
        trust_config.ensure_exists()
    except OSError as error:
        # Not fatal: without the file the trust gate denies every script.
        diagnostics.warn("initializer", f"trust configuration not created: {error}")
    return store


def _write_ignore_rule(ignore: Path) -> None:
    """Write the rule unless it is there.

    Windows refuses access while another first request is replacing the file, so wait and
    look again.
    """
    for attempt in range(1, _ATTEMPTS + 1):
        try:
            # Exact bytes: git and Python disagree about what ends a line.
            if not ignore.exists() or ignore.read_bytes() != _IGNORE_ALL:
                _replace(ignore, _IGNORE_ALL)
            return
        except PermissionError:
            if attempt == _ATTEMPTS:
                raise
            time.sleep(_PAUSE_SECONDS * attempt)


def _replace(path: Path, data: bytes) -> None:
    """Atomic replace: a link at ``path`` is replaced itself, never written through."""
    descriptor, temporary = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)

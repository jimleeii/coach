"""Per-user trust configuration, ``trust.toml`` (decision D1), part of C-13."""

import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from orchestrator.foundation import locator, values
from orchestrator.foundation.values import TrustMode

FILE_NAME = "trust.toml"
DEFAULT_CONTENT = 'mode = "strict"\nroots = []\n'


class TrustConfigError(Exception):
    """The configuration cannot be relied on, so nothing may run."""


@dataclass(frozen=True)
class TrustConfig:
    mode: TrustMode
    roots: tuple[Path, ...]
    warnings: tuple[str, ...] = ()


def config_path() -> Path:
    return locator.user_data_dir() / FILE_NAME


def ensure_exists() -> None:
    """Create the default file if there is none; never overwrite. Raises OSError."""
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf-8") as handle:
            handle.write(DEFAULT_CONTENT)
    except FileExistsError:
        pass  # the user's file stays as it is


def normalize_mode(value: object) -> TrustMode:
    """Trim and case-fold once; anything unknown is the strictest level (FR-SEC-07)."""
    if isinstance(value, str):
        try:
            return TrustMode(value.strip().casefold())
        except ValueError:
            pass  # unknown: fall through to the strictest
    return values.STRICTEST_MODE


def load(environment: Mapping[str, str]) -> TrustConfig:
    """Read the configuration. The environment may only tighten the mode."""
    try:
        path = config_path()
        # "utf-8-sig" drops one leading byte order mark, which Windows editors may add.
        data = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:  # TOMLDecodeError and decoding errors
        name = f"{FILE_NAME} in the per-user data folder"
        raise TrustConfigError(f"cannot read {name}: {type(error).__name__}") from error

    if unknown := set(data) - {"mode", "roots"}:
        raise TrustConfigError(f"unknown key in {path}: {', '.join(sorted(unknown))}")
    roots = data.get("roots", [])
    if not isinstance(roots, list) or not all(
        isinstance(root, str) and Path(root).is_absolute() for root in roots
    ):
        raise TrustConfigError(f"'roots' in {path} must be a list of absolute paths")

    warnings = [f"trusted root does not exist, ignored: {r}" for r in roots if not Path(r).is_dir()]
    mode = normalize_mode(data.get("mode"))
    override = environment.get(values.TRUST_MODE_VARIABLE)
    if override is not None and normalize_mode(override) != TrustMode.STRICT:
        mode = values.STRICTEST_MODE
    if values.RETIRED_ROOT_VARIABLE in environment:
        warnings.append(f"{values.RETIRED_ROOT_VARIABLE} is ignored; add the path to {path}")
    existing = tuple(Path(r) for r in roots if Path(r).is_dir())
    return TrustConfig(mode, existing, tuple(warnings))

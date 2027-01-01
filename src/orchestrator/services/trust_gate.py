"""Trust Gate (C-13): the only path that runs a helper script. It fails closed."""

import hashlib
import os
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

from orchestrator.foundation import launcher, locator, package_manifest, values
from orchestrator.foundation.diagnostics import Diagnostics
from orchestrator.foundation.values import Interpreter, TrustMode
from orchestrator.services import trust_config

_COMPONENT = "trust-gate"
_NAME_LIMIT = 200


@dataclass(frozen=True)
class Authorization:
    path: Path
    interpreter: Interpreter
    #: The skill folder, only when it was checked against what the program was built with.
    built_in_directory: Path | None = None


@dataclass(frozen=True)
class Denial:
    reason: str


@dataclass(frozen=True)
class Completion:
    launch: launcher.LaunchResult
    timeout: float
    interpreter: Interpreter


class _Refused(Exception):
    """A rule said no; the message is the reason."""


class _Misplaced(_Refused):
    """The program itself is not where it belongs; also worth a warning."""


def authorize(
    skill: str,
    script: str,
    *,
    diagnostics: Diagnostics,
    report_warnings: bool = True,
    required: Interpreter | None = None,
) -> Authorization | Denial:
    """Decide whether ``script`` of ``skill`` may run. Any fault denies.

    ``required`` limits the decision to scripts of that interpreter.
    """
    try:
        _require_name(skill)
        _require_relative(script)
        config = trust_config.load(os.environ)
        if report_warnings:
            for warning in config.warnings:
                diagnostics.warn(_COMPONENT, warning)
        if locator.is_compiled():
            _require_unpacked_in_place()
        decision = _resolve(skill, script, config)
        if required is not None and decision.interpreter is not required:
            raise _Refused("this mode does not run this script type")
        return decision
    except _Misplaced as refusal:
        reason = str(refusal)
        diagnostics.warn(_COMPONENT, reason)
    except (_Refused, trust_config.TrustConfigError) as refusal:
        reason = str(refusal)
    except Exception as error:  # noqa: BLE001 - a crash inside the gate denies (NFR-SEC-01)
        reason = f"the trust check failed: {type(error).__name__}"
    return _deny(skill, script, reason, diagnostics)


def run_script(
    skill: str,
    script: str,
    args: Sequence[str],
    *,
    cwd: Path,
    diagnostics: Diagnostics,
) -> Completion | Denial:
    """Authorize, then launch with the type's own interpreter and the timeout."""
    decision = authorize(skill, script, diagnostics=diagnostics)
    if isinstance(decision, Denial):
        return decision
    timeout = values.SCRIPT_TIMEOUT_SECONDS
    try:
        argv = _command(decision, skill, script, args)
        overrides = _overrides(decision.interpreter)
        # Python helpers write UTF-8; Windows PowerShell writes the console's code page.
        encoding = None
        if decision.interpreter is Interpreter.WINDOWS_SHELL:
            encoding = launcher.console_encoding()
        launch = launcher.run(
            argv, timeout=timeout, cwd=cwd, overrides=overrides, fallback_encoding=encoding
        )
        return Completion(launch, timeout, decision.interpreter)
    except (OSError, ValueError) as error:
        reason = f"the script could not be started: {type(error).__name__}"
        return _deny(skill, script, reason, diagnostics)


def _deny(skill: str, script: str, reason: str, diagnostics: Diagnostics) -> Denial:
    shown_skill, shown_script = _loggable(skill, script)
    diagnostics.denial(_COMPONENT, f"{reason} (skill={shown_skill} script={shown_script})")
    names = f"skill={skill[:_NAME_LIMIT]!r} script={script[:_NAME_LIMIT]!r}"
    diagnostics.debug(_COMPONENT, f"denied {names}")
    return Denial(reason)


def _loggable(skill: str, script: str) -> tuple[str, str]:
    """Each name as it may be logged: itself only if it names something that exists.

    Anything else may be prompt text, so only its length is written (FR-SEC-05, FR-SEC-06).
    Never raises: the denial record must be written whatever the names are.
    """
    shown_skill = f"<{len(skill)} characters, not shown>"
    shown_script = f"<{len(script)} characters, not shown>"
    try:
        skill_directory = _existing_skill(skill)
        if skill_directory is not None:
            shown_skill = repr(skill)
            relative = _existing_script(skill_directory, script)
            if relative is not None:
                shown_script = repr(relative)
    except Exception:  # noqa: BLE001, S110 - a name that cannot be checked is not shown
        pass
    return shown_skill, shown_script


def _search_order(configured: Sequence[Path]) -> list[Path]:
    """Where skills are looked for; the package comes first, so no root can shadow it."""
    return [locator.package_root(), *configured]


def _existing_skill(skill: str) -> Path | None:
    """The folder of the skill under the package or a trusted root."""
    _require_name(skill)
    configured: Sequence[Path] = ()
    try:
        configured = trust_config.load(os.environ).roots
    except Exception:  # noqa: BLE001, S110 - without a usable configuration, the package only
        pass
    for root in _search_order(configured):
        skills_root = root / values.SKILLS_DIRECTORY
        if _has_entry(skills_root, skill) and (skills_root / skill).is_dir():
            return skills_root / skill
    return None


def _existing_script(skill_directory: Path, script: str) -> str | None:
    """The plain relative path of a file that is inside the skill folder."""
    _require_relative(script)
    parts = PureWindowsPath(script).parts
    target = skill_directory
    for part in parts:
        if not _has_entry(target, part):
            return None
        target /= part
    if target.is_file() and locator.is_within(target.resolve(), skill_directory.resolve()):
        return "/".join(parts)
    return None


def _has_entry(folder: Path, name: str) -> bool:
    """Whether the folder lists exactly this name; a lookup would also accept variants."""
    return folder.is_dir() and name in os.listdir(folder)


def _require_name(skill: str) -> None:
    """A single path component: no separator, dot name, drive or trailing dot or space."""
    if not skill or skill.endswith((".", " ")) or any(c in skill for c in "/\\:\0"):
        raise _Refused("the skill name is not a single path component")


def _require_relative(script: str) -> None:
    """Relative with no parent segment, drive, root or stream, on every platform."""
    path = PureWindowsPath(script)  # splits on both separators
    if not path.parts or path.anchor or ".." in path.parts or any(c in script for c in ":\0"):
        raise _Refused("the script path is not a plain path inside the skill folder")


def _resolve(skill: str, script: str, config: trust_config.TrustConfig) -> Authorization:
    """Containment, allowed roots, link handling and file type, in that order."""
    roots = _search_order(config.roots)
    for root in roots:
        skills_root = root / values.SKILLS_DIRECTORY
        skill_directory = skills_root / skill
        if skill_directory.is_dir():
            break
    else:
        raise _Refused("no such skill in the package or a trusted root")

    target = skill_directory.joinpath(*PureWindowsPath(script).parts)
    try:
        resolved = target.resolve(strict=True)
        real_directory = skill_directory.resolve(strict=True)
        real_skills_root = skills_root.resolve(strict=True)
    except OSError as error:
        raise _Refused("the script does not exist") from error
    if not resolved.is_file():
        raise _Refused("the script is not a file")
    if real_directory == real_skills_root or not locator.is_within(
        real_directory, real_skills_root
    ):
        raise _Refused("the skill folder is outside the skills folder")
    if not locator.is_within(resolved, real_directory):
        raise _Refused("the script resolves outside its skill folder")
    if not any(locator.is_within(resolved, allowed.resolve()) for allowed in roots):
        raise _Refused("the script is outside every allowed root")
    built_in_directory = None
    if locator.is_compiled() and locator.is_within(
        real_directory, locator.package_root().resolve()
    ):
        _require_built_in(skill, skill_directory)
        built_in_directory = skill_directory
    if config.mode is not TrustMode.STRICT and _passes_through_link(target, root):
        raise _Refused(f"the path uses a link, which {config.mode} does not allow")

    interpreter = values.INTERPRETERS.get(resolved.suffix.casefold())
    if interpreter is None:
        raise _Refused("unsupported script type")
    if interpreter is Interpreter.WINDOWS_SHELL and sys.platform != "win32":
        raise _Refused("this script type runs on Windows only")
    return Authorization(resolved, interpreter, built_in_directory)


def _require_unpacked_in_place() -> None:
    """A redirected unpack folder may hold anything, so nothing runs from it."""
    expected = locator.unpack_root()
    actual = os.path.normcase(os.path.realpath(locator.package_root()))
    if actual != os.path.normcase(os.path.realpath(expected)):
        raise _Misplaced(f"the program is not running from its unpack folder, {expected}")


def _require_built_in(skill: str, skill_directory: Path) -> None:
    """The package skill folder holds exactly the files compiled into the program.

    The unpack folder is writable and the bootstrap keeps stale and look-alike files, so
    what is on disk is checked against the manifest every time (FR-SEC-08, D1).
    """
    refusal = _Refused("the skill folder differs from what was built into the program")
    prefix = f"{values.SKILLS_DIRECTORY}/{skill}/"
    built = package_manifest.FILE_HASHES or {}
    expected = {name: digest for name, digest in built.items() if name.startswith(prefix)}
    if not expected or locator.is_link(skill_directory):
        raise refusal
    found = {}
    for folder, folders, files in os.walk(skill_directory, onerror=_raise):
        for name in (*folders, *files):
            path = Path(folder, name)
            if locator.is_link(path) or not (path.is_file() or path.is_dir()):
                raise refusal
        if "__pycache__" in folders:
            raise refusal
        for name in files:
            path = Path(folder, name)
            relative = prefix + path.relative_to(skill_directory).as_posix()
            found[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    if found != expected:
        raise refusal


def _raise(error: OSError) -> None:
    raise error


def _passes_through_link(target: Path, root: Path) -> bool:
    """Whether any part of the path below the trusted root is a link."""
    current = root
    for part in target.relative_to(root).parts:
        current /= part
        if locator.is_link(current):
            return True
    return False


def _overrides(interpreter: Interpreter) -> dict[str, str]:
    if interpreter is Interpreter.WINDOWS_SHELL:
        return {"PSModulePath": locator.windows_module_path()}
    return {}


def _command(decision: Authorization, skill: str, script: str, args: Sequence[str]) -> list[str]:
    """The worker takes names, never a path, and repeats the checks."""
    match decision.interpreter:
        case Interpreter.PRODUCT_WORKER:
            return [*locator.product_argv(), values.WORKER_COMMAND, skill, script, *args]
        case Interpreter.WINDOWS_SHELL:
            shell = [str(locator.windows_shell()), "-NoProfile", "-NonInteractive", "-File"]
            return [*shell, str(decision.path), *args]
        case _:
            raise ValueError("no command for this interpreter")

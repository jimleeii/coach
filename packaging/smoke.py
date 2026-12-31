"""Native build smoke test (CG-16): run a built executable with no Python available.

    python packaging/smoke.py --dist <dir>

The executable keeps its trust file and logs in the user's real data folder; this script
never deletes anything there. To run its probe helper it names a temporary root in
``trust.toml`` and restores the file afterwards; it refuses to change a ``trust.toml`` that
differs from the product's default. It plants files in the unpack folder, to see that they are
refused, and removes them.
"""

import argparse
import contextlib
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import uuid
import warnings
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path

sys.dont_write_bytecode = True

import definition  # noqa: E402
import probe  # noqa: E402

sys.path.append(str(definition.ROOT / "src"))

from orchestrator.services import trust_config  # noqa: E402

_TIMEOUT_SECONDS = 120
_WARM_RUNS = 20
_HELPER_OUTPUT = {"ok": True, "data": {"bundled": "orchestrator-self-check"}}
#: What the operating system and the product need; nothing that leads to a Python.
_KEPT_VARIABLES = (
    "SYSTEMROOT",
    "SYSTEMDRIVE",
    "WINDIR",
    "TEMP",
    "TMP",
    "TMPDIR",
    "USERPROFILE",
    "LOCALAPPDATA",
    "APPDATA",
    "HOME",
)
_LIBRARY_PATHS = ("LD_LIBRARY_PATH", "DYLD_LIBRARY_PATH")
_IMPORTS_WITH_SIDE_EFFECTS = ("antigravity", "this")


class SmokeFailure(Exception):
    pass


def check(condition: bool, message: str) -> None:
    if not condition:
        raise SmokeFailure(message)


def child_environment(empty_folder: Path, source: Mapping[str, str] = os.environ) -> dict[str, str]:
    environment = {n: v for n, v in source.items() if n.upper() in _KEPT_VARIABLES}
    environment["PATH"] = str(empty_folder)
    if sys.platform != "win32":
        environment["LANG"] = "C.UTF-8"  # otherwise CPython coerces the locale variables
        # The user's own library paths, which children must receive unchanged.
        environment.update(dict.fromkeys(_LIBRARY_PATHS, str(empty_folder)))
    return environment


class Executable:
    def __init__(self, path: Path, environment: dict[str, str], cwd: Path) -> None:
        self.path, self.environment, self.cwd = path, environment, cwd

    def run(self, *arguments: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [str(self.path), *arguments],
            cwd=self.cwd,
            env=self.environment,
            capture_output=True,
            encoding="utf-8",
            timeout=_TIMEOUT_SECONDS,
        )

    def document(self, *arguments: str) -> dict:
        """Run a command that must succeed and print exactly one JSON document."""
        completed = self.run(*arguments)
        context = f"exit {completed.returncode}\n{completed.stdout}\n{completed.stderr}"
        check(completed.returncode == 0, f"{arguments[0]} failed: {context}")
        try:
            result = json.loads(completed.stdout)  # rejects text before or after the document
        except ValueError as error:
            raise SmokeFailure(f"not exactly one JSON document: {context}") from error
        check(result.get("status") == "success", f"{arguments[0]} failed: {context}")
        return result


def snapshot(folder: Path) -> dict[str, tuple[int, int]]:
    found = {}
    for path in folder.rglob("*"):
        if path.is_file():
            status = path.stat()
            found[path.relative_to(folder).as_posix()] = (status.st_size, status.st_mtime_ns)
    return found


def helper_request(executable: Executable, skill: str, script: str, *args: str) -> str:
    command = ["request", "--workspace", str(executable.cwd), "--skill", skill, "--script", script]
    result = executable.document(*command, *(["--", *args] if args else []))
    return result["outputs"][0]["standardOutput"]


def check_denied(executable: Executable, skill: str, script: str, why: str = "") -> None:
    command = ["request", "--workspace", str(executable.cwd), "--skill", skill, "--script", script]
    completed = executable.run(*command)
    context = (
        f"{skill}/{script}: exit {completed.returncode}\n"
        f"{completed.stdout}\n{completed.stderr}"
    )
    try:
        error = json.loads(completed.stdout)["errors"][0]
    except (ValueError, LookupError) as problem:
        raise SmokeFailure(f"not denied: {context}") from problem
    check(error["code"] == "script_denied" and why in error["message"], f"not denied: {context}")


@contextlib.contextmanager
def planted(path: Path, text: str) -> Iterator[None]:
    """A file in the unpack folder for the duration, with any folders it needed."""
    created = [folder for folder in path.parents if not folder.exists()]
    # The POSIX bootstrap refuses to unpack into a folder that is not mode 0700, so create
    # them as an attacker would.
    for folder in reversed(created):
        folder.mkdir(mode=0o700)
    path.write_text(text, encoding="utf-8")
    try:
        yield
    finally:
        path.unlink()
        for folder in created:
            shutil.rmtree(folder, ignore_errors=True)


@contextlib.contextmanager
def trusted_root(root: Path) -> Iterator[None]:
    """Name ``root`` in the real trust file, only if that file is still the default."""
    path = trust_config.config_path()
    check(
        path.read_text(encoding="utf-8") == trust_config.DEFAULT_CONTENT,
        f"refusing to change {path}: it differs from the default; run on a clean account",
    )
    try:
        path.write_text(f'mode = "strict"\nroots = [{json.dumps(str(root))}]\n', encoding="utf-8")
        yield
    finally:
        path.write_text(trust_config.DEFAULT_CONTENT, encoding="utf-8")


def writes(sentinel: Path) -> str:
    return f"open({str(sentinel)!r}, 'w').close()\n"


def check_planted(executable: Executable, unpack: Path, sentinel: Path) -> None:
    """Nothing added to or changed in the unpack folder may run (FR-SEC-08)."""
    skill = f"smoke-planted-{uuid.uuid4().hex}"
    with planted(unpack / "skills" / skill / "p.py", writes(sentinel)):
        check_denied(executable, skill, "p.py", "built")

    shipped = unpack / "skills" / "self-check"
    with planted(shipped / "smoke_extra.py", writes(sentinel)):
        check_denied(executable, "self-check", "self_check.py", "built")
        direct = executable.run("__worker__", "self-check", "smoke_extra.py")
        check(direct.returncode != 0, "the worker ran a planted file")

    # Same size and time stamp: the bootstrap keeps such a file.
    script = shipped / "self_check.py"
    original, status = script.read_bytes(), script.stat()
    try:
        script.write_bytes(original.replace(b"True", b"0==1"))
        os.utime(script, ns=(status.st_atime_ns, status.st_mtime_ns))
        check_denied(executable, "self-check", "self_check.py", "built")
    finally:
        script.write_bytes(original)
        os.utime(script, ns=(status.st_atime_ns, status.st_mtime_ns))

    check(not sentinel.exists(), "a planted script ran")
    helper_request(executable, "self-check", "self_check.py")
    print("planted and changed skill files: denied")


def check_redirected(
    package: definition.Definition, executable: Executable, fake: Path, sentinel: Path
) -> None:
    """A caller who redirects the profile or cache folder must get nothing run."""
    environment = dict(executable.environment)
    if sys.platform == "win32":
        environment.update(USERPROFILE=str(fake), LOCALAPPDATA=str(fake / "AppData" / "Local"))
        (fake / "AppData" / "Local").mkdir(parents=True)
    else:
        environment.update(HOME=str(fake), XDG_CACHE_HOME=str(fake / ".cache"))
    unpack = package.unpack_path(definition.product_version(), environment)
    redirected = Executable(executable.path, environment, executable.cwd)

    with planted(unpack / "skills" / "smoke-planted" / "p.py", writes(sentinel)):
        check_denied(redirected, "smoke-planted", "p.py", "unpack folder")
        check_denied(redirected, "self-check", "self_check.py", "unpack folder")
        check((unpack / "skills" / "self-check").is_dir(), "the folder was not redirected")
    check(not sentinel.exists(), "a planted script ran from a redirected folder")
    print("redirected unpack folder: every script denied")


def check_unpacking(package: definition.Definition, executable: Executable, unpack: Path) -> None:
    executable.document("init", "--workspace", str(executable.cwd))
    print("init: one JSON document")

    output = helper_request(executable, "self-check", "self_check.py")
    check(json.loads(output) == _HELPER_OUTPUT, f"unexpected helper output: {output!r}")
    print(f"request with helper: {output.strip()}")

    before = snapshot(unpack)
    missing = [name for name in package.required_files if name not in before]
    check(not missing, f"missing from the unpack folder {unpack}: {missing}")
    helper_request(executable, "self-check", "self_check.py")
    after = snapshot(unpack)
    changed = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
    check(not changed, f"a second run changed the unpack folder: {changed[:10]}")
    print(f"second run: unpack folder unchanged ({len(after)} files in {unpack})")


def check_helpers(
    package: definition.Definition, executable: Executable, unpack: Path, root: Path
) -> None:
    """The standard library, imports and the child environment, seen from inside a helper."""
    names = [n for n, _ in package.stdlib_modules() if n not in _IMPORTS_WITH_SIDE_EFFECTS]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        expected_failures = probe.failed_imports(names)  # also fail in a normal Python here

    folder = root / "skills" / "smoke-probe"
    folder.mkdir(parents=True)
    shutil.copyfile(probe.__file__, folder / "probe.py")
    # Submodules of compiled packages, which would otherwise be found as files.
    unwanted = [f"{p}.smoke_planted" for p in ("orchestrator", "orchestrator.foundation", "email")]
    files = [unpack.joinpath(*name.split(".")).with_suffix(".py") for name in unwanted]
    with contextlib.ExitStack() as stack:
        for file in files:
            stack.enter_context(planted(file, ""))
        stack.enter_context(trusted_root(root))
        arguments = (json.dumps(names), json.dumps(unwanted))
        report = json.loads(helper_request(executable, "smoke-probe", "probe.py", *arguments))
        direct = executable.run("__worker__", "smoke-probe", "probe.py", "[]", "[]")
        check(direct.returncode == 0, f"direct worker call failed: {direct.stderr}")

    check(not report["imported"], f"planted modules were imported: {report['imported']}")
    print("planted modules: not importable")
    failed = sorted(set(report["failed"]) - set(expected_failures))
    check(not failed, f"standard modules missing from the build: {failed}")
    print(f"standard library: {len(names) - len(report['failed'])} of {len(names)} modules import")
    check_environment(executable.environment, report["environment"])
    print("child environment: the same as the caller's")


def check_environment(given: Mapping[str, str], seen: Mapping[str, str]) -> None:
    def normalized(environment: Mapping[str, str]) -> dict[str, str]:
        fold = str.upper if sys.platform == "win32" else str
        # "=C:" drive entries and __CF_* are added by the operating system.
        return {
            fold(n): v for n, v in environment.items() if not n.startswith(("=", "__CF_"))
        }

    before, after = normalized(given), normalized(seen)
    if sys.platform == "win32" and "PROCESSOR_ARCHITECTURE" not in before:
        after.pop("PROCESSOR_ARCHITECTURE", None)  # Windows on ARM64 adds it itself
    if sys.platform == "darwin":  # system integrity protection may drop these itself
        before.pop("DYLD_LIBRARY_PATH", None)
        after.pop("DYLD_LIBRARY_PATH", None)
    changed = sorted(n for n in before.keys() | after.keys() if before.get(n) != after.get(n))
    check(not changed, f"the child environment differs in: {changed}")


def check_signature(path: Path) -> None:
    subprocess.run(["/usr/bin/codesign", "--verify", str(path)], check=True, timeout=60)
    print("signature: valid")


def warm_median(executable: Executable) -> float:
    """Median seconds of consecutive ``request`` runs without a helper (NFR-PRF-04)."""
    durations = []
    for _ in range(_WARM_RUNS):
        start = time.perf_counter()
        executable.document("request", "--workspace", str(executable.cwd))
        durations.append(time.perf_counter() - start)
    return statistics.median(durations)


def smoke(dist: Path) -> None:
    package = definition.load()
    path = dist / package.executable_name
    check(path.is_file(), f"no executable at {path}")
    with tempfile.TemporaryDirectory(prefix="orchestrator-smoke-") as temporary:
        base = Path(temporary)
        workspace, empty = base / "workspace", base / "empty"
        workspace.mkdir()
        empty.mkdir()
        environment = child_environment(empty)
        executable = Executable(path, environment, workspace)
        unpack = package.unpack_path(definition.product_version(), environment)

        sentinel = base / "planted-ran"
        check_unpacking(package, executable, unpack)
        check_planted(executable, unpack, sentinel)
        check_helpers(package, executable, unpack, base / "trusted")
        check_redirected(package, executable, base / "redirected", sentinel)
        if sys.platform == "darwin":
            check_signature(path)
        median = warm_median(executable)
    print(f"size: {path.stat().st_size / 1_048_576:.1f} MiB")
    # Reported only: the 500 ms limit is checked on an antivirus-enabled machine at release.
    print(f"NFR-PRF-04: median of {_WARM_RUNS} warm requests: {median * 1000:.0f} ms")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Smoke-test a built executable.")
    parser.add_argument("--dist", required=True, type=Path)
    options = parser.parse_args(argv)
    try:
        smoke(options.dist.resolve())
    except (SmokeFailure, definition.PackageError, subprocess.SubprocessError, OSError) as error:
        print(f"smoke test failed: {error}", file=sys.stderr)
        return 1
    print("smoke test passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

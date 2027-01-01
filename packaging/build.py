"""Build the native executable for the current platform (C-26).

    python packaging/build.py --output-dir <dir>

Staging and Nuitka's intermediates live in a temporary folder; only the executable is written
to the output folder. The exit status is non-zero on any failure.
"""

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ElementTree
from collections.abc import Sequence
from pathlib import Path

sys.dont_write_bytecode = True

import definition  # noqa: E402

_BUILD_TIMEOUT_SECONDS = 3600


def stage(package: definition.Definition, folder: Path) -> None:
    """Copy exactly the selected members, so that Nuitka sees nothing else."""
    for target, source in package.members().items():
        destination = folder / target
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)


def stage_source(
    package: definition.Definition, version: str, staged: Path, destination: Path
) -> Path:
    """Copy the program's source and compile into it the manifest of the staged data."""
    source = destination / Path(package.main_package).name
    shutil.copytree(
        definition.ROOT / package.main_package,
        source,
        ignore=shutil.ignore_patterns(*package.excluded_components),
    )
    hashes = {
        target: hashlib.sha256((staged / target).read_bytes()).hexdigest()
        for target in package.members()
    }
    manifest = source / "foundation" / "package_manifest.py"
    # Appended, so the rest of the module stays and a moved module fails the build.
    manifest.write_text(
        manifest.read_text(encoding="utf-8") + "\n# Appended by packaging/build.py.\n"
        f"UNPACK_PARTS = {package.unpack_parts(version)!r}\n"
        f"FILE_HASHES = {hashes!r}\n",
        encoding="utf-8",
    )
    return source


def nuitka_arguments(
    package: definition.Definition,
    *,
    version: str,
    staged: Path,
    work: Path,
    source: Path,
    stdlib: Sequence[tuple[str, bool]],
) -> list[str]:
    arguments = [
        "--mode=onefile",
        f"--onefile-tempdir-spec={package.unpack_folder.replace('{VERSION}', version)}",
        "--onefile-cache-mode=cached",
        # Compile the package as "orchestrator.__main__" and load no code from outside.
        "--python-flag=-m",
        "--python-flag=isolated",
        "--python-flag=safe_path",
        "--deployment",
        "--assume-yes-for-downloads",
        f"--output-dir={work / 'out'}",
        f"--output-filename={package.executable_name}",
        f"--report={work / 'report.xml'}",
        f"--product-name={package.name}",
        f"--product-version={version}",
        f"--file-version={version}",
    ]
    for include in package.includes:
        data = staged / include.target
        option = "--include-raw-dir" if data.is_dir() else "--include-data-files"
        arguments.append(f"{option}={data}={include.target}")
    for name, is_package in stdlib:
        arguments.append(f"--include-{'package' if is_package else 'module'}={name}")
    arguments += [f"--nofollow-import-to={name}" for name in sorted(package.stdlib_excluded)]
    arguments.append(str(source))
    return arguments


def missing_modules(package: definition.Definition, report: Path) -> list[str]:
    """Required modules that Nuitka's report does not list as part of the program."""
    included = {m.get("name") for m in ElementTree.parse(report).getroot().iter("module")}
    # In package mode the report may name the main package's modules either way.
    return [name for name in package.required_modules if name not in included]


def build(output: Path) -> Path:
    package = definition.load()
    version = definition.product_version()
    with tempfile.TemporaryDirectory(prefix="orchestrator-build-", ignore_cleanup_errors=True) as t:
        work = Path(t)
        staged = work / "stage"
        stage(package, staged)
        source = stage_source(package, version, staged, work / "source")
        arguments = nuitka_arguments(
            package,
            version=version,
            staged=staged,
            work=work,
            source=source,
            stdlib=package.stdlib_modules(),
        )
        # "-X utf8" on the build interpreter is what sets UTF-8 mode in the program.
        command = [sys.executable, "-X", "utf8", "-m", "nuitka", *arguments]
        environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        status = subprocess.run(
            command, cwd=work, env=environment, timeout=_BUILD_TIMEOUT_SECONDS
        ).returncode
        if status:
            raise definition.PackageError(f"Nuitka exited with status {status}")
        missing = missing_modules(package, work / "report.xml")
        if missing:
            raise definition.PackageError(f"modules were not compiled in: {', '.join(missing)}")
        output.mkdir(parents=True, exist_ok=True)
        result = output / package.executable_name
        shutil.copy2(work / "out" / package.executable_name, result)
    return result


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the native executable.")
    parser.add_argument("--output-dir", required=True, type=Path)
    options = parser.parse_args(argv)
    try:
        result = build(options.output_dir.resolve())
    except (definition.PackageError, subprocess.SubprocessError, OSError) as error:
        print(f"build failed: {error}", file=sys.stderr)
        return 1
    print(f"built {result} ({result.stat().st_size / 1_048_576:.1f} MiB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

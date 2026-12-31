"""CG-08: git must not track executables, archives, build folders or build metadata."""

from __future__ import annotations

import subprocess
from collections.abc import Iterable
from pathlib import Path, PurePosixPath

import pytest

ROOT = Path(__file__).resolve().parents[2]

EXECUTABLE_SUFFIXES = (".exe", ".dll", ".so", ".dylib", ".msi", ".com")
ARCHIVE_SUFFIXES = (".zip", ".tar", ".tar.gz", ".tgz", ".7z")
BUILD_FOLDER_NAMES = frozenset({"build", "dist"})
BUILD_FOLDER_SUFFIXES = (".build", ".dist", ".onefile-build", ".egg-info")
BUILD_METADATA_NAMES = frozenset({"compilation-report.xml", "nuitka-crash-report.xml"})
BUILD_METADATA_SUFFIXES = (".report.xml", ".report.html")


def is_forbidden(path: str) -> bool:
    """Return True if a tracked path is an executable, archive, build folder or build metadata."""
    parts = PurePosixPath(path).parts
    name = parts[-1].lower()
    if name.endswith(EXECUTABLE_SUFFIXES + ARCHIVE_SUFFIXES):
        return True
    if name in BUILD_METADATA_NAMES or name.endswith(BUILD_METADATA_SUFFIXES):
        return True
    for folder in (part.lower() for part in parts[:-1]):
        if folder in BUILD_FOLDER_NAMES or folder.endswith(BUILD_FOLDER_SUFFIXES):
            return True
    return False


def find_forbidden_paths(paths: Iterable[str]) -> list[str]:
    return [path for path in paths if is_forbidden(path)]


def tracked_files() -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=ROOT,
        capture_output=True,
        check=True,
        timeout=60,
    )
    return [p for p in result.stdout.decode("utf-8").split("\0") if p]


@pytest.mark.parametrize(
    "path",
    [
        "dist/x.zip",
        "a.exe",
        "build/y",
        "tools/Setup.EXE",
        "release.tar.gz",
        "bin/lib.so",
        "x.tgz",
        "x.tar",
        "bundle.7z",
        "src/orchestrator.build/main.bin",
        "app.dist/x.py",
        "app.onefile-build/a.o",
        "src/orchestrator.egg-info/PKG-INFO",
        "dist/readme.txt",
        "compilation-report.xml",
        "packaging/main.report.html",
    ],
)
def test_seeded_bad_paths_are_flagged(path: str) -> None:
    assert find_forbidden_paths([path]) == [path]


@pytest.mark.parametrize(
    "path",
    [
        "src/orchestrator/__init__.py",
        "src/orchestrator/build_info.py",
        "src/distance.py",
        "tests/gates/test_tracked_artifacts.py",
        "packaging/build.py",
        "scripts/rebuild.py",
        "skills/example/SKILL.md",
        "docs/README.md",
        "README.md",
        ".gitignore",
        ".gitattributes",
    ],
)
def test_seeded_good_paths_pass(path: str) -> None:
    assert find_forbidden_paths([path]) == []


def test_tracked_tree_has_no_forbidden_artifacts() -> None:
    files = tracked_files()
    assert "README.md" in files, "git ls-files returned no usable output"
    assert find_forbidden_paths(files) == []

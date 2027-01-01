"""CG-08: git must not track executables, archives, build folders or build metadata."""

from __future__ import annotations

import subprocess
from collections.abc import Iterable
from pathlib import Path, PurePosixPath

import pytest

ROOT = Path(__file__).resolve().parents[2]

EXECUTABLE_SUFFIXES = (".exe", ".dll", ".pyd", ".so", ".dylib", ".msi", ".com")
ARCHIVE_SUFFIXES = (
    ".zip", ".tar", ".tgz", ".txz", ".gz", ".bz2", ".xz", ".zst", ".7z", ".rar",
    ".whl", ".jar", ".pyz",
)
#: First bytes of executables and archives, which need no telling suffix (a Linux or macOS
#: executable has none).
CONTENT_SIGNATURES = (
    b"MZ",  # Windows
    b"\x7fELF",  # Linux
    b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe",  # macOS, one architecture
    b"\xfe\xed\xfa\xcf", b"\xfe\xed\xfa\xce",
    b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf",  # macOS, universal (32- and 64-bit)
    b"!<arch>\n",  # static library
    b"PK\x05\x06",  # empty zip
    b"PK\x03\x04", b"\x1f\x8b", b"\xfd7zXZ\x00", b"7z\xbc\xaf\x27\x1c", b"BZh",
    b"\x28\xb5\x2f\xfd", b"Rar!",
)
_TAR_MARK_AT = 257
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


def has_forbidden_content(path: Path) -> bool:
    """Return True if a file starts like an executable or an archive, whatever its name."""
    with path.open("rb") as handle:
        head = handle.read(_TAR_MARK_AT + 5)
    return head.startswith(CONTENT_SIGNATURES) or head[_TAR_MARK_AT:] == b"ustar"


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
        "rel.tar.xz",
        "rel.whl",
        "tool.pyd",
        "logs.gz",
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
    built = [name for name in files if (ROOT / name).is_file()]
    assert [name for name in built if has_forbidden_content(ROOT / name)] == []


@pytest.mark.parametrize(
    "content",
    [
        b"\x7fELF\x02\x01",
        b"\xcf\xfa\xed\xfe",
        b"MZ\x90\x00",
        b"PK\x03\x04",
        b"PK\x05\x06" + bytes(18),
        b"\xca\xfe\xba\xbf",
        b"!<arch>\n",
        b"\xfd7zXZ\x00",
        bytes(257) + b"ustar",
    ],
)
def test_seeded_binary_without_a_telling_name_is_flagged(tmp_path: Path, content: bytes) -> None:
    seeded = tmp_path / "orchestrator"
    seeded.write_bytes(content)
    assert has_forbidden_content(seeded)


def test_source_text_is_not_taken_for_a_binary(tmp_path: Path) -> None:
    seeded = tmp_path / "orchestrator"
    seeded.write_text("#!/bin/sh\necho ok\n", encoding="utf-8")
    assert not has_forbidden_content(seeded)


@pytest.mark.parametrize(
    ("path", "ignored"),
    [
        ("out/orchestrator", True),
        ("out/orchestrator.exe", True),
        ("rel.tar.xz", True),
        ("rel.whl", True),
        ("tool.pyd", True),
        ("logs.gz", True),
        ("src/orchestrator/new_module.py", False),
    ],
)
def test_ignore_rules_cover_build_output(path: str, ignored: bool) -> None:
    result = subprocess.run(
        ["git", "check-ignore", "--quiet", "--no-index", path], cwd=ROOT, timeout=60
    )
    assert result.returncode == (0 if ignored else 1)  # 128 is a git error

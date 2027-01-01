"""The package definition (C-26), the build arguments and the smoke test's environment."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
# First, so that an installed package named "build" cannot hide packaging/build.py.
sys.path.insert(0, str(ROOT / "packaging"))

import build  # noqa: E402
import definition  # noqa: E402
import smoke  # noqa: E402


@pytest.fixture
def package() -> definition.Definition:
    return definition.load()


def test_members_are_the_shipped_data_only(package):
    members = package.members()
    assert set(package.required_files) <= set(members)
    assert all(name.startswith(("skills/", "orchestrator/entry/")) for name in members)
    assert not [name for name in members if package.is_excluded(name)]


def test_exclusion_is_per_path_component(package, tmp_path):
    for name in (
        "skills/self-check/self_check.py",
        "skills/self-check/self_check.json",
        "skills/a/__pycache__/a.cpython-312.pyc",
        "skills/a/tests/test_a.py",
        "skills/a/contests.py",
        "src/orchestrator/entry/result.schema.json",
    ):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("x", encoding="utf-8")
    assert sorted(package.members(tmp_path)) == [
        "orchestrator/entry/result.schema.json",
        "skills/a/contests.py",
        "skills/self-check/self_check.json",
        "skills/self-check/self_check.py",
    ]


def test_a_missing_required_member_fails(package, tmp_path):
    with pytest.raises(definition.PackageError):
        package.members(tmp_path)


def test_stdlib_keeps_all_but_the_justified_exclusions(package):
    names = dict(package.stdlib_modules())
    assert {"sqlite3", "email", "tomllib", "zipfile"} <= set(names)
    assert not set(names) & set(package.stdlib_excluded)
    assert all(package.stdlib_excluded.values())


def test_build_arguments(package, tmp_path):
    build.stage(package, tmp_path / "stage")
    arguments = build.nuitka_arguments(
        package,
        version="9.8.7",
        staged=tmp_path / "stage",
        work=tmp_path,
        source=tmp_path / "source",
        stdlib=[("email", True), ("csv", False)],
    )
    assert "--mode=onefile" in arguments
    assert "--onefile-tempdir-spec={CACHE_DIR}/orchestrator-runtime/9.8.7" in arguments
    assert f"--include-raw-dir={tmp_path / 'stage' / 'skills'}=skills" in arguments
    assert "--include-package=email" in arguments
    assert "--include-module=csv" in arguments
    assert "--nofollow-import-to=tkinter" in arguments
    assert arguments[-1] == str(tmp_path / "source")


def test_missing_modules_are_named(package, tmp_path):
    report = tmp_path / "report.xml"
    present = "".join(f'<module name="{n}"/>' for n in package.required_modules[1:])
    report.write_text(f"<report>{present}</report>", encoding="utf-8")
    assert build.missing_modules(package, report) == [package.required_modules[0]]


def test_unpack_folder_is_per_version_and_apart_from_the_data_folder(package):
    environment = {"LOCALAPPDATA": "/local", "HOME": "/home/u"}
    folder = package.unpack_path("1.2.3", environment)
    assert folder.parts[-2:] == ("orchestrator-runtime", "1.2.3")


def test_smoke_environment_leads_to_no_python(tmp_path):
    source = {"PATH": "/usr/bin", "PYTHONPATH": "x", "VIRTUAL_ENV": "x", "TEMP": "t"}
    environment = smoke.child_environment(tmp_path, source)
    assert environment["PATH"] == str(tmp_path)
    assert environment["TEMP"] == "t"
    assert not {"PYTHONPATH", "VIRTUAL_ENV"} & set(environment)


def test_the_manifest_compiled_in_covers_every_member(package, tmp_path):
    build.stage(package, tmp_path / "stage")
    source = build.stage_source(package, "9.8.7", tmp_path / "stage", tmp_path / "source")
    namespace: dict = {}
    exec((source / "foundation/package_manifest.py").read_text(encoding="utf-8"), namespace)
    assert namespace["UNPACK_PARTS"] == ("orchestrator-runtime", "9.8.7")
    assert set(namespace["FILE_HASHES"]) == set(package.members())
    original = (ROOT / "src/orchestrator/foundation/package_manifest.py").read_text("utf-8")
    assert original.endswith("= None\n")  # the generated copy never reaches the tree
    generated = (source / "foundation/package_manifest.py").read_text(encoding="utf-8")
    assert generated.startswith(original)  # nothing else in the module is lost

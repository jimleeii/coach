"""Compiled mode: only what was built into the program is trusted (FR-SEC-08, D1)."""

import hashlib
import importlib
import sys

import pytest
from harness import files_under, link_directory

from orchestrator.entry import worker
from orchestrator.foundation import import_guard, locator, package_manifest, process_tree
from orchestrator.foundation.diagnostics import Diagnostics
from orchestrator.foundation.values import Interpreter
from orchestrator.services import trust_gate


@pytest.fixture
def built(product, monkeypatch):
    """A product that behaves as an executable unpacked in the right place."""
    product.script("skills/demo/run.py", "print('ran')\n")
    product.script("skills/demo/data/x.json", "{}\n")
    hashes = {
        p.relative_to(product.package).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in files_under(product.package)
    }
    monkeypatch.setattr(package_manifest, "FILE_HASHES", hashes)
    monkeypatch.setattr(locator, "is_compiled", lambda: True)
    monkeypatch.setattr(locator, "unpack_root", lambda: product.package)
    product.trust("mode = 'strict'\nroots = []\n")
    return product


def decide(skill="demo", script="run.py"):
    return trust_gate.authorize(skill, script, diagnostics=Diagnostics(None))


def denied(*args) -> str:
    decision = decide(*args)
    assert isinstance(decision, trust_gate.Denial), decision
    return decision.reason


def test_a_skill_that_matches_the_build_runs(built):
    assert decide().built_in_directory == built.package / "skills" / "demo"


def test_a_skill_from_a_trusted_root_opens_no_package_folder(built):
    other = built.base / "trusted"
    built.script("skills/mine/m.py", "", root=other)
    built.trust(f"roots = ['{other}']\n")
    assert decide("mine", "m.py").built_in_directory is None


@pytest.mark.parametrize("folder", [None, "verified"])
def test_the_worker_allows_only_the_folder_the_gate_verified(built, monkeypatch, folder):
    directory = folder and built.base / folder
    decision = trust_gate.Authorization(
        built.package / "skills/demo/run.py", Interpreter.PRODUCT_WORKER, directory
    )
    allowed: list = []
    monkeypatch.setattr(trust_gate, "authorize", lambda *args, **kwargs: decision)
    monkeypatch.setattr(import_guard, "allow", allowed.append)
    monkeypatch.setattr(process_tree, "contain_current_process", lambda: None)
    monkeypatch.setattr(worker, "_bound", lambda timeout: None)  # it would end the test run
    monkeypatch.setattr(worker, "_run", lambda path, args: 0)
    assert worker.main(["demo", "run.py"]) == 0
    assert allowed == ([directory] if directory else [])


@pytest.mark.parametrize(
    "change",
    [
        lambda s: (s / "run.py").write_text("print('RAN')\n", encoding="utf-8"),
        lambda s: (s / "data/x.json").write_text("[]\n", encoding="utf-8"),
        lambda s: (s / "data/x.json").unlink(),
        lambda s: (s / "json.py").write_text("", encoding="utf-8"),
        lambda s: (s / "__pycache__").mkdir() or (s / "__pycache__/a.pyc").write_bytes(b"x"),
        lambda s: link_directory(s / "linked", s / "data"),
    ],
    ids=["script", "data", "removed", "extra", "bytecode", "link"],
)
def test_a_changed_skill_folder_is_denied(built, change):
    change(built.package / "skills" / "demo")
    assert "built" in denied()


def test_a_skill_that_was_not_built_in_is_denied(built):
    built.script("skills/planted/p.py", "print('planted')\n")
    assert "built" in denied("planted", "p.py")


def test_a_build_without_a_manifest_runs_no_package_script(built, monkeypatch):
    monkeypatch.setattr(package_manifest, "FILE_HASHES", None)
    assert "built" in denied()


def test_a_redirected_unpack_folder_runs_nothing(built, monkeypatch, capsys):
    other = built.base / "trusted"
    built.script("skills/mine/m.py", "", root=other)
    built.trust(f"roots = ['{other}']\n")
    assert isinstance(decide("mine", "m.py"), trust_gate.Authorization)
    monkeypatch.setattr(locator, "unpack_root", lambda: built.base / "expected")
    for skill, script in (("demo", "run.py"), ("mine", "m.py")):
        assert "unpack folder" in denied(skill, script)
    assert "warning" in capsys.readouterr().err


def test_import_guard_blocks_planted_modules(tmp_path, monkeypatch):
    for name in ("planted_root", "skills/s/sibling_of_skill"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / f"{name}.py").write_text("", encoding="utf-8")
    monkeypatch.setattr(sys, "path_hooks", list(sys.path_hooks))
    monkeypatch.setattr(sys, "path_importer_cache", {})
    monkeypatch.setattr(sys, "path", [str(tmp_path), str(tmp_path / "skills" / "s"), *sys.path])
    monkeypatch.setattr(import_guard, "_allowed", [])
    import_guard.install(tmp_path)
    for name in ("planted_root", "sibling_of_skill"):
        with pytest.raises(ModuleNotFoundError):
            importlib.import_module(name)
    import_guard.allow(tmp_path / "skills" / "s")
    assert importlib.import_module("sibling_of_skill")
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("planted_root")
    monkeypatch.delitem(sys.modules, "sibling_of_skill")

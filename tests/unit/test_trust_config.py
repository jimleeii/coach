"""Trust level and allowed roots (FR-SEC-07, FR-SEC-08)."""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from harness import link_directory, sentinel_body

from orchestrator.foundation.diagnostics import Diagnostics
from orchestrator.services import trust_config, trust_gate
from orchestrator.services.trust_config import TrustConfigError, normalize_mode

STRICTEST = "strict-no-symlinks"


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("strict", "strict"),
        ("  STRICT \n", "strict"),
        ("Strict-No-Symlinks", STRICTEST),
        ("", STRICTEST),
        ("permissive", STRICTEST),
        ("stric", STRICTEST),
        (None, STRICTEST),
        (1, STRICTEST),
    ],
)
def test_mode_is_normalized_and_unknown_means_strictest(given, expected):
    assert normalize_mode(given) == expected


def test_default_file_is_created_once_and_never_overwritten(product):
    trust_config.ensure_exists()
    assert trust_config.load({}).mode == "strict"
    product.trust('mode = "strict-no-symlinks"\n')
    trust_config.ensure_exists()
    assert trust_config.load({}).mode == STRICTEST


@pytest.mark.parametrize("content", ["roots = []", 'mode = ""', 'mode = "Permissive"'])
def test_missing_empty_or_unknown_mode_in_the_file_is_strictest(product, content):
    product.trust(content)
    assert trust_config.load({}).mode == STRICTEST


@pytest.mark.parametrize(
    "content",
    [
        b"mode = ",
        b'mode = "strict"\nextra = 1',
        b'roots = "C:/x"',
        b"roots = [1]",
        b'roots = ["relative/path"]',
        b"\xff\xfe",
        b"\xef\xbb\xbfmode = ",
        b'\xef\xbb\xbf\xef\xbb\xbfmode = "strict"',
        b'mode = "strict"\n\xef\xbb\xbfroots = []',
        'mode = "strict"'.encode("utf-16"),
    ],
)
def test_unusable_configuration_raises(product, content):
    product.data.mkdir()
    (product.data / "trust.toml").write_bytes(content)
    with pytest.raises(TrustConfigError):
        trust_config.load({})


def test_a_byte_order_mark_is_accepted(product):
    """Windows PowerShell and some editors put one in front of UTF-8 text."""
    product.script("skills/demo/x.py", "print()\n")
    product.data.mkdir()
    (product.data / "trust.toml").write_bytes(b'\xef\xbb\xbfmode = "strict"\r\nroots = []\r\n')
    assert trust_config.load({}).mode == "strict"
    assert isinstance(decide("demo", "x.py"), trust_gate.Authorization)


@pytest.mark.parametrize(
    ("file_mode", "variable", "expected"),
    [
        ("strict", "strict-no-symlinks", STRICTEST),
        ("strict", "permissive", STRICTEST),
        ("strict", "", STRICTEST),
        ("strict", " Strict ", "strict"),
        (STRICTEST, "strict", STRICTEST),
    ],
)
def test_environment_may_only_tighten(product, file_mode, variable, expected):
    product.trust(f'mode = "{file_mode}"')
    assert trust_config.load({"ORCHESTRATOR_TRUST_MODE": variable}).mode == expected


def test_environment_root_is_ignored_with_one_warning(product, tmp_path):
    product.trust('mode = "strict"')
    config = trust_config.load({"ORCHESTRATOR_REPO_ROOT": str(tmp_path)})
    assert config.roots == ()
    assert len(config.warnings) == 1


def test_root_that_does_not_exist_is_ignored_with_a_warning(product, tmp_path):
    missing = (tmp_path / "gone").as_posix()
    product.trust(f'mode = "strict"\nroots = ["{missing}"]')
    config = trust_config.load({})
    assert config.roots == ()
    assert missing in config.warnings[0]


# --- roots and levels through the gate -------------------------------------


def decide(skill: str, script: str):
    return trust_gate.authorize(skill, script, diagnostics=Diagnostics(None))


@pytest.fixture
def workspace_skill(product, tmp_path):
    product.script("skills/demo/x.py", "print()\n")
    body = sentinel_body(tmp_path / "sentinel")
    product.script("skills/theirs/x.py", body, root=product.workspace)
    return product


@pytest.mark.parametrize("mode", ["strict", "strict-no-symlinks", "permissive", "", " STRICT "])
def test_unconfigured_workspace_is_blocked_at_every_level(workspace_skill, mode, monkeypatch):
    workspace_skill.trust(f'mode = "{mode}"')
    monkeypatch.chdir(workspace_skill.workspace)
    monkeypatch.setenv("ORCHESTRATOR_REPO_ROOT", str(workspace_skill.workspace))
    assert isinstance(decide("theirs", "x.py"), trust_gate.Denial)
    assert isinstance(decide("demo", "x.py"), trust_gate.Authorization)


def test_configured_workspace_may_run_but_cannot_shadow_the_package(workspace_skill):
    workspace = workspace_skill.workspace
    workspace_skill.trust(f'mode = "strict"\nroots = ["{workspace.as_posix()}"]')
    workspace_skill.script("skills/demo/x.py", "print('impostor')\n", root=workspace)
    assert isinstance(decide("theirs", "x.py"), trust_gate.Authorization)
    assert decide("demo", "x.py").path.is_relative_to(workspace_skill.package.resolve())


@pytest.mark.parametrize(
    ("mode", "allowed"),
    [("strict", True), (" Strict", True), (STRICTEST, False), ("permissive", False), ("", False)],
)
def test_link_handling_follows_the_level(product, mode, allowed):
    product.script("skills/demo/real/x.py", "print()\n")
    skill = product.package / "skills" / "demo"
    link_directory(skill / "alias", skill / "real")
    product.trust(f'mode = "{mode}"')
    assert isinstance(decide("demo", "alias/x.py"), trust_gate.Authorization) is allowed


def test_gate_runs_scripts_only_from_the_documented_folder(product):
    root = Path(__file__).resolve().parents[2]
    policy = (root / "docs/rules/Trust.Boundary.md").read_text(encoding="utf-8")
    section = policy.split("### Allowed script locations")[1].split("###")[0]
    [documented] = re.findall(r"^\d+\. \*\*.*?\*\*: `([\w-]+)/", section, re.MULTILINE)

    product.trust(f'mode = "strict"\nroots = ["{product.workspace.as_posix()}"]')
    product.script(f"{documented}/demo/x.py", "print()\n")
    assert isinstance(decide("demo", "x.py"), trust_gate.Authorization)

    for trusted in (product.package, product.workspace):
        for other in ("scripts", "test-scripts"):
            product.script(f"{other}/y.py", "print()\n", root=trusted)  # the old flat layout
            product.script(f"{other}/demo/y.py", "print()\n", root=trusted)
            product.script(f"{other}/old/y.py", "print()\n", root=trusted)
            assert isinstance(decide("demo", "y.py"), trust_gate.Denial)
            assert isinstance(decide("old", "y.py"), trust_gate.Denial)
            assert isinstance(decide("demo", f"../../{other}/demo/y.py"), trust_gate.Denial)


def test_policy_sample_finds_the_trust_file_without_the_environment(tmp_path):
    """A client may copy the sample, so no variable may move its trust.toml (D1)."""
    root = Path(__file__).resolve().parents[2]
    policy = (root / "docs/rules/Trust.Boundary.md").read_text(encoding="utf-8")
    sample = policy.split("```python\n")[1].split("```")[0]
    # A fresh process each time: Windows remembers a folder it has already looked up.
    program = sample + "\nprint(data_dir())"

    fake = tmp_path / "profile"
    (fake / "AppData" / "Local").mkdir(parents=True)
    moved = {name: str(fake) for name in ("HOME", "USERPROFILE", "LOCALAPPDATA")}

    def found(environment):
        argv = [sys.executable, "-I", "-B", "-c", program]
        done = subprocess.run(
            argv, env=environment, capture_output=True, text=True, check=True, timeout=30
        )
        return done.stdout

    assert found({**os.environ, **moved}) == found(dict(os.environ))

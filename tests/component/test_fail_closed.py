"""Fault injection on the trust check (NFR-SEC-01, SAD section 8.7)."""

import json
import sys

import pytest

from orchestrator.foundation import launcher, locator, values
from orchestrator.foundation.diagnostics import Diagnostics
from orchestrator.services import trust_config, trust_gate


@pytest.fixture
def gate(product):
    product.script("skills/demo/x.py", "print('ran')\n")
    product.trust('mode = "strict"')
    product.diagnostics = Diagnostics(product.data)
    return product


def launches(monkeypatch) -> list:
    calls: list = []
    monkeypatch.setattr(launcher, "run", lambda *args, **kwargs: calls.append(args))
    return calls


def denial_records(product) -> list[dict]:
    lines = (product.data / "diagnostics.log").read_text().splitlines()
    return [record for record in map(json.loads, lines) if record["kind"] == "denial"]


def run(product, script: str = "x.py"):
    return trust_gate.run_script(
        "demo", script, [], cwd=product.workspace, diagnostics=product.diagnostics
    )


def assert_denied(product, monkeypatch, script: str = "x.py") -> None:
    calls = launches(monkeypatch)
    assert isinstance(run(product, script), trust_gate.Denial)
    assert calls == []
    assert len(denial_records(product)) == 1


@pytest.mark.parametrize(
    ("module", "name"),
    [
        (trust_config, "load"),
        (locator, "package_root"),
        (locator, "is_within"),
        (trust_gate, "_resolve"),
    ],
)
def test_crash_inside_the_gate_denies(gate, monkeypatch, module, name):
    def crash(*args, **kwargs):
        raise RuntimeError("injected")

    monkeypatch.setattr(module, name, crash)
    assert_denied(gate, monkeypatch)


def test_missing_configuration_denies(gate, monkeypatch):
    (gate.data / "trust.toml").unlink()
    assert_denied(gate, monkeypatch)


def test_unreadable_configuration_denies(gate, monkeypatch):
    (gate.data / "trust.toml").unlink()
    (gate.data / "trust.toml").mkdir()
    assert_denied(gate, monkeypatch)


def test_invalid_configuration_denies_and_names_the_file(gate, monkeypatch):
    gate.trust("mode = ")
    assert_denied(gate, monkeypatch)
    assert "trust.toml" in denial_records(gate)[0]["message"]


def test_unknown_file_type_denies(gate, monkeypatch):
    gate.script("skills/demo/x.rb", "")
    assert_denied(gate, monkeypatch, "x.rb")


def test_launch_failure_denies(gate, monkeypatch):
    monkeypatch.setattr(locator, "product_argv", lambda: [str(gate.base / "no-such-program")])
    assert isinstance(run(gate), trust_gate.Denial)
    assert len(denial_records(gate)) == 1


def test_powershell_is_launched_by_system_path_without_bypass_flags(gate, monkeypatch):
    gate.script("skills/demo/x.ps1", "Write-Output 'x'\n")
    calls = launches(monkeypatch)
    outcome = run(gate, "x.ps1")
    if sys.platform != "win32":
        assert isinstance(outcome, trust_gate.Denial)
        return
    ((argv,),) = calls
    assert argv[0] == str(locator.windows_shell())
    assert locator.windows_shell().is_file()
    assert argv[1:4] == ["-NoProfile", "-NonInteractive", "-File"]
    assert not any("executionpolicy" in a.lower() or a.lower() == "-ep" for a in argv)


def test_trust_level_is_the_same_before_and_after_a_call(gate):
    before = (trust_config.load({}), (gate.data / "trust.toml").read_bytes())
    assert run(gate).launch.stdout == "ran\n"
    assert before == (trust_config.load({}), (gate.data / "trust.toml").read_bytes())


def denied_message(product, skill: str, script: str) -> str:
    """The message of the one denial record this request adds."""
    before = len(denial_records(product)) if (product.data / "diagnostics.log").exists() else 0
    outcome = trust_gate.run_script(
        skill, script, [], cwd=product.workspace, diagnostics=product.diagnostics
    )
    assert isinstance(outcome, trust_gate.Denial)
    (record,) = denial_records(product)[before:]
    return record["message"]


def hidden(name: str) -> str:
    return f"<{len(name)} characters, not shown>"


@pytest.mark.parametrize(
    "text",
    [
        "summarise the confidential merger plan",
        "summarise-the-confidential-merger-plan",
        "sk-live-51H8xQ2eZvKYlo2C0aBcDeFgH",
        "missing.py",
        "x.py. . .",
        "merger\0plan",
        "merger" * 20_000,
        "merger/" * 5_000,
    ],
    # Named here: pytest would put the whole text in the name, too long for Windows.
    ids=["prose", "slug", "key", "missing", "trailing-dots", "nul", "long-name", "long-path"],
)
def test_denial_record_shows_only_the_length_of_a_name_that_does_not_exist(gate, text):
    """A prompt passed as a name must not reach the log (FR-SEC-05, FR-SEC-06)."""
    as_skill = denied_message(gate, text, "x.py")
    assert f"(skill={hidden(text)} script={hidden('x.py')})" in as_skill
    if text != "x.py. . .":  # Windows opens x.py by this name, so it may not be denied
        as_script = denied_message(gate, "demo", text)
        assert f"(skill='demo' script={hidden(text)})" in as_script
    assert (gate.data / "debug.log").read_text() == ""


@pytest.mark.parametrize("script", ["my tool.rb", "sub folder/r\u00e9sum\u00e9 \u6587.rb"])
def test_denial_record_shows_the_names_of_what_exists(gate, script):
    gate.script(f"skills/demo/{script}", "")
    assert f"(skill='demo' script={script!r})" in denied_message(gate, "demo", script)


def test_denial_record_shows_names_from_a_trusted_root(gate):
    root = gate.base / "trusted"
    gate.script("skills/other skill/x.rb", "", root=root)
    gate.trust(f'mode = "strict"\nroots = [{json.dumps(str(root))}]')
    message = denied_message(gate, "other skill", "x.rb")
    assert "(skill='other skill' script='x.rb')" in message


def test_denial_record_uses_the_package_when_the_configuration_is_unreadable(gate):
    gate.trust("mode = ")
    assert "(skill='demo' script='x.py')" in denied_message(gate, "demo", "x.py")


def test_interpreter_without_a_command_denies(gate, monkeypatch):
    monkeypatch.setattr(values, "INTERPRETERS", {".rb": "not-yet-supported"})
    gate.script("skills/demo/x.rb", "")
    assert_denied(gate, monkeypatch, "x.rb")

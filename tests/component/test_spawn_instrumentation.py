"""Every script launch goes through the one gate (FR-SEC-02, FR-SEC-03)."""

import ast
import sys
from pathlib import Path

import bootstrap

from orchestrator.entry import gateway
from orchestrator.foundation import launcher
from orchestrator.services import trust_gate

SOURCE = bootstrap.SRC / "orchestrator"
_SPAWN_EVENTS = (
    "subprocess.Popen",
    "os.system",
    "os.exec",
    "os.spawn",
    "os.startfile",
    "os.posix_spawn",
)


def test_each_process_started_by_a_request_is_one_gate_launch(product, monkeypatch, capfdbinary):
    product.script("skills/demo/x.py", "print()\n")
    events: list[str] = []
    launches, gated = [], []
    active = [True]

    def hook(event: str, args: tuple) -> None:
        if active[0] and event in _SPAWN_EVENTS:
            events.append(event)

    sys.addaudithook(hook)
    real_run, real_gate = launcher.run, trust_gate.run_script

    def spy_run(argv, **kwargs):
        launches.append(kwargs["timeout"])
        return real_run(argv, **kwargs)

    def spy_gate(*args, **kwargs):
        gated.append(args[:2])
        return real_gate(*args, **kwargs)

    monkeypatch.setattr(launcher, "run", spy_run)
    monkeypatch.setattr(trust_gate, "run_script", spy_gate)
    workspace = str(product.workspace)
    try:
        gateway.main(["request", "--workspace", workspace, "--skill", "demo", "--script", "x.py"])
        gateway.main(["request", "--workspace", workspace])
        gateway.main(["init", "--workspace", workspace])
    finally:
        active[0] = False
    assert gated == [("demo", "x.py")]
    assert launches == [30]
    assert events == ["subprocess.Popen"]


def imports_of(path: Path) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            found |= {f"{node.module}.{alias.name}" for alias in node.names} | {node.module}
    return found


def modules_importing(*names: str) -> set[str]:
    return {
        path.relative_to(SOURCE).as_posix()
        for path in SOURCE.rglob("*.py")
        if imports_of(path) & set(names)
    }


def test_only_the_launcher_can_start_a_process():
    assert modules_importing("subprocess", "multiprocessing") == {"foundation/launcher.py"}


def test_only_the_trust_gate_uses_the_launcher():
    assert modules_importing("orchestrator.foundation.launcher") == {"services/trust_gate.py"}


def test_no_module_imports_a_higher_layer():
    layers = {"foundation": 0, "services": 1, "coordination": 2, "entry": 3}
    for path in SOURCE.rglob("*.py"):
        own = layers.get(path.parent.name)
        if own is None:
            continue
        for name in imports_of(path):
            parts = name.split(".")
            if parts[0] == "orchestrator" and len(parts) > 1 and parts[1] in layers:
                assert layers[parts[1]] <= own, f"{path.name} imports {name}"


def test_runtime_uses_the_standard_library_only():
    for path in SOURCE.rglob("*.py"):
        for name in imports_of(path):
            top = name.split(".")[0]
            assert top == "orchestrator" or top in sys.stdlib_module_names, f"{path.name}: {name}"

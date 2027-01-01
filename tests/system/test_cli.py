"""The R0 command line: documents, exit statuses, initialization and request cost."""

import json
import os
import subprocess
import sys
from pathlib import Path

import bootstrap
import pytest
from harness import SCHEMA_PATH, check_schema, document, files_under, link_directory

from orchestrator.entry import gateway
from orchestrator.entry.result import ErrorCode, ExitStatus, Status


def codes(completed) -> list[str]:
    return [error["code"] for error in document(completed)["errors"]]


def test_init_succeeds_and_version_control_shows_no_store_file(product):
    subprocess.run(["git", "init", "-q"], cwd=product.workspace, check=True)
    for _ in range(2):
        completed = product.run("init", "--workspace", str(product.workspace))
        result = document(completed)
        assert (completed.returncode, result["operation"], result["errors"]) == (0, "init", [])
    store = product.workspace / ".wiki" / "orchestrator"
    (store / "Runbook.md").write_text("prompt text", encoding="utf-8")
    status = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all"],
        cwd=product.workspace,
        capture_output=True,
        text=True,
        check=True,
    )
    assert status.stdout == ""
    assert (product.data / "trust.toml").read_text(encoding="utf-8") == (
        'mode = "strict"\nroots = []\n'
    )


def test_init_refuses_a_linked_store(product, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    link_directory(product.workspace / ".wiki", outside)
    completed = product.run("init", "--workspace", str(product.workspace))
    assert (completed.returncode, codes(completed)) == (1, ["initialization_failed"])
    assert list(outside.iterdir()) == []


@pytest.mark.parametrize(
    "arguments",
    [
        [],
        ["score"],
        ["--help"],
        ["request"],
        ["init", "--workspace"],
        ["request", "--work", "{ws}"],
        ["request", "--workspace", "{ws}/absent"],
        ["request", "--workspace", "{ws}", "--skill", "demo"],
        ["request", "--workspace", "{ws}", "--script", "a.py"],
        ["request", "--workspace", "{ws}", "--", "stray"],
        ["init", "--workspace", "{ws}", "--skill", "demo", "--script", "a.py"],
    ],
)
def test_invalid_invocation_is_one_document_and_status_2(product, arguments):
    completed = product.run(*(a.replace("{ws}", str(product.workspace)) for a in arguments))
    assert completed.returncode == ExitStatus.INVALID_INVOCATION
    assert document(completed)["status"] == "invalid"
    assert codes(completed) == ["invalid_invocation"]
    assert not (product.workspace / ".wiki").exists()


def test_script_failure_reports_exit_code_and_output(product):
    product.script("skills/demo/fail.py", "print('partial')\nraise SystemExit(7)\n")
    completed = product.request("demo", "fail.py")
    result = document(completed)
    assert (completed.returncode, codes(completed)) == (1, ["script_failed"])
    assert result["outputs"][0]["exitCode"] == 7
    assert result["outputs"][0]["standardOutput"] == "partial\n"


@pytest.mark.parametrize("module", ["pytest", "no_such_module"])
def test_missing_module_is_named_and_site_packages_are_unreachable(product, module):
    product.script("skills/demo/imports.py", f"import {module}\n")
    completed = product.request("demo", "imports.py")
    assert completed.returncode == 1
    assert f"missing module '{module}'" in document(completed)["errors"][0]["message"]


def test_helper_cannot_import_the_product_source_path(product):
    product.script(
        "skills/demo/path.py",
        "import sys\nprint(any(p.endswith(('site-packages', 'src')) for p in sys.path))\n",
    )
    assert document(product.request("demo", "path.py"))["outputs"][0]["standardOutput"] == "False\n"


def test_arguments_reach_the_script_verbatim_and_output_is_utf8(product):
    product.script("skills/demo/echo.py", "import json, sys\nprint(json.dumps(sys.argv[1:]))\n")
    product.script("skills/demo/uni.py", "print('\\u00e9\\u4e2d')\n")
    arguments = ["a b", 'quo"te', "&echo x", "%PATH%", "--", "--skill", "é"]
    completed = product.request("demo", "echo.py", *arguments, env={"PYTHONIOENCODING": "ascii"})
    assert json.loads(document(completed)["outputs"][0]["standardOutput"]) == arguments
    assert document(product.request("demo", "uni.py"))["outputs"][0]["standardOutput"] == "é中\n"


def test_noisy_helper_does_not_break_the_document(product):
    product.script(
        "skills/demo/noisy.py",
        "import sys\nprint('{\"a\": 1}')\nprint('noise', file=sys.stderr)\n",
    )
    completed = product.request("demo", "noisy.py")
    assert document(completed)["outputs"][0]["standardOutput"] == '{"a": 1}\n'
    assert "noise" not in completed.stdout


def test_a_crash_still_gives_one_document(product, monkeypatch, capfdbinary):
    def boom(*args, **kwargs):
        print("stray output")
        raise RuntimeError("secret detail")

    monkeypatch.setattr(gateway.initializer, "initialize", boom)
    status = gateway.main(["request", "--workspace", str(product.workspace)])
    result = json.loads(capfdbinary.readouterr().out)
    check_schema(result, json.loads(SCHEMA_PATH.read_text(encoding="utf-8")))
    assert status == ExitStatus.REQUEST_FAILURE
    assert [e["code"] for e in result["errors"]] == ["internal_error"]
    assert "secret detail" not in json.dumps(result)


def test_an_operation_without_handling_fails_and_writes_nothing(product, monkeypatch, capfdbinary):
    monkeypatch.setattr(gateway, "_OPERATIONS", (*gateway._OPERATIONS, "added"))
    status = gateway.main(["added", "--workspace", str(product.workspace)])
    result = json.loads(capfdbinary.readouterr().out)
    assert status == ExitStatus.REQUEST_FAILURE
    assert [e["code"] for e in result["errors"]] == ["internal_error"]
    assert list(product.workspace.iterdir()) == []


def test_schema_and_code_agree():
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    properties = schema["properties"]
    assert properties["status"]["enum"] == list(Status)
    error_codes = properties["errors"]["items"]["properties"]["code"]["enum"]
    assert error_codes == list(ErrorCode)
    assert list(schema["x-exitStatus"].values()) == list(ExitStatus)


def test_python_dash_m_runs_from_the_source_layout(tmp_path):
    """The only test without the bootstrap; the guard is loaded through sitecustomize."""
    support = bootstrap.SUPPORT / "site"
    completed = subprocess.run(
        [sys.executable, "-B", "-m", "orchestrator", "nonsense"],
        capture_output=True,
        encoding="utf-8",
        timeout=60,
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": os.pathsep.join([str(support), str(bootstrap.SRC)])},
    )
    assert completed.returncode == 2
    assert document(completed)["status"] == "invalid"


def snapshot(*roots: Path) -> set[Path]:
    return {path for root in roots for path in files_under(root)}


def test_later_requests_create_no_file_outside_the_store(product):
    product.script("skills/demo/ok.py", "print('ok')\n")
    store = product.workspace / ".wiki" / "orchestrator"
    assert product.request("demo", "ok.py").returncode == 0
    first = snapshot(product.base)
    for debug in ("", "1"):
        for _ in range(3):
            completed = product.request("demo", "ok.py", env={"ORCHESTRATOR_DEBUG": debug})
            assert completed.returncode == 0
        product.request("demo", "absent.py")
    assert {p for p in snapshot(product.base) - first if store not in p.parents} == set()
    assert sorted(p.name for p in product.data.iterdir()) == [
        "debug.log",
        "debug.log.1",
        "diagnostics.log",
        "diagnostics.log.1",
        "trust.toml",
    ]


def test_a_later_request_reads_no_more_directories(product, capfdbinary):
    reads: list[str] = []
    active = [True]

    def hook(event, args):
        if active[0] and event in ("os.scandir", "os.listdir", "glob.glob"):
            reads.append(event)

    sys.addaudithook(hook)
    request = ["request", "--workspace", str(product.workspace)]
    try:
        assert gateway.main(request) == 0
        first = len(reads)
        for index in range(30):
            (product.workspace / f"folder{index}").mkdir()
            gateway.main(request)
        reads.clear()
        gateway.main(request)
        assert len(reads) <= first
    finally:
        active[0] = False


_ON_A_DRIVE = [
    pytest.param(name, marks=pytest.mark.skipif(sys.platform != "win32", reason="drive letters"))
    for name in ("C:...", "C: ", "C:. ")
]


@pytest.mark.parametrize(
    "name",
    ["", " ", ". ", "...", " . . ", "\t", "./ ", "./...", ".\\. . .", "src/...", *_ON_A_DRIVE],
)
@pytest.mark.parametrize("operation", ["init", "request"])
def test_blank_workspace_is_refused_and_writes_nothing(product, operation, name):
    completed = product.run(operation, "--workspace", name)
    assert completed.returncode == 2, completed.stdout
    assert document(completed)["status"] == "invalid"
    assert list(product.workspace.iterdir()) == []


@pytest.mark.parametrize("name", [".", ".."])
def test_dot_and_dot_dot_still_name_a_workspace(product, monkeypatch, name):
    inner = product.workspace / "inner"
    inner.mkdir()
    monkeypatch.chdir(inner)
    assert gateway.parse(["init", "--workspace", name]).workspace == (inner / name).resolve()

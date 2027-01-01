"""What a PowerShell helper's errors do to the result, under the real Windows PowerShell."""

import sys

import pytest
from harness import document

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows shell only")


@pytest.fixture
def shell(product, monkeypatch):
    """Run a script body through the product, under the machine's own execution policy."""
    monkeypatch.delenv("PSExecutionPolicyPreference", raising=False)

    def request(body: str, *, skill_path: str = "skills/demo/x.ps1"):
        product.script(skill_path, body)
        completed = product.request("demo", skill_path.removeprefix("skills/demo/"))
        result = document(completed)
        message = "".join(error["message"] for error in result["errors"])
        if "about_Execution_Policies" in message.replace(" ", ""):
            pytest.skip("this machine's execution policy blocks scripts")
        return completed, result, message

    return request


# For an unknown command PowerShell first searches every installed module, which takes longer
# than the script time limit on some machines. The error is the same without that search.
_NO_SEARCH = "$PSModuleAutoLoadingPreference = 'None'\n"


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("Write-Error 'bad'\n", "bad"),
        (
            f"{_NO_SEARCH}no-such-command\n'after'\n",
            "'no-such-command' is not recognized",
        ),
        ("Get-Item C:\\no\\such\\item\nWrite-Output 'after'\n", "Cannot find path"),
    ],
)
def test_an_error_that_powershell_displays_fails_the_request(shell, body, expected):
    completed, result, message = shell(body)
    assert (completed.returncode, result["status"]) == (1, "failure")
    assert result["errors"][0]["code"] == "script_failed"
    assert message.startswith("the script reported an error: "), message
    assert expected in message
    assert "FullyQualifiedErrorId" not in message
    assert result["outputs"][0]["exitCode"] == 0


def test_output_after_an_error_is_still_returned(shell):
    _, result, _ = shell("Write-Output 'before'\nWrite-Error 'bad'\nWrite-Output 'after'\n")
    assert result["outputs"][0]["standardOutput"] == "before\nafter\n"


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("throw 'boom'\n", "boom"),
        ("$ErrorActionPreference = 'Stop'\nWrite-Error 'boom'\n", "boom"),
        ('throw "first line`nboom"\n', "first line boom"),
        ("if (\n", "Missing condition in if statement"),
    ],
)
def test_a_terminating_error_is_returned_with_its_message(shell, body, expected):
    completed, result, message = shell(body)
    assert completed.returncode == 1
    assert result["outputs"][0]["exitCode"] == 1
    assert message.startswith("the script exited with 1: "), message
    assert expected in message
    assert "FullyQualifiedErrorId" not in message
    assert "char:" not in message


@pytest.mark.parametrize(
    ("body", "expected"),
    [("throw 'boom'\n", "boom"), ("if (\n", "Missing condition in if statement after 'if ('.")],
)
def test_the_message_survives_a_position_line_that_powershell_wraps(shell, body, expected):
    folder = "folder with a long name/" * 4
    _, _, message = shell(body, skill_path=f"skills/demo/{folder}x.ps1")
    assert message == f"the script exited with 1: {expected}"


@pytest.mark.parametrize(
    "body",
    [
        "Write-Output 'ok'\n",
        "try { throw 'handled' } catch { }\nWrite-Output 'ok'\n",
        "Get-Item C:\\no\\such\\item -ErrorAction SilentlyContinue\nWrite-Output 'ok'\n",
        "[Console]::Error.WriteLine('progress')\nWrite-Output 'ok'\n",
        "cmd /c 'echo progress 1>&2'\nWrite-Output 'ok'\n",
        "Write-Warning 'careful'\n",
    ],
)
def test_handled_errors_warnings_and_plain_error_output_stay_success(shell, body):
    completed, result, _ = shell(body)
    assert (completed.returncode, result["status"]) == (0, "success")


def test_an_explicit_exit_code_is_preserved(shell):
    _, result, message = shell("[Console]::Error.WriteLine('why')\nexit 3\n")
    assert result["outputs"][0]["exitCode"] == 3
    assert message == "the script exited with 3: why"


def test_a_last_line_written_after_an_error_still_explains_the_exit(shell):
    _, _, message = shell("Write-Error 'early'\n[Console]::Error.WriteLine('why')\nexit 3\n")
    assert message == "the script exited with 3: why"


def test_a_script_passes_on_a_programs_exit_code_with_exit(shell):
    _, result, message = shell("cmd /c exit 7\nexit $LASTEXITCODE\n")
    assert result["outputs"][0]["exitCode"] == 7
    assert message == "the script exited with 7"


def test_python_helpers_may_print_the_same_text(product):
    product.script(
        "skills/demo/x.py",
        "import sys\n"
        "print('    + CategoryInfo          : x', file=sys.stderr)\n"
        "print('    + FullyQualifiedErrorId : x', file=sys.stderr)\n",
    )
    assert document(product.request("demo", "x.py"))["status"] == "success"


_NATIVE = "cmd /c 'echo warn 1>&2'"


@pytest.mark.parametrize(
    "line",
    [
        f"{_NATIVE} 2>&1",
        f"{_NATIVE} *>&1",
        f"{_NATIVE} 2>&1 | Out-Host",
        "cmd /c '(echo one& echo two) 1>&2' 2>&1",
    ],
)
def test_a_programs_redirected_error_output_is_not_a_script_error(shell, line):
    completed, result, _ = shell(f"{line}\nWrite-Output 'ok'\n")
    assert (completed.returncode, result["status"]) == (0, "success")


@pytest.mark.parametrize(
    "body",
    [
        f"Write-Error 'real'\n{_NATIVE} 2>&1\n",
        f"{_NATIVE} 2>&1\nWrite-Error 'real'\n",
    ],
)
def test_an_error_beside_a_programs_error_output_still_counts(shell, body):
    completed, _, message = shell(body)
    assert completed.returncode == 1
    assert message.startswith("the script reported an error: "), message
    assert message.endswith(": real"), message


def test_a_programs_error_output_still_explains_a_failing_exit(shell):
    _, _, message = shell(f"{_NATIVE} 2>&1\nexit 3\n")
    assert message.startswith("the script exited with 3: cmd : warn"), message


@pytest.mark.parametrize(
    ("body", "expected"),
    [('throw "diff:`n+ added"\n', "diff: + added"), ("throw '+ added'\n", "+ added")],
)
def test_message_lines_that_start_with_a_plus_are_kept(shell, body, expected):
    _, _, message = shell(body)
    assert message == f"the script exited with 1: {expected}"


@pytest.mark.parametrize("body", ["cmd /c exit 7\n", "cmd /c exit 7\nWrite-Output 'on'\n"])
def test_a_programs_exit_code_that_is_not_passed_on_reports_success(shell, body):
    """The accepted limitation: the helper contract in rules/Trust.Boundary."""
    completed, result, _ = shell(body)
    assert (completed.returncode, result["status"]) == (0, "success")
    assert result["outputs"][0]["exitCode"] == 0


def test_a_script_that_checks_a_programs_exit_code_fails_there(shell):
    check = "if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }"
    _, result, message = shell(f"cmd /c exit 7\n{check}\nWrite-Output 'later'\n")
    assert message == "the script exited with 7"
    assert result["outputs"][0]["standardOutput"] == ""


@pytest.mark.parametrize(
    "line",
    [
        "Write-Error (($o | Out-String).Trim())",
        "Write-Error ($o | Out-String)",
    ],
)
@pytest.mark.parametrize("command", [_NATIVE, "cmd /c '(echo one& echo two) 1>&2'"])
def test_an_error_made_from_a_programs_error_output_still_counts(shell, command, line):
    completed, _, message = shell(f"$o = {command} 2>&1\n{line}\nWrite-Output 'ok'\n")
    assert completed.returncode == 1
    assert message.removeprefix("the script reported an error: ").strip(), message

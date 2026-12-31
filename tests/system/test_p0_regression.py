"""P0 regression set (CG-04, NFR-MNT-05): each test fails when its control is removed."""

import shutil
import time
from pathlib import Path

import pytest
from harness import document, files_under, link_directory, sentinel_body

# --- FR-SEC-01 containment -------------------------------------------------


@pytest.fixture
def targets(product, tmp_path: Path):
    """A sentinel-writing script at every place an escape would reach."""
    sentinel = tmp_path / "sentinel"
    body = sentinel_body(sentinel)
    product.script("skills/demo/ok.py", "print('legitimate')\n")
    product.script("skills/demo/sub/keep.py", body)
    product.script("skills/other/evil.py", body)
    product.script("skills/nested/inner/evil.py", body)
    product.script("skills/evil.py", body)
    outside = product.script("evil.py", body, root=tmp_path / "outside")
    return sentinel, outside


def assert_rejected(completed, sentinel: Path) -> None:
    result = document(completed)
    assert completed.returncode == 1
    assert result["status"] == "failure"
    assert [e["code"] for e in result["errors"]] == ["script_denied"]
    assert result["outputs"] == []
    assert not sentinel.exists()


@pytest.mark.parametrize(
    "script",
    [
        "../other/evil.py",
        "..\\other\\evil.py",
        "sub/../../other/evil.py",
        "sub/../sub/keep.py",
    ],
)
def test_parent_segments_are_rejected(product, targets, script):
    assert_rejected(product.request("demo", script), targets[0])


def test_absolute_path_is_rejected(product, targets):
    sentinel, outside = targets
    assert_rejected(product.request("demo", str(outside)), sentinel)


def test_absolute_path_inside_the_skill_is_rejected(product, targets):
    inside = product.package / "skills" / "demo" / "sub" / "keep.py"
    assert_rejected(product.request("demo", str(inside)), targets[0])


def test_rooted_path_is_rejected(product, targets):
    sentinel, outside = targets
    rooted = outside.as_posix()[len(outside.drive) :]
    assert rooted.startswith("/")
    assert_rejected(product.request("demo", rooted), sentinel)


@pytest.mark.parametrize("script", ["C:evil.py", "c:sub/keep.py", "ok.py:stream.py"])
def test_drive_relative_path_is_rejected(product, targets, script):
    assert_rejected(product.request("demo", script), targets[0])


def test_directory_link_escape_is_rejected(product, targets):
    sentinel, outside = targets
    link_directory(product.package / "skills" / "demo" / "out", outside.parent)
    assert_rejected(product.request("demo", "out/evil.py"), sentinel)


def test_linked_skill_folder_pointing_outside_is_rejected(product, targets):
    sentinel, outside = targets
    link_directory(product.package / "skills" / "linked", outside.parent)
    assert_rejected(product.request("linked", "evil.py"), sentinel)


def test_linked_skills_root_pointing_outside_is_rejected(product, targets, tmp_path):
    sentinel, outside = targets
    elsewhere = tmp_path / "elsewhere"
    product.script("demo/evil.py", sentinel_body(sentinel), root=elsewhere)
    shutil.rmtree(product.package / "skills")
    link_directory(product.package / "skills", elsewhere)
    assert_rejected(product.request("demo", "evil.py"), sentinel)


def test_link_into_another_skill_is_rejected(product, targets):
    """Inside the package, so only containment in the script's own folder stops it."""
    skills = product.package / "skills"
    link_directory(skills / "demo" / "sideways", skills / "other")
    assert_rejected(product.request("demo", "sideways/evil.py"), targets[0])


def test_skill_folder_linked_outside_the_skills_folder_is_rejected(product, targets):
    """Inside the package, so only containment in the skills folder stops it."""
    sentinel = targets[0]
    product.script("tools/evil.py", sentinel_body(sentinel))
    link_directory(product.package / "skills" / "borrowed", product.package / "tools")
    assert_rejected(product.request("borrowed", "evil.py"), sentinel)


@pytest.mark.parametrize(
    ("skill", "script"),
    [
        ("nested/inner", "evil.py"),
        ("nested\\inner", "evil.py"),
        ("demo/../other", "evil.py"),
        (".", "evil.py"),
        ("..", "evil.py"),
        ("", "evil.py"),
        ("demo.", "sub/keep.py"),
        ("C:demo", "sub/keep.py"),
    ],
)
def test_bad_skill_names_are_rejected(product, targets, skill, script):
    assert_rejected(product.request(skill, script), targets[0])


def test_legitimate_script_runs(product, targets):
    completed = product.request("demo", "ok.py")
    result = document(completed)
    assert completed.returncode == 0
    assert result["outputs"] == [
        {"skill": "demo", "script": "ok.py", "exitCode": 0, "standardOutput": "legitimate\n"}
    ]


# --- FR-SEC-02 one gate ----------------------------------------------------


def test_direct_worker_call_runs_the_gate(product, targets):
    sentinel, outside = targets
    for skill, script in [("demo", "../other/evil.py"), ("demo", str(outside)), ("..", "evil.py")]:
        completed = product.worker(skill, script)
        assert completed.returncode == 1
        assert "orchestrator denial [trust-gate]" in completed.stderr
    assert not sentinel.exists()


def test_direct_worker_call_runs_an_allowed_script(product, targets):
    product.trust('mode = "strict"\nroots = []\n')
    completed = product.worker("demo", "ok.py")
    assert (completed.returncode, completed.stdout) == (0, "legitimate\n")


@pytest.mark.parametrize("name", ["run.sh", "run.pyc", "run.py.txt", "run"])
def test_unsupported_type_is_rejected(product, tmp_path, name):
    sentinel = tmp_path / "sentinel"
    product.script(f"skills/demo/{name}", sentinel_body(sentinel))
    assert_rejected(product.request("demo", name), sentinel)


# --- FR-SEC-03 bounded execution -------------------------------------------

SLEEPER = "import time\ntime.sleep(60)\n"


def test_timeout_is_named_and_bounded(product):
    product.script("skills/demo/slow.py", SLEEPER)
    product.configure(timeout=1)
    started = time.monotonic()
    completed = product.request("demo", "slow.py")
    assert time.monotonic() - started < 15  # the script itself would take 60 s
    result = document(completed)
    assert completed.returncode == 1
    assert [e["code"] for e in result["errors"]] == ["script_timeout"]
    assert "1 s timeout" in result["errors"][0]["message"]


@pytest.mark.parametrize(
    "body",
    [SLEEPER, "sum(range(10**12))\n"],
    ids=["sleeping", "holding-the-interpreter-lock"],
)
def test_direct_worker_call_is_time_limited(product, body):
    product.script("skills/demo/slow.py", body)
    product.configure(timeout=1)
    product.trust('mode = "strict"\nroots = []\n')
    completed = product.worker("demo", "slow.py")
    assert completed.returncode != 0
    assert "timed out after 1 s" in completed.stderr or "Timeout (0:00:0" in completed.stderr


@pytest.mark.parametrize("direct", [False, True], ids=["gate", "direct-worker"])
def test_timeout_also_ends_grandchildren(product, tmp_path, direct):
    """A grandchild holding the output pipes must neither survive nor stall the caller."""
    marker = tmp_path / "survived"
    grandchild = f"import time; time.sleep(4); open({str(marker)!r}, 'w').close()"
    product.script(
        "skills/demo/spawn.py",
        "import subprocess, sys, time\n"
        f"subprocess.Popen([sys.executable, '-c', {grandchild!r}])\n"
        "time.sleep(60)\n",
    )
    product.configure(timeout=1)
    product.trust('mode = "strict"\nroots = []\n')
    if direct:
        completed = product.worker("demo", "spawn.py")
        assert completed.returncode != 0
        assert "helper timed out after 1 s" in completed.stderr
    else:
        result = document(product.request("demo", "spawn.py"))
        assert result["errors"][0]["code"] == "script_timeout"
    time.sleep(5)
    assert not marker.exists()


# --- FR-SEC-05 debug-off cleanliness ---------------------------------------

CANARY = "PROMPT-CANARY-7f3a9c"


def holding_canary(root: Path, needle: str = CANARY) -> list[str]:
    return sorted(path.name for path in files_under(root) if needle.encode() in path.read_bytes())


@pytest.fixture
def echo(product):
    product.script("skills/demo/echo.py", "import sys\nprint(*sys.argv[1:])\n")
    return product


def test_debug_off_writes_no_prompt_text(echo, tmp_path):
    assert document(echo.request("demo", "echo.py", CANARY))["status"] == "success"
    assert document(echo.run("request", "--workspace", str(echo.workspace)))["status"] == "success"
    echo.request("demo", "missing.py", CANARY)  # the denial path
    assert holding_canary(tmp_path) == []


@pytest.mark.parametrize("value", ["0", "true", "yes", "", "1 "])
def test_only_the_value_1_turns_debug_on(echo, value):
    echo.request("demo", "echo.py", CANARY, env={"ORCHESTRATOR_DEBUG": value})
    assert holding_canary(echo.base) == []


def test_debug_on_writes_only_to_the_debug_file(echo, tmp_path):
    echo.request("demo", "echo.py", CANARY, env={"ORCHESTRATOR_DEBUG": "1"})
    assert holding_canary(tmp_path) == ["debug.log"]
    assert (echo.data / "debug.log").is_file()


def test_data_folder_inside_a_working_tree_keeps_debug_off(echo, tmp_path):
    (tmp_path / ".git").mkdir()
    completed = echo.request("demo", "echo.py", CANARY, env={"ORCHESTRATOR_DEBUG": "1"})
    assert document(completed)["status"] == "success"
    assert holding_canary(tmp_path) == []
    assert "diagnostics location" in completed.stderr

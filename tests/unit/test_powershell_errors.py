"""Finding the errors Windows PowerShell displayed, in its standard error text."""

import pytest

from orchestrator.foundation.powershell_errors import ReportedError, reported_error

_INFO = "    + CategoryInfo          : NotSpecified: (:) [Write-Error], WriteErrorException\n"
_ID = "    + FullyQualifiedErrorId : WriteErrorException,x.ps1\n \n"
_END = _INFO + _ID


@pytest.mark.parametrize(
    ("stderr", "message"),
    [
        ("C:\\s\\x.ps1 : bad\n" + _END, "C:\\s\\x.ps1 : bad"),
        ("boom\nAt C:\\s\\x.ps1:1 char:1\n+ throw 'boom'\n+ ~~~~\n" + _END, "boom"),
        # A translated position line.
        ("boom\nBei C:\\s\\x.ps1:1 Zeichen:1\n+ throw 'boom'\n+ ~~~~\n" + _END, "boom"),
        # A position line cut in the middle of the path.
        ("boom\nAt C:\\long\\x\n.ps1:1 char:1\n+ throw 'boom'\n+ ~~~~\n" + _END, "boom"),
        # A position line wrapped before a path that does not fit beside the first word.
        ("boom\nAt \nC:\\long\\x.ps1:1 \nchar:1\n+ throw 'boom'\n+ ~~~~\n" + _END, "boom"),
        ("At \nC:\\long\\x.ps1:1 \nchar:5\n+ if (\n+     ~\nMissing.\n" + _END, "Missing."),
        # Wrapped at a space, which stays at the end of the line.
        (
            "The term is not \nrecognized.\nAt line:1 char:1\n+ x\n+ ~\n" + _END,
            "The term is not recognized.",
        ),
        # Wrapped in the middle of a word, at the full width.
        ("a" * 119 + "\nbc\nAt line:1 char:1\n+ x\n+ ~\n" + _END, "a" * 119 + "bc"),
        # A parse error puts the message after the position.
        (
            "At C:\\s\\x.ps1:1 char:5\n+ if (\n+     ~\nMissing condition.\n" + _END,
            "Missing condition.",
        ),
    ],
)
def test_the_message_is_taken_from_the_error_record(stderr, message):
    assert reported_error(stderr) == ReportedError(message, ends_output=True)


def test_the_last_error_is_reported():
    stderr = "first\n" + _END + "second\n" + _END
    assert reported_error(stderr) == ReportedError("second", ends_output=True)


def test_output_after_the_last_error_is_noted():
    assert reported_error("bad\n" + _END + "why\n") == ReportedError("bad", ends_output=False)


def test_a_long_message_keeps_only_its_last_lines():
    noise = "".join(f"line {number}\n" for number in range(40))
    message = reported_error(noise + "bad\n" + _END).message
    assert message.endswith("line 39 bad")
    assert "line 20 " not in message


@pytest.mark.parametrize(
    "stderr",
    [
        "",
        "progress\n",
        "see FullyQualifiedErrorId : x\n",
        "    + FullyQualifiedErrorId : on its own\n",
        "    + CategoryInfo          : on its own\n",
    ],
)
def test_other_text_is_not_an_error_record(stderr):
    assert reported_error(stderr) is None


_NATIVE = (
    "cmd : warn \nAt line:1 char:1\n+ cmd /c x 2>&1\n+ ~~~~~\n"
    "    + CategoryInfo          : NotSpecified: (warn :String) [], RemoteException\n"
    "    + FullyQualifiedErrorId : NativeCommandError\n \n"
)


def test_a_programs_error_output_can_be_left_out():
    assert reported_error(_NATIVE + "two\n", ignore_native=True) is None
    assert reported_error(_NATIVE).message == "cmd : warn"
    for stderr in ("bad\n" + _END + _NATIVE, _NATIVE + "bad\n" + _END):
        assert reported_error(stderr, ignore_native=True).message == "bad"


def test_an_error_identifier_that_only_starts_the_same_way_counts():
    stderr = "bad\n" + _INFO + "    + FullyQualifiedErrorId : NativeCommandError,x.ps1\n \n"
    assert reported_error(stderr, ignore_native=True).message == "bad"


_ECHO = "At line:1 char:1\n+ throw x\n+ ~~~~~~~\n"


@pytest.mark.parametrize(
    ("block", "message"),
    [
        ("diff:\n+ added\n" + _ECHO, "diff: + added"),
        ("+ added\n" + _ECHO, "+ added"),
        ("diff:\n+ ~~~\n" + _ECHO, "diff: + ~~~"),
        # Without a marker line nothing is known to be source, so all of it is kept.
        ("one\n+ two\n", "one + two"),
    ],
)
def test_only_the_marked_echo_is_taken_for_source(block, message):
    assert reported_error(block + _END).message == message


_POSITION = "At C:\\s\\x\n.ps1:1 char:1\n"


@pytest.mark.parametrize(
    ("block", "message"),
    [
        # A 60 to 70 column console cuts the marker line: after "+ " ...
        ("gone\n" + _POSITION + "+ \na-long-command \n-a\n+ \n~~~~~~~~\n", "gone"),
        # ... inside the tildes ...
        ("boom\n" + _POSITION + "+ throw ('on \na cons ...\n+ ~~~~~~\n~~~~\n", "boom"),
        # ... or after the spaces that put them under a later column.
        ("late\n" + _POSITION + "+ $x = 1;  throw 'late' \n+        \n~~~~~~~~\n", "late"),
        ("At C:\\s\\x.ps1:1 char:5\n+ if (\n+     \n~\nMissing.\n", "Missing."),
    ],
)
def test_a_wrapped_marker_line_still_marks_the_source(block, message):
    assert reported_error(block + _END).message == message


@pytest.mark.parametrize(
    ("block", "message"),
    [
        ("x.ps1 : title\n~~~~\n", "x.ps1 : title ~~~~"),
        ("C:\\a long \npath\\x.ps1 : title\n~~~~\n", "C:\\a long path\\x.ps1 : title ~~~~"),
        ("x.ps1 : no folder named \n~\n", "x.ps1 : no folder named ~"),
        ("cannot open ~\n" + _ECHO, "cannot open ~"),
        ("title\n~~~~\n" + _ECHO, "title ~~~~"),
    ],
)
def test_a_message_may_hold_tildes(block, message):
    assert reported_error(block + _END).message == message


def test_a_record_quoted_in_an_error_message_does_not_hide_that_error():
    quoted = "x.ps1 : " + _NATIVE.rstrip(" \n") + "\n"
    assert reported_error(quoted + _END, ignore_native=True).message == "x.ps1 : cmd : warn"


def test_a_record_with_no_message_still_says_something():
    # The quoted record ends with a blank line, so all that is left is the labels.
    stderr = "x.ps1 : " + _NATIVE + _END
    assert reported_error(stderr, ignore_native=True).message == (
        "no message (WriteErrorException,x.ps1)"
    )

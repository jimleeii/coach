"""The errors Windows PowerShell displayed, read from a helper's standard error.

Under ``-File`` an error that does not end the script, such as ``Write-Error`` or an unknown
command, leaves the exit code at 0, so the displayed record is the only sign of it. Its two
label lines are not translated; the position line above them is.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass

_CATEGORY = re.compile(r" *\+ CategoryInfo +: ")
_IDENTIFIER = re.compile(r" *\+ FullyQualifiedErrorId : ")
#: ``At C:\...``, ``At \\server\...`` or ``At line:1``, whatever the first word is.
_POSITION = re.compile(r"\S+ (?:[A-Za-z]:\\|\\\\|line:\d)")
#: The ``~`` line that ends the echo of the source, under what it marks. A narrow console cuts
#: it: the start is then ``+`` with spaces or tildes, and each further line holds only those.
_ECHO_START = re.compile(r"\+ [ ~]*$")
_ECHO_OVERFLOW = re.compile(r"[ ~]*$")
#: What a program writes to a redirected standard error, which need not be an error.
_NATIVE = re.compile(r" *\+ FullyQualifiedErrorId : NativeCommandError *$")
#: A line this long was cut by the console's width, not ended by the message.
_FULL_LINE = 119
_MESSAGE_LINES = 10


@dataclass(frozen=True)
class ReportedError:
    message: str
    #: Nothing was written to standard error after this record.
    ends_output: bool


def reported_error(stderr: str, *, ignore_native: bool = False) -> ReportedError | None:
    """The last error record in ``stderr``, if there is one.

    ``ignore_native`` passes over the records made of a program's redirected error output.
    """
    lines = stderr.split("\n")
    message = None
    start = 0  # where the text after the previous record begins
    category = None
    index = 0
    while index < len(lines):
        if category is None and _CATEGORY.match(lines[index]):
            category = index
        elif category is not None and _IDENTIFIER.match(lines[index]):
            # Only a record that stands alone is a program's output. Without the blank line
            # after it, it is quoted in the message of an error whose own labels follow.
            following = "".join(lines[index + 1 : index + 2])
            alone = _NATIVE.match(lines[index]) and not following.strip()
            if not (ignore_native and alone):
                identifier = lines[index].partition(" : ")[2].strip()
                message = _message(lines[start:category]) or f"no message ({identifier})"
            while index < len(lines) and lines[index].strip():  # a blank line ends the record
                index += 1
            start, category = index + 1, None
        index += 1
    if message is None:
        return None
    return ReportedError(message, ends_output=not any(line.strip() for line in lines[start:]))


def _message(block: Sequence[str]) -> str:
    """The message of a record, without the position and source lines.

    Lines are left out only around a ``~`` marker, since a message may itself hold ``+`` lines.
    """
    markers = [index for index in range(len(block)) if _ends_marker(block, index)]
    if not markers:
        return _joined(block)
    # A parse error has its message after the source lines, any other error before them.
    rest = block[markers[-1] + 1 :] or block[: _position(block, markers[-1])]
    return _joined(rest) or _joined(block)


def _ends_marker(block: Sequence[str], index: int) -> bool:
    """Whether a marker ends here; tildes that no echo line leads to are message text."""
    if "~" not in block[index]:
        return False
    while index > 0 and _ECHO_OVERFLOW.match(block[index]):
        index -= 1
    return bool(_ECHO_START.match(block[index]))


def _position(block: Sequence[str], marker: int) -> int:
    """Where the position line above the source lines that end at ``marker`` begins."""
    for index in range(marker - 1, -1, -1):
        # A long path may be wrapped onto the line after the first word, so look at both.
        pair = "".join(block[index : index + 2])
        if not block[index].startswith("+ ") and _POSITION.match(pair):
            return index
    # A translated position line need not match; it is the line above the source.
    start = marker
    while start > 0 and block[start - 1].startswith("+ "):
        start -= 1
    return max(start - 1, 0)


def _joined(lines: Sequence[str]) -> str:
    parts = []
    for line in lines[-_MESSAGE_LINES:]:
        parts.append(line if line.endswith(" ") or len(line) >= _FULL_LINE else f"{line} ")
    return "".join(parts).strip()

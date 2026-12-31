"""The result document of the command line; its contract is ``result.schema.json``."""

from dataclasses import dataclass, field
from enum import IntEnum, StrEnum

from orchestrator import __version__


class ExitStatus(IntEnum):
    SUCCESS = 0
    REQUEST_FAILURE = 1
    INVALID_INVOCATION = 2
    REJECTED_RECORD = 3  # from R1
    REJECTED_TICKET = 4  # from R1


class Status(StrEnum):
    SUCCESS = "success"
    FAILURE = "failure"
    INVALID = "invalid"


class ErrorCode(StrEnum):
    INVALID_INVOCATION = "invalid_invocation"
    INITIALIZATION_FAILED = "initialization_failed"
    SCRIPT_DENIED = "script_denied"
    SCRIPT_TIMEOUT = "script_timeout"
    SCRIPT_FAILED = "script_failed"
    INTERNAL_ERROR = "internal_error"


@dataclass(frozen=True)
class Error:
    code: ErrorCode
    message: str


@dataclass(frozen=True)
class ScriptOutput:
    skill: str
    script: str
    exit_code: int
    standard_output: str


@dataclass(frozen=True)
class Result:
    operation: str
    status: Status = Status.SUCCESS
    outputs: tuple[ScriptOutput, ...] = field(default=())
    errors: tuple[Error, ...] = field(default=())

    @property
    def exit_status(self) -> ExitStatus:
        return {
            Status.SUCCESS: ExitStatus.SUCCESS,
            Status.FAILURE: ExitStatus.REQUEST_FAILURE,
            Status.INVALID: ExitStatus.INVALID_INVOCATION,
        }[self.status]

    def to_document(self) -> dict:
        return {
            "operation": self.operation,
            "status": self.status,
            "outputs": [
                {
                    "skill": o.skill,
                    "script": o.script,
                    "exitCode": o.exit_code,
                    "standardOutput": o.standard_output,
                }
                for o in self.outputs
            ],
            "errors": [{"code": e.code, "message": e.message} for e in self.errors],
            "metadata": {"productVersion": __version__},
        }

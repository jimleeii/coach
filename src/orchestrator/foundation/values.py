"""Shared Policy Values (C-10): the single runtime definition of each constant."""

from enum import StrEnum
from types import MappingProxyType


class TrustMode(StrEnum):
    STRICT = "strict"
    STRICT_NO_SYMLINKS = "strict-no-symlinks"


class Interpreter(StrEnum):
    PRODUCT_WORKER = "product-worker"
    WINDOWS_SHELL = "windows-shell"


STRICTEST_MODE = TrustMode.STRICT_NO_SYMLINKS

SKILLS_DIRECTORY = "skills"
#: Allowed script folders under a trusted root (equal to the policy text, FR-SEC-08).
ALLOWED_DIRECTORIES = (SKILLS_DIRECTORY, "scripts", "test-scripts")

#: File suffix to interpreter; any other type is rejected (FR-SEC-02).
INTERPRETERS = MappingProxyType(
    {".py": Interpreter.PRODUCT_WORKER, ".ps1": Interpreter.WINDOWS_SHELL}
)

#: Read at call time, so that tests can lower it inside the process. No setting changes it.
SCRIPT_TIMEOUT_SECONDS: float = 30

DIAGNOSTICS_MAX_BYTES = 10 * 1024 * 1024

#: Variables the build tool adds; none may reach a helper or a child process (C-14).
BUILD_TOOL_PREFIX = "NUITKA_"

WORKER_COMMAND = "__worker__"
DEBUG_VARIABLE = "ORCHESTRATOR_DEBUG"
TRUST_MODE_VARIABLE = "ORCHESTRATOR_TRUST_MODE"
RETIRED_ROOT_VARIABLE = "ORCHESTRATOR_REPO_ROOT"

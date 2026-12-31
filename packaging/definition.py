"""Reads ``package.toml``, the one package definition (C-26). No runtime code imports this."""

import fnmatch
import importlib.util
import os
import sys
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
DEFINITION_FILE = Path(__file__).with_name("package.toml")


class PackageError(Exception):
    """The package cannot be built as defined."""


@dataclass(frozen=True)
class Include:
    source: str
    target: str


@dataclass(frozen=True)
class Definition:
    name: str
    main_package: str
    unpack_folder: str
    includes: tuple[Include, ...]
    excluded_components: tuple[str, ...]
    required_files: tuple[str, ...]
    required_modules: tuple[str, ...]
    stdlib_excluded: Mapping[str, str]

    @property
    def executable_name(self) -> str:
        return self.name + (".exe" if sys.platform == "win32" else "")

    def is_excluded(self, relative: str) -> bool:
        return any(
            fnmatch.fnmatchcase(part.lower(), pattern.lower())
            for part in PurePosixPath(relative).parts
            for pattern in self.excluded_components
        )

    def members(self, root: Path = ROOT) -> dict[str, Path]:
        """Every data file to ship: target path in the unpack folder to source file."""
        found: dict[str, Path] = {}
        for include in self.includes:
            source = root / include.source
            if source.is_file():
                found[include.target] = source
                continue
            if not source.is_dir():
                raise PackageError(f"included source is missing: {include.source}")
            for path in sorted(source.rglob("*")):
                relative = path.relative_to(source).as_posix()
                if path.is_file() and not self.is_excluded(relative):
                    found[f"{include.target}/{relative}"] = path
        missing = sorted(set(self.required_files) - set(found))
        if missing:
            raise PackageError(f"required members are missing: {', '.join(missing)}")
        return found

    def stdlib_modules(self) -> list[tuple[str, bool]]:
        """(name, is a package) for each standard module of this interpreter to include."""
        modules = []
        skipped = set(self.stdlib_excluded) | set(sys.builtin_module_names)
        for name in sorted(sys.stdlib_module_names - skipped):
            spec = importlib.util.find_spec(name)
            if spec is not None:  # the list also names other platforms' modules
                modules.append((name, spec.submodule_search_locations is not None))
        return modules

    def unpack_parts(self, version: str) -> tuple[str, ...]:
        """The unpack folder below the cache folder, as the program itself derives it."""
        prefix = "{CACHE_DIR}/"
        if not self.unpack_folder.startswith(prefix):
            raise PackageError(f"unpack_folder must start with {prefix}")
        return tuple(self.unpack_folder[len(prefix) :].replace("{VERSION}", version).split("/"))

    def unpack_path(self, version: str, environment: Mapping[str, str] = os.environ) -> Path:
        """Where the executable unpacks, resolved as the Nuitka bootstrap resolves it."""
        if sys.platform == "win32":
            cache = environment["LOCALAPPDATA"]
        else:
            cache = environment.get("XDG_CACHE_HOME", "")
            if not cache.startswith("/"):
                cache = f"{environment['HOME']}/.cache"
        return Path(self.unpack_folder.format(CACHE_DIR=cache, VERSION=version))


def load(path: Path = DEFINITION_FILE) -> Definition:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    program, required = data["program"], data["required"]
    return Definition(
        name=program["name"],
        main_package=program["main_package"],
        unpack_folder=program["unpack_folder"],
        includes=tuple(Include(**item) for item in data["include"]),
        excluded_components=tuple(data["exclude"]["components"]),
        required_files=tuple(required["files"]),
        required_modules=tuple(required["modules"]),
        stdlib_excluded=data["stdlib_exclude"],
    )


def product_version(root: Path = ROOT) -> str:
    namespace: dict = {}
    exec((root / "src/orchestrator/__init__.py").read_text(encoding="utf-8"), namespace)
    return namespace["__version__"]

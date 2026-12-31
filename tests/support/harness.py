"""Fixture builders shared by the tests."""

import json
import os
import subprocess
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import bootstrap

from orchestrator.foundation import locator, values

SCHEMA_PATH = bootstrap.SRC / "orchestrator" / "entry" / "result.schema.json"


@dataclass
class Product:
    """One isolated product installation: package root, data folder and workspace."""

    base: Path
    package: Path
    data: Path
    workspace: Path
    config: Path

    @classmethod
    def create(cls, base: Path) -> "Product":
        folders = (base / name for name in ("package", "data", "workspace", "config.json"))
        product = cls(base, *folders)
        (product.package / "skills" / "demo").mkdir(parents=True)
        product.workspace.mkdir()
        product.configure()
        return product

    def configure(self, *, timeout: float | None = None) -> None:
        settings = {"data_dir": str(self.data), "package_root": str(self.package)}
        settings["timeout"] = timeout
        self.config.write_text(json.dumps(settings), encoding="utf-8")

    def script(self, relative: str, body: str, *, root: Path | None = None) -> Path:
        path = (root or self.package) / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
        return path

    def trust(self, text: str) -> None:
        self.data.mkdir(parents=True, exist_ok=True)
        (self.data / "trust.toml").write_text(text, encoding="utf-8")

    def run(self, *args: str, env: dict[str, str] | None = None, cwd: Path | None = None):
        """Run the product in a child process."""
        return subprocess.run(
            [*bootstrap.child_argv(str(self.config)), *args],
            capture_output=True,
            encoding="utf-8",
            timeout=60,
            cwd=cwd or self.workspace,
            env={**os.environ, **(env or {})},
        )

    def request(self, skill: str, script: str, *args: str, env: dict[str, str] | None = None):
        command = ["request", "--workspace", str(self.workspace)]
        command += ["--skill", skill, "--script", script]
        return self.run(*command, *(["--", *args] if args else []), env=env)

    def worker(self, *args: str, cwd: Path | None = None):
        """Call the hidden worker mode directly, as an agent could."""
        return self.run(values.WORKER_COMMAND, *args, cwd=cwd)

    def patch_in_process(self, monkeypatch) -> None:
        monkeypatch.setattr(locator, "package_root", lambda: self.package)
        monkeypatch.setattr(locator, "user_data_dir", lambda: self.data)
        monkeypatch.setattr(locator, "product_argv", lambda: bootstrap.child_argv(str(self.config)))


def sentinel_body(sentinel: Path) -> str:
    """A script that proves it ran by creating a file."""
    return f"open({str(sentinel)!r}, 'w').close()\nprint('ran')\n"


def link_directory(link: Path, target: Path) -> None:
    """A directory link that needs no privilege on any platform."""
    if sys.platform == "win32":
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)


def check_schema(value: object, schema: dict, where: str = "$") -> None:
    """Check the JSON Schema keywords the result schema uses; raise on any other keyword."""
    known = {
        "$schema",
        "$id",
        "title",
        "description",
        "type",
        "required",
        "properties",
        "additionalProperties",
        "items",
        "enum",
        "x-exitStatus",
    }
    assert not set(schema) - known, f"unsupported keyword at {where}: {set(schema) - known}"
    types = {"object": dict, "array": list, "string": str, "integer": int}
    if "type" in schema:
        assert type(value) is types[schema["type"]], f"{where}: not a {schema['type']}: {value!r}"
    if "enum" in schema:
        assert value in schema["enum"], f"{where}: {value!r} not in {schema['enum']}"
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        missing = set(schema.get("required", ())) - set(value)
        assert not missing, f"{where}: missing {missing}"
        if schema.get("additionalProperties") is False:
            extra = set(value) - set(properties)
            assert not extra, f"{where}: extra {extra}"
        for key in set(value) & set(properties):
            check_schema(value[key], properties[key], f"{where}.{key}")
    if isinstance(value, list):
        for index, item in enumerate(value):
            check_schema(item, schema.get("items", {}), f"{where}[{index}]")


def document(completed) -> dict:
    """Parse standard output as exactly one schema-valid JSON document."""
    result = json.loads(completed.stdout)  # raises on anything before or after the document
    check_schema(result, json.loads(SCHEMA_PATH.read_text(encoding="utf-8")))
    return result


def files_under(root: Path) -> Iterator[Path]:
    """Every file below root, without following directory links."""
    for folder, directories, names in os.walk(root):
        directories[:] = [d for d in directories if not os.path.isjunction(os.path.join(folder, d))]
        for name in names:
            yield Path(folder) / name

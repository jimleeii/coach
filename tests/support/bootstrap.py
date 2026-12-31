"""Test-only entry: patch the product inside the child, then run it.

Usage: python -I -S bootstrap.py <config.json> <product arguments...>
The product itself honours no variable or flag for any of these seams.
"""

import json
import runpy
import sys
from pathlib import Path

SUPPORT = Path(__file__).resolve().parent
SRC = SUPPORT.parents[1] / "src"


def child_argv(config: str) -> list[str]:
    return [sys.executable, "-I", "-S", "-B", "-X", "utf8", str(Path(__file__)), config]


def main() -> None:
    config_path = sys.argv[1]
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    sys.path[:0] = [str(SUPPORT), str(SRC)]
    import guard

    guard.install()
    from orchestrator.foundation import locator, values

    del sys.path[:2]

    data_dir = Path(config["data_dir"])
    locator.user_data_dir = lambda: data_dir
    locator.product_argv = lambda: child_argv(config_path)
    if config.get("package_root"):
        package_root = Path(config["package_root"])
        locator.package_root = lambda: package_root
    if config.get("timeout"):
        values.SCRIPT_TIMEOUT_SECONDS = config["timeout"]
    sys.argv = [sys.argv[0], *sys.argv[2:]]
    runpy.run_module("orchestrator", run_name="__main__", alter_sys=True)


if __name__ == "__main__":
    main()

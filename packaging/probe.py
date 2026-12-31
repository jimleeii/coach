"""Run as a temporary helper by ``smoke.py``; it is never part of the package.

``smoke.py`` puts it under a temporary root that ``trust.toml`` names. It imports the modules
named in its first argument and reports the failures, its environment, and which of the
planted modules named in its second argument could be imported.
"""

import importlib
import json
import os
import sys


def failed_imports(names: list[str]) -> list[str]:
    failed = []
    for name in names:
        try:
            importlib.import_module(name)
        except Exception:  # noqa: BLE001 - reported, then compared with a normal Python
            failed.append(name)
    return failed


if __name__ == "__main__":
    names, planted = (json.loads(argument) for argument in sys.argv[1:3])
    report = {
        "failed": failed_imports(names),
        "imported": sorted(set(planted) - set(failed_imports(planted))),
        "environment": dict(os.environ),
    }
    print(json.dumps(report))

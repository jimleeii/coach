"""Program entry: the executable, the source run and the source-run worker.

From a source checkout, run ``python -I <checkout>/src/orchestrator/__main__.py``. Do not
use ``python -m orchestrator`` in an untrusted folder: ``-m`` imports from the current
folder and honours ``PYTHONPATH``, so a workspace could run its own code instead.
"""

import os
import sys

if __package__:
    from orchestrator.foundation import import_guard, locator

    if locator.is_compiled():
        import_guard.install(locator.package_root())  # before anything imports lazily
    from orchestrator.entry.gateway import main
else:
    # Run as a file, which is how a source checkout starts its worker without site-packages.
    # The path entry is removed again so that helpers cannot import from it.
    _source = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, _source)
    from orchestrator.entry.gateway import main

    sys.path.remove(_source)

if __name__ == "__main__":
    raise SystemExit(main())

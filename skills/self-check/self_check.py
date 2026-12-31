"""Smoke helper: proves that a helper runs and that bundled data can be read."""

import json
from pathlib import Path

data = json.loads(Path(__file__).with_name("self_check.json").read_text(encoding="utf-8"))
print(json.dumps({"ok": True, "data": data}))

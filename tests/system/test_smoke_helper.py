"""The shipped smoke helper runs from the real package root, from a workspace."""

import json

from harness import document


def test_shipped_helper_reads_its_bundled_data(product):
    product.config.write_text(json.dumps({"data_dir": str(product.data)}), encoding="utf-8")
    completed = product.request("self-check", "self_check.py")
    output = document(completed)["outputs"][0]["standardOutput"]
    assert completed.returncode == 0
    assert json.loads(output) == {"ok": True, "data": {"bundled": "orchestrator-self-check"}}

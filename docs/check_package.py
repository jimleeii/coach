"""Check that this starter package was copied complete and is internally consistent.

Usage (from any directory):  python check_package.py
Standard library only. Exit code 0 = package OK, 1 = a check failed.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = ["README.md", "PRD-SRS.md", "SAD-SDD.md", "CHANGELOG.md"]
HEADINGS = {
    "PRD-SRS.md": ["## 5. Functional Requirements", "## 8. Release Phasing", "## Appendix A. Analysis register", "## Appendix B. Client capability register", "## Appendix C. Reconciliation with docs/rules"],
    "SAD-SDD.md": ["## 0. Getting started", "## 9. Deployment", "## 13. Traceability Matrix"],
}
REQ = re.compile(r"^\|\s*((?:FR|NFR)-[A-Z]{3}-\d{2})\s*\|", re.M)

failures = []


def check(ok, message):
    print(("PASS " if ok else "FAIL ") + message)
    if not ok:
        failures.append(message)


text = {}
for name in FILES:
    path = HERE / name
    check(path.is_file(), f"{name} present")
    if path.is_file():
        text[name] = path.read_text(encoding="utf-8")

for name, heads in HEADINGS.items():
    for head in heads:
        check(any(line.startswith(head) for line in text.get(name, "").splitlines()), f"{name} has '{head}'")

prd, sad = text.get("PRD-SRS.md", ""), text.get("SAD-SDD.md", "")
defined = set(REQ.findall(prd))
check(len(defined) == 134, f"PRD defines 134 requirements (found {len(defined)})")
missing = sorted(r for r in defined if r not in sad)
check(not missing, "every PRD requirement is traced in SAD-SDD" + (f" (missing: {missing})" if missing else ""))
for name in ("PRD-SRS.md", "SAD-SDD.md"):
    check("Draft v2.0" in text.get(name, ""), f"{name} is Draft v2.0")

links = [(n, m) for n, t in text.items() for m in re.findall(r"\]\(([^)#]+)\)", t)
         if not m.startswith(("http://", "https://")) and not (HERE / m).exists()]
check(not links, "no relative links point outside the package" + (f" ({links})" if links else ""))

print("\nPackage OK." if not failures else f"\n{len(failures)} check(s) failed.")
sys.exit(1 if failures else 0)

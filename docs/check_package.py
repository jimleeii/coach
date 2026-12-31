"""Check that this starter package was copied complete and is internally consistent.

Usage (from any directory):  python check_package.py
Standard library only. Exit code 0 = package OK, 1 = a check failed.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = ["Comment.Policy.CSharp", "Comment.Policy.Python", "Core.Identity", "Logging.Policy", "Markdown.Policy",
         "Model.Policy", "Placeholder.Validation", "Policy.Precedence", "Quality.Policy", "Routing.Policy",
         "Runtime.Budget", "Trust.Boundary", "Workflow.Policy", "Workspace.Policy"]
FILES = ["README.md", "PRD-SRS.md", "SAD-SDD.md", "CHANGELOG.md", "INSTALL.md", "Knowledge-Search-Design.md"]
FILES += [f"rules/{name}.md" for name in RULES]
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
        front = re.match(r"---\n(.*?)\n---\n", text[name], re.S)
        missing_fields = [f for f in ("title", "description", "owner", "status", "version")
                          if not (front and re.search(rf'^{f}: "[^"\n]+"$', front[1], re.M))]
        check(not missing_fields, f"{name} front matter" + (f" (missing: {missing_fields})" if missing_fields else ""))

for name, heads in HEADINGS.items():
    for head in heads:
        check(any(line.startswith(head) for line in text.get(name, "").splitlines()), f"{name} has '{head}'")

prd, sad = text.get("PRD-SRS.md", ""), text.get("SAD-SDD.md", "")
defined = set(REQ.findall(prd))
check(len(defined) == 146, f"PRD defines 146 requirements (found {len(defined)})")
missing = sorted(r for r in defined if r not in sad)
check(not missing, "every PRD requirement is traced in SAD-SDD" + (f" (missing: {missing})" if missing else ""))
for name in ("PRD-SRS.md", "SAD-SDD.md"):
    check("Approved v2.0" in text.get(name, ""), f"{name} is Approved v2.0")

# Links resolve from the file that holds them; code blocks and code spans are examples, not links.
CODE = re.compile(r"^[ \t]*(```|~~~).*?^[ \t]*\1|`[^`\n]*`", re.M | re.S)
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")


def broken(source, target):
    path = (source.parent / target).resolve()
    return not (path.is_relative_to(HERE) and path.exists())


links = [(p.relative_to(HERE).as_posix(), m) for p in sorted(HERE.rglob("*.md"))
         for m in LINK.findall(CODE.sub("", p.read_text(encoding="utf-8")))
         if not m.startswith(("http://", "https://", "mailto:")) and broken(p, m)]
check(not links, "no relative links are broken or leave the package" + (f" ({links})" if links else ""))

print("\nPackage OK." if not failures else f"\n{len(failures)} check(s) failed.")
sys.exit(1 if failures else 0)

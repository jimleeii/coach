---
title: "Python comment policy"
description: "Commenting and docstring conventions for Python code that is produced or reviewed."
owner: "jimleeii"
status: "draft"
version: "2.0"
---

This file defines the mandatory commenting and docstring conventions for all Python code produced or reviewed in this workspace. Apply these rules whenever the Senior Developer writes code or the Code Reviewer audits it.

## Scope

- Language: Python (all `.py` and `.pyi` files except generated code, such as `*_pb2.py`)
- Baseline: Python 3.12 or later, checked 2026-12-29
- Enforced by: Senior Developer (during implementation) and Code Reviewer (during review)
- Orchestrator enforcement: include a "Commenting and Region compliance" line in the Code Reviewer contract findings and in the Senior Developer implementation summary
- Existing code: apply these rules to the code a change adds or modifies. Do not rewrite comments elsewhere in the file as part of an unrelated change.
- A project's established docstring style (such as NumPy) takes precedence over the Google style below.

A name is "public" when neither it nor any module or class that contains it starts with `_`. Dunder names such as `__init__` do not count as starting with `_`.

---

## Principles

- Docstrings tell callers what something does and how to use it. `#` comments tell maintainers why the code is the way it is.
- Do not write a comment that restates the code or the name. Improve the name or the code instead.
- Write a `#` comment when the code cannot show one of these: the reason for a decision, a constraint or invariant, a workaround and its cause, a unit or magic value, or how a complex algorithm or regular expression works.

## Required docstrings

| Code element | Required docstring |
| --- | --- |
| Module and package (`__init__.py`) | Yes |
| Public class, function, method and property | Yes, with the sections in [Docstring format](#docstring-format) |
| Public `__init__` that takes parameters | Yes, with `Args:` |
| Method marked `@override` | Only when behavior differs from the base method |
| Internal: module-level `_name` classes and functions, and public names inside a `_name` module or class | Summary line; sections are optional |
| `_name` methods and nested functions | None by default; add one when the behavior is not obvious |
| Other dunder methods | None by default |
| Test modules, classes and functions | None by default; the test name states the scenario |

Mark every method that overrides a base method with `typing.override`.

## Docstring format

- Use `"""` and Google style. Start with a one-line summary that ends with a period, then leave a blank line before any further text.
- Write function summaries in the imperative ("Return the sequence names."). Describe classes and properties with a noun phrase ("Allocator for ID sequences.").
- Put types in annotations and do not repeat them in the docstring. Give a type in the docstring only where there is no annotation.

| Section | Rule |
| --- | --- |
| `Args:` | Required when there are parameters other than `self` or `cls`. List every one. |
| `Returns:`, `Yields:` | Required unless the result is `None` or the summary already describes it |
| `Raises:` | Required for each exception that is part of the contract. Leave out errors caused by misusing the API. |
| `Attributes:` | Required on a class with public attributes, including dataclass fields |

```python
def get_oracle_sequences(schema: str | None = None) -> list[str]:
    """Return the active sequences registered in the Oracle database.

    Args:
        schema: The schema to search, or None for all schemas.

    Returns:
        The sequence names, or an empty list when none match.

    Raises:
        ConnectionError: The database cannot be reached.
    """
```

## Comments

### Style

- Start a comment with `#` and one space. Write complete sentences.
- Put the comment on its own line above the code. Use inline comments sparingly, after two spaces.
- A `# noqa` or `# type: ignore` must name the specific code, and must not be added to pass review.

### Accuracy and upkeep

- When code changes, update or delete every comment and docstring it makes wrong in the same change.
- Describe the current code only. Do not mention earlier versions, the change being made, the prompt, or the agent.
- Do not guess. If the reason for existing code is unknown, do not invent one.
- Do not remove an existing comment that is still accurate and useful.
- Do not leave commented-out code; delete it.
- A `TODO` must say what remains to be done. Citing a work item is optional:
  `# TODO: #1234 Remove the fallback after the migration.` Do not use `HACK` or `UNDONE`.

## Regions

Regions are optional in Python, and their absence is never a finding.

- Do not add regions unless the surrounding project already uses them.
- Where used, write `# region Label` and `# endregion Label` with identical labels.
- Do not put regions inside function bodies or use them to hide commented-out code.

## Tool checks

Add this to `pyproject.toml` where the project uses Ruff:

```toml
[tool.ruff.lint]
extend-select = ["D", "D401", "ERA001", "FIX004", "TD005"]
ignore = ["D105", "D107"]

[tool.ruff.lint.pydocstyle]
convention = "google"

[tool.ruff.lint.per-file-ignores]
"**/tests/**" = ["D"]
"**/test_*.py" = ["D"]
"**/conftest.py" = ["D"]
```

A clean lint run is not proof of compliance. Check these by hand:

- Internal code has a summary line. Ruff requires docstrings on public names only.
- `__init__` methods with parameters have a docstring.
- `Returns:`, `Yields:` and `Raises:` are present where required. Ruff's checks for them are preview rules.
- No `UNDONE` comments.

## Quick compliance checklist

- [ ] Every module and public class, function, method and property has a docstring
- [ ] Every internal class and function has a summary line
- [ ] Docstrings have the sections that [Docstring format](#docstring-format) requires, without repeating annotated types
- [ ] Overrides use `@override`, with a docstring only for behavior that differs
- [ ] Comments explain why, match the code and carry no change history
- [ ] No commented-out code, `HACK` or `UNDONE`, and every `TODO` says what remains
- [ ] Any regions have identical labels and sit outside function bodies

## Sources

- [PEP 8](https://peps.python.org/pep-0008/) (comments, public and non-public names)
- [PEP 257](https://peps.python.org/pep-0257/) (docstring form)
- [Google Python Style Guide](https://google.github.io/styleguide/pyguide.html) (sections, overrides, tests)
- [Ruff rules](https://docs.astral.sh/ruff/rules/) and
  [settings](https://docs.astral.sh/ruff/settings/)

Choosing Google style, requiring summaries on internal code (PEP 8 asks only for a comment), the `TODO` rule and optional regions are workspace decisions rather than language standards.

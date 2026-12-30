---
title: "Placeholder validation policy"
description: "Detection and handling of unresolved template tokens."
---

Define the policy for detecting and handling unresolved template tokens (placeholders) in append-capable logging and prompt-rendering commands.

## Scope

This policy applies to:

- `scripts/log_prompt.py` and append-capable prompt commands (`/full-log`, `/info`, `/error`, `/warning`, `/debug`, `/trace`, etc.)
- Any user-supplied text that is appended to wiki logs
- Prompt template rendering for structured evidence sections

## Token patterns

### Valid tokens (must be resolved)

Templates use the following token formats, which **must** be resolved before appending:

1. **Environment variables**: `${ENV_NAME}` or `$ENV_NAME` (shell-style)
2. **Variable references**: `{{VAR_NAME}}` or `{VAR_NAME}` (template-style)
3. **Placeholders**: `[PLACEHOLDER]`, `<PLACEHOLDER>`, `{{TODO}}`, `[FIXME]`
4. **Cycle metadata**: `{{CYCLE_ID}}`, `{{TIMESTAMP}}`, `{{TIMESTAMP_ISO}}`

### Examples of unresolved tokens

```text
"submitted_request": "{{CYCLE_ID}}",  # Unresolved template var
"timestamp": "${TIMESTAMP}",           # Unresolved env var
"context": "[FILL_ME_IN]",             # Unresolved placeholder
"action": "{{TODO: implement this}}",  # Unresolved todo
"metadata": "{UNKNOWN_VAR}",           # Unresolved variable
```

## Policy decision: universal validation (strict)

**Adopted Strategy**: Universal unresolved-token checks for all append-capable commands.

When user-supplied content is about to be appended to wiki logs via `log_prompt.py`:

1. **Scan** for token patterns matching `${...}`, `{{...}}`, `{...}`, `[...]` with common placeholder names
2. **Reject** if unresolved tokens are found
3. **Return** error with list of unresolved tokens and context
4. **Allow** explicit override via `--allow-placeholders` flag (logs warning)

## Validation logic

### Placeholder detection patterns

Names are upper case, so lower-case text such as `{id}`, `<br>` or a Markdown link is not a token. `$`, `{}` and `{{}}` tokens match any upper-case name. `[]` and `<>` tokens match only common placeholder names, so log tags such as `[INFO]` pass.

### Implementation pattern

```python
import os
import re
import sys
from typing import Dict, List, Tuple

NAME = r"[A-Z_][A-Z_0-9]*"
COMMON = r"(?:PLACEHOLDER|TODO|FIXME|FILL_ME_IN)"

UNRESOLVED_PATTERN = re.compile(
    rf"\$\{{{NAME}\}}"                  # ${VAR}
    rf"|\${NAME}\b"                      # $VAR
    rf"|\{{\{{{NAME}(?::[^{{}}]*)?\}}\}}"  # {{VAR}}, {{TODO: text}}
    rf"|\{{{NAME}\}}"                    # {VAR}
    rf"|\[{COMMON}(?::[^\]]*)?\]"        # [FIXME], [TODO: text]
    rf"|<{COMMON}>"                      # <PLACEHOLDER>
)


def placeholder_mode(allow_placeholders: bool = False) -> str:
    """The environment variable overrides the flag; the default is strict."""
    mode = os.environ.get("ORCHESTRATOR_PLACEHOLDER_MODE", "").strip().lower()
    if mode in ("strict", "warn", "permissive"):
        return mode
    return "warn" if allow_placeholders else "strict"


def check_unresolved_tokens(content: str, allow_placeholders: bool = False) -> Tuple[bool, List[str]]:
    """Check for unresolved template tokens.

    Args:
        content: User-supplied text to check
        allow_placeholders: Warn instead of rejecting, unless the environment variable sets a mode

    Returns:
        (is_valid, list_of_unresolved_tokens_found)
    """
    found = UNRESOLVED_PATTERN.findall(content)
    if not found:
        return True, []

    mode = placeholder_mode(allow_placeholders)
    if mode == "warn":
        print(f"WARNING: Unresolved tokens in content: {found}", file=sys.stderr)
    return mode != "strict", found
```

## Integration points

### `scripts/log_prompt.py` (Append commands)

Before rendering and appending, validate all fields:

```python
def _validate_fields(fields: Dict[str, str], allow_placeholders: bool = False) -> Tuple[bool, List[str]]:
    """Validate all fields for unresolved tokens."""
    all_valid, all_unresolved = True, []
    for key, value in fields.items():
        is_valid, tokens = check_unresolved_tokens(value, allow_placeholders)
        if not is_valid:
            all_valid = False
            print(f"ERROR: Field '{key}' contains unresolved tokens: {tokens}", file=sys.stderr)
        all_unresolved.extend(tokens)
    return all_valid, all_unresolved
```

### `hooks/log_hooks.py` (Cycle logging)

During `log_cycle()`, validate structured metadata:

```python
def log_cycle(..., allow_placeholders: bool = False):
    # Validate metadata fields
    is_valid, unresolved = _validate_fields(
        metadata or {},
        allow_placeholders=allow_placeholders
    )
    if not is_valid:
        return {
            "action": "rejected-unresolved-tokens",
            "unresolved_tokens": unresolved,
            "reason": "Metadata contains unresolved template tokens"
        }
    # ... proceed with logging ...
```

#### Runtime parity behavior (implemented)

`log_cycle()` now enforces unresolved-token validation on the **metadata path** before dispatching to `scripts/log_prompt.py`.

- Mode resolution follows the same precedence pattern as append commands:
    1. `ORCHESTRATOR_PLACEHOLDER_MODE` when set to `strict`, `warn`, or `permissive`
    2. otherwise `allow_placeholders=True` maps to `warn`
    3. default is `strict`
- In `strict` mode, unresolved tokens in metadata cause an early structured rejection with `action: rejected-unresolved-tokens`, `reason: Metadata contains unresolved template tokens`, and included `placeholder_mode` + `unresolved_tokens` fields.
- In `warn` mode, unresolved metadata tokens are logged as warnings and persistence continues.
- In `permissive` mode, unresolved metadata tokens are allowed without a warning.
- When `allow_placeholders=True`, `log_cycle()` also forwards `--allow-placeholders` to `scripts/log_prompt.py` so hook-layer and append-layer behavior stay aligned.

### Template rendering

When rendering structured evidence or cycle metadata, auto-populate known tokens:

```python
def render_template(template_str: str, context: Dict[str, Any]) -> str:
    """Render template with context, then check for remaining unresolved tokens."""
    # Render all known tokens
    # A token with no value stays in place, so the check below rejects it
    rendered = re.sub(
        r"\{\{(CYCLE_ID|TIMESTAMP|TIMESTAMP_ISO)\}\}",
        lambda m: str(context.get(m.group(1).lower()) or m.group(0)),
        template_str,
    )
    
    # Check for unresolved tokens after rendering
    is_valid, unresolved = check_unresolved_tokens(rendered)
    if not is_valid:
        raise ValueError(f"Template rendering left unresolved tokens: {unresolved}")
    
    return rendered
```

## Override mechanism

For legitimate cases where placeholders are intentional or will be resolved later:

```bash
# Override validation (logs warning)
python scripts/log_prompt.py /full-log --allow-placeholders "message with {{PLACEHOLDER}}"
```

When `--allow-placeholders` is used:

1. Validation still runs and identifies tokens
2. Tokens are logged to `stderr` as a warning
3. Content is appended despite tokens
4. Warning is also recorded in log metadata for audit trail

## Configuration

### Environment variables

- `ORCHESTRATOR_PLACEHOLDER_MODE`:
  - `"strict"` (default): Reject unresolved tokens
  - `"warn"`: Log warnings but append anyway
  - `"permissive"`: Silently append (not recommended)

### Default command-line behavior

- `log_prompt.py` uses `strict` mode by default
- `--allow-placeholders` flag switches to `warn` mode
- `ORCHESTRATOR_PLACEHOLDER_MODE` env var overrides both

## Testing

Tests MUST validate:

1. ✓ Valid content without tokens is accepted
2. ✓ Unresolved `{{CYCLE_ID}}` tokens are rejected (strict)
3. ✓ Unresolved `${TIMESTAMP}` tokens are rejected (strict)
4. ✓ Unresolved `[PLACEHOLDER]` tokens are rejected (strict)
5. ✓ Unresolved `{{TODO}}` tokens are rejected (strict)
6. ✓ Multiple unresolved tokens are reported together
7. ✓ `--allow-placeholders` flag warns but accepts (warn mode)
8. ✓ Resolved tokens (`"cycle-123"` instead of `{{CYCLE_ID}}`) are accepted
9. ✓ Partial token matches (e.g., lower-case `{{not_a_token}}`) are accepted (no false positives)
10. ✓ Environment variable override works (`ORCHESTRATOR_PLACEHOLDER_MODE=permissive`)

See `hooks/test_placeholder_validation.py` for comprehensive test coverage.

## Examples

### Valid content

```text
{
  "cycle_id": "CYC-20260613-150000-ABCD",
  "timestamp": "2026-06-13T15:00:00Z",
  "observation": "Logging system behavior",
  "action_taken": "Validated log schema"
}
```

### Invalid content (rejected in strict mode)

```text
{
  "cycle_id": "{{CYCLE_ID}}",  # ERROR: Unresolved token
  "timestamp": "${TIMESTAMP}",  # ERROR: Unresolved token
  "note": "[TODO: update this later]"  # ERROR: Unresolved token
}
```

## Backwards compatibility

- Existing logs that were appended before this policy was implemented are not retroactively validated
- New appends going forward will be validated
- Legacy scripts using `log_prompt.py` without templates will see no change
- Scripts using templates must either:
  - Pre-render tokens before calling `log_prompt.py`, OR
  - Use `--allow-placeholders` flag and update calling code

## Related policies

- `Trust.Boundary.md` — Script execution trust boundaries
- `Logging.Policy.md` — Logging level semantics
- `OPERATIONAL_TRUTH.md` — Operational workflows and prompt commands

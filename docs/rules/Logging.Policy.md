## Logging Policy

Purpose: Reduce logging overhead for small tasks while retaining auditability for complex workflows.

Levels:

- `minimal`: used for direct/simple responses — one curated checkpoint, no skill-usage records or transcripts
- `compact`: single-agent cycles — short behavior entry with the behaviour signals, plus a `Skill-Usage-Log.md` entry derived from prompt/output parsing
- `full`: multi-agent cycles, concurrent cycles, failures, or policy changes — full behavior, skill-usage, and context logs plus transcript artifacts with parsed skills

Dispatch path to level mapping:

| Dispatch Path | Default Level | Notes |
|---|---|---|
| `direct` | `minimal` | Direct responses, triage, or policy explanation only; one checkpoint |
| `single-agent` | `compact` | Single subagent execution, plus the code review gate for implementations; records behavior + skill usage |
| `multi-agent` | `full` | Sequential multi-subagent execution; always full logs |
| `concurrent` | `full` | Parallel subagent execution; always full logs for aggregation visibility |

Rules:

- Write exactly one curated checkpoint per cycle, at every level.
- All dispatch paths respect event flags (`failure_detected`, `persistent_mode_change`, `tier_override`) which upgrade to `full`.
- `force_persist_all` is a strict override: when `true`, **all** cycles return `full` regardless of dispatch path or event flags.
- On any persistent mode change or tier override, always use `full` for the cycle that caused the change.
- Keep behavior log entries compact; prefer checklist-style bullets and links to artifacts.
- Behaviour signals are required in every compact and full behavior entry: the fields from `Prompt Traits` to `Corrects`. Describe the prompt, never quote it. Write `unknown` for a value the client does not expose; do not estimate it.
- When a request corrects or redoes an earlier result, set `Corrects` in the new entry. Do not edit the earlier entry.
- Skill usage is recorded by parsing Copilot Chat input/output and explicit runtime invocation hints. The external `%USERPROFILE%\.copilot\skills` folder is read-only metadata, not the source of truth for runtime logging.
- Persisted logging: compact and full cycles write `Behavior-Log.md` plus `Skill-Usage-Log.md` entries to `.wiki/orchestrator/`; full cycles additionally write transcripts, attachments, screenshots, and policy-change records.

Configuration:

- `force_persist_all` (boolean, strict override): When `true`, override the logging level decision and treat every orchestration cycle as `full`, persisting artifacts to `.wiki/orchestrator/`. This is a strict override: it takes precedence over all dispatch paths and event flags. Default: `false`.

Log commands (each appends a timestamped entry to files in `.wiki/orchestrator/`, creating them if missing):

- `/full-log` — Appends the entry to: `Behavior-Log.md`, `Behavior-Patterns.md`, `Learning-Backlog.md`, `Project-Context-Log.md`, `Runbook.md`, `Skill-Usage-Log.md`.
- `/info` — Appends to: `Skill-Usage-Log.md`, `Behavior-Log.md`.
- `/error` — Appends to: `Behavior-Log.md`, `Project-Context-Log.md`.
- `/warning` or `/warn` — Appends to: `Behavior-Log.md`, `Behavior-Patterns.md`.
- `/debug` — Appends to: `Runbook.md`, `Learning-Backlog.md`.
- `/trace` — Appends to: `Learning-Backlog.md`.
- Short commands: `/behavior`, `/patterns-log`, `/learning-backlog`, `/project-context`, `/runbook`, `/skill-usage` map to their corresponding single files.

Entry format: a header such as `### 2026-05-08T14:03:00+07:00 — /full-log — <author>`, then an optional `Tags:` line and the message body.

Default runtime configuration (`.wiki/orchestrator/config.json`):

```json
{
  "auto_synthesize_on_persist": true,
  "synthesis_logging": true,
  "synthesis_capture_output": true,
  "synthesis_capture_retention_days": 7
}
```

Change process: Logging level changes are small, reversible edits to this file and should be noted in `.wiki/orchestrator/Runbook.md`. Skill-usage records should be parsed from Copilot Chat input/output plus explicit runtime invocation hints, then written alongside the cycle logs under `.wiki/orchestrator/`.

```yaml
pseudocode_choose_logging_level: |
	# Pseudocode: Determine logging verbosity for an orchestration cycle
	# STRICT OVERRIDE: force_persist_all always returns 'full'
	
	function choose_logging_level(dispatch_path, event_flags, config):
		# Strict override: force_persist_all takes precedence over all other rules
		if config.get('force_persist_all'):
			return 'full'
		
		# Event flags escalate to full regardless of dispatch path
		# event_flags may include: persistent_mode_change, tier_override, failure_detected
		if event_flags.persistent_mode_change or event_flags.tier_override:
			return 'full'
		if event_flags.failure_detected:
			return 'full'
		
		# Dispatch path determines level when no overrides
		if dispatch_path in ('multi-agent', 'concurrent'):
			return 'full'
		if dispatch_path == 'single-agent':
			return 'compact'
		
		# Default for direct or unknown paths
		return 'minimal'

	# Usage: call choose_logging_level before starting cycle and ensure behavior, skill-usage, and transcript artifacts are persisted per level.
	# Contract: force_persist_all is a strict override and MUST be honored in both hooks.log_hooks and src.orchestrator_runtime.
```

## Entry Formats

Append entries at the end of the target file in `.wiki/orchestrator/`, preserving existing content. Keep them compact and factual.

### Entry format: `Behavior-Log.md`

```markdown
### OBS-YYYYMMDD-XXX

- Timestamp (UTC):
- Request Type:
- Subagent:
- Model Selection: selected_model=<id> | task_type=<type> | criticality=<P0|P1|P2|P3|none>
- Routing Mode: persistent=<adaptive-score-based|strict-deterministic> | effective=<adaptive-score-based|strict-deterministic> | source=<default|user-override|fallback-on-failure>
- Fallback/Override: fallback_used=<yes|no> | fallback_reason=<if any> | override_phrase=<if any>
- Health Scope: health_workspace_id=<id> | health_session_id=<id> | health_agent_id=<id> | health_task_family=<type> | health_model_id=<id>
- Health Decision: health_state=<closed|half-open|open> | health_action=<allow|probe|suppress> | health_failure_kind=<if any> | health_reason=<if any>
- Health Candidates: health_selected_candidates=<comma-separated> | health_suppressed_candidates=<comma-separated> | health_probe_candidate=<if any>
- Skills Used:
- Prompt Normalization: performed | skipped | not applicable
- Contract Score:
- Outcome: pass | revise | block
- Prompt Traits: <clear|ambiguous|missing-context> | style=<terse|detailed|step-by-step|exploratory> | missing=<if any>
- Clarifying Questions: <count>
- Latency (s): <number|unknown>
- Cost: <tokens or amount|unknown>
- Retries: <count>
- Corrects: <OBS id|none> | reason=<misread-intent|wrong-result|incomplete|none>
- Failure Mode (if any):
- Root Cause Hypothesis:
- Follow-up Action:
- Related: [Behavior-Patterns](Behavior-Patterns.md#PAT-YYYYMMDD-XXX), [Learning-Backlog](Learning-Backlog.md#LRN-YYYYMMDD-XXX)
- Compaction Batch: CB-YYYYMMDD-XX
```

### Entry format: `Behavior-Patterns.md`

```markdown
### PAT-YYYYMMDD-XXX

- Signal:
- Frequency:
- Impact:
- Affected Subagent(s):
- Likely Cause:
- Proposed Policy Change:
- Status: candidate | applied | rolled_back
- Compaction Batch: CB-YYYYMMDD-XX
- Evidence: [Behavior-Log](Behavior-Log.md#OBS-YYYYMMDD-XXX)
```

### Entry format: `Learning-Backlog.md`

```markdown
### LRN-YYYYMMDD-XXX

- Priority: low | medium | high | critical
- Problem:
- Proposed Change:
- Scope: routing | skills | contract | acceptance-gate | output-format
- Safety Check:
- Owner: Orchestrator
- Status: pending | in_progress | done | rolled_back
- Linked Pattern: [Behavior-Patterns](Behavior-Patterns.md#PAT-YYYYMMDD-XXX)
```

### Entry format: `Project-Context-Log.md`

```markdown
### CTX-YYYYMMDD-XXX

- Timestamp (UTC):
- Project/Request:
- Stage: kickoff | in_progress | checkpoint | completed | blocked
- Summary:
  - Completed:
  - In Progress:
  - Blockers/Risks:
  - Next Action:
- Routing/Policy Changes: mode_change=<yes|no> | override=<yes|no> | fallback=<yes|no>
- Related: [Behavior-Log](Behavior-Log.md#OBS-YYYYMMDD-XXX), [Learning-Backlog](Learning-Backlog.md#LRN-YYYYMMDD-XXX), [Runbook](Runbook.md#CHG-YYYYMMDD-XXX)
```

### Entry format: `Runbook.md`

```markdown
### CHG-YYYYMMDD-XXX

- Date:
- Trigger Pattern:
- Change Applied:
- Expected Effect:
- Validation Window:
- Observed Result:
- Decision: keep | revise | rollback
- Related Entries: [Behavior-Patterns](Behavior-Patterns.md#PAT-YYYYMMDD-XXX), [Learning-Backlog](Learning-Backlog.md#LRN-YYYYMMDD-XXX)
```

### Entry format: `Skill-Usage-Log.md`

```markdown
### SKL-YYYYMMDDHHMMSS

- Timestamp (UTC):
- Request Type: chat-conversion
- Routing Path: direct | single-agent | multi-agent | concurrent
- Subagent(s):
- Skills Used (ordered):
- Invocation Reason:
- Outcome Impact: positive | neutral | negative
- Reuse Note:
```

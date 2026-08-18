# Compact task buffer protocol

Use the buffer only for delegated or multi-round work. It is a handoff index, not a transcript or knowledge base.

## Create

Prepare a small JSON packet based on `../templates/task-packet.json`, then run:

Resolve `SOL_DEV_TEAM_ROOT` to the installed `sol-dev-team` plugin directory from the selected skill location. Do not assume the user's project contains this script.

```bash
python3 "$SOL_DEV_TEAM_ROOT/scripts/team_buffer.py" init \
  --project /absolute/project/path \
  --domain general|game|godot|interface|web \
  --packet /temporary/task-packet.json
```

Keep the returned task ID. The helper stores the state under the current user's Codex state directory rather than inside the project.

## Role handoffs

Use `show --view handoff` for the coder or debugger and `show --view review` for the reviewer. The review view contains objective change evidence and open finding IDs, but not the coder's conclusion. Give the role the task ID and compact output or permission to read it directly. Do not add the full parent conversation.

Record native agent IDs:

```bash
python3 "$SOL_DEV_TEAM_ROOT/scripts/team_buffer.py" record-agent --task-id TASK --role coder --agent-id AGENT_ID
```

Continue the recorded coder thread for correction rounds. Spawn a fresh reviewer only after the implementation and focused checks are ready.

Before a behavioral read-only debugger or reviewer starts, capture the current digest:

```bash
python3 "$SOL_DEV_TEAM_ROOT/scripts/team_buffer.py" snapshot --task-id TASK
```

For debugger updates, pass the returned digest with `update --expected-digest`. Record a completed review with the same pre-review digest:

```bash
python3 "$SOL_DEV_TEAM_ROOT/scripts/team_buffer.py" record-review \
  --task-id TASK \
  --input /temporary/review.json \
  --expected-digest DIGEST
```

Both commands reject the result if project content changed while the role was supposed to be read-only. In local Codex, use the packaged `sol_debugger` and `sol_reviewer` custom-agent profiles as the stronger sandbox boundary when they are installed.

## Updates

Write a small JSON file and update only one section:

```bash
python3 "$SOL_DEV_TEAM_ROOT/scripts/team_buffer.py" update \
  --task-id TASK \
  --section implementation \
  --input /temporary/implementation.json \
  --mode merge
```

Updatable sections are objective, acceptance, scope, profile, architecture, implementation, debug, validation, decisions, and events. Reviews use the dedicated `record-review` command so their digest cannot be omitted. The helper accepts a small allowlisted schema and rejects common credential keys and values, transcripts, raw logs, and hidden reasoning. Callers still must never submit secrets; automated detection cannot prove arbitrary text is secret-free.

Use `bump-round` for implementation, debug, and review attempts. After three failed correction rounds, revise the architecture rather than continuing to patch blindly.

## Complete

Close the state only after the main Sol architect has accepted evidence and review:

```bash
python3 "$SOL_DEV_TEAM_ROOT/scripts/team_buffer.py" complete \
  --task-id TASK \
  --verdict complete|complete-with-risks|blocked|cancelled \
  --summary "Concise final state"
```

`complete` and `complete-with-risks` require distinct coder and reviewer agent IDs, validation evidence, an acceptable review verdict, no open P0/P1 findings, and an unchanged reviewed digest. Plain `complete` additionally requires `PASS` with no open findings.

Do not claim that this buffer guarantees prompt-cache hits. Its purpose is to reduce repeated context transfer and keep noisy material out of the main thread.

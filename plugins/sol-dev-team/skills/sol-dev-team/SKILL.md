---
name: sol-dev-team
description: Run a native ChatGPT/Codex development team with Sol as architect, coder, on-demand debugger, and independent reviewer. Route Godot and game development, UI and interfaces, web applications, and general coding to the matching workflow. Use for nontrivial implementation, debugging, or review requests that benefit from role separation.
---

# Sol Dev Team

Keep the main Sol thread as architect, coordinator, user-facing owner, and final decision-maker. Use native subagents rather than external model APIs. Prefer `gpt-5.6-sol` for every delegated role when available. If the host cannot pin that model, use an available Sol-family model and disclose the fallback; never claim that an unrelated model fulfilled a Sol role.

## Route first

- Godot project or request: read `../godot-developer/SKILL.md`.
- Other game project: read `../gameplay-developer/SKILL.md`.
- UI, UX, HUD, menu, design system, or interface: read `../interface-developer/SKILL.md`.
- Frontend, backend, API, or full-stack web work: read `../web-developer/SKILL.md`.
- Unclear failure or failed verification: read `../sol-debugger/SKILL.md`.
- Completion review: read `../sol-full-review/SKILL.md`.

When a request crosses domains, keep one task and combine only the relevant domain rules. For example, a Godot HUD uses Godot ownership rules plus interface visual checks.

## Role contract

- **Architect — main Sol:** owns requirements, architecture, scope, decisions, agent routing, finding adjudication, and completion.
- **Coder — one persistent Sol subagent:** may edit only the assigned scope and must verify its work. Keep this agent alive for correction rounds.
- **Debugger — separate Sol subagent when needed:** reproduces and diagnoses before proposing a fix. Use `sol_debugger` only after the installed profile matches the packaged profile and declares `sandbox_mode = "read-only"`; confirmed corrections return to the coder.
- **Reviewer — fresh independent Sol subagent:** use `sol_reviewer` only after the installed profile matches the packaged profile and declares `sandbox_mode = "read-only"`; provide the specification and current diff, and require findings before completion.

Do not infer profile safety from its name alone. Check the effective project-scoped `.codex/agents/` profile before the personal `~/.codex/agents/` profile; a conflicting override is unavailable until the user resolves it. Do not let the coder review itself. Do not run two writable agents against the same worktree. Independent read-only exploration may run in parallel only when it materially reduces latency. ChatGPT Work and some Codex sessions cannot enforce a per-agent sandbox; in those cases the read-only rule is behavioral, so snapshot the project digest before the role starts and reject its result if the digest changes.

## Compact task buffer

For delegated work, create one compact task state with `../../scripts/team_buffer.py`. Store only facts needed by another role:

- objective and observable acceptance criteria;
- project profile and relevant interfaces;
- allowed read/write scope and forbidden changes;
- architecture decisions;
- concise implementation status;
- confirmed debug evidence;
- open review findings and validation evidence;
- native agent thread identifiers.

Never store secrets, complete chat transcripts, raw logs, hidden reasoning, or unrelated history. The helper stores state outside the repository under the user's Codex state directory.

If scripts or a local filesystem are unavailable, keep the same compact fields in the main thread and use native agent threads as the buffer.

Read `../../references/buffer-protocol.md` when creating or updating a buffered task. Read `../../references/role-contracts.md` immediately before spawning a coder, debugger, or reviewer.

## Delegation protocol

1. Inspect enough repository context to define the real boundary. Respect project instructions and existing user changes.
2. Create or refresh the task buffer. Give agents the task ID, buffer path or compact handoff, exact owned paths, and requested output contract—not the entire conversation.
3. Spawn one Sol coder for the first bounded implementation. Record its agent ID.
4. For corrections, send a follow-up to the same coder agent with only the confirmed delta and open finding IDs. Do not spawn a replacement merely to repeat context.
5. Spawn the debugger only when the cause is uncertain, reproduction is inconsistent, verification fails unexpectedly, or a previous fix failed. Snapshot the project first and verify the same digest when recording its evidence.
6. After implementation and focused checks, snapshot the project and spawn a new read-only Sol reviewer with objective change evidence but no coder conclusion. Record the review only when the post-review digest still matches.
7. The architect validates each finding. Return confirmed fixes to the existing coder, then re-review only the fix diff and remaining findings.
8. Stop after three failed correction rounds. Re-open the architecture instead of continuing blind edits.

## Completion gate

Finish only when the requested behavior is demonstrated by appropriate evidence, the current project digest matches the reviewed digest, all blocking review findings are resolved, and residual risks are reported. Plain completion requires a `PASS` review with no open findings; accepted non-blocking findings use `complete-with-risks`. A worker's completion claim is not evidence.

Do not commit, push, merge, publish, deploy, or perform destructive actions unless the user explicitly requests that action.

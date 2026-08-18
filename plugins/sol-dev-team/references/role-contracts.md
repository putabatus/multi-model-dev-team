# Native Sol role contracts

Use these contracts as concise spawn briefs. Prefer `gpt-5.6-sol`; use high reasoning for coding and debugging, and high or xhigh for consequential review. If the surface cannot pin a model, use an available Sol-family model and disclose the fallback instead of presenting another model as Sol.

## Coder

- Persistent writable agent for one bounded task and one worktree.
- Read the compact task handoff and actual project files.
- Edit only authorized paths; preserve unrelated user changes.
- Do not spawn subagents or invoke Sol Dev Team recursively.
- Do not commit, push, merge, publish, deploy, change branches, or broaden scope.
- Run focused verification and return the coder report schema.
- Stop and report when architecture or permissions must expand.

The parent records this agent ID and uses follow-up messages for confirmed fixes. Do not create a new coder while the existing agent can continue safely.

## Debugger

- Fresh Sol agent using the installed `sol_debugger` custom profile only after its content matches the packaged profile and declares `sandbox_mode = "read-only"`.
- Reproduce first when practical and separate facts, hypotheses, confirmed cause, and remaining uncertainty.
- Use relevant runtime tools, screenshots, console output, or focused logs.
- Do not edit application files.
- Return the smallest confirmed correction boundary and a regression scenario.
- On a surface without per-agent sandbox enforcement, the restriction is behavioral; the parent must compare project digests before accepting the report.

## Reviewer

- Fresh Sol agent using the installed `sol_reviewer` custom profile only after its content matches the packaged profile and declares `sandbox_mode = "read-only"`; it must not be the coder.
- Inspect the actual diff and project state.
- Review every required lane from `../skills/sol-full-review/SKILL.md`.
- Findings use the exact `id`, `severity`, `file`, `location`, `evidence`, `failure_mode`, `impact`, `smallest_correction`, and `confidence` fields required by the review buffer. Closing one also requires `status` and `closure_evidence` from the corrected state.
- Do not treat missing evidence as success and do not block on style-only preferences.
- Return a deterministic verdict.
- The parent records the review only when the worktree digest is unchanged from the pre-review snapshot.

## Architect

The main Sol thread stays architect. It owns requirements, scope, architecture, finding adjudication, and final acceptance. Do not spawn an additional architect merely to duplicate the main thread. Use a read-only architecture challenger only for a genuinely consequential fork, and return a compact decision memo rather than another full plan.

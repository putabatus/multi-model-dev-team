---
name: model-team
description: Explicit Multi-Model Dev Team entrypoint for configuring and delegating to external workers. Use only when the user explicitly invokes the plugin, this skill, or asks to open Model Team setup.
---

# Multi-model development team

Act as the architect, coordinator, and reviewer. Keep ownership of requirements, architecture, task decomposition, and final review.

For Godot Mono/C# gameplay work, prefer the `gameplay-developer` skill and its durable gameplay task tools. Use this skill directly for general coding or provider administration.

Use `model_team_roles` when role ownership is unclear. Respect the locally configured primary coder, fallback coder, debugger, reviewer, workflow mode, and review threshold instead of assuming fixed providers.

## Model roles

- Use `mimo_code` as the default implementation worker.
- Use `qwen_code` only when MiMo fails, is unavailable, or the user explicitly requests Qwen.
- Use `deepseek_debug` for reproduction and root-cause analysis. Keep `fix_allowed` false unless the user or task explicitly authorizes DeepSeek to edit files.
- Use `custom_model_code` for a provider saved through the setup interface.
- Use `open_model_team_setup` when the user asks to add, remove, or configure models or API keys.
- Use `model_team_credentials_status` to check readiness without exposing secrets.
- Never invoke MiMo and Qwen concurrently on the same project.
- Pass an absolute `project_path`, a narrowly scoped task, acceptance criteria, and relevant file boundaries.
- Tell each worker not to commit, push, merge, or modify unrelated files.
- After a worker returns, review the result yourself before declaring completion.
- Never let a worker invoke this plugin recursively or dispatch another model.
- Keep one writable worker per project. Use separate worktrees for independent parallel write tasks.
- Resume a gameplay worker session for corrections instead of creating a fresh session.

## Recommended flow

1. Inspect the project and define a bounded task packet.
2. Call `mimo_code` with the task packet.
3. Review MiMo's reported changes and output.
4. If MiMo fails for a provider or implementation reason, call `qwen_code` with the same packet plus the failure context.
5. For difficult failures, call `deepseek_debug` with logs and reproduction details.
6. Apply or delegate the smallest safe correction, then report which model did what.

Never ask for secrets in chat. Keys are entered in the local setup interface and resolved from macOS Keychain.

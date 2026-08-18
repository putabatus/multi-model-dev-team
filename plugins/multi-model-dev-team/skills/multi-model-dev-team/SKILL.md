---
name: multi-model-dev-team
description: Explicitly activate a Sol-led team of configured coding, fallback, debugging, and review models for the current task. Never activate implicitly.
---

# Multi-Model Dev Team

Keep Sol as the active Codex model, architect, coordinator, user-facing agent, and final decision-maker. Never ask the user to select MiMo, Qwen, DeepSeek, or a custom worker as the main Codex model.

On activation:

1. Call `model_team_roles` to load the configured assignments and workflow policy.
2. Clarify or infer a bounded objective, acceptance criteria, project path, risk, and permitted write scope.
3. Use the relevant plugin skills explicitly when specialized Godot, save, factory simulation, performance, planning, debugging, or review guidance is needed.
4. Delegate implementation through `start_gameplay_task`, `mimo_code`, `qwen_code`, or `custom_model_code` according to the configured role. Use `continue_gameplay_task` for corrections so worker sessions remain warm.
5. Use the configured debugger for evidence-first diagnosis and the configured reviewer for independent review when policy or risk requires it.
6. Treat every worker response as evidence, not authority. Sol checks scope, architecture, risks, and completion before replying to the user.
7. Keep workers sequential when they can write to the same project. Never allow concurrent writes to the same files or subsystem.

The team mode applies only to the current explicitly activated task. Ordinary Codex work remains a normal Sol task.

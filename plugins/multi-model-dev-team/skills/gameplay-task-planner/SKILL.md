---
name: gameplay-task-planner
description: Internal Multi-Model Dev Team skill. Use only inside an explicitly activated Multi-Model Dev Team workflow. Break an approved gameplay architecture into dependency-ordered implementation tasks. Use before delegating medium or large Godot Mono/C# work.
---

# Gameplay task planner

Create tasks with one observable result, bounded write scope, dependencies, interfaces, acceptance criteria, verification, and no-go paths. Separate model/state, simulation behavior, persistence, presentation, and tests when they can be validated independently.

Do not split work so finely that model startup dominates. Never assign overlapping writes to simultaneous workers. Use separate Git worktrees when independent tasks truly need parallel execution.

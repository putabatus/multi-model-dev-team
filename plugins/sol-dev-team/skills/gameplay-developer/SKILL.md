---
name: gameplay-developer
description: Build or revise gameplay systems with a Sol architect, persistent Sol coder, on-demand debugger, and independent runtime-focused review. Use for game mechanics, simulation, saves, performance, game UI, and playtesting across Godot or browser-game projects.
---

# Gameplay Developer

Use the shared role and buffer protocol from `../sol-dev-team/SKILL.md`. The main Sol thread owns the game specification and acceptance; the coder owns bounded implementation; the debugger joins only on evidence of an unclear failure; a fresh reviewer gates completion.

## Route game-specific guidance

- Godot project: also read `../godot-developer/SKILL.md`.
- New or changed mechanic: read `../gameplay-spec-architect/SKILL.md`.
- Unknown code ownership: read `../gameplay-codebase-map/SKILL.md`.
- Factory or logistics simulation: read `../factory-simulation-review/SKILL.md`.
- Save or serialized state: read `../save-compatibility-review/SKILL.md`.
- Hot loops or scale: read `../gameplay-performance-review/SKILL.md`.
- Gameplay bug: read `../gameplay-debugger/SKILL.md`.
- Final evidence: read `../gameplay-validation/SKILL.md`.
- HUD, menus, inventory, or player-facing screens: also read `../interface-developer/SKILL.md`.

## Architecture baseline

- Keep authoritative gameplay and saveable state outside transient presentation objects.
- Keep simulation time and rendering time explicit; authoritative behavior must not depend accidentally on display frame rate.
- Map physical input to game actions at one boundary.
- Separate gameplay rules, persistence, presentation, UI, and asset loading where the project permits it.
- Preserve stable identifiers and backwards compatibility when state persists.

## Task packet

Include player-visible goal, current and required behavior, rules and state transitions, affected systems, authorized paths, forbidden changes, save impact, performance impact, acceptance scenarios, and runtime verification method.

## Verification

Exercise the actual main verbs and relevant transitions. For visual or interactive work, inspect representative screenshots or the live editor/runtime rather than relying on compilation alone. Record anything that could not be run.

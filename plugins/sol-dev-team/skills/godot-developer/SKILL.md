---
name: godot-developer
description: Develop, debug, and review Godot projects with native Sol roles and optional Godot DevTool editor/runtime control. Use for GDScript or C# gameplay, scenes, resources, UI, input, saves, performance, and live runtime verification.
---

# Godot Developer

Use the shared roles and compact buffer from `../sol-dev-team/SKILL.md` and the game workflow from `../gameplay-developer/SKILL.md` when player behavior is involved.

## Project discovery

Confirm the real project root from `project.godot`, then record the Godot version, language mix, main scenes, AutoLoads, input actions, test/build commands, save boundary, and relevant addons. Read project instructions before edits. Do not infer scene ownership from filenames alone.

For C# or Mono work, also read `../godot-mono-guardrails/SKILL.md`.

## Godot DevTool integration

When `godot-devtool` MCP tools are available:

1. Call `get_godot_version` to confirm the configured editor/runtime.
2. Call `get_capabilities` before assuming tool names or schemas.
3. Request only the relevant workflow surface with schemas, for example `get_capabilities {"workflow":"runtime_test","includeSchemas":true}`. Use `project_setup`, `live_editor`, `scene_authoring`, or `runtime_test` as appropriate; never request every schema at once.
4. Use the editor bridge for selection, Inspector state, UndoRedo-safe edits, and scene saves.
5. Use the runtime bridge to launch the game, simulate focused input, inspect relevant node state, capture evidence, and stop the run cleanly.

Do not dump the complete capability catalog into the task buffer. Record only confirmed version, chosen workflow, important object paths, and verification evidence.

When Godot DevTool is unavailable, use the project's existing Godot binary, headless checks, tests, and manual verification instructions. Clearly report editor-only checks that were not run.

## Godot boundaries

- Prove the chain from player-visible behavior to scene/resource, node/component, script, mutating method, and runtime override before editing.
- Preserve Node ownership, lifecycle, signal connections, resource UIDs, exported values, and project conventions.
- Avoid broad `.tscn`, `.tres`, import, or generated-file rewrites.
- Keep authoritative gameplay state out of transient UI and presentation nodes.
- Keep Godot object access on the main thread unless the project has a proven safe boundary.
- Treat InputMap, AutoLoads, save schemas, stable IDs, and fixed-tick simulation as high-risk interfaces.

## Verification

Compilation is not sufficient. Exercise the affected scene and player interaction in a running build or editor whenever possible. For UI, inspect representative screenshots and input focus. For saves, test a prior-version or missing-field case when fixtures exist.

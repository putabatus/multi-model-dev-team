---
name: interface-developer
description: Design, implement, and independently review user interfaces with Sol roles. Use for web UI, application screens, design systems, game HUDs and menus, responsive layouts, accessibility, or screenshot-based visual QA.
---

# Interface Developer

Use the role and buffer protocol from `../sol-dev-team/SKILL.md`. Treat the visible result and interaction behavior as part of the specification, not as decoration after coding.

## Route by surface

- Web or application UI: combine with `../web-developer/SKILL.md` when application logic or APIs are involved.
- Game HUD, menus, inventory, settings, or overlays: combine with `../gameplay-developer/SKILL.md` and the engine-specific skill.
- Existing design system: preserve its tokens, components, typography, spacing, and interaction patterns.
- New visual direction: use available image-generation or design tools when the user wants concept exploration; keep implementation code-native.

## Architecture

- Separate authoritative domain state from presentation state.
- Define loading, empty, error, disabled, focus, hover, active, success, and destructive states where relevant.
- Keep keyboard, pointer, touch, and controller navigation explicit for the target surface.
- Prefer semantic controls and accessible labels. Preserve reduced-motion and contrast requirements.
- Keep game UI from obscuring the playfield or owning gameplay state.

## Implementation task packet

Include target viewport or devices, visible hierarchy, interaction states, content constraints, existing components or screenshots, allowed paths, acceptance criteria, and required visual evidence.

## Visual verification

Use a real browser, app runtime, or game/editor surface. Check representative desktop and narrow viewports, text wrapping, overflow, focus order, interaction feedback, and console/runtime errors. Capture and inspect screenshots; DOM or tree assertions alone do not prove visual correctness.

The independent reviewer must assess hierarchy, layout, readability, accessibility, state coverage, responsive behavior, and mismatch with any supplied reference in addition to code correctness.

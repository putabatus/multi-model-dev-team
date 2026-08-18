---
name: godot-mono-guardrails
description: Internal Multi-Model Dev Team skill. Use only inside an explicitly activated Multi-Model Dev Team workflow. Apply Godot Mono/C# lifecycle, threading, scene, resource, and event safety rules. Use whenever gameplay implementation touches Godot Nodes, Resources, scenes, signals, async work, or exported state.
---

# Godot Mono guardrails

Preserve Node ownership and lifecycle. Pair managed event subscriptions with deterministic unsubscription. Avoid Godot object access from background threads. Avoid frame-rate-dependent authoritative logic. Prefer project conventions for signals and events. Avoid unsafe `async void` outside event handlers.

Make minimal changes to `.tscn` and `.tres`, preserve resource UIDs, and avoid broad editor-generated rewrites. Keep UI and presentation from owning authoritative gameplay state. Report any required editor-only validation.

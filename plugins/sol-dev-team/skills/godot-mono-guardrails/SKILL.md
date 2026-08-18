---
name: godot-mono-guardrails
description: Internal Sol Dev Team guidance for Godot C# lifecycle, threading, scene, resource, and event safety. Use whenever implementation touches Nodes, Resources, scenes, signals, async work, or exported C# state.
---

# Godot Mono guardrails

Preserve Node ownership and lifecycle. Pair managed event subscriptions with deterministic unsubscription. Avoid Godot object access from background threads. Avoid frame-rate-dependent authoritative logic. Prefer project conventions for signals and events. Avoid unsafe `async void` outside event handlers.

Make minimal changes to `.tscn` and `.tres`, preserve resource UIDs, and avoid broad editor-generated rewrites. Keep UI and presentation from owning authoritative gameplay state. Report any required editor-only validation.

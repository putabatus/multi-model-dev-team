---
name: gameplay-performance-review
description: Internal Multi-Model Dev Team skill. Use only inside an explicitly activated Multi-Model Dev Team workflow. Review measured gameplay performance risks in Godot Mono/C#. Use for hot simulation loops, frame-time regressions, large factories, routing, allocations, or scaling work.
---

# Gameplay performance review

Require a baseline or reproducible load before accepting optimization claims. Inspect algorithmic complexity, per-frame allocations, LINQ in hot loops, scene-tree searches, temporary collections, signal volume, full-world scans, cache invalidation, and unsafe thread boundaries.

Prefer the smallest measurable change. Preserve correctness and deterministic simulation. Report the before/after method and any unmeasured assumptions.

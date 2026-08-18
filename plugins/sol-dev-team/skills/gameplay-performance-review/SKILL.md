---
name: gameplay-performance-review
description: Internal Sol Dev Team guidance for measured gameplay performance review. Use for hot simulation loops, frame-time regressions, large worlds or factories, routing, allocations, or scaling work.
---

# Gameplay performance review

Require a baseline or reproducible load before accepting optimization claims. Inspect algorithmic complexity, per-frame allocations, high-level collection helpers in hot loops, scene-tree or DOM searches, temporary collections, event volume, full-world scans, cache invalidation, and unsafe thread boundaries.

Prefer the smallest measurable change. Preserve correctness and deterministic simulation. Report the before/after method and any unmeasured assumptions.

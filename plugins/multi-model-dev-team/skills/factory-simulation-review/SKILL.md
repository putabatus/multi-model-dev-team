---
name: factory-simulation-review
description: Internal Multi-Model Dev Team skill. Use only inside an explicitly activated Multi-Model Dev Team workflow. Review deterministic factory simulation code for tick order, item conservation, logistics, machine state, and scale. Use for belts, sorters, machines, recipes, routing, inventories, or world simulation.
---

# Factory simulation review

Check fixed-tick behavior, deterministic ordering, authoritative state boundaries, stable IDs, item conservation, machine deletion, blocked outputs, partial progress, loading mid-cycle, and independence from rendering FPS.

Look for global scans, per-frame allocations, duplicated or lost items, inconsistent update order, invalid references, and presentation code mutating simulation state. Require focused scenarios for empty, full, blocked, removed, reloaded, and high-throughput states.

# Godot Mono/C# boundaries

- Authoritative gameplay state must not live in UI or transient presentation Nodes.
- Simulation behavior must not depend on rendering frame rate.
- Godot APIs stay on the main thread unless the project provides an explicit safe boundary.
- Managed events must not retain destroyed Nodes.
- Scene and Resource edits must preserve UIDs and avoid broad generated-file rewrites.
- Save schema, stable IDs, fixed ticks, and hot loops are automatically high-risk boundaries.
- Sol role agents never commit, push, merge, publish, change branches, or recursively invoke the team unless the user explicitly authorizes the external action.

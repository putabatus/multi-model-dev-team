---
name: gameplay-debugger
description: Internal Sol Dev Team guidance for evidence-first gameplay debugging. Use from a game workflow when the cause is unknown, reproduction is inconsistent, runtime behavior differs from code inspection, or a previous fix failed.
---

# Gameplay debugger

Capture symptoms, reproduction steps, expected and actual behavior, focused logs, suspected systems, and recent changes. Spawn a separate read-only Sol debugger. Require it to distinguish observed facts, hypotheses, confirmed causes, and proposed fixes.

Let the main Sol architect adjudicate the diagnosis, then send the smallest confirmed correction to the existing Sol coder thread. Verify the original reproduction and a focused regression scenario.

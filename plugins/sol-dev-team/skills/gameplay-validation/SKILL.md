---
name: gameplay-validation
description: Internal Sol Dev Team gate for deciding whether a gameplay task has sufficient evidence for completion. Use after implementation and review, before reporting success, merging, or publishing.
---

# Gameplay validation gate

Require changed files, relevant build result, relevant test result, acceptance evidence, review verdict, known limitations, save compatibility result when state changed, and performance evidence when hot paths changed.

Do not treat an agent's claim that something works as evidence. Record anything not run. Complete the buffered task only when the requested gate is satisfied or explicitly mark completion with known risks.

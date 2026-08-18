---
name: sol-full-review
description: Run a fresh independent Sol review of an implementation before completion. Use for code review, pre-merge checks, or the final gate in Sol Dev Team workflows across Godot, games, UI, web, and general code.
---

# Sol Full Review

Spawn a fresh Sol reviewer with the installed `sol_reviewer` profile only after it matches the packaged profile; it pins `gpt-5.6-sol`, xhigh reasoning, and a read-only sandbox. A same-named conflicting profile is not trusted. When per-agent sandbox enforcement is unavailable, snapshot the project digest before review and reject the report if it changes. Do not reuse the coder or debugger as reviewer, and do not provide the coder's self-assessment as a conclusion.

## Review inputs

Provide the objective, acceptance criteria, authorized and forbidden scope, architecture decisions, current diff or changed-file list, verification evidence, known limitations, and unresolved finding IDs. Do not include the coder's claim that the work is correct. The reviewer should inspect the actual files and diff rather than reviewing a prose summary alone.

## Required lanes

1. specification and scope compliance;
2. correctness, edge cases, and regressions;
3. architecture, coupling, lifecycle, and maintainability;
4. security, privacy, permissions, and data compatibility where relevant;
5. tests and truthfulness of verification claims;
6. performance when hot paths or scale changed;
7. domain lane:
   - Godot/game: runtime behavior, scene/resource ownership, saves, input, frame/tick boundaries;
   - UI: hierarchy, state coverage, accessibility, responsive behavior, screenshot evidence;
   - web: request/data boundaries, browser behavior, API compatibility, console/network evidence.

## Finding contract

Every actionable finding must include the JSON fields `id`, `severity` (`P0`–`P3`), `file`, tight `location`, observed `evidence`, violated requirement or realistic `failure_mode`, `impact`, `smallest_correction`, and `confidence`. Status is `open`, `closed`, or `resolved`; a closed/resolved finding also requires non-empty `closure_evidence` from the corrected state. Exclude style-only preferences without concrete impact.

Every required lane reports `PASS`, `PASS_WITH_NOTES`, `FAIL`, `BLOCKED`, or `NOT_APPLICABLE`. Return one verdict: `PASS`, `PASS_WITH_NOTES`, `CHANGES_REQUIRED`, or `BLOCKED`. A passing verdict is invalid with a failed/blocked lane or open P0/P1 finding; `PASS` has no open findings.

The main Sol architect independently verifies findings before sending fixes to the persistent coder. After corrections, re-review only the fix diff, original acceptance criteria, and unresolved finding IDs. Close a finding only with evidence.

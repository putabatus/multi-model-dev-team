---
name: web-developer
description: Build, debug, and independently review frontend, backend, API, and full-stack web code with native Sol roles. Use for web applications, services, browser behavior, integrations, and deployment-ready verification.
---

# Web Developer

Use the shared roles and compact buffer from `../sol-dev-team/SKILL.md`. Preserve the project's stack and conventions unless the user asks for a migration or a new project requires stack selection.

## Architecture intake

Map the request path, state and data owners, public interfaces, authentication or authorization boundary, persistence, background work, and relevant tests. Record version-sensitive framework assumptions only after verifying them from project dependencies or primary documentation.

For visible interface work, also read `../interface-developer/SKILL.md`.

## Implementation boundaries

- Keep transport, validation, domain logic, persistence, and presentation responsibilities explicit.
- Reuse existing abstractions before adding parallel frameworks or state systems.
- Validate untrusted input at the boundary and avoid exposing secrets to browser code, logs, or the task buffer.
- Preserve API and data compatibility unless the accepted plan includes a migration.
- Keep one writable Sol coder for the active worktree and continue that thread for corrections.

## Verification

Run the narrowest useful type, lint, unit, integration, and build checks. Exercise changed user flows in a real browser when the task affects rendering, navigation, client state, forms, or network behavior. Inspect console and relevant network failures. Record checks not run.

The independent reviewer checks specification compliance, correctness, security and data boundaries, regressions, performance, test coverage, and maintainability. Visible work also receives the interface review lane.

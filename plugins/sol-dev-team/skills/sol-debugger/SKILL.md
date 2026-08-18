---
name: sol-debugger
description: Run a separate evidence-first Sol debugging lane when a failure is not explained, reproduction is inconsistent, verification fails, or a previous fix did not work. Use across game, Godot, UI, web, and general code tasks.
---

# Sol Debugger

Spawn a separate Sol debugger only when diagnosis adds value. Prefer the installed `sol_debugger` profile only after it matches the packaged profile; that profile pins `gpt-5.6-sol`, high reasoning, and a read-only sandbox. A same-named conflicting profile is not trusted. When the verified profile cannot be enforced, snapshot the project digest before debugging and reject the report if the digest changes. The debugger must not edit application files or inherit the coder's conclusion as fact.

Provide the task ID or compact buffer view, expected and actual behavior, exact reproduction, relevant changed paths, and where evidence can be found. Do not send the complete main conversation or an unbounded log dump.

Require this output:

1. observed facts;
2. reproduction status;
3. hypotheses considered and evidence for or against each;
4. confirmed root cause, or a statement that it remains unconfirmed;
5. smallest correction boundary;
6. regression scenario and remaining uncertainty.

Use browser tooling for browser/UI failures and Godot DevTool runtime workflows for Godot failures when available. The main Sol architect adjudicates the diagnosis. Send only the confirmed correction to the existing coder thread.

If the debugger cannot reproduce or confirm a cause, gather one additional discriminating observation rather than authorizing speculative edits. Stop after repeated evidence-free cycles and revise the plan.

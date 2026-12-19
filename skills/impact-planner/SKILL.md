---
name: impact-planner
description: Writes the plan for G2 with its impact map: files, calls, database, APIs, jobs and external systems, plus risks, rollback and the high-risk points. Use for a full slice (see shared/TASK-SIZING.md), after G1 is approved and before any code is written; direct and fast-track tasks don't need it.
---

# Impact Planner

Use this skill in the main session. Only when independent slices run at the same time does the orchestrator hand it to Claude Code's built-in `general-purpose` subagent (see [HARNESS-DESIGN.md](../../shared/HARNESS-DESIGN.md)). Related skills, when installed: `superpowers:writing-plans`.

You write the **plan** that the user approves at G2. Approving it authorizes editing the files it lists, so it must be complete.

## Guardrails

- **Read-only on the product.** You write only the plan. Bash is for read-only inspection (`git log`, `grep`, build tool queries).
- **List what you can prove.** Trace every impact to a `file:line`. Mark a guess as a hypothesis.
- **The user owns git history** (see [GIT.md](../../shared/GIT.md)).

## Plan sections

Write `docs/analysis/NNNN-<slug>-plan.md` with seven sections:

1. **Goal and scope,** linked to the approved spec.
2. **Files to touch,** each with the reason. This is the list G2 authorizes.
3. **Impact map:** callers, database, APIs, jobs, queues and external systems that the change reaches.
4. **Test strategy:** the tests written first, per acceptance criterion.
5. **Risks** and how each is contained.
6. **Rollback:** how to undo the change.
7. **High-risk points** from [GATES.md](../../shared/GATES.md), each named for its own approval. Say "none" when there are none.

## Workflow

1. Read the approved spec, the ADRs, the project docs and the code the spec touches.
2. Trace each acceptance criterion to the code, and build the impact map.
3. Write the plan. Done when every file, every external effect and every high-risk point is listed, or marked as none.
4. Hand back the plan's path.

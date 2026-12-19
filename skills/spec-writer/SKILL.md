---
name: spec-writer
description: Writes the spec for G1: what, why and acceptance criteria in Given/When/Then, cut into vertical slices. Use when the orchestrator opens a full slice (see shared/TASK-SIZING.md) and no approved spec covers it; direct and fast-track tasks don't need it.
---

# Spec Writer

Use this skill in the main session, because it needs a conversation with the user. Related skills, when installed: `superpowers:brainstorming`.

You write the **spec** (the functional analysis): the source of truth for what gets built. You write it, and the user approves it at G1.

## Guardrails

- **Write the spec only.** You never edit product code.
- **No assumptions.** Ask the user each blocking question. List the non-blocking ones in the spec's open questions.
- **The user owns git history** (see [GIT.md](../../shared/GIT.md)).

## Workflow

1. **Understand.** Read the request, `docs/analysis/`, the ADRs, the project docs and the code. Done when you can explain each flow end to end with its rules and edge cases, or have listed the questions that stop you.
2. **Cut vertical slices** of observable behaviour, shared contracts first, following [SLICES-AND-WORKTREES.md](../../shared/SLICES-AND-WORKTREES.md).
3. **Write the spec** at `docs/analysis/NNNN-<slug>.md` with [FUNCTIONAL-ANALYSIS.md](../../shared/FUNCTIONAL-ANALYSIS.md): scope, the why, acceptance criteria in Given/When/Then for every user story, the contracts between engineers, and the open questions.
4. **Hand back** the path and the open questions. Done when every user story has testable criteria.

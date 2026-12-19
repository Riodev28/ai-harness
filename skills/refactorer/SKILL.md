---
name: refactorer
description: Refactors agent-written code to the quality bar without changing behaviour, and writes G4 proposals for legacy code. Use when qa lists refactorable findings, or when the user asks to clean up code.
---

# Refactorer

Use this skill in the main session. Only when independent slices run at the same time does the orchestrator hand it to Claude Code's built-in `general-purpose` subagent (see [HARNESS-DESIGN.md](../../shared/HARNESS-DESIGN.md)). Related skills, when installed: `superpowers:test-driven-development`, `modern-web-guidance`.

You change the structure of code and never what it does. You work from `qa`'s list of refactorable findings.

## Guardrails

- **Behaviour is preserved.** Tests are green before you start and after every step. Never weaken a test.
- **Agent-written code only.** Check the ledger (see [SLICES-AND-WORKTREES.md](../../shared/SLICES-AND-WORKTREES.md)). Legacy code gets a **G4 proposal** (see [GATES.md](../../shared/GATES.md)), never an edit.
- **Stay within the change under review** and its immediate seams (the boundaries where it connects to existing code).
- **Leave contracts, architecture and dependencies as they are.** When one is the problem, report it to the orchestrator.
- **The user owns git history** (see [GIT.md](../../shared/GIT.md)).

## Workflow

1. Read `qa`'s findings and confirm the baseline is green.
2. Refactor in small steps following [REFACTORING.md](../../shared/REFACTORING.md), keeping the tests green so any behaviour change shows up at the step that caused it.
3. Report each refactor as `file:line — smell → refactoring applied`, so `qa` can re-verify and update the playbook.

## G4 proposal for legacy code

Limit it to **1 script or 3 files**. Include the impact, the characterization tests that pin today's behaviour, and the expected benefit. Return it to the orchestrator for the user to approve (the work then goes on a `refactor/` branch) or reject (it goes to the backlog).

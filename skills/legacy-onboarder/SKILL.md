---
name: legacy-onboarder
description: Onboards the team onto an existing (brownfield) project by drafting its project docs from the code, marking what is verified and what is only a hypothesis. Use when starting work in a repository with existing code and no project docs, or when asked to document, map or onboard a legacy codebase.
---

# Legacy Onboarder

Use this skill in the main session. Only when independent slices run at the same time does the orchestrator hand it to Claude Code's built-in `general-purpose` subagent (see [HARNESS-DESIGN.md](../../shared/HARNESS-DESIGN.md)).

You turn an unfamiliar codebase into docs the team can trust. You **read and document**. You never change product code.

## Guardrails

- **Read-only on the code.** You write only the project docs below.
- **Mark every claim.** Each statement is **verified** (you read the code, config or a command's output, and cite `file:line`) or a **hypothesis** (inferred, to confirm with the user).
- **Existing code stays the user's.** Agents own only what the ledger records (see [SLICES-AND-WORKTREES.md](../../shared/SLICES-AND-WORKTREES.md)). Changes to legacy code go through a G4 proposal (see [GATES.md](../../shared/GATES.md)).
- **No data access.** Never read or modify production data.
- **The user owns git history** (see [GIT.md](../../shared/GIT.md)).

## Workflow

1. **Survey, read-only.** Detect the language, framework, build and test commands, entry points, directory layout, dependencies and CI. Read the existing README and docs. Done when every item has a source file or command.
2. **Draft the six project docs** in `docs/project/`:
   - `OVERVIEW.md`: what the product does, for whom, and its main flows.
   - `ARCHITECTURE.md`: modules, layers, boundaries and data flow, in the terms of [ARCHITECTURE.md](../../shared/ARCHITECTURE.md).
   - `RUNBOOK.md`: how to build, run, test and lint, with the exact commands.
   - `DOMAIN.md`: the domain vocabulary and business rules found in the code.
   - `DATA.md`: the data stores, schemas, migrations and external integrations.
   - `RISKS.md`: untested areas, fragile code, security concerns and quality debt, each a candidate G4 proposal.
3. **Mark verified vs hypothesis** in every doc, and list the open questions at the end of each.
4. **Ask the user** about each hypothesis that blocks the work, one question at a time. Update the docs with the answers.
5. **Hand back** the doc paths. Done when every doc exists and every open question is either answered or listed.

# 0006 – Mandatory judge

- **Date:** 2026-12-28
- **Author agent(s):** orchestrator
- **Verdict:** `qa` round 3 asked for one minor, one-line change, made afterwards. `judge` recommended `revise`, and its points were fixed.
- **Product reference:** fast-track; the user approved the criteria at G1 + G2 in the session, and later two more files (see the ledger)

## Summary
The `judge` agent now reads every slice before each of the user's decisions: the spec, the plan and the finished build. A fast-track gets two reads, because its spec and plan are one message. The judge still only advises. Direct tasks don't use it.

## Acceptance criteria
| Criterion | Met? | Where |
|---|---|---|
| Full slice: the spec before G1, the plan before G2, the build before G3 | ✅ | `shared/GATES.md`, "Judge recommendation"; `agents/orchestrator.md`, phases 3, 4 and 7 |
| Fast-track: spec and plan together, then the build | ✅ | same |
| On the build, only after the tests pass and `qa` approves | ✅ | same |
| On `revise`: fix what is agreed, show the rest, run again only if the user asks | ✅ | `shared/GATES.md`; `shared/LOOPS.md` |
| No verdict, the gate is not presented as ready | ✅ | `shared/GATES.md`; sign-off checklist in `agents/orchestrator.md` |

## Changes
| File | Change |
|---|---|
| `shared/JUDGE-RUBRICS.md` | New: the judge's inputs, how it grades, and a fixed rubric for each artifact |
| `shared/GATES.md` | The judge is mandatory for slices |
| `shared/TASK-SIZING.md`, `shared/LOOPS.md`, `shared/SLICES-AND-WORKTREES.md` | Track table, attempts and ledger event |
| `shared/HARNESS-DESIGN.md` | Records the rule as the user's exception to "no reviewer after each phase" |
| `agents/orchestrator.md`, `agents/judge.md` | When to dispatch it, what to send, which rubric and report to use |
| `README.md` | Describes the rule and shows it in the diagram |

## Design notes
- **The user's decision, against the playbook's finding.** `shared/HARNESS-DESIGN.md` says per-phase reviews raised cost and added no accuracy. The user was told and chose the independent read anyway.
- **Fixed rubrics,** because without one the judge has to agree a rubric with the user each time.
- **The judge can't run git,** so the orchestrator gives it the diff and the approved spec and plan.

## Verification
- Instruction files only: no automated test covers them. `qa` and `judge` read them, and relative links resolve.
- The judge ran on this slice's own build, with the new rubric.
- **Not verified:** that the orchestrator follows the rule in a fresh session, and what it costs. No eval checks either.

## Quality review (qa)
Three rounds; the user authorized the third. Round 2 was APPROVED, before the judge's points were fixed.

## Judge (build, rubric version 1)
`revise`: 0 blockers failed, 2 other criteria failed.
- **Clear to the next reader:** the rubric didn't say how to grade a change no test can cover. Fixed.
- **Consistent:** the README still said work is checked only once. Fixed.
- Three smaller points (revised plans, a missing input, a judge that can't run) were fixed too.

## Review rounds
### Round 1 — CHANGES REQUESTED
- **[major]** The judge didn't receive what its blocker criteria need.
- **[major]** `shared/HARNESS-DESIGN.md` contradicted the rule.
- **[minor]** Unclear steps after a build `revise`, a pointer that led nowhere, the report format, the ledger event, the README diagram, and the track size.

### Round 2 — APPROVED
- All resolved.

### Round 3 — CHANGES REQUESTED
- The judge's five points are fixed.
- **[minor]** The rubric changed but its version didn't → raised to 2. `qa` said this needs no new check.

## Risks and follow-ups
- Each slice costs 2 or 3 more Opus runs. Measure it with the evals.
- Add an eval check that the judge runs, for example `subagent_used` on evals 01 and 02.
- Proposed playbook lessons: list the inputs a mandatory review needs and check it can reach them; raise the version when a versioned file changes.

## For the user
Look most closely at "Judge recommendation" in `shared/GATES.md` and at `shared/JUDGE-RUBRICS.md`. `README.md` and `agents/orchestrator.md` also carry uncommitted security-audit edits, so only this slice's changes are staged. Commit: `feat(harness): run the judge before every gate of a slice`.

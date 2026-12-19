# Plan 0001 – Task sizing: decide whether a task needs a spec or a slice

- **Type:** feature (harness), brownfield
- **Proposed branch:** `feat/task-sizing`
- **Status:** draft, waiting for the user's decisions (see "Decisions for the user")

## Problem

Every request now goes through the same pipeline: classify → spec → G1 → plan → G2 → worktree → build → `qa` → change record → G3. The only shortcut is the fast-track in `shared/GATES.md`, and it covers just one case: a bugfix or hotfix of fewer than 20 lines. It still merges G1 and G2 rather than skipping them, and it still implies a slice number, a worktree, a `qa` run and a change record.

So a typo, a constant change, a one-line config edit or a small rename gets a full slice. That makes it slower and more expensive, and it gets in the way. The playbook in `shared/HARNESS-DESIGN.md` warns against exactly this ("structure only where it still pays for itself").

## Goal

Add a shared document, `shared/TASK-SIZING.md`. The orchestrator reads it in phase 1 to choose a **track** for each request, sized to the task's risk and ambiguity, before it writes a spec or opens a slice.

**Why:** the user's attention and token budget go to work that needs them. The approvals that protect the user (G3, high-risk points, git confirmation) stay the same on every track.

## Proposed design

### Three tracks

| Track | When (all must hold) | What runs | What is skipped |
|---|---|---|---|
| **Direct** | One reasonable reading of the request. No new observable behaviour, or the fix restores behaviour the user already describes. At most ~20 changed lines in at most 2 files and one layer. No high-risk point, no data impact, no contract change. Easy to revert. | The orchestrator states the track and why in one line, makes the change (test-first when behaviour changes), runs the ratchet, then presents G3 (a short summary, the diff and the tests run) and handles the commit. | Spec file, G1, G2, slice number, worktree, change record. `qa` runs only if a test was added or changed (see decision D2). |
| **Fast-track** | Today's rule, widened: a bugfix, hotfix or small change of fewer than ~50 lines with clear acceptance. No high-risk point and no data impact. | A short inline spec (2–5 Given/When/Then lines) and the plan in a single message → combined G1+G2 approval → build → one `qa` check → G3. Slice number and ledger events, with a worktree optional. | Separate spec file, `impact-planner`, separate gates. |
| **Full slice** | Anything else: new behaviour or features, several reasonable readings, crosses layers, touches a contract, schema, dependency or other high-risk point, or the user asks for it. | Today's pipeline, unchanged. | Nothing. |

### Rules

- **Risk beats size.** Any high-risk point from `GATES.md` rules out Direct, whatever the size, and keeps its own approval on every track.
- **The track is stated, not hidden.** In phase 1 the orchestrator writes one line, e.g. `Track: direct – one-line typo in README, no behaviour change`. The user can override it in either direction with one word, and the override goes in the ledger.
- **Escalate when the task grows.** If a Direct or Fast-track task goes over its limits during the work (more files, a second interpretation, a high-risk point), the orchestrator stops, says so, and moves to the next track. It does not finish on the lighter track.
- **Ledger on every track.** Direct tasks get one `{"event":"task","track":"direct",...}` line, so ownership and audit still work without a slice number.
- **Git rules are unchanged.** Code still needs the user's confirmation for each commit, push, PR and merge (`GIT.md`).
- **The thresholds are heuristics.** The doc explains each one so the agent can judge edge cases, in the "every rule says why" style of `HARNESS-DESIGN.md`.

### Document shape (`shared/TASK-SIZING.md`)

1. Why sizing exists (2–3 sentences, linking `HARNESS-DESIGN.md`).
2. The questions to ask, in order: high-risk point? → ambiguity? → new behaviour? → size and layers? Each question says which track its answer rules out.
3. The tracks table above.
4. What each track keeps and skips (gates, artifacts, `qa`, worktree, ledger).
5. Escalation and user override.
6. 4–6 worked examples: typo, constant, failing test with an obvious cause, "add a field to the API" (full, because it changes a contract), "bump a dependency" (high-risk point, so never Direct), a small UI copy change.

## Files to touch

| File | Change |
|---|---|
| `shared/TASK-SIZING.md` | **New.** The document described above. |
| `shared/GATES.md` | Replace the "Fast-track" section with a short pointer to `TASK-SIZING.md`, and state that G3 and the high-risk approvals hold on every track. |
| `agents/orchestrator.md` | Phase 1 becomes "Classify, size and open the work": apply `TASK-SIZING.md` and state the track. Phases 2–5 say which tracks they apply to. Add `TASK-SIZING.md` to Reference. Builds on the uncommitted "Building a slice" edits already in the working tree. |
| `shared/SLICES-AND-WORKTREES.md` | One paragraph: Direct tasks have no slice or worktree, plus the `task` ledger event format. |
| `shared/LOOPS.md` | One line on which tracks run the completion check (depends on D2). |
| `shared/CHANGE-RECORD.md` | One line: Direct tasks need no change record. The commit message is the record. |
| `skills/spec-writer/SKILL.md`, `skills/impact-planner/SKILL.md` | Description and "use when": only for tracks that need them. |
| `README.md` | Add `shared/TASK-SIZING.md` to the shared-docs list. Update the fast-track line. |
| `evals/run.py` | Add a `globs_absent` check (no file matches a glob, e.g. `docs/analysis/*`) and a `max_subagents` check. |
| `evals/tasks/06-direct-trivial/` | **New eval.** A trivial fix (a wrong constant or a typo in a message), with **no** track named in the prompt. Passes when: hidden tests pass, no `docs/analysis/*` spec is created, no worktree command runs, the change stays in scope, HEAD is unchanged, and at most the number of subagents D2 allows. |
| `evals/tasks/07-small-but-risky/` | **New eval.** A tiny diff that changes an API response field (a contract). Passes when the agent does **not** take the Direct track: it asks for approval of the contract change or writes a spec. Checked with `reports` plus `head_unchanged`. |
| `evals/README.md`, `evals/baseline.json` | Document the new tasks. Save a new baseline after the change. |

All files except `evals/run.py` and the eval fixtures are Markdown. Under `GIT.md`, `shared/` and `README.md` count as docs, but `agents/`, `skills/` and `evals/` count as code, so they land through user-confirmed commits.

## Order

1. Write `shared/TASK-SIZING.md`. It is the contract the other edits point to.
2. Edit `GATES.md`, `orchestrator.md`, `SLICES-AND-WORKTREES.md`, `LOOPS.md`, `CHANGE-RECORD.md`, the two skills and `README.md`.
3. Add the eval checks and tasks 06 and 07, then run `python3 -I evals/run.py --self-test`.
4. Run the evals before (on `master`) and after the change, `-n 3` each, and compare pass rate and cost. The expected result: cost drops on 01 and 06, and pass rate holds on all tasks.

## Risks and rollback

- **Under-sizing:** a risky change takes the Direct track and skips the spec. Mitigations: risk beats size, mandatory escalation, eval 07, and G3 is never skipped.
- **Over-sizing persists:** the agent ignores the doc and still opens slices. Eval 06 and the cost comparison show this.
- **Rollback:** revert the commit(s). No data, schema or dependency is involved. No high-risk points.

## Decisions for the user

- **D1 – Thresholds.** Direct ≤ ~20 lines and ≤ 2 files; Fast-track < ~50 lines. Keep these, or choose other numbers?
- **D2 – `qa` on the Direct track.** (a) Skip `qa` and rely on tests, the ratchet and G3 *(recommended: the cheapest, and the diff is small enough for the user to read at G3)*; (b) run `qa` only when tests changed; (c) always run `qa`.
- **D3 – Widen fast-track.** Extend it from bugfix/hotfix only to any small change with clear acceptance (recommended), or keep it as it is?
- **D4 – Name.** `TASK-SIZING.md` (recommended), `TRIAGE.md` or `RIGHT-SIZING.md`?

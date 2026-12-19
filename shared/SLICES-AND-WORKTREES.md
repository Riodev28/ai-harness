# Slices and worktrees

This file is shared by every agent. The orchestrator slices the work. The engineers each build one slice in its own git worktree. The qa checks each finished slice once.

Not every task is a slice. A **direct** task (see [TASK-SIZING.md](TASK-SIZING.md)) has no slice number, worktree or change record. It is built in the current tree and logged with one `task` ledger event. Everything below applies to fast-track and full slices.

## Vertical slices

- **A slice is a thin, vertical cut of behaviour** that a user can observe, for example "log a meal from text". It runs through every layer it needs (data, backend, UI) and can be tested and reviewed on its own.
- **Slice by behaviour, not by layer.** "Build all the screens" is not a slice. "A user can reset their password" is.
- **Keep slices small.** Aim for a diff that one reviewer can read in one sitting. Split a slice that has several independent acceptance criteria.
- **Every slice names its acceptance criteria,** taken from the functional analysis, so "done" is testable.
- **Shared contracts go first.** When slices share an API shape, event or schema, the orchestrator makes the contract its own first slice (or a prerequisite), so that the other slices build against a fixed shape.
- **Order slices by dependency.** Independent slices can run in parallel. Dependent slices wait for the one they depend on to be approved.
- **Each slice leaves the product working.** It passes the ratchet checks in [RATCHET.md](RATCHET.md), and hides unfinished behaviour behind a flag or an unlinked route.

## Worktrees

A **git worktree** is a second working folder on the same repository, on its own branch. Each slice gets its own worktree, so several engineers can work in parallel without touching each other's files.

- **One slice, one worktree, one branch.** Name the branch after the slice (`slice/0007-text-meal-logging`) and put the worktree next to the repository (`../<repo>-worktrees/0007-text-meal-logging`).
- **An engineer works only inside its slice's worktree.** It doesn't edit the main working tree or another slice's worktree.
- **Contracts are the meeting point.** Two slices that touch the same files are a sign the slicing is wrong. Tell the orchestrator, and don't resolve it by editing the other worktree.
- **Changes stay uncommitted** in the worktree for review, as always.

### Who runs the git commands

The user owns git history, and `git worktree add` changes the repository. So:

1. **The orchestrator lists the slices and proposes the exact commands,** for example:

   ```bash
   git worktree add ../<repo>-worktrees/0007-text-meal-logging -b slice/0007-text-meal-logging
   ```

2. **The user runs them,** or explicitly approves the orchestrator or an engineer running them for that slice.
3. **Commits and merges follow [GIT.md](GIT.md):** docs and specs land without a prompt; code commits and merges run only after the user confirms each one. The user does the cleanup (`git worktree remove`, branch deletion).

Read-only commands (`git worktree list`, `status`, `diff`, `log`) run freely.

## Lifecycle of a slice

1. **Define.** The orchestrator writes the slice into the task breakdown of the analysis, with its acceptance criteria and dependencies.
2. **Brief.** The orchestrator sends a brief that names the slice, its branch and its worktree path.
3. **Create.** The user creates the worktree (see above).
4. **Build.** The engineer builds the slice in the worktree, test-first, and applies the ratchet rules.
5. **Verify.** CI runs on the slice's branch (when the repository has CI). The qa reviews the slice's diff.
6. **Sign off.** The orchestrator checks the slice against the analysis and writes the change record, one record per slice.
7. **Integrate.** The user reviews the slice; the orchestrator commits and merges it in dependency order, each code step confirmed by the user, and the user removes the worktree.

## Parallel slices

While the user reviews and pushes one slice, the orchestrator can already build an **independent** slice in another worktree. It builds slices itself; only slices running at the same time go to a `general-purpose` subagent (see the orchestrator's "Building a slice").

- **At most 3 slices wait for the user's push** at the same time.
- **A dependent slice waits** for the slice it depends on, unless the user authorizes stacking it.
- **Keep worktrees as siblings of the repository,** never inside it. A nested worktree breaks relative hooks and symlinks, so the guards stop running.

## The ledger

The **ledger** records every change an agent makes, one JSON line per event, in one file per day: `docs/ledger/YYYY-MM-DD.jsonl`. It is the record of gate approvals, loop attempts and slice states, and it tells you which code the agents own (the code they may refactor; see G4 in [GATES.md](GATES.md)).

```json
{"event":"change","slice":"0012-booking-voucher","phase":"tdd","files":["src/booking.ts"]}
{"event":"gate","gate":"G2","slice":"0012-booking-voucher","approved_by":"<user>"}
{"event":"task","track":"direct","summary":"fix typo in checkout error message","files":["src/checkout.ts"],"approved_by":"<user>"}
{"event":"problem","slice":"0012-booking-voucher","kind":"missing-file|bad-credential|tool-failure|spec-conflict","detail":"<what broke and where>"}
```

Engineers append their own events. The orchestrator records the gates, and any `revise` the user proceeded past. Any agent appends a `problem` event when the task or the environment is broken, instead of working around it (see [HARNESS-DESIGN.md](HARNESS-DESIGN.md)).

## Commit message

The orchestrator writes the commit at G3 in Conventional Commits form, with `Slice:` and `Ledger:` trailers, and no agent attribution. A code commit runs only after the user confirms it in the permission prompt (see [GIT.md](GIT.md)):

```text
feat: apply voucher discount on booking checkout

Slice: 0012-booking-voucher
Ledger: docs/ledger/2026-11-29.jsonl
```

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
3. **Commits and merges follow [GIT.md](GIT.md):** docs and specs land without a prompt; code commits and merges run only after the user confirms each one. After the merge, the orchestrator starts the cleanup, and the user confirms each deletion (see "Cleanup after the merge").

Read-only commands (`git worktree list`, `status`, `diff`, `log`) run freely.

## Lifecycle of a slice

1. **Define.** The orchestrator writes the slice into the task breakdown of the analysis, with its acceptance criteria and dependencies.
2. **Brief.** The orchestrator sends a brief that names the slice, its branch and its worktree path.
3. **Create.** The user creates the worktree (see above).
4. **Build.** The engineer builds the slice in the worktree, test-first, and applies the ratchet rules.
5. **Verify.** CI runs on the slice's branch (when the repository has CI). The qa reviews the slice's diff.
6. **Sign off.** The orchestrator checks the slice against the analysis and writes the change record, one record per slice.
7. **Integrate.** The user reviews the slice; the orchestrator commits and merges it in dependency order, each code step confirmed by the user.
8. **Clean up.** Once the merge is confirmed, the orchestrator removes the slice's worktree and branch (see below).

## Cleanup after the merge

A merged branch and its worktree are leftovers that get mistaken for open work. So the orchestrator starts this cleanup itself as soon as a slice is merged into `main` or `master`, without waiting for the user to ask. **Each deletion still needs its own confirmation,** because a deleted worktree can't be recovered from git.

Run every check before the first deletion:

1. **The work reached `main` or `master`.**
   - Pull request: `gh pr view <n> --json state,baseRefName,headRefOid` shows `MERGED` into `main` or `master` (not into another slice's branch), and `headRefOid` equals `git rev-parse <branch>`.
   - Local merge: `git merge-base --is-ancestor <branch> <main or master>` succeeds, and `main` or `master` is pushed.
2. **The remote branch has nothing newer.** `gh api "repos/{owner}/{repo}/git/ref/heads/<branch>" --jq .object.sha` returns the same commit. A 404 means it is already deleted. Don't trust the local `origin/<branch>`, which can be out of date. Outside GitHub, use `git ls-remote --heads origin <branch>`.
3. **The worktree holds nothing that would be lost.** `git status --short --ignored` inside it prints nothing except folders that can be rebuilt, such as `node_modules/` or `dist/`. Git deletes ignored files without a warning, so a `.env` or a local database counts as something to lose.

**If a check fails, delete nothing** and tell the user what is left, naming the files or commits.

Then delete in this order, **one command per call,** so that each one gets its own permission prompt. Skip what doesn't exist:

```bash
git worktree remove ../<repo>-worktrees/0007-text-meal-logging
git branch -d slice/0007-text-meal-logging
git push origin --delete slice/0007-text-meal-logging
```

- **If the user declines one, stop** and leave the rest. An earlier approval, including the approval of the merge, never covers a deletion.
- **Never** use `--force` or `branch -D`, never delete `main` or `master`, and never pass `--delete-branch` or `-d` to `gh pr merge`, because it deletes both branches without their own prompts.
- **`git branch -d` can refuse a merged branch.** It only accepts one contained in its upstream, or in the current `HEAD` when it has no upstream, so a squash merge or an outdated `main` can stop it. Then give the user `git branch -D <branch>` to run themselves, and continue with the remote branch, because the checks above already proved the work is merged.
- **When the main working tree is on the merged branch,** give the user the command that updates and switches to `main` or `master`, and clean up after they run it.
- **When the user's settings deny a deletion,** the prompt never appears. Give the user the remaining commands to run, and don't look for another way to delete.
- **Say in one line** what was deleted and what was kept.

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
{"event":"judge","slice":"0012-booking-voucher","artifact":"spec|plan|spec+plan|build","rubric":1,"verdict":"pass|revise","open":"<points left open>"}
{"event":"task","track":"direct","summary":"fix typo in checkout error message","files":["src/checkout.ts"],"approved_by":"<user>"}
{"event":"problem","slice":"0012-booking-voucher","kind":"missing-file|bad-credential|tool-failure|spec-conflict","detail":"<what broke and where>"}
```

Engineers append their own events. The orchestrator records the gates, each `judge` verdict, and any `revise` the user proceeded past. Any agent appends a `problem` event when the task or the environment is broken, instead of working around it (see [HARNESS-DESIGN.md](HARNESS-DESIGN.md)).

## Commit message

The orchestrator writes the commit at G3 in Conventional Commits form, with `Slice:` and `Ledger:` trailers, and no agent attribution. A code commit runs only after the user confirms it in the permission prompt (see [GIT.md](GIT.md)):

```text
feat: apply voucher discount on booking checkout

Slice: 0012-booking-voucher
Ledger: docs/ledger/2026-11-29.jsonl
```

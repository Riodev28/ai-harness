# 0004 – Cleanup after a merge

- **Date:** 2026-12-28
- **Author agent(s):** orchestrator
- **Verdict:** CHANGES REQUESTED in round 3, for two minor gaps that predate this slice. The user accepted the delivery at G3 and moved them to slice 0005.
- **Product reference:** fast-track; the user approved the criteria at G1 + G2 in the session, and the guard change separately as a high-risk point (see the ledger)

## Summary
Once a branch is merged into `main` or `master`, the orchestrator starts removing its worktree, local branch and remote branch without being asked. The user confirms each deletion in its own permission prompt. If any work is unmerged, uncommitted or would be lost, it deletes nothing and says why.

## Acceptance criteria
| Criterion | Met? | Where |
|---|---|---|
| The cleanup starts by itself after a confirmed merge | ✅ | `agents/orchestrator.md`, phase 9 |
| One prompt per deletion, in order; a decline stops it | ✅ | `shared/SLICES-AND-WORKTREES.md`, "Cleanup after the merge"; `hooks/guard-bash.py` |
| Unmerged, uncommitted or ignored work means nothing is deleted; never forced | ✅ | `shared/SLICES-AND-WORKTREES.md`; `shared/GIT.md`, "Never, from an agent" |
| Switch command first when the main folder is on the merged branch; `main` and `master` are never deleted | ✅ | `shared/SLICES-AND-WORKTREES.md` |
| The guard asks for every `git branch` delete, rename or force, and for `gh pr merge` with a delete flag | ✅ for plainly written commands; gaps below | `hooks/guard-bash.py`, `git_is_read_only` and `classify` |

## Changes
| File | Change |
|---|---|
| `shared/SLICES-AND-WORKTREES.md` | The checks, the order and the rules of the cleanup |
| `shared/GIT.md` | Each deletion asks; `worktree remove --force` is on the Never list |
| `agents/orchestrator.md` | New phase 9 |
| `README.md` | "After the merge" step |
| `hooks/guard-bash.py` | A listing flag no longer hides a branch change; `gh pr merge` with a delete flag asks; `-R`/`--repo` no longer hides the subcommand, and a PR in another repository always asks |
| `hooks/test_guard_bash.py` | Tests for all of the above |

## Design notes
- **The prompt comes from the guard hook.** The user removed the `git worktree remove` and `git branch -d` deny rules from their settings, because a deny rule stops the prompt from appearing.
- **`gh pr view` proves the merge,** not `git branch -d`, so squash merges are recognised too.
- **Ignored files stop the cleanup,** because git deletes them with the worktree without a warning.

## Verification
- `python3 -m unittest discover -s hooks`: 44 tests, OK. The guard tests failed before each fix.
- `qa` compared the old and new guard on about 433,000 generated commands: none got a looser decision.
- The deletions themselves were not run. The first real cleanup after a merge is the live test.

## Quality review (qa)
Three rounds; the user authorized the third. `security-reviewer` found that the change loosens nothing, and listed older gaps in how the guard reads shell commands.

## Review rounds
### Round 1 — CHANGES REQUESTED
- **[major]** The checks missed the PR's target branch, ignored files, newer remote commits and a refused `git branch -d`; `gh pr merge --delete-branch` skipped the prompts.
- **[minor]** No check for the remote branch, a test that depended on the repository's state, and `--force` not on the Never list.

### Round 2 — CHANGES REQUESTED
- Round 1 resolved.
- **[major]** `-R` before `merge` hid the command from the guard.
- **[minor]** A few listings, such as `git branch -av`, ask without need.

### Round 3 — CHANGES REQUESTED
- Round 2's major resolved.
- **[minor]** `-R` combined with another short flag (`gh pr merge 1 -sR o/r`) is missed.
- **[minor]** A flag between `pr` and `merge` (`gh pr -sd merge 1`) hides the command. Not confirmed that `gh` accepts this form.

## Risks and follow-ups
Moved to slice 0005, all present before this slice:
- The two round 3 gaps, and `GH_REPO=… gh pr merge`.
- Commands inside loops, `xargs` with options, `$(…)`, `bash -c` or after a line continuation are not seen by the guard.
- Flags hidden in variables, special quoting or braces.
- Listing flags that hide a change in `git tag`, `remote`, `stash`, `worktree` and `reflog`; `git branch -v <new>`; `gh api -X DELETE`.
- Listings that ask without need.

Proposed playbook lessons: check everything a destructive step destroys before running it; match a command's options the way its own parser does.

## For the user
Look most closely at "Cleanup after the merge" in `shared/SLICES-AND-WORKTREES.md` and at `hooks/guard-bash.py`. `README.md` and `agents/orchestrator.md` also carry uncommitted security-audit edits, so only this slice's hunks are staged. Commit: `feat(harness): clean up the worktree and branch after a merge`.

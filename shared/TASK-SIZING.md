# Task sizing

The orchestrator sizes every request before it writes a spec or opens a slice, and picks one of three **tracks**: direct, fast-track or full slice. A spec, a plan and a worktree pay for themselves when a task is ambiguous, large or risky. On a typo they only add cost and slow the user down (see [HARNESS-DESIGN.md](HARNESS-DESIGN.md)). This file is shared by every agent.

On every track, these stay the same: G3, the separate approval for each high-risk point, the git rules in [GIT.md](GIT.md), and test-first when behaviour changes.

## The questions, in order

Stop at the first answer that rules a track out.

1. **Does it touch a high-risk point or data?** That covers the list in [GATES.md](GATES.md) (schema, dependency, API contract, security, production, encoding) and any data change. If yes, it is a **full slice**. Why: these are the changes that are hard to undo, and a small diff does not make them less so.
2. **Can it be read more than one reasonable way?** If yes, it is a **full slice**, because the spec is where the user picks the meaning. Why: building the wrong reading costs more than the spec.
3. **Does it add behaviour a user can observe, beyond what the user already described?** A new feature, flow, screen or option makes it at least a **fast-track**. Restoring behaviour the user describes (a bug) or changing copy they quote does not count as new behaviour.
4. **How big is it?** Count the lines changed, the files touched and the layers crossed. More than one layer, or a fast-track over its limit, makes it a **full slice**.

| Track | All of these hold |
|---|---|
| **Direct** | Not ruled out by questions 1–3. About 20 changed lines or fewer, in at most 2 files, in one layer. Easy to revert. |
| **Fast-track** | Not ruled out by questions 1–2. Fewer than about 50 changed lines, in one layer, with acceptance criteria clear enough to write as 2–5 Given/When/Then lines. |
| **Full slice** | Everything else, or the user asks for it. |

The numbers are estimates you make before the work starts. Estimate from the code you have read, not from the length of the request.

## What each track runs

| | Direct | Fast-track | Full slice |
|---|---|---|---|
| Spec | none | 2–5 Given/When/Then lines in the message | `spec-writer`, `docs/analysis/` |
| Plan | none | the files to touch and the risks, in the same message | `impact-planner` |
| Gates | G3 only | G1 + G2 together, then G3 | G1, G2, G3 |
| Slice number, worktree | no; work in the current tree | slice number; worktree optional | both |
| Completion check (`qa`) | none: tests, the ratchet and the user's read at G3 | once | once |
| `judge` (see [GATES.md](GATES.md)) | none | twice: spec + plan, then build | three times: spec, plan, build |
| `security-reviewer` | when the change touches input handling, auth, personal data, secrets or configuration | same | same |
| Change record | none; the commit message is the record | yes | yes |
| Ledger | one `task` event | slice events | slice events |

The direct track skips `qa` because a diff of a few lines can be read whole at G3. A review costs more than it finds there. G3 for a direct task is short: what changed and why, the diff, and the tests and ratchet result.

Ledger event for a direct task, in `docs/ledger/YYYY-MM-DD.jsonl`:

```json
{"event":"task","track":"direct","summary":"fix typo in checkout error message","files":["src/checkout.ts"],"approved_by":"<user>"}
```

## State the track

In phase 1, the orchestrator writes the track and the reason in one line, then starts:

```text
Track: direct – one-word copy fix in one file, no behaviour change.
```

The user can move a task to another track in either direction with one word. Record the override in the ledger. A request to go lighter never removes a high-risk approval or G3.

## Escalate when the task grows

If the work goes past the track's limits, stop and say so before you continue. This covers a third file, a second layer, a second reasonable reading, a high-risk point, or tests that show the bug is deeper than it looked. Move the task to the track it now fits: write the short spec for a fast-track, or open the full slice. Don't finish on the lighter track because the work has already started. Why: the track decides how much the user sees before the code exists, and a wrong track hides a big change behind a small approval.

## Examples

| Request | Track | Why |
|---|---|---|
| "Fix the typo 'Pasword' on the login page" | Direct | One word, one file, no behaviour change |
| "The free-shipping threshold should be 50, not 40" | Direct | One constant the user names, no ambiguity |
| "Back-to-back bookings are rejected as overlapping" | Direct or fast-track | A bug with clear expected behaviour. Direct if the fix is a line or two, fast-track if it needs new tests across several cases |
| "Add a 'remember me' checkbox to login" | Full slice | New behaviour that touches auth, a high-risk point |
| "Rename `total_cents` to `total` in the booking API response" | Full slice | A one-line diff, but it changes an API contract |
| "Bump `lodash` to the latest version" | Full slice | A dependency change is a high-risk point, whatever its size |
| "Let users export their bookings as CSV" | Full slice | New behaviour, a new file format, and several reasonable readings |

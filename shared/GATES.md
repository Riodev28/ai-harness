# Gates

A **gate** is a point where the user decides. The team stops, presents an artifact, and waits for an explicit approval. These are the stops to keep: no time or token budget, and no instruction to keep going, removes a gate. This file is shared by every agent. The orchestrator runs the gates, and nobody else may approve one.

Every approval is explicit and is recorded in the ledger (see [SLICES-AND-WORKTREES.md](SLICES-AND-WORKTREES.md)) with the user's name. Silence is not approval.

## The four gates

| Gate | Artifact | The user decides | Who presents it |
|---|---|---|---|
| **G1 Spec** | The functional analysis: scope, acceptance criteria in Given/When/Then, open questions | Whether the scope is right | orchestrator |
| **G2 Plan** | Files to touch, impact map (calls, database, APIs, jobs, external systems), risks, rollback, and the high-risk points below | Whether the plan may start. Approving it authorizes editing the listed files | orchestrator |
| **G3 Delivery** | Summary, tests run and pending, ratchet result, diff coverage, proposed commit message | Whether the slice is accepted. The orchestrator then runs the commit, which the user confirms in the permission prompt (see [GIT.md](GIT.md)). **Never skipped** | orchestrator |
| **G4 Legacy refactor** | A proposal for existing code the agents did not write: at most 1 script or 3 files, with the impact and characterization tests | Approve (work on a `refactor/` branch) or reject (it goes to the backlog) | qa |

## Tracks: direct and fast-track

Not every task needs every gate. Before writing a spec, the orchestrator sizes the task with [TASK-SIZING.md](TASK-SIZING.md):

- **Direct:** a small, unambiguous change with no new behaviour. It skips G1 and G2.
- **Fast-track:** a small change with clear acceptance. It approves G1 and G2 together.
- **Full slice:** everything else, which goes through every gate.

G3 and the separate approval for each high-risk point below are kept on every track. A high-risk point always makes the task a full slice.

## High-risk points

These need their own approval. Approving the plan in general does not cover them. Name each one in the G2 artifact.

- Database schema, charset or collation changes. An additive schema change is written as a migration that the developer runs.
- Installing, updating or removing a dependency (package, library, skill).
- Changing an API contract: REST, SOAP, XML, events, file formats.
- Security, permissions, credentials or secrets.
- Anything that touches production or a remote environment.
- Migrating the encoding of a file or database connection.

## Forbidden: no gate authorizes these

- Modifying or deleting database data, and running migrations or seeders. The agent drafts a **data-change proposal**, and the developer or DBA runs it outside the session.
- Force-push, history rewrites, and deploys or other changes to a remote environment. Commits, pushes, PRs and merges follow [GIT.md](GIT.md): free for docs and specs, confirmed by the user for code.
- Offensive security tests outside the project's declared scope, in production, or against third parties.

## Judge recommendation

The [judge](../agents/judge.md) agent is an optional, isolated read of a spec, plan or diff against a versioned rubric. The orchestrator calls it when that read is worth the cost: AI feature output that tests can't grade, a large or high-risk spec or plan, or when the user asks. It is not a step before every gate, because a review that repeats what the gate's own checks cover adds cost and no accuracy (see [HARNESS-DESIGN.md](HARNESS-DESIGN.md)).

- **Deterministic checks come first** (tests, coverage, ratchet). The judge assesses only what code cannot check.
- **The judge is advisory.** It recommends `pass` or `revise` and never approves, rejects or blocks a gate. When the user proceeds past a `revise`, the orchestrator notes it in the ledger.
- **It runs read-only, in an isolated context.** It receives the artifact and the rubric, never the producing agent's reasoning.
- **Every criterion cites `file:line`.** No evidence means no `pass`.
- **A judge-driven revision counts as a loop attempt** (see [LOOPS.md](LOOPS.md)).

## Scope change

When, after G2, an engineer needs to touch something the plan does not list, it stops, updates the plan, and asks for G2 again. It does not continue on the old approval.

## Enforcement

The `hooks/guard-bash.py` hook backs these rules with the permission system. It allows commits, pushes, PRs and merges of docs and specs, and asks for approval before the same commands with code, other state-changing git, installing or changing a dependency, publishing, deploying and changing infrastructure. It denies running migrations or seeders and SQL that deletes data, which no gate authorizes. The rest of this file is followed by the agents, and checked by the evals in `evals/`.

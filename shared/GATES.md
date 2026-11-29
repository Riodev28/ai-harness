# Gates

A **gate** is a point where the user decides. The team stops, presents an artifact, and waits for an explicit approval. This file is shared by every skill. The orchestrator runs the gates, and nobody else may approve one.

Every approval is explicit and is recorded in the ledger (see [SLICES-AND-WORKTREES.md](SLICES-AND-WORKTREES.md)) with the user's name. Silence is not approval.

## The four gates

| Gate | Artifact | The user decides | Who presents it |
|---|---|---|---|
| **G1 Spec** | The functional analysis: scope, acceptance criteria in Given/When/Then, open questions | Whether the scope is right | orchestrator |
| **G2 Plan** | Files to touch, impact map (calls, database, APIs, jobs, external systems), risks, rollback, and the high-risk points below | Whether the plan may start. Approving it authorizes editing the listed files | orchestrator |
| **G3 Delivery** | Summary, tests run and pending, ratchet result, diff coverage, proposed commit message | Whether the slice is accepted. The user then commits and pushes. **Never skipped** | orchestrator |
| **G4 Legacy refactor** | A proposal for existing code the agents did not write: at most 1 script or 3 files, with the impact and characterization tests | Approve (work on a `refactor/` branch) or reject (it goes to the backlog) | code-quality-engineer |

## Fast-track

A bugfix or hotfix of **fewer than 20 lines**, with no data impact and no high-risk point, approves G1 and G2 together. G3 is always kept.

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
- Commit, push, merge, tag, deploy, and any other change to a remote. The user owns git history.
- Offensive security tests outside the project's declared scope, in production, or against third parties.

## Judge recommendation

Before G1, G2 and G3, the [llm-judge](../skills/llm-judge/SKILL.md) skill scores the spec, plan or diff against a versioned rubric.

- **Deterministic checks run first** (tests, coverage, ratchet). The judge assesses only what code cannot check.
- **The judge is advisory.** It recommends `pass` or `revise` and never approves, rejects or blocks a gate. When the user proceeds past a `revise`, the orchestrator notes it in the ledger.
- **It runs read-only, in an isolated context.** It receives the artifact and the rubric, never the producing agent's reasoning.
- **Every criterion cites `file:line`.** No evidence means no `pass`.
- **A judge-driven revision counts as a loop iteration** (see [LOOPS.md](LOOPS.md)).

## Scope change

When, after G2, an engineer needs to touch something the plan does not list, it stops, updates the plan, and asks for G2 again. It does not continue on the old approval.

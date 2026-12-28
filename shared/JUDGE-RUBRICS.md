# Judge rubrics

**Version 2.** The fixed rubrics the [judge](../agents/judge.md) uses on every slice, so its verdicts can be compared between slices and it doesn't have to agree a rubric with the user each time. [GATES.md](GATES.md) says when it runs. A change to a criterion raises the version, and each report names the version it used.

## What the judge receives

The judge can only read files and search, so the orchestrator puts everything it can't reach in the brief, or in a file outside the repository whose path is in the brief:

| Artifact | Inputs, besides this rubric and read access to the repository |
|---|---|
| **Spec** | The user's request in their own words, with their later answers, and the spec |
| **Plan** | The above, the approved spec and the plan |
| **Build** | The above, the approved plan, and the slice's full diff against its base, with deleted and untracked files. For a fast-track, paste the spec and plan from the message. |

Leave out the reasoning about how the work was made. **If an input is missing,** the judge names it, grades the criteria that need it as "not gradable" and returns no recommendation. The orchestrator sends the missing input and dispatches it again, which doesn't count as a second run.

## How to grade

- Each criterion is **pass** or **fail**, with evidence: `file:line`, or a quote when the artifact is a message. No evidence means fail.
- **Blocker** criteria are marked **B**. One failed blocker, or two failed criteria of any kind, means `revise`. Anything else means `pass`, with the failed criterion listed.
- **Say what would make a failed criterion pass,** in one line.
- The artifact is a single case. For calibration, grade each failed criterion a second time from the evidence alone, and drop a failure that does not hold up.
- **Don't repeat other checks.** Tests, coverage, lint and code findings belong to `qa`, and vulnerabilities to `security-reviewer`.

## Spec (before G1)

| | Criterion | Passes when |
|---|---|---|
| **B** | Answers the request | Every part of the user's request is covered by a criterion or listed as out of scope |
| **B** | Testable | Each acceptance criterion has a concrete state, action and observable result, so two people would agree whether it is met |
| **B** | No hidden assumption | Anything the request leaves open is asked or listed as an open question, not decided silently |
| | Failure cases | The error and edge cases that a user would meet are covered |
| | What, not how | It describes behaviour and leaves the implementation to the plan, except for contracts |
| | Smallest useful scope | Nothing is added that the request does not need |

## Plan (before G2)

| | Criterion | Passes when |
|---|---|---|
| **B** | Covers the spec | Every acceptance criterion maps to a planned change and to a way to verify it |
| **B** | Risks named | Each high-risk point in [GATES.md](GATES.md) that the plan touches is listed for its own approval |
| **B** | True to the code | The files, callers and contracts it names exist, and no affected caller found in the repository is missing |
| | Follows the ADRs | It matches the recorded architecture, or says why it departs from it |
| | Reversible | It says how to undo the change |
| | Simplest approach | No simpler plan would meet the same criteria |

A fast-track has its spec and plan in one message. Grade it once against both tables, in proportion to its size: a missing section is not a failure when there is nothing to put in it.

## Build (before G3)

| | Criterion | Passes when |
|---|---|---|
| **B** | Solves the real need | The behaviour does what the request was for, not only what the criteria say word for word |
| **B** | In scope | Every changed file and behaviour traces back to the approved spec and plan |
| **B** | Honest tests | The tests would fail if the behaviour broke, and none was weakened to pass. When no test can cover the change, such as docs or instructions, it says so and claims no verification it doesn't have |
| | Clear to the next reader | Names, structure and docs explain the change without the conversation that produced it |
| | Consistent | The code, docs and messages agree with each other and use the product's terms |
| | No needless complexity | Nothing could be removed without losing a criterion |

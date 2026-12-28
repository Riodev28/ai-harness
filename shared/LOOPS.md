# Loops

A **loop** is one try-verify cycle on a slice. Every loop is **bounded**: two attempts per slice, then the team stops and escalates. This file is shared by every agent.

## The cycle

Verification runs **once, on the finished slice**, not after each phase. Building the slice includes any optimizing, refactoring or security fixes it needs. Then `qa` checks the finished diff against the completion criteria: the spec's acceptance criteria, the author's quality gate and [RATCHET.md](RATCHET.md). The result is **green** or **red**. A direct task (see [TASK-SIZING.md](TASK-SIZING.md)) has no `qa` check: its tests, the ratchet and the user's read of the diff at G3 cover it.

1. **Attempt 1:** on red, `qa` returns specific findings (`file:line`, the problem, the expected fix). Whoever owns each finding fixes it, and `qa` checks again.
2. **Attempt 2:** on red again, take a **different approach**, and check again.
3. **Escalate:** a third red stops the work. The orchestrator writes the escalation report and waits for the user.

Repeating the same fix is not an attempt. The user may grant more attempts. A `judge` `revise` on a spec or plan is not an attempt, because nothing is built yet. On the build, fixing its findings counts as an attempt, because `qa` checks the new diff; the judge itself does not run again. With no attempts left, the findings go to the user at G3 as open points.

Why this shape: a single check of finished work against clear criteria catches what per-phase reviews catch, at a fraction of the cost, and the retry limit stops a loop that is not converging (see [HARNESS-DESIGN.md](HARNESS-DESIGN.md)).

## Escalation report

- The real failing output, unedited.
- What each attempt tried, and why it failed.
- Hypotheses not yet verified, marked as such.
- Options, each with its risk, and a recommendation.

The user decides what happens next.

## Problems with the task or environment

A failure caused by the environment (a missing file, a bad credential, a tool that fails silently, a spec that contradicts the code) is not a loop attempt. Report it as a `problem` ledger event and tell the orchestrator, instead of working around it.

## Never weaken a test

Fix the implementation. A test may change only when it is demonstrably wrong, and the change is justified in the slice's decision log (`decision-log.md` next to the analysis).

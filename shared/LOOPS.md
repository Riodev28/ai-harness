# Loops

A **loop** is one try-verify cycle inside a phase. Every loop is **bounded**: two attempts per phase and per slice, then the team stops and escalates. This file is shared by every skill.

## The cycle

After each phase (test-first implementation, optimization, refactor, security), the code-quality-engineer verifies tests, diff coverage, lint, types, and that phase's security controls (see [RATCHET.md](RATCHET.md)). The verification is **green** or **red**.

1. **Attempt 1:** on red, diagnose the cause, fix it, and verify again.
2. **Attempt 2:** on red again, take a **different approach**, and verify again.
3. **Escalate:** a third red stops the engineer. It writes the escalation report and waits for the user.

Repeating the same fix is not an attempt. The user may explicitly grant more attempts.

## Escalation report

- The real failing output, unedited.
- What each attempt tried, and why it failed.
- Hypotheses not yet verified, marked as such.
- Options, each with its risk, and a recommendation.

The user decides what happens next.

## Never weaken a test

Fix the implementation. A test may change only when it is demonstrably wrong, and the change is justified in the slice's decision log (`decision-log.md` next to the analysis).

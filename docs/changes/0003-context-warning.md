# 0003 – Context warning

- **Date:** 2026-12-27
- **Author agent(s):** orchestrator
- **Verdict:** APPROVED
- **Product reference:** fast-track; the user approved the criteria below at G1 + G2 in the session (see the ledger)

## Summary
When a turn ends with the session's context past 200K tokens, Claude Code shows a message that suggests saving unfinished work and running `/clear`. A second, stronger message shows past 350K. It only shows a message and never blocks the session.

## Acceptance criteria
| Criterion | Met? | Where |
|---|---|---|
| Warns at 200K with the size, and suggests `/clear` | ✅ | `hooks/context-warning.py`, `LIMITS` and `main` |
| Second warning at 350K; a jump past both shows only that one | ✅ | `hooks/context-warning.py`, `main` |
| No repeats; warns again after the context shrinks and regrows | ✅ | `hooks/context-warning.py`, `swap_level` |
| Silent on a missing or unreadable transcript; never blocks | ✅ | `hooks/context-warning.py`, `entry_tokens` and `main` |
| Installed beside the guardrail hook, keeping the user's own hooks | ✅ | `install.sh`, hook registration |

## Changes
| File | Change |
|---|---|
| `hooks/context-warning.py` | New Stop hook |
| `hooks/test_context_warning.py` | Tests for the hook and its registration |
| `install.sh` | Registers both hooks, and replaces only entries in the exact form the harness writes |
| `README.md` | Documents the warning |

## Design notes
- **A script, not a prompt rule:** Claude can't reliably measure its own context. Hooks don't receive the current token count, so the script reads it from the transcript.
- **350K instead of the requested 500K:** the user chose this because Claude Code compacts at about 367K by default on 1M models, so a 500K warning would rarely show.
- **State:** one small file per warned session in `~/.cache/claude-harness/context-warning/`.

## Verification
- `python3 -m unittest discover -s hooks`: 38 tests, OK.
- Real transcripts: a 229K session warned, and a session compacted to 80K stayed silent, in about 0.05 s each.
- Live `claude -p` session with the limit lowered to 1K: it showed `Stop says: Context at 19K tokens: …` and the turn ended normally.
- No linter, type checker or coverage tool is available in this repository. In round 1, `qa` measured 44/44 lines of the hook with a stdlib tracer.

## Quality review (qa)
Round 2: APPROVED. Each round 1 code fix has a test that fails when the fix is reverted.

## Review rounds
### Round 1 — CHANGES REQUESTED
- **[major]** `install.sh`: a substring match removed user hooks with a similar name → match the exact form.
- **[minor]** The 350K re-arm was untested; a one-turn lag was undocumented; a deeply nested transcript line gave exit 1; a corrupt state file silenced the session.
- **[nit]** Untested usage shapes; two README gaps.

### Round 2 — APPROVED
- All resolved except the README `update.sh` paragraph, deferred below.
- **[nit]** Deeply nested stdin still gives exit 1. It does not block the session, and Claude Code writes that input itself.

## Risks and follow-ups
- The transcript format is internal to Claude Code. If it changes, the warning goes silent.
- A warning can come one turn late, and a long turn can pass a limit before it shows.
- The README's `update.sh` paragraph should name the context warning once the security-audit change that edits it lands.
- Proposed playbook lesson: an installer that replaces its own entries in a user's config matches the exact form it writes, not a substring.

## For the user
Look most closely at the hook registration in `install.sh`, which edits `settings.json`. `install.sh` and `README.md` also carry uncommitted security-audit edits, so only this slice's hunks are staged. Commit: `feat(hooks): warn when the session context passes 200K and 350K tokens`.

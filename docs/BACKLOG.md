# Backlog

Slices the user has asked for or agreed to, not started yet. Each one still goes through its own track and gates (see [TASK-SIZING.md](../shared/TASK-SIZING.md)). Remove an entry when its change record is written.

## 0007 – A judge rubric for each project that uses LLM-as-a-judge

- **Requested by:** the user, on 2026-12-28, when accepting slice 0006.
- **Goal:** a project whose product uses LLM-as-a-judge gets its own rubric, so the `judge` grades that project's AI output against the project's criteria. [JUDGE-RUBRICS.md](../shared/JUDGE-RUBRICS.md) only covers the harness's own spec, plan and build.
- **Why:** without a project rubric, the `judge` has to agree the criteria with the user each time, and its grades can't be compared between slices.
- **Questions for the spec (G1):**
  - Does "include llm-as-a-judge" mean projects whose product has AI output to grade, as assumed here, or every project that uses the harness?
  - Where does the rubric live in the project, and who approves a change to it?
  - When is it created: during onboarding, or at the first slice that produces AI output?
  - Is it used only by the `judge` agent, or also by the project's own automated evals?

## 0005 – Close the remaining gaps in the guard hook

- **Agreed by:** the user, on 2026-12-28, when accepting slice 0004.
- **Goal:** `hooks/guard-bash.py` asks before every deletion or merge, however the command is written.
- **Why:** a command in one of these forms can still run without the user's confirmation.
- **Scope:** the list under "Risks and follow-ups" in [0004-merge-cleanup.md](changes/0004-merge-cleanup.md).
- **Track:** full slice, because permissions are a high-risk point.

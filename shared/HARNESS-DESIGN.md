# Harness design

How this harness gives Claude structure without getting in its way. It follows Anthropic's playbook [Unhobbling agent harnesses](https://claude.dev/blog/unhobbling-agent-harnesses/) (December 2026). Read it before you add a rule, an agent or a check to the harness.

Each rule below adds structure only where it still pays for itself. Newer models check their own work, plan long tasks and delegate on their own, so a rule that patched an older model's gap now adds cost and no accuracy.

## Goals over steps

- **A brief gives the goal, the reason behind it and the completion criteria.** It does not script the steps. See the brief template in [FUNCTIONAL-ANALYSIS.md](FUNCTIONAL-ANALYSIS.md).
- **Prescribe an order only when the order matters.** The gates come in a fixed order because each one is the user's approval for the next phase. Inside a phase, the agent picks its own order.
- **Every rule says when it applies and why.** If no one can say why a rule exists, remove it.
- **Match the codebase.** Agents follow the surrounding code's naming, comment density and idioms, and need no fixed style rule for it.

## Verification: once, at the end, against criteria

- **Check finished work once, against clear completion criteria.** For a slice, the criteria are the spec's acceptance criteria, the author's quality gate and [RATCHET.md](RATCHET.md). `qa` runs this check after the build is done, not after each phase.
- **Send specific failures back, and limit retries** (see [LOOPS.md](LOOPS.md)).
- **Don't add verification rituals.** No "double-check your work", no reviewer after each phase or tool call, and no re-running checks CI already ran. Each of these raised cost in the playbook's tests and added no accuracy.
- **One exception, chosen by the user:** the advisory `judge` reads every slice's spec, plan and finished build before the user's gate (see [GATES.md](GATES.md)). The user wants an independent read before each decision and accepts the cost. It runs once per artifact and looks only at what `qa` and the tests can't check, so it doesn't open the door to other per-phase reviews. Use the evals to see what it costs and catches.
- **Don't script reasoning.** Don't ask an agent to think out loud, brainstorm in tags or write its reasoning before acting. The model's built-in thinking already does this. Ask for artifacts the reviewer needs instead (a design note in the hand-off, the evidence for a score).

## Effort

- **Set effort with the effort setting,** not with emphasis. Don't write IMPORTANT, MUST, CRITICAL, "be extra careful" or "hard guardrail" to make an agent work harder. Emphasis is an uncalibrated effort signal, and it makes agents over-check.
- **If work comes back shallow, raise the effort first.** Add an instruction only when higher effort doesn't fix it.

## Delegation

The playbook found that one agent using skills to manage its context often beats a fixed team of specialist subagents. So the harness has one main agent, the `orchestrator`. The know-how for doing the work (spec writing, planning, the engineers, optimizing, refactoring, pentesting, docs) lives in `skills/`, and the orchestrator loads those skills when the work calls for them.

**The only other agents are the reviews that must not share the producer's context:** `qa`, `security-reviewer` and `judge`. A review that has seen how the work was made inherits its blind spots, so these run in their own context and see only the artifact, its criteria and the repository. That is the one reason a role stays an agent in this harness.

The orchestrator builds each slice itself. It hands a slice to Claude Code's built-in `general-purpose` subagent only when independent slices run at the same time, each in its own worktree, and finishing sooner is worth the cost; the brief names the skills to load. A subagent loses the gate conversation, can't ask the user, and its permission prompts reach the user out of context, so speed is the only reason to pay for it. Conversations with the user, such as the `software-architect` interview and the spec's open questions, stay in the main session, because a subagent can't ask the user. Don't make delegation mandatory, and don't split work to mirror an org chart. A subagent that repeats the lookups its caller already did only adds cost, so pass on what you found.

## Tools

- **Prefer general tools with simple interfaces:** the shell, git read commands, the project's own build and test commands, SQL against a test database.
- **Keep a narrow tool only where it enforces a boundary** (read-only agents have no Edit tool) **or testing shows it helps.**

## Resource signals and stopping

- **Show the real budget.** When the user gives a time or token budget, put it in the brief. Say whether to finish fast or to use what's available. Don't set a budget smaller than the work; keep hard limits only as a backstop.
- **Stops to avoid:** stopping to ask permission for a step the approved plan already covers, stopping to report progress, and handing back half-done work with notes nobody will pick up.
- **Stops to keep:** every gate in [GATES.md](GATES.md), every high-risk point, every state-changing git command, and the escalation after the loop budget in [LOOPS.md](LOOPS.md). These are approvals the user owns, and no budget or instruction removes them.

## Problem reports

When the task or the environment is broken (a missing file, a bad credential, a tool that fails silently, a spec that contradicts the code), the agent reports it instead of working around it. It appends a `problem` event to the ledger (see [SLICES-AND-WORKTREES.md](SLICES-AND-WORKTREES.md)) and tells the orchestrator. Saved reports show which parts of the harness or the environment to fix.

## Keeping the harness current

- **Measure before and after.** When you change the harness, run the evals in [evals/](../evals/README.md) before and after (several runs per task), and compare the pass rate and the cost.
- **Audit after a model upgrade.** In Claude Code, run `/doctor prompt-audit` against the agents, the skills and `CLAUDE.md`. Remove rules the new model no longer needs, and retire quality-playbook lessons that no longer come up.

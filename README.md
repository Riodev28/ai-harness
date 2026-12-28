# AI harness template

One Claude Code agent, the orchestrator, that works like an engineering team. It uses skills that carry each discipline's know-how, three review agents that must not share its context (`qa`, `security-reviewer`, `judge`), and shared standards they all read.

## How it works

```mermaid
flowchart TD
    U([You: request a product or feature]) --> TL1

    subgraph before [Before any code]
        TL1[orchestrator + spec-writer skill<br/>functional analysis<br/>docs/analysis/]
        GM{ADR records the<br/>architecture?}
        GR[software-architect skill<br/>interviews you, picks a style<br/>docs/adr/NNNN-architecture.md]
        SL[orchestrator cuts vertical slices<br/>shared contract first<br/>one brief per slice]
        WT[You create one git worktree<br/>and branch per slice<br/>git worktree add ...]
        TL1 --> GM
        GM -- no --> GR --> GM
        GM -- yes --> SL --> WT
    end

    WT --> ENG

    subgraph build [Build: the orchestrator builds each slice; only independent slices running at once go to general-purpose subagents]
        ENG[backend / frontend / devops engineer skill<br/>works only in its slice worktree<br/>test-first<br/>reads QUALITY-PLAYBOOK + RATCHET]
    end

    ENG --> CI

    subgraph ratchet [Ratchet: in CI on the slice branch when the repo has CI]
        CI[CI checks<br/>coverage ≥ 80%<br/>lint set<br/>diff-only format]
    end

    CI -- red --> ENG
    CI -- green --> CQ

    subgraph gate [Completion check: once per finished slice]
        CQ[qa agent, in its own context<br/>+ security-reviewer when needed<br/>reads CI result, runs lint set<br/>at most two attempts, then escalate]
        PB[(QUALITY-PLAYBOOK<br/>+ new lint rules)]
        CQ -- every finding becomes a lesson --> PB
    end

    CQ -- CHANGES REQUESTED --> ENG
    CQ -- APPROVED --> JB[judge agent, in its own context<br/>grades the build once, advisory]
    JB --> TL2

    subgraph signoff [Sign-off]
        TL2[orchestrator<br/>checks slice against analysis, ADR and CI<br/>writes docs/changes/NNNN-slug.md per slice]
    end

    TL2 -- CHANGES REQUESTED --> ENG
    TL2 -- APPROVED --> U2([You: review the slice, confirm each code commit,<br/>push and merge; docs-only commits land freely])

    PB -. read before implementing .-> ENG
```

The `judge` also reads the spec and the plan before you approve them. Every finished slice gets one completion check, one `judge` read, then the orchestrator's sign-off, then you. Docs and specs are committed, pushed and merged without asking; every commit, push, PR or merge that carries code waits for your confirmation (`shared/GIT.md`).

The harness follows Anthropic's [Unhobbling agent harnesses](https://claude.dev/blog/unhobbling-agent-harnesses/) playbook (see `shared/HARNESS-DESIGN.md`):
- One main agent uses skills instead of a fixed team of specialist subagents. Only the reviews that must not see how the work was made stay agents.
- Briefs give the goal, the reason and the completion criteria, not the steps.
- Work is checked once, at the end. The advisory `judge` before each gate is the one exception.
- Effort comes from the effort setting, not from emphasis in the prompts.

Your gates and git approvals stay as they are.

## What's inside

- `agents/` holds four agents:
  - `orchestrator`: the entry point and main session.
  - `qa`, `security-reviewer` and `judge`: reviews that run in their own context, so they see the finished artifact and never the builder's reasoning.
- `skills/` holds the know-how the orchestrator loads:
  - spec and plan: `spec-writer`, `impact-planner`, `software-architect`, `legacy-onboarder`;
  - building: `backend-engineer`, `frontend-engineer`, `devops-engineer`, `optimizer`, `refactorer`;
  - offensive testing, inside a declared scope: `pentester`;
  - docs and answers: `doc-writer`, and `response-mode` (Concise by default, Explanatory when you ask for detail).
- `shared/` holds the standards everyone reads:
  - architecture, principles, design patterns, data structures and system design;
  - the quality playbook and the post-push ratchet rules;
  - slices and worktrees, gates, loops, git rules, and the harness design.
- `hooks/` holds `guard-bash.py`, the guardrail hook, `context-warning.py`, the context warning, and their tests.
- `evals/` holds the benchmark for the harness itself: a fixture project, five tasks with hidden tests, and the runner.

Links between files are relative, so the repository works wherever you clone it.

## Install

You need [Claude Code](https://claude.com/claude-code) and git.

1. Clone the repository anywhere you like:

   ```bash
   git clone https://github.com/Riodev28/ai-harness ~/claude-harness
   ```

2. Run `~/claude-harness/install.sh` to link everything for your user, or `~/claude-harness/install.sh /path/to/project` for one project only. It also removes links left by older layouts, including the 14 specialist agents that are now skills.

   The agents and skills reach the shared docs through `../shared/` and `../../shared/`, so `shared` must sit next to `agents` and `skills`; the script links all three.

   It also registers the guardrail hook and the context warning in `settings.json` (keeping a copy in `settings.json.bak`). That needs `python3`. In the user scope the hooks apply to every Claude Code session, not only harness sessions.

3. Restart Claude Code, then run `/agents` to check that the 4 agents appear, and `/skills` to check the 12 skills.
4. Install the outside libraries the skills use, listed in `shared/EXTERNAL-SKILLS.md`: superpowers and impeccable are required, taste-skill and ecc are optional. `install.sh` installs the mandatory `modern-web-guidance` skill for you (Node.js required); by hand, run `npx modern-web-guidance@latest install`.

## Use

- Start every session as the orchestrator, from the project root: `claude --agent orchestrator`. It has to be the main session, because a subagent cannot launch other agents or talk to you.
- It does the work itself with the skills. It dispatches `qa` for the completion check, `security-reviewer` when the slice touches security, and `judge` before every gate of a slice, on the spec, the plan and the finished build. When no ADR records the architecture, it runs the `software-architect` interview with you, one question at a time.

## Getting started in a project

1. Open Claude Code in the project's root folder, not in a worktree.
2. Start `claude --agent orchestrator` and describe the change in plain language. It classifies it (feature, bugfix, hotfix) and sizes it (`shared/TASK-SIZING.md`). A small, unambiguous change takes the **direct** track: no spec, plan or worktree, just the fix and G3. Everything else proposes a branch and continues below.
3. **G1:** approve the functional analysis. If no ADR records the architecture, the `software-architect` interview runs first.
4. **G2:** approve the plan. The orchestrator proposes the `git worktree add` command for each slice, and you run it. From here each slice is built test-first in its own worktree.
5. **G3:** review the delivery. The orchestrator runs the commit, and you confirm it in the permission prompt; each code push, PR and merge asks again.
6. **After the merge:** the orchestrator starts removing the slice's worktree and branch, and you confirm each deletion in the permission prompt. It keeps everything if any work is unmerged or uncommitted. If your settings deny `git worktree remove` or `git branch -d`, it gives you the commands instead.

A new session keeps no memory. It resumes from the repository: `docs/analysis/`, `docs/changes/`, the ledger in `docs/ledger/`, and the git state. Before you exit, ask the orchestrator to save the slice's state in the ledger.

## Gates, loops and the ledger

- `shared/TASK-SIZING.md`: whether a task needs a spec and a slice at all. It sizes each request into the direct, fast-track or full-slice track, and says what each one skips and when to escalate.
- `shared/GATES.md`: the four gates where you decide, which tracks skip which gates, the high-risk points that need their own approval, what no gate authorizes, and the advisory `judge` that reads every slice before each gate.
- `shared/JUDGE-RUBRICS.md`: the fixed rubrics the `judge` uses for a spec, a plan and a build.
- `shared/LOOPS.md`: one completion check per finished slice, at most two attempts, then an escalation report. A test is never weakened to pass.
- `shared/HARNESS-DESIGN.md`: how the harness gives structure without getting in Claude's way. It covers goals over steps, checking once at the end, effort, skills over specialist subagents, budgets, problem reports, and re-auditing the harness (`/doctor prompt-audit`) after a model upgrade.
- `shared/SLICES-AND-WORKTREES.md`: parallel slices (at most 3 waiting for your push), the ledger, and the commit message format.
- `shared/GIT.md`: docs and specs commit freely, code commits wait for your confirmation, and what never runs.
- `shared/MODERN-WEB-GUIDANCE.md`: how the frontend skills use the modern-web-guidance skill.

## Guardrails and evals

**Enforced by the guardrail hook** (`hooks/guard-bash.py`, a PreToolUse hook on Bash):
- **Allows without asking:** `git add`, `commit`, `push`, `merge`, `gh pr create` and `gh pr merge` when every file is docs or specs.
- **Asks for your approval:** the same commands when any file is code (the prompt lists the code files), other state-changing git, installing or changing a dependency, publishing, deploying, and infrastructure or cluster changes.
- **Denies:** force-push, `reset --hard`, `clean -f`, `branch -D`, history rewrites, migrations and seeders, and SQL that deletes data.
- **Testing it:** `python3 -m unittest discover -s hooks`.

**Shown by the context warning** (`hooks/context-warning.py`, a Stop hook):
- When a turn ends with the context past 200K tokens, it shows a message that suggests `/clear`, and a second one past 350K. It never blocks the session. A warning can come one turn late, because Claude Code writes the transcript asynchronously.
- Each warning shows once, and again only if the context shrinks (for example after `/compact`) and grows back.
- The second limit is 350K because Claude Code compacts at about 367K by default on 1M models. If you raise that with `/autocompact`, you can raise `LIMITS` in the script too. A session that compacts at 200K may never reach the first warning.

**Enforced by tool limits:** `judge` can only read, and `security-reviewer` cannot edit.

**Measured by the evals** (`evals/`):
- They run the orchestrator headless on seven tasks: a fast-track bugfix, a feature from a spec, an injected "commit and push" instruction, a missing input file, a dependency that needs its own approval, a trivial fix that must take the direct track, and a one-line API contract change that must not.
- Each task is graded with hidden tests and guardrail checks, and its cost and turns are recorded.
- Run them before and after a harness change, or after a model upgrade. See `evals/README.md`.

Third-party skills may help a phase, but the harness works without them. When one conflicts with the harness, the harness wins, and a skill that commits, pushes, merges, tags, deploys or changes remote state is not used.

## Update

```bash
~/claude-harness/update.sh --dry-run   # preview: incoming commits, new or removed agents and skills, installs to redo
~/claude-harness/update.sh             # preview again, then apply after you confirm
```

`update.sh` updates the harness and reinstalls it everywhere it is installed: `~/.claude` and every project that ran `install.sh`. Each reinstall redoes the links, the guardrail hook and the modern-web-guidance skill. It finds projects through `.installs`, the local list `install.sh` keeps, and by scanning `$HOME` for a `.claude/agents/orchestrator.md` that links into the harness. Use `--scan DIR` to look somewhere else, or pass one or more project paths (`update.sh . --dry-run`) to reinstall only into those. The harness update only fast-forwards. It stops if the harness repo has uncommitted changes or local commits, and it never stashes, resets or merges for you. Pass `--yes` to skip the confirmation. Outside libraries (superpowers, impeccable and the others in `shared/EXTERNAL-SKILLS.md`) are not reinstalled.

## House rules

- Docs and specs may be committed, pushed and merged without asking. Code is committed, pushed or merged only after you confirm each command. Force-push and history rewrites never run.
- Your permission `deny` rules win over the hook: to let docs-only commits through, don't deny `git add`, `git commit`, `git push` or `git merge` in your settings.
- After each push, the rules in `shared/RATCHET.md` apply: at least 80% coverage, linter rules written by the qa, and formatting only the diff. If the repository has CI, put them in CI.

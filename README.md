# AI harness template

A team of Claude Code subagents, led by an orchestrator, that works like an engineering team, plus the shared standards they read.

## How the team works

```mermaid
flowchart TD
    U([You: request a product or feature]) --> TL1

    subgraph before [Before any code]
        TL1[orchestrator<br/>functional analysis<br/>docs/analysis/]
        GM{ADR records the<br/>architecture?}
        GR[software-architect<br/>interviews you, picks a style<br/>docs/adr/NNNN-architecture.md]
        SL[orchestrator cuts vertical slices<br/>shared contract first<br/>one brief per slice]
        WT[You create one git worktree<br/>and branch per slice<br/>git worktree add ...]
        TL1 --> GM
        GM -- no --> GR --> GM
        GM -- yes --> SL --> WT
    end

    WT --> ENG

    subgraph build [Build: one slice per worktree, in parallel when independent]
        ENG[backend / frontend / devops engineer<br/>works only in its slice worktree<br/>small steps, test-first<br/>reads QUALITY-PLAYBOOK + RATCHET]
    end

    ENG --> CI

    subgraph ratchet [Ratchet: in CI on the slice branch when the repo has CI]
        CI[CI checks<br/>coverage ≥ 80%<br/>lint set<br/>diff-only format]
    end

    CI -- red --> ENG
    CI -- green --> CQ

    subgraph gate [Quality gate]
        CQ[qa<br/>reviews one slice at a time<br/>reads CI result, runs lint set<br/>refactors without changing behaviour]
        PB[(QUALITY-PLAYBOOK<br/>+ new lint rules)]
        CQ -- every finding becomes a lesson --> PB
    end

    CQ -- CHANGES REQUESTED --> ENG
    CQ -- APPROVED --> TL2

    subgraph signoff [Sign-off]
        TL2[orchestrator<br/>checks slice against analysis, ADR and CI<br/>writes docs/changes/NNNN-slug.md per slice]
    end

    TL2 -- CHANGES REQUESTED --> ENG
    TL2 -- APPROVED --> U2([You: review, commit, merge slices<br/>in dependency order, remove worktree])

    PB -. read before implementing .-> ENG
```

Every change goes engineer → qa → orchestrator → you. You own git history: the agents never commit or push.

## What's inside

- `agents/` holds the 15 subagents: `orchestrator` (entry point), `spec-writer`, `impact-planner`, `software-architect`, `backend-engineer`, `frontend-engineer`, `qa`, `judge`, `optimizer`, `refactorer`, `security-reviewer`, `pentester`, `doc-writer`, `devops-engineer` and `legacy-onboarder`.
- `skills/` holds `response-mode` (Concise by default, Explanatory when you ask for detail).
- `shared/` holds the standards every role reads: architecture, principles, design patterns, data structures, system design, the quality playbook, the post-push ratchet rules, and how work is cut into slices and worktrees.

Links between files are relative, so the repository works wherever you clone it.

## Install

You need [Claude Code](https://claude.com/claude-code) and git.

1. Clone the repository anywhere you like:

   ```bash
   git clone https://github.com/Riodev28/ai-harness ~/claude-harness
   ```

2. Run `~/claude-harness/install.sh` to link everything for your user, or `~/claude-harness/install.sh /path/to/project` for one project only. It also removes links left by older layouts. To use the agents in one project only, pass that project's path.

   The agents reach the shared docs through `../shared/`, so `shared` must sit next to `agents` and `skills`; the script links all three.

3. Restart Claude Code, then run `/agents` to check that the 15 agents appear.
4. Install the outside libraries the agents use, listed in `shared/EXTERNAL-SKILLS.md`: superpowers and impeccable are required, taste-skill and ecc are optional.

## Use

- Start every session as the orchestrator, from the project root: `claude --agent orchestrator`. It has to be the main session, because a subagent cannot launch other agents.
- It dispatches the other agents itself. When no ADR records the architecture, it dispatches `software-architect` and relays that agent's questions to you one at a time.

## Getting started in a project

1. Open Claude Code in the project's root folder, not in a worktree.
2. Start `claude --agent orchestrator` and describe the change in plain language. It classifies it (feature, bugfix, hotfix) and proposes a branch.
3. **G1:** approve the functional analysis. If no ADR records the architecture, `software-architect` runs first.
4. **G2:** approve the plan. The orchestrator proposes the `git worktree add` command for each slice, and you run it. From here the engineers work test-first in their own worktree.
5. **G3:** review the delivery, then commit and push yourself. The orchestrator proposes the commit message.
6. Close the slice: remove its worktree and branch.

A new session keeps no memory. It resumes from the repository: `docs/analysis/`, `docs/changes/`, the ledger in `docs/ledger/`, and the git state. Before you exit, ask the orchestrator to save the slice's state in the ledger.

## Gates, loops and the ledger

- `shared/GATES.md`: the four gates where you decide, the fast-track for tiny fixes, the high-risk points that need their own approval, what no gate authorizes, and the advisory `judge`.
- `shared/LOOPS.md`: at most two attempts per phase, then an escalation report. A test is never weakened to pass.
- `shared/SLICES-AND-WORKTREES.md`: parallel slices (at most 3 waiting for your push), the ledger, and the commit message format.
- `shared/MODERN-WEB-GUIDANCE.md`: how the frontend role uses the modern-web-guidance skill.

Third-party skills may help a phase, but the harness works without them. When one conflicts with the harness, the harness wins, and a skill that commits, pushes, merges, tags, deploys or changes remote state is not used.

## Update

```bash
cd ~/claude-harness && git pull
```

Symlinked skills pick up the changes.

## House rules

- You own git history. The skills may run read-only git, and never commit or push for you.
- After each push, the rules in `shared/RATCHET.md` apply: at least 80% coverage, linter rules written by the qa, and formatting only the diff. If the repository has CI, put them in CI.

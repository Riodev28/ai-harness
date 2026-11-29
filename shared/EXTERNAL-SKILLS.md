# External skills

The agents use four outside skill libraries, installed as Claude Code plugins. They improve each phase, and the harness still works without them. When a skill conflicts with the harness, **the harness wins**.

## Libraries

| Library | Plugin | Used for |
|---|---|---|
| **superpowers** | `superpowers` | Process: brainstorming, plans, test-first, debugging, verification, review |
| **impeccable** | skill `impeccable` | Frontend design, critique, polish and design systems |
| **taste-skill** | `taste-skill@taste-skill` | Frontend visual taste: hierarchy, spacing, typography, restraint |
| **ecc** (everything-claude-code) | `ecc@ecc` | Backend, frontend, security, docker and verification patterns |

Install the last two with:

```bash
claude plugin marketplace add Leonxlnx/taste-skill && claude plugin install taste-skill@taste-skill
claude plugin marketplace add https://github.com/affaan-m/ECC && claude plugin install ecc@ecc
```

A `skills:` entry that names a missing skill fails, so install a library before you name its skills in an agent.

## Which agent uses what

| Agent | superpowers | ecc | other |
|---|---|---|---|
| `orchestrator` | dispatching-parallel-agents, receiving-code-review | | |
| `spec-writer` | brainstorming | | |
| `impact-planner` | writing-plans | | |
| `backend-engineer` | test-driven-development, systematic-debugging, verification-before-completion | backend-patterns, api-design | |
| `frontend-engineer` | test-driven-development, systematic-debugging, verification-before-completion | frontend-patterns, e2e-testing | impeccable, taste-skill |
| `devops-engineer` | systematic-debugging, verification-before-completion | docker-patterns | |
| `optimizer` | systematic-debugging, verification-before-completion | | |
| `refactorer` | test-driven-development, verification-before-completion | | |
| `qa` | verification-before-completion, requesting-code-review | verification-loop | |
| `security-reviewer` | | security-review | |

## Never used

A skill, command or hook that commits, pushes, merges, tags, deploys, creates worktrees or changes remote state is not used, because the user owns git history and approves worktrees at G2. That rules out superpowers' `finishing-a-development-branch` and `using-git-worktrees`, ecc's `deployment-patterns` actions, and any ecc command that does the same.

ecc also installs its own hooks, agents and commands for the whole user scope. Review them with `/plugin` and `/hooks`, and disable any that conflict with the gates in [GATES.md](GATES.md).

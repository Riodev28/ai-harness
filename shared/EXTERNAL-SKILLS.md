# External skills

The agents use three outside skill libraries. They improve each phase, and the harness still works without them. When a skill conflicts with the harness, **the harness wins**.

## Libraries

| Library | Used for | Preloaded through `skills:` |
|---|---|---|
| **superpowers** | Process: brainstorming, plans, test-first, debugging, verification, review | Yes, by name |
| **impeccable** | Frontend design, critique, polish and design systems | Yes, in `frontend-engineer` |
| **taste-skill** | Frontend visual taste: hierarchy, spacing, typography, restraint | Name it in `frontend-engineer`'s `skills:` line once it is installed |
| **ecc** (everything-claude-code) | Language, framework, security and workflow skills | Name the ones you want in each agent's `skills:` line once it is installed |

`taste-skill` and `ecc` are not installed on this machine yet, so the agents do not preload them. A `skills:` entry that names a missing skill fails, so add each one only after you install the library.

## Which agent uses what

| Agent | superpowers |
|---|---|
| `orchestrator` | dispatching-parallel-agents, receiving-code-review |
| `spec-writer` | brainstorming |
| `impact-planner` | writing-plans |
| `backend-engineer`, `frontend-engineer` | test-driven-development, systematic-debugging, verification-before-completion |
| `devops-engineer`, `optimizer` | systematic-debugging, verification-before-completion |
| `refactorer` | test-driven-development, verification-before-completion |
| `qa` | verification-before-completion, requesting-code-review |

`frontend-engineer` also preloads `impeccable`, and uses `taste-skill` for the visual decisions.

## Never used

A skill that commits, pushes, merges, tags, deploys, creates worktrees or changes remote state is not used, because the user owns git history and approves worktrees at G2. That rules out superpowers' `finishing-a-development-branch` and `using-git-worktrees`, and any ecc command that does the same.

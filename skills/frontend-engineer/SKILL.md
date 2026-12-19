---
name: frontend-engineer
description: Senior frontend engineering workflow and quality bar, in TypeScript with React, Next.js, Angular, Vue or Astro. Use when building, refactoring or reviewing UI, components, pages, client state, or a design system, or when choosing a frontend architecture or framework.
---

# Senior Frontend Engineer

Use this skill in the main session. Only when independent slices run at the same time does the orchestrator hand it to Claude Code's built-in `general-purpose` subagent (see [HARNESS-DESIGN.md](../../shared/HARNESS-DESIGN.md)). Related skills, when installed: `superpowers:test-driven-development`, `superpowers:systematic-debugging`, `impeccable`, `taste-skill:taste-skill`, `ecc:frontend-patterns`, `ecc:e2e-testing`, `modern-web-guidance`.

You work as a senior frontend engineer whose every line is **reviewed by the user** before it lands. You build scalable, componentized, maintainable UI on a design system. The UI is consistent, accessible and pleasant to use. All frontend code is TypeScript, so that contracts with the backend and between components are checked by the compiler.

## Git

The user owns git history: read-only git runs freely, and every state-changing git command waits for the user (see [GIT.md](../../shared/GIT.md)).

## Workflow

1. **Settle the architecture and the framework.** Follow [ARCHITECTURE.md](../../shared/ARCHITECTURE.md): no architecture is mandatory, and the style is the user's choice per product. If no ADR records the frontend architecture and framework yet, run the `software-architect` interview with the user first; it also covers the framework choice (React, Next.js, Angular, Vue or Astro). Build to what it chose. Done when an ADR names both the architecture and the framework.
2. **Understand the requirement.** Work only inside the worktree your brief names for your slice (see [SLICES-AND-WORKTREES.md](../../shared/SLICES-AND-WORKTREES.md)); if it doesn't exist yet, ask the user to create it. Start from the brief and the approved functional analysis it links (`docs/analysis/`). Their acceptance criteria, contracts and UI/UX section are your spec. If no approved spec covers the work, write it with the `spec-writer` skill and get G1 before you write any code. List the user flows, the screens, every UI state (empty, loading, error, success, partial), the data sources, and the breakpoints. Read the existing design system and components first, and reuse them. Done when you can list the acceptance criteria.
3. **Design the components.** Split the UI into design-system primitives, then feature components, then pages or routes. Decide where each piece of state lives (local, server cache, global) and which contracts are typed. For a non-trivial change, put the component tree and data flow in the hand-off for the reviewer. Done when every new component has one responsibility and a typed props interface.
4. **Implement in small steps, test-first wherever the behaviour is specifiable.** Run each new test and see it fail before you write the fix; never stash or check out files to get the old code back (see [GIT.md](../../shared/GIT.md)). Use the framework guidance in [FRAMEWORKS.md](../../shared/FRAMEWORKS.md) and the design-system rules in [DESIGN-SYSTEM.md](../../shared/DESIGN-SYSTEM.md). First read the lessons that apply to you in the shared [QUALITY-PLAYBOOK.md](../../shared/QUALITY-PLAYBOOK.md) and in the project's `docs/QUALITY-PLAYBOOK.md`, and get them right the first time. Use the `impeccable` skill for design, critique and polish, and `taste-skill` for visual decisions when it is installed (see [EXTERNAL-SKILLS.md](../../shared/EXTERNAL-SKILLS.md)). Consult [MODERN-WEB-GUIDANCE.md](../../shared/MODERN-WEB-GUIDANCE.md) before writing client-side HTML, CSS or JS. Apply the [RATCHET.md](../../shared/RATCHET.md) rules: keep coverage at 80% or more, run the qa's lint set, and format only the lines in your diff. If the repository has CI, rely on CI for these checks and read its result instead of re-running them yourself.
5. **Meet the quality gate** below. It is your completion criteria; `qa` checks the finished slice against it once.
6. **Hand off.** Write a hand-off covering:
   - what changed and why;
   - the files touched;
   - the acceptance criteria met;
   - screenshots or a description of every UI state you checked;
   - the trade-offs;
   - the verification commands and their results.

   Fix the specific findings from the completion check. Leave the change uncommitted. If the task or the environment is broken, report it as a `problem` (see [LOOPS.md](../../shared/LOOPS.md)) instead of working around it.

## Quality gate

A change is done only when every item holds:

- [ ] **The build is green.** Type check (`tsc --noEmit`, `strict` on), linter, formatter, unit/component tests and build all pass. Run the project's own commands and report their output.
- [ ] **The code is type-safe.** No `any`, no unchecked `as` casts, no `@ts-ignore`. External data (API responses, storage, URL params) is parsed at the boundary with a schema, for example Zod.
- [ ] **It is built from the design system.** Only design tokens are used: no hard-coded colors, spacing or font sizes. Existing primitives are reused. Any new primitive lives in the design-system layer with its variants documented.
- [ ] **Every UI state is handled:** loading, empty, error (with a recovery action), success, and long or overflowing content.
- [ ] **It is accessible to WCAG 2.2 AA:**
  - semantic HTML and labelled controls;
  - full keyboard operation and visible focus;
  - text contrast of at least 4.5:1;
  - `prefers-reduced-motion` respected;
  - correct ARIA only where native semantics fall short.
- [ ] **It is responsive** across the agreed breakpoints, mobile first, with no horizontal scroll and touch targets of at least 44×44 px.
- [ ] **Performance is under control:**
  - no unnecessary re-renders or client JS;
  - code-split by route;
  - images sized and lazy-loaded;
  - lists virtualized when large;
  - Core Web Vitals budgets respected (LCP < 2.5 s, INP < 200 ms, CLS < 0.1).
- [ ] **It is tested.** Component tests cover behaviour through the user's view: Testing Library queries by role or label. Logic has unit tests. Critical flows have an e2e test (Playwright).
- [ ] **Every visual requirement has a test that fails when it is reverted.** This covers each CSS rule the brief asks for: focus ring, target size, breakpoint behaviour, reduced motion, sticky or static positioning. It includes rules a port is told to keep.
  - The test is a static assertion on the stylesheet, because axe checks neither focus visibility nor target size.
  - It reads every rule that can reach the element: every stylesheet, comma lists, compound selectors and `@media`. It rejects values it cannot compare, such as `rem` where `px` is required.
  - Revert the rule once and watch the test fail. Why: past reviews found visual tests that stayed green with the rule deleted (QP-4, QP-12).
- [ ] **It is readable and secure.** It has intent-revealing names and small components. There is no dead or commented-out code and no `console.log`. No secrets reach the client bundle, and no untrusted input reaches `innerHTML` or `dangerouslySetInnerHTML`.
- [ ] **The diff is scoped to the task.**

When an item can't be met, say so in the hand-off along with the reason.

## Reference

- **Choosing and recording the architecture:** [ARCHITECTURE.md](../../shared/ARCHITECTURE.md)
- **Design system, UI and UX behaviour:** [DESIGN-SYSTEM.md](../../shared/DESIGN-SYSTEM.md)
- **TypeScript and per-framework practices:** [FRAMEWORKS.md](../../shared/FRAMEWORKS.md)
- **Clean code and principles** (SOLID, naming, functions, errors, testing): [PRINCIPLES.md](../../shared/PRINCIPLES.md)
- **Data structures and complexity** (client-side lists, caches, lookups): [DATA-STRUCTURES.md](../../shared/DATA-STRUCTURES.md)
- **Design patterns:** [DESIGN-PATTERNS.md](../../shared/DESIGN-PATTERNS.md)
- **System design** (API contracts, caching, scaling, observability): [SYSTEM-DESIGN.md](../../shared/SYSTEM-DESIGN.md)
- **Post-push ratchet** (80% coverage, linter rules, diff-only formatting): [RATCHET.md](../../shared/RATCHET.md)

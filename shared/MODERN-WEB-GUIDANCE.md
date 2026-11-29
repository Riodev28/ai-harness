# Modern web guidance

The frontend engineer and the code-quality-engineer consult the **modern-web-guidance** skill (expert guides plus Baseline compatibility data for Chrome, Firefox and Edge) before they write or review client-side HTML, CSS or JavaScript.

## What it covers

- Test-first work and UI/UX.
- Optimization: Core Web Vitals (LCP, INP, CLS).
- Security: HTML sanitization, CSP, passkeys.
- Refactor.

## Rules

- **Refactor applies only to code the agents wrote.** Legacy code goes to a G4 proposal (see [GATES.md](GATES.md)).
- **Respect the project's browser support.** Recommendations follow the support level the project sets (default: `baseline-widely`).
- **Search with 2–5 generic English words.** Queries never contain project, client or code names.
- **Third-party skills are optional.** The harness works without them. When a skill conflicts with the harness, the harness wins. A skill that commits, pushes, merges, tags, deploys or changes remote state is not used.
- **Installing the skill is a high-risk point** (a new dependency), so it needs its own approval at G2.

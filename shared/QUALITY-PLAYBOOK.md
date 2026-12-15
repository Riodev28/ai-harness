# Quality playbook

These are lessons learned from code-quality reviews, so that the engineers get it right the first time. **Every engineer skill reads this file before implementing.** Only the `qa` agent edits it, following the rules in [qa.md](../agents/qa.md): one lesson per pattern, phrased as the target behaviour, at most about 30 active lessons, with mature lessons promoted into the standards and quiet ones retired. Lessons specific to one project live in that project's `docs/QUALITY-PLAYBOOK.md`.

## Lesson format

```markdown
### QP-NNN <Rule, stated as the target behaviour>
- **Applies to:** backend | frontend | devops | all
- **Seen:** N   **Last seen:** YYYY-MM-DD
- **Why:** <the cost of getting it wrong>
- **Instead of:** <short snippet or description>
- **Do:** <short snippet or description>
```

## Active lessons

### QP-001 Make test doubles and seed data unable to satisfy the assertion by themselves
- **Applies to:** all
- **Seen:** 1   **Last seen:** 2026-11-29 (ivan-web S-0: three mutants survived in locale-parity and keep-alive)
- **Why:** if the fake already contains the expected text, or the seed never reaches the branch, the test stays green when the code under test is deleted. Only a mutation run shows it.
- **Instead of:** a fake `readText` that throws `ENOENT ... '${path}'` while the test asserts the error names the path; a seed `"admin": {}` to prove admin keys are ignored; never asserting the `signal` that the spec requires.
- **Do:** a fake that throws `new Error('ENOENT')`; a seed `"admin": { "bookings": { "title": "Reservas" } }` present in only one locale; `expect(call.init?.signal).toBeInstanceOf(AbortSignal)`. Revert each rule once and watch its test fail.

### QP-002 Put every TypeScript file, tests included, in a project that `tsc -b` checks
- **Applies to:** all
- **Seen:** 1   **Last seen:** 2026-11-29 (ivan-web S-0: `packages/contracts/src/*.test.ts` excluded from the package tsconfig and in no other project)
- **Why:** Vitest strips types without checking them, so a test file in no tsconfig is never typechecked, and typed ESLint fails on it with "was not found by the project service".
- **Instead of:** `"exclude": ["src/**/*.test.ts"]` in the build tsconfig and nothing else.
- **Do:** keep the build tsconfig emit-only for `src`, and add a referenced `noEmit` test project (or include the tests in an existing checked project) so `tsc -b` covers them. Linter check: typed lint with `projectService` and no `allowDefaultProject` reports the orphan file.

## Promoted

<Lessons moved into a standard. Each entry is one line: `QP-NNN → <file / quality-gate item>`, date.>

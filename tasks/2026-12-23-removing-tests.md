# Removing the tests the measurement named

## Status: Done
Started: 2026-12-23 12:41 CST · Updated: 2026-12-23 20:57 CST
300 tests are out, on `claude/brave-herschel-d900a4` from `main` at `8ec8798`. The orchestrator merges it.

## Goal
Take out groups A to E of `tasks/2026-12-22-what-the-tests-catch.md`, and whatever only those tests used. Nothing else in
`tests/` changes, and nothing in `src/`.

## Decisions
- **All five groups.** The user, asked which groups should go: "Do what you think and tell the new orchestrator thread".
- **After display plan 2 and before plan 3 builds:** the orchestrator's order. Plan 2 changes ten files under `tests/`, so
  the list is applied once, to the `main` that has it.
- **Checked again before cutting.** Since the measurement, ten of the tests were edited, three were already gone, and 38 of
  reap's source files changed.
- **Cut from the list of names by a throwaway script,** so it fits whatever `main` is by then. The script stops if any
  other statement in `tests/` doesn't come through word for word.
- **What only these tests used goes too:** a helper, constant or import that something in `tests/` named before the cut and
  nothing names after it. Anything that was already unused stays.
- **The fourteen tests of lines nothing reaches stay.** Whether they go with their code is still the user's to decide.

## Progress
- 2026-12-23 12:41 CST: 300 of the 303 tests are still on `main`. The orchestrator told, before anything else.
- 2026-12-23 12:49 CST: checked on `main` at `73a9e8e`, in copies outside the checkout. No line of reap is run by these tests
  alone. 1,510 faults planted on the lines they run, among them every one a script could make on the code that changed: 898
  were noticed by these tests, and tests that stay notice all 898. Without the 300, the suite passes on Python 3.13 and
  3.11: 1,897 passed, 1 skipped on each.
- 2026-12-23 20:08 CST: rehearsed on display plan 2's branch at `192711f`, before it took `main` in: all 300 tests still
  there, 336 more faults lost nothing, and the suite passed without the 300 on both Pythons (1,843 passed, 1 skipped).
- 2026-12-23 20:53 CST: plan 2 is in, and the branch moved forward to `8ec8798`. All 300 are there; plan 2 edited one of them.
  269 more faults lost nothing: every one a script could make on the code that changed since (153), the earlier ones whose
  noticing test had changed (76), and 40 others.
- 2026-12-23 20:57 CST: the cut. 300 tests went, and 70 imports, constants and helpers that only they used: 61 files, 1,575 test
  functions down to 1,275, `tests/` from 26,486 lines to 24,100. None of the 300 was kept. `uv run pytest -q` and
  `uv run --isolated --python 3.11 pytest -q`: 1,938 passed, 1 skipped on each.

## Open / blocked
- **Display plan 3's patches:** tried in a copy, all of them fit `main` before the cut, and three don't after it. Which, and
  what to do with each, is in `tasks/backlog.md` under "Waits on a named plan".
- **The measurement's leftovers** are in `tasks/backlog.md` too: two wait on the user, four on anyone passing.

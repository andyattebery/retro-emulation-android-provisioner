# ARMSX2's scanner: the run of the implementation plan

## Status: In progress
Started: 2026-12-22 14:13 CST · Updated: 2026-12-22 14:22 CST
Task 1 is built and reviewed; Task 2 is built and under review. Tasks 3 and 4 follow.

## Goal
Run `plans/2026-12-22-armsx2-scanner.md` on `claude/armsx2-scanner-5d80e4`, a review after each task and a whole-branch
review at the end, both suites green, ending ready to merge. The merge into `main` is the orchestrator's.

## Decisions
- **The merge of `main` into this branch** rests on the user's words. Asked "May worker threads merge `main` into their own
  branches whenever they need to?", the user answered on 2026-12-22: "Yes, they may". Read in the orchestration thread's
  own transcript, not only as relayed. It doesn't cover merging into `main`, pushing or rebasing.
- **The plan's code is applied by this thread, and a fresh Opus subagent reviews each task.** The code had already been
  applied from the plan's text twice, by the pre-flight and by a replay, so an implementing subagent per task would only
  repeat that. This one record stands in for a task file per task.

## Progress
- 2026-12-22 14:13 CST: merged `main` (`ff90b3b`) as `c7d4450`. Baseline: 1209 passed, 1 skipped, both Pythons.
- 2026-12-22 14:14 CST: Task 1. The 8 new or changed tests failed as the plan says, then 1213 passed, 1 skipped, both
  Pythons. From empty caches, `melonds 2.0.1` and `watermelonds 0.8.0.rc3` reproduce their stored scans (`--reviewed`).
  The whole change to `melondsfamily.scan` is one line: `tree.paths()`, called for its side effect of fetching the commit,
  is now `tree.fetch(tree.paths())`.
- 2026-12-22 14:22 CST: Task 1's review: nothing Critical, 1 Important, 5 Minor; no wrong behaviour. Fixed: the docs said a scan
  fetches only what it reads, which the melonDS family's doesn't; three tests that would pass with their guard broken now
  fail when it is (each broken in a scratch copy to see). The scanner contract in `scan/apps/__init__.py` lands with Task 2.
  "Most of ARMSX2's files that touch its preferences name only `MainActivityRuntime.prefs`" is counted: 62 of 81. Left: a
  file whose name starts with `:` can't be read by `GitCache.read`, as before; no scanned app has one (backlog).
- 2026-12-22 14:22 CST: Task 2 applied: 1249 passed, 1 skipped, both Pythons (one more than the plan's 1248, from Task 1's fixes). The
  real source at `3.0.5`: 124 keys in 6 places, no scanner problem.

## Open / blocked
- Nothing.

# Display plan 3, ARMSX2 and hakuX: the run

## Status: Blocked
Started: 2026-12-23 12:21 CST · Updated: 2026-12-23 12:22 CST
Approved and not started: it waits for display plan 2 to be in `main`.

## Goal

Run `plans/2026-12-23-display-3-armsx2-hakux.md` on this branch, `claude/nice-vaughan-4d550f`. Done is both scanners reading
what the plan says, both stored scans written by them, both suites green, the leftovers in the backlog, and the branch ready
for the user to merge.

## Decisions

- **The merge of `main` into this branch has the user's yes.** They were asked "Approve display plan 3, which starts by
  merging main into its branch once plan 2 is in?", with the branch named, and answered "Approve" (2026-12-23). The merge of
  this branch into `main` at the end isn't covered: it needs its own.
- **It runs with subagents on Opus, one a task, with a review after each,** as told to the user before they approved.
- **It starts when `main` has the plan's gate,** `test_the_apps_whose_scanner_reads_a_1x_size` in `tests/test_builtin_data.py`,
  not when plan 2's branch is merged by name: that branch may gain records after it.

## Progress

- 2026-12-23 12:21 CST: approved. `main` is at `9df816e`: plan 1 is in, plan 2 isn't. This branch is at `e7f604a`.

## Open / blocked

- **Waits for plan 2 in `main`.** Before it come the two document branches (`tasks/2026-12-23-display-merge-order.md` on
  `claude/display-research-6a517d`), and plan 2's own thread has conflicts with `main` to settle in six files.
- **When the build is done,** with current `main` merged in and both suites green: report to the user here, then send the
  orchestration session ("Orchestrator 2: reap goal and display merges", which does the merges into `main`) one message with
  the commit. It asked for that. The display design's session is told by the app.

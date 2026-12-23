# Display plan 2, native sizes: the run

## Status: In progress
Started: 2026-12-23 09:12 CST · Updated: 2026-12-23 09:59 CST
Tasks 1 and 2 are done, Task 3 is in review, and Task 4 is being built.

## Goal

Run `plans/2026-12-23-display-2-native-sizes.md`, approved by the user on 2026-12-23 ("Approve as recommended"), on this
branch. Done is the 24 cores' and three apps' sizes read and stored, both suites green, the leftovers in the backlog, and
the branch ready for the user to merge.

## Decisions

- **Run by subagents, one per task with a review after each, all on Opus,** as reap's plans run.
- **The frames are checked from source by two reviewers before Task 4 is built,** not only in its review: their findings
  change the plan's blocks, and no test can tell a right number from a wrong one.
- **The Jaguar stays 320x240,** the user's decision 3, though the second reviewer reads it as wrong: no game draws 320
  wide. The user decided it knowing that each game sets its own size. What the source gives is in the plan ("What the
  source says that the design doesn't") and goes to the user with the report.
- **Dolphin's aspect stays 1.333,** the approved number, though Dolphin shows each game at its own shape and no one shape
  is shown to be typical. Its line moved to one that a running game goes through.
- **A stated number rests on the lines a running game goes through,** not on what a core reports before its first frame:
  most of the reviews' findings were pins on the wrong one of the two.
- **An app's `FRAME` pins no option default.** Its stored scan already holds each setting's default and reports a changed
  one. A core's options aren't read, so its `Spec` has to pin them.

## Progress

- 2026-12-23 09:12 CST: workspace, ledger and pre-flight. The plan's blocks replay onto `0148e72` task by task.
- 2026-12-23 09:23 CST: Task 1 built (`f29e7df`, `f821213`): the docs, and `native` in both stored shapes; 2,150 passed
  and 1 skipped on both Pythons.
- 2026-12-23 09:25 CST: both fact reviews are in. They agree with 46 of the 47 pairs and two of the three apps; they don't
  with the Jaguar's width and Dolphin's aspect (Decisions). About twenty lines the numbers rest on weren't the ones a
  running game goes through, or left out an option.
- 2026-12-23 09:30 CST: found my check of the stored commits against the heads empty: it took the "stored" commits from
  the scratch copy, where they were already the heads. Run again on the commits really stored: all 47 read the same at both.
- 2026-12-23 09:38 CST: Task 2 built (`1c046c6`, `123c4da`): the reader. Its author found that a report could name a line
  one or two too high; fixed before the review. 2,163 passed and 1 skipped on both.
- 2026-12-23 09:38 CST: Task 1's review: nothing wrong with the code or the data, two untrue definitions in the plan's own
  text and seven smaller things. All nine are being fixed.
- 2026-12-23 09:41 CST: the plan's Tasks 4 to 6 rebuilt on the reviews and replayed: each task's tree is the one tested,
  and the last passes 2,176 with 1 skipped on both.
- 2026-12-23 09:43 CST: Task 1's nine fixes are in (`5506ea5`); 2,164 passed and 1 skipped on both.
- 2026-12-23 09:49 CST: Task 1's re-review is clean. Task 2's review found that a number read by a pattern that starts higher
  up was named at the pattern's line, up to 22 lines off, and that a value with no line at all passed. Both fixed.
- 2026-12-23 09:59 CST: Task 2's re-review is clean (`1c046c6`, `123c4da`, `800ec0f`). Task 3 is built (`682c55a`): the scan, the report and
  `accept` carry the frames; 2,170 passed and 1 skipped on both. My own read of Task 4's block before it was built found an
  argument with no test; the plan has one now.

## Open / blocked

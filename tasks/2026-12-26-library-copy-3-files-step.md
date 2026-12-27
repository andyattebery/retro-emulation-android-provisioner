# Library copy, piece 3: the `library files` step copies, and the settings step plans from what is coming

## Status: Done
Started: 2026-12-26 18:29 CST · Updated: 2026-12-26 19:16 CST
Built and reviewed on `claude/silly-easley-c618b2`, which holds piece 4's code too; waiting to be merged after piece 4.

## Goal
Row 3 of `plans/2026-12-25-library-copy-design.md`, and only it. `apply` copies the system files before the settings step and takes the
outcome from the tool's exit code and a fresh report. `plan`'s settings step plans from the folder as it is plus the files the first
step brings, and says `once copied from your library`. Built against `tasks/2026-12-26-copy-library-interface.md` and piece 2.

## Decisions
- **Only a copy that is planned brings anything:** where the system files don't fit, or the tools disagree on the folder, nothing is
  coming, and the settings step plans from the folder as it is.
- **Files on their way are looked up in one place,** a small module of `reap.settings`, by every question the step asks of a folder: what
  it holds, whether it is there, whether a marker is in it. Told apart per question, `plan` and `apply` would drift.
- **A file on its way whose place in the app is taken** is compared by size at once: another size is another file, and gets today's note.
  One of the same size can't be compared yet, and `plan` says so. (The design says only that `apply` compares it.)
- **Ctrl-C during the system files ends the run there:** going on to write settings after a Ctrl-C would surprise.
- **A pick in `plan` carries no `once copied …`,** as in the design's example, since `apply` lists it after the copy. `reap by-hand` adds it: whoever
  reads only that list would open an empty folder.
- **Shared with piece 4** (`local_0894c54c-…`): it owns the start of a real copy (terminal, Ctrl-C); this piece owns the files step and
  the settings step.
- **A file at another size than the library's is left out** wherever a report says so, in `plan` and `apply`: a stopped copy leaves one cut short, and in an
  app's folder it would keep the whole one out.

## Progress
- 2026-12-26 18:31 CST: read the design, the interface, piece 2's record and code, the settings step.
- 2026-12-26 18:44 CST: agreed with piece 4's thread: it wrote what starts a real copy, the lock, the record, Ctrl-C and the printing of outcomes, for both
  steps. This branch takes its code as it is at `a5e2083`, file for file, and changes only the files step in it.
- 2026-12-26 18:44 CST: docs committed first, then settled with piece 4's, so this branch's docs say what both pieces do. The code was drafted in a scratch
  copy, and `plans/2026-12-26-library-copy-3-files-step.md` made from it. Pre-flight: a script applied the plan's own blocks to a fresh copy. The result is
  the draft, file for file, and the whole suite gave 3,559 passed, 1 skipped, on 3.13 and 3.11.
- 2026-12-26 18:44 CST: a throwaway check, not kept as a test: 30 random mixes of files on the device, on their way, at another size and in the apps' folders.
  Each time `plan` before the copy said what `plan` after it says, but for the ends of the lines and the files that can't be compared yet.

- 2026-12-26 18:49 CST: an Opus subagent built Tasks 2 and 3 as written (`87ac982`, `ea8c474`): each task's tests failed before its code and passed after. It
  tried the code by running it and found what the plan had missed. Fixed in `1f7b065`, tests first: a file cut short in the copy was copied to the app,
  and would have kept the whole one out; a planned pick whose files never came was passed over in silence; the note on files that can't be
  compared named the wrong one; a pick was said to wait for files the app doesn't take.
- 2026-12-26 18:49 CST: piece 4's fixes from its own review taken over (`ed172a6`).
- 2026-12-26 18:49 CST: `reap plan`, `by-hand` and `apply` on the simulated device with a `library:` block and the stand-in tool. A new handheld's `plan` listed
  2 systems' files and both of RetroArch's copies as `once copied from your library`. An `apply` whose tool failed on the second system copied the first
  one's files to RetroArch, failed the other's and exited 1. Ctrl-C in the next one ended it before the settings step, exit 1. The one after copied
  the rest, exit 0, and `plan` then said `nothing to do`.

- 2026-12-26 19:14 CST: a fresh Opus review: 10 BIOS places in 6 apps, about 4,200 random cases, 50 mutations. `plan` with files on their way says what `plan` with the
  files there says; without `library:` the output and the adb commands are as before. Fixed from it, tests first: a file cut short was still copied to
  the app when the next run had a report but no room; a pick was listed as ready with a file short or missing; the other of two files for one
  place was copied in its stead; a folder there in another case failed a good copy; tests for the guards its mutations found untested. Left:
  a run with no report at all (backlog), and a warning's wording where only a hidden file is on its way.
- 2026-12-26 19:14 CST: the reviewer's random check on the fixed code, 480 cases: no short, unplanned or overwriting copy, no pick listed with a file missing. 21
  mutations of the new code: all caught but three. Two got tests, and the third showed a needless branch, which is gone.
- 2026-12-26 19:14 CST: piece 4's final code taken over (`e5d1255`). Both suites: 3,582 passed, 1 skipped, on 3.13 and 3.11.
- 2026-12-26 19:16 CST: joined with `main` at `bb4e788`, which holds piece 4, in a scratch clone: git reports nine conflicts, since this branch holds piece 4's code as a
  copy. Settled against `e5d1255` none is left to decide. Both suites on the joined tree: 3,582 passed, 1 skipped. The settled files went to the
  orchestration session.

## Not verified
A real handheld, a real copy (check 74), the real tool started by reap, Windows. The stand-in puts nothing on the device itself: the tests do, from its report.

## Open / blocked
- Nothing.

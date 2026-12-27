# Library copy, piece 3: the `library files` step copies, and the settings step plans from what is coming

## Status: In progress
Started: 2026-12-26 18:29 CST · Updated: 2026-12-26 18:44 CST
Plan written and pre-flighted; being built.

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

## Progress
- 2026-12-26 18:31 CST: read the design, the interface, piece 2's record and code, the settings step.
- 2026-12-26 18:44 CST: agreed with piece 4's thread: it wrote what starts a real copy, the lock, the record, Ctrl-C and the printing of outcomes, for both
  steps. This branch takes its code as it is at `a5e2083`, file for file, and changes only the files step in it.
- 2026-12-26 18:44 CST: docs committed first, then settled with piece 4's, so this branch's docs say what both pieces do. The code was drafted in a scratch
  copy, and `plans/2026-12-26-library-copy-3-files-step.md` made from it. Pre-flight: a script applied the plan's own blocks to a fresh copy. The result is
  the draft, file for file, and the whole suite gave 3,559 passed, 1 skipped, on 3.13 and 3.11.
- 2026-12-26 18:44 CST: a throwaway check, not kept as a test: 30 random mixes of files on the device, on their way, at another size and in the apps' folders.
  Each time `plan` before the copy said what `plan` after it says, but for the ends of the lines and the files that can't be compared yet.

## Open / blocked
- Nothing.

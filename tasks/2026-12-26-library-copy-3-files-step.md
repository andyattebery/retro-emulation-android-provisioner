# Library copy, piece 3: the `library files` step copies, and the settings step plans from what is coming

## Status: In progress
Started: 2026-12-26 18:29 CST · Updated: 2026-12-26 18:31 CST
Read in; docs being written, then the plan.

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
- 2026-12-26 18:31 CST: read the design, the interface, piece 2's record and code, the settings step. Messages crossed with piece 4's thread on the
  shared helpers.

## Open / blocked
- Which thread writes the helper that starts a real copy, and its shape.

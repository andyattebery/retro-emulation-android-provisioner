# Library copy, piece 4: the `library games` step copies

## Status: In progress
Started: 2026-12-26 18:27 CST · Updated: 2026-12-26 18:32 CST
Design settled; docs being written, then the plan.

## Goal
Row 4 of `plans/2026-12-25-library-copy-design.md`, and only it: `library games` copies games, then artwork, as the run's last step.
With it: the terminal handed to the tool, each step's outcomes printed as it ends, Ctrl-C, the lock, the record of its own, and
`state.json` not written once the copy has started. Built against `tasks/2026-12-26-copy-library-interface.md`.

## Decisions
- **One start of the tool per kind, each with its own fresh report:** the design's `apply` example gives games and artwork a time each.
  The report after the games asks about games only, so it costs no more than one report on both.
- **reap catches SIGINT with a handler of its own, not by ignoring it:** an ignored signal is inherited, and Ctrl-C could then not stop the tool.
  Exit 130 counts as Ctrl-C too: under `ssh -t` the keypress goes to the library's machine and reap gets no signal.
- **The lock is the operating system's lock on a file (`flock`, or `msvcrt` on Windows), not a process id looked up:** it goes with the
  process, so a killed run leaves nothing to clean up, and an id used again by another program can't block a copy. The tool holds it
  too, so a tool that outlives a killed reap still counts. The file names the process, for the note. Differs from the design in one
  detail: the file isn't removed, since removing a locked file opens a race between two runs.
- **`state.json` is written only when something in it changed:** the last step records nothing there, so a second run's file stays as it is.
  It is also what install.md already said ("after each step that changes something").
- **Ctrl-C ends the whole run,** under `--all` too: that is what the key means everywhere else. The devices not reached are named.
- **The record's date is per kind,** not one for the file as in the design's example: the two steps ask at different times, and one
  date would claim the older answer for the newer day.
- **Speed is taken from games only:** thousands of small pictures copy at another speed than disc images, and would spoil the estimate.
- **What was to be copied and is missing from the later report counts as left:** when the library's disk goes away mid-copy its machine
  still answers, with nothing to send. (interface, "What piece 2 has to handle", 1)

## Progress
- 2026-12-26 18:32 CST: read the design, the interface, piece 2's record and code. Shared files and one helper for a real copy proposed to
  piece 3's thread ("Library copy 3: the system files step").

## Open / blocked
- Piece 3's answer on the helper.

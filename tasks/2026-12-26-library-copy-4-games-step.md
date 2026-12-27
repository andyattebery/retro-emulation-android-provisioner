# Library copy, piece 4: the `library games` step copies

## Status: Done
Started: 2026-12-26 18:27 CST · Updated: 2026-12-26 18:53 CST
Built and reviewed on `claude/library-copy-games-b8f0b3`; it waits for the orchestration session to merge it.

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
  too, so a tool that outlives a killed reap still counts (not on Windows, where such a lock is one process's). The file names the process, for the note. Differs from the design in one
  detail: the file isn't removed, since removing a locked file opens a race between two runs.
- **`state.json` is written only when something in it changed:** the last step records nothing there, so a second run's file stays as it is.
  It is also what install.md already said ("after each step that changes something").
- **Ctrl-C ends the whole run,** under `--all` too: that is what the key means everywhere else. The devices not reached are named.
- **The record's date is per kind,** not one for the file as in the design's example: the two steps ask at different times, and one
  date would claim the older answer for the newer day.
- **Speed is taken from games only:** thousands of small pictures copy at another speed than disc images, and would spoil the estimate.
- **What was to be copied and is missing from the later report counts as left:** when the library's disk goes away mid-copy its machine
  still answers, with nothing to send. (interface, "What piece 2 has to handle", 1)

## For piece 3: what this adds that the files step can use
- **`_LibraryStep._copy(run, plan, aside="") -> list[Outcome]`** (`src/reap/library/step.py`) makes every copy in `plan.data.copies`: it holds
  the lock, says a copy starts, starts the tool, asks for a new report, writes the record, and returns what became of each. The files step's
  `apply` can be `return self._copy(run, plan)` and whatever is its own.
- **`tool.copy(library, serial, kind, systems, artwork_on=None, lock=None) -> Ended(code, stopped, seconds)`** is the start of one copy by itself.
- **`Outcome.stopped`:** Ctrl-C ended a copy. The pipeline then runs no later step and says which, so the files step needs nothing for it.
- **`plan.data.stopped`** is also true while another run copies; `plan.data.report` is then None, and no files are coming.
- **Still the files step's own, to replace:** the loop in its `plan` that adds `Asked`, `NOT_YET` and `waiting`, and its `apply`.
- **`FakeLibrary.copies(...)`** (`tests/fakelibrary.py`) says what a pretend copy does; the reports after it have that much less left. It puts no
  file on the `FakeDevice`.
- **Files changed:** `src/reap/library/{tool,step,check}.py`, `library/record.py` (new), `run.py`, `state.py`, `pipeline.py`, `commands/plan_apply.py`;
  `tests/fakelibrary.py`, `test_library_{step,commands,tool,check}.py`, `test_library_record.py` (new), `test_pipeline.py`, `test_state.py`; docs
  `spec.md`, `architecture.md`, `library.md`, `cli.md`, `install.md`, `devices.md` (checks 71 to 73).

## Progress
- 2026-12-26 18:32 CST: read the design, the interface, piece 2's record and code. Shared files and one helper for a real copy proposed to
  piece 3's thread ("Library copy 3: the system files step").
- 2026-12-26 18:41 CST: docs committed (`14d1357`). The code is drafted in a scratch copy: 3,535 passed, 1 skipped, on 3.13 and 3.11. A draft
  of the shared helper is in the shared notes folder for piece 3 (`library-copy-4-helper/`).
- 2026-12-26 18:41 CST: the draft run in a pseudo-terminal, `reap` in its own process with the simulated device and a stand-in tool that takes its time.
  ^C typed in the second of three systems: the tool ended with `Stopped.`, reap said 63.0 GB left for 2 systems, exit 1. The next `plan`
  listed 63.0 of 93.0 GB, the next `apply` copied games and then artwork, and the `plan` after it had no games or artwork line. A `plan`
  and an `apply` run while the first copied left the library out, and `state.json` was afterwards byte for byte as that `apply` left it.
- A test may not rely on SIGINT raised in its own process: in a shell's background job SIGINT is ignored from the start, and Python then
  installs no handler. The tests of a second Ctrl-C raise `KeyboardInterrupt` themselves.
- 2026-12-26 18:39 CST: `plans/2026-12-26-library-copy-4-games-step.md` written from the draft. Pre-flight: a script applied the plan's own blocks to a fresh
  copy, task by task. Each task's tests failed before its code and passed after, and the result is the draft, file for file.
  Backlog lines that touch these files: "pieces 3 and 4 of the library copy" (this piece's half is done here; the files step's stays), "the first
  `plan` with a library and a handheld" and "whether a handheld that goes to sleep stalls" (now check 71 in devices.md), and "a local `OSError` … escapes
  `apply_device`" (unchanged: `library.json` that can't be written ends the run the same way as `state.json`).
- 2026-12-26 18:43 CST: an Opus subagent built the plan's four tasks as written (`e51349b` to `a5e2083`). Its doubts led to one more commit: a run that only looks
  at the lock could make a copy believe another run had it (14 of 3,000 tries in a tight loop), so taking it is tried for half a second; a
  `library.json` that can't be written no longer ends the run; the artwork is named when the tool doesn't start; three messages said more than was so.
  3,537 passed, 1 skipped, on 3.13 and 3.11.
- 2026-12-26 18:53 CST: a fresh Opus review ran every way a copy can end through the command line, some of it in a pseudo-terminal, and 45 mutations. No unfinished
  copy was called done, no `state.json` overwritten. Fixed from it: another run's work was taken for this copy's speed (a speed over 1 GB/s isn't kept);
  a library whose every folder went away was milder than one that lost a part (now the same failure, asking about the disk); a full disk at the lock
  ended the run with a traceback; the note named a process that may be gone; `library.json` dates with and without a zone; docs on
  Windows, `by-hand` beside a copy and exit 0. Its uncaught mutations have tests now, but for one with no effect: the flush after a step's outcomes, which
  the line that announces the copy does again.
  Left as it is: a Ctrl-C in the milliseconds while the tool is being started doesn't reach it, and a second one does.
- 2026-12-26 18:53 CST: 3,545 passed, 1 skipped, on 3.13 and 3.11. The pseudo-terminal run of 18:41 repeated on the finished code, with the same result.

## Not verified
A real handheld, the real copy tool started by reap, `uv run` in front of it, Ctrl-C and a password under a real `ssh -t` (checks 71 to 73 in
`docs/topics/devices.md`), and Windows (backlog).

## Open / blocked
- Nothing. Piece 3's thread ("Library copy 3: the system files step") builds on the helper; both branches change `library/step.py`, `tests/fakelibrary.py`
  and the docs.

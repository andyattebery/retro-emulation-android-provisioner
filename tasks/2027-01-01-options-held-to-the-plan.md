# Core options held to the plan, by option

## Status: Done
Started: 2027-01-01 19:15 CST · Updated: 2027-01-01 19:25 CST
Built and tested on the simulated device; on branch `claude/gracious-leavitt-62bec1`, not merged. No handheld was used.

## Goal
`apply` writes only the core options `plan` listed, and never over one changed on the device since: neither between the plan and the yes (B2), nor as
RetroArch closes (B3). Runs where nothing changes in between keep their lines, records, files and device commands.

## Decisions
- One question for both moments (`OptionsFile.changed`): is the file's value neither as read nor as wanted? In a system's new file that reap has just started as
  its core's, the value this run wrote to the core's file is fine too; without that, each run that changes both would refuse the system's. Accepting that
  value in any file was tried first: the random runs found a file saved for the system with that very value, and reap writing over it.
- An option held back also leaves what goes on record for the file, so the next `plan` lists it, and doesn't say you changed a value reap never wrote.
- A system's file not made yet isn't made when every value set for the system itself is held back: it would only cut that system off from its core's file.
- Each option is named in the outcome, in the words ES-DE's keys have. The older line that names the file alone stays for a file reap no longer looks at,
  such as after a switch of RetroArch's. One test's expected message changed with that.

## Progress
- 2027-01-01 19:15 CST: read the docs, the review and the code. The random-sequence tests of earlier tasks were scratch runs and aren't in the suite, so this one makes its own.
- 2027-01-01 19:24 CST: tests first: 13 failed on the old code, for both cases and through a system's new file. Then the fix (`options_held_to_plan` in
  `src/reap/settings/options.py`, the second look in `rewrite`). Docs: writing.md, spec.md, architecture.md.
- 2027-01-01 19:24 CST: random sequences of config changes, menu changes and applies, a few with a refused write. Nothing changed in between: about 270 sequences gave the same lines,
  notes, outcomes, files, device commands and records on the old code and the new, ES-DE's among them, those with changes in between included. With changes after the plan or at the close: 631 sequences,
  2183 applies and 2773 options written by the final code, none that `plan` didn't list or over a change; the old code broke that 25 times in 55. The one
  exception, allowed: as RetroArch closes it saves in the core's file the very value `plan` listed for that file, and a system's new file then goes from that value to its own, as `plan` listed too.
- 2027-01-01 19:24 CST: 20 faults planted one at a time, all caught but two: one was a needless line, now gone, and the other has a test.
- 2027-01-01 19:24 CST: the real `plan` and `apply` commands on the simulated device show both refusals, and the next `plan` lists the device's value. 4384 passed, 1 skipped, on 3.13 and 3.11.
- 2027-01-01 19:25 CST: after the first commit (89071a4) those runs found one more way, older than this fix: the core's file gone as RetroArch closes, and a system's new file started
  from the copy reap had read, with values `plan` never listed. It is refused now (`OptionsFile.start` None). 4385 passed, 1 skipped, on 3.13 and 3.11.

## Open / blocked
- Whether RetroArch saves its options on Home or a force-stop is still unknown (the review's section F, a backlog line of its own).
- One small difference from ES-DE's keys: tasks/backlog.md, last line.

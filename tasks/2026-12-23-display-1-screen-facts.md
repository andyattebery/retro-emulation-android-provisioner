# Display plan 1, screen facts: the plan and its run

## Status: In progress
Started: 2026-12-23 07:58 CST · Updated: 2026-12-23 09:02 CST
The user approved the plan with both recommendations ("Approve both", 2026-12-23). Next: a pre-flight by a fresh subagent, then the three
tasks on this branch.

## Goal
Write `plans/2026-12-23-display-1-screen-facts.md` from section 1 of the approved design
`plans/2026-12-22-display-first-pieces-design.md` (branch `claude/display-research-6a517d`, commit `c0e3bf2`): the plan
only. Once the user approved it, build it on `claude/sad-goldwasser-6a9925`. Done: the three tasks committed there, both suites green, an
independent review's findings settled, and the leftovers in the backlog. The merge waits on the user.

## Decisions
- **The plan's code comes from a prototype** in a scratch clone, run through the suite there, as the Dolphin step's did
  (`tasks/2026-12-22-dolphin-step.md`): what the plan carries has passed once.

- **The config code treats `screen` as one more block of the same kind as `controller`** (one loop in `validate.py`, one table in
  `show.py`), rather than a second copy of each check.
- **`Controller` keeps its `profile` field,** though the file now names the profile once for both blocks: dropping it changes the
  call in `src/reap/settings/step.py`, which this plan may not touch.
- **The join stays by name,** as the design has it. Both lines carry Android's `uniqueId` too; joining by it would allow two
  screens of one name, which no device read so far has.
- **Task 2 is one large commit** because the loader, the four files and the probe can't land apart: the RP5's screen has to come
  from a probe session, and that session copies the controller from a file already in the new shape.

- **Built inline, not by a subagent for each task.** The plan's text replays to the finished tree by itself, so an implementer would only
  run `git apply`. What a fresh reader adds is a review, so that is what the subagents are for: one before the build, on the plan. The
  Flycast thread ran its plans the same way (`tasks/2026-12-22-flycast-research.md`).
- **Corrected after approval, before building:** the plan lists it under "Corrected after approval". The one I should have caught
  while writing: the user's rule on formats says no test is written for an old shape, and I had read only its one-line summary.

## Progress
- 2026-12-23 08:01 CST — read the design, the docs and the code. Baseline at `0148e72`: 2145 passed, 1 skipped (3.13).
  Read from the connected RP5, read-only: `dumpsys display`, `wm size`, `getprop`. One screen, `real 1920 x 1080`,
  rotation 1, one mode at 60.000004, with the screen asleep: the size as held survives sleep. The dump holds no serial, no app name and
  no account; it's kept in the shared notes folder as `rp5-dumpsys-display.txt` for the run.
- The earlier project's two captures hold `DisplayDeviceInfo` lines only, so they test the reading of a panel, its rates and its
  flags, and the refusal of a dump with no logical display; the size as held is testable on real output for the RP5 alone.

- 2026-12-23 08:13 CST — prototype done in three commits, each green on 3.13 and 3.11: 2178, 2190, 2197 passed, 1 skipped each. Run on the RP5
  three times through `probe --screen` (it sent `getprop` and `dumpsys display`, nothing else) and once through `reap config show`.
- 2026-12-23 08:13 CST — the plan's text was replayed in a fresh clone, diff by diff: the failures it predicts happened, and each of the three
  commits came out identical to the prototype's.

- 2026-12-23 09:02 CST — approved. Backlog lines on this plan's files, read first: `--slots` on the RP5 and the Thor, the controller and
  probe-session minors of 2026-10-19, `_hint` copied from `validate.py`, core options refused by `_check_options`. None changes a
  task; Task 3 closes one clause (`validate.py`'s comment). The parser checked against `android13-release`'s own printing code, with a cutout,
  rounded corners, a mirror and Android 14's extra fields: it reads them all. The corrected plan replayed from its text in a
  fresh clone: the predicted failures, then the same three trees.

## Open / blocked
- The merge into `main` is the user's.
- Not checked: the parser on a whole dump from a Nova, a Thor or a Pocket DMG. Their captures hold the panel lines only, or
  nothing.

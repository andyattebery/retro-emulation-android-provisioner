# Display plan 1, screen facts: writing the plan

## Status: Done
Started: 2026-12-23 07:58 CST · Updated: 2026-12-23 08:13 CST
The plan is written and committed, and waits on the user's approval and two decisions. Nothing of it is built.

## Goal
Write `plans/2026-12-23-display-1-screen-facts.md` from section 1 of the approved design
`plans/2026-12-22-display-first-pieces-design.md` (branch `claude/display-research-6a517d`, commit `c0e3bf2`): the plan
only. Done: the plan and this file committed on `claude/sad-goldwasser-6a9925`, and a hand-over giving the pieces, the
tasks in order, each schema and the decisions left to the user.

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

## Open / blocked
- The user's approval, and the plan's two decisions (`tasks/backlog.md`, "Waits on the user").
- Not checked: the parser on a whole dump from a Nova, a Thor or a Pocket DMG. Their captures hold the panel lines only, or
  nothing.

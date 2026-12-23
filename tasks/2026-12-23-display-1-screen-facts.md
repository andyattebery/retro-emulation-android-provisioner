# Display plan 1, screen facts: the plan and its run

## Status: Done
Started: 2026-12-23 07:58 CST · Updated: 2026-12-23 11:59 CST
Built and reviewed on `claude/sad-goldwasser-6a9925`, with `main` at `35d8fc2` merged in (`2875d40`). The merge into `main` waits on the
user, after the orchestration thread has checked the branch again.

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

- **What the pre-flight changed** is in the plan, under "Corrected after approval", with the cost of each. The one that departs from the
  approved design: a probe of a part goes on with that day's session, not with the stored file. I had seen the case while writing
  the plan and left it to "the docs say to accept first"; the reviewer showed that it deletes 48 presses without a word.
- **The RP5's screen comes from the session of 08:05 CST,** since the RP5 was unplugged by 09:31. The finished code gives the same `facts.json`,
  byte for byte, from that session's raw output. The session is in this worktree's `var/probes/rp5-2026-12-23`.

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

- 2026-12-23 09:48 CST — pre-flight done, two passes. First: 1 Critical, 4 Important, 7 Minor; every claim I acted on was reproduced first. Second,
  on the changes only: nothing Critical, 3 Important, 6 Minor, "ready to build" once the three were in. After them, its own scripts
  ran on the new code: 2,244 chains of probes in one day, faults while writing, two models of one short name; one leftover, in the
  backlog. The plan replayed from its text again: 2180, 2194, 2204 passed, 1 skipped each, on 3.13 and 3.11.

- 2026-12-23 09:51 CST — built from the plan's text, one commit per task (`ea939a2`, `f3f5b27`, `62c019a`), each task's tests failing first as
  predicted. 2180, 2194, 2204 passed, 1 skipped each, on 3.13 and 3.11. Each commit is the reviewed tree, byte for byte. The four
  models files hold every controller fact they held; `src/reap/settings/` is untouched. Read again end to end: names, layout and docs agree.
- 2026-12-23 09:51 CST — a trial merge in scratch with plan 2 (`7001dab`) and the folder check (`934bb21`): 2244 passed, 1 skipped, on both.

- 2026-12-23 11:59 CST — `main` merged in as `2875d40`, asked for by the orchestration thread, on the user's standing word: asked "May worker threads merge
  main into their own branches whenever they need to?", they answered "Yes, they may" (2026-12-22 14:12 CST; their answer read in that
  thread's transcript first). Three conflicts, both sides kept: `docs/architecture.md` (one row names `Probed` and
  `no_folder`), `src/reap/appdata/__init__.py`, and the imports of `tests/test_armsx2_plan.py`. No other line of either side changed. 2240
  passed, 1 skipped, on 3.13 and 3.11: `main`'s 2181 and this branch's 59.

## Open / blocked
- The merge into `main` is the user's. Plan 2 goes after it (`claude/keen-curran-2933d7`, at `cb7f5fb`) and will meet this branch in six
  files:
  - both sides stay in `src/reap/appdata/__init__.py` and `tests/test_appdata.py` (neighbouring imports), `docs/spec.md` (feature 13:
    this branch's sentence on `reap-scan models`, plan 2's bullet on `reap-scan cores`) and `docs/topics/scanning.md` (the same two
    bullets at the top; and in the exit codes, this branch's "the facts it copies or compares with", plan 2's "changed facts aren't
    Broken");
  - this branch's names win in two import lines: `tests/test_builtin_data.py` keeps plan 2's three new imports, with `NOVA,
    NOVA_CONTROLLER, NOVA_SCREEN` from `tests.test_appdata`; `tests/test_scan_cli.py` takes this branch's list with `Native` added, and
    no `load_controller`.
- At the merge, before this worktree goes: copy `var/probes/rp5-2026-12-23` into the main checkout's `var/probes/`, beside the Nova's.
- Not checked on a device: the finished `probe --screen` itself (its prototype read the RP5 three times, and the finished code gives the same facts
  from that output); a whole dump from a Nova, a Thor or a Pocket DMG; a full probe, which now reads the screens first.
- Leftovers in `tasks/backlog.md`: the note for display plan 4, the three models still to read, two screens of one name, and four rare states
  of a probe's folder.

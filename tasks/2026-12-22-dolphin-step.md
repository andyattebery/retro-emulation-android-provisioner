# Dolphin's settings-step changes (I5): the device key, the ROM folder rule, the first run's files

## Status: In progress
Started: 2026-12-22 13:40 CST · Updated: 2026-12-22 14:14 CST
Task 0 is built, reviewed and committed. Task 1 waits on the user's answer about ES-DE's ROM folder (Open).

## Goal
Build tasks 0 to 3 of `plans/2026-12-22-dolphin-scanner-design.md` (on `claude/dolphin-scanner-a1c630`), piece I5 of
`plans/2026-12-22-gc-ps2-rp5.md`, on `claude/dolphin-step-cd06d4`:
- Task 0: a bind slot with several keys, `binds.device` with `written_as`, `dolphin_expression`, the key-or-axis helper.
- Task 1: the ROM folder rule, for every app.
- Task 2: PPSSPP's `roms` place, accepted again at `v1.20.4`.
- Task 3: the first run waits for the files reap will write.

The plan is `plans/2026-12-22-dolphin-step.md`. Done: both suites green, a review per task and of the branch, ready to
merge.

## Decisions
- **The plan's diffs come from a prototype,** built and run in a scratch copy, so what the plan holds has passed the
  suites once; the pre-flight applies it again from the plan's text alone.
- **Where the plan differs from the design** is a section of the plan, 13 items. The ones that change what a person
  sees or what a mapping may say: no ROM pick moves files, ES-DE's included; `--move-files` never moves out of a
  system's folder of ROMs; a data folder's pick is listed first; `binds.device` takes no encoder but `device_name`.
- **PPSSPP is accepted at `v1.20.4` by `reap-scan`'s own `accept`, run on a scanner whose `newest` is pinned to that
  tag** (`cli.main`'s `scanners` argument). A plain `accept` takes `v2.0.2` now. Not taken: building `accept
  --reviewed`, which is the user's backlog line, and editing the stored scan by hand.
- **Dolphin's names for the stick clicks (keycodes 106, 107) are left out,** not guessed: the research has no line for
  them, and Dolphin's mapping binds neither.

## Progress
- 2026-12-22 13:40 CST — read the docs, the design, the research, the refactor map and the settings code. Baseline on
  `a34cb01`: 1209 passed, 1 skipped, on 3.14.11: this worktree's `.venv`, not 3.13 as I first noted. The
  pre-flight has the same count on 3.13 and 3.11.
- 2026-12-22 13:52 CST — prototype of the four tasks in the scratchpad: 1254 passed, 1 skipped (3.13); before its last
  two tests, 1252 passed, 1 skipped on 3.11. The pinned accept of PPSSPP changes one line of its stored scan, and `scan
  --reviewed` reproduces it. The plan written from it; the pre-flight started.
- 2026-12-22 14:03 CST — pre-flight (a subagent on Opus, from the plan's text in its own copy): every diff applies, each task green
  alone on 3.13 and 3.11; no Critical, 2 Important, 8 Minor. Taken: the guard over each system's folder of ROMs (I1),
  the Python version named in every command (I2), the lost-device test pins that nothing slept, what fails before each
  task's code, the doc sentences on unknown systems, `cli.md` and `spec.md`, the data folder's pick first. Kept, and
  said in the plan: the device-key guard that no shipped encoder reaches; the device checks, which are the scanner
  thread's. Rebuilt task by task after the fixes: 1222, 1244, 1251, 1255 passed, 1 skipped each, on both Pythons.
- 2026-12-22 14:14 CST — the orchestrator read the plan: go for Task 0, stop before Task 1; differences 1 and 3 to 13 stand; keep the
  signatures of `_system_folders` and `_wait_for`; hakuX adds tests between melonDS's and DuckStation's in
  `tests/test_settings_step.py`. Task 0 built from the plan's diffs, then reviewed by a fresh subagent on Opus, which ran
  the design's mapping, as written, on all four models, in each arrangement and both layouts: 23 keys each time. Ready to
  commit, five Minor, all taken. 1224 passed, 1 skipped on 3.13 and 3.11.

## Findings outside this piece
- **`--move-files` can move your ROMs on `main` today.** With `savefile_directory` at `ROMs/snes` (saves kept beside the
  games), it moves the games too: `_holds` looks for your folders inside the old one, never for the old one among your
  ROM folders. First seen as outside this piece; the pre-flight showed the rule makes it likelier, so Task 1 closes it
  for every system's folder in the folder table. A ROM folder under another name is still not known.
- **PPSSPP 2.0, 2.0.1 and 2.0.2 are tagged** (2.0.2 on 2026-12-22). `reap-scan apps scan ppsspp` stops on a scanner
  problem: `Core/Config.cpp: the tables no longer has '#define SETTING(a, x) &a, &a.x'`. The pack may install 2.0.2 on
  the wiped RP5, where `plan` notes that it is newer than its mapping.

## For the orchestrator, at merge
- For the Dolphin scanner thread: its test of the two name tables should ask that `DOLPHIN_KEYS` is part of the source's
  names, not equal to them, while 106 and 107 are missing. And `writing.md`'s "an app that doesn't detect the pad takes
  every slot" needs a clause when Dolphin's mapping ships: it binds 20 of the 24.
- `docs/spec.md`'s Status: drop "the set-of-folders rule for an app with several ROM folders;" and "the `binds.device`
  key;" from "Not built yet", and say of the settings step that it is built for "each picked ROM folder, one for each
  enabled system". "moving a folder that a list key holds" stays not built.

## Open / blocked
- With the user (the plan's difference 2), and Task 1 waits on it: whether ES-DE's ROM folder keeps its warning and `--move-files`. The design says
  no ROM pick moves files, and also that ES-DE stays "the same". The plan takes the first.

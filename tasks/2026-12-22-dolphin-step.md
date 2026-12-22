# Dolphin's settings-step changes (I5): the device key, the ROM folder rule, the first run's files

## Status: Done
Started: 2026-12-22 13:40 CST · Updated: 2026-12-22 14:46 CST
All four tasks are built and reviewed, and so is the whole branch; `main` at `dc5f155` is merged in. Ready to merge into
`main`, which is the orchestrator's.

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
  sees or what a mapping may say: no ROM folder is moved, ES-DE's included; `--move-files` moves nothing out of a ROM
  folder it knows; a data folder's pick is listed first; `binds.device` takes no encoder but `device_name`.
- **PPSSPP is accepted at `v1.20.4` by `reap-scan`'s own `accept`, run on a scanner whose `newest` is pinned to that
  tag** (`cli.main`'s `scanners` argument). A plain `accept` takes `v2.0.2` now. Not taken: building `accept
  --reviewed`, which is the user's backlog line, and editing the stored scan by hand.
- **Dolphin's names for the stick clicks (keycodes 106, 107)** were left out at first, not guessed; the Dolphin scanner
  thread read them from the source at `2609b`: `Button L3` and `Button R3`.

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
- 2026-12-22 14:30 CST — the orchestrator's ruling on difference 2 (the user declined to weigh it): no ROM folder is ever moved, a
  frontend's included, and ES-DE keeps the warning without the flag as its remedy. Task 1 built. Its review said not
  ready: ROMs still moved in six setups, the warning could be hidden, and going back to an earlier ROM folder listed no
  pick. Fixed, each with a test that failed first; the re-review said ready. 1259 passed, 1 skipped on 3.13 and 3.11.
- 2026-12-22 14:36 CST — Task 2 built: the pinned accept adds one line, `scan --reviewed` reproduces it. Its review said not ready: the
  scanner ignored the `#if` around the Browse buttons, so Android's could go unnoticed, and a fresh PPSSPP's "pick a
  folder" beside a ROM pick would have sent the ROM folder to the wrong prompt. Fixed, with tests; run on the real
  source of v1.20.4 and v2.0.2, with Android's button and without. 1271 passed, 1 skipped on 3.13 and 3.11.
- 2026-12-22 14:45 CST — Task 3 built; its review said ready, three Minor, taken. The whole-branch review ran six apps on a fake wiped
  RP5 (plan, apply, the picks, a changed `folders.roms`): the plans settle and nothing in them is wrong. One Important:
  saves in a former `ROMs/snes` still took the games along with `--move-files`. A folder with a system's name is now
  never moved from, and the docs say what reap doesn't know. 1281 passed, 1 skipped on 3.13 and 3.11.
- 2026-12-22 14:46 CST — merged `main` (`dc5f155`: hakuX, WatermelonDS 0.8.1) as `0ceb506`, on the user's "Yes, they may" (14:12, in
  the orchestrator's record); no conflict. 1348 passed, 1 skipped on 3.13 and 3.11; PPSSPP's stored scan still
  reproduces. hakuX's shipped mapping follows the ROM folder rule. Two backlog lines from hakuX's research are closed
  by this branch, so they went.

## Findings outside this piece
- **`--move-files` can move your ROMs on `main` today,** with `savefile_directory` at `ROMs/snes` (saves kept beside the
  games). Task 1 closes it for every ROM folder reap knows; what is left is a backlog line.
- **PPSSPP 2.0, 2.0.1 and 2.0.2 are tagged** (2.0.2 on 2026-12-22). `reap-scan apps scan ppsspp` stops on a scanner
  problem: `Core/Config.cpp: the tables no longer has '#define SETTING(a, x) &a, &a.x'`. The pack may install 2.0.2 on
  the wiped RP5, where `plan` notes that it is newer than its mapping.

## For the orchestrator, at merge
- For the Dolphin scanner thread: its test of the two name tables should ask that `DOLPHIN_KEYS` is part of the source's
  names, not equal to them: it holds only what the models' pads send. And `writing.md`'s "an app that doesn't detect the pad takes
  every slot" needs a clause when Dolphin's mapping ships: it binds 20 of the 24.
- `docs/spec.md`'s Status: drop "the set-of-folders rule for an app with several ROM folders;" and "the `binds.device`
  key;" from "Not built yet", and say of the settings step that it is built for "each picked ROM folder, one for each
  enabled system". "moving a folder that a list key holds" stays not built. Set the "Updated" date.
- When Dolphin's device checks (25 to 30) go into `devices.md`: `writing.md`'s "The ROM folder an app is asked for" links
  hakuX's check 40, which asks what check 28 asks.

## Open / blocked
- Nothing blocks. The merge is the orchestrator's.

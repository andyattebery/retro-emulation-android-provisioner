# impl-03 Task 4: sideloading a core through RetroArch's activity

## Status: Done
Started: 2026-10-13 14:01 CDT · Updated: 2026-10-13 14:09 CDT
The brief's three files, byte for byte; 8 tests pass, whole suite green on 3.13 and 3.11; committed on the
branch with this file.

## Goal

Task 4 of `plans/2026-10-12-impl-03-retroarch-cores.md`, run as a subagent on branch
`impl-03-retroarch-cores`. Creates `src/reap/cores/sideload.py` (`first_launch`, `sideload`, `STAGING`,
`ACTIVITY`, `SUCCESS`, `POLLS`, the module-level `sleep`), `tests/fakeretroarch.py` (a FakeDevice that
answers RetroArch's commands) and `tests/test_sideload.py` (8 tests). Task 5's cores step calls
`first_launch` and `sideload`, and its tests use `tests/fakeretroarch.py`.

Requirements: `.superpowers/sdd/2026-10-12-impl-03-retroarch-cores/task-4-brief.md` (code and tests
verbatim, commit subject `feat: sideload cores through RetroArch's activity`). No rulings.
Mechanism: `docs/topics/retroarch.md#procedure`, `#what-coresideloadactivity-does`.

## Decisions

- Built as the brief says, including `sideload()`'s `try`/`finally`. *Why:* the dispatch says no rulings
  change this task, and Task 5's ruling R1 relies on a `DeviceError` from a lost device (`mkdir -p`,
  `date`, `logcat`, or the `finally`'s force-stop) coming out of `sideload()` to the step.
- RED is `ImportError: cannot import name 'sideload' from 'reap.cores'`, not the brief's
  `ModuleNotFoundError`. *Why:* `reap.cores` exists, and the test imports `from reap.cores import
  sideload`; the dispatch and pre-flight F7 count it as the expected RED.

## Progress

- 2026-10-13 14:01 CDT: read the rules, the brief, `docs/topics/retroarch.md`, `docs/spec.md`,
  `docs/architecture.md`, Task 5's brief and rulings (consumer of this task). Baseline whole suite
  `uv run pytest -q`: 334 passed, 2 skipped.
- 2026-10-13 14:02 CDT: `tests/fakeretroarch.py` and `tests/test_sideload.py` extracted from the brief
  (lines 22-65 and 71-158). RED: `uv run pytest tests/test_sideload.py -v` fails at collection with
  `ImportError: cannot import name 'sideload' from 'reap.cores'` (the expected RED, see Decisions).
- 2026-10-13 14:03 CDT: `src/reap/cores/sideload.py` extracted from the brief (lines 171-233). GREEN:
  8 passed.
- 2026-10-13 14:04 CDT: all three files diffed against the brief's code blocks: identical.
- 2026-10-13 14:05 CDT: the log lines checked against RetroArch's source at tag `v1.22.2`
  (`pkg/android/phoenix/src/com/retroarch/browser/debug/CoreSideloadActivity.java`, from GitHub):
  `Log.d("sideload", "Copying " + coreFile.getAbsolutePath() + " to " + destination.getAbsolutePath())`
  at line 106; `Log.d("sideload", "Running RetroArch with core " + destination.getAbsolutePath())` at
  line 161, only in `onPostExecute` when the copy returned no error; `destination = new File(corePath,
  coreFile.getName())` at line 103. Errors go to the on-screen `TextView` only (lines 98, 101, 178); an
  `IOException` goes to `printStackTrace` (tag `System.err`), not `sideload`. Matches
  `docs/topics/retroarch.md#what-coresideloadactivity-does`.
- 2026-10-13 14:06 CDT: case set, with a throwaway script (scratchpad, not committed) running the real
  `sideload()` against the fake:
  - build ids: 24 built-in cores with 25 build ids (`src/reap/data/defaults.yaml`), all in the live
    arm64-v8a index; the live index has 243 lines, 242 named `<id>_libretro_android.so.zip` (the other is
    `azahar_libretro.so.zip`, which `choose_build` can't pick). All 242 ids are `[A-Za-z0-9_-]`, none
    starts with `-` (6 use uppercase or `-`: `DoubleCherryGB`, `mesen-s`, `bsnes-jg`, three
    `vitaquake2-*`), so the unquoted staged path in `am start` and `rm -f` needs no quoting.
  - each of the 267 ids (25 + 242) alone: installed, pushed under its own staged name, last two
    commands force-stop then `rm -f`.
  - all 25 built-in ids, then all 242 live ids, each in one run on the fake's frozen clock, every other
    core silent: every silent core reports "logged nothing" although the read holds every earlier core's
    lines; no staged name is a `/`-suffix of another.
  - the device lost at each of the 7 adb calls (`mkdir -p`, push, `date`, `am start`, `logcat`,
    force-stop, `rm -f`), with the sideload working and silent (14 runs): `sideload()` raises
    `DeviceError` every time; from `mkdir -p` when lost there, from `rm -f` when lost there, otherwise from
    the `finally`'s force-stop (which replaces the push/`am start` failure's return value).
  - log shapes: only this core's Copying line -> "copy started but never finished" after 16 reads and
    4.0 s of sleep; only the previous core's Copying line -> "logged nothing"; logcat's real threadtime
    format with the `--------- beginning of main` header and CRLF -> installed; a `libretro_path`
    elsewhere -> installed; a Copying line for `<staged>.old` -> not counted. `first_launch` sleeps 3 s.
  - script bug found and fixed on the way: a helper registered `am start -n`, a prefix the fake already
    holds, so the fake's handler answered (ties keep registration order, `tests/fakes.py:52`); the longer
    prefix `am start -n <pkg>/<activity>` fixed it, as the brief's own test does.
- 2026-10-13 14:07 CDT: whole suite `uv run pytest -q` 342 passed, 2 skipped (3.13.16);
  `uv run --isolated --python 3.11 pytest -q` 342 passed, 2 skipped (3.11.17). No warnings.
- 2026-10-13 14:08 CDT: self-review, all three files read end to end: nothing to fix. Committed on the
  branch with this file as `feat: sideload cores through RetroArch's activity`. Report for the
  controller: `.superpowers/sdd/2026-10-12-impl-03-retroarch-cores/task-4-report.md`.

## Open / blocked

For the controller or the review, not changed here (outside the brief):

- The brief's 8 tests don't reach `sideload.py:58-59` ("the copy started but never finished") or the
  16-poll ceiling; only the throwaway script above did. The brief fixes the count at 8.
- For pre-flight ruling F5 (a large core's copy time): when the 4 s ceiling ends mid-copy, the
  `finally`'s force-stop kills RetroArch while it writes, so a truncated `<build>_libretro_android.so`
  stays in its cores folder (the copy writes `<dst>` in place, source lines 111-126; nothing removes
  it). reap records nothing, so the next run sideloads the core again, which truncates and rewrites the
  file (line 112), and fails the same way while the copy stays over 4 s.

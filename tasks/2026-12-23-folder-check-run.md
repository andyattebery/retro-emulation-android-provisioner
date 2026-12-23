# Run: the folder check

## Status: In progress
Started: 2026-12-23 07:49 CST · Updated: 2026-12-23 09:13 CST
Tasks 1 and 2 are built and reviewed; one finding of each is being settled, then Task 3.

## Goal
Build the approved plan's three tasks: `none` for a folder, a pick that stays listed until the app holds the folder, and a
wrong ROM folder named. End ready to merge: both suites pass and a review of the whole branch is clean. The plan
(`plans/2026-12-23-folder-check.md`) and the design (`plans/2026-12-22-folder-check-design.md`) are on the branch
`claude/old-project-survey-bae284`.

## Decisions
- **Each task by a fresh subagent on Opus, each reviewed by another,** then one review of the whole branch, as reap's earlier
  plans were run. This one file stands in for a task file for each.
- **The plan was tried first on a throwaway copy,** all three tasks. It does what the design says, but for four faults:
  - **`none` let `--move-files` take files along.** reap looked only at places it has a folder for, so with `saves: none` the
    saves in a folder shared with the states moved with the states, and with `roms: none` ROMs moved out of the folder ES-DE
    has picked. A place left alone is still looked at, as one for system files is.
  - **`roms: none` crashed** (`IndexError`) with a set of yours for MAME 2003-Plus, which looks for it only beside its games: the
    note names the ROM folder. With none, it ends before that.
  - **A pick you've made stayed listed for good** where the config says `/sdcard`: the plan compares names without case and no
    more. reap has a rule for this already, `_alike`, and now the picks go by it too.
  - **reap read and wrote an app's files under your spelling of a folder** instead of the app's. No device would show it, but
    it broke a test that isn't about the old silence, which the plan calls a fault in the change. So a grant is still
    returned as the app holds it, and `move` takes a pick as in place by any of the folder's names.
- **Two existing tests keep what they expect and get another set-up,** since a pick is no longer told once: one for a pick the
  plan didn't list, one for what reap records.
- **`known` holds each folder with the name it's shown by,** where the plan has it as a set in one place and with names in another.

## Progress
- 2026-12-23 07:52 CST: baseline at `e5c1325`: 2145 passed, 1 skipped, on 3.14 and 3.11.
- 2026-12-23 08:05 CST: the pre-flight. Code and tests are the plan's `8a4bd33`, unchanged. What differs:
  - `places.py`: `_grant` compares at 203-206 (the plan says 195-198), the list key at 243-246 (235-238);
  - `devices.md`: checks 21 and 29 say a pick is listed once; 41 doesn't;
  - ARMSX2's `roms/PS2` case passes before the change too: its pick is on record. It guards the compare;
  - of the plan's 63 failing cases, 62 expect the silence, the brackets or the new type. The other is the fourth fault above;
  - Neo Geo with its file supplied never names a ROM folder, so that case alone can't fail. It runs without the file too;
  - `main` has moved by two records since this branch was cut, no code.
- 2026-12-23 08:23 CST: Task 1, `65a410c`: `none` for `folders.roms`, `saves` and `states`. 2154 passed, 1 skipped on both.
- ~2026-12-23 08:37 CST: Task 1's review: every reader of a folder value copes with `none`, but **`roms: none` lets `--move-files` move your
  games:** reap no longer knows where they are, and with RetroArch's saves kept in `ROMs`, `plan` recommends moving the whole library.
  Reproduced. The design doesn't cover it, so the orchestrator was asked at 08:39.
- 2026-12-23 08:54 CST: Task 2, `c526010`: a pick reap can read back is listed on every run until it's made. 58 existing cases changed, the
  ones the trial had named. 2162 passed, 1 skipped on both.
- ~2026-12-23 09:11 CST: Task 2's review: **PPSSPP's data folder counted as picked once its files were in your folder,** after `--move-files`
  or a reinstall, with nothing picked. The design covers it, so it's being fixed here; the pre-flight had left it to the backlog.
  And ES-DE on its default ROM folder is never asked for: the orchestrator was asked.
- Backlog lines that touch the plan's files: the one on `places.py` comparing folders exactly (2026-12-22, system-files Task 8)
  is done by Task 2 and leaves, and so does the one on a silent second plan for PPSSPP found by its marker (2026-10-21).

## Open / blocked
- The merge into `main` is the orchestrator's, on the user's word.

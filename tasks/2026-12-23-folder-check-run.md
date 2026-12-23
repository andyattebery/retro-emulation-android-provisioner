# Run: the folder check

## Status: Done
Started: 2026-12-23 07:49 CST · Updated: 2026-12-23 11:32 CST
Built, reviewed task by task and as a whole, and fixed, on `claude/folder-check-2d9bba`. Ready to merge into `main`.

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
- **With `folders.roms: none`, `--move-files` moves only out of a folder an app uses by default.** Task 1's review found that it could move
  the whole games library otherwise. Decided by the orchestrator on 2026-12-23, from `docs/spec.md` (reap never moves files out of a folder
  something else uses), **not by the user, who has been told and may overrule it before the merge.** It goes by each app's own
  `folders.roms`. Cost: a saves folder you named yourself is yours to move by hand then. "By default" goes by the folder itself, not by how
  reap found it: RetroArch writes the folders it uses by default into its own file.
- **ES-DE is asked for its ROM folder too,** until it holds it: a ROM folder never counts as picked because it's the app's default. Also the
  orchestrator's answer: the user had decided the rule for all eight apps, and the design's row for ES-DE was a mistake, corrected on its
  branch. ES-DE's setup always asks for that folder (`plans/2026-10-14-esde-scanner-design.md`, the device check).
- **PPSSPP's data folder is listed until PPSSPP holds it, even with its files in it.** The design says every pick in the grant table is.
  The app's own `Android/data` folder is let off: it needs no pick, and the picker would refuse it.
- **`data_folder: none` is refused.** It was a folder called `none`, and `--move-files` would have moved PPSSPP's saves there. This work gives
  `none` its meaning, so it's settled here; whether `data_folder` should take it is the user's (backlog). For a folder, `none` counts in any
  case: `None` too.
- **The small points of all three reviews are fixed in one round,** and the review of the whole branch checks that round too.
- **Two existing tests keep what they expect and get another set-up,** since a pick is no longer told once: one for a pick the
  plan didn't list, one for what reap records.
- **`known` holds each folder with the name it's shown by,** where the plan has it as a set in one place and with names in another.
- **Smaller rulings:**
  - a folder you're asked to pick for another of an app's places isn't called wrong in its ROM pick; an app with a `folders.roms` of its own is
    still told when it has yours, or a system's folder in it;
  - ES-DE isn't warned about games it leaves in a system's own folder of the new ROM folder: it finds them from there too;
  - Dolphin's list counts an entry whose folder is gone as picked until Dolphin's next scan, as on `main` (backlog): the check would need another
    set-up in four existing tests;
  - `roms: none` is in the one config that all of `test_obtainium_commands.py` shares: without it, four of its other tests would pass on the exit
    code of a ROM pick, whatever the import does.

## Progress
- 2026-12-23 07:52 CST: baseline at `e5c1325`: 2145 passed, 1 skipped, on 3.14 and 3.11.
- 2026-12-23 08:05 CST: the pre-flight. Code and tests are the plan's `8a4bd33`, unchanged. What differs:
  - `places.py`: `_grant` compares at 203-206 (the plan says 195-198), the list key at 243-246 (235-238);
  - `devices.md`: checks 21 and 29 say a pick is listed once; 41 doesn't;
  - ARMSX2's `roms/PS2` case passes before the change too: its pick is on record. It guards the compare;
  - of the plan's 63 failing cases, 62 expect the silence, the brackets or the new type. The other is the fourth fault above;
  - Neo Geo with its file supplied never names a ROM folder, so that case alone can't fail. It runs without the file too;
  - `main` has moved by two records since this branch was cut, no code;
  - two backlog lines on the plan's files are done here and leave: `places.py` comparing folders exactly (2026-12-22, system-files
    Task 8), and a silent second plan for PPSSPP found by its marker (2026-10-21).
- 2026-12-23 08:23 CST: Task 1, `65a410c`: `none` for `folders.roms`, `saves` and `states`. 2154 passed, 1 skipped on both.
- ~2026-12-23 08:37 CST: Task 1's review: every reader of a folder value copes with `none`, but **`roms: none` lets `--move-files` move your
  games:** reap no longer knows where they are, and with RetroArch's saves kept in `ROMs`, `plan` recommends moving the whole library.
  Reproduced. The design doesn't cover it, so the orchestrator was asked at 08:39.
- 2026-12-23 08:54 CST: Task 2, `c526010`: a pick reap can read back is listed on every run until it's made. 58 existing cases changed, the
  ones the trial had named. 2162 passed, 1 skipped on both.
- ~2026-12-23 09:11 CST: Task 2's review: **PPSSPP's data folder counted as picked once its files were in your folder,** after `--move-files`
  or a reinstall, with nothing picked. The design covers it, so it's being fixed here; the pre-flight had left it to the backlog.
  And ES-DE on its default ROM folder is never asked for: the orchestrator was asked.
- 2026-12-23 09:24 CST: the PPSSPP fix, `f4a088a`. The re-review ran 1,184 PPSSPP situations: 252 plans had left out a pick still to
  make, and none does. 2166 passed, 1 skipped on both.
- 2026-12-23 09:52 CST: Task 3, `6e4aae9`: `(it has ROMs/psx)`. Right for all eight apps. Three existing expectations gained the brackets.
  2172 passed, 1 skipped on both. ~10:01: its review approved it, with five small points.
- ~2026-12-23 10:08 CST: both answers read in the orchestrator's transcript. It had replied at 08:39 and 09:13; replies are held until this
  session's turn ends, so they never arrived. One fix round started: both answers and eleven small points.
- 2026-12-23 10:34 CST: the fix round: `b4807ed` (`--move-files` with `roms: none`), `4dc118a` (ES-DE's ROM folder), `ecc3c2a` (the small
  points). Two more existing cases gained a pick nobody made. 2179 passed, 1 skipped on both. On a made-up RP5 with eight apps, `plan` goes
  from ten picks to "nothing to do" as each is made, and names a wrong one on the way.
- ~2026-12-23 11:09 CST: the review of the whole branch: ready to merge with fixes. 0 Critical, 1 Important (`data_folder: none`), 5 Minor.
  On 3,200 made-up devices no pick was missed or asked for in vain. On 3,040 more with `roms: none`, `--move-files` took games along only
  out of an app's own default folder. Fixed: the Important one and three Minor, `4800971` and `bc6079d`. To the backlog: the other two,
  with what the earlier reviews had left.
- ~2026-12-23 11:28 CST: the re-review of that wave: all fixed, and one fix too broad. ES-DE's false warning ("won't be seen after the change", above
  the pick that keeps the games in view) had gone together with a true one, for a `folders.roms` set one level too high. Narrowed in `23c82f9`.
- 2026-12-23 11:30 CST: 2181 passed, 1 skipped, on 3.14 and 3.11. Each of 26 ways of breaking the final code fails a test. The branch merges into
  `main` (`de6e485`) with no conflict, by `git merge-tree`.

## What `plan` prints
| the folder | `plan` |
|---|---|
| missing | `pick   armsx2   pick /storage/emulated/0/ROMs/ps2 as armsx2's roms folder`, on every run |
| wrong | the same line, ending ` (it has ROMs/psx)`, or ` (it has ROMs)`. A folder reap has no name for isn't named |
| right | nothing, by any of the folder's names. With nothing else left: "nothing to do" |
| `none` | nothing for that folder: no pick, no key, and no note of its own |

## Existing expectations: 64 cases changed of 2145
Counted by running the original tests on the finished code: 63 fail, and one was made stricter.

| cases | why |
|---|---|
| 51 | they gained a pick nobody made |
| 2 | `repeats=True` on the instruction |
| 3 | the brackets, ` (it has ROMs)` |
| 5 | about something else and in need of "nothing to do": `folders: {roms: none}` in their config, nothing else |
| 2 | another set-up, the same expectation (Decisions) |
| 1 | the list of setting types gained `folder` |

## Summary
- **Naming:** "the app holds the folder", "by any of its names" and "a folder the app uses by default" are the words in code, docs and tests alike. `none` is
  read in one place, `appdata.no_folder`.
- **Structure:** no new module. What a pick holds is read by one helper (`places._picked`), and `moving._alike` moved to `places.py`, where the picks need it.
- **Leftovers:** one line for the user and six for anyone in `tasks/backlog.md`; two old lines left it. The "folder check" line is on the plan's branch.
- **Goal:** met on the tests' device. What only a device shows: that each app's pick is where reap reads it (`docs/topics/devices.md`, checks 21, 29, 36
  and 41). If one isn't, its pick stays listed after it's made.

## Open / blocked
- The merge into `main` is the orchestrator's, on the user's word. The user may still overrule how `--move-files` behaves with `folders.roms: none`.
- `claude/sad-goldwasser-6a9925` (display plan 1) touches three of the same lines: whichever merges second has small conflicts in
  `docs/architecture.md`, `src/reap/appdata/__init__.py` and `tests/test_armsx2_plan.py`. Both sides' names stay; `load_controller` is `load_model` there.

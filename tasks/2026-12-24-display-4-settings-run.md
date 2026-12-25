# Display plan 4: building it

## Status: In progress
Started: ~2026-12-24 00:43 CST · Updated: 2026-12-25 17:45 CST
Tasks 1 to 8, 11 and 12, and 10 for the 865, are in `main`. Task 9 is in `main` too. Task 10 for the 8 Gen 2
waits on its device check.

## Goal
`plans/2026-12-24-display-4-settings.md`, approved by the user on 2026-12-24 ("Approve the plan"): Tasks 1 to 8 and 11 now; 9 and 10
when their device checks pass; 12 when display plan 3 is in `main`.

## Decisions
- **`main` and the system set (`c3b6e54`) are merged into this branch,** before the system set is in `main`: the plan the user
  approved starts from both, and the merge session, which the user gave the merge order to, said not to wait.
- **Built in this session, not by a subagent for each task:** the plan's code had already run as one commit for each task, so
  the independent reading went into the whole branch instead: two fresh Opus reviewers, one on the code, one on docs and data.
- **The device checks for Tasks 9 and 10** were asked of the RP5 run's thread, on the user's word there. The RP5 leaves on
  2026-12-24; checks 16 and 17 can also run on the Nova, and Vulkan's needs another Snapdragon 865 device.

## Progress
- 2026-12-24 00:47 CST: the base, 1953 passed on both Pythons. Each task: its tests failed first, as the plan said, then both suites
  green, then one commit. After Task 8: 2016 passed, 1 skipped. After Task 11: 2020 passed, 1 skipped.
- 2026-12-24 01:01 CST: both reviews in, no Critical finding in either. Fixed, each with a test that failed first where it is code:
  - **Important, code:** with no screen facts, `integer_scale: false` for one system or core was dropped while `retroarch.cfg` held
    `true`, since a key with no wanted value below compared as its stored default. It now compares as what the file below holds.
    The reviewer's random check of what RetroArch ends up with (330 devices, three configs each) finds nothing now; it had found this.
  - A game's file that beats a key only a core or system sets is noted; a built-in value yours beats shows `(unused)` in
    `config show`; the error for an unquoted `4:3` says to quote it. Three planted faults the tests missed have tests now.
  - Docs: four Important and eleven Minor, all fixed; `5676573`.
  - Left, in the backlog: a core with no stored facts, and the size note under `stretch`.
- 2026-12-24 01:01 CST: 2026 passed, 1 skipped, on 3.14 (this folder's default) and 3.11.
- 2026-12-24 02:37 CST: Task 12, on `main` with plan 3 in it (2330 passed): built, 2331 passed. A fresh reviewer read it against both apps' sources
  at their reviewed commits: every value maps to the right one. Fixed from it: `auto` could give hakuX 5x, which it doesn't have,
  so nothing was asked; it now stops at the largest the app's stored scan lists. A key a by-hand line names that loses its values is
  Broken. Check 54 covers the filter and the backend too. 2333 passed, 1 skipped, on 3.14 and 3.11.
- 2026-12-24 12:05 CST: Task 10 for the 865. Check 52 passed on the RP5 on 2026-12-24, the user's words "both n64 and saturn work", recorded by the
  shader S3 thread (`tasks/2026-12-24-shader-plan-s3.md` at `4eace4e`) and the RP5 run's. The plan says to add one family's line
  alone where only one passed. 2334 passed, 1 skipped, on 3.14 and 3.11.
- 2026-12-24 12:21 CST: Task 9, on the user's "Turn it on now", with checks 53, 16 and 17 unseen; they were told what each costs if wrong. Three
  shader tests had assumed no system gets whole steps on their made-up screen; they have a 1080-line one now. 2456 passed, 1
  skipped, on 3.14 and 3.11.

## What differs from the approved plan
- Task 9 was built before its device checks, on the user's word.
- `Fit.largest` and `for_route` (Task 12's review).
- The fixes above, and the doc sentences the review corrected.
- `main` and the system set were merged in here first, on the merge session's word.

## Summary of the final read
- **Naming:** `Fit`, `Derived`, `InEffect`, `_Level` and `answers` are used the same way in code and docs.
- **Structure:** rules are one module with one handler each, as encoders are; nothing else names a display setting.
- **Leftovers:** Tasks 9 and 10, each with a backlog line; two small ones from the review.
- **Goal:** a config's `display.*` reaches RetroArch, Dolphin, PPSSPP and Flycast, and melonDS, WatermelonDS, ARMSX2 and hakuX by hand. Not seen on a
  device yet.

## Open / blocked
- Task 10 on the 8 Gen 2: check 52 there.
- Checks 53, 16 and 17, which Task 9's default rests on: the RP5 run's thread has the steps, on the user's word.
- Whether Dolphin's first launch makes `GFX.ini` (check 25): the RP5 has the file, 0 bytes, but had been
  opened by hand by then.

## The Nova, read only, 2026-12-25 17:45 CST

- Its screen as held is 1280x960 (`real`), 1280x912 inside its bars (`app`), 60 and 120 Hz, at 60 now. RetroArch 1.22.2 is on `gl`; its
  two other whole-number keys are at 0, as the rule needs. The card has N64, Saturn, SNES and NES games, and Saturn BIOS files.
- `RetroArch/config/Snes9x/Snes9x.cfg` is the one `reap apply` made there on 2026-11-09, with the Nintendo layout; `retroarch.cfg` has the
  Xbox one. So check 17 needs a look at one SNES game and one other.
- None of checks 52, 53, 16 and 17 is answered by a read: each needs a game started.
- **Check 53 is best done with the NES there:** 4x is 960 lines if RetroArch has the whole screen, 720 if it has 912 lines. A Game Boy
  is 6x either way.
- `reap plan` with this config lists four cores to install, `video_driver` to `vulkan`, `video_scale_integer` for the NES, the N64 and the
  SNES, five Saturn files to copy, and nothing else. It holds the screen itself, since the Nova's stored facts have none yet.

```yaml
system_set: none
systems:
  nintendo_64: {enabled: true}
  sega_saturn: {enabled: true}
  nintendo_snes: {enabled: true}
  nintendo_nes: {enabled: true}
cores:
  snes9x: {settings: {controls: {layout: nintendo}}}
apps:
  obtainium: {install: false}
  retroarch: {hold: true, settings: {display: {backend: vulkan}}}
settings:
  folders: {roms: /storage/6AA3-1574/ROMs, system_files: /storage/6AA3-1574/BIOS, saves: none, states: none}
updates: {apps: false, cores: false}
obtainium: {import: false}
profiles:
  - name: nova-screen
    match: {model: "Retroid Pocket Nova"}
    screen:
      probed: {model: "Retroid Pocket Nova", fingerprint: "read by hand", android: 13, date: "2026-12-25"}
      screens: [{name: "Built-in Screen", held: [1280, 960], panel: [960, 1280], rates: [60, 120]}]
```

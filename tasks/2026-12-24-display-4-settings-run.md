# Display plan 4: building it

## Status: In progress
Started: ~2026-12-24 00:43 CST · Updated: 2026-12-24 01:01 CST
Tasks 1 to 8 and 11 are built on `claude/display-plan-4-bf84e3`; reviewed, the findings fixed, ready for the merge session.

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

## What differs from the approved plan
- The fixes above, and the doc sentences the review corrected.
- `main` and the system set were merged in here first, on the merge session's word.

## Summary of the final read
- **Naming:** `Fit`, `Derived`, `InEffect`, `_Level` and `answers` are used the same way in code and docs.
- **Structure:** rules are one module with one handler each, as encoders are; nothing else names a display setting.
- **Leftovers:** Tasks 9, 10 and 12, each with a backlog line; two small ones from the review.
- **Goal:** a config's `display.*` reaches RetroArch, Dolphin, PPSSPP and Flycast, and melonDS and WatermelonDS by hand. Not seen on a
  device yet.

## Open / blocked
- Tasks 9 and 10: device checks 17 and 16, and 52. Task 12: display plan 3 in `main`.

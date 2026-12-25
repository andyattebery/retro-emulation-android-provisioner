# Review fixes: the settings step and its docs

## Status: Done
Started: 2026-12-25 16:39 CST · Updated: 2026-12-25 17:49 CST
Every finding is fixed, each with a test that failed first; both suites pass. Merged into `main` as `1b4121c`.

## Goal
Fix what `tasks/2026-12-24-review-of-the-deadline-work.md` found in `src/reap/settings/` and in `docs/topics/settings.md`, `writing.md`
and `defaults.md`: A2, A3, A4, A6, A7; C1, C5, C6, C7, C12, C13; and the planted faults (E) there that no test noticed. Each
is reproduced first. Not ours: `src/reap/obtainium/`, `src/reap/scan/`, `src/reap/config/` and their docs.

## Decisions
- **A3: RetroArch itself and a core get no answer from the whole-number rule,** where they got false. Why: `true` promises whole
  steps where they nearly fill the screen, and one false for the whole app also reached what no rule had looked at (a game in a
  subfolder, a system that isn't enabled). settings.md already said that a setting is left alone where a rule has nothing to go
  by, and false for "no one size" was its one exception. The design (`plans/2026-12-22-display-first-pieces-design.md:380`) had
  asked for false in `retroarch.cfg`, on the assumption that it held false already ("false is RetroArch's own", :501).
  - Cost: on a device where you turned it on in the menu, each enabled system it doesn't suit gets a file of its own (26 with
    the whole set on an RP5), where one line in `retroarch.cfg` did it. With RetroArch's own false, nothing changes.
  - Rejected: keeping the write and printing a reason beside it. It quiets the finding and still turns off what you turned on.
- **A system whose games each have their own size still gets false** at a share above 0, now with why. Left alone instead, its file
  would keep a `true` from a share of 0 after you took that share out of your config.
- **A4: a share of 0 gives true without a size,** for a system and not for the app: written to `retroarch.cfg`, it would stay
  there after the share was gone.

- **A2, the user's answer: "Keep theirs"** (2026-12-25 16:47 CST, on a card; the orchestration record in `main`, `69fb89d`). A
  built-in look is skipped for a system a shader of the user's covers, with a note; a look from the config is written.
  - "Covers" is what RetroArch would load once this apply has run: a core's preset before the app's, one that isn't reap's, with
    the switch on there on the device. With the switch off nothing is covered, and the look is written.
  - A system that already has its look from reap keeps it when the user later saves a shader for all of RetroArch.
  - To turn it round: `Looks.level` in `src/reap/settings/shaders.py`, the two lines after `_yours_below`.
- **A7, a cut-off preset: `state.json` records a preset as begun just before the file is written.** The cause was that the record
  came only after a write that worked. Rejected: taking any file that is the start of reap's text for reap's, which also fits a
  preset RetroArch saves with a `#reference` line alone; and a rename in place of the copy, which can't be used over a file
  that is there (devices.md, check 13). This adds `begun` under `presets` in `state.json`, with no format bump, and touches
  `src/reap/state.py`, which no thread was given.
- **The switch follows the preset:** a look whose preset is a problem line, refused or unreadable, leaves the switch alone.

## Findings
| finding | reproduced | what was done | test |
|---|---|---|---|
| A2 | yes | a built-in look leaves a system that the user's own shader covers; `plan` names the shader and the systems | `test_settings_shaders.py`, the last section |
| A3 | yes | no answer from the rule for RetroArch itself or a core | `test_whole_steps_you_turned_on_in_retroarch_…` |
| A4 | yes, all four systems | a share of 0 gives true without a size | `test_a_share_of_0_scales_every_system_in_whole_steps` |
| A6 | yes | a key reap wants no value for below compares with what `retroarch.cfg` holds | `test_with_overrides_off_only_a_value_…` |
| A7, the switch after a refusal | yes | no switch | `test_a_look_reap_refuses_…`, `test_a_preset_that_cannot_be_read_leaves_the_switch_alone` |
| A7, RetroArch left open | only where a preset is all there is to write: else the next file's write closes it | closed after a launch that failed, as the first run's already was | `test_an_unpack_that_fails_to_start_still_closes_the_app` |
| A7, a cut-off preset | yes, new and rewritten, cut at 0 bytes, mid-line and at a line's end | recorded as begun; written again | `test_a_preset_reaps_own_write_cut_off_is_written_again` |
| C1, C5, C6, C7, C12, C13 | yes, each read against the code or the results table | the sentences corrected. C5's code was wrong as well (A4) | |
| E: unpacking with no preset to write | passes unnoticed | a test | `test_retroarch_is_not_opened_to_unpack_…` |
| E: the unpacking judged by the planned build | the same | a test | `test_apply_judges_the_unpacking_…` |
| E: the chain check of the first preset only | the same | a test | `test_every_preset_of_a_built_in_look_is_walked` |
| E: the last screen for the first | the same | a test | `test_the_first_screen_is_the_one_whole_steps_go_by` |
| E: `rescope`'s folder guard | the same | a test of the function: nothing in reap reaches the line | `test_a_folders_key_stays_out_of_a_cores_file` |
| E: no empty config on a real chip | true | an RP5 with its chip, screen and controller, planned, applied and planned again | `test_an_empty_config_on_an_rp5_settles_in_one_apply` |

**Found on the way:** the shader tests' stand-in for a `retroarch.cfg` with no `video_driver` line still had one, so the test of
"no line: the stored default" tested nothing. Fixed; RetroArch's stored driver default changed to `vulkan` now fails the RP5 test.

## Progress
- 2026-12-25 16:39 CST: read the review, the settings code, the three docs, the display design and the shader tests.
- 2026-12-25 ~16:43 CST: all reproduced on made-up devices, by one script over the tests' fakes:
  - A2: with a `global.slangp`, and with a `Snes9x/Snes9x.slangp`, of the user's: thirteen new presets, no note about either.
  - A3: `retroarch.cfg video_scale_integer 'true' -> 'false'`, no reason, and seven systems' files `true`.
  - A4: no line and no note for the Neo Geo, the Saturn and both arcade systems; `true` for the SNES.
  - A6: "the settings for nintendo_snes won't take effect" with `false` in the config and in `retroarch.cfg`.
  - A7, a refused look: the switch is still set true. A7, the unpacking: RetroArch was closed only because another file of its
    was written afterwards; with a preset alone to write, nothing would close it. A7, a cut-off preset: the next run says it
    "isn't one reap wrote".
- 2026-12-25 ~16:44 CST: baseline, 2490 passed and 1 skipped on 3.13.
- 2026-12-25 16:46 CST: A3, A4 and A6 fixed, each with a test that failed first; settings.md and writing.md say it. 3.13: 2501 passed, 1 skipped.

- 2026-12-25 ~16:46 CST: A7's three paths fixed.
- 2026-12-25 ~16:48 CST: A2's note built for either answer; the doc rows corrected.
- 2026-12-25 ~16:53 CST: the tests for section E; 18 faults planted one at a time in scratch copies, 16 caught at first, and the two missed
  (the stored driver default, a note at a share of 0) caught after a test was added or fixed.
- 2026-12-25 ~16:55 CST: the user's answer on A2 read in `main`'s record and built; six more faults planted, five caught. The sixth
  changes nothing a plan shows: the check it removes saves a read.
- 2026-12-25 16:57 CST: the orchestration session's message with the user's answer in full came. Added what the build lacked: the note
  says how to get the look, a test for a cut-off file at each level and for a shader the user removes, and the docs say that
  RetroArch's load order is unseen. `devices.md` has no open check for that order and isn't this thread's file: the row is in the report.
- 2026-12-25 17:45 CST: read on the user's Retroid Pocket Nova (RetroArch 1.22.2, versionCode 1763607214), reads only:
  - **No shader of the user's is in use there.** RetroArch's config folder, `RetroArch/config` on internal storage, holds `Snes9x/Snes9x.cfg` (four
    face binds), `mGBA/mGBA.opt` and an empty `remaps`: no preset at any level. The driver is `gl` and the switch false, so "keep theirs" has nothing
    to act on.
  - **No `.glslp` or `.cgp` anywhere** on internal storage or the card, so this device can't bear on the backlog's line about the older form.
  - The card's `Android/data` folder of RetroArch holds an earlier setup's `config`, which RetroArch doesn't read now (`rgui_config_directory` is the
    internal one): 15 presets, every one a system's own folder's, none a core's or global.
  - The bundle's record is the installed versionCode, and `bundle_assets_dst_path` is the `dataDir`, as on the RP5.
  - Check 64 can't be read. Its steps, with the second half of check 56, are a script for the shared device session: `check64.sh` in the notes folder,
    run only against a stand-in `adb`. It works on a copy of `retroarch.cfg` in a folder of its own and tints the picture red, green or blue by level.
- 2026-12-25 17:49 CST: no device session: the user declined the threads' checks ("these checks are really dumb. we already know reap can write
  successfully to retroarch config files at the different levels of its waterfall"). `check64.sh` is deleted, never run on a device. The source
  settles check 64: `gfx/video_shader_parse.c:2843-2927` (`video_shader_load_auto_shader_preset`) tries the game's, the folder's, the core's and
  `global`, and returns at the first found; reap's RetroArch scanner holds that at every scan. The `.glslp` question is settled too: only the OpenGL
  driver loads those (the same scanner's notes), so one stops loading under Vulkan.

## Open / blocked
No device check waits on this work. Leftovers are in `tasks/backlog.md`, "From the review's settings fixes". The
backlog's line on the thirteen doc sentences still counts these six: the other threads' rows close it.

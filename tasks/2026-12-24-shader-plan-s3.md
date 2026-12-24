# Shader plan S3: the setting, the table of names, the preset for one pack preset, the switch

## Status: In progress
Started: 2026-12-24 09:49 CST · Updated: 2026-12-24 11:47 CST
Tasks 1 to 7 are built and committed, 2438 tests pass on 3.14 and 3.11. S-f is set up and waits for the user's ready. A fresh Opus reviewer is reading the branch. Task 9, the thirteen defaults, waits on S-f. Baseline: 2333 passed, 1 skipped.

## Goal

Write the implementation plan for shader plan S3 (`plans/2026-12-24-display-shaders-design.md`, sections 4 and 5, and
its Cost line for S3), get the user's approval, build it on `claude/shader-s3-setting-ba8746`, have a fresh Opus
reviewer read the branch, run the device checks with the user or list them as waiting, and tell the orchestration
session the branch and commit. The user asked for it on 2026-12-24 ("Start S3"). No merge, push or rebase here.

The plan: `plans/2026-12-24-shader-s3-setting-and-preset.md`.

## Decisions

- **The plan carries decisions, interfaces and tests, not the whole code.** The earlier plans held every line because
  subagents built them. This session builds S3 itself, so the plan is what a reader can't work out alone, and the
  branch is the code. One fresh Opus reviewer reads the whole branch at the end.
- **Where the config loads the shader facts:** only when one of your tiers sets something under `shaders:`. The
  built-in table is checked by a test and by `reap-scan shaders scan`'s Broken lines; `plan` and `apply` load the
  facts when RetroArch has a look to write. So `reap config show` and `reap pack` on a config that names no look of
  its own don't pay the 0.08 s. Why not at every load: the merged built-in table is the same on every run, so
  checking it at run time re-proves what the test proves.
- **Both forms of a preset are compared in S3,** a `#reference` file and one that lists its passes, by one function.
  S3 only writes the first, and could have treated the second as "reap can't follow it". Taken because the promise
  "leaves a preset that isn't the one it last wrote, and says what differs" is weaker without it, and S4 needs it
  anyway. Cost: about 150 lines and RetroArch's pass defaults read from `video_shader_parse_pass`.
- **The mapping's `shader:` block names two more keys than the design's three lines:** the key that records the
  unpacking and the key that says where it went. The step names no app, so the two RetroArch keys the design's text
  uses have to be data. They are a maintainer's lines in the mapping, as `first_run` is; `uses()` lists them, so a
  scan says Broken when one goes.
- **A preset is held, not written, while RetroArch's record isn't the installed build's.** The design says `apply`
  opens RetroArch and waits, and the outcome is pending if the record still isn't there; it doesn't say whether the
  presets are written then. Held: a preset that names files that aren't there shows an error in every game.
- **A look of several presets is refused until S4,** with a message that says so, as `cores.<core>.options` is.

## What the reading found

- **Check A is `devices.md` check 52,** RetroArch's two OpenGL ES cores under Vulkan, and it hasn't run: no result,
  and `tasks/backlog.md` has plan 4's Task 10 waiting on it for both chipsets. So no chipset profile sets
  `display.backend: vulkan`, and `video_driver` is `gl` on every device by default. S3's own checks set Vulkan in the
  config they run with.
- **The RP5 is connected** (read only, 09:55 CST): RetroArch 1.22.2, versionCode 1763607214, installed today,
  `dataDir=/data/user/0/com.retroarch.aarch64`. Its `retroarch.cfg` has `bundle_assets_dst_path` the same,
  `bundle_assets_extract_last_version = "1763607214"`, `video_shader_dir = "/data/user/0/com.retroarch.aarch64/shaders"`,
  `video_driver = "gl"`, `video_shader_enable = "false"`, `video_shader_preset_save_reference_enable = "true"`. Its
  config folder holds only `remaps`. Games are on the card, `/storage/67C1-2C82/ROMs`. The plan 4 record says the RP5
  leaves on 2026-12-24.
- **That reading answers two halves of checks already:** S-a's "`dumpsys package` prints `dataDir`, and
  `bundle_assets_dst_path` is the same", and S-c's "the versionCode after the unpacking".
- **RetroArch saves the config as the unpacking ends** (`menu/menu_driver.c:3745`, `CMD_EVENT_MENU_SAVE_CURRENT_CONFIG`
  in `bundle_decompressed`), so reap can wait for the record by reading `retroarch.cfg` while RetroArch runs.
- **A `#reference` RetroArch writes may not be the path reap wrote:** it stores the shorter of a relative path and one
  abbreviated with `:` for its application folder or `~` for home (`libretro-common/file/file_path.c:1271-1311`,
  `config_file.c:407-421`). Check S-d shows which it is on Android; the compare follows an absolute and a relative
  path, and takes anything else for a preset it can't follow, which is left.
- **A saved number is `%f`,** six places (`config_file.c:1348-1354`).
- **The design's lines for S3 read as cited** at `69a4f0e`: `video_shader_parse.c:2782-2795`, `:2843-2927`,
  `:3089-3090`, `:3119`, `:1161-1204`, `:1563-1621`; `menu_driver.c:3722-3749`, `:3799-3821`;
  `platform_unix.c:1630-1637`.

## Progress

- 2026-12-24 10:01 CST: read `CLAUDE.md`, `docs/spec.md`, `docs/architecture.md`, the design and its review, the S1
  and S2 hand-overs in the shared notes, the backlog's S3 lines, `settings.md`, `configuration.md`, `defaults.md`,
  `writing.md`, `retroarch.md`, the config package, `reap.appdata` (`settings`, `mapping`, `shaders`, `apps`), and
  `reap.settings` (`scoped`, `places`, `files`, `wanted`, `formats`, `step`), `reap.state`, `reap.device.facts`.

- 2026-12-24 10:04 CST: the plan is written, `plans/2026-12-24-shader-s3-setting-and-preset.md`: ten tasks, the docs
  first, the device checks as Task 8 and the thirteen systems' defaults as Task 9, after the checks that gate them.
  Five of the seven checks need no code, so the plan puts them before Task 1 while the RP5 is here.

- 2026-12-24 10:24 CST: the user approved the plan and chose the by-hand checks first ("Approve, checks first").
  On the RP5, with RetroArch closed: `retroarch.cfg` copied to the scratchpad (114,223 bytes), and
  `RetroArch/config/Snes9x/snes.slangp` (the three lines) and `snes.cfg` (`video_shader_enable = "true"`) pushed.
  `retroarch.cfg` still has `video_driver = "gl"` and the switch false. Asked the user for S-g.

- 2026-12-24 11:02 CST: **S-g, as far as it can be seen:** under `gl`, with the preset and the switch in place, the
  user started an SNES game: "it looks fine". Both files are byte for byte what was pushed. Nothing in logcat about
  shaders (RetroArch's logging is off). Not shown: that RetroArch read `snes.cfg` at all, which S-b shows.

- 2026-12-24 11:02 CST: on the user's "Yes, switch to Vulkan": RetroArch closed (Home, 3 s, force-stop);
  `retroarch.cfg` was byte for byte the 10:24 copy; `video_driver = "vulkan"` written by a push beside it and a `cp`
  into it, owner `u0_a102` kept, read back the same. Asked the user for S-a and S-b: an SNES game, then an NES game.

- 2026-12-24 11:08 CST: **S-a passed, and S-b's first half:** under Vulkan the SNES game had the CRT look and the NES
  game was plain ("Yes, both as expected"). So a `#reference` in the config folder to
  `<dataDir>/shaders/shaders_slang/…` loads, and `video_shader_enable = "true"` in a content folder's override works
  while `retroarch.cfg` holds false, for that folder only. **S-e passed:** after both games and RetroArch closed,
  `snes.slangp` and `snes.cfg` are byte for byte what was pushed, and `retroarch.cfg` is unchanged (its time is still
  11:02). RetroArch made `Snes9x/Snes9x.opt` and `Mesen/Mesen.opt` in the config folder on its own.
- 2026-12-24 11:08 CST: two other sessions were working on the RP5 run (`d1-rp5-run`, `k1-retroarch-controls`); told
  both of the temporary Vulkan line and the two files, so a `reap plan` there isn't a surprise.

- 2026-12-24 11:11 CST: **S-d passed:** the user changed Saturation and chose Save Content Directory Preset ("Done,
  saved"). RetroArch wrote over the file adb had made (the shell user's, in shared storage), at 11:11. It kept the
  `#reference` line as the same absolute path, not a relative or abbreviated one, and wrote `warpY = "0.000000"` then
  `sat = "1.200000"`: the shader's order, `%f`, LF endings, 146 bytes. It wrote `sat` at 1.2, which is what the pack
  preset gives alone, so RetroArch doesn't leave out a number equal to the referenced preset's; the compare reads
  values and doesn't care. `snes.cfg` and `retroarch.cfg` were untouched: RetroArch didn't write the switch anywhere.
- 2026-12-24 11:12 CST: set up S-b's second half: `Snes9x/Snes9x.slangp` (the three lines) and `Snes9x/Snes9x.cfg`
  (switch true) pushed, `snes.cfg` now `"false"`, `snes.slangp` removed (the saved copy is in the scratchpad). The
  D1 session asked for what N64 and Saturn games show under Vulkan (`devices.md` check 52); asked the user for both
  in the same step.

- 2026-12-24 11:17 CST: the user asked what the last step was for. Told them: the N64 and Saturn starts decide
  whether Vulkan can be RetroArch's default on this chip, and the SNES start only re-confirms what the source says and
  the first half showed, so it can be skipped. They ran the two: "both n64 and saturn work". **`devices.md` check 52
  passed on the RP5** (Snapdragon 865): RetroArch made `config/Mupen64Plus-Next/Mupen64Plus-Next.opt` at 11:15 and
  `config/YabaSanshiro/` at 11:16 with `video_driver = "vulkan"`. Passed on to the D1 session, which plan 4 asked.
- 2026-12-24 11:17 CST: **S-b's second half didn't run:** the user gave no word on the SNES game, and I had called it
  skippable. That a folder's `false` stops a core's preset rests on `video_shader_parse.c:3089-3090` and on the first
  half, which showed the folder's switch is read.
- 2026-12-24 11:18 CST: cleaned up. `retroarch.cfg` is byte for byte the 10:24 copy (`video_driver = "gl"`), by the
  same push and `cp`; `Snes9x.slangp`, `Snes9x.cfg` and `snes.cfg` removed; RetroArch closed. RetroArch's own
  `Snes9x.opt`, `Mesen.opt`, `Mupen64Plus-Next.opt` and the empty `YabaSanshiro/` stay. Told D1 it can go on.

- 2026-12-24 11:38 CST: **Tasks 2 to 7 built,** code before docs so S-f could run while the RP5 is here; one commit
  each, its tests with it: `2500d01` the type and the table in the config; `162ddb3` the mapping's block and
  `dataDir`; the preset by what it loads (37 tests); `c0c6aa9` conditions at a level and the record; `36b71eb` the
  step (30 tests on a fake handheld); `c0eae38` the three names, the Nova's numbers and Broken. 2438 passed, 1 skipped
  on 3.14 and on 3.11. `reap-scan shaders scan --apk <reap's cached APK>` says "No change", nothing Broken.
- 2026-12-24 11:41 CST: **S-f set up.** A copy of the RP5 run's workspace in the scratchpad, its config with Vulkan for
  RetroArch and a look for the SNES, the Game Gear and the Game Boy. `reap plan` from this branch, against the RP5,
  lists the seven lines the design's worked plan has for three systems, and the pack's note. It also lists changes that
  aren't S3's, because the RP5 was set up from another branch: a core update for fbneo, PPSSPP's and Flycast's
  fast-forward binds back to what `main` gives, Flycast's resolution. So S-f doesn't run a full `reap apply`: a
  harness in the scratchpad (`tools/sf.py`) plans as `reap plan` does and hands `SettingsStep.apply` only RetroArch's
  seven lines. Its dry run prints exactly those.

- ~2026-12-24 11:42 CST: the RP5 run's thread said its own `reap apply` had finished at 11:20 and that RetroArch is free
  for S-f once the user says ready here. It asks that an undo go by key, never by an older copy of `retroarch.cfg`
  (its apply turned the on-screen controls off), and that the driver go back to `gl` and the looks come out again
  unless the user says, in their own words, to keep them.
- 2026-12-24 11:46 CST: **Task 1, the docs,** `49661db`: spec.md, architecture.md, and settings, configuration,
  defaults, scanning, writing, devices and retroarch under topics. devices.md has the seven checks as 55 to 61, with
  what the by-hand sitting showed for 55, 56, 57, 58, 59 and 61.
- 2026-12-24 11:46 CST: a fresh Opus reviewer was started on `0d8a0e7..49661db`, with the design, the plan and the
  cases to work through, and none of my conclusions.

## Decided while building

- **Code before docs.** The plan has the docs as Task 1. They moved after Task 7 so that S-f could run while the RP5
  is connected; the plan's schemas and rules stood in for them.
- **`quiet` isn't needed.** The plan gave a level a set of keys to leave out of the notes that name systems. The
  switch is added only past the point where overrides are known to be on, so those notes never see it; the
  overrides-off note asks the looks directly which levels have a look of yours.
- **The notes that name systems count only a value of yours** (`_sets`): all three, for every setting, not the look
  alone. Until now nothing built in was set for a system or a core, so nothing else changes.
- **A preset reap can't parse is one it leaves,** not a file it can't read: the format handler never fails, and
  `loaded_text` says why in the note.
- **A look's number is compared as the file gives it back,** six places: a finer one in the config would otherwise be
  rewritten on every run.
- **`reap apply` on a device set up from another branch isn't S-f's way in.** See 11:41 above.

## What the by-hand checks showed

| | result, on the RP5, RetroArch 1.22.2 (1763607214), 2026-12-24 |
|---|---|
| S-g | passed as far as it shows: under `gl` an SNES game "looks fine" with the preset and the switch in place; both files unchanged |
| S-a | passed: the three-line preset that names `<dataDir>/shaders/shaders_slang/…` loads under Vulkan. `dataDir` and `bundle_assets_dst_path` are the same |
| S-b | first half passed: the switch in `Snes9x/snes.cfg` gave SNES games the shader and left an NES game plain, `retroarch.cfg` at false. Second half not run |
| S-e | passed: two games and a quit left the preset, the override and `retroarch.cfg` byte for byte |
| S-d | passed: RetroArch saved over the file adb made; the `#reference` stays the absolute path; numbers as `%f`; it writes a number even where it equals the referenced preset's |
| S-c | half: the record is the versionCode after the unpacking. The timing needs a fresh install |
| S-f | needs the code |
| 52 | passed on the Snapdragon 865: an N64 and a Saturn game under Vulkan, "both n64 and saturn work" |

## Open / blocked

- S-f waits for the user's ready. The RP5 is a gift for tomorrow, so it is today or on another device.
- Task 9, the thirteen systems' looks, waits on S-f.
- The review's findings.
- S-c's timing waits for a fresh install of RetroArch on any device.
- The device checks S-a to S-g wait for the user's "ready".

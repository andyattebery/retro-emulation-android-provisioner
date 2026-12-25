# Shader plan S3: the setting, the table of names, the preset for one pack preset, the switch

## Status: Done
Started: 2026-12-24 09:49 CST · Updated: 2026-12-25 17:47 CST
All of S3 is in `main` (`d3a3c33`). The RP5 keeps Vulkan and three looks from check S-f, by the user's choice.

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

- 2026-12-24 11:59 CST: **the review,** by a fresh Opus reviewer that read the branch against the design and the plan
  and ran its cases against the shipped data: eleven findings, none against the design. Each was checked against the
  code and all eleven were taken, each with a test that names its case; `3e1ad49`, and `35a64f1` for what my own last
  read found (a field written and never read, two names for the switch's key).
  1. A preset that is the config's look already was never put on record when nothing else was in the plan, so it could
     never become reap's again. `plan` now lists it, `record … reap takes it as its own`, and that counts as a change.
  2. RetroArch was left running when a first run and the unpacking both opened it in one `apply`.
  3. `.nan` or `.inf` as a number crashed `plan`; so did such a number in a preset on the device. Refused in the config;
     shown as text from a device.
  4. An upgrade of RetroArch in the same run: `plan` judged the unpacking by the build before the upgrade.
  5. A fresh install with a look gave "not in the plan" failures for files the plan had said follow later: now one
     pending outcome, "run reap again".
  6. The driver note advised the app's own setting where a core's own driver was what kept the look out.
  7. A preset changed between `plan` and `apply` was left without a word: now a failed outcome saying so.
  8. A core's own `video_shader_enable = "false"` on the device reached a system whose core look couldn't load.
  9. reap's own file was called "changed on the device" once the facts no longer followed it: the very text reap wrote
     is reap's to rewrite.
  10. `none` for one system of an app with no file per folder printed that app's note.
  11. A leftover `retroarch.cfg` with RetroArch not installed yet was a problem line.
  Its list of faults no test caught gave six more tests (a driver an override holds, the level below counted only where
  it loads, the overrides-off note, a lookless system's own preset, a launch the device refuses, the original kept).
- 2026-12-24 12:03 CST: both suites, 2454 passed and 1 skipped, on 3.14 and on 3.11. The backlog has what S3 closes
  taken out (four lines) and eight lines added. S-f's dry run on the RP5 still lists the same seven lines.
- 2026-12-24 12:07 CST: the orchestration session merged the branch into `main` at `4eace4e`, with no conflicts; it reports 2454
  passed and 1 skipped on the merged tree. A Task 9 after S-f goes to it as a new head, for a follow-up merge.
- 2026-12-24 12:31 CST: **S-f, the writing half.** On the user's "Ready", and with the RP5 run's thread told: the harness's first
  two dry runs hung on a connection to GitHub (the pack's release, nothing of the device's), so it now plans RetroArch's
  settings alone, from the cached APK, with no network. Its `apply` wrote the seven lines through `SettingsStep.apply`,
  all ok: `video_driver` to `vulkan`, the switch in `Snes9x/snes.cfg`, `Genesis Plus GX/gamegear.cfg` and
  `Gambatte/gb.cfg`, and the three presets. Read back: the presets are the `#reference` form (`crt` with its two
  numbers, the other two the reference alone); `retroarch.cfg` kept its owner and still has `input_overlay_enable =
  "false"`; `Snes9x/Snes9x.cfg` still has the RP5 run's four binds. A second plan lists nothing. Asked the user to look.
- 2026-12-24 12:44 CST: **S-f passed** for one system of each look: the user started an SNES, a Game Gear and a Game Boy game,
  "All three look right". The presets and overrides were byte for byte what reap wrote afterwards (their times still
  12:31), and a second plan listed nothing. **Task 9:** the thirteen systems' looks are in `defaults.yaml`, with a test
  that names them, one for an empty config on Vulkan (thirteen presets, thirteen switches, nothing in `retroarch.cfg`),
  one on `gl` (the one note) and one for `none` under `settings:`. Two older tests met the built-in looks: the display
  test's "no note about display" now leaves the driver note aside, and the shader tests' second system is the Master
  System, which has no look. Both suites: 2458 passed, 1 skipped, on 3.14 and 3.11.
- 2026-12-24 12:52 CST: the orchestration session merged `e9299eb` into `main` (`d3a3c33`; it reports 2460 passed, 1 skipped). `main`
  had meanwhile made Vulkan RetroArch's backend on the Snapdragon 865 and turned whole-number scaling on, so on an 865 an
  empty config now sets Vulkan and writes the thirteen presets. It corrected two passages of mine that said no profile
  sets Vulkan (defaults.md, the backlog) and gave a plan 4 test the driver-note exclusion. I named one more stale
  sentence to it, spec.md's Planned line on Vulkan; none of this branch's tests assume `gl` on every device.
- 2026-12-24 13:02 CST: asked whether to put the RP5 back or keep the looks on it, the user said "Keep the looks". Nothing more was
  written. Left on the RP5: `video_driver = "vulkan"` in `retroarch.cfg`, and the six files of 12:31 (a preset and a
  one-key override each for the SNES, the Game Gear and the Game Boy). Told the RP5 run's thread, with the user's words.
- 2026-12-25 17:47 CST: **the Nova, read only,** at the orchestration session's word that the user connected it for threads with open
  device questions (serial `6624e18`, QCS8550, SDK 33; RetroArch 1.22.2, versionCode 1763607214, installed 2026-10-12,
  not running). Nothing was written, opened or closed.
  - `dumpsys package` gives `dataDir=/data/user/0/com.retroarch.aarch64`; `retroarch.cfg` has `bundle_assets_dst_path` the
    same, `bundle_assets_extract_last_version = "1763607214"`, `video_shader_dir` under it, `video_driver = "gl"`,
    `video_shader_enable = "false"`, `auto_shaders_enable` and `auto_overrides_enable` true. So check 55's read half and
    check 57's "after" hold on a second model; the timing still needs a fresh install.
  - RetroArch's config folder holds `Snes9x/Snes9x.cfg`, `mGBA/mGBA.opt` and an empty `remaps`: no preset anywhere, so
    nothing to learn there about a preset RetroArch saved.
  - What reap would plan there with `apps.retroarch.settings.display.backend: vulkan`, from this branch and the cached
    APK, RetroArch's settings alone: `video_driver` to `vulkan`, thirteen switches and thirteen presets, the `crt` ones as
    `(sat 1.1, warpY 0)` and `game-boy` with its four numbers, and the note that its record says it unpacked this
    build's. So the Nova's profile numbers reach the plan. With no backend set it is the one driver note.
  - For the 120 Hz recipe's design, not S3: the panel has a 60 and a 120 Hz mode at 960x1280, the active mode was the
    60 one and the default the 120 one; `peak_refresh_rate` and `min_refresh_rate` aren't set; `retroarch.cfg` has
    `video_refresh_rate = "60.000000"`, `video_shader_subframes = "1"`, `video_black_frame_insertion = "0"`.
  - Games are on its card, `/storage/6AA3-1574/ROMs`, for every system with a built-in look.
  What a read can't answer: how any look appears, the Nova's five numbers among them; check 52 on the 8 Gen 2; check
  56's second half. Sent to the orchestration session as one list of steps.

## Summary of the final read

- **Naming:** a "look" is a name in `shaders:`, in the docs, the notes and the code (`Looks`, `look`); a "level" is the
  app, a core or a system, in `settings/shaders.py`, `scoped._Level` and writing.md; the switch's key is
  `Looks.switch_ref` and the mapping's `switch`. `Loaded` is what a preset loads, in `appdata/presets.py` and the docs.
- **Structure:** what a preset means is in `reap.appdata` (pure, from the facts); which file and when is in
  `settings/shaders.py`; the switch rides the existing layered-file code as one more key; a preset rides the file route
  as a `FileWork` written whole. Nothing in `reap.settings` names RetroArch or one of its keys: they come from the
  mapping's block and the stored scan's places.
- **Leftovers:** in `tasks/backlog.md`: check 60 and Task 9 (the user), S4's entry points, check 57's timing, check
  56's second half, the two-run first install, two lines no test reaches, the abbreviated `#reference`.
- **Goal:** `display.shader: <name>` puts a look from RetroArch's own pack on a system, a core or the app, and a
  preset changed on the device is left with what differs. Seen on the RP5 by hand: the preset form loads, the switch
  works per folder, RetroArch saves over reap's file in a form reap reads. Not yet seen: the same written by reap.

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

- Nothing is open here. What S3 leaves for others is in `tasks/backlog.md`: the ten systems whose look wasn't looked
  at, S4's entry points, check 57's timing, check 56's second half, the two-run first install, two lines no test
  reaches, an abbreviated `#reference`.
- The scratchpad's `tools/sf.py` and `sf/` (the harness and the copied workspace, which holds the record of the RP5's
  three presets) go with the next reboot.

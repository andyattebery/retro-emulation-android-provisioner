# Display, the shader piece: writing its design view

## Status: Done
Started: 2026-12-23 23:54 CST · Updated: 2026-12-24 00:52 CST
The design is approved. Its plans, S1 to S4, are other sessions' work; none is written yet.

## Goal

Write the design view for reap's shader piece, `plans/2026-12-24-display-shaders-design.md`, for the user to approve:
`display.shader`, the table of shader names, the preset files reap writes for RetroArch, the check against the pack in
the APK, and what of the 120 Hz recipe ships. Design only: no code, no plan. Then an independent review by a fresh
subagent, the design revised to it, and the decisions put to the user one at a time.

The brief came from the display design thread ("D2: Display, shaders and core options research"), which lists twelve
things the design has to settle and what the user already decided (the research,
`tasks/2026-12-22-display-shaders-core-options-research.md`, "The user's answers" and section 8).

## Decisions

How this run is done; what the design proposes is in the design.

- **Every finding of the review was checked against its source before it was taken,** the brief's rule. The ones that
  rest on RetroArch's source or reap's code were re-read here: the clash of two declarations
  (`shader_vulkan.cpp:2936-2949`), pass names (`:2977-2983`, `slang_reflection.hpp:82-92`), a pass with no scale
  (`:3015-3018`) and what `sharp-shimmerless` does at that size, the 296 `.params` references, the cores step's
  three-second launch (`cores/sideload.py:19-23`), `video_driver`'s default (`configuration.c:418-440`,
  `:1080-1081`), the pack's 58,149,178 bytes. None was rejected. Five of its counts weren't run again and the design
  says which.
- **Where the review showed the design wrong, the fix went to the general rule,** not a patch on the case: the switch
  became an ordinary key (its table had three holes), and `none` became the built-in look for every system without
  one, which the research's own table already says for the 3D systems. That choice is the user's, decision 3.
- **Two facts about the decided looks go to the user and aren't decided here:** the Game Boy stack's first pass does
  nothing by the files, and the video's Game Boy Color chapter ended on another preset than the one the research's
  summary offered. The user chose from that summary, so they are decisions 7 and 8.
- **Range checking was dropped.** I had made a value outside a parameter's range an error. RetroArch doesn't check
  it and 81 of the pack's own presets set one, so the rule was mine and nobody's fact.

- **The first-pieces design is read at `762baee`** (branch `claude/display-research-6a517d`), which has R12 and R13;
  `main`'s copy doesn't yet.
- **Plan 4's plan isn't written yet** (`claude/display-plan-4-bf84e3` holds only a record line at the time of
  reading), so what the design assumes from plan 4 is the first-pieces design's sections 4 to 6, not a plan's code.
- **The APK read is reap's own cached copy,** `var/cache/apks/7bd5d208…20ad213.apk` in the RP5 run's workspace
  (183,956,821 bytes; the hash the research gives). Read only.
- **RetroArch's source is read from the scan cache,** `var/sources/github.com/libretro/RetroArch`, at the stored
  scan's commit `69a4f0ea1e8aaf442ae4858f2e7f2b31a1776576`. Every `RA:` line the design leans on is re-read there,
  not copied from the research.
- **No device is used.**

## Progress

- 2026-12-23 23:54 CST: started. Read `CLAUDE.md`, `docs/spec.md`, `docs/architecture.md`, the topic docs (settings,
  configuration, writing, scanning, install, devices, retroarch, defaults), the research whole, the first-pieces design
  at `762baee`, the backlog's shader and 120 Hz lines, and the three sibling notes in the shared folder.

- 2026-12-24 00:05 CST: the citations and the pack checked; the design not written yet. What was found, each read
  here and not taken from the research:
  - **The pack in the APK:** 3,939 files under `assets/shaders/shaders_slang/`, 1,822 `.slangp`, 66 MB unpacked
    (`du`; the research says 58). 667 of the presets are a `#reference` to another (296 with two or more
    `#reference` lines, chains up to 7 deep), 15 hold a `$…$` wildcard (all Mega Bezel examples), and 8 name a pass
    file the pack doesn't hold (18 missing files). 1,101 shader files are named by a pass.
  - **Stored whole, the pack's facts are about 5.3 MB of JSON** (every preset's passes, textures and values, every
    shader's parameters with default and range); names alone 110 KB; names and ids 2 MB. The largest stored scan
    today is RetroArch's, 500 KB.
  - **A parameter id differs between packs.** `handheld/shaders/color/gba-color.slang` in the APK declares `mode`
    ("Color Profile (1=sRGB, 2=DCI, 3=Rec2020)", line 25). The earlier project read `profile` from
    `libretro/slang-shaders@afb1416b6b85` (2026-09-17) and wrote that. The APK's pack is the one from the release,
    2025-11-20. So the video's DCI value is `mode: 2` on the pack reap would name, and a line saying `profile`
    would be kept by RetroArch and applied to nothing.
  - **The Game Boy stack as the video made it is `sharp-shimmerless` then `simpletex_lcd`.** The earlier project
    swapped in `pixel_aa` on the strength of slang-shaders#956 (merged 2026-09-14), which the APK's pack predates.
    Its other ids are in the APK's pack as it wrote them: `warpY` (default 0.05), `sat` (1.2), `darken_screen`,
    `brighten_lcd` (4.0), the four of `simpletex_lcd`, the beam simulator's two.
  - **A preset's own lines carry values too:** `handheld/simpletex_lcd.slangp` sets six parameters and
    `handheld/lcd-grid-v2.slangp` fourteen, over what the shader declares. So "the shader's own value" is the
    preset's, and a composed file has to carry them.
  - **RetroArch at `69a4f0e`, `gfx/video_shader_parse.c`:** the search is game, folder, core, global inside each of
    three folders, the folder loop outermost (`:2885-2924`), so anything in the config folder beats anything beside
    `retroarch.cfg`; only the running driver's extensions are tried (`:2782-2795`); nothing loads while
    `video_shader_enable` is false (`:3089-3090`); a `#reference` path is taken from the preset's own folder unless
    absolute (`:109-119`); a parameter line whose id no pass declares is never read (`:1017-1036`, `:2022-2046`);
    appending concatenates the passes, drops a second texture of the same id and lets the second preset's value
    win (`:2093-2175`); a full preset is written with paths relative to itself and only the parameters that differ
    from the shader's (`:1161-1166`, `:1200-1204`). Two shaders that declare one id differently fail to load
    (`gfx/drivers_shader/slang_process.cpp:355-375`).
  - **Saving from the menu** tries the config folder, then the folder `retroarch.cfg` is in
    (`menu/menu_driver.c:3106-3108`, `:2973-2999`), so where it can't write over a file reap made it saves a copy
    that never loads. Saved over a preset that sits in the config folder, it keeps that preset's `#reference`
    (`video_shader_parse.c:1563-1621`).
  - **RetroArch records the unpacking.** The Android launcher writes `bundle_assets_dst_path` (the package's
    `dataDir`) and `bundle_assets_extract_version_current` (the versionCode) into `retroarch.cfg`
    (`UserPreferences.java:119-151`); RetroArch sets `bundle_assets_extract_last_version` to 1 when the unpacking
    starts and to the versionCode when it ends, error or not (`menu/menu_driver.c:3722-3749`, `:3799-3821`). reap
    reads that file already, so it can say more than "unverified".
  - **The updater overwrites the bundled pack in place** (`<video_shader_dir>/shaders_slang`, the research's
    section 2), and nothing reap can read records it.
  - **The sync rate divides by sub-frames as well as by inserted frames** (`retroarch.c:1329`), so the beam
    simulator needs `video_refresh_rate` at 120 as black-frame insertion does.
  - **`switched_off` (`settings/places.py:320-335`) judges a place's conditions by what the device's file holds,**
    and can't tell for a key with no stored default. `video_shader_enable` and `video_driver` have none, and reap
    would be writing the first itself.
  - **The research's line ranges I re-read hold,** but for `android_vk_ctx.c:244` (the flags function is
    `:240-248`) and `video_shader_parse.c:2820-2925` (the function is `:2843-2927`): both point at the right code.
  - **33 of reap's 49 systems run on RetroArch.** The decided defaults give 15 a shader. Of the other 18, three are
    3D (the N64, the Saturn, the Jaguar).

- 2026-12-24 00:11 CST: the design's first draft written, `plans/2026-12-24-display-shaders-design.md` (dated the
  day it was written; this file keeps the day the task started). Seven decisions for the user in it. Committed as a
  draft before the review, so the review's changes show as a diff.

- 2026-12-24 00:19 CST: the review came back, `tasks/2026-12-24-display-shaders-design-review.md`: 26 findings, 9 that
  change the design, 6 that change a decision, 9 corrections, 2 of wording. By a fresh subagent on Opus, given the
  design and the sources and none of this file.
- 2026-12-24 00:27 CST: each finding checked, the design revised to all 26 and to four things the review listed as
  not covered; its last section tables them. Seven decisions became ten. `tasks/backlog.md` has what the design
  leaves: seven lines added, and the two older lines addressed to this design removed, since it answers them. A note
  for the sibling sessions is in the shared folder, `display-shaders-design-for-siblings.md`.

- 2026-12-24 00:45 CST: the decisions settled and the design revised to them. Asked on cards, one at a time:
  1, stored whole; 2, the table in the waterfall, names only; 3, the switch at each level with no built-in `none`,
  where I had recommended a built-in `none`; 4, in the user's words, "leave it. but this needs a follow up later to be
  able to adopt settings that were set in retroarch directly. since testing settings on device is the way to find out
  what the reap settings should be", where I had recommended writing a changed preset back. To the fifth card the user
  answered "read the questions-short-with-context memory before asking me more questions": short, plain, and small
  things decided without asking. So 5 (one note on OpenGL), 7 (`simpletex_lcd` alone), 8 (the stack as shown) and 9
  (the note with a change) were settled in the design and are named as mine there; 6 follows the user's own rule; and
  10 was asked in two sentences: the 120 Hz recipe waits for a Nova.
  - **My reading of "leave it",** which is an interpretation: reap leaves any preset that isn't the one it last wrote,
    says so on every `plan` with what differs, and still updates its own presets when the config changes. That needs
    a record of what reap wrote. The switch, a key, keeps reap's rule for keys.
  - The backlog has the adopt follow-up, with the user's words, and its "waits on the user" line is now the approval.

- 2026-12-24 00:52 CST: the user approved the design ("Approve"), the four decisions settled here included. Recorded in the
  design's first paragraph. Sessions for plans S1 and S2 were proposed to the user; neither is started by this one.

## Open / blocked

- **Nothing waits on this task.** S1 and S2 can be planned now, each from the design; S3 waits for both and for plan
  4 in `main`; S4 for S3.
- **This branch isn't in `main`.** The design, the review, this file and the backlog's lines are on
  `claude/display-shaders-design-8180d0`; the orchestration session does the merge.
- **Not in any check on the RP5:** the Nova's nine numbers, and Vulkan on the 8 Gen 2 models (the first design's
  check A there).

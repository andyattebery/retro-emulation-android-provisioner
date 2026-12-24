# The 24 cores' options, read from source: the detail behind the research

## Status: Done
Started: ~2026-12-22 17:00 CST · Updated: 2026-12-22 17:07 CST
A subagent's read of each core's option declarations, kept as the detail behind section 3 of
`tasks/2026-12-22-display-shaders-core-options-research.md`. Nothing here is built into reap.

## Goal

For each of reap's 24 cores: where it declares its options, in which form, how many, which bear on looks and
performance, and what a deterministic reader would have to parse.

## Decisions

- **Read by one throwaway script, not by eye** (a subagent on Opus wrote and ran it), over a shallow clone of each
  core at the commit in its stored facts (`src/reap/data/cores/<core>.scan.json`), so every line number below is at
  that commit. The script and the clones were in a scratchpad and aren't kept; the script's failures are the
  "what a reader would have to support" list.
- **Counts were cross-checked** by the subagent with `clang -E` under the same defines (rows counted by brace
  depth), and by me against the earlier project's stores (`retro-emulation-scripts/discovered/cores/<core>.json`,
  scanned 2026-09-17):
  - the same count for twelve cores: a5200 13, bluemsx 13, mednafen_ngp 1, mesen 24, mgba 17, pokemini 13 and
    prosystem 4, which both read at the same commit, and gambatte 32, genesis_plus_gx 62, mednafen_pce_fast 32,
    mednafen_supergrafx 27 and snes9x 43, which that project read at an earlier commit;
  - handy, at the same commit: 7 there, 6 here. The seventh is `handy_gfx_colors`, behind
    `FRONTEND_SUPPORTS_XRGB8888` (`libretro/libretro_core_options.h:92`), which `Makefile:62` sets for `unix` and
    `jni/Android.mk` never does. Which of the two the buildbot's Android build takes wasn't settled;
  - four that project read at an earlier commit differ: mednafen_vb 7 there and 10 here, mupen64plus_next 85 and
    83, picodrive 21 and 20, virtualjaguar 117 and 118. Not chased: a count moves between commits;
  - it held no options for fbneo, mame2003_plus, neocd, stella or vice_x64sc, and no store for mesen-s or
    yabasanshiro, so those seven counts rest on this read alone.
- **Every build-gate judgement is inferred** from build files; no `.so` was inspected. "Inferred" marks them.
- **One "not determined" below is answered** by RetroArch's source at `v1.22.2`: an option whose default is NULL or
  isn't among its values starts at its first value (`core_option_manager.c:991-1027`: `default_index = 0`, replaced
  only where a value equals the default), and a stored value that isn't among them leaves that default in place
  (`:1036-1050`).

## Progress

- ~2026-12-22 17:00 CST: the subagent started.
- 2026-12-22 17:07 CST: its report copied here, with the cross-checks above.

## Open / blocked

- Whether the buildbot's `.so` files match these commits and defines: nothing here checked a build.

## The report

Line numbers are in each core's tree at the commit given.

Produced by `scripts/readopts.py` (a throwaway prototype) from shallow clones at the exact commits given; all 24 commits were fetched as asked. Line numbers are at those commits. Per-option data is in `options.json`.

Counts were cross-checked by running the same files through `clang -E` with the same defines and counting array rows by brace depth: the counts agree for all 23 cores that use initialisers. (For mame2003_plus clang sees 46 structs: the 43 placed ones, the clock-scale template, the unused cyclone_mode and the NULL terminator. For fbneo it sees the same 37.) neocd has none, so its 8 was counted from its 8 fill calls only. The defines themselves are my judgement of the Android arm64 build from the build files; no `.so` was inspected.

## Cross-core table

| core | file | form | static count | runtime-added? | key spelling |
|---|---|---|---|---|---|
| a5200 | libretro/libretro_core_options.h | v2 | 13 | no | literal |
| bluemsx | libretro_core_options.h | v2 (+ a separate hand-written v1 array) | 13 | no | literal; two keys have no `bluemsx_` prefix (`hard_reset_f12` :200, `patch_coleco_rom` :254) |
| fbneo | src/burner/libretro/retro_common.cpp | built at runtime from static v2 structs | 37 (14 always, 23 conditional) | yes: DIP switches, cheats, IPS patches, RomData, PGM2 memory cards; and 23 of the 37 static ones are pushed only under a run-time `if` | literal, with `-` (`fbneo-...`); run-time keys are printf/stream-built |
| gambatte | libgambatte/libretro/libretro_core_options.h | v2 | 32 | no | literal |
| genesis_plus_gx | libretro/libretro_core_options.h | v2 | 62 | no | literal |
| handy | libretro/libretro_core_options.h | v2 | 6 | no | literal |
| mame2003_plus | src/mame2003/core_options.c | built at runtime from static v2 structs | 51 (43 literal keys + 8 clock slots; 21 always, 30 per game) | yes: per-game filtering, and the CPU clock-scale keys contain the romset name | macro: `APPNAME"_x"`, APPNAME = "mame2003-plus" (src/mame2003/mame2003.h:62) |
| mednafen_ngp | libretro_core_options.h | v2 (+ a separate hand-written v1 array) | 1 | no | literal |
| mednafen_pce_fast | libretro_core_options.h | v2 | 32 | no | literal |
| mednafen_supergrafx | libretro_core_options.h | v2 | 27 | no | literal (`sgx_`, not the core name) |
| mednafen_vb | libretro_core_options.h | v1 | 10 | no | literal |
| mesen | Libretro/libretro_core_options.h | v2 | 24 | no | literal |
| mesen-s | Libretro/libretro.cpp | retro_variable | 14 | no | C++ constant: `static constexpr const char* MesenNtscFilter = "mesen-s_ntsc_filter"` (:43 on) |
| mgba | src/platform/libretro/libretro_core_options.h | v2 | 17 | values of one option only: `mgba_gb_colors` | literal |
| mupen64plus_next | libretro/libretro_core_options.h | v2 | 83 | no | macro: `CORE_NAME "-x"`, CORE_NAME = "mupen64plus" (custom/mupen64plus-next_common.h:171, a default the desktop Makefile:87-88 can override; jni/Android.mk does not) |
| neocd | src/libretro_variables.cpp | built at runtime (v2, plus a parallel retro_variable list) | 8 (7 always + bios) | yes: `neocd_bios` exists only if BIOS files are found, and its values and default are their descriptions | C++ constants (`VARIABLE_REGION = "neocd_region"`, :12 on) |
| picodrive | platform/libretro/libretro_core_options.h | v2 | 20 | no | literal |
| pokemini | libretro/libretro_core_options.h | v1 | 13 | no | literal |
| prosystem | core/libretro_core_options.h | v2 (+ a separate hand-written v1 array) | 4 | no | literal |
| snes9x | libretro/libretro_core_options.h | v2 | 43 | no | literal |
| stella | src/os/libretro/libretro.cxx | v2 (+ a separate hand-written retro_variable array) | 26 | no | literal |
| vice_x64sc | libretro/libretro-core.c | v2, values partly filled at runtime | 113 | values only: `vice_cartridge` (files found on disk) and the 39 `vice_mapper_*` options (static key table) | literal; the chip name in a key depends on the emulator (`vice_vicii_*` here, `vice_vic_*`, `vice_ted_*` elsewhere) |
| virtualjaguar | libretro_core_options.h | v2 | 118 | values of one option only: `virtualjaguar_netlink_host` gains LAN peers (libretro.c:2187-2235) | literal |
| yabasanshiro | yabause/src/libretro/libretro.c | retro_variable | 11 | no | literal |

"Static count" is the number of options the arm64 build declares in source. "Conditional" means a run-time `if` decides whether it is sent.

## Tally of forms

| form | cores | n |
|---|---|---|
| v2 static array in the standard `libretro_core_options.h`, v1 and SET_VARIABLES derived from it in code | a5200, gambatte, genesis_plus_gx, handy, mednafen_pce_fast, mednafen_supergrafx, mesen, mgba, mupen64plus_next, picodrive, snes9x, virtualjaguar | 12 |
| v2 static array plus a separate hand-written v1 array | bluemsx, mednafen_ngp, prosystem | 3 |
| v2 static array in the main source file | stella (plus a hand-written retro_variable array), vice_x64sc (some values filled at run time) | 2 |
| v2 list assembled at run time | fbneo, mame2003_plus, neocd | 3 |
| v1 static array only | mednafen_vb, pokemini | 2 |
| retro_variable only | mesen-s, yabasanshiro | 2 |

So 20 of 24 send v2, 2 send v1, 2 send only SET_VARIABLES.

## What one deterministic reader would have to support

1. C tokenising with comments, adjacent string concatenation and escapes: all.
2. Three record layouts (v2, v1, `"Desc; a|b"` with the first value as default): v2 20 cores; v1 mednafen_vb, pokemini; retro_variable mesen-s, yabasanshiro.
3. Choosing the array the frontend will get. Names do not tell: `option_defs_us` is v2 in most cores and v1 in bluemsx, mednafen_ngp, prosystem; stella uses `option_defs`. Choose by struct type. The arrays can differ: bluemsx (13 against 14 options), neocd (one default), stella (value order).
4. `#if/#ifdef/#elif/#else` with `defined()`, `!`, `&&`, `||`, applied to rows, single values, defaults, keys and parts of a string: fbneo, gambatte, genesis_plus_gx, handy, mame2003_plus, mednafen_vb, mgba, mupen64plus_next, picodrive, pokemini, vice_x64sc, yabasanshiro.
5. A per-core set of build defines for arm64. They come from jni/Android.mk, included makefiles, CMakeLists.txt (mgba) and CI variables (mupen64plus_next GLES3, vice_x64sc EMUTYPE). The prototype has them typed in by hand.
6. Macros from other headers: key prefixes (mame2003_plus, mupen64plus_next), values lists (fbneo, vice_x64sc; virtualjaguar has one in the same file), gate macros (mednafen_vb, fbneo; genesis_plus_gx derives its own in the same file).
7. C++ string constants as keys, defaults, values: mesen-s, neocd.
8. Arrays that are function-local, `static`, `const` or `constexpr`: mesen-s, stella (file-level static), vice_x64sc, yabasanshiro.
9. One struct variable per option plus the code that orders them: fbneo (`push_back`), mame2003_plus (enum slots plus a `switch`). Each needs its own small reader.
10. Options built by function calls: neocd. Its own small reader.
11. Field overwrites after the initialiser, including strings from a language table: fbneo.
12. Values filled from a static table elsewhere: mgba (`_colorPresets`), vice_x64sc mapper options (`retro_keys`).
13. Tolerance for values lists without a NULL terminator: fbneo-resolution, genesis_plus_gx_aspect_ratio, vice_vicii_filter.
14. Defaults that are NULL or not among the values: NULL in mupen64plus_next (14 options) and vice_cartridge; not in values in bluemsx_additional_cart, genesis_plus_gx_overclock, picodrive_fmchip. libretro.h says such a default means the option "will be ignored" (mgba tree, src/platform/libretro/libretro.h:6709-6714). The cores' own SET_VARIABLES fallback uses the first value (for example vice libretro-core.c:5091-5107).
15. Failing loudly on anything unresolved. The one silent error in this work was an unresolved values macro in vice_x64sc read as an empty list.
16. Leaving out `*_intl.h` translations and sample/test trees (`libretro-common/samples`, virtualjaguar `test/` and `app/`), which contain look-alike arrays and calls.

## What cannot be read from source

- fbneo: DIP switch keys `fbneo-dipswitch-<driver>-<name>` (libretro.cpp:550), cheats `fbneo-cheat-<n>-<driver>-<name>` (:687), IPS `fbneo-ips-<driver>-<n>` (ips_manager.cpp:319), RomData `fbneo-romdata-<driver>-<n>` (romdata.cpp:556), PGM2 cards `fbneo-pgm2-ic-p<n>` (retro_pgm2_cards.cpp:524; at most 4). Which exist depends on the game and on files on the device. The DIP data is in the driver sources, so it is static in principle, but not in any option declaration.
- fbneo: the stored value strings of some options depend on the frontend language (vertical mode, frameskip type, interpolation, crosshair, diagnostic input, memory card). Example: `Fixed` is `固定` when the frontend is set to Chinese.
- mame2003_plus: which of 30 options a game gets, and the romset inside the clock-scale keys. The pattern is readable; the set per game is not.
- neocd: whether `neocd_bios` exists, its values and default. vice_x64sc: the files listed in `vice_cartridge`. virtualjaguar: LAN peers in `virtualjaguar_netlink_host`.
- Options hidden through SET_CORE_OPTIONS_DISPLAY (fbneo, gambatte, genesis_plus_gx, mupen64plus_next, pokemini, snes9x, vice_x64sc, virtualjaguar). They are still declared and are in the counts.

## Not determined

- Whether the buildbot `.so` files match these commits and defines. Every build-gate judgement is inferred from build files.
- What RetroArch itself does with a NULL or unlisted default. Its source was not read.
- HAVE_RESID33 for vice_x64sc: no makefile assigns it, but CI could. It affects one value of `vice_sid_engine`, not the count.
- mupen64plus_next key prefix: `mupen64plus` for the jni build as read. A CI environment that passed `-DCORE_NAME` would change every key; none is visible in the tree.


## Per core

### a5200

Commit 40c6f2f1ad4a3145b328d5baaf010fae6c7e752b.

1. **Declared** in `libretro/libretro_core_options.h`, first option at line 72. Form: v2. Sent by: libretro/libretro_core_options.h:450/453 (`_V2_INTL`, or `_V2` when built with HAVE_NO_LANGEXTRA); fallbacks v1 :564/:566, SET_VARIABLES :646.
2. **Count:** 13 static; categories: 2 (audio, input). Added at run time: no. Build gates: none
3. **Keys:** literal. Example: `a5200_bios` (line 72), default `official`, values `official`, `internal`.
4. **Looks and performance:**
   - `a5200_mix_frames` (:86) = `disabled`; `disabled`, `mix`, `ghost_65`, `ghost_75`, `ghost_85`, `ghost_95`
   - `a5200_artifacting_mode` (:104) = `none`; `none`, `blue/brown 1`, `blue/brown 2`, `GTIA`, `CTIA`
   - `a5200_enable_new_pokey` (:121) = `enabled`; `disabled`, `enabled`
   - `a5200_low_pass_filter` (:135) = `disabled`; `disabled`, `enabled`
   - `a5200_low_pass_range` (:149) = `60`; `5`, `10`, `15` ... `95` (19 values)
5. **Quirks:** none beyond the standard v2 header

### bluemsx

Commit e3086eb5d36d77fa11704cf53dc176686e70127d.

1. **Declared** in `libretro_core_options.h`, first option at line 42. Form: v2 (+ a separate hand-written v1 array). Sent by: libretro_core_options.h:600 (`_V2_INTL`); v1 `_INTL` :616; SET_VARIABLES :711.
2. **Count:** 13 static; categories: 5 (system, video, audio, input, advanced). Added at run time: no. Build gates: none
3. **Keys:** literal; two keys have no `bluemsx_` prefix (`hard_reset_f12` :200, `patch_coleco_rom` :254). Example: `bluemsx_msxtype` (line 42), default `Auto`, values `Auto`, `MSX`, `MSXturboR` ... `Coleco (Spectravideo SVI-603)` (13 values).
4. **Looks and performance:**
   - `bluemsx_msxtype` (:42) = `Auto`; `Auto`, `MSX`, `MSXturboR` ... `Coleco (Spectravideo SVI-603)` (13 values)
   - `bluemsx_overscan` (:95) = `disabled`; `disabled`, `enabled`, `MSX2`
   - `bluemsx_vdp_synctype` (:110) = `Auto`; `Auto`, `50Hz`, `60Hz`
   - `bluemsx_nospritelimits` (:125) = `OFF`; `OFF`, `ON`
   - `bluemsx_ym2413_enable` (:139) = `enabled`; `enabled`, `disabled`
5. **Quirks:** v2 array is named `option_defs_us_v2`, and `option_defs_us` is the v1 array (:277). The two differ: v1 has 14 options, one more (`bluemsx_sunriseide_enable` :433). RetroArch-class frontends (version >= 2) get the 13. `bluemsx_additional_cart` declares default "None", which is not among its values (:153-169).

### fbneo

Commit 77016b4dff6c76beba08d24ea1c61ed2750bc0a7.

1. **Declared** in `src/burner/libretro/retro_common.cpp`, first option at line 91. Form: built at runtime from static v2 structs. Sent by: src/burner/libretro/retro_common.cpp:1402 (`_V2`); v1 :1450; SET_VARIABLES :1528.
2. **Count:** 37 static; categories: 10 (video, audio, input, neogeo, frameskip, dipswitch, cheat, ips, romdata, pgm2_memory_card). Added at run time: yes: DIP switches, cheats, IPS patches, RomData, PGM2 memory cards; and 23 of the 37 static ones are pushed only under a run-time `if`. Build gates: `USE_CYCLONE` off (jni/Android.mk:14; only armeabi-v7a sets 1, :17-19) so `fbneo-cyclone` is absent. `FBNEO_DEBUG` off (only Makefile:598-599). `BUILD_NEOGEO` and `BUILD_PGM2` on (src/burn/burn.h:44,48). All inferred.
3. **Keys:** literal, with `-` (`fbneo-...`); run-time keys are printf/stream-built. Example: `fbneo-allow-patched-romsets` (line 268), default `enabled`, values `disabled`, `enabled`.
4. **Looks and performance:**
   - `fbneo-cpu-speed-adjust` (:219) = `100%`; `25%`, `26%`, `27%` ... `400%` (116 values)
   - `fbneo-samplerate` (:282) = `48000` (conditional: `nGameType!=13`); `44100`, `48000`
   - `fbneo-sample-interpolation` (:296) = `4-point 3rd order`; `disabled`, `2-point 1st order`, `4-point 3rd order`
   - `fbneo-fm-interpolation` (:311) = `4-point 3rd order`; `disabled`, `4-point 3rd order`
   - `fbneo-lowpass-filter` (:325) = `disabled`; `disabled`, `enabled`
   - `fbneo-force-60hz` (:122) = `disabled`; `disabled`, `enabled`
   - `fbneo-resolution` (:136) = `640x480`; `640x480`, `800x600`, `1024x768`, `1080x810`, `1280x960`, `1440x1080`, `1600x1200`, `1920x1440`, `2160x1620`, `2880x2160`
   - `fbneo-allow-depth-32` (:91) = `enabled`; `disabled`, `enabled`
   - `fbneo-vertical-mode` (:105) = `disabled`; `disabled`, `enabled`, `alternate`, `TATE`, `TATE alternate`
   - `fbneo-frameskip-type` (:175) = `disabled` (conditional: `bLibretroSupportsAudioBuffStatus`); `disabled`, `Fixed`, `Auto`, `Manual`
   - `fbneo-frameskip-manual-threshold` (:191) = `33` (conditional: `bLibretroSupportsAudioBuffStatus`); `15`, `18`, `21` ... `60` (16 values)
   - `fbneo-fixed-frameskip` (:157) = `0`; `0`, `1`, `2`, `3`, `4`, `5`
5. **Quirks:** One struct variable per option (`var_fbneo_*`), order and presence set by `vars_systems.push_back(&var)` in `set_environment()` (:953 on). Struct text and some *values and defaults* are overwritten just before the push from `pSelLangStr[n]`, a table chosen by the frontend language (retro_string.cpp:529-566; 3 rows: English, Simplified and Traditional Chinese). English row used here. `PERCENT_VALUES` (retro_common.h:35) is a macro holding a whole values list. `fbneo-resolution` values have no NULL terminator (:136). Category list is a function-local static with `#ifdef` rows (:1324).

### gambatte

Commit 77f2567d718b8973d02caa2daa8dce4953faf811.

1. **Declared** in `libgambatte/libretro/libretro_core_options.h`, first option at line 63. Form: v2. Sent by: libgambatte/libretro/libretro_core_options.h:1253/1256 (`_V2_INTL`, or `_V2` when built with HAVE_NO_LANGEXTRA); v1 :1367/:1369; SET_VARIABLES :1454.
2. **Count:** 32 static; categories: 1 (gb_link). Added at run time: no. Build gates: `HAVE_NETWORK` on (jni/Android.mk:7,13-14): the 15 link options (14 in category `gb_link` plus `gambatte_show_gb_link_settings`) are present. The PS2/PSP/VITA/3DS/DINGUX branch at :635 is off, so the resampler default is `sinc`. Inferred.
3. **Keys:** literal. Example: `gambatte_gb_colorization` (line 63), default `disabled`, values `disabled`, `auto`, `GBC`, `SGB`, `internal`, `custom`.
4. **Looks and performance:**
   - `gambatte_gb_colorization` (:63) = `disabled`; `disabled`, `auto`, `GBC`, `SGB`, `internal`, `custom`
   - `gambatte_gb_internal_palette` (:81) = `GB - DMG`; `GB - DMG`, `GB - Pocket`, `GB - Light` ... `PixelShift - Pack 1` (55 values)
   - `gambatte_gbc_color_correction` (:541) = `GBC only`; `GBC only`, `always`, `disabled`
   - `gambatte_gbc_color_correction_mode` (:556) = `accurate`; `accurate`, `fast`
   - `gambatte_gbc_frontlight_position` (:570) = `central`; `central`, `above screen`, `below screen`
   - `gambatte_dark_filter_level` (:585) = `0`; `0`, `5`, `10` ... `50` (11 values)
   - `gambatte_mix_frames` (:608) = `disabled`; `disabled`, `mix`, `lcd_ghosting`, `lcd_ghosting_fast`
   - `gambatte_audio_resampler` (:624) = `sinc`; `sinc`, `cc`
   - `gambatte_gb_hwmode` (:642) = `Auto`; `Auto`, `GB`, `GBC`, `GBA`
5. **Quirks:** `#if` around a default value (:635) as well as around rows (:837). Link options hidden at run time (libretro.cpp:1348-1363).

### genesis_plus_gx

Commit f27655b592ef43f317272d79883bcaa10d3ac8ad.

1. **Declared** in `libretro/libretro_core_options.h`, first option at line 99. Form: v2. Sent by: libretro/libretro_core_options.h:1511/1514 (`_V2_INTL`, or `_V2` when built with HAVE_NO_LANGEXTRA); v1 :1625/:1627; SET_VARIABLES :1712.
2. **Count:** 62 static; categories: 6 (system, video, audio, input, hacks, channel_volume). Added at run time: no. Build gates: jni/Android.mk:13 defines M68K/Z80_OVERCLOCK_SHIFT, HAVE_YM3438_CORE, HAVE_OPLL_CORE, USE_PER_SOUND_CHANNELS_CONFIG, so every gated option is present. Inferred.
3. **Keys:** literal. Example: `genesis_plus_gx_system_hw` (line 99), default `auto`, values `auto`, `sg-1000`, `sg-1000 II`, `sg-1000 II + ram ext.`, `mark-III`, `master system`, `master system II`, `game gear`, `mega drive / genesis`.
4. **Looks and performance:**
   - `genesis_plus_gx_region_detect` (:120) = `auto`; `auto`, `ntsc-u`, `pal`, `ntsc-j`
   - `genesis_plus_gx_vdp_mode` (:136) = `auto`; `auto`, `60hz`, `50hz`
   - `genesis_plus_gx_aspect_ratio` (:244) = `auto`; `auto`, `NTSC PAR`, `PAL PAR`, `4:3`, `Uncorrected`
   - `genesis_plus_gx_overscan` (:260) = `disabled`; `disabled`, `top/bottom`, `left/right`, `full`
   - `genesis_plus_gx_left_border` (:276) = `disabled`; `disabled`, `left border`, `left & right borders`
   - `genesis_plus_gx_gg_extra` (:291) = `disabled`; `disabled`, `enabled`
   - `genesis_plus_gx_blargg_ntsc_filter` (:305) = `disabled`; `disabled`, `monochrome`, `composite`, `svideo`, `rgb`
   - `genesis_plus_gx_lcd_filter` (:322) = `disabled`; `disabled`, `enabled`
   - `genesis_plus_gx_render` (:336) = `single field`; `single field`, `double field`
   - `genesis_plus_gx_frameskip` (:350) = `disabled`; `disabled`, `auto`, `manual`
   - `genesis_plus_gx_frameskip_threshold` (:365) = `33`; `15`, `18`, `21` ... `60` (16 values)
   - `genesis_plus_gx_ym2413_core` (:409) = `mame`; `mame`, `nuked`
   - `genesis_plus_gx_ym2612` (:424) = `mame (ym2612)`; `mame (ym2612)`, `mame (asic ym3438)`, `mame (enhanced ym3438)`, `nuked (ym2612)`, `nuked (ym3438)`
   - `genesis_plus_gx_no_sprite_limit` (:824) = `disabled`; `disabled`, `enabled`
   - `genesis_plus_gx_enhanced_vscroll` (:838) = `disabled`; `disabled`, `enabled`
   - `genesis_plus_gx_enhanced_vscroll_limit` (:852) = `8`; `2`, `3`, `4` ... `16` (15 values)
   - `genesis_plus_gx_overclock` (:880) = `100%` (declared default is not in the values); `100`, `125`, `150` ... `500` (17 values)
   - `genesis_plus_gx_cd_latency` (:938) = `enabled`; `enabled`, `disabled`
5. **Quirks:** Derived macros: the options header itself defines HAVE_OVERCLOCK and HAVE_EQ from the build defines (:43-45). `genesis_plus_gx_overclock` declares default "100%" but the value is "100" ("100%" is its label) (:880-906). `genesis_plus_gx_aspect_ratio` values have no NULL terminator (:244-256). Options hidden at run time (libretro.c:2237-2265, :3091).

### handy

Commit bc55d462f0b2d6b073ea93dc552ebd73cec60fd1.

1. **Declared** in `libretro/libretro_core_options.h`, first option at line 59. Form: v2. Sent by: libretro/libretro_core_options.h:281/284 (`_V2_INTL`, or `_V2` when built with HAVE_NO_LANGEXTRA); v1 :395/:397; SET_VARIABLES :477.
2. **Count:** 6 static; categories: 0. Added at run time: no. Build gates: `handy_gfx_colors` sits behind FRONTEND_SUPPORTS_XRGB8888 (:92); jni/Android.mk does not set it (only Makefile:62, :590), so absent. Inferred.
3. **Keys:** literal. Example: `handy_refresh_rate` (line 59), default `60`, values `50`, `60`, `75`, `100`, `120`.
4. **Looks and performance:**
   - `handy_refresh_rate` (:59) = `60`; `50`, `60`, `75`, `100`, `120`
   - `handy_rot` (:76) = `Auto`; `Auto`, `None`, `270`, `180`, `90`
   - `handy_lcd_ghosting` (:109) = `disabled`; `disabled`, `2frames`, `3frames`, `4frames`
   - `handy_overclock` (:125) = `1`; `1`, `2`, `3` ... `50` (14 values)
   - `handy_frameskip` (:151) = `disabled`; `disabled`, `auto`, `manual`
   - `handy_frameskip_threshold` (:166) = `33`; `15`, `18`, `21` ... `60` (16 values)
5. **Quirks:** Category array exists but holds only the NULL row (:53).

### mame2003_plus

Commit dff0ba63654f4e93a24182e8aa018b174357a3e8.

1. **Declared** in `src/mame2003/core_options.c`, first option at line 67. Form: built at runtime from static v2 structs. Sent by: src/mame2003/core_options.c:1917 (`_V2`); v1 :1971; SET_VARIABLES :2050.
2. **Count:** 51 static; categories: 6 (cat_key_system, cat_key_input, cat_key_audio, cat_key_video, cat_key_artwork, cat_key_vector). Added at run time: yes: per-game filtering, and the CPU clock-scale keys contain the romset name. Build gates: `HAS_CYCLONE \|\| HAS_DRZ80` off (set only from Makefile:487-488, :544-545; jni/Android.mk does not), so `cyclone_mode` is absent. `__IOS__` off, so xy_device default is `mouse` (:95-99). Inferred.
3. **Keys:** macro: `APPNAME"_x"`, APPNAME = "mame2003-plus" (src/mame2003/mame2003.h:62). Example: `mame2003-plus_skip_disclaimer` (line 133), default `disabled`, values `disabled`, `enabled`.
4. **Looks and performance:**
   - `mame2003-plus_use_samples` (:385) = `enabled`; `enabled`, `disabled`
   - `mame2003-plus_sample_rate` (:598) = `48000`; `8000`, `11025`, `22050`, `30000`, `44100`, `48000`
   - `mame2003-plus_brightness` (:178) = `1.0`; `0.2`, `0.3`, `0.4` ... `2.0` (19 values)
   - `mame2003-plus_gamma` (:210) = `1.0`; `0.5`, `0.6`, `0.7` ... `2.0` (16 values)
   - `mame2003-plus_tate_mode` (:445) = `disabled`; `disabled`, `enabled`
   - `mame2003-plus_frameskip` (:648) = `disabled`; `disabled`, `1`, `2` ... `auto_max` (15 values)
   - `mame2003-plus_display_artwork` (:239) = `enabled`; `enabled`, `disabled`
   - `mame2003-plus_art_resolution` (:254) = `1`; `1`, `2`, `3`, `4`, `5`, `6`, `7`, `8`
   - `mame2003-plus_art_overlay_opacity` (:275) = `default`; `default`, `0`, `1` ... `70` (29 values)
   - `mame2003-plus_vector_resolution` (:460) = `1024x768` (per game); `640x480`, `1024x768`, `1280x960`, `1440x1080`, `1600x1200`, `1707x1280`, `original`
   - `mame2003-plus_vector_antialias` (:480) = `enabled` (per game); `enabled`, `disabled`
   - `mame2003-plus_vector_beam_width` (:495) = `2` (per game); `1`, `1.2`, `1.4` ... `12` (17 values)
   - `mame2003-plus_vector_translucency` (:525) = `enabled` (per game); `enabled`, `disabled`
   - `mame2003-plus_vector_flicker` (:540) = `20` (per game); `0`, `10`, `20` ... `100` (11 values)
   - `mame2003-plus_vector_intensity` (:564) = `1.5` (per game); `0.5`, `1`, `1.5`, `2`, `2.5`, `3`
   - `mame2003-plus_<romset>_cpu_clock_scale` (:752) = `100`; `25`, `30`, `35` ... `300` (24 values)
   - `mame2003-plus_mips_dynarec` (:789) = `enabled` (per game); `enabled`, `disabled`
   - `mame2003-plus_adsp_dynarec` (:836) = `enabled` (per game); `enabled`, `disabled`
   - `mame2003-plus_sh3_dynarec` (:851) = `enabled` (per game); `enabled`, `disabled`
   - `mame2003-plus_tx1_screens` (:866) = `3 screens` (per game); `3 screens`, `middle screen`
   - `mame2003-plus_sh2_dynarec` (:804) = `disabled` (per game); `enabled`, `disabled`
   - `mame2003-plus_stv_video_threads` (:819) = `disabled` (per game); `disabled`, `2`, `3`, `4`
5. **Quirks:** One struct per option, assigned to slots of an array (`default_options[OPT_X] = option_def_y`, :976-1034); order comes from an enum in another file (mame2003.h:198-256, itself with an `#if`); a `switch` in `set_variables()` (:1038-1136) drops options per game. 51 = 43 options with literal keys + 8 clock-scale slots; 21 are unconditional (including CPU 1 clock scale), 30 depend on the game. Clock-scale key: `mame2003-plus_<romset>_cpu_clock_scale`, then `..._2` to `..._8` (:1559-1570); the template key `mame2003-plus_cpu_clock_scale` (:752) is never sent.

### mednafen_ngp

Commit a50d5ac288a81f2104ddf43195a4efdd15c72227.

1. **Declared** in `libretro_core_options.h`, first option at line 42. Form: v2 (+ a separate hand-written v1 array). Sent by: libretro_core_options.h:199 (`_V2_INTL`); v1 `_INTL` :213; SET_VARIABLES :318.
2. **Count:** 1 static; categories: 1 (system). Added at run time: no. Build gates: none
3. **Keys:** literal. Example: `ngp_language` (line 42), default `english`, values `english`, `japanese`.
4. **Looks and performance:**
   - none in those groups
5. **Quirks:** v2 array is `option_defs_us_v2` (:40), `option_defs_us` is v1 (:63). Same content.

### mednafen_pce_fast

Commit 2de1ce1c3f237b161c126c54ba407990bb86d1e9.

1. **Declared** in `libretro_core_options.h`, first option at line 83. Form: v2. Sent by: libretro_core_options.h:896/899 (`_V2_INTL`, or `_V2` when built with HAVE_NO_LANGEXTRA); v1 :1010/:1012; SET_VARIABLES :1092.
2. **Count:** 32 static; categories: 5 (video, input, hacks, channel_volume, cd). Added at run time: no. Build gates: none
3. **Keys:** literal. Example: `pce_fast_palette` (line 83), default `RGB`, values `RGB`, `Composite`.
4. **Looks and performance:**
   - `pce_fast_palette` (:83) = `RGB`; `RGB`, `Composite`
   - `pce_fast_frameskip` (:97) = `disabled`; `disabled`, `auto`, `manual`
   - `pce_fast_frameskip_threshold` (:112) = `33`; `15`, `18`, `21` ... `60` (16 values)
   - `pce_fast_hoverscan` (:140) = `352`; `300`, `302`, `304` ... `352` (27 values)
   - `pce_fast_initial_scanline` (:179) = `3`; `0`, `1`, `2` ... `40` (41 values)
   - `pce_fast_last_scanline` (:232) = `242`; `208`, `209`, `210` ... `242` (35 values)
   - `pce_fast_cdspeed` (:620) = `1`; `1`, `2`, `4`, `8`
   - `pce_fast_nospritelimit` (:764) = `disabled`; `disabled`, `enabled`
   - `pce_fast_ocmultiplier` (:778) = `1`; `1`, `2`, `3` ... `50` (14 values)
5. **Quirks:** none

### mednafen_supergrafx

Commit 9c11dcd213a79d57d2c86313971631af801f2cdc.

1. **Declared** in `libretro_core_options.h`, first option at line 79. Form: v2. Sent by: libretro_core_options.h:752/755 (`_V2_INTL`, or `_V2` when built with HAVE_NO_LANGEXTRA); v1 :866/:868; SET_VARIABLES :948.
2. **Count:** 27 static; categories: 4 (video, input, hacks, cd). Added at run time: no. Build gates: none
3. **Keys:** literal (`sgx_`, not the core name). Example: `sgx_palette` (line 79), default `RGB`, values `RGB`, `Composite`.
4. **Looks and performance:**
   - `sgx_palette` (:79) = `RGB`; `RGB`, `Composite`
   - `sgx_aspect_ratio` (:93) = `auto`; `auto`, `6:5`, `4:3`
   - `sgx_hoverscan` (:108) = `352`; `300`, `302`, `304` ... `352` (27 values)
   - `sgx_initial_scanline` (:147) = `3`; `0`, `1`, `2` ... `40` (41 values)
   - `sgx_last_scanline` (:200) = `242`; `208`, `209`, `210` ... `242` (35 values)
   - `sgx_cdspeed` (:491) = `1`; `1`, `2`, `4`, `8`
   - `sgx_nospritelimit` (:620) = `disabled`; `disabled`, `enabled`
   - `sgx_ocmultiplier` (:634) = `1`; `1`, `2`, `3` ... `50` (14 values)
5. **Quirks:** none

### mednafen_vb

Commit d5ae54c8e23b573a3b34e888b2d48a588027e92c.

1. **Declared** in `libretro_core_options.h`, first option at line 53. Form: v1. Sent by: libretro_core_options.h:329 (`_INTL`) / :331; SET_VARIABLES :425.
2. **Count:** 10 static; categories: 0. Added at run time: no. Build gates: `VB_VR_ENABLED` is computed in libretro_vr.h:27-31 from HAVE_VR, WANT_32BPP and HAVE_OPENGLES2; jni/Android.mk:7,11-12,22-27 and Makefile.common:48-49 set all three, so the VR rows are present (10 options; 8 without). Inferred.
3. **Keys:** literal. Example: `vb_3dmode` (line 53), default `anaglyph`, values `anaglyph`, `cyberscope`, `side-by-side`, `vli`, `hli`.
4. **Looks and performance:**
   - `vb_3dmode` (:53) = `anaglyph`; `anaglyph`, `cyberscope`, `side-by-side`, `vli`, `hli`
   - `vb_anaglyph_preset` (:67) = `disabled`; `disabled`, `red & blue`, `red & cyan`, `red & electric cyan`, `green & magenta`, `yellow & blue`
   - `vb_sidebyside_separation` (:82) = `0`; `0`, `4`, `8` ... `256` (65 values)
   - `vb_color_mode` (:156) = `black & red`; `black & red`, `black & white`, `black & blue`, `black & cyan`, `black & electric cyan`, `black & green`, `black & magenta`, `black & yellow`
   - `vb_cpu_emulation` (:198) = `fast`; `accurate`, `fast`
   - `vb_vr` (:209) = `enabled`; `disabled`, `enabled`, `head-locked`
   - `vb_vr_screen_distance` (:228) = `1.0`; `0.5`, `0.75`, `1.0`, `1.25`, `1.5`, `2.0`, `2.5`, `3.0`
   - `vb_vr_screen_width` (:245) = `1.1`; `0.5`, `0.75`, `1.0`, `1.1`, `1.5`, `2.0`, `2.5`, `3.0`
5. **Quirks:** The gate macro lives in a header the options file does not include (libretro.cpp includes libretro_vr.h at :12, the options at :63). `#if` in the middle of a string concatenation (:211-215) and inside a values list (:219).

### mesen

Commit 0102910c39ad1a62bc3f784466f3f67ca9eae335.

1. **Declared** in `Libretro/libretro_core_options.h`, first option at line 78. Form: v2. Sent by: Libretro/libretro_core_options.h:559/562 (`_V2_INTL`, or `_V2` when built with HAVE_NO_LANGEXTRA); v1 :673/:675; SET_VARIABLES :755.
2. **Count:** 24 static; categories: 4 (system, video, audio, input). Added at run time: no. Build gates: none
3. **Keys:** literal. Example: `mesen_overclock` (line 78), default `None`, values `None`, `Low`, `Medium`, `High`, `Very High`.
4. **Looks and performance:**
   - `mesen_overclock` (:78) = `None`; `None`, `Low`, `Medium`, `High`, `Very High`
   - `mesen_overclock_type` (:95) = `Before NMI (Recommended)`; `Before NMI (Recommended)`, `After NMI`
   - `mesen_region` (:109) = `Auto`; `Auto`, `NTSC`, `PAL`, `Dendy`
   - `mesen_ntsc_filter` (:168) = `Disabled`; `Disabled`, `Composite (Blargg)`, `S-Video (Blargg)`, `RGB (Blargg)`, `Monochrome (Blargg)`, `Bisqwit 2x`, `Bisqwit 4x`, `Bisqwit 8x`
   - `mesen_palette` (:188) = `Default`; `Default`, `Composite Direct (by FirebrandX)`, `Nes Classic` ... `Raw` (12 values)
   - `mesen_nospritelimit` (:212) = `disabled`; `disabled`, `enabled`
   - `mesen_overscan_left` (:226) = `None`; `None`, `4px`, `8px`, `12px`, `16px`
   - `mesen_overscan_right` (:243) = `None`; `None`, `4px`, `8px`, `12px`, `16px`
   - `mesen_overscan_up` (:260) = `None`; `None`, `4px`, `8px`, `12px`, `16px`, `20px`, `24px`
   - `mesen_overscan_down` (:279) = `None`; `None`, `4px`, `8px`, `12px`, `16px`, `20px`, `24px`
   - `mesen_aspect_ratio` (:298) = `Auto`; `Auto`, `No Stretching`, `NTSC`, `PAL`, `4:3`, `4:3 (Preserved)`, `16:9`, `16:9 (Preserved)`
   - `mesen_hdpacks` (:318) = `enabled`; `disabled`, `enabled`
   - `mesen_screenrotation` (:332) = `None`; `None`, `90 degrees`, `180 degrees`, `270 degrees`
   - `mesen_audio_sample_rate` (:418) = `48000`; `11025`, `22050`, `44100`, `48000`, `96000`
5. **Quirks:** none

### mesen-s

Commit 9e4fdeb9b336470bc96beb8765b2e79c86a2da1e.

1. **Declared** in `Libretro/libretro.cpp`, first option at line 117. Form: retro_variable. Sent by: Libretro/libretro.cpp:174 (SET_VARIABLES, the only call).
2. **Count:** 14 static; categories: 0. Added at run time: no. Build gates: none
3. **Keys:** C++ constant: `static constexpr const char* MesenNtscFilter = "mesen-s_ntsc_filter"` (:43 on). Example: `mesen-s_ntsc_filter` (line 117), default `Disabled`, values `Disabled`, `Composite (Blargg)`, `S-Video (Blargg)`, `RGB (Blargg)`, `Monochrome (Blargg)`.
4. **Looks and performance:**
   - `mesen-s_ntsc_filter` (:117) = `Disabled`; `Disabled`, `Composite (Blargg)`, `S-Video (Blargg)`, `RGB (Blargg)`, `Monochrome (Blargg)`
   - `mesen-s_region` (:118) = `Auto`; `Auto`, `NTSC`, `PAL`
   - `mesen-s_overscan_vertical` (:121) = `None`; `None`, `8px`, `16px`
   - `mesen-s_overscan_horizontal` (:122) = `None`; `None`, `8px`, `16px`
   - `mesen-s_aspect_ratio` (:123) = `Auto`; `Auto`, `No Stretching`, `NTSC`, `PAL`, `4:3`, `16:9`
   - `mesen-s_blend_high_res` (:124) = `disabled`; `disabled`, `enabled`
   - `mesen-s_cubic_interpolation` (:125) = `disabled`; `disabled`, `enabled`
   - `mesen-s_overclock` (:126) = `None`; `None`, `Low`, `Medium`, `High`, `Very High`
   - `mesen-s_overclock_type` (:127) = `Before NMI`; `Before NMI`, `After NMI`
   - `mesen-s_superfx_overclock` (:128) = `100%`; `100%`, `200%`, `300%`, `400%`, `500%`, `1000%`
   - `mesen-s_hle_coprocessor` (:130) = `disabled`; `disabled`, `enabled`
5. **Quirks:** Array is local to a function and `static constexpr`. Default is the first value. Keys contain a hyphen in the core name.

### mgba

Commit 7a12d6d4b9acb14c0ae62c9166b6a2f3d08007f6.

1. **Declared** in `src/platform/libretro/libretro_core_options.h`, first option at line 87. Form: v2. Sent by: src/platform/libretro/libretro_core_options.h:478/481 (`_V2_INTL`, or `_V2` when built with HAVE_NO_LANGEXTRA); v1 :592/:594; SET_VARIABLES :674.
2. **Count:** 17 static; categories: 5 (system, video, audio, input, performance). Added at run time: values of one option only: `mgba_gb_colors`. Build gates: `COLOR_16_BIT` + `COLOR_5_6_5` on (CMakeLists.txt:1083; only PS2 differs), so color_correction and interframe_blending are present. There is no jni/: Android is a CMake build (.gitlab-ci.yml:155-158). Inferred.
3. **Keys:** literal. Example: `mgba_gb_model` (line 87), default `Autodetect`, values `Autodetect`, `Game Boy`, `Super Game Boy`, `Game Boy Color`, `Super Game Boy Color`, `Game Boy Advance`.
4. **Looks and performance:**
   - `mgba_gb_colors` (:133) = `Grayscale` (values filled at run time); `Grayscale`, `DMG Green`, `GB Pocket` ... `SGB 4-H` (48 values)
   - `mgba_gb_colors_preset` (:147) = `0`; `0`, `1`, `2`, `3`
   - `mgba_sgb_borders` (:163) = `ON`; `ON`, `OFF`
   - `mgba_color_correction` (:178) = `OFF`; `OFF`, `GBA`, `GBC`, `Auto`
   - `mgba_interframe_blending` (:194) = `OFF`; `OFF`, `mix`, `mix_smart`, `lcd_ghosting`, `lcd_ghosting_fast`
   - `mgba_audio_low_pass_filter` (:212) = `disabled`; `disabled`, `enabled`
   - `mgba_audio_low_pass_range` (:226) = `60`; `5`, `10`, `15` ... `95` (19 values)
   - `mgba_idle_optimization` (:309) = `Remove Known`; `Remove Known`, `Detect and Remove`, `Don't Remove`
   - `mgba_frameskip` (:324) = `disabled`; `disabled`, `auto`, `auto_threshold`, `fixed_interval`
   - `mgba_frameskip_threshold` (:340) = `33`; `15`, `18`, `21` ... `60` (16 values)
   - `mgba_frameskip_interval` (:368) = `0`; `0`, `1`, `2` ... `10` (11 values)
5. **Quirks:** `mgba_gb_colors` declares one value; `retro_set_environment` overwrites the list from `_colorPresets` in src/gb/overrides.c (libretro.c:1289-1303). That table is static: the script read 48 names from it.

### mupen64plus_next

Commit 15bada85906593376e8fd697f1b0b3af3a20f512.

1. **Declared** in `libretro/libretro_core_options.h`, first option at line 68. Form: v2. Sent by: libretro/libretro_core_options.h:1791/1794 (`_V2_INTL`, or `_V2` when built with HAVE_NO_LANGEXTRA); v1 :1905/:1907; SET_VARIABLES :1987.
2. **Count:** 83 static; categories: 4 (input, gliden64, parallel_rdp, angrylion). Added at run time: no. Build gates: gles3 arm64: HAVE_OPENGLES + HAVE_OPENGLES3, not HAVE_OPENGLES2 (.gitlab-ci.yml:12-16, :134-137; Makefile.common:493-497); HAVE_PARALLEL_RDP, HAVE_PARALLEL_RSP, HAVE_THR_AL, LLE (jni/Android.mk:38-43; Makefile.common:394-396, :423-427, :459); DYNAREC (Makefile.common:229). Inferred.
3. **Keys:** macro: `CORE_NAME "-x"`, CORE_NAME = "mupen64plus" (custom/mupen64plus-next_common.h:171, a default the desktop Makefile:87-88 can override; jni/Android.mk does not). Example: `mupen64plus-rdp-plugin` (line 68), default `gliden64`, values `angrylion`, `parallel`, `gliden64`.
4. **Looks and performance:**
   - `mupen64plus-rdp-plugin` (:68) = `gliden64`; `angrylion`, `parallel`, `gliden64`
   - `mupen64plus-43screensize` (:87) = `640x480`; `320x240`, `640x480`, `960x720` ... `3840x2880` (13 values)
   - `mupen64plus-169screensize` (:112) = `960x540`; `640x360`, `960x540`, `1280x720` ... `10240x4320` (18 values)
   - `mupen64plus-aspect` (:142) = `4:3`; `4:3`, `16:9`, `16:9 adjusted`
   - `mupen64plus-EnableNativeResFactor` (:157) = `0`; `0`, `1`, `2`, `3`, `4`, `5`, `6`, `7`, `8`
   - `mupen64plus-ThreadedRenderer` (:178) = `False`; `True`, `False`
   - `mupen64plus-BilinearMode` (:192) = `standard`; `3point`, `standard`
   - `mupen64plus-MultiSampling` (:265) = `0`; `0`, `2`, `4`, `8`, `16`
   - `mupen64plus-FXAA` (:283) = `0`; `0`, `1`
   - `mupen64plus-EnableFBEmulation` (:311) = `True`; `False`, `True`
   - `mupen64plus-EnableCopyColorToRDRAM` (:343) = `Async`; `Off`, `Sync`, `Async`, `TripleBuffer`
   - `mupen64plus-EnableNativeResTexrects` (:465) = `Disabled`; `Disabled`, `Unoptimized`, `Optimized`
   - `mupen64plus-EnableOverscan` (:560) = `Enabled`; `Disabled`, `Enabled`
   - `mupen64plus-txFilterMode` (:868) = `None`; `None`, `Smooth filtering 1`, `Smooth filtering 2`, `Smooth filtering 3`, `Smooth filtering 4`, `Sharp filtering 1`, `Sharp filtering 2`
   - `mupen64plus-txEnhancementMode` (:887) = `None`; `None`, `As Is`, `X2` ... `6xBRZ` (14 values)
   - `mupen64plus-txHiresEnable` (:927) = `False`; `False`, `True`
   - `mupen64plus-parallel-rdp-overscan` (:1040) = `0` (default NULL in source; first value shown); `0`, `2`, `4` ... `64` (33 values)
   - `mupen64plus-parallel-rdp-vi-aa` (:1112) = `True` (default NULL in source; first value shown); `True`, `False`
   - `mupen64plus-parallel-rdp-vi-bilinear` (:1126) = `True` (default NULL in source; first value shown); `True`, `False`
   - `mupen64plus-parallel-rdp-upscaling` (:1153) = `1x` (default NULL in source; first value shown); `1x`, `2x`, `4x`, `8x`
   - `mupen64plus-parallel-rdp-downscaling` (:1194) = `disable` (default NULL in source; first value shown); `disable`, `1/2`, `1/4`, `1/8`
   - `mupen64plus-parallel-rdp-deinterlace-method` (:1235) = `Bob` (default NULL in source; first value shown); `Bob`, `Weave`
   - `mupen64plus-angrylion-vioverlay` (:1250) = `Filtered`; `Filtered`, `AA+Blur`, `AA+Dedither`, `AA only`, `Unfiltered`, `Depth`, `Coverage`
   - `mupen64plus-angrylion-sync` (:1269) = `Low`; `Low`, `Medium`, `High`
   - `mupen64plus-angrylion-multithread` (:1284) = `all threads`; `all threads`, `1`, `2` ... `75` (65 values)
   - `mupen64plus-cpucore` (:1376) = `dynamic_recompiler`; `pure_interpreter`, `cached_interpreter`, `dynamic_recompiler`
   - `mupen64plus-rsp-plugin` (:1397) = `hle`; `cxd4`, `parallel`, `hle`
   - `mupen64plus-FrameDuping` (:1416) = `False`; `False`, `True`
   - `mupen64plus-Framerate` (:1434) = `Original`; `Original`, `Fullspeed`
   - `mupen64plus-virefresh` (:1448) = `Auto`; `Auto`, `1500`, `2200`
   - `mupen64plus-CountPerOp` (:1492) = `0`; `0`, `1`, `2`, `3`, `4`, `5`
   - `mupen64plus-CountPerOpDenomPot` (:1510) = `0`; `0`, `1`, `2` ... `11` (12 values)
5. **Quirks:** Macro defined in a header, not in the options file. `#if` around rows, single values, defaults and descriptions. 14 options omit the default field entirely (all in the ParaLLEl-RDP group, :1027-1235), leaving it NULL. Keys keep mixed case. `EnableN64DepthCompare` (:515) and `EnableShadersStorage` are read by libretro.c but not declared in this build. Options of the inactive plugins are hidden at run time (libretro.c:318-326).

### neocd

Commit b1e04c738cb48a1dae0574b8877f6a116d270ca1.

1. **Declared** in `src/libretro_variables.cpp`, first option at line 193. Form: built at runtime (v2, plus a parallel retro_variable list). Sent by: src/libretro_variables.cpp:233 (`_V2`); SET_VARIABLES :239.
2. **Count:** 8 static; categories: 3 (system, video, advanced). Added at run time: yes: `neocd_bios` exists only if BIOS files are found, and its values and default are their descriptions. Build gates: none
3. **Keys:** C++ constants (`VARIABLE_REGION = "neocd_region"`, :12 on). Example: `neocd_region` (line 193), default `Japan`, values `Japan`, `USA`, `Europe`.
4. **Looks and performance:**
   - `neocd_region` (:193) = `Japan`; `Japan`, `USA`, `Europe`
   - `neocd_overscan_h` (:202) = `8`; `8`, `4`, `0`, `12`, `16`
   - `neocd_cdspeedhack` (:206) = `Off`; `On`, `Off`
   - `neocd_loadskip` (:209) = `On`; `On`, `Off`
   - `neocd_cpu_overclock` (:212) = `100%`; `100%`, `110%`, `125%`, `150%`, `200%`
   - `neocd_aspect_ratio` (:218) = `1:1 PAR`; `1:1 PAR`, `45:44 PAR`, `4:3 DAR`
5. **Quirks:** No initialiser arrays at all: each option is a call `fillBasicOption(option, KEY, DESC, CATEGORY, DEFAULT, VALUES)` (:193-219) with values in separate `const char* const[]` lists (:47-51). The two lists disagree on one default: `neocd_cdspeedhack` is Off in v2 (:206) and On in the retro_variable list (:177).

### picodrive

Commit 1890c2932234c9d30f4cd3851d02228baae8f09e.

1. **Declared** in `platform/libretro/libretro_core_options.h`, first option at line 93. Form: v2. Sent by: platform/libretro/libretro_core_options.h:534/537 (`_V2_INTL`, or `_V2` when built with HAVE_NO_LANGEXTRA); v1 :648/:650; SET_VARIABLES :730.
2. **Count:** 20 static; categories: 6 (system, video, audio, input, performance, hacks). Added at run time: no. Build gates: `DRC_SH2` off on arm64 (jni/Android.mk:20; :37 sets it only for TARGET_ARCH arm; common.mak:166-167), so `picodrive_drc` is absent. Inferred.
3. **Keys:** literal. Example: `picodrive_region` (line 93), default `Auto`, values `Auto`, `Japan NTSC`, `Japan PAL`, `US`, `Europe`.
4. **Looks and performance:**
   - `picodrive_region` (:93) = `Auto`; `Auto`, `Japan NTSC`, `Japan PAL`, `US`, `Europe`
   - `picodrive_aspect` (:177) = `PAR`; `PAR`, `4/3`, `CRT`
   - `picodrive_ggghost` (:192) = `off`; `off`, `weak`, `normal`
   - `picodrive_renderer` (:207) = `accurate`; `accurate`, `good`, `fast`
   - `picodrive_sound_rate` (:222) = `44100`; `16000`, `22050`, `32000`, `44100`, `native`
   - `picodrive_fm_filter` (:239) = `off`; `off`, `on`
   - `picodrive_frameskip` (:374) = `disabled`; `disabled`, `auto`, `manual`
   - `picodrive_frameskip_threshold` (:389) = `33`; `15`, `18`, `21` ... `60` (16 values)
   - `picodrive_sprlim` (:417) = `disabled`; `disabled`, `enabled`
   - `picodrive_overclk68k` (:431) = `disabled`; `disabled`, `+25%`, `+50%`, `+75%`, `+100%`, `+200%`, `+400%`
5. **Quirks:** `picodrive_fmchip` declares default "off", which is not among its values (:267-278).

### pokemini

Commit 132111b76343559860532a1ccc094f93f1ed5650.

1. **Declared** in `libretro/libretro_core_options.h`, first option at line 53. Form: v1. Sent by: libretro/libretro_core_options.h:442 (`_INTL`) / :444; SET_VARIABLES :538.
2. **Count:** 13 static; categories: 0. Added at run time: no. Build gates: `_3DS` off: `pokemini_video_scale` goes to 7x with default 4x. Inferred.
3. **Keys:** literal. Example: `pokemini_video_scale` (line 53), default `4x`, values `1x`, `2x`, `3x`, `4x`, `5x`, `6x`, `7x`.
4. **Looks and performance:**
   - `pokemini_video_scale` (:53) = `4x`; `1x`, `2x`, `3x`, `4x`, `5x`, `6x`, `7x`
   - `pokemini_60hz_mode` (:75) = `enabled`; `disabled`, `enabled`
   - `pokemini_lcdfilter` (:86) = `dotmatrix`; `dotmatrix`, `scanline`, `none`
   - `pokemini_lcdmode` (:98) = `analog`; `analog`, `3shades`, `2shades`
   - `pokemini_lcdcontrast` (:110) = `64`; `0`, `16`, `32`, `48`, `64`, `80`, `96`
   - `pokemini_lcdbright` (:126) = `0`; `-80`, `-60`, `-40`, `-20`, `0`, `20`, `40`, `60`, `80`
   - `pokemini_palette` (:144) = `Default`; `Default`, `Old`, `Monochrome` ... `Monochrome Vector` (14 values)
   - `pokemini_lowpass_filter` (:178) = `disabled`; `disabled`, `enabled`
   - `pokemini_lowpass_range` (:189) = `60`; `5`, `10`, `15` ... `95` (19 values)
5. **Quirks:** `#if` inside a values list and around a default (:60-70). `pokemini_lcdfilter` hidden at scale 1x (libretro.c:732-739).

### prosystem

Commit 8a88014287c7a01cd568067e5a557d0a2b2a051f.

1. **Declared** in `core/libretro_core_options.h`, first option at line 134. Form: v2 (+ a separate hand-written v1 array). Sent by: core/libretro_core_options.h:312/314; v1 :330/:332; SET_VARIABLES :423.
2. **Count:** 4 static; categories: 3 (video, audio, input). Added at run time: no. Build gates: none
3. **Keys:** literal. Example: `prosystem_color_depth` (line 134), default `16bit`, values `16bit`, `24bit`.
4. **Looks and performance:**
   - `prosystem_color_depth` (:134) = `16bit`; `16bit`, `24bit`
   - `prosystem_low_pass_filter` (:148) = `disabled`; `disabled`, `enabled`
   - `prosystem_low_pass_range` (:162) = `60`; `5`, `10`, `15` ... `95` (19 values)
5. **Quirks:** v2 array is `option_defs_us_v2` (:132), `option_defs_us` is v1 (:52). Same keys, defaults and values.

### snes9x

Commit fae2fea08f74180759ef540ee94259213f503480.

1. **Declared** in `libretro/libretro_core_options.h`, first option at line 78. Form: v2. Sent by: libretro/libretro_core_options.h:1042/1045 (`_V2_INTL`, or `_V2` when built with HAVE_NO_LANGEXTRA); v1 :1156/:1158; SET_VARIABLES :1244.
2. **Count:** 43 static; categories: 3 (hacks, lightgun, advanced_av). Added at run time: no. Build gates: none
3. **Keys:** literal. Example: `snes9x_region` (line 78), default `auto`, values `auto`, `ntsc`, `pal`.
4. **Looks and performance:**
   - `snes9x_region` (:78) = `auto`; `auto`, `ntsc`, `pal`
   - `snes9x_aspect` (:93) = `4:3`; `4:3`, `4:3 scaled`, `uncorrected`, `auto`, `ntsc`, `pal`
   - `snes9x_overscan` (:111) = `enabled`; `enabled`, `12_pixels`, `16_pixels`, `auto`, `disabled`
   - `snes9x_mode7_hires` (:128) = `disabled`; `disabled`, `2x`, `4x`, `2x_hv`, `4x_hv`
   - `snes9x_mode7_hires_bilinear` (:145) = `disabled`; `disabled`, `stable`, `smooth`
   - `snes9x_hires_blend` (:160) = `disabled`; `disabled`, `merge`, `blur`
   - `snes9x_blargg` (:175) = `disabled`; `disabled`, `monochrome`, `rf`, `composite`, `s-video`, `rgb`
   - `snes9x_audio_interpolation` (:193) = `gaussian`; `gaussian`, `cubic`, `sinc`, `none`, `linear`
   - `snes9x_overclock_superfx` (:224) = `100%`; `50%`, `60%`, `70%` ... `500%` (14 values)
   - `snes9x_superfx_timing` (:250) = `compat`; `compat`, `hardware`
   - `snes9x_overclock_cycles` (:264) = `disabled`; `disabled`, `light`, `compatible`, `max`
   - `snes9x_reduce_sprite_flicker` (:280) = `disabled`; `disabled`, `enabled`
   - `snes9x_gfx_transp` (:760) = `enabled`; `enabled`, `disabled`
5. **Quirks:** Hides its `show_*_settings` toggles when categories are supported (libretro.cpp:256-270).

### stella

Commit 5d206d713251ad7481ad2322742553105195968e.

1. **Declared** in `src/os/libretro/libretro.cxx`, first option at line 1007. Form: v2 (+ a separate hand-written retro_variable array). Sent by: src/os/libretro/libretro.cxx:1672 (`_V2`); SET_VARIABLES :1674.
2. **Count:** 26 static; categories: 4 (system, video, audio, input). Added at run time: no. Build gates: none
3. **Keys:** literal. Example: `stella_console` (line 1007), default `auto`, values `auto`, `ntsc`, `pal`, `secam`, `ntsc50`, `pal60`, `secam60`.
4. **Looks and performance:**
   - `stella_console` (:1007) = `auto`; `auto`, `ntsc`, `pal`, `secam`, `ntsc50`, `pal60`, `secam60`
   - `stella_palette` (:1026) = `standard`; `standard`, `z26`, `user`, `custom`
   - `stella_filter` (:1042) = `disabled`; `disabled`, `composite`, `s-video`, `rgb`, `badly adjusted`
   - `stella_crop_hoverscan` (:1059) = `disabled`; `enabled`, `disabled`
   - `stella_crop_voverscan` (:1073) = `0`; `0`, `1`, `2` ... `24` (25 values)
   - `stella_ntsc_aspect` (:1110) = `par`; `par`, `75`, `76` ... `125` (52 values)
   - `stella_pal_aspect` (:1174) = `par`; `par`, `75`, `76` ... `125` (52 values)
   - `stella_phosphor` (:1253) = `auto`; `auto`, `on`, `off`
   - `stella_phosphor_blend` (:1268) = `60`; `0`, `5`, `10` ... `100` (21 values)
   - `stella_detect_pal60` (:1503) = `disabled`; `disabled`, `enabled`
   - `stella_detect_ntsc50` (:1515) = `disabled`; `disabled`, `enabled`
5. **Quirks:** Arrays are `option_defs` / `option_categories` (:1005, :997), not the usual names. The retro_variable list (:1639) has the same 26 keys and defaults but a different value order for 18. The file defines function-like macros elsewhere, which stopped the first version of the script.

### vice_x64sc

Commit 76cde0b2cc4e52106618f2cc5d9d1112d9205c89.

1. **Declared** in `libretro/libretro-core.c`, first option at line 2736. Form: v2, values partly filled at runtime. Sent by: libretro/libretro-core.c:4954 (`_V2_INTL`) / :4957; v1 :5068/:5070; SET_VARIABLES :5150.
2. **Count:** 113 static; categories: 8 (system, audio, video, media, input, hotkey, retropad, osd). Added at run time: values only: `vice_cartridge` (files found on disk) and the 39 `vice_mapper_*` options (static key table). Build gates: `__X64SC__` on: EMUTYPE=x64sc from the CI matrix (.gitlab-ci.yml:13-14, :190-194), Makefile.common:403-404, Makefile.x64sc:1. `ANDROID` on, so gfx_colors default is 16bit (:3552) and resid_sampling default is fast (:3881). HAVE_RESID33 is never assigned in the makefiles (Makefile.x64sc:66), so the "ReSID-3.3" value is taken as absent. Inferred.
3. **Keys:** literal; the chip name in a key depends on the emulator (`vice_vicii_*` here, `vice_vic_*`, `vice_ted_*` elsewhere). Example: `vice_c64_model` (line 2736), default `C64 PAL auto`, values `C64 PAL auto`, `C64 NTSC auto`, `C64C PAL auto` ... `C64 JAP NTSC` (14 values).
4. **Looks and performance:**
   - `vice_c64_model` (:2736) = `C64 PAL auto`; `C64 PAL auto`, `C64 NTSC auto`, `C64C PAL auto` ... `C64 JAP NTSC` (14 values)
   - `vice_autoloadwarp` (:2908) = `disabled`; `disabled`, `enabled`, `mute`, `disk`, `disk_mute`, `tape`, `tape_mute`
   - `vice_warp_boost` (:2928) = `disabled`; `disabled`, `enabled`
   - `vice_drive_true_emulation` (:2958) = `enabled`; `disabled`, `enabled`
   - `vice_aspect_ratio` (:3082) = `auto`; `auto`, `pal`, `ntsc`, `raw`
   - `vice_crop` (:3099) = `disabled`; `disabled`, `small`, `medium`, `maximum`, `auto`, `auto_disable`, `manual`
   - `vice_crop_delay` (:3118) = `enabled`; `disabled`, `enabled`
   - `vice_crop_mode` (:3132) = `both`; `both`, `horizontal`, `vertical`, `16:9`, `16:10`, `4:3`, `5:4`
   - `vice_vicii_filter` (:3250) = `disabled`; `disabled`, `enabled_noblur`, `enabled_lowblur`, `enabled_medblur`, `enabled`
   - `vice_external_palette` (:3397) = `default`; `default`, `c64hq`, `c64s` ... `vice` (29 values)
   - `vice_gfx_colors` (:3541) = `16bit`; `16bit`, `24bit`
   - `vice_drive_sound_emulation` (:3698) = `20%`; `disabled`, `5%`, `10%` ... `100%` (21 values)
   - `vice_sid_engine` (:3805) = `ReSID`; `FastSID`, `ReSID`, `ReSID-FP`
   - `vice_sid_model` (:3834) = `default`; `default`, `6581`, `8580`, `8580RD`
   - `vice_resid_sampling` (:3868) = `fast`; `fast`, `interpolation`, `fast resampling`, `resampling`
   - `vice_sound_sample_rate` (:4025) = `48000`; `22050`, `44100`, `48000`, `96000`
5. **Quirks:** Array is a function-local static (:2508) with 102 `#if`/`#elif` lines selecting whole rows, keys, texts, values and defaults. Values lists for 13 options are macros in another header (libretro-core.h:69, :81, :93, :118): without that header the first version of the script silently returned empty lists. `vice_cartridge` is empty with a NULL default in source; "none" is added first at run time (:4875-4923). Mapper values come from `retro_keys[]` (libretro-mapper.h:101) with a filter for hotkeys (:4823-4874). `vice_vicii_filter` values have no NULL terminator (:3250). SET_CORE_OPTIONS_DISPLAY appears on 109 lines.

### virtualjaguar

Commit 428cd8867d59ff2f0e542b6ae2e0fce2afe7cee3.

1. **Declared** in `libretro_core_options.h`, first option at line 135. Form: v2. Sent by: libretro_core_options.h:1864/1867 (`_V2_INTL`, or `_V2` when built with HAVE_NO_LANGEXTRA); v1 :1978/:1980; SET_VARIABLES :2060. Re-sent during play from libretro.c:2748 and :2767.
2. **Count:** 118 static; categories: 10 (video, bios_boot, cdrom, network, input, input_p1, input_p2, diagnostics, speed, accuracy). Added at run time: values of one option only: `virtualjaguar_netlink_host` gains LAN peers (libretro.c:2187-2235). Build gates: none
3. **Keys:** literal. Example: `virtualjaguar_usefastblitter` (line 135), default `disabled`, values `disabled`, `enabled`.
4. **Looks and performance:**
   - `virtualjaguar_usefastblitter` (:135) = `disabled`; `disabled`, `enabled`
   - `virtualjaguar_true_color` (:149) = `disabled`; `disabled`, `enabled`
   - `virtualjaguar_internal_resolution` (:163) = `1x`; `1x`, `2x`
   - `virtualjaguar_widescreen` (:177) = `disabled`; `disabled`, `enabled`
   - `virtualjaguar_pertitle_defaults` (:191) = `enabled`; `enabled`, `disabled`
   - `virtualjaguar_enhancement_hooks` (:205) = `disabled`; `disabled`, `enabled`
   - `virtualjaguar_risc_idle_skip` (:240) = `enabled`; `disabled`, `enabled`
   - `virtualjaguar_blit_memo` (:254) = `disabled`; `disabled`, `enabled`, `verify`
   - `virtualjaguar_frameskip` (:269) = `disabled`; `disabled`, `auto`, `auto_threshold_15`, `auto_threshold_30`, `auto_threshold_45`
   - `virtualjaguar_frameskip_max` (:286) = `3`; `1`, `2`, `3`, `4`
   - `virtualjaguar_enhancement_profile` (:302) = `auto`; `auto`, `quality`, `performance`
   - `virtualjaguar_m68k_clock_scale` (:317) = `1x`; `0.5x`, `1x`, `1.5x`, `2x`, `3x`
   - `virtualjaguar_risc_clock_scale` (:334) = `1x`; `0.5x`, `1x`, `1.5x`, `2x`
   - `virtualjaguar_dram_timing` (:350) = `disabled`; `disabled`, `enabled`
   - `virtualjaguar_gpu_pipeline_timing` (:364) = `disabled`; `disabled`, `enabled`
   - `virtualjaguar_blitter_timing` (:378) = `disabled`; `disabled`, `enabled`, `m68k`
   - `virtualjaguar_texture_replace` (:721) = `disabled`; `disabled`, `enabled`
   - `virtualjaguar_pal` (:765) = `disabled`; `disabled`, `enabled`
   - `virtualjaguar_memory_track` (:825) = `enabled`; `enabled`, `disabled`
5. **Quirks:** `INPUT_OPTIONS` is a macro that expands to a whole braced values list (:14-39), used by 48 options. Help text is amended per game and re-sent (libretro.c:2743-2768). Per-title presets change effective values without changing the declared default (`virtualjaguar_pertitle_defaults`, :191).

### yabasanshiro

Commit 09ed8e5b2e97e7a848ea2514545c34c7b809e399.

1. **Declared** in `yabause/src/libretro/libretro.c`, first option at line 100. Form: retro_variable. Sent by: yabause/src/libretro/libretro.c:142 (SET_VARIABLES, the only call).
2. **Count:** 11 static; categories: 0. Added at run time: no. Build gates: `DYNAREC_DEVMIYAX` on for arm64 (yabause/src/libretro/jni/Android.mk:23-25; Makefile.common:25-26) so `sh2coretype` is present; `__APPLE__` off so `rbg_use_compute_shader` is present. Inferred.
3. **Keys:** literal. Example: `yabasanshiro_force_hle_bios` (line 100), default `disabled`, values `disabled`, `enabled`.
4. **Looks and performance:**
   - `yabasanshiro_frameskip` (:101) = `enabled`; `enabled`, `disabled`
   - `yabasanshiro_sh2coretype` (:107) = `dynarec`; `dynarec`, `interpreter`
   - `yabasanshiro_polygon_mode` (:109) = `perspective_correction`; `perspective_correction`, `gpu_tesselation`, `cpu_tesselation`
   - `yabasanshiro_resolution_mode` (:110) = `original`; `original`, `2x`, `4x`, `720p`, `1080p`, `4k`
   - `yabasanshiro_rbg_resolution_mode` (:111) = `original`; `original`, `2x`, `720p`, `1080p`, `Fit_to_emulation`
   - `yabasanshiro_rbg_use_compute_shader` (:113) = `disabled`; `disabled`, `enabled`
5. **Quirks:** Array is local to a function. `#if` around rows. Default is the first value.

# What a read of the Nova answers for the display research

## Status: Done
Started: 2026-12-25 17:43 CST · Updated: 2026-12-25 17:45 CST
The reads are done and recorded here. Three things they can't answer need a game started or a file written, and are with
the orchestration session as steps.

## Goal

The user connected their Retroid Pocket Nova on 2026-12-25 ("the nova is connected now. tell the threads if they are
waiting on answers from reading it", relayed by the orchestration session). Read from it, and nothing else, whatever
bears on this thread's open questions: the research's three device checks left (tasks/backlog.md), the 120 Hz
follow-up's facts about this panel, and the core options piece.

## Decisions

- **Reads only.** `adb shell` commands that print or list: `wm size`, `wm density`, `getprop`, `dumpsys display`,
  `settings get`, `ls`, `find`, `stat`, `grep`, `cat`, `pidof`, `dumpsys activity activities`. No app started or
  closed, nothing written, the user asked nothing. Why: several threads share the device, and the orchestration
  session puts anything more into one sitting.
- **`retroarch.cfg` was not printed whole.** Only named display keys were grepped out of it, since the file can hold
  account names and tokens.
- **No file names of games are recorded,** only folders and kinds.

## What was read (2026-12-25 17:43 to 17:46 CST)

The device: model "Retroid Pocket Nova", `ro.soc.model` QCS8550, SDK 33. ES-DE was in front; RetroArch was not running.

### The screen

| | value | from |
|---|---|---|
| panel | 960x1280 | `wm size`; `mBaseDisplayInfo … real 960 x 1280` |
| as held | 1280x960, rotation 1 | `mOverrideDisplayInfo … real 1280 x 960` |
| inside the system bars | 1280x912 | the same line, `app 1280 x 912` |
| density | 320 (320.842 x 318.745) | `wm density`; the same line |
| modes | id 1: 60.000004 Hz; id 2: 120.00001 Hz; one size | `supportedModes` |
| mode now | id 1, 60 Hz | `mActiveModeId=1` |
| default mode | id 2, 120 Hz | `mDefaultModeId=2` |
| user's preferred mode | none | `mUserPreferredModeId=-1` |
| what Android allows | 0 to 60 Hz by itself, 0 to 240 Hz on an app's request | `mDisplayModeSpecs={baseModeId=1 … primaryRefreshRateRange=[0 60] appRequestRefreshRateRange=[0 240]}` |
| why 60 | `PRIORITY_DEFAULT_REFRESH_RATE -> … maxRefreshRate=60.0`; `mDefaultRefreshRate: 60.0`, `mDefaultPeakRefreshRate: 240.0` | the votes |
| rate settings | `peak_refresh_rate`, `min_refresh_rate`, `user_refresh_rate`: null in system, secure and global | `settings get` |
| HDR types | [2, 3], max luminance 420 | `hdrCapabilities` |
| screens | one | `Logical Displays: size=1` |

So the research's section 1 for the Nova (1280x960 held, 60 and 120 Hz, from the earlier project's notes) is now read
from the device. Nothing pins the rate: with no app asking, Android keeps this panel at 60 Hz, though the panel's
default mode is the 120 Hz one.

### RetroArch's file

`Android/data/com.retroarch.aarch64/files/retroarch.cfg`, 3,365 lines, last written 2026-10-30 10:41. The named keys:

| key | value |
|---|---|
| `video_driver` | `gl` |
| `video_refresh_rate` | `60.000000` |
| `video_vsync`, `video_swap_interval` | `true`, `1` |
| `video_black_frame_insertion`, `video_bfi_dark_frames` | `0`, `1` |
| `video_shader_subframes`, `video_scan_subframes` | `1`, `false` |
| `video_autoswitch_refresh_rate`, `vrr_runloop_enable` | `0`, `false` |
| `video_shader_enable` | `false` |
| `video_shader_dir` | `/data/user/0/com.retroarch.aarch64/shaders` |
| `bundle_assets_dst_path`, `…_subdir` | `/data/user/0/com.retroarch.aarch64`, `assets` |
| `bundle_assets_extract_last_version`, `…_version_current` | `1763607214`, `1763607214` |
| `video_shader_preset_save_reference_enable` | `true` |
| `aspect_ratio_index` | `22` |
| `video_scale_integer`, `video_smooth`, `video_fullscreen` | `false`, `false`, `false` |
| `rgui_config_directory` | `/storage/emulated/0/RetroArch/config` |
| `global_core_options`, `game_specific_options`, `core_options_path` | `false`, `true`, empty |
| `auto_overrides_enable`, `auto_shaders_enable` | `true`, `true` |

- **`video_shader_dir` on this install is the folder the bundled pack is unpacked into,** `<bundle_assets_dst_path>/shaders`.
  That is the research's "what `video_shader_dir` reads as" (section 9, check 1), for an install nobody pointed
  elsewhere. Whether this file is as RetroArch first wrote it isn't known: someone has used this RetroArch.
- **The unpacking is recorded as done** for versionCode 1763607214, the APK the research read.
- **RetroArch's file says 60 Hz,** as the research said its Android build would (no `get_refresh_rate`). What the
  panel does while a game runs is not in the file.

### RetroArch's config folder

`/storage/emulated/0/RetroArch/config` holds two files: `Snes9x/Snes9x.cfg` (four input lines, 2026-11-09) and
`mGBA/mGBA.opt` (2026-10-30). No preset, no remap, no file per content folder or per game.

- **`mGBA.opt` holds 17 options, one `key = "value"` line each, in alphabetical order.** The research's read of mGBA's
  source counted 17 (tasks/2026-12-22-core-options-read.md). So this file, which RetroArch wrote, holds every option
  the core declares, as the research said from RetroArch's source. One core, one file.

## What a read can't answer

Sent to the orchestration session as steps, for one sitting:

1. **What the panel does with a game running** (the research's check 4, and the 120 Hz follow-up's first fact): whether
   RetroArch at these settings leaves the panel at 60 Hz or the panel goes to 120, and whether the game runs at the
   right speed. A game has to be started; the mode is then a read (`mActiveModeId`).
2. **Whether RetroArch saves over a core options file adb created** (the research's check 3; it did save over a preset
   on the RP5). A file has to be written and an option changed in the menu.
3. **Which height RetroArch scales into on this model,** 960 or 912 (`devices.md` check 53). A Game Boy game can't tell
   them apart here (6 x 144 = 864 fits both); a Game Boy Advance game can: 6 x 160 = 960 against 5 x 160 = 800.

Not this device's to answer: the Thor's bottom screen's and the Pocket DMG's modes.

## Progress

- 2026-12-25 17:43 CST: the device answers; `wm size`, `wm density`, `getprop`, `dumpsys display` (523 lines, kept in
  the session's scratchpad, not in the repo), the rate settings.
- 2026-12-25 17:44 CST: the named keys of `retroarch.cfg`; the config folder listed by kind; which app is in front.
- 2026-12-25 17:46 CST: `mGBA.opt` and `Snes9x.cfg` printed.
- 2026-12-25 17:45 CST: recorded; the backlog line rewritten; the steps sent on.

## Open / blocked

- The three steps above wait for the orchestration session's sitting and the user's "ready".
- reap has no stored screen facts for the Nova. `reap-scan models probe --screen` writes them into the checkout; that
  is display plan 1's command and not run here.

# Display, shaders and core options: research and proposal

## Status: Done
Started: 2026-12-22 16:56 CST · Updated: 2026-12-22 17:52 CST
Research, a proposal, and the user's answers to it. Nothing is built, no doc under `docs/` is changed, and nothing was
written to a device. The twelve decisions and the six designs are answered (sections 7, 8 and 10); six facts wait on
a device (section 9).

## Goal

Find out what reap needs in order to set RetroArch's core options, display settings and shaders, with presets and
defaults that follow each device's screen (spec.md, Planned: Display), and propose it. The user, 2026-12-22: "create a
new thread is research the retroarch core options, display, and shader settings. this is going to need specs of
devices: screen ratio and refresh rate since i want to have presets/defaults for these."

## Decisions

How this research was done; what it proposes is in sections 6 to 8.

- **Every fact carries its source.** The marks:
  - `RA:` a file and line in RetroArch at `v1.22.2`, commit `69a4f0ea1e8aaf442ae4858f2e7f2b31a1776576`, the commit
    reap's stored scan was read from (`src/reap/data/apps/retroarch.scan.json`, `source`);
  - `scan:` a key or place in one of reap's stored scans, `src/reap/data/apps/<app>.scan.json`;
  - `APK:` the file list of `RetroArch_aarch64.apk` 1.22.2_GIT, versionCode 1763607214, target SDK 28 (read with
    reap's `inspect_apk`), from the earlier project's cache; the release reap installs
    (docs/topics/retroarch.md, "Which RetroArch");
  - `RP5:` a read-only query of the connected Retroid Pocket 5 on 2026-12-22, build
    `RP5_V1.0.0.189_20251128_174732_user` (`getprop ro.build.display.id`), Android 13;
  - `old:` a file and line in the earlier project, `~/Projects/retro-emulation-scripts`, at commit `0fddabf`;
  - a URL, read 2026-12-22 by a subagent that fetched the page, unless marked "snippet only";
  - `cores:` a file and line in a core's tree, in `tasks/2026-12-22-core-options-read.md`.
- **Not seen on a device** unless marked `RP5:`. Everything about RetroArch's behaviour is from its source. Section 9
  lists what a device has to confirm.
- **The earlier project is read for facts.** Section 4 reports what it holds. Its designs are in section 8, as
  questions, and are used nowhere.
- **Defaults I can't source are labelled as mine.** reap has measured no emulator's speed on any chipset, and neither
  did the earlier project (`old: config/performance.yaml:14-15`: "a declared label, not a measurement").

## 1. The devices

### What each source says

| | Retroid Pocket 5 | Retroid Pocket Nova | AYN Thor, top | AYN Thor, bottom | AYANEO Pocket DMG |
|---|---|---|---|---|---|
| size, as held | 1920x1080 | 1280x960 | 1920x1080 | 1240x1080 | 1240x1080 |
| aspect ratio | 16:9 | 4:3 | 16:9 | 31:27 (1.148) | 31:27 (1.148) |
| panel, before rotation | 1080x1920 (`wm size`) | not recorded | not recorded | 1080x1240 (the probe's "Screen-2") | 1080x1240 (`wm size`) |
| refresh | 60 Hz, one mode | 120 Hz fastest; 60 and 120 | a 120 Hz mode | a 120 Hz mode (probe); 60 Hz (reviews) | not probed; 60 Hz (one retailer) |
| diagonal | 5.5" | 4.5" | 6" | 3.92" | 3.92" |
| panel type | AMOLED | AMOLED | AMOLED | AMOLED | OLED |
| HDR | reported by the device | not stated | not stated | not stated | not stated |
| confirmed by a device, for reap | yes, 2026-12-22 | no | no | no | no |

Sources, by cell:

- **RP5, all from the connected device:**
  - `adb shell wm size` → `Physical size: 1080x1920`; `adb shell wm density` → `Physical density: 360`.
  - `adb shell dumpsys display`:
    - `Display Devices: size=1` and `Logical Displays: size=1`: one screen, nothing attached;
    - `DisplayDeviceInfo{"Built-in Screen": … 1080 x 1920, modeId 1, defaultModeId 1, supportedModes [{id=1,
      width=1080, height=1920, fps=60.000004, alternativeRefreshRates=[]}]`: one mode, 60 Hz;
    - `mOverrideDisplayInfo=DisplayInfo{… real 1920 x 1080 … rotation 1`, and `mViewports=[DisplayViewport{…
      orientation=1, logicalFrame=Rect(0, 0 - 1920, 1080)`: held landscape, 1920x1080;
    - `density 360, 318.976 x 320.842 dpi`. At those figures the panel would be 6.9" across, and it is sold as
      5.5", so the reported dpi doesn't give the size;
    - `hdrCapabilities HdrCapabilities{mSupportedHdrTypes=[2, 3, 4], mMaxLuminance=420.0, mMaxAverageLuminance=210.1615,
      mMinLuminance=0.323}`: types 2, 3 and 4 are HDR10, HLG and HDR10+ in Android's `Display.HdrCapabilities`.
  - `adb shell getprop`: `persist.panel.orientation` `90`, `ro.sf.lcd_density` `360`,
    `ro.surface_flinger.has_HDR_display` `true`, `ro.surface_flinger.has_wide_color_display` `true`.
  - `adb shell settings get system peak_refresh_rate`, `min_refresh_rate`, `user_refresh_rate` → `null`, each.
  - Size and panel type aren't on the device: 5.5" AMOLED, "1080p@60fps", from a search result for
    https://www.goretroid.com/products/retroid-pocket-5-handheld (snippet only; the page refused the fetch), and
    5.5" AMOLED 1920x1080 from https://retrododo.com/retroid-pocket-5-mini-specifications-officially-revealed/.
- **Nova:** 1280x960 and 120 from the earlier project's probe (`old: discovered/device_specs.yaml:77`, "refresh: the
  panel's fastest mode (dumpsys display)"). The maker: "4.5 inch, AMOLED, 960p@120Hz"
  (https://www.goretroid.com/products/retroid-pocket-nova-handheld). 60 and 120 both measured by a reviewer
  (https://www.joeysretrohandhelds.com/reviews/retroid-pocket-nova-review/).
- **Thor:** 1920x1080 with a 120 Hz mode, "2 displays; also "Screen-2" 1080x1240", and "both panels list a 120 fps
  mode (dumpsys display, 2026-09-19); the unit ran pinned at 60 by peak/min_refresh_rate"
  (`old: discovered/device_specs.yaml:235-239`). The maker gives the sizes and panel types only: a "Full HD 6" AMOLED"
  and a "3.92" AMOLED" bottom screen (https://www.ayntec.com/products/ayn-thor). Reviews give the top 120 Hz and the
  bottom 60 Hz (https://retrododo.com/ayn-thor-review/, https://droix.net/blogs/ayn-thor-review/). **The probe and
  the reviews disagree about the bottom screen's 120 Hz mode.**
- **Pocket DMG:** logical size 1240x1080 on a panel that is 1080x1240 to `wm size`
  (`old: discovered/device_specs.yaml:299-305`); no refresh rate was probed. The maker: 3.92" OLED, 1240x1080, 419 PPI
  (https://ayaneo.com/article/851). 60 Hz from one retailer (https://droix.net/product/ayaneo-pocket-dmg/).
- **reap's own data holds none of this.** `docs/topics/devices.md` records identity properties and the controllers,
  and says only that the Thor has two screens (line 20); `src/reap/data/models/<profile>.json` holds controller facts
  (`format`, `profile`, `probed`, `labels`, `switch`, `arrangements`); `profiles.yaml` holds each model's match.

**`wm size` is the wrong number.** It gave the RP5's panel as 1080x1920, and the earlier project recorded the DMG "the
other way round from `wm size` alone, corrected the same day when the RP5 showed the same trap"
(`old: discovered/device_specs.yaml:302-304`). The size the screen is held at is `dumpsys display`'s
`mOverrideDisplayInfo` `real W x H`.

**What would be read from the other three, when one is connected:** the same three commands. From
`adb shell dumpsys display`: `Display Devices: size=` (the Thor should say 2), and for each `DisplayDeviceInfo` its
name, `supportedModes` (every `fps`, which settles the Thor's bottom screen), `hdrCapabilities` and `type`; from each
logical display's `mOverrideDisplayInfo`, `real W x H` and `rotation`. From `settings get system peak_refresh_rate`
and `min_refresh_rate`, whether the unit is pinned to one rate.

### Which of these a preset depends on

- **The size as held.** It decides the whole-number scale each system fits at, and what is left over:

  | system (native size) | shape | 1920x1080 (RP5, Thor top) | 1280x960 (Nova) | 1240x1080 (DMG, Thor bottom) |
  |---|---|---|---|---|
  | Game Boy, GBC, Game Gear (160x144) | 10:9 | 7x, 93% of height; fills at 7.50x | 6x, 90%; fills at 6.67x | 7x, 93% of height, 90% of width; fills at 7.50x |
  | Neo Geo Pocket (160x152) | 20:19 | 7x, 98% | 6x, 95% | 7x, 98% |
  | Lynx (160x102) | 80:51 | 10x, 94% | 8x, exact width | 7x, 66%; fills at 7.75x |
  | GBA (240x160) | 3:2 | 6x, 88%; fills at 6.75x | 5x, 83% of height, 93% of width | 5x, 74% of height, 96% of width |
  | Master System, SG-1000 (256x192) | 4:3 | 5x, 88% | 5x, exact | 4x, 71%; fills at 4.84x |
  | SNES, Genesis, Sega CD, 32X, Neo Geo (224 lines) | 4:3 | 4x, 82%; fills at 4.82x | 4x, 93%; fills at 4.29x | 4x, 82% of height, 96% of width |
  | NES, N64, Jaguar, arcade (240 lines) | 4:3 | 4x, 88%; fills at 4.50x | 4x, exact | 3x, 66%; fills at 3.88x |
  | PC Engine (243-line raster) | 4:3 | 4x, 90% | 3x, 75%; fills at 3.95x | 3x, 67%; fills at 3.83x |
  | Commodore 64 (384x288) | 4:3 | 3x, 80% | 3x, 90% | 3x, 80% of height, 92% of width |

  Computed here: the largest whole multiple of the native height whose width, at the shape given, still fits. The
  native sizes are the earlier project's, each cited to the core's source (`old: discovered/cores/<core>.json`,
  `natives`), except the NES's 256x240, which that project didn't record for Mesen. The shapes are my assumption: 4:3
  for a system that ran on a television, square pixels for a handheld. The core reports the real one when it runs.
  - A 4:3 picture on a 16:9 panel uses 75% of the width at most; on the Nova it can fill the panel; on the DMG's panel
    it is bound by the width, 1240x930.
  - The DMG's panel is nearly the Game Boy's shape: 31:27 against 10:9.
- **The refresh modes.** Black-frame insertion and sub-frame shaders need a panel at a multiple of 60 Hz
  (`RA: config.def.h:410-414`, `:422-426`), and RetroArch's Android build doesn't read the panel's rate (section 2).
- **How many screens,** for the Thor: which screen an app draws on, and what goes on the other.
- **The panel type, for one shader parameter only:** the Retro Game Corps recipe turns the beam simulator's "LCD
  Anti-Retention" off (section 4), which the earlier project explains as "an AMOLED panel has no LCD image retention to
  fight" (`old: config/shaders.yaml:17-19`). All five panels are OLED.
- **Not the diagonal, the density or HDR.** No setting found here depends on them. RetroArch has HDR keys (section 2),
  and nothing reap would default.

### Store them, or read them at each run

Both are possible: the facts above come from one `dumpsys display`, which costs nothing at a run.

- **Stored as model facts** (a `screen` block in `src/reap/data/models/<profile>.json`, read by `reap-scan models`),
  they let the built-in model profiles be written against a known screen, and a test can refuse a 120 Hz setting on a
  model whose facts list no 120 Hz mode. A model with no profile gets nothing that depends on its screen, as it gets no
  controller binds today (docs/topics/devices.md, "Other models").
- **Read at each run,** they would let reap work a default out for any device. That needs a rule and each system's
  native size, which is section 8's design D.
- **What a unit can differ in** isn't the panel: it's whether the user pinned the rate (`peak_refresh_rate`), and
  whether something is plugged into the video output. Those are the two things worth reading at a run.

My recommendation is in section 7, decision 1.

## 2. RetroArch's display and shader settings

Every key below is in reap's stored scan (`scan: retroarch.cfg`, 4,718 keys). Three things the scan doesn't hold, which a
mapping would have to supply: the values of `aspect_ratio_index` (it's an `int` with no values); and the Android
defaults of `video_shader_enable`, `video_smooth` and `video_driver`, which are `null` there because the source sets
them under `#if`.

Android's build defines `RARCH_MOBILE` and not `RARCH_CONSOLE` (`RA: pkg/android/phoenix-common/jni/Android.mk:74`),
which decides the defaults marked "Android".

### The keys

| key | default | what it is | source |
|---|---|---|---|
| `aspect_ratio_index` | 22, core provided (Android) | 0 4:3, 1 16:9, 2 16:10, 3 16:15, 4 21:9, 5 1:1, 6 2:1, 7 3:2, 8 3:4, 9 4:1, 10 9:16, 11 5:4, 12 6:5, 13 7:9, 14 8:3, 15 8:7, 16 19:12, 17 19:14, 18 30:17, 19 32:9, 20 config (`video_aspect_ratio`), 21 square pixels, 22 core provided, 23 custom (`custom_viewport_*`), 24 full | `RA: gfx/video_defines.h:38-67`, `gfx/video_driver.c:176-202`, `config.def.h:539-547` |
| `video_scale_integer` | false | scale in whole steps only | `RA: config.def.h:525-530` |
| `video_scale_integer_axis` | 0 | 0 height, 1 height and width, 2 height and half-steps of width, 3 half-steps of both, 4 width, 5 half-steps of width | `RA: gfx/video_defines.h:69-78` |
| `video_scale_integer_scaling` | 0 | 0 round down, 1 round up, 2 smart | `RA: gfx/video_defines.h:80-86` |
| `video_smooth` | false (Android) | bilinear filtering of the picture; off is nearest | `RA: config.def.h:476-481` |
| `video_filter` | none | a CPU filter (`.filt`); refused for a core that renders through the GPU | `RA: gfx/video_driver.c:1535-1539`; bundled, 62 files in `APK: assets/filters/video/` |
| `video_rotation`, `screen_orientation` | 0 | 0 normal, 1 90°, 2 180°, 3 270°: the picture, and the Android screen | `RA: configuration.c:2533-2534`, `gfx/video_defines.h:88-95` |
| `video_allow_rotate` | true | a core may rotate the picture (vertical arcade games) | `RA: config.def.h:1054-1057` |
| `video_driver` | `gl` (Android) | `gl` or `vulkan`; both are built in | `RA: configuration.c:439-440`, `Android.mk:9`, `:82`, `:152-157` |
| `video_refresh_rate` | 60 | the rate RetroArch takes the screen to have | `RA: config.def.h:1045-1051`, `configuration.c:2347` |
| `video_vsync`, `video_swap_interval`, `video_adaptive_vsync` | true, 1, false | sync to the screen; show each frame for N refreshes (0 to 4) | `RA: config.def.h:371`, `:388`, `:435-438`, `configuration.c:4136-4137` |
| `video_black_frame_insertion`, `video_bfi_dark_frames` | 0, 1 | black frames between frames, for a screen at a multiple of 60 Hz | `RA: config.def.h:422-433` |
| `video_shader_subframes`, `video_scan_subframes` | 1, false | run the shader several times a frame, for a screen at a multiple of 60 Hz; not with a swap interval above 1 or with black-frame insertion | `RA: config.def.h:410-420` |
| `vrr_runloop_enable` | false | sync to the game's exact rate, for a variable-refresh screen | `RA: configuration.c:1778` |
| `video_autoswitch_refresh_rate` | 0, exclusive fullscreen | switch the screen's rate to the game's; 3 is off | `RA: config.def.h:255-258`, `gfx/video_defines.h:105-112` |
| `video_frame_delay`, `video_frame_delay_auto` | 0, false | milliseconds to wait after vsync before running the core (0 to 99) | `RA: config.def.h:403-408` |
| `video_hard_sync`, `video_hard_sync_frames`, `video_max_swapchain_images`, `video_max_frame_latency` | false, 0, 3, 1 | the other latency keys | `scan:` each key's `default` |
| `run_ahead_enabled`, `run_ahead_frames`, `preemptive_frames_enable` | false, 1, false | run-ahead; the build has it (`HAVE_RUNAHEAD`) | `RA: configuration.c:1780-1783`, `Android.mk:138` |
| `video_hdr_enable`, `video_hdr_max_nits`, `video_hdr_paper_white_nits`, `video_hdr_display_contrast`, `video_hdr_expand_gamut` | false, 1000, 200, 5, true | HDR output; present | `RA: config.def.h:504-517` |
| `video_crop_overscan`, `video_overscan_correction_top`, `_bottom` | true, 0, 0 | crop the edges a television hid | `RA: config.def.h:986`, `:472-473` |
| `video_threaded`, `video_ctx_scaling`, `video_force_aspect`, `video_notch_write_over_enable` | false, false, true, false | | `RA: config.def.h:442-447`, `:484-491` |
| `video_shader_enable` | **false (Android)** | the switch for every shader | `RA: config.def.h:497-502` |
| `auto_shaders_enable` | true | load the preset saved for the game, folder or core | `RA: config.def.h:915` |
| `video_shader_dir` | the app's private `shaders` folder (Android) | where the shader files are | `RA: frontend/drivers/platform_unix.c:1636-1637`, `configuration.c:1649` |
| `video_shader_preset_save_reference_enable` | true | a preset RetroArch saves is one line naming another | `RA: config.def.h:519-521` |
| `video_shader_delay`, `video_shader_watch_files`, `video_shader_remember_last_dir` | 0, false, false | | `scan:` each key's `default` |

**The refresh rate on Android.** Neither of the Android build's two graphics contexts can report the screen's rate:
both leave `get_refresh_rate` empty (`RA: gfx/drivers_context/android_ctx.c:285`, `android_vk_ctx.c:260`). So
`video_refresh_rate` stays at 60 unless the file says otherwise. RetroArch's activity asks Android for a rate only
when it's started with a `REFRESH` extra (`RA: pkg/android/phoenix/src/com/retroarch/browser/retroactivity/RetroActivityFuture.java:103-108`).
What a 120 Hz panel then does with RetroArch at its defaults wasn't seen; it's a device check (section 9).

### Shaders

- **Two formats, one per driver.** The OpenGL ES context takes GLSL shaders and the Vulkan context takes Slang
  (`RA: gfx/drivers_context/android_ctx.c:269`, `android_vk_ctx.c:244`). A preset is a `.glslp` or a `.slangp`. The
  build's default driver is `gl`, so out of the box RetroArch on Android loads `.glslp` only.
- **The files are bundled.** The APK holds both packs under `assets/shaders/`: 3,939 files of `shaders_slang` with
  1,822 `.slangp` presets (58 MB unpacked), and 1,469 files of `shaders_glsl` with 609 `.glslp` (35 MB)
  (`APK:` its file list). On its first start RetroArch unpacks the APK's assets into its private data folder
  (`RA: pkg/android/phoenix-common/src/com/retroarch/browser/preferences/util/UserPreferences.java:124-150`,
  `menu/menu_driver.c:3799-3820`), which is where `video_shader_dir` points by default.
- **How sure that is** (asked by the user, 2026-12-22: "are you sure the shaders are in the apk and dont' need to be
  downloaded like the cores?"):
  - *That they're in the APK: certain for the file listed.* It is 183,956,821 bytes, sha256 `7bd5d208…20ad213`, and
    `https://buildbot.libretro.com/stable/1.22.2/android/RetroArch_aarch64.apk` is 183,956,821 bytes, last modified
    2025-11-20 (a `HEAD` request, 2026-12-22); its versionCode, 1763607214, is that day as a Unix time. Sizes match; the
    hashes weren't compared. The same APK holds no core at all (no `*_libretro_android.so`; its `lib/` has only
    `libretroarch-activity.so`), which is why cores are downloaded and shaders needn't be.
  - *That RetroArch unpacks them on the device: its source, and a real Nova's config.* The earlier project's backups of
    that Nova's `retroarch.cfg` hold `bundle_assets_src_path = "…/base.apk"`, `bundle_assets_dst_path =
    "/data/user/0/com.retroarch.aarch64"`, `bundle_assets_dst_path_subdir = "assets"` and
    `bundle_assets_extract_version_current = "1763607214"` in the first (`old: var/backups/nova/20260914-183155/`), and
    `bundle_assets_extract_last_version = "1763607214"` once RetroArch had run (`…/20260920-181806/`): the extraction
    recorded as done. Entries under `assets/` are written to the destination with that prefix dropped
    (`RA: tasks/task_decompress.c:37-54`), so the packs land in `/data/user/0/com.retroarch.aarch64/shaders/`.
  - *That a preset can use them there: not seen by anyone.* adb can't list that folder. The earlier project never tried
    it: it set `video_shader_dir` to a folder on the SD card before RetroArch had saved its first config (every backup
    from `20260914-214103` on has that value), and that folder was empty, which is why it then had to download the
    pack and why "without it" nothing loaded (`old: src/handheld/provisioning/shaders.py:98-100`).
  - reap needn't read `video_shader_dir` to find the folder: `bundle_assets_dst_path` in `retroarch.cfg` names it, and
    so does `dataDir` in `dumpsys package`.
- **The updater fetches the same packs.** Online Updater > Update Slang Shaders downloads `shaders_slang.zip`
  (`shaders_glsl.zip` for GLSL) from `<core_updater_buildbot_assets_url>frontend/`, by default
  `http://buildbot.libretro.com/assets/`, and unpacks it into `<video_shader_dir>/shaders_slang`
  (`RA: menu/cbs/menu_cbs_ok.c:5429-5431`, `:5482-5488`, `:5278-5302`, `config.def.h:1878`, `configuration.c:1639`).
  https://buildbot.libretro.com/assets/frontend/ lists `shaders_slang.zip`, 54 MB, and `shaders_glsl.zip`, 27 MB, both
  rebuilt on 2026-12-22, so the pack there moves daily and the APK's is the one from its release.
- **Where a preset is saved, and how one is picked.** RetroArch looks for, in this order, and loads the first that
  exists (`RA: gfx/video_shader_parse.c:2820-2925`):
  1. the game's, `<config>/<library_name>/<game>.slangp`;
  2. the content folder's, `<config>/<library_name>/<content folder>.slangp`;
  3. the core's, `<config>/<library_name>/<library_name>.slangp`;
  4. the global one, `<config>/global.slangp`.

  `<config>` is the menu's config folder (`rgui_config_directory`, reap's `config` place), then the folder
  `retroarch.cfg` is in, then `<video_shader_dir>/presets`. In each, only the extensions the running driver takes are
  tried (`:2773-2817`). One file is loaded: a preset isn't layered over another, unlike an override.
- **Nothing loads while `video_shader_enable` is false,** and it is false by default on Android
  (`RA: gfx/video_shader_parse.c:3083-3090`). The earlier project found this on a Nova: presets written and no shader
  shown, with "[Vulkan] Loading stock shader" in the log (`old: config/base.yaml:86-93`).
- **A preset can be one line.** `#reference "<path>"` names another preset, and lines after it override its
  parameters; that's the form RetroArch itself saves (`RA: gfx/video_shader_parse.c:1436-1446`). A path that isn't
  absolute is taken from the preset's own folder (`:109-119`). A preset RetroArch saved on a Nova, with a second preset
  appended, is the full list of passes with relative paths instead, `shader0 =
  "../../shaders/shaders_slang/subframe-bfi/shaders/crt-beam-simulator.slang"`, then each parameter as a line
  (`old: tests/fixtures/shaders/nova-snes-2026-09-20.slangp`).
- **What reap would have to put on the device for a preset to work:**
  1. `video_shader_enable = "true"` in `retroarch.cfg`;
  2. a `video_driver` that takes the preset's format;
  3. the preset file, in the config folder, which reap already writes into;
  4. nothing else, if the preset can name the bundled pack where RetroArch unpacked it. reap can't list that folder
     (it's private), but it has the APK on the computer (`var/cache/apks/`, docs/topics/install.md), which lists every
     preset and holds every shader's parameters. Whether `retroarch.cfg` gives `video_shader_dir` as a path reap can
     write into a preset is a device check (section 9).

### How it fits the override files reap writes

- **Every key in the table can go into a core's or a system's override file.** RetroArch's overrides take all of
  `retroarch.cfg`'s keys (`scan: places.core_override`, `takes: all`), and reap writes a core's and a content folder's
  (docs/topics/writing.md, "RetroArch's per-core and per-system files"). So `systems.nintendo_game_boy.settings` with a
  display setting in it would land in `Gambatte/gb.cfg` with no new mechanism.
- **A shader preset is not a key.** It is a file of its own kind beside the override, with the same three names. The
  stored scan has no place for it: its scoped places are the overrides, the remaps and the core options
  (`scan: places`). A preset would need a place for each scope plus the global one, a format of its own, and the rule
  "the first that exists", which the scan already has a word for (`layering: first`).
- **`video_shader_enable` and `video_driver` are keys,** so they can differ by core through the same override files.

## 3. Core options

The detail for each core, with line numbers, is in `tasks/2026-12-22-core-options-read.md`.

### Where each core declares them

| core | file | form | options | more at run time | key spelling |
|---|---|---|---|---|---|
| a5200 | `libretro/libretro_core_options.h` | v2 | 13 | no | literal |
| bluemsx | `libretro_core_options.h` | v2, and a separate v1 array | 13 | no | literal; two keys lack the `bluemsx_` prefix |
| fbneo | `src/burner/libretro/retro_common.cpp` | v2 structs put together at run time | 37 (14 always) | DIP switches, cheats, patches, per game | literal, `fbneo-…` |
| gambatte | `libgambatte/libretro/libretro_core_options.h` | v2 | 32 | no | literal |
| genesis_plus_gx | `libretro/libretro_core_options.h` | v2 | 62 | no | literal |
| handy | `libretro/libretro_core_options.h` | v2 | 6, or 7 | no | literal |
| mame2003_plus | `src/mame2003/core_options.c` | v2 structs put together at run time | 51 (21 always) | which of 30 a game gets; the ROM set's name inside eight keys | a macro, `mame2003-plus_…` |
| mednafen_ngp | `libretro_core_options.h` | v2, and a separate v1 array | 1 | no | literal |
| mednafen_pce_fast | `libretro_core_options.h` | v2 | 32 | no | literal |
| mednafen_supergrafx | `libretro_core_options.h` | v2 | 27 | no | literal, `sgx_…` |
| mednafen_vb | `libretro_core_options.h` | v1 | 10 | no | literal |
| mesen | `Libretro/libretro_core_options.h` | v2 | 24 | no | literal |
| mesen-s | `Libretro/libretro.cpp` | `retro_variable` | 14 | no | C++ constants |
| mgba | `src/platform/libretro/libretro_core_options.h` | v2 | 17 | one option's values | literal |
| mupen64plus_next | `libretro/libretro_core_options.h` | v2 | 83 | no | a macro, `mupen64plus-…` |
| neocd | `src/libretro_variables.cpp` | built by function calls | 8 | the BIOS option and its values | C++ constants |
| picodrive | `platform/libretro/libretro_core_options.h` | v2 | 20 | no | literal |
| pokemini | `libretro/libretro_core_options.h` | v1 | 13 | no | literal |
| prosystem | `core/libretro_core_options.h` | v2, and a separate v1 array | 4 | no | literal |
| snes9x | `libretro/libretro_core_options.h` | v2 | 43 | no | literal |
| stella | `src/os/libretro/libretro.cxx` | v2, and a separate `retro_variable` array | 26 | no | literal |
| vice_x64sc | `libretro/libretro-core.c` | v2 | 113 | the values of 40 options | literal |
| virtualjaguar | `libretro_core_options.h` | v2 | 118 | one option's values | literal |
| yabasanshiro | `yabause/src/libretro/libretro.c` | `retro_variable` | 11 | no | literal |

- **The tally:** 20 of the 24 send the v2 form (12 from the standard header alone, 3 with a hand-written v1 array
  beside it, 2 from their main source file, 3 put together at run time), 2 send v1 only, and 2 send `retro_variable`
  only. 778 options in all, counting handy as 6.
- **Each count is of the Android arm64 build as the build files describe it,** which is a judgement for 12 of the
  cores: an `#if` decides rows, values or defaults there. No built core was inspected. handy's count depends on one
  such flag (`cores: handy/libretro/libretro_core_options.h:92`).
- **Three cores' sets can't be fully read from source:** fbneo's and mame2003_plus's depend on the game, and neocd's
  BIOS option on the files on the device.

### Which matter for looks and performance

By group, with each option's default. All from `cores:`, where each has its line and values.

| group | options (default) |
|---|---|
| internal resolution | `mupen64plus-43screensize` (640x480, 13 sizes to 3840x2880), `mupen64plus-169screensize` (960x540), `mupen64plus-EnableNativeResFactor` (0), `mupen64plus-parallel-rdp-upscaling` (1x), `yabasanshiro_resolution_mode` (original), `yabasanshiro_rbg_resolution_mode` (original), `virtualjaguar_internal_resolution` (1x), `fbneo-resolution` (640x480, for its vector and 3D games), `mame2003-plus_vector_resolution` (1024x768), `pokemini_video_scale` (4x), `snes9x_mode7_hires` (disabled) |
| renderer | `mupen64plus-rdp-plugin` (gliden64; angrylion, parallel), `mupen64plus-rsp-plugin` (hle), `mupen64plus-cpucore` (dynamic_recompiler), `mupen64plus-ThreadedRenderer` (False), `picodrive_renderer` (accurate), `yabasanshiro_sh2coretype` (dynarec), `yabasanshiro_polygon_mode` (perspective_correction), `virtualjaguar_usefastblitter` (disabled), `vb_cpu_emulation` (fast) |
| aspect, overscan, cropping | `genesis_plus_gx_aspect_ratio` (auto), `genesis_plus_gx_overscan` (disabled), `snes9x_aspect` (4:3), `snes9x_overscan` (enabled), `mesen_aspect_ratio` (Auto), `mesen_overscan_left`, `_right`, `_up`, `_down` (None), `mesen-s_aspect_ratio` (Auto), `mupen64plus-aspect` (4:3), `sgx_aspect_ratio` (auto), `pce_fast_hoverscan` (352), `pce_fast_initial_scanline` (3), `pce_fast_last_scanline` (242), `neocd_aspect_ratio` (1:1 PAR), `picodrive_aspect` (PAR), `stella_ntsc_aspect` (par), `stella_crop_hoverscan` (disabled), `vice_aspect_ratio` (auto), `vice_crop` (disabled), `bluemsx_overscan` (disabled), `virtualjaguar_widescreen` (disabled) |
| colour, palette, LCD | `gambatte_gb_colorization` (disabled), `gambatte_gb_internal_palette` (GB - DMG), `gambatte_gbc_color_correction` (GBC only), `gambatte_gbc_color_correction_mode` (accurate), `gambatte_dark_filter_level` (0), `gambatte_mix_frames` (disabled), `mgba_gb_colors` (Grayscale), `mgba_color_correction` (OFF), `mgba_interframe_blending` (OFF), `mgba_sgb_borders` (ON), `handy_lcd_ghosting` (disabled), `genesis_plus_gx_lcd_filter` (disabled), `picodrive_ggghost` (off), `pokemini_lcdfilter` (dotmatrix), `pokemini_lcdmode` (analog), `pokemini_palette` (Default), `vb_color_mode` (black & red), `vb_3dmode` (anaglyph), `mesen_palette` (Default), `pce_fast_palette` (RGB), `sgx_palette` (RGB), `stella_palette` (standard), `stella_phosphor` (auto), `a5200_mix_frames` (disabled), `a5200_artifacting_mode` (none) |
| a filter the core applies itself | `genesis_plus_gx_blargg_ntsc_filter` (disabled), `snes9x_blargg` (disabled), `mesen_ntsc_filter` (Disabled), `mesen-s_ntsc_filter` (Disabled), `stella_filter` (disabled), `vice_vicii_filter` (disabled), `mupen64plus-txFilterMode` (None), `mupen64plus-txEnhancementMode` (None), `mupen64plus-MultiSampling` (0), `mupen64plus-FXAA` (0), `mupen64plus-BilinearMode` (standard) |
| region and rate | `genesis_plus_gx_region_detect` (auto), `genesis_plus_gx_vdp_mode` (auto), `snes9x_region` (auto), `mesen_region` (Auto), `mesen-s_region` (Auto), `picodrive_region` (Auto), `neocd_region` (Japan), `bluemsx_vdp_synctype` (Auto), `vice_c64_model` (C64 PAL auto), `stella_console` (auto), `virtualjaguar_pal` (disabled), `handy_refresh_rate` (60; 50 to 120), `fbneo-force-60hz` (disabled), `pokemini_60hz_mode` (enabled), `mupen64plus-virefresh` (Auto) |
| frame skip | `genesis_plus_gx_frameskip`, `handy_frameskip`, `mgba_frameskip`, `pce_fast_frameskip`, `picodrive_frameskip`, `virtualjaguar_frameskip`, `fbneo-frameskip-type`, `mame2003-plus_frameskip` (all disabled), `yabasanshiro_frameskip` (enabled), `mupen64plus-FrameDuping` (False) |
| overclock and speed hacks | `genesis_plus_gx_overclock` (100), `handy_overclock` (1), `mesen_overclock` (None), `mesen-s_overclock` (None), `mesen-s_superfx_overclock` (100%), `snes9x_overclock_superfx` (100%), `snes9x_overclock_cycles` (disabled), `pce_fast_ocmultiplier` (1), `sgx_ocmultiplier` (1), `neocd_cpu_overclock` (100%), `neocd_cdspeedhack` (Off), `picodrive_overclk68k` (disabled), `fbneo-cpu-speed-adjust` (100%), `mgba_idle_optimization` (Remove Known), `mupen64plus-CountPerOp` (0), `virtualjaguar_risc_idle_skip` (enabled), `vice_warp_boost` (disabled) |
| sprite limit | `genesis_plus_gx_no_sprite_limit`, `mesen_nospritelimit`, `pce_fast_nospritelimit`, `sgx_nospritelimit`, `picodrive_sprlim`, `snes9x_reduce_sprite_flicker` (all disabled), `bluemsx_nospritelimits` (OFF) |
| rotation | `handy_rot` (Auto), `mesen_screenrotation` (None), `fbneo-vertical-mode` (disabled), `mame2003-plus_tate_mode` (disabled) |

mednafen_ngp's one option and prosystem's four hold nothing in these groups but `prosystem_color_depth` (16bit).

### Where RetroArch stores them, and how the files stack

- **The files** (`RA: runloop.c:1083-1132`, `:1147-1236`; `scan: places`), each in the config folder, named as the
  overrides are:
  - the game's, `<library_name>/<game>.opt` (`game_options`);
  - the content folder's, `<library_name>/<content folder>.opt` (`content_folder_options`);
  - the core's, `<library_name>/<library_name>.opt` (`core_options`);
  - one file for every core, `retroarch-core-options.cfg` beside `retroarch.cfg` (`global_options`), or the file
    `core_options_path` names.
- **They don't stack.** RetroArch reads one file: the game's if it exists, else the folder's, else the core's, or the
  one file for every core. An option the file doesn't hold takes the core's default, not the value in a file further
  down (`RA: core_option_manager.c:1031-1054`). The stored scan says so already: `layering: first`.
- **`game_specific_options`** (default true) turns the game's and the folder's files on (`RA: runloop.c:1157-1187`).
- **`global_core_options`** (default false): when true, a core's options go to the one file for every core instead
  of its own (`RA: runloop.c:1196-1233`). The game's and the folder's files still win.
- **A core's first file starts as a copy:** with per-core files on and none there yet, RetroArch reads the one file
  for every core as the source and saves the core's own (`RA: runloop.c:1213-1230`).
- **RetroArch rewrites the file it read when the core closes,** with every option the core declared
  (`RA: runloop.c:1033-1081`, `core_option_manager.c:1890-1903`). So a file reap creates with three options holds all
  of them after the first game, and keys that aren't the core's stay in it.
- **A value that isn't one of the option's** leaves the default in place, silently
  (`RA: core_option_manager.c:1036-1050`).

### What a deterministic reader would have to parse

From the prototype's failures (`cores:` "What one deterministic reader would have to support", 16 items). The
ones that shape the work:

1. C text: comments, adjacent strings joined, escapes. reap's core reader doesn't strip `/* */` yet
   (`tasks/backlog.md`, the 2026-11-09 line).
2. Three record layouts: v2, v1, and `retro_variable`'s `"Description; first|second"`, whose first value is the
   default.
3. Choosing the array by its struct type, not its name: `option_defs_us` is the v1 array in three cores, and where two
   arrays exist they can disagree (bluemsx's v1 has an option its v2 lacks).
4. `#if` around rows, single values, defaults and keys, in 12 cores, which needs each core's Android arm64 defines.
   They come from `jni/Android.mk`, included makefiles, a `CMakeLists.txt` and CI variables. The prototype had them
   typed in by hand; a `Spec` per core would hold them, as it holds VICE's `CORE_NAME` today
   (docs/topics/scanning.md, "Cores").
5. Macros and constants from other files: key prefixes (mame2003_plus, mupen64plus_next), whole lists of values
   (fbneo, vice_x64sc), C++ string constants (mesen-s, neocd).
6. A reader of their own for three cores: fbneo and mame2003_plus keep one struct per option and order them in code;
   neocd builds its options by function calls.
7. Bad declarations kept as found: a default that is NULL (14 of mupen64plus_next's) or isn't among the values
   (`genesis_plus_gx_overclock`, `picodrive_fmchip`, `bluemsx_additional_cart`). RetroArch then starts at the first
   value (`RA: core_option_manager.c:991-1027`).
8. Failing on anything unresolved. The prototype's one silent error read a values macro as an empty list.

What it can't read at all: the per-game options of fbneo and mame2003_plus, and any value that depends on the device.

### What the backlog already decided

- **The plan is its own:** "the options reader over the 24 cores' `libretro_core_options.h` (v2, v1 and
  `retro_variable` forms), filling `options` in `data/cores/`" (`tasks/backlog.md`, the 2026-11-08 line;
  `plans/2026-11-08-impl-09-design.md`, decisions 1 and 3). This research adds that the header isn't where 7 of the 24
  declare them.
- **`options` is reserved:** `null` in each core's stored facts, "so the options plan bumps `format` and fills it,
  without reshaping" (`plans/2026-11-08-impl-09-design.md:154`).
- **Validation waits on it:** `_check_options` refuses every `cores.<core>.options` until then, and the plan replaces
  the refusal with a check against the stored options (`tasks/backlog.md`, the 2026-10-17 line).
- **`global_core_options`:** when it's on, a core's options go to RetroArch's `global_options` place, not
  `core_options` (`tasks/2026-10-13-app-configuration.md:687`). The scan has both, each with its condition.
- **Nothing re-checks a core's stored commit:** `reap-scan cores` has no `--reviewed`, since a branch's head isn't a
  release (`tasks/backlog.md`, the 2026-10-14 line).
- **Not decided anywhere:** that a folder's file replaces the core's, where a folder's override is laid over it.
  `systems.<system>` has no `options` today (docs/topics/settings.md, "The shape").

## 4. The old repository

Facts only. Its designs are in section 8.

### `config/shaders.yaml`

25 lines: parameter values for three presets, keyed by the preset's path in the Slang pack. It doesn't say which
system or screen a preset is for; `config/display.yaml` does.

| preset | parameters | where it says they came from |
|---|---|---|
| `crt/crt-gdv-mini-ultra-trinitron` | `warpY: 0.0`, `sat: 1.10` | "The Retro Game Corps Retroid guide's CRT recipe: "CurvatureY" 0.00, "Saturation Adjustment" 1.10", with the ids read from the shader's source (`old: config/shaders.yaml:11-15`) |
| `subframe-bfi/crt-beam-simulator` | `LCD_ANTI_RETENTION_TOGGLE: 0.0`, `SCAN_DIRECTION: 0.0` | "The guide's Nova recipe" (`:17-22`) |
| `subframe-bfi/bfi-simple` | none | "nothing to override" (`:24-25`) |

Every id was read from `libretro/slang-shaders` at commit `afb1416b6b85` (`:6-7`).

### Which systems and screens, from `config/display.yaml`

- **A 60 Hz panel, or one nobody probed** (`old: config/display.yaml:35-54`):
  - `crt/crt-gdv-mini-ultra-trinitron` on ten systems: NES, SNES, Genesis, Sega CD, 32X, TurboGrafx-16,
    TurboGrafx-CD, Neo Geo CD and the two arcade systems;
  - `handheld/lcd-grid-v2` on five: Game Boy, Game Boy Color, Game Boy Advance, Game Gear, Neo Geo Pocket Color;
  - none on the 3D and disc systems.
- **A 120 Hz panel** (`:69-90`): the same ten systems get `subframe-bfi/crt-beam-simulator` with the CRT preset
  appended, or `subframe-bfi/bfi-simple` on a chipset with a light budget; RetroArch's `video_shader_subframes` is 2;
  and Android's `peak_refresh_rate` and `min_refresh_rate` are both set to 120. The handhelds keep the 60 Hz grid.
- **By resolution** (`:12-24`): the same two numbers for all three panel sizes, `render_scale: 1.5` and
  `integer_scale_slack: 0.10`.

### The Retro Game Corps material

- **The written guide:** "Retroid Pocket Starter Guide", section "RP Nova screen considerations",
  https://retrogamecorps.com/2022/01/16/retroid-pocket-2-starter-guide/#Nova, last updated 25SEP2026. It holds both
  recipes, as two variants of one section, with and without the beam simulator: the screen at 120 Hz, Settings > Video
  > Synchronization > Shader Sub Frames 2, `crt-beam-simulator` with "LCD Anti-Retention" 0.00 and "Scan Direction"
  0.00, then a CRT shader appended; and for the CRT shader, "CurvatureY" 0.00 and "Saturation Adjustment" 1.10.
  - It names `crt-gdv-mini-ultra` as its example and tells the reader to pick their own CRT shader.
  - So the old repository's "general recipe" for 60 Hz panels is the Nova section's variant without the beam
    simulator, applied by that project to every 60 Hz model. The guide doesn't present it as one for all Retroids.
  - The guide says the beam simulator darkens the screen, can flicker, and works with 60 Hz games only.
- **The video:** "My Favorite Retroid Pocket Nova Shaders", Retro Game Corps, published 2026-09-06,
  https://www.youtube.com/watch?v=U2Lu8rsTDSw. The old repository's `config/looks.yaml` (104 lines) and
  `docs/nova-shaders.md` (200 lines) record it: CRT GDV Mini Ultra for the 2D systems, `misc/color-mangler` then
  `crt/crt-royale` for the 3D ones, and a stack each for the Game Boy Advance, Game Boy Color and Game Boy
  (`old: config/looks.yaml:49-100`). It differs from the written guide on one value: saturation 0.90 to 0.95 against
  1.10 (`old: docs/nova-shaders.md:39-42`).
- **A name the guide gets wrong for a file:** there is no `crt-gdv-mini-ultra` preset. The pack has
  `crt/crt-gdv-mini-ultra-trinitron.slangp`, which loads `crt/shaders/crt-gdv-mini-ultra.slang`
  (https://github.com/libretro/slang-shaders/blob/master/crt/crt-gdv-mini-ultra-trinitron.slangp). The old repository
  found the same, and that four of sixteen names heard in the video were wrong (`old: config/looks.yaml:17-21`).
- **Nothing of Retro Game Corps' is a file here.** Each of its recipes is a preset already in libretro's pack plus
  numbers. Its one download, the "RGC Overlay Pack" (https://github.com/retrogamecorps/RGC-Overlay-Pack), is overlays
  and three GLSL presets by other people, has no licence file, and has none of the presets above. The site states no
  terms for reusing a guide's settings (footer, About page and sitemap read; none found, which isn't permission).
- **The shader files: fetched or bundled, not reap's to carry.**
  - `libretro/slang-shaders` and `libretro/glsl-shaders` have no licence file at their root; each shader carries its
    own. `crt-gdv-mini-ultra.slang` is GPL, `crt-beam-simulator.slang` is MIT (their file headers).
  - RetroArch's APK already holds both packs, and its updater fetches them (section 2). Every preset the old
    repository's config files use or mention is in the APK's Slang pack, twelve checked: `crt/crt-gdv-mini-ultra-trinitron`, `handheld/lcd-grid-v2`,
    `handheld/lcd3x`, `handheld/simpletex_lcd`, `handheld/color-mod/gba-color`, `subframe-bfi/crt-beam-simulator`,
    `subframe-bfi/bfi-simple`, `pixel-art-scaling/pixel_aa`, `pixel-art-scaling/sharp-shimmerless`,
    `misc/color-mangler`, `crt/crt-royale`, `crt/zfast-crt-geo-svideo` (`APK:` its file list).
  - The GLSL pack has no `crt-gdv-mini-ultra-trinitron`, only `crt/crt-gdv-mini.glslp` (`APK:`; and
    `old: src/handheld/provisioning/shaders.py:27-31`). So that recipe needs the Vulkan driver.

### What else there bears on this

- **Resolution ceilings by chipset** (`old: config/performance.yaml:18-60`), as a multiple of each emulator's native
  size:

  | family | default | ARMSX2 | Eden | Cemu | Vita3K | Dolphin | shader budget |
  |---|---|---|---|---|---|---|---|
  | unknown silicon | 2 | | | | | | light |
  | `snapdragon_865` | 2 | 1 | 1 | 1 | 1 | 1 | light |
  | `snapdragon_8_gen_2` | 4 | 2 | 1 | 1 | 2 | | heavy |

  It calls them "a declared label, not a measurement" (`:14-15`). It also turns Dolphin's `Hacks.VISkip` on, and off
  again for the 8 Gen 2 (`old: config/base.yaml:130`, `config/performance.yaml:34-36`).
- **Each system's native size,** cited to its core's source, in `discovered/cores/<core>.json` (`natives`): section
  1's table uses them.
- **Each core's options at 2026-09-17,** in the same files: the cross-check in
  `tasks/2026-12-22-core-options-read.md`. It held none for fbneo, mame2003_plus, neocd, stella or vice_x64sc.
- **How each emulator spells its internal resolution** (`old: src/handheld/provisioning/apps/base.py:72-86`): a whole
  multiple (PPSSPP, Dolphin, Azahar, DuckStation), a fraction (Vita3K, ARMSX2), a height in pixels (Flycast's
  `rend.Resolution`, default 480), a step in a list (Eden), a percentage (RPCS3's).
- **Found on a device:**
  - shaders don't load until `video_shader_enable` is true (section 2);
  - a profile on the `gl` driver would find nothing to load for 11 of its 16 systems, because the CRT preset is
    Slang-only (`old: src/handheld/provisioning/shaders.py:27-31`);
  - what RetroArch saves for an appended preset (the fixture in section 2);
  - RetroArch reads a boolean only as `true`, `false`, `1` or `0`, in lower case, and silently keeps the default
    otherwise (`old: src/handheld/provisioning/apps/retroarch.py:560-562`, citing `configuration.c:1976-1998`).
- **How it put the pack on the device:** it downloaded `shaders_slang.zip` from
  `https://buildbot.libretro.com/assets/frontend/`, pushed the 54 MB zip and unzipped it under a `shaders` folder in
  shared storage, with `video_shader_dir` pointed there (`old: src/handheld/provisioning/shaders.py:93-192`,
  `apps/retroarch.py:333`). It read parameter ids at a pinned commit of the pack and installed whatever the buildbot
  served that day.
- **Three things it noted and didn't build:** aspect ratio as one setting across apps ("three incompatible value
  spaces", `old: apps/retroarch.py:570-575`); a check of a preset's name against the pack for the driver in use
  (`shaders.py:22-35`); and that a core's own renderer option must agree with RetroArch's driver (`apps/retroarch.py:585-592`).

## 5. The standalone apps

From each stored scan and mapping. "Reap could write it" means the key is in a file with a format handler that is
built, in a place adb reaches.

| app | resolution scale | aspect | filtering | graphics backend | could reap write them |
|---|---|---|---|---|---|
| PPSSPP 2.0.2 | `Graphics/InternalResolution` (int) | `DisplayLayout.Landscape/DisplayAspectRatio` (float, 1.0), `/DisplayStretch` (bool), `/DisplayIntegerScale` (bool) | `/BufferFiltering` (int, 1), `Graphics/TextureFiltering`, `/AnisotropyLevel`, `/TexScalingLevel`; shaders in `PostShaderList/PostShader{n}` | `Graphics/GraphicsBackend`: 0 OpenGL, 3 Vulkan | yes: `ppsspp.ini`, an INI under its memstick, once you've picked that folder. Each key is also per game. The scan holds no values for the `int` keys (the backlog's 2026-12-22 PPSSPP line) |
| Dolphin 2609b | `GFX.ini` `Settings/InternalResolution` (int, 1) | `Settings/AspectRatio`: 0 Auto, 1 ForceWide, 2 ForceStandard, 3 Stretch, 4 Custom, 5 CustomStretch, 6 Raw; `Settings/wideScreenHack` | `Enhancements/ForceTextureFiltering`, `/MaxAnisotropy`, `/OutputResampling`; `Settings/MSAA` | `Dolphin.ini` `Core/GFXBackend` (string, no values in the scan) | yes: `Config/GFX.ini` and `Config/Dolphin.ini`, INI files in its data folder, which reap already writes `GCPadNew.ini` into |
| Flycast 2.7 | `emu.cfg` `config/rend.Resolution` (int, 480: a height in pixels) | `config/rend.WideScreen`, `/rend.SuperWideScreen`, `/rend.ScreenStretching` (100), `/rend.IntegerScale`, `/rend.Rotate90` | `/rend.LinearInterpolation`, `/rend.TextureFiltering`, `/rend.AnisotropicFiltering`, `/rend.TextureUpscale2` | `config/pvr.rend`: 0 OpenGL, 3 OpenGL_OIT, 4 Vulkan, 5 Vulkan_OIT | yes: `emu.cfg`, an INI in its `Android/data` folder, which Flycast keeps other lines of (`keeps_foreign`). reap writes no key in it yet |
| ARMSX2 3.0.5 | not in the scan | not in the scan | not in the scan | not in the scan | no. Its settings are one JSON string in private preferences, pushed into `PCSX2-Android.ini` at every game start, so a value written to the INI is undone (`tasks/2026-12-22-armsx2-research.md:23-34`). By hand |
| hakuX 1.3.0 | `render_scale` (int, 1) | `aspect_ratio` (auto), `video_screen_format` (normal) | `upscale_filter` (bilinear), `fxaa` | none | no: private preferences. By hand |
| DuckStation | no stored scan | | | | no: no public source, every setting by hand (`duckstation.yaml`) |
| WatermelonDS 0.8.1 | `video_internal_resolution`: 1 to 8, 12 and 16, from "1x native (256x192)" | `external_display_keep_ratio`, `dual_screen_integer_scale`, `dual_screen_preset`, `screen_gap` | `video_filtering`: none, linear, xbr2, hq2x, hq4x, quilez, lcd, scanlines, retroarch (a `.slangp`) | `video_renderer`: software, opengl, vulkan, compute | no: private preferences. By hand |

WatermelonDS can load a RetroArch Slang preset itself (`scan: video_filtering`, `video_retroarch_shader_preset`,
`video_retroarch_shader_root`, a folder you pick).

## 6. Proposal

Short, for reaction. Written before the user answered: where section 10 differs, section 10 stands.

### What a preset is

Two things carry the word, and reap needs no new mechanism for either:

- **A default that follows the screen or the chipset** is a value in a built-in profile. The waterfall already has
  the tiers (built-in defaults, chipset profiles, model profiles), `reap config show` already names the tier behind a
  value, and a user's own profile already beats it.
- **A shader preset** is a name: a preset in RetroArch's own pack, the parameter values to set on it, and optionally
  another preset appended. reap would hold those names in a table, as it holds chipset families, and you could add
  your own.

Which tier carries what:

| tier | carries | why there |
|---|---|---|
| built-in defaults | aspect, filtering, each system's shader name, whether shaders are on | the same on every device |
| chipset profile | the graphics backend, each 3D app's resolution scale, a lighter shader where a heavy one costs too much | they follow the GPU |
| model profile | whole-number scaling for the systems it suits, the 120 Hz settings, a resolution scale the panel caps | they follow the screen |
| `systems.<system>`, `cores.<core>` | the values above, for one system or core | RetroArch's override files, already written |

### The settings reap would add

In reap's terms (docs/topics/settings.md, "Adding a setting"): an entry in `settings.json`, a default, and a line in
each app's mapping.

| setting | values | RetroArch | Dolphin | PPSSPP | Flycast | private apps |
|---|---|---|---|---|---|---|
| `display.aspect` | `core`, `4:3`, `16:9`, `stretch` | `aspect_ratio_index`: 22, 0, 1, 24 | `Settings/AspectRatio`: 0, 2, 1, 3 | no line: it has stretch or not | no line | by hand |
| `display.integer_scale` | `off`, `on` | `video_scale_integer` | none | `DisplayLayout.Landscape/DisplayIntegerScale` | `config/rend.IntegerScale` | by hand |
| `display.filter` | `nearest`, `bilinear` | `video_smooth` | `Enhancements/OutputResampling` | `/BufferFiltering` | `config/rend.LinearInterpolation` | by hand |
| `display.backend` | `opengl`, `vulkan` | `video_driver`: `gl`, `vulkan` | `Core/GFXBackend` | `Graphics/GraphicsBackend`: 0, 3 | `config/pvr.rend`: 0, 4 | by hand |
| `display.resolution_scale` | `1` to `8` | none: it's a core's own option | `Settings/InternalResolution` | `Graphics/InternalResolution` | `config/rend.Resolution`: 480, 960, 1440… | by hand |
| `display.shader` | a shader name, or `none` | a preset file, and `video_shader_enable` | none | none | none | none |

- **The first five need no code,** if `off`/`on` is an enum and not a new type. The scans hold every key, but not
  every value: PPSSPP's `BufferFiltering` and `InternalResolution` numbers, Dolphin's `GFXBackend` strings and the
  steps Flycast takes for `rend.Resolution` (the 960 and 1440 above are my arithmetic on its 480) have to be read from
  each app's source before its line is written.
- **`display.shader` needs code:** a preset is a file, not a key. It needs places for RetroArch's presets in its
  stored scan, a handler for the preset format, the table of shader names, and a check of each name and parameter
  against the pack in the APK.
- **Two gaps in the schema, both general:**
  - a mapping line must give an app's value for every value of an enum setting (docs/topics/scanning.md, the routes
    table). An app that takes some of them, as PPSSPP takes only `stretch` of `display.aspect`, has no way to say so;
  - `systems.<system>` takes settings and no options, and a system's options can't be laid over its core's the way
    its settings are, because RetroArch reads one options file (section 3).

### The defaults, by model

What I'd propose, and how sure each is. "Mine" means no source says it and no device showed it.

| | RP5 | Nova | Thor | Pocket DMG | basis |
|---|---|---|---|---|---|
| aspect | core | core | core | core | RetroArch's own default |
| filter | nearest | nearest | nearest | nearest | RetroArch's own default on Android |
| RetroArch's backend | vulkan | vulkan | vulkan | vulkan | the CRT preset is Slang-only; mine as a default |
| shader, 2D consoles and arcade | CRT | CRT; with the beam simulator before it only if decision 8 says so | CRT | CRT | Retro Game Corps' Nova section, as the old repository applied it |
| shader, handhelds | LCD grid | LCD grid | LCD grid | LCD grid | the old repository's choice; the video has a stack per Game Boy |
| shader, 3D systems | none | none | none | none | the old repository's choice; the video uses CRT Royale |
| whole-number scaling, on where a whole multiple uses 93% of the panel or more | Game Boy, GBC, Game Gear, Neo Geo Pocket, Lynx | Master System, the 224- and 240-line consoles, Neo Geo Pocket | top: as the RP5 | Game Boy, GBC, Game Gear, Neo Geo Pocket | section 1's table; the threshold is mine |
| 120 Hz | no | offered, off by default: pinned to 120, sub-frames 2 | not until the modes are read | not until probed | the guide's recipe (decision 8); the Thor's bottom screen is in doubt |
| resolution scale, 3D apps | 2, with Dolphin and ARMSX2 at 1 | 4, with ARMSX2 at 2 | as the Nova | as the Nova | the old repository's unmeasured ceilings; nothing here caps them by the panel |

The Thor's second screen and the DMG's rotation aren't covered: nothing read here says what each app does with them.

### What reap would fetch or carry

Nothing, as proposed. The shader files are in the APK reap installs, and RetroArch unpacks them itself. reap would
write a small preset file that names one of them, and would read the APK it already has on the computer to check the
name and the parameters. That keeps the rule that reap has no download URLs of its own (spec.md, feature 5).

Two fallbacks if a device shows the bundled pack can't be named from a preset (section 9, check 1):

- **Unpack the pack from the cached APK and push it** to a folder in shared storage, with `video_shader_dir` pointed
  there. No URL. About 58 MB on the device, once.
- **Fetch `shaders_slang.zip` from the buildbot,** where RetroArch's updater gets it, as reap fetches cores from where
  RetroArch's updater gets those (spec.md, feature 7). Same kind of source as today; a pack that changes daily, so
  names can't be checked against it for long.

### The order it could be built in

1. **Screen facts.** `reap-scan models` reads the screen into each model's file. Small, and it settles the Thor and
   the DMG. Needs each device connected.
2. **The five plain settings,** with their mapping lines and by-hand lines. No code if decision 4 goes that way.
   Usable on its own: backend and resolution scale per chipset.
3. **Core options.** The reader, the check, and writing a core's options file. Already a named plan; it is the
   largest piece, and three cores need a reader of their own.
4. **Shaders.** The preset places, the format, the names table, the check against the APK. Needs check 1 first.
5. **The built-in profiles' values,** once 1 to 4 exist and the values can be looked at on each device.

2 and 3 don't depend on each other. 4 depends on 2 for the backend.

## 7. Decisions for the user

Each with my recommendation, as first put. The answers follow the list, and five of them aren't what I recommended
here (3, 4, 7, 9 and 11).

1. **Screen facts: stored for each model, or read at each run?** Recommend stored, in the models files, read by the
   model probe; and at each run read only whether the rate is pinned. The built-in values are written by hand for
   three panel sizes; a rule that works them out is design D, a separate yes.
2. **Does reap turn shaders on by default?** RetroArch's own default is none. Recommend yes for the systems the old
   repository gave one, since you asked for presets and defaults, but it is taste, and it changes how every 2D game
   looks on a first run.
3. **Which recipe is the default look?** The written guide's (one CRT preset, an LCD grid for handhelds, nothing for
   3D) or the video's (a stack per Game Boy, CRT Royale for 3D). Recommend the written guide's as the default, and the
   video's as shader names you can choose. Saturation: the guide's 1.10 or the video's 0.90 to 0.95; recommend 1.10
   until you've looked at both.
4. **`off`/`on` as an enum, or a new `bool` setting type?** Recommend the enum: no code, and each app's spelling
   (`true`, `True`, `yes`) stays in its mapping line.
5. **RetroArch on Vulkan by default?** Recommend yes on both chipset families, as a chipset-profile value, because
   the default CRT preset has no GLSL form. It changes RetroArch's driver for every core. mupen64plus_next's build is an
   OpenGL ES one (`cores:` its build gates), and I take yabasanshiro's to be, without having read it; neither was
   checked under Vulkan, and neither gets a shader either way.
6. **The pack: named in place, unpacked from the APK, or fetched from the buildbot?** Recommend in place, with
   unpacking from the APK as the fallback. Fetching is the only one that adds a download.
7. **Whole-number scaling: where?** Recommend on only where section 1's table shows a whole multiple using 93% of the
   panel or more, written into the model profiles by hand: on the Nova for most consoles, on the DMG and the 16:9
   panels for the Game Boy family and the Neo Geo Pocket. Everything else fills the panel. The threshold is mine; say
   another, or say never.
8. **120 Hz on the Nova: pinned by reap?** The recipe needs Android's `peak_refresh_rate` and `min_refresh_rate` set,
   which is a system setting reap would change. It costs battery (`old: config/display.yaml:57-58`), and the guide says
   the beam simulator darkens the picture and can flicker. Recommend offering it as a
   setting that is off by default, not as the Nova's default.
9. **Resolution scale defaults with no measurements.** Recommend shipping the old repository's ceilings as the chipset
   profiles' values, said to be unmeasured in defaults.md, and corrected as each is tried on the RP5 and the Nova.
10. **Core options for a system.** RetroArch reads one options file, so a system's file must repeat its core's
    options. Recommend `systems.<system>.options`, written as the core's options with the system's laid over them
    by reap, into the folder's file; the alternative is options per core only.
11. **Which core options get a setting of their own?** Recommend none at first: `cores.<core>.options` in the core's
    own terms, with built-in defaults for the few that matter (the N64 core's resolution, Gambatte's palette). A
    `display.resolution_scale` that reaches a core's option needs a mapping per core, which reap doesn't have.
12. **Order.** Recommend 1, 2, 3, 4, 5 as above. If you want shaders sooner, 4 can go before 3.

### The user's answers

Asked one at a time, 2026-12-22. Each is the user's choice among the options put to them.

1. **Screen facts:** stored per model (2026-12-22 17:25 CST). `reap-scan models` reads the screen into the model's file; the built-in
   model profiles are written by hand against it; a model with no profile gets no screen-dependent default; at each
   run reap reads only whether the rate is pinned.

2. **Shaders on by default:** yes (2026-12-22 17:25 CST). A built-in default gives a shader to the systems the earlier project gave
   one; `none` at any tier turns it off.

3. **The default look:** the guide's CRT preset for the 2D consoles and arcade, the video's stacks for the three Game
   Boys, `handheld/lcd-grid-v2` for the Game Gear and the Neo Geo Pocket Color, none for 3D (2026-12-22 17:29 CST). The Game Boy stacks
   are several presets composed, so design B is needed before a handheld default works.
   - **Saturation:** "1.0 by default. but as with many of these, there are going to need to be device specific values
     since the written guide was for a different device and you just named the nova for the 0.95". So the built-in
     default is 1.0, and a model profile carries its own value: a shader's parameters have to be overridable by tier.
     Both of Retro Game Corps' values are for the Nova (the written guide's are in its "RP Nova screen
     considerations" section, section 4), which I told the user in the next question.

   - **The Nova's saturation:** 1.10, the written guide's (2026-12-22 17:29 CST). The other three models stay at 1.0 until someone
     has looked.

4. **A switch's type:** a real `bool` type (2026-12-22 17:32 CST). The user asked whether I'd recommended the enum only because it
   needs no infrastructure; I had. Checked then: reap's YAML reading turns a bare `on` or `off` into true or false
   (`src/reap/appdata/common.py:58-60`, the hint it already prints), so an `off`/`on` enum would be refused unless
   quoted. How an app spells true and false is one fact for each app, in its mapping, not a `values` on every line.
   reap writes a raw bool key as lower-case `true` or `false` for every app today (`common.py:51-55`), which nobody
   has checked against PPSSPP's `True` or Flycast's `yes`; the same fact would cover it.

5. **RetroArch's driver:** Vulkan, set by the two chipset profiles (2026-12-22 17:33 CST). A device with no known chipset keeps
   RetroArch's default. The N64 and Saturn cores need OpenGL ES (`APK: assets/info/mupen64plus_next_gles3_libretro.info`
   and `yabasanshiro_libretro.info`, `required_hw_api`), and are left to RetroArch's own switching
   (`scan: driver_switch_enable`, default true; `RA: runloop.c:726-745`), which is device check 6.

6. **The shader pack:** the bundled copy, named in place; unpacked from the APK and pushed only if device check 1
   fails (2026-12-22 17:34 CST). `plan` says the pack's presence is unverified, since reap can't list the folder.

7. **Whole-number scaling:** by rule, one threshold (2026-12-22 17:36 CST): on when the largest whole multiple uses at least a set
   share of the panel, 93% to start, a number a model profile can change. Worked out from the stored screen facts
   and each system's native size and shape, which reap stores and cites. This is the yes to design D. My first
   recommendation, lists written by hand, was the cheaper one and I said so when asking.

8. **120 Hz on the Nova:** offered, off by default (2026-12-22 17:38 CST). The Nova's default is the plain CRT preset; one setting
   turns the recipe on, and only then does reap pin the panel's rate.

   - **Then, by message (2026-12-22 17:39 CST):** "the full on by default120hz support should be a follow up item since bfi can be
     turned on without needing that shader which is how the handhelds should get it". So 120 Hz on by default is a
     follow-up of its own, not part of this round, and in it the handheld systems get black-frame insertion from
     RetroArch's own setting, not from the beam-simulator shader, which stays with the CRT systems. I read "the
     handhelds" as the handheld systems (Game Boy and the like), and said so in my reply.
     - RetroArch's own insertion is `video_black_frame_insertion` (section 2). Both Android drivers implement it
       with no shader (`RA: gfx/drivers/vulkan.c:5304-5319`, `gfx/drivers/gl2.c:3670-3686`), and the rate RetroArch
       syncs to is `video_refresh_rate` divided by the frames inserted plus one (`RA: retroarch.c:1329`), so the
       file has to say 120. It isn't combined with sub-frames (`RA: config.def.h:410-414`), so the two kinds of
       system take different keys, which a system's override file can hold.

9. **Resolution scale for the 3D apps:** fit the panel, capped per chipset (2026-12-22 17:41 CST): the smallest multiple of the
   system's native height that covers the panel, never above the chipset's ceiling. The ceilings start as the earlier
   project's (865: 2, with Dolphin and ARMSX2 at 1; 8 Gen 2: 4, with ARMSX2 at 2), said to be unmeasured, and are
   corrected as each is tried. It uses the stored screen facts and native sizes of decision 7, and is close to
   design E.

10. **Options for a system:** yes, `systems.<system>.options` (2026-12-22 17:42 CST). You write what differs; reap writes the folder's
    options file as the core's options with the system's laid over them, each run.

11. **reap's settings reaching a core's options:** a mapping per core (2026-12-22 17:43 CST): which of the core's options a setting
    sets, and with which values, starting with the resolution scale of the three cores that have one (N64, Saturn,
    Jaguar), so they follow decision 9's rule. A new kind of file: cores have no mapping today. My first
    recommendation, no link, was the cheaper one and I said so when asking.

12. **Build order:** shaders before core options (2026-12-22 17:50 CST). First device check 1, the preset loading from the bundled
    pack; then screen facts per model; each system's native size; the `bool` type and the plain display settings with
    the two rules; shaders, with composed presets; core options, with the reader, a system's options and the
    per-core mapping; the built-in profiles' values. Each piece gets its own design view and plan.

## 8. Designs from the old repository I'd like to reuse

None is used anywhere. Each needs your yes.

- **A. A table of parameters per preset** (`old: config/shaders.yaml`). A preset's parameter values are written once,
  under the preset, and apply wherever it's used: "curvature off on a CRT shader is one line per CRT preset here,
  never one per system". I'd like it as the shape of reap's shader names table. Why: the alternative is repeating four
  numbers on each of ten systems.
- **B. A recipe with a second preset appended** (`old: config/display.yaml:78-81`, `{preset, append}`), written out as
  the full list of passes the way RetroArch's own Append Preset writes it. The Nova's 120 Hz recipe can't be said
  without it. Why not without asking: composing a preset means reading the pack's preset files, which is more code
  than a one-line reference. I'd build the one-line form first and this second.
- **C. Checking every parameter id against the shader's source** before writing (`old: README.md:474-475`). RetroArch
  keeps a line with a wrong id and applies nothing. I'd read the ids from the APK, where the old repository read them
  from the pack on the device. Why: it is the same promise reap makes for a raw key.
- **D. Whole-number scaling by rule** (`old: config/display.yaml:18-21`, `config/base.yaml:173-178`): on when the
  largest multiple of a system's native height wastes no more than a set fraction of the panel, with each system's
  native size recorded and cited beside its core. I'm not asking for it now: decision 7 writes the values by hand. It
  is what would make defaults work on a model reap has no profile for.
- **E. One `render_scale` for every emulator** (`old: config/display.yaml:13-17`, `apps/base.py:72-86`): a single
  number turned into each app's own unit, under a ceiling per chipset. I'm not asking for it: reap's
  `display.resolution_scale` with a line per app does the same with data. Named because it is the main alternative.
- **F. Named looks** (`old: config/looks.yaml`, `look: retro-game-corps`): a set of shader choices you opt into as a
  whole, kept apart from the defaults. I'd like it later, as the home for the video's recipe, if decision 3 keeps the
  written guide's as the default.

**The user's answer** (2026-12-22 17:52 CST): A, B, C and F are approved. D was approved by decision 7, and E in the form of
decision 9 (the panel's fit under a chipset's ceiling; not its `render_scale` above the panel).

Not designs, so used as facts: reading the screen's size as held and not from `wm size`; `video_shader_enable`; the
two Android settings that pin a panel's rate; the CRT preset's real name.

## 9. Open device checks

None was run. Each is one look on a device with RetroArch installed and started once.

1. **Whether a preset in the config folder that names the bundled pack loads:** one line,
   `#reference "<bundle_assets_dst_path>/shaders/shaders_slang/crt/crt-gdv-mini-ultra-trinitron.slangp"`, with
   `video_shader_enable` true and the Vulkan driver. This is the one thing between "nothing to download" and the
   fallback of unpacking the pack from the APK (section 6). Also what `video_shader_dir` reads as on a fresh install.
2. **That RetroArch's first start unpacks both packs,** as its source says: the preset in check 1 loading shows it.
3. **Whether RetroArch can save over a preset or an options file reap created** in the config folder. The same
   question as check 16 in docs/topics/devices.md, for two more kinds of file.
4. **What RetroArch does on a 120 Hz panel at its defaults** (`video_refresh_rate` 60, no `REFRESH` extra): the game's
   speed and smoothness, on the Nova.
5. **The Thor's bottom screen's modes,** and the DMG's: `dumpsys display` on each.
6. **mupen64plus_next and yabasanshiro with `video_driver` set to `vulkan`:** whether each starts.

## 10. Where it stands after the answers

Decided by the user on 2026-12-22 (section 7, "The user's answers"; section 8). Still nothing built.

### What reap gets

- **Stored facts:** each model's screen (size as held, every mode's rate, how many screens), read by
  `reap-scan models`; each system's native size and shape, cited to its source.
- **A `bool` setting type,** and each app's spelling of true and false as one fact in its mapping.
- **Settings:** `display.aspect`, `display.integer_scale`, `display.filter`, `display.backend`,
  `display.resolution_scale`, `display.shader`.
- **Two rules** over the stored facts: whole-number scaling on when the largest whole multiple uses a set share of the
  panel (93% to start, a number a model profile can change); and a 3D app's resolution scale as the smallest
  multiple of the native height that covers the panel, under the chipset's ceiling.
- **A table of shader names:** each a preset in RetroArch's pack or several in order, with parameter values written
  once and overridable by tier; every preset name and parameter id checked against the APK. Named looks you opt into
  come later.
- **Core options:** `cores.<core>.options`, `systems.<system>.options` (written as the core's with the system's laid
  over), and a mapping per core so a reap setting can reach a core's option, starting with resolution scale on the
  N64, Saturn and Jaguar cores.

### The defaults

| | value | tier |
|---|---|---|
| aspect, filter | core, nearest: RetroArch's own | built-in defaults |
| RetroArch's driver | Vulkan | both chipset profiles; a device with no known chipset keeps RetroArch's |
| shader, the ten 2D console and arcade systems | `crt/crt-gdv-mini-ultra-trinitron`, curvature 0, saturation 1.0 | built-in defaults |
| the same, saturation on the Nova | 1.10 | the Nova's profile |
| shader, Game Boy Advance, Game Boy Color, Game Boy | the video's stack for each (section 4) | built-in defaults |
| shader, Game Gear, Neo Geo Pocket Color | `handheld/lcd-grid-v2` | built-in defaults |
| shader, 3D systems | none | built-in defaults |
| whole-number scaling | by rule, 93% | built-in defaults; the share by model |
| resolution scale, 3D apps and cores | the panel's fit, under 2 on the Snapdragon 865 (Dolphin and ARMSX2 1) and 4 on the 8 Gen 2 (ARMSX2 2); unmeasured | the ceilings in the chipset profiles |
| the shader pack | RetroArch's bundled copy, named in place; from the APK if device check 1 fails | |
| 120 Hz | the beam-simulator recipe offered, off | a follow-up makes it the default, with the handheld systems on RetroArch's own black-frame insertion |

### The order

1. Device check 1: a preset reap could write, loading from the bundled pack.
2. Screen facts for each model.
3. Each system's native size and shape.
4. The `bool` type, the plain settings and the two rules.
5. Shaders, with composed presets.
6. Core options: the reader, a system's options, the per-core mapping.
7. The built-in profiles' values.

Each from 2 on is a design view and a plan of its own.

### What the answers leave for those design views

Not asked, because each belongs to one piece's design:

- **A rule and a plain value in one setting.** `display.integer_scale` is true, false, or worked out; a `bool` can't
  say the third. The share and the ceilings are numbers, and the settings list has no number type.
- **Where a native size lives,** and what an arcade system's is, since each game has its own.
- **The stacks' parameter values are the Nova's.** The video set them on a Nova (`brighten_lcd`, the DCI colour
  profile). By the saturation answer, the built-in default would be each shader's own value and the video's would sit
  in the Nova's profile. To confirm in the shader design.
- **A Slang shader on a device still on OpenGL.** The built-in default names Slang presets, and only the two chipset
  profiles set Vulkan, so a device with no known chipset would get presets that never load. The shader design has to
  say what `plan` does there.
- **A raw bool key's spelling today:** lower-case for every app, unchecked against PPSSPP and Flycast.

## Progress

- 2026-12-22 16:56 CST: started. The run's record is `tasks/2026-12-22-display-research-run.md`.
- 2026-12-22 17:14 CST: written and its citations checked against each source, from the RP5's display, RetroArch's source, the APK's file list, the stored scans,
  the earlier project, and three subagents' reports (the cores' options, the vendors' screen specs, the Retro Game
  Corps pages).
- 2026-12-22 17:23 CST: the user asked whether the shaders really are in the APK. Checked the APK's size against the
  buildbot's, that it holds no cores, and the earlier project's backups of a Nova's `retroarch.cfg`; section 2 says how
  sure each part is, and check 1 is reworded.
- 2026-12-22 17:52 CST: the user answered the twelve decisions one at a time, and the designs; recorded under sections 7 and 8, and
  section 10 gives where it stands. Five answers aren't what I first recommended: the look (3), the `bool` type (4),
  scaling by rule (7), resolution by the panel's fit (9) and the per-core mapping (11). For 4, 7, 9 and 11 I had
  recommended the cheaper option.

## Open / blocked

- Nothing waits on the user. The next piece of work is a design view for the first pieces (section 10's order).
- The six checks in section 9 wait on a device with RetroArch on it; three of the four models aren't connected.

# Built-in defaults

This is the data reap ships with. It forms tiers 1–3 of the waterfall
([configuration.md](configuration.md#the-waterfall)), and any value in them can be overridden in `config.yaml`. The system sets
are in no tier: a config picks one, and can't redefine it ([configuration.md](configuration.md#system-sets)).

The source of truth is `src/reap/data/defaults.yaml` (systems, apps, cores, settings, shader looks, chipset
families), `src/reap/data/system_sets.yaml` (system sets), `src/reap/data/profiles.yaml` (chipset and model profiles) and
`src/reap/data/models/<profile>.json` (each model profile's controller and screen facts). The tables below describe that data;
if they disagree, the data files win. Fix the table.

Where the facts come from:
- Every core below was present in the arm64-v8a buildbot index
  (`https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/`) on 2026-10-12.
- Every pack id in the apps table is in Obtainium Emulation Pack `v8.0.1`, under the entry name the
  table gives. Each was checked against that release on 2026-10-15, except hakuX's, which was checked
  against `v9.0.0` on 2026-12-22.

## Systems

All 49 systems are `enabled: false` in the built-in defaults. A [system set](#system-sets) turns some on together, and your config
turns any one on or off.

| system | emulator | core |
|---|---|---|
| arcade_finalburnneo | retroarch | fbneo |
| arcade_mame2003plus | retroarch | mame2003_plus |
| atari_2600 | retroarch | stella |
| atari_5200 | retroarch | a5200 |
| atari_7800 | retroarch | prosystem |
| atari_jaguar | retroarch | virtualjaguar |
| atari_lynx | retroarch | handy |
| cbs_colecovision | retroarch | bluemsx |
| commodore_64 | retroarch | vice_x64sc |
| microsoft_xbox | hakux | |
| microsoft_xbox_360 | xendroid | |
| nec_supergrafx | retroarch | mednafen_supergrafx |
| nec_turbografx_16 | retroarch | mednafen_pce_fast |
| nec_turbografx_cd | retroarch | mednafen_pce_fast |
| nintendo_3ds | azahar | |
| nintendo_64 | retroarch | mupen64plus_next |
| nintendo_ds | watermelonds | |
| nintendo_famicom_disk_system | retroarch | mesen |
| nintendo_game_boy_advance | retroarch | mgba |
| nintendo_game_boy_color | retroarch | gambatte |
| nintendo_game_boy | retroarch | gambatte |
| nintendo_gamecube | dolphin | |
| nintendo_nes | retroarch | mesen |
| nintendo_pokemon_mini | retroarch | pokemini |
| nintendo_snes | retroarch | snes9x |
| nintendo_super_game_boy | retroarch | mesen-s |
| nintendo_switch | eden | |
| nintendo_virtual_boy | retroarch | mednafen_vb |
| nintendo_wiiu | cemu | |
| nintendo_wii | dolphin | |
| pico_8 | pico8 | |
| sega_32x | retroarch | picodrive |
| sega_cd | retroarch | genesis_plus_gx |
| sega_dreamcast | flycast | |
| sega_game_gear | retroarch | genesis_plus_gx |
| sega_genesis | retroarch | genesis_plus_gx |
| sega_master_system | retroarch | genesis_plus_gx |
| sega_naomi | flycast | |
| sega_saturn | retroarch | yabasanshiro |
| sega_sg_1000 | retroarch | genesis_plus_gx |
| snk_neo_geo | retroarch | fbneo |
| snk_neo_geo_cd | retroarch | neocd |
| snk_neo_geo_pocket | retroarch | mednafen_ngp |
| snk_neo_geo_pocket_color | retroarch | mednafen_ngp |
| sony_playstation_2 | armsx2 | |
| sony_playstation_3 | aps3e | |
| sony_playstation_portable | ppsspp | |
| sony_playstation_vita | vita3k | |
| sony_playstation | duckstation | |

33 systems use RetroArch and 16 use a standalone app.

- **Arcade:** split by the core that defines the ROM set, because a FinalBurn Neo set and a MAME
  2003-Plus set aren't interchangeable.
- **Standalone apps:** used where they are the usual choice on Android: the PlayStation family,
  GameCube and Wii, 3DS, DS, Switch, Wii U, Dreamcast/NAOMI and Vita.
- **Experimental systems with several apps in the pack** (Xbox 360, PS3, PICO-8): the default
  is the app ES-DE can already launch, which keeps the later ES-DE revision simple. ES-DE's Android
  launch rules (GitLab `es-de/emulationstation-de`, `resources/systems/android/es_find_rules.xml`,
  checked 2026-10-12) name these exact packages:
  - `XENDROID` → `xendroid.compose`
  - `APS3E` → `aenu.aps3e`
  - `PICO-8` → `io.wip.pico8`

  The same file also launches `WATERMELONDS` (`me.magnum.melondualds`).
- **DS:** WatermelonDS is the default on every model, and melonDS stays in the catalog as the other
  choice. The user decided this on 2026-10-15 ("WatermelonDS should be the default but both apps should
  be supported"). WatermelonDS's source at `0.8.1` drives a secondary display by default (its
  `external_display_mode` setting, `melon_dual_ds`), which its pack entry ("Nintendo DS emulator") doesn't
  say. Whether it uses both of the Thor's screens without changing any setting is open check 8
  ([devices.md](devices.md#open-checks)).
- **PS2:** ARMSX2 is the default, and NetherSX2 stays in the catalog as the other choice. ARMSX1 and
  ARMSX3 are in the catalog too, as options for PS1 and PS3. The user decided this on 2026-10-15
  ("i want to keep them all. armsx2 should be the default for ps2").
- **Xbox:** hakuX is the default, and xemu stays in the catalog as the other choice. The user decided this
  on 2026-12-22 ("xbox should move to https://github.com/rfandango/hakuX"). hakuX (`rfandango/hakuX`) is a
  fork of xemu's Android port (`izzy2lost/xemu`). ES-DE launches it: its stored scan's `xbox` system lists
  `HAKUX` (`com.rfandango.haku_x`) after `X1-BOX`, ES-DE's own default there, so reap writes hakuX's label
  for an enabled `microsoft_xbox` ([writing.md](writing.md#a-frontends-emulator-for-each-system)).
- **Wii U:** `cemu` installs whichever build the pack's `info.cemu.cemu` entry names. In `v8.0.1` that
  is Cemu (DS), the dual-screen fork, and the standard Cemu is outside the pack. What that means for a
  device that already has the standard Cemu is in [pack.md](pack.md#releases).

## System sets

`system_set` picks one ([configuration.md](configuration.md#system-sets)).

| set | systems |
|---|---|
| `up-to-sixth-gen` | everything up to the GameCube, PS2 and Xbox, with the DS and PSP: the 49 systems less Xbox 360, 3DS, Switch, Wii U, Wii, PICO-8, PS3 and Vita, so 41 |

- **What it installs:** RetroArch with 24 cores, DuckStation, PPSSPP, Dolphin, WatermelonDS, Flycast, hakuX and ARMSX2.
- **What it leaves out:** Azahar, Cemu, Eden, Vita3K, aPS3e, Xendroid and Pico8. Each is installed once you enable its system.
- **The DS and PSP** are a generation later than the set's name, and are in it. The Wii isn't, though it would run on Dolphin,
  which the GameCube installs anyway.

## Apps

| app key | pack entry (`name`) | `pack_id` | `package` | systems |
|---|---|---|---|---|
| retroarch | RetroArch (AArch64) | `487343354` | `com.retroarch.aarch64` | the 33 RetroArch systems |
| duckstation | DuckStation | `com.github.stenzek.duckstation` | = pack_id | sony_playstation |
| nethersx2 | NetherSX2 | `xyz.aethersx2.android` | = pack_id | none by default; an option for sony_playstation_2 |
| aps3e | aPS3e | `aenu.aps3e` | = pack_id | sony_playstation_3 |
| ppsspp | PPSSPP | `org.ppsspp.ppsspp` | = pack_id | sony_playstation_portable |
| vita3k | Vita3K | `org.vita3k.emulator` | = pack_id | sony_playstation_vita |
| dolphin | Dolphin Emulator | `org.dolphinemu.dolphinemu` | = pack_id | nintendo_gamecube, nintendo_wii |
| cemu | Cemu (DS) | `info.cemu.cemu` | = pack_id | nintendo_wiiu |
| azahar | Azahar | `org.azahar_emu.azahar` | = pack_id | nintendo_3ds |
| melonds | MelonDS | `me.magnum.melonds` | = pack_id | none by default; an option for nintendo_ds |
| watermelonds | WatermelonDS | `me.magnum.melondualds` | = pack_id | nintendo_ds |
| eden | Eden | `dev.eden.eden_emulator` | = pack_id | nintendo_switch |
| flycast | Flycast | `com.flycast.emulator` | = pack_id | sega_dreamcast, sega_naomi |
| xemu | Xemu Android | `com.izzy2lost.x1box` | = pack_id | none by default; an option for microsoft_xbox |
| hakux | hakuX | `com.rfandango.haku_x` | = pack_id | microsoft_xbox |
| xendroid | Xendroid | `xendroid.compose` | = pack_id | microsoft_xbox_360 |
| pico8 | Pico8 Android | `io.wip.pico8` | = pack_id | pico_8 |
| armsx1 | ARMSX1 | `com.nanodata.armsx` | = pack_id | none by default; an option for sony_playstation |
| armsx2 | ARMSX2 | `com.armsx2` | = pack_id | sony_playstation_2 |
| armsx3 | ARMSX3 | `com.armsx3` | = pack_id | none by default; an option for sony_playstation_3 |
| esde | not in the pack | (none) | `org.es_de.frontend` | none: a frontend, from `extra-apks/` only (see below) |
| obtainium | not in the pack | (none) | `dev.imranr.obtainium` | none (see below) |

- **RetroArch's package:** RetroArch 1.22.2's manifest declares `package="com.retroarch"`, and the
  `aarch64` build flavor adds `applicationIdSuffix '.aarch64'` (`pkg/android/phoenix/build.gradle`).
  The pack's RetroArch entry downloads that flavor's `RetroArch_aarch64.apk`. The pack id
  `487343354` is a placeholder, not a package; see [pack.md](pack.md#entry-ids).
- **ES-DE** is paid and isn't a pack entry, so its entry has only a `package`: it comes only from an APK
  you put in `extra-apks/`, which then goes by `esde`, so its settings reach it
  ([install.md](install.md#wanted-apps)).
- **Obtainium** isn't a pack entry, so it carries an inline `source` in Obtainium's own format, and
  the same resolver handles it ([pack.md](pack.md#resolving-an-entry-to-one-apk)):

  ```yaml
  url: https://github.com/ImranR98/Obtainium
  overrideSource: GitHub
  additionalSettings: {apkFilterRegEx: fdroid, invertAPKFilter: true, autoApkFilterByArch: true,
                       sortMethodChoice: date, fallbackToOlderReleases: true}
  ```

  - Release v1.6.17 publishes per-ABI APKs, a universal `app-release.apk`, and `fdroid` builds of
    each.
  - The inverted filter drops the `fdroid` builds, and the CPU filter keeps the device's own ABI.

## Cores

Each core's `builds` defaults to `[{id: <core key>}]`, and the buildbot file is
`<id>_libretro_android.so.zip`. Only one core needs more than one build.

| core | builds (in order of preference) | systems |
|---|---|---|
| a5200 | default | atari_5200 |
| bluemsx | default | cbs_colecovision |
| fbneo | default | arcade_finalburnneo, snk_neo_geo |
| gambatte | default | nintendo_game_boy, nintendo_game_boy_color |
| genesis_plus_gx | default | sega_cd, sega_game_gear, sega_genesis, sega_master_system, sega_sg_1000 |
| handy | default | atari_lynx |
| mame2003_plus | default | arcade_mame2003plus |
| mednafen_ngp | default | snk_neo_geo_pocket, snk_neo_geo_pocket_color |
| mednafen_pce_fast | default | nec_turbografx_16, nec_turbografx_cd |
| mednafen_supergrafx | default | nec_supergrafx |
| mednafen_vb | default | nintendo_virtual_boy |
| mesen | default | nintendo_nes, nintendo_famicom_disk_system |
| mesen-s | default | nintendo_super_game_boy |
| mgba | default | nintendo_game_boy_advance |
| mupen64plus_next | `mupen64plus_next_gles3` (min_gles 3), then `mupen64plus_next_gles2` | nintendo_64 |
| neocd | default | snk_neo_geo_cd |
| picodrive | default | sega_32x |
| pokemini | default | nintendo_pokemon_mini |
| prosystem | default | atari_7800 |
| snes9x | default | nintendo_snes |
| stella | default | atari_2600 |
| vice_x64sc | default | commodore_64 |
| virtualjaguar | default | atari_jaguar |
| yabasanshiro | default | sega_saturn |

The buildbot has no plain `mupen64plus_next` build for Android, only the two GLES builds
([retroarch.md](retroarch.md#build-choice)).

## Settings

The default scheme for the settings ([settings.md](settings.md)). A near-empty config gets
these on every app that can take them.

| key | default |
|---|---|
| `device.controller_mode` | `xbox` |
| `settings.hotkeys.modifier` | `select` |
| `settings.hotkeys.menu` | `west` |
| `settings.hotkeys.save_state` | `r1` |
| `settings.hotkeys.load_state` | `l1` |
| `settings.hotkeys.fast_forward` | `r2` |
| `settings.hotkeys.exit` | `start` |
| `settings.hotkeys.show_fps` | `north` |
| `settings.controls.layout` | `xbox` |
| `device.storage` | `/storage/emulated/0` |
| `settings.folders.roms` | `ROMs` |
| `settings.folders.system_files` | `BIOS` |
| `settings.folders.saves` | `Save Files` |
| `settings.folders.states` | `Save States` |
| `settings.display.aspect` | `original` |
| `settings.display.integer_scale` | `true` |
| `settings.display.integer_scale_share` | `0.93` |
| `settings.display.resolution_target` | `1.0` |
| `settings.display.resolution_scale_max` | `8` |

- **The hotkeys** are the Retro Game Corps guide's "Recommended RetroArch hotkeys", as the earlier
  project used them, with X and Y named by position (`west`, `north`).
- **The folders** are relative to `device.storage`, so the saves default is
  `/storage/emulated/0/Save Files` ([settings.md](settings.md#folders)).
- **No data folders:** an app's `data_folder` has no built-in value, so reap never moves an app's data
  unless you set one ([settings.md](settings.md#an-apps-data-folder)).
- **No default** for `controls.on_screen`, `display.filter`, `display.backend` and `display.resolution_scale`, and none for
  `display.shader` under `settings`: each app keeps its own ([settings.md](settings.md#a-setting-with-no-default)), but for the scale on the two known
  chipsets and RetroArch's backend on the 865, which their profiles set ([Chipset profiles](#chipset-profiles)).
- **`display.integer_scale` is `true`,** so with a near-empty config reap makes RetroArch an override file for each enabled
  system that whole steps nearly fill the screen for ([writing.md](writing.md#retroarchs-per-core-and-per-system-files)), on a
  model whose screen reap has read. RetroArch does read a system's override reap made: an SNES one's shader switch took effect on
  an RP5, and RetroArch saved over a file adb had made beside it (checks 17 and 16 in [devices.md](devices.md#results)). One
  thing nobody has seen on a device: that RetroArch is given the whole screen the rule goes by. If it's given less, the area
  inside the system bars say, these systems take one step fewer: a Game Boy fills 80% of a 1080-line screen's height, not 93%, and
  looks small. The fix is then to store the size RetroArch is given, and `integer_scale: false` fills the screen meanwhile.
- **The share, 0.93,** is the user's choice. On a 1920x1080 screen it turns whole steps on for the Game Boy (7x, 93.3%) and not
  for the SNES (4x, 83.0%). A model's profile may set another.

## Shaders

The built-in looks ([settings.md](settings.md#shaders)), each one preset of RetroArch's own shader pack, or several
in the order their passes run:

| look | presets | numbers |
|---|---|---|
| `crt` | `crt/crt-gdv-mini-ultra-trinitron` | `warpY` 0 and `sat` 1.0 |
| `lcd-grid` | `handheld/lcd-grid-v2` | the preset's own |
| `game-boy` | `handheld/simpletex_lcd` | the preset's own |
| `game-boy-advance` | `handheld/color-mod/gba-color`, `pixel-art-scaling/pixel_aa`, `handheld/lcd3x` | the presets' own |
| `game-boy-color` | `pixel-art-scaling/pixel_aa`, `handheld/lcd3x` | the presets' own |

- **`crt`'s two numbers are the user's choice:** a flat picture, where the shader curves it by 0.05, and the game's own
  saturation, where the shader raises it to 1.2.
- **A number tuned on one model is in that model's profile,** not here: the same number looks different on another
  panel ([Model profiles](#model-profiles)).
- **`game-boy` is one preset.** The guide it comes from puts a second, `pixel-art-scaling/sharp-shimmerless`, in front
  of it; where that pass stands it returns each pixel unchanged, so the look is the same without it.
- **`game-boy-advance` is the handheld's colours, then smooth scaling, then an LCD grid:** five passes and two
  textures. `game-boy-color` is the last two of those, three passes. No two of the three presets share a parameter.

Thirteen systems have a look built in, each as `systems.<system>.settings.display.shader`:

| look | systems |
|---|---|
| `crt` | `nintendo_nes`, `nintendo_snes`, `sega_genesis`, `sega_cd`, `sega_32x`, `nec_turbografx_16`, `nec_turbografx_cd`, `snk_neo_geo_cd`, `arcade_finalburnneo`, `arcade_mame2003plus` |
| `lcd-grid` | `sega_game_gear`, `snk_neo_geo_pocket_color` |
| `game-boy` | `nintendo_game_boy` |

- **They load only under RetroArch's Vulkan driver,** which the Snapdragon 865's profile sets and the 8 Gen 2's doesn't yet
  ([Chipset profiles](#chipset-profiles); [devices.md](devices.md#open-checks), check 52). Where `display.backend: vulkan`
  doesn't reach RetroArch, from a profile or from you, no shader is written, and `plan` says so in one note
  ([writing.md](writing.md#retroarchs-shader-presets)).
- **The other twenty systems on RetroArch have none:** three are 3D; two have a look that nobody has seen on a
  handheld yet, the Game Boy Advance (`game-boy-advance`) and the Game Boy Color (`game-boy-color`); and fifteen 2D
  ones, the Master System and the Neo Geo among them, were left out of the choice.
  `systems.<system>.settings.display.shader` gives any of them one.
- **A system that a shader you set up in RetroArch covers,** one for all of it or for the system's core, gets no built-in look:
  your shader stays, and `plan` names it and the systems, and says how to get the look instead
  ([settings.md](settings.md#shaders)).
- **One system of each look was looked at** on an RP5, written by reap: the SNES, the Game Gear and the Game Boy
  ([devices.md](devices.md#results), check 60).
- **Turning them off:** `settings: {display: {shader: none}}` beats every built-in look, since any value of yours does.

## Chipset families

| family | description | soc_models | target models |
|---|---|---|---|
| snapdragon_865 | Snapdragon 865, Adreno 650 | SM8250 | Retroid Pocket 5 |
| snapdragon_8_gen_2 | Snapdragon 8 Gen 2 class, Adreno 740 | SM8550, QCS8550, SG8275 | Retroid Pocket Nova (QCS8550), AYANEO Pocket DMG (SG8275), AYN Thor (QCS8550) |

Check 1 read every part number in this table from a device of each model on 2026-10-12
([devices.md](devices.md#recorded-properties)).

## Chipset profiles

| profile | tier | match | sets |
|---|---|---|---|
| snapdragon-865 | chipset | `snapdragon_865` | `system_set: up-to-sixth-gen`; each app's resolution scale; RetroArch's backend |
| snapdragon-8-gen-2 | chipset | `snapdragon_8_gen_2` | `system_set: up-to-sixth-gen`; each app's resolution scale |

- **The 8 Gen 2 gets the same set as the 865,** so an empty config means the same on all four target models. The user decided this on
  2026-12-23.
- **How well an 865 runs each of the 41** hasn't been measured.
- **A device in no family** gets no set: `system_set` stays `none`.

What a chip can draw is a matter of the chip too, so `display.resolution_scale` is `auto` on both
([settings.md](settings.md#values-reap-works-out)):

| profile | `display.resolution_target` | `display.resolution_scale_max` |
|---|---|---|
| snapdragon-865 | `0.95` | `2`; `1` for Dolphin, ARMSX2 and hakuX |
| snapdragon-8-gen-2 | `1.5` | `4`; `2` for ARMSX2 and hakuX |

It reaches three RetroArch cores too ([settings.md](settings.md#a-setting-that-reaches-a-cores-option)):

| core | on the 865 | on the 8 Gen 2 |
|---|---|---|
| mupen64plus_next | `640x480`, its own default: nothing is written | `1280x960` on a picture of 960 or 1080 lines |
| virtualjaguar | `2x` | `2x`, the most it has |
| yabasanshiro | nothing: each game has its own size | nothing |

- **The targets and ceilings are the user's choice, and unmeasured:** no check says that a chip keeps up at them. The Jaguar core's `2x` is the least sure: its games
  set their own size, and the core doubles a few already (checks 68 and 69 in [devices.md](devices.md#open-checks)). A ceiling for one core is one line in a
  profile: `cores: {virtualjaguar: {settings: {display: {resolution_scale_max: 1}}}}`.
- **None of it goes over a size you chose in the core's menu,** but for the core's default while reap has no record of writing there, which nothing tells from no choice
  ([writing.md](writing.md#retroarchs-core-options-files)).
- **No core option has a built-in value of its own:** a core keeps its own defaults, and a value tuned on one model belongs in that model's profile.
- **ARMSX2 and hakuX** are set by hand, so `plan` lists the scale only where it isn't the 1x each starts at, or to go back to that.
- **A model whose screen reap hasn't read** gets no scale from `auto`, whatever its chip: each app and core keeps its own. Which models
  have screen facts is in [devices.md](devices.md#screens).
- **On a device in no family,** no app's scale is set. With `display.resolution_scale: auto` in your config and a `screen:` block in
  a profile of yours for the model ([configuration.md](configuration.md#validation)), an app's scale reaches the height its picture
  is shown at, up to 8.
- **RetroArch draws with Vulkan on the 865,** and every other app keeps its own backend. RetroArch's two cores that need OpenGL
  ES, mupen64plus_next and yabasanshiro, start under it there. On the 8 Gen 2 nobody has tried them, so RetroArch keeps its own
  driver (check 52 in [devices.md](devices.md#results)).

## Model profiles

| profile | tier | match | settings |
|---|---|---|---|
| thor | model | the Thor's `ro.product.model` (the value is in `profiles.yaml`) | none; marks it as a target model |
| rp5 | model | its `ro.product.model` (in `profiles.yaml`) | none; marks it as a target model |
| rp-nova | model | its `ro.product.model` (in `profiles.yaml`) | nine shader numbers (below); marks it as a target model |
| pocket-dmg | model | its `ro.product.model` (in `profiles.yaml`) | none; marks it as a target model |

Each target model's controller facts and screen facts live in `src/reap/data/models/<profile>.json`, a generated
file: `reap-scan models accept` writes it. The four target models' controller facts were imported from the earlier
probe ([devices.md](devices.md#controllers), which tables them). reap attaches each file's blocks to its profile
as `controller:` and `screen:` when it loads, so the resolved profile carries them there; a block that is `null`
isn't attached. Their fields are in [scanning.md](scanning.md#the-facts).

- **The Nova's shader numbers,** tuned on a Nova's screen: `crt`'s `sat` is 1.10, the user's. The rest are a guide's,
  as the earlier project recorded them: `game-boy`'s `GRID_INTENSITY` 0.9, `DARKEN_GRID` 0.15, `BACKGROUND_INTENSITY`
  0.8 and `DARKEN_COLOUR` 0.25; `game-boy-advance`'s `mode` 2.0 (the shader's DCI colour profile),
  `darken_screen` 0.4 and `brighten_lcd` 6.0; `game-boy-color`'s `brighten_lcd` 5.0. reap hasn't seen any of the nine
  on a Nova.
- **A models file edited by hand** is refused until `accept` writes it again, as a stored scan is.
- **A `controller:` or `screen:` written into `profiles.yaml`** beside a models file is refused.

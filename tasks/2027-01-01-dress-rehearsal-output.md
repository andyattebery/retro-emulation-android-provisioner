# The dress rehearsal's commands and what they printed

The record behind [the report](2027-01-01-dress-rehearsal.md). Everything but the last scene ran against stand-ins. A line that an earlier command already printed is counted and not repeated, long lines are cut at 700 characters, and the lists of
`config options` and `config keys` are cut short. Values that start with `zq` are made up. The scenes ran before the two fixes, so PPSSPP's `is newer than its mapping` and the tracebacks are what reap printed then. `LEAKS` is the driver's own line: where a made-up secret was found.

## A new device

```
-- a new Nova: nothing installed, an empty card
$ reap plan
asking your copy tool about the system files: it lists your library and the device, which can take minutes
downloading the theme made-up-es-de from github.com, which can take minutes
asking your copy tool about the games: it lists your library and the device, which can take minutes
NOVA0001 (Moorechip Retroid Pocket Nova): pack v9.0.0
  install          retroarch      com.retroarch.aarch64              - -> 1763607214 (1.22.2)  from https://buildbot.libretro.com/stable/1.22.2/android/RetroArch_aarch64.apk
  install          duckstation    com.github.stenzek.duckstation     - -> 100 (1.0)  from https://duckstation-mirror.rmacias.workers.dev/duckstation-android.apk
  install          ppsspp         org.ppsspp.ppsspp                  - -> 100 (v2.0.2)  from https://www.ppsspp.org/files/2_0_2/ppsspp.apk
  install          dolphin        org.dolphinemu.dolphinemu          - -> 100 (2612)  from https://dl.dolphin-emu.org/releases/2612/dolphin-2612.apk
  install          watermelonds   me.magnum.melondualds              - -> 100 (0.8.1)  from https://github.com/SapphireRhodonite/WatermelonDS/releases/download/v1/watermelonds-arm64-v8a.apk
  install          flycast        com.flycast.emulator               - -> 100 (v2.7)  from https://github.com/flyinghead/flycast/releases/download/v1/flycast-arm64-v8a.apk
  install          hakux          com.rfandango.haku_x               - -> 100 (1.3.0)  from https://github.com/rfandango/hakuX/releases/download/v1/hakux-arm64-v8a.apk
  install          armsx2         com.armsx2                         - -> 100 (3.0.6)  from https://github.com/ARMSX2/ARMSX2/releases/download/v1/armsx2-arm64-v8a.apk
  install          esde           org.es_de.frontend                 - -> 100 (3.5.0)  from extra-apks/ES-DE_3.5.0.apk
  install          obtainium      dev.imranr.obtainium               - -> 100 (1.7.6)  from https://github.com/ImranR98/Obtainium/releases/download/v1/obtainium-arm64-v8a.apk
  grant            com.retroarch.aarch64 android.permission.READ_EXTERNAL_STORAGE
  grant            com.retroarch.aarch64 android.permission.WRITE_EXTERNAL_STORAGE
  grant            org.es_de.frontend MANAGE_EXTERNAL_STORAGE
  grant            dev.imranr.obtainium REQUEST_INSTALL_PACKAGES
  install core     a5200          a5200
  install core     bluemsx        bluemsx
  install core     fbneo          fbneo
  install core     gambatte       gambatte
  install core     genesis_plus_gx genesis_plus_gx
  install core     handy          handy
  install core     mame2003_plus  mame2003_plus
  install core     mednafen_ngp   mednafen_ngp
  install core     mednafen_pce_fast mednafen_pce_fast
  install core     mednafen_supergrafx mednafen_supergrafx
  install core     mednafen_vb    mednafen_vb
  install core     mesen          mesen
  install core     mesen-s        mesen-s
  install core     mgba           mgba
  install core     mupen64plus_next mupen64plus_next_gles3
  install core     neocd          neocd
  install core     picodrive      picodrive
  install core     pokemini       pokemini
  install core     prosystem      prosystem
  install core     snes9x         snes9x
  install core     stella         stella
  install core     vice_x64sc     vice_x64sc
  install core     virtualjaguar  virtualjaguar
  install core     yabasanshiro   yabasanshiro
  warning          installing cores closes RetroArch: save any game in progress first
  library          system files   14 systems, 16.0 MB -> /storage/1234-ABCD/BIOS   (fits: 392.0 GB spare, keeping 10)
  controller mode  xbox           system flip_button_layout: 0 -> 1
  set              retroarch      retroarch.cfg            quit_press_twice               (absent) -> 'false'   (apps.retroarch.raw)
  set              retroarch      retroarch.cfg            input_enable_hotkey_btn        (absent) -> '109'
  set              retroarch      retroarch.cfg            input_menu_toggle_btn          (absent) -> '99'
  set              retroarch      retroarch.cfg            input_save_state_btn           (absent) -> '103'
  set              retroarch      retroarch.cfg            input_load_state_btn           (absent) -> '102'
  set              retroarch      retroarch.cfg            input_toggle_fast_forward_btn  (absent) -> '105'
  set              retroarch      retroarch.cfg            input_exit_emulator_btn        (absent) -> '108'
  set              retroarch      retroarch.cfg            input_fps_toggle_btn           (absent) -> '100'
  set              retroarch      retroarch.cfg            input_overlay_enable           (absent) -> 'false'
  set              retroarch      retroarch.cfg            aspect_ratio_index             (absent) -> '22'
  set              retroarch      retroarch.cfg            video_driver                   (absent) -> 'vulkan'
  set              retroarch      retroarch.cfg            input_player1_a_btn            (absent) -> '96'
  set              retroarch      retroarch.cfg            input_player1_b_btn            (absent) -> '97'
  set              retroarch      retroarch.cfg            input_player1_x_btn            (absent) -> '99'
  set              retroarch      retroarch.cfg            input_player1_y_btn            (absent) -> '100'
  set              retroarch      retroarch.cfg            savefile_directory             (absent) -> '/storage/emulated/0/Save Files'
  set              retroarch      retroarch.cfg            savestate_directory            (absent) -> '/storage/emulated/0/Save States'
  copy             retroarch      2 files /storage/1234-ABCD/BIOS/cbs_colecovision -> /storage/emulated/0/RetroArch/system   (once copied from your library)
  copy             retroarch      1 file /storage/1234-ABCD/BIOS/nec_turbografx_cd -> /storage/emulated/0/RetroArch/system   (once copied from your library)
  copy             retroarch      1 file /storage/1234-ABCD/BIOS/nintendo_famicom_disk_system -> /storage/emulated/0/RetroArch/system   (once copied from your library)
  copy             retroarch      1 file /storage/1234-ABCD/BIOS/nintendo_super_game_boy -> /storage/emulated/0/RetroArch/system   (once copied from your library)
  copy             retroarch      2 files /storage/1234-ABCD/BIOS/sega_cd -> /storage/emulated/0/RetroArch/system   (once copied from your library)
  copy             retroarch      1 file /storage/1234-ABCD/BIOS/sega_saturn -> /storage/emulated/0/RetroArch/system   (once copied from your library)
  copy             retroarch      1 file /storage/1234-ABCD/BIOS/snk_neo_geo -> /storage/emulated/0/RetroArch/system/fbneo   (once copied from your library)
  copy             retroarch      1 file /storage/1234-ABCD/BIOS/snk_neo_geo_cd -> /storage/emulated/0/RetroArch/system/neocd   (once copied from your library)
  by hand          duckstation    hotkeys.modifier = select, in DuckStation's settings
  by hand          duckstation    hotkeys.menu = west, in DuckStation's settings
  by hand          duckstation    hotkeys.save_state = r1, in DuckStation's settings
  by hand          duckstation    hotkeys.load_state = l1, in DuckStation's settings
  by hand          duckstation    hotkeys.fast_forward = r2, in DuckStation's settings
  by hand          duckstation    hotkeys.exit = start, in DuckStation's settings
  by hand          duckstation    hotkeys.show_fps = north, in DuckStation's settings
  by hand          duckstation    controls.layout = xbox, in DuckStation's settings
  by hand          duckstation    controls.on_screen = hidden, in DuckStation's settings
  by hand          duckstation    folders.roms = /storage/1234-ABCD/ROMs/psx, in DuckStation's settings
  by hand          duckstation    folders.system_files = /storage/1234-ABCD/BIOS/sony_playstation, in DuckStation's settings
  by hand          duckstation    folders.saves = /storage/emulated/0/Save Files, in DuckStation's settings
  by hand          duckstation    folders.states = /storage/emulated/0/Save States, in DuckStation's settings
  by hand          duckstation    display.aspect = original, in DuckStation's settings
  by hand          duckstation    display.resolution_scale = 3, in DuckStation's settings
  pick             ppsspp         pick /storage/1234-ABCD/ROMs/psp as ppsspp's roms folder
  set              dolphin        Hotkeys.ini              Hotkeys/Device                 (absent) -> 'Android/1/Xbox Wireless Controller'
  set              dolphin        Hotkeys.ini              Hotkeys/General/Emulation Menu (absent) -> '@(`Select`+`Button X`)'
  set              dolphin        Hotkeys.ini              Hotkeys/Save State/Save to Selected Slot (absent) -> '@(`Select`+`Button R1`)'
  set              dolphin        Hotkeys.ini              Hotkeys/Load State/Load from Selected Slot (absent) -> '@(`Select`+`Button L1`)'
  set              dolphin        Hotkeys.ini              Hotkeys/Emulation Speed/Disable Emulation Speed Limit (absent) -> '@(`Select`+`Axis 22+`)'
  set              dolphin        Dolphin.ini              Android/ShowInputOverlay       (absent) -> 'False'
  set              dolphin        GFX.ini                  Settings/AspectRatio           (absent) -> '0'
  set              dolphin        GFX.ini                  Settings/InternalResolution    (absent) -> '3'
  set              dolphin        GCPadNew.ini             GCPad1/Device                  (absent) -> 'Android/1/Xbox Wireless Controller'
  set              dolphin        GCPadNew.ini             GCPad1/Buttons/A               (absent) -> '`Button A`'
  set              dolphin        GCPadNew.ini             GCPad1/Buttons/B               (absent) -> '`Button B`'
  set              dolphin        GCPadNew.ini             GCPad1/Buttons/X               (absent) -> '`Button X`'
  set              dolphin        GCPadNew.ini             GCPad1/Buttons/Y               (absent) -> '`Button Y`'
  set              dolphin        GCPadNew.ini             GCPad1/Buttons/Z               (absent) -> '`Button R1`'
  set              dolphin        GCPadNew.ini             GCPad1/Buttons/Start           (absent) -> '`Start`'
  set              dolphin        GCPadNew.ini             GCPad1/Triggers/L              (absent) -> '`Axis 23+`'
  set              dolphin        GCPadNew.ini             GCPad1/Triggers/L-Analog       (absent) -> '`Axis 23+`'
  set              dolphin        GCPadNew.ini             GCPad1/Triggers/R              (absent) -> '`Axis 22+`'
  set              dolphin        GCPadNew.ini             GCPad1/Triggers/R-Analog       (absent) -> '`Axis 22+`'
  set              dolphin        GCPadNew.ini             GCPad1/D-Pad/Up                (absent) -> '`Axis 16-`'
  set              dolphin        GCPadNew.ini             GCPad1/D-Pad/Down              (absent) -> '`Axis 16+`'
  set              dolphin        GCPadNew.ini             GCPad1/D-Pad/Left              (absent) -> '`Axis 15-`'
  set              dolphin        GCPadNew.ini             GCPad1/D-Pad/Right             (absent) -> '`Axis 15+`'
  set              dolphin        GCPadNew.ini             GCPad1/Main Stick/Up           (absent) -> '`Axis 1-`'
  set              dolphin        GCPadNew.ini             GCPad1/Main Stick/Down         (absent) -> '`Axis 1+`'
  set              dolphin        GCPadNew.ini             GCPad1/Main Stick/Left         (absent) -> '`Axis 0-`'
  set              dolphin        GCPadNew.ini             GCPad1/Main Stick/Right        (absent) -> '`Axis 0+`'
  set              dolphin        GCPadNew.ini             GCPad1/C-Stick/Up              (absent) -> '`Axis 14-`'
  set              dolphin        GCPadNew.ini             GCPad1/C-Stick/Down            (absent) -> '`Axis 14+`'
  set              dolphin        GCPadNew.ini             GCPad1/C-Stick/Left            (absent) -> '`Axis 11-`'
  set              dolphin        GCPadNew.ini             GCPad1/C-Stick/Right           (absent) -> '`Axis 11+`'
  copy             dolphin        1 file /storage/1234-ABCD/BIOS/nintendo_gamecube/USA -> /storage/emulated/0/Android/data/org.dolphinemu.dolphinemu/files/GC/USA   (once copied from your library)
  copy             dolphin        1 file /storage/1234-ABCD/BIOS/nintendo_gamecube/EUR -> /storage/emulated/0/Android/data/org.dolphinemu.dolphinemu/files/GC/EUR   (once copied from your library)
  pick             dolphin        pick /storage/1234-ABCD/ROMs/gc as dolphin's roms folder
  by hand          watermelonds   hotkeys.menu: Settings > Input > Key mapping: Pause = select + west
  by hand          watermelonds   hotkeys.save_state: Settings > Input > Key mapping: Quick Save = select + r1
  by hand          watermelonds   hotkeys.load_state: Settings > Input > Key mapping: Quick Load = select + l1
  by hand          watermelonds   hotkeys.fast_forward: Settings > Input > Key mapping: Fast Forward (Toggle) = select + r2
  by hand          watermelonds   hotkeys.exit: Settings > Input > Key mapping: Exit game = select + start
  by hand          watermelonds   controls.on_screen: Settings > Input > Soft input behaviour = Always invisible
  by hand          watermelonds   display.resolution_scale: Settings > Screens: Internal resolution = 3x native (768x576)
  by hand          watermelonds   controls.layout: Settings > Input > Key mapping, after Clear on each of these rows: A, B, X, Y = A on the south button, B east, X west, Y north
  pick             watermelonds   pick /storage/1234-ABCD/ROMs/nds as watermelonds's roms folder
  pick             watermelonds   pick /storage/emulated/0/Save Files as watermelonds's saves folder; first set use_rom_dir = false in the app
  by hand          watermelonds   set watermelonds's save_state_location to /storage/emulated/0/Save States in the app
  pick             watermelonds   pick /storage/1234-ABCD/BIOS/nintendo_ds as watermelonds's bios folder (Settings > System > Custom BIOS and firmware: DS BIOS directory, with Use custom BIOS and firmware on)
  set              flycast        pad_map                  btn_menu                       (absent) -> '109,99'
  set              flycast        pad_map                  btn_quick_save                 (absent) -> '109,103'
  set              flycast        pad_map                  btn_jump_state                 (absent) -> '109,102'
  set              flycast        pad_map                  btn_fforward                   (absent) -> '109,105'
  set              flycast        pad_map                  btn_escape                     (absent) -> '109,108'
  set              flycast        pad_map                  btn_a                          (absent) -> '96'
  set              flycast        pad_map                  btn_b                          (absent) -> '97'
  set              flycast        pad_map                  btn_x                          (absent) -> '99'
  set              flycast        pad_map                  btn_y                          (absent) -> '100'
  set              flycast        emu.cfg                  config/rend.Resolution         (absent) -> '1440'
  copy             flycast        1 file /storage/1234-ABCD/BIOS/sega_dreamcast -> /storage/emulated/0/Android/data/com.flycast.emulator/files/data   (once copied from your library)
  copy             flycast        1 file /storage/1234-ABCD/BIOS/sega_naomi -> /storage/emulated/0/Android/data/com.flycast.emulator/files/data   (once copied from your library)
  pick             flycast        pick /storage/1234-ABCD/ROMs/dreamcast as flycast's roms folder
  pick             flycast        pick /storage/1234-ABCD/ROMs/naomi as flycast's roms folder
  by hand          hakux          display.resolution_scale: Settings > Graphics: Resolution scale = 3x
  pick             hakux          pick /storage/1234-ABCD/ROMs/xbox as hakux's roms folder
  by hand          armsx2         hotkeys.menu: All Settings > Hotkeys: Menu / Pause = select + west
  by hand          armsx2         hotkeys.save_state: All Settings > Hotkeys: Quick Save State = select + r1
  by hand          armsx2         hotkeys.load_state: All Settings > Hotkeys: Quick Load State = select + l1
  by hand          armsx2         hotkeys.fast_forward: All Settings > Hotkeys: Fast Forward (toggle) = select + r2
  by hand          armsx2         hotkeys.exit: All Settings > Hotkeys: Close Game & Quit = select + start
  by hand          armsx2         hotkeys.show_fps: All Settings > Hotkeys: Cycle Perf Stats (OSD) = select + north
  by hand          armsx2         display.resolution_scale: All Settings > Renderer > Display & Resolution: Upscale = 3x
  pick             armsx2         pick /storage/1234-ABCD/ROMs/ps2 as armsx2's roms folder
  pick             armsx2         pick /storage/1234-ABCD/BIOS/sony_playstation_2 on the BIOS page of ARMSX2's setup
  fetch theme      esde           made-up-es-de from esde's theme list (github.com/someone/made-up-es-de), downloaded to this computer
  copy theme       esde           made-up-es-de -> /storage/emulated/0/ES-DE/themes   (581 B, 4 files; once you have opened esde and it has made es_settings.xml)
  set              esde           es_settings.xml          ScraperRegion                  (absent) -> 'us'   (apps.esde.raw)
  set              esde           es_settings.xml          StartupSystem                  (absent) -> 'snes'   (apps.esde.raw)
  set              esde           es_settings.xml          ScreensaverTimer               (absent) -> '300000'   (apps.esde.raw)
  set              esde           es_settings.xml          InputSwapButtons               (absent) -> 'false'
  set              esde           es_settings.xml          InputTouchOverlay              (absent) -> 'false'
  set              esde           es_settings.xml          ScraperUsernameScreenScraper   (absent) -> (secret)   (accounts.screenscraper)
  set              esde           es_settings.xml          ScraperPasswordScreenScraper   (absent) -> (secret)   (accounts.screenscraper)
  set              esde           es_settings.xml          Theme                          (absent) -> 'made-up-es-de'   (apps.esde.theme)
  set              esde           es_settings.xml          ThemeVariant                   (absent) -> 'list'   (apps.esde.theme)
  pick             esde           pick /storage/1234-ABCD/ROMs as esde's roms folder
  warning          writing settings closes retroarch and dolphin: save any game in progress first
  import           pack v9.0.0 into Obtainium; you tap Continue in its Import apps dialog
                   not sent to this device before
  library          games          17 systems, 276.4 GB -> /storage/1234-ABCD/ROMs   (fits: 115.6 GB spare, keeping 10)
  note             settings.folders.roms is /storage/1234-ABCD/ROMs, from card:ROMs
  note             settings.folders.system_files is /storage/1234-ABCD/BIOS, from card:BIOS
  note             extra-apks/ES-DE_3.5.0.apk is esde (org.es_de.frontend)
  note             no screen facts for this model: nothing that depends on the screen is worked out
  note             retroarch: its own files aren't there yet; its per-core and per-system files follow on a later run
  note             retroarch (cores.virtualjaguar) display.resolution_scale: it has no 3
  note             retroarch (cores.yabasanshiro) display.resolution_scale: it has no 3
  note             retroarch: its files appear on its first run; apply opens it once and closes it
  note             ppsspp display.integer_scale: no key for it
  note             ppsspp keeps its saves in a folder reap can't see
  note             ppsspp keeps its states in a folder reap can't see
  note             ppsspp: its first run asks you to pick its data folder; its settings follow on the next run
  note             dolphin display.integer_scale: no key for it
  note             dolphin keeps its saves in /storage/emulated/0/Android/data/org.dolphinemu.dolphinemu/files/GC
  note             dolphin keeps its saves in /storage/emulated/0/Android/data/org.dolphinemu.dolphinemu/files/Wii
  note             dolphin keeps its states in /storage/emulated/0/Android/data/org.dolphinemu.dolphinemu/files/StateSaves
  note             dolphin: its files appear on its first run; apply opens it once and closes it
  note             watermelonds display.integer_scale: no key for it
  note             watermelonds keeps saves for a game under its ROM folder beside the game; a folder it picks for the rest
  note             flycast controls.on_screen: no key for it
  note             flycast display.integer_scale: no key for it
  note             flycast keeps its saves in /storage/emulated/0/Android/data/com.flycast.emulator/files/data
  note             flycast keeps its states in /storage/emulated/0/Android/data/com.flycast.emulator/files/data
  note             flycast: its system files are copied once it has made /storage/emulated/0/Android/data/com.flycast.emulator/files/data; open flycast once and leave it, then run again
  note             flycast: 1 file in /storage/1234-ABCD/BIOS/sega_dreamcast not copied: flycast doesn't look for it there
  note             hakux controls.on_screen: no key for it
  note             hakux display.integer_scale: no key for it
  note             hakux keeps its saves in a folder reap can't see
  note             hakux keeps its states in a folder reap can't see
  note             armsx2 controls.on_screen: no key for it
  note             armsx2 display.integer_scale: no key for it
  note             armsx2 keeps its saves in /storage/emulated/0/Android/data/com.armsx2/files/memcards
  note             armsx2 keeps its states in /storage/emulated/0/Android/data/com.armsx2/files/sstates
  note             esde display.integer_scale: no key for it
  note             esde display.resolution_scale: no key for it
  note             esde: its own files aren't there yet; its per-core and per-system files follow on a later run
  note             obtainium: your config has a GitHub token for it, which isn't sent: reap can't hand it over yet
  note             library: artwork isn't copied: library.artwork puts it on the card, and esde makes es_settings.xml, which says so, when you first open it: open esde, then run reap apply again
  note             library: `apply` copies the games last; what is yours to do can be done meanwhile
[exit 2]
$ reap apply --yes
  … 210 lines as printed before
NOVA0001:
  ok    retroarch: installed 1.22.2
  ok    duckstation: installed 1.0
  ok    ppsspp: installed v2.0.2
  ok    dolphin: installed 2612
  ok    watermelonds: installed 0.8.1
  ok    flycast: installed v2.7
  ok    hakux: installed 1.3.0
  ok    armsx2: installed 3.0.6
  ok    esde: installed 3.5.0
  ok    obtainium: installed 1.7.6
  ok    granted android.permission.READ_EXTERNAL_STORAGE to com.retroarch.aarch64
  ok    granted android.permission.WRITE_EXTERNAL_STORAGE to com.retroarch.aarch64
  ok    granted MANAGE_EXTERNAL_STORAGE to org.es_de.frontend
  ok    granted REQUEST_INSTALL_PACKAGES to dev.imranr.obtainium
  ok    core a5200 (a5200): installed
  ok    core bluemsx (bluemsx): installed
  ok    core fbneo (fbneo): installed
  ok    core gambatte (gambatte): installed
  ok    core genesis_plus_gx (genesis_plus_gx): installed
  ok    core handy (handy): installed
  ok    core mame2003_plus (mame2003_plus): installed
  ok    core mednafen_ngp (mednafen_ngp): installed
  ok    core mednafen_pce_fast (mednafen_pce_fast): installed
  ok    core mednafen_supergrafx (mednafen_supergrafx): installed
  ok    core mednafen_vb (mednafen_vb): installed
  ok    core mesen (mesen): installed
  ok    core mesen-s (mesen-s): installed
  ok    core mgba (mgba): installed
  ok    core mupen64plus_next (mupen64plus_next_gles3): installed
  ok    core neocd (neocd): installed
  ok    core picodrive (picodrive): installed
  ok    core pokemini (pokemini): installed
  ok    core prosystem (prosystem): installed
  ok    core snes9x (snes9x): installed
  ok    core stella (stella): installed
  ok    core vice_x64sc (vice_x64sc): installed
  ok    core virtualjaguar (virtualjaguar): installed
  ok    core yabasanshiro (yabasanshiro): installed
  the system files copy starts now: 16.0 MB. Ctrl-C stops it; the next apply goes on from there
asking your copy tool what is left of the system files, which can take minutes
  ok    library: system files for 14 systems copied in 0 s
  ok    controller mode: system flip_button_layout = 1
  ok    retroarch: its per-core and per-system files follow on the next run; run reap again
  ok    retroarch: wrote 17 keys in retroarch.cfg
  ok    retroarch: copied 2 files from /storage/1234-ABCD/BIOS/cbs_colecovision to /storage/emulated/0/RetroArch/system
  ok    retroarch: copied 1 file from /storage/1234-ABCD/BIOS/nec_turbografx_cd to /storage/emulated/0/RetroArch/system
  ok    retroarch: copied 1 file from /storage/1234-ABCD/BIOS/nintendo_famicom_disk_system to /storage/emulated/0/RetroArch/system
  ok    retroarch: copied 1 file from /storage/1234-ABCD/BIOS/nintendo_super_game_boy to /storage/emulated/0/RetroArch/system
  ok    retroarch: copied 2 files from /storage/1234-ABCD/BIOS/sega_cd to /storage/emulated/0/RetroArch/system
  ok    retroarch: copied 1 file from /storage/1234-ABCD/BIOS/sega_saturn to /storage/emulated/0/RetroArch/system
  ok    retroarch: copied 1 file from /storage/1234-ABCD/BIOS/snk_neo_geo to /storage/emulated/0/RetroArch/system/fbneo
  ok    retroarch: copied 1 file from /storage/1234-ABCD/BIOS/snk_neo_geo_cd to /storage/emulated/0/RetroArch/system/neocd
  ok    duckstation: hotkeys.modifier = select, in DuckStation's settings
  ok    duckstation: hotkeys.menu = west, in DuckStation's settings
  ok    duckstation: hotkeys.save_state = r1, in DuckStation's settings
  ok    duckstation: hotkeys.load_state = l1, in DuckStation's settings
  ok    duckstation: hotkeys.fast_forward = r2, in DuckStation's settings
  ok    duckstation: hotkeys.exit = start, in DuckStation's settings
  ok    duckstation: hotkeys.show_fps = north, in DuckStation's settings
  ok    duckstation: controls.layout = xbox, in DuckStation's settings
  ok    duckstation: controls.on_screen = hidden, in DuckStation's settings
  ok    duckstation: folders.roms = /storage/1234-ABCD/ROMs/psx, in DuckStation's settings
  ok    duckstation: folders.system_files = /storage/1234-ABCD/BIOS/sony_playstation, in DuckStation's settings
  ok    duckstation: folders.saves = /storage/emulated/0/Save Files, in DuckStation's settings
  ok    duckstation: folders.states = /storage/emulated/0/Save States, in DuckStation's settings
  ok    duckstation: display.aspect = original, in DuckStation's settings
  ok    duckstation: display.resolution_scale = 3, in DuckStation's settings
  ok    ppsspp: its first run asks you to pick its data folder; its settings follow on the next run
  ok    ppsspp: pick /storage/1234-ABCD/ROMs/psp as ppsspp's roms folder
  ok    dolphin: wrote 5 keys in Hotkeys.ini
  ok    dolphin: wrote 1 key in Dolphin.ini
  ok    dolphin: wrote 2 keys in GFX.ini
  ok    dolphin: wrote 23 keys in GCPadNew.ini
  ok    dolphin: copied 1 file from /storage/1234-ABCD/BIOS/nintendo_gamecube/USA to /storage/emulated/0/Android/data/org.dolphinemu.dolphinemu/files/GC/USA
  ok    dolphin: copied 1 file from /storage/1234-ABCD/BIOS/nintendo_gamecube/EUR to /storage/emulated/0/Android/data/org.dolphinemu.dolphinemu/files/GC/EUR
  ok    dolphin: pick /storage/1234-ABCD/ROMs/gc as dolphin's roms folder
  ok    watermelonds: hotkeys.menu: Settings > Input > Key mapping: Pause = select + west
  ok    watermelonds: hotkeys.save_state: Settings > Input > Key mapping: Quick Save = select + r1
  ok    watermelonds: hotkeys.load_state: Settings > Input > Key mapping: Quick Load = select + l1
  ok    watermelonds: hotkeys.fast_forward: Settings > Input > Key mapping: Fast Forward (Toggle) = select + r2
  ok    watermelonds: hotkeys.exit: Settings > Input > Key mapping: Exit game = select + start
  ok    watermelonds: controls.on_screen: Settings > Input > Soft input behaviour = Always invisible
  ok    watermelonds: display.resolution_scale: Settings > Screens: Internal resolution = 3x native (768x576)
  ok    watermelonds: controls.layout: Settings > Input > Key mapping, after Clear on each of these rows: A, B, X, Y = A on the south button, B east, X west, Y north
  ok    watermelonds: pick /storage/1234-ABCD/ROMs/nds as watermelonds's roms folder
  ok    watermelonds: pick /storage/emulated/0/Save Files as watermelonds's saves folder; first set use_rom_dir = false in the app
  ok    watermelonds: set watermelonds's save_state_location to /storage/emulated/0/Save States in the app
  ok    watermelonds: pick /storage/1234-ABCD/BIOS/nintendo_ds as watermelonds's bios folder (Settings > System > Custom BIOS and firmware: DS BIOS directory, with Use custom BIOS and firmware on)
  ok    flycast: pad_map doesn't exist yet; open flycast once, press any button on the pad and leave it, then run again
  ok    flycast: emu.cfg doesn't exist yet; open flycast once and leave it, then run again
  ok    flycast: /storage/emulated/0/Android/data/com.flycast.emulator/files/data isn't there yet; open flycast once and leave it, then run again
  ok    flycast: pick /storage/1234-ABCD/ROMs/dreamcast as flycast's roms folder
  ok    flycast: pick /storage/1234-ABCD/ROMs/naomi as flycast's roms folder
  ok    hakux: display.resolution_scale: Settings > Graphics: Resolution scale = 3x
  ok    hakux: pick /storage/1234-ABCD/ROMs/xbox as hakux's roms folder
  ok    armsx2: hotkeys.menu: All Settings > Hotkeys: Menu / Pause = select + west
  ok    armsx2: hotkeys.save_state: All Settings > Hotkeys: Quick Save State = select + r1
  ok    armsx2: hotkeys.load_state: All Settings > Hotkeys: Quick Load State = select + l1
  ok    armsx2: hotkeys.fast_forward: All Settings > Hotkeys: Fast Forward (toggle) = select + r2
  ok    armsx2: hotkeys.exit: All Settings > Hotkeys: Close Game & Quit = select + start
  ok    armsx2: hotkeys.show_fps: All Settings > Hotkeys: Cycle Perf Stats (OSD) = select + north
  ok    armsx2: display.resolution_scale: All Settings > Renderer > Display & Resolution: Upscale = 3x
  ok    armsx2: pick /storage/1234-ABCD/ROMs/ps2 as armsx2's roms folder
  ok    armsx2: pick /storage/1234-ABCD/BIOS/sony_playstation_2 on the BIOS page of ARMSX2's setup
  ok    esde: made-up-es-de is copied once you have opened esde and it has made es_settings.xml; do that, then run again
  ok    esde: es_settings.xml doesn't exist yet; open esde once and leave it, then run again
  ok    esde: pick /storage/1234-ABCD/ROMs as esde's roms folder
NOVA0001: waiting up to a minute for you to tap Continue in its Import apps dialog
  ok    sent pack v9.0.0 to Obtainium. Tap Continue in its Import apps dialog; reap can't check that you did: it has no app list where reap looks
  the games copy starts now: 276.4 GB. What is listed above is yours to do meanwhile. Ctrl-C stops it; the next apply goes on from there
asking your copy tool what is left of the games, which can take minutes
  ok    library: games for 17 systems copied in 0 s
  `reap by-hand` lists what is yours to do, at any time
[exit 2]
LEAKS []
-- by-hand, then you open each app, make the picks and tap Continue
$ reap plan
  … 3 lines as printed before
  unchanged        retroarch      com.retroarch.aarch64              1763607214 -> 1763607214 (1.22.2)  from https://buildbot.libretro.com/stable/1.22.2/android/RetroArch_aarch64.apk
  unchanged        duckstation    com.github.stenzek.duckstation     100 -> 100 (1.0)  from https://duckstation-mirror.rmacias.workers.dev/duckstation-android.apk
  unchanged        ppsspp         org.ppsspp.ppsspp                  100 -> 100 (v2.0.2)  from https://www.ppsspp.org/files/2_0_2/ppsspp.apk
  unchanged        dolphin        org.dolphinemu.dolphinemu          100 -> 100 (2612)  from https://dl.dolphin-emu.org/releases/2612/dolphin-2612.apk
  unchanged        watermelonds   me.magnum.melondualds              100 -> 100 (0.8.1)  from https://github.com/SapphireRhodonite/WatermelonDS/releases/download/v1/watermelonds-arm64-v8a.apk
  unchanged        flycast        com.flycast.emulator               100 -> 100 (v2.7)  from https://github.com/flyinghead/flycast/releases/download/v1/flycast-arm64-v8a.apk
  unchanged        hakux          com.rfandango.haku_x               100 -> 100 (1.3.0)  from https://github.com/rfandango/hakuX/releases/download/v1/hakux-arm64-v8a.apk
  unchanged        armsx2         com.armsx2                         100 -> 100 (3.0.6)  from https://github.com/ARMSX2/ARMSX2/releases/download/v1/armsx2-arm64-v8a.apk
  unchanged        esde           org.es_de.frontend                 100 -> 100 (3.5.0)  from extra-apks/ES-DE_3.5.0.apk
  unchanged        obtainium      dev.imranr.obtainium               100 -> 100 (1.7.6)  from https://github.com/ImranR98/Obtainium/releases/download/v1/obtainium-arm64-v8a.apk
  unchanged core   a5200          a5200
  unchanged core   bluemsx        bluemsx
  unchanged core   fbneo          fbneo
  unchanged core   gambatte       gambatte
  unchanged core   genesis_plus_gx genesis_plus_gx
  unchanged core   handy          handy
  unchanged core   mame2003_plus  mame2003_plus
  unchanged core   mednafen_ngp   mednafen_ngp
  unchanged core   mednafen_pce_fast mednafen_pce_fast
  unchanged core   mednafen_supergrafx mednafen_supergrafx
  unchanged core   mednafen_vb    mednafen_vb
  unchanged core   mesen          mesen
  unchanged core   mesen-s        mesen-s
  unchanged core   mgba           mgba
  unchanged core   mupen64plus_next mupen64plus_next_gles3
  unchanged core   neocd          neocd
  unchanged core   picodrive      picodrive
  unchanged core   pokemini       pokemini
  unchanged core   prosystem      prosystem
  unchanged core   snes9x         snes9x
  unchanged core   stella         stella
  unchanged core   vice_x64sc     vice_x64sc
  unchanged core   virtualjaguar  virtualjaguar
  unchanged core   yabasanshiro   yabasanshiro
  set              retroarch      FinalBurn Neo/fbneo.cfg  video_shader_enable            (absent) -> 'true'
  set              retroarch      Gambatte/gb.cfg          video_shader_enable            (absent) -> 'true'
  set              retroarch      Genesis Plus GX/segacd.cfg video_shader_enable            (absent) -> 'true'
  set              retroarch      Genesis Plus GX/gamegear.cfg video_shader_enable            (absent) -> 'true'
  set              retroarch      Genesis Plus GX/genesis.cfg video_shader_enable            (absent) -> 'true'
  set              retroarch      Genesis Plus GX/mastersystem.cfg video_shader_enable            (absent) -> 'true'
  set              retroarch      MAME 2003-Plus/arcade.cfg video_shader_enable            (absent) -> 'true'
  set              retroarch      Beetle NeoPop/ngpc.cfg   video_shader_enable            (absent) -> 'true'
  set              retroarch      Beetle PCE Fast/tg16.cfg video_shader_enable            (absent) -> 'true'
  set              retroarch      Beetle PCE Fast/tg-cd.cfg video_shader_enable            (absent) -> 'true'
  set              retroarch      Mesen/nes.cfg            video_shader_enable            (absent) -> 'true'
  set              retroarch      NeoCD/neogeocd.cfg       video_shader_enable            (absent) -> 'true'
  set              retroarch      PicoDrive/sega32x.cfg    video_shader_enable            (absent) -> 'true'
  set              retroarch      Snes9x/Snes9x.cfg        input_player1_a_btn            (absent) -> '97'
  set              retroarch      Snes9x/Snes9x.cfg        input_player1_b_btn            (absent) -> '96'
  set              retroarch      Snes9x/Snes9x.cfg        input_player1_x_btn            (absent) -> '100'
  set              retroarch      Snes9x/Snes9x.cfg        input_player1_y_btn            (absent) -> '99'
  set              retroarch      Snes9x/snes.cfg          video_shader_enable            (absent) -> 'true'
  set              retroarch      Gambatte/Gambatte.opt (new) gambatte_gb_colorization       (absent) -> 'internal'
  set              retroarch      Gambatte/Gambatte.opt (new) gambatte_gb_internal_palette   (absent) -> 'GB - Pocket'
  set              retroarch      Genesis Plus GX/gamegear.opt (new) genesis_plus_gx_overscan       (absent) -> 'full'   (for the games directly in /storage/1234-ABCD/ROMs/gamegear)
  set              retroarch      Mupen64Plus-Next/Mupen64Plus-Next.opt (new) mupen64plus-43screensize       (absent) -> '960x720'
  set              retroarch      VICE x64sc/c64.opt (new) vice_mapper_x                  (absent) -> 'RETROK_RETURN'   (for the games directly in /storage/1234-ABCD/ROMs/c64)
  set              retroarch      FinalBurn Neo/fbneo.slangp shader                         (absent) -> 'crt'   (sat 1.05, warpY 0)
  set              retroarch      Gambatte/gb.slangp       shader                         (absent) -> 'game-boy'   (BACKGROUND_INTENSITY 0.8, DARKEN_COLOUR 0.25, DARKEN_GRID 0.15, GRID_INTENSITY 0.9)
  set              retroarch      Genesis Plus GX/segacd.slangp shader                         (absent) -> 'crt'   (sat 1.05, warpY 0)
  set              retroarch      Genesis Plus GX/gamegear.slangp shader                         (absent) -> 'lcd-grid'
  set              retroarch      Genesis Plus GX/genesis.slangp shader                         (absent) -> 'crt'   (sat 1.05, warpY 0)
  set              retroarch      Genesis Plus GX/mastersystem.slangp shader                         (absent) -> 'crt'   (sat 1.05, warpY 0)
  set              retroarch      MAME 2003-Plus/arcade.slangp shader                         (absent) -> 'crt'   (sat 1.05, warpY 0)
  set              retroarch      Beetle NeoPop/ngpc.slangp shader                         (absent) -> 'lcd-grid'
  set              retroarch      Beetle PCE Fast/tg16.slangp shader                         (absent) -> 'crt'   (sat 1.05, warpY 0)
  set              retroarch      Beetle PCE Fast/tg-cd.slangp shader                         (absent) -> 'crt'   (sat 1.05, warpY 0)
  set              retroarch      Mesen/nes.slangp         shader                         (absent) -> 'crt'   (sat 1.05, warpY 0)
  set              retroarch      NeoCD/neogeocd.slangp    shader                         (absent) -> 'crt'   (sat 1.05, warpY 0)
  set              retroarch      PicoDrive/sega32x.slangp shader                         (absent) -> 'crt'   (sat 1.05, warpY 0)
  set              retroarch      Snes9x/snes.slangp       shader                         (absent) -> 'crt'   (sat 1.05, warpY 0)
  … 15 lines as printed before
  copy             flycast        1 file /storage/1234-ABCD/BIOS/sega_dreamcast -> /storage/emulated/0/Android/data/com.flycast.emulator/files/data
  copy             flycast        1 file /storage/1234-ABCD/BIOS/sega_naomi -> /storage/emulated/0/Android/data/com.flycast.emulator/files/data
  … 16 lines as printed before
  warning          writing settings closes retroarch: save any game in progress first
  … 6 lines as printed before
  note             retroarch: VICE x64sc/c64.opt vice_mapper_x: reap can't check this value; the core makes its list when it runs
  note             retroarch: its shaders are in its own storage, where reap can't look; its record says it unpacked build 1763607214's
  … 26 lines as printed before
  problem          ppsspp: controls.ini is nowhere reap can see (looked in /storage/emulated/0/Android/data/org.ppsspp.ppsspp/files); set apps.ppsspp.data_folder to where its data is
  problem          ppsspp: ppsspp.ini is nowhere reap can see (looked in /storage/emulated/0/Android/data/org.ppsspp.ppsspp/files); set apps.ppsspp.data_folder to where its data is
  note             obtainium import: pack v9.0.0 was sent on 2027-01-01, and reap can't see whether it arrived: it has no app list where reap looks
  … 2 lines as printed before
  note             32 things for you to do were listed before, and reap can't see whether they are done: `reap by-hand` lists them
[exit 1]
$ reap by-hand
  … 2 lines as printed before
NOVA0001 (Moorechip Retroid Pocket Nova): 47 things for you to do
something failed in this device's plan, so an app may be missing here: `reap plan` says what
`reap apply` still has changes of its own to make
settings.folders.roms is /storage/1234-ABCD/ROMs, from card:ROMs
settings.folders.system_files is /storage/1234-ABCD/BIOS, from card:BIOS
duckstation
  check  hotkeys.modifier = select, in DuckStation's settings
  check  hotkeys.menu = west, in DuckStation's settings
  check  hotkeys.save_state = r1, in DuckStation's settings
  check  hotkeys.load_state = l1, in DuckStation's settings
  check  hotkeys.fast_forward = r2, in DuckStation's settings
  check  hotkeys.exit = start, in DuckStation's settings
  check  hotkeys.show_fps = north, in DuckStation's settings
  check  controls.layout = xbox, in DuckStation's settings
  check  controls.on_screen = hidden, in DuckStation's settings
  check  folders.roms = /storage/1234-ABCD/ROMs/psx, in DuckStation's settings
  check  folders.system_files = /storage/1234-ABCD/BIOS/sony_playstation, in DuckStation's settings
  check  folders.saves = /storage/emulated/0/Save Files, in DuckStation's settings
  check  folders.states = /storage/emulated/0/Save States, in DuckStation's settings
  check  display.aspect = original, in DuckStation's settings
  check  display.resolution_scale = 3, in DuckStation's settings
ppsspp
  to do  open ppsspp and pick its data folder, if it asks for one, then run reap apply
  to do  pick /storage/1234-ABCD/ROMs/psp as ppsspp's roms folder
dolphin
  to do  pick /storage/1234-ABCD/ROMs/gc as dolphin's roms folder
watermelonds
  to do  pick /storage/1234-ABCD/ROMs/nds as watermelonds's roms folder
  to do  pick /storage/emulated/0/Save Files as watermelonds's saves folder; first set use_rom_dir = false in the app
  to do  pick /storage/1234-ABCD/BIOS/nintendo_ds as watermelonds's bios folder (Settings > System > Custom BIOS and firmware: DS BIOS directory, with Use custom BIOS and firmware on)
  check  hotkeys.menu: Settings > Input > Key mapping: Pause = select + west
  check  hotkeys.save_state: Settings > Input > Key mapping: Quick Save = select + r1
  check  hotkeys.load_state: Settings > Input > Key mapping: Quick Load = select + l1
  check  hotkeys.fast_forward: Settings > Input > Key mapping: Fast Forward (Toggle) = select + r2
  check  hotkeys.exit: Settings > Input > Key mapping: Exit game = select + start
  check  controls.on_screen: Settings > Input > Soft input behaviour = Always invisible
  check  display.resolution_scale: Settings > Screens: Internal resolution = 3x native (768x576)
  check  controls.layout: Settings > Input > Key mapping, after Clear on each of these rows: A, B, X, Y = A on the south button, B east, X west, Y north
  check  set watermelonds's save_state_location to /storage/emulated/0/Save States in the app
flycast
  to do  open flycast once, press any button on the pad and leave it, then run reap apply
  to do  pick /storage/1234-ABCD/ROMs/dreamcast as flycast's roms folder
  to do  pick /storage/1234-ABCD/ROMs/naomi as flycast's roms folder
hakux
  to do  pick /storage/1234-ABCD/ROMs/xbox as hakux's roms folder
  check  display.resolution_scale: Settings > Graphics: Resolution scale = 3x
armsx2
  to do  pick /storage/1234-ABCD/ROMs/ps2 as armsx2's roms folder
  to do  pick /storage/1234-ABCD/BIOS/sony_playstation_2 on the BIOS page of ARMSX2's setup
  check  hotkeys.menu: All Settings > Hotkeys: Menu / Pause = select + west
  check  hotkeys.save_state: All Settings > Hotkeys: Quick Save State = select + r1
  check  hotkeys.load_state: All Settings > Hotkeys: Quick Load State = select + l1
  check  hotkeys.fast_forward: All Settings > Hotkeys: Fast Forward (toggle) = select + r2
  check  hotkeys.exit: All Settings > Hotkeys: Close Game & Quit = select + start
  check  hotkeys.show_fps: All Settings > Hotkeys: Cycle Perf Stats (OSD) = select + north
  check  display.resolution_scale: All Settings > Renderer > Display & Resolution: Upscale = 3x
esde
  to do  open esde once and leave it, then run reap apply
  to do  pick /storage/1234-ABCD/ROMs as esde's roms folder
obtainium
  check  tap Continue in its Import apps dialog, if you haven't (pack v9.0.0, sent 2027-01-01); reap apply --reimport opens it again
to do: reap can see it isn't done yet
check: reap can't see whether it's done
north, east, south and west are the four face buttons, by where they sit
[exit 1]
$ reap by-hand
[exit 1]
   picked: ppsspp /storage/1234-ABCD/ROMs/psp
   picked: dolphin /storage/1234-ABCD/ROMs/gc
   picked: watermelonds /storage/1234-ABCD/ROMs/nds
   picked: watermelonds /storage/emulated/0/Save Files
   picked: watermelonds /storage/1234-ABCD/BIOS/nintendo_ds
   picked: flycast /storage/1234-ABCD/ROMs/dreamcast
   picked: flycast /storage/1234-ABCD/ROMs/naomi
   picked: hakux /storage/1234-ABCD/ROMs/xbox
   picked: armsx2 /storage/1234-ABCD/ROMs/ps2
   picked: esde /storage/1234-ABCD/ROMs
$ reap apply --yes
  … 1 line as printed before
asking your copy tool about the games and artwork: it lists your library and the device, which can take minutes
  … 72 lines as printed before
  set              ppsspp         controls.ini             ControlMapping/Pause           (absent) -> '10-109:10-99'
  set              ppsspp         controls.ini             ControlMapping/Save State      (absent) -> '10-109:10-103'
  set              ppsspp         controls.ini             ControlMapping/Load State      (absent) -> '10-109:10-102'
  set              ppsspp         controls.ini             ControlMapping/Fast-forward    (absent) -> '10-109:10-105'
  set              ppsspp         controls.ini             ControlMapping/Exit App        (absent) -> '10-109:10-108'
  set              ppsspp         controls.ini             ControlMapping/Cross           (absent) -> '10-96'
  set              ppsspp         controls.ini             ControlMapping/Circle          (absent) -> '10-97'
  set              ppsspp         controls.ini             ControlMapping/Square          (absent) -> '10-99'
  set              ppsspp         controls.ini             ControlMapping/Triangle        (absent) -> '10-100'
  set              ppsspp         ppsspp.ini               Control/ShowTouchControls      (absent) -> 'False'
  set              ppsspp         ppsspp.ini               Graphics/InternalResolution    (absent) -> '3'
  set              flycast        pad_map                  btn_menu                       '109' -> '109,99'
  … 4 lines as printed before
  set              flycast        emu.cfg                  config/rend.Resolution         '480' -> '1440'
  … 2 lines as printed before
  by hand          armsx2         display.resolution_scale: All Settings > Renderer > Display & Resolution: Upscale = 3x (it has Native)
  … 1 line as printed before
  copy theme       esde           made-up-es-de -> /storage/emulated/0/ES-DE/themes   (581 B, 4 files)
  set              esde           es_settings.xml          ScraperRegion                  'eu' -> 'us'   (apps.esde.raw)
  set              esde           es_settings.xml          StartupSystem                  '' -> 'snes'   (apps.esde.raw)
  set              esde           es_settings.xml          InputTouchOverlay              'true' -> 'false'
  set              esde           es_settings.xml          ScraperUsernameScreenScraper   (empty) -> (secret)   (accounts.screenscraper)
  set              esde           es_settings.xml          ScraperPasswordScreenScraper   (empty) -> (secret)   (accounts.screenscraper)
  set              esde           es_settings.xml          Theme                          'linear-es-de' -> 'made-up-es-de'   (apps.esde.theme)
  set              esde           es_settings.xml          ThemeVariant                   '' -> 'list'   (apps.esde.theme)
  set              esde           arcade/gamelist.xml      alternativeEmulator/label      (absent) -> 'MAME 2003-Plus'
  set              esde           xbox/gamelist.xml        alternativeEmulator/label      (absent) -> 'hakuX (Standalone)'
  set              esde           tg16/gamelist.xml        alternativeEmulator/label      (absent) -> 'Beetle PCE FAST'
  set              esde           tg-cd/gamelist.xml       alternativeEmulator/label      (absent) -> 'Beetle PCE FAST'
  set              esde           nds/gamelist.xml         alternativeEmulator/label      (absent) -> 'WatermelonDS (Standalone)'
  set              esde           gc/gamelist.xml          alternativeEmulator/label      (absent) -> 'Dolphin (Standalone)'
  set              esde           dreamcast/gamelist.xml   alternativeEmulator/label      (absent) -> 'Flycast (Standalone)'
  set              esde           naomi/gamelist.xml       alternativeEmulator/label      (absent) -> 'Flycast (Standalone)'
  set              esde           saturn/gamelist.xml      alternativeEmulator/label      (absent) -> 'YabaSanshiro'
  set              esde           ps2/gamelist.xml         alternativeEmulator/label      (absent) -> 'ARMSX2 (Standalone)'
  set              esde           psp/gamelist.xml         alternativeEmulator/label      (absent) -> 'PPSSPP (Standalone)'
  set              esde           psx/gamelist.xml         alternativeEmulator/label      (absent) -> 'DuckStation (Standalone)'
  record           esde           es_settings.xml          ScreensaverTimer   (as wanted already; reap records it)
  warning          writing settings closes retroarch, ppsspp, flycast and esde: save any game in progress first
  set              esde           es_settings.xml          MediaDirectory                 '' -> '/storage/1234-ABCD/ES-DE/downloaded_media'   (library.artwork)
  library          artwork        17 systems, 3.3 GB -> /storage/1234-ABCD/ES-DE/downloaded_media   (fits: 388.7 GB spare, keeping 10)
  … 9 lines as printed before
  note             ppsspp keeps its saves in /storage/emulated/0/PPSSPP/PSP/SAVEDATA
  note             ppsspp keeps its states in /storage/emulated/0/PPSSPP/PSP/PPSSPP_STATE
  … 5 lines as printed before
  note             watermelonds keeps saves for a game under its ROM folder beside the game; /storage/emulated/0/Save Files for the rest
  … 16 lines as printed before
  note             library: `apply` copies the artwork last; what is yours to do can be done meanwhile
  note             31 things for you to do were listed before, and reap can't see whether they are done: `reap by-hand` lists them
  … 1 line as printed before
copying the theme made-up-es-de (581 B) to the device, which can take minutes
  ok    retroarch: wrote 1 key in FinalBurn Neo/fbneo.cfg
  ok    retroarch: wrote 1 key in Gambatte/gb.cfg
  ok    retroarch: wrote 1 key in Genesis Plus GX/segacd.cfg
  ok    retroarch: wrote 1 key in Genesis Plus GX/gamegear.cfg
  ok    retroarch: wrote 1 key in Genesis Plus GX/genesis.cfg
  ok    retroarch: wrote 1 key in Genesis Plus GX/mastersystem.cfg
  ok    retroarch: wrote 1 key in MAME 2003-Plus/arcade.cfg
  ok    retroarch: wrote 1 key in Beetle NeoPop/ngpc.cfg
  ok    retroarch: wrote 1 key in Beetle PCE Fast/tg16.cfg
  ok    retroarch: wrote 1 key in Beetle PCE Fast/tg-cd.cfg
  ok    retroarch: wrote 1 key in Mesen/nes.cfg
  ok    retroarch: wrote 1 key in NeoCD/neogeocd.cfg
  ok    retroarch: wrote 1 key in PicoDrive/sega32x.cfg
  ok    retroarch: wrote 4 keys in Snes9x/Snes9x.cfg
  ok    retroarch: wrote 1 key in Snes9x/snes.cfg
  ok    retroarch: wrote 2 keys in Gambatte/Gambatte.opt
  ok    retroarch: wrote 1 key in Genesis Plus GX/gamegear.opt
  ok    retroarch: wrote 1 key in Mupen64Plus-Next/Mupen64Plus-Next.opt
  ok    retroarch: wrote 1 key in VICE x64sc/c64.opt
  ok    retroarch: wrote FinalBurn Neo/fbneo.slangp
  ok    retroarch: wrote Gambatte/gb.slangp
  ok    retroarch: wrote Genesis Plus GX/segacd.slangp
  ok    retroarch: wrote Genesis Plus GX/gamegear.slangp
  ok    retroarch: wrote Genesis Plus GX/genesis.slangp
  ok    retroarch: wrote Genesis Plus GX/mastersystem.slangp
  ok    retroarch: wrote MAME 2003-Plus/arcade.slangp
  ok    retroarch: wrote Beetle NeoPop/ngpc.slangp
  ok    retroarch: wrote Beetle PCE Fast/tg16.slangp
  ok    retroarch: wrote Beetle PCE Fast/tg-cd.slangp
  ok    retroarch: wrote Mesen/nes.slangp
  ok    retroarch: wrote NeoCD/neogeocd.slangp
  ok    retroarch: wrote PicoDrive/sega32x.slangp
  ok    retroarch: wrote Snes9x/snes.slangp
  ok    ppsspp: wrote 9 keys in controls.ini
  ok    ppsspp: wrote 2 keys in ppsspp.ini
  ok    flycast: wrote 5 keys in pad_map
  ok    flycast: wrote 1 key in emu.cfg
  ok    flycast: copied 1 file from /storage/1234-ABCD/BIOS/sega_dreamcast to /storage/emulated/0/Android/data/com.flycast.emulator/files/data
  ok    flycast: copied 1 file from /storage/1234-ABCD/BIOS/sega_naomi to /storage/emulated/0/Android/data/com.flycast.emulator/files/data
  … 2 lines as printed before
  ok    esde: copied made-up-es-de to /storage/emulated/0/ES-DE/themes
  ok    esde: wrote 7 keys in es_settings.xml
  ok    esde: wrote 1 key in arcade/gamelist.xml
  ok    esde: wrote 1 key in xbox/gamelist.xml
  ok    esde: wrote 1 key in tg16/gamelist.xml
  ok    esde: wrote 1 key in tg-cd/gamelist.xml
  ok    esde: wrote 1 key in nds/gamelist.xml
  ok    esde: wrote 1 key in gc/gamelist.xml
  ok    esde: wrote 1 key in dreamcast/gamelist.xml
  ok    esde: wrote 1 key in naomi/gamelist.xml
  ok    esde: wrote 1 key in saturn/gamelist.xml
  ok    esde: wrote 1 key in ps2/gamelist.xml
  ok    esde: wrote 1 key in psp/gamelist.xml
  ok    esde: wrote 1 key in psx/gamelist.xml
  ok    esde: 1 key of es_settings.xml on record
  ok    esde: wrote 1 key in es_settings.xml
  the artwork copy starts now: 3.3 GB. What is listed above is yours to do meanwhile. Ctrl-C stops it; the next apply goes on from there
asking your copy tool what is left of the artwork, which can take minutes
  ok    library: artwork for 17 systems copied in 0 s
  … 1 line as printed before
[exit 2]
$ reap plan
  … 71 lines as printed before
[exit 2]
$ reap by-hand
  … 2 lines as printed before
NOVA0001 (Moorechip Retroid Pocket Nova): 33 things for you to do
  … 31 lines as printed before
  to do  display.resolution_scale: All Settings > Renderer > Display & Resolution: Upscale = 3x (it has Native)
  … 10 lines as printed before
[exit 0]
-- once more
$ reap apply --yes
  … 75 lines as printed before
[exit 2]
$ reap plan
  … 71 lines as printed before
[exit 2]
LEAKS ['zqUSER: device /storage/emulated/0/ES-DE/settings/es_settings.xml', 'zqPASS: device /storage/emulated/0/ES-DE/settings/es_settings.xml']
```

## A device in use

```
-- a Nova in use: RetroArch, Dolphin, PPSSPP, ES-DE and Obtainium opened and set up by hand; another theme and account in ES-DE; shaders and options set in RetroArch
$ reap plan
  … 41 lines as printed before
  set              retroarch      retroarch.cfg            quit_press_twice               'true' -> 'false'   (apps.retroarch.raw)
  … 19 lines as printed before
  set              retroarch      Gambatte/Gambatte.opt    gambatte_gb_internal_palette   'GB - DMG' -> 'GB - Pocket'
  set              retroarch      Genesis Plus GX/gamegear.opt (new) genesis_plus_gx_overscan       'disabled' -> 'full'   (starts as Genesis Plus GX.opt; for the games directly in /storage/1234-ABCD/ROMs/gamegear)
  set              retroarch      Mupen64Plus-Next/Mupen64Plus-Next.opt mupen64plus-43screensize       '1280x960' -> '960x720'
  … 2 lines as printed before
  warning          retroarch      2 items in /storage/emulated/0/RetroArch/saves won't be seen after the change; `reap apply --move-files` moves them
  … 40 lines as printed before
  set              dolphin        Dolphin.ini              Android/ShowInputOverlay       'True' -> 'False'
  set              dolphin        GFX.ini                  Settings/InternalResolution    '1' -> '3'
  set              dolphin        GCPadNew.ini             GCPad1/Triggers/L              '`Axis 17+`' -> '`Axis 23+`'
  set              dolphin        GCPadNew.ini             GCPad1/Triggers/L-Analog       '`Axis 17+`' -> '`Axis 23+`'
  set              dolphin        GCPadNew.ini             GCPad1/Triggers/R              '`Axis 18+`' -> '`Axis 22+`'
  set              dolphin        GCPadNew.ini             GCPad1/Triggers/R-Analog       '`Axis 18+`' -> '`Axis 22+`'
  … 42 lines as printed before
  set              esde           es_settings.xml          ScraperRegion                  'jp' -> 'us'   (apps.esde.raw)
  … 2 lines as printed before
  set              esde           es_settings.xml          ScraperUsernameScreenScraper   (another) -> (secret)   (accounts.screenscraper)
  set              esde           es_settings.xml          ScraperPasswordScreenScraper   (another) -> (secret)   (accounts.screenscraper)
  set              esde           es_settings.xml          Theme                          'my-own-theme' -> 'made-up-es-de'   (apps.esde.theme)
  set              esde           es_settings.xml          ThemeVariant                   'big' -> 'list'   (apps.esde.theme)
  … 13 lines as printed before
  warning          writing settings closes retroarch, ppsspp, dolphin and esde: save any game in progress first
  … 1 line as printed before
  warning          esde           1 item in /storage/emulated/0/ES-DE/downloaded_media won't be seen after the change; reap never moves artwork
  … 2 lines as printed before
  library          games          16 systems, 174.4 GB -> /storage/1234-ABCD/ROMs   (fits: 217.6 GB spare, keeping 10)
  library          artwork        16 systems, 2.3 GB -> /storage/1234-ABCD/ES-DE/downloaded_media   (fits: 215.3 GB spare, keeping 10)
  … 7 lines as printed before
  note             retroarch: Snes9x/snes.slangp isn't one reap wrote (it loads crt/crt-royale; your config gives crt); reap leaves it
  note             retroarch: your own shader global.slangp (handheld/lcd-grid-v2) stays for arcade_finalburnneo, nintendo_game_boy, sega_cd, sega_game_gear, sega_genesis, arcade_mame2003plus, snk_neo_geo_pocket_color, nec_turbografx_16, nec_turbografx_cd, nintendo_nes, snk_neo_geo_cd and sega_32x; the built-in look isn't written there. To get it, set display.shader there in your config, or remove yours in the app
  … 27 lines as printed before
  note             library: `apply` copies the games and artwork last; what is yours to do can be done meanwhile
[exit 2]
$ reap apply --yes
  … 252 lines as printed before
  ok    retroarch: wrote 16 keys in retroarch.cfg
  … 1 line as printed before
  ok    retroarch: wrote 1 key in Gambatte/Gambatte.opt
  … 32 lines as printed before
  ok    dolphin: wrote 1 key in GFX.ini
  ok    dolphin: wrote 4 keys in GCPadNew.ini
  … 48 lines as printed before
  ok    sent pack v9.0.0 to Obtainium, but it isn't in its app list yet. Tap Continue in its Import apps dialog; `reap plan` lists the import until it's there
  the games copy starts now: 174.4 GB. What is listed above is yours to do meanwhile. Ctrl-C stops it; the next apply goes on from there
  … 1 line as printed before
  the artwork copy starts now: 2.3 GB. Ctrl-C stops it; the next apply goes on from there
  … 1 line as printed before
  ok    library: games for 16 systems copied in 0 s
  ok    library: artwork for 16 systems copied in 0 s
  … 1 line as printed before
[exit 2]
   on the device, Gambatte.opt: gambatte_gb_colorization = "internal"
gambatte_gb_internal_palette = "GB - Pocket"
gambatte_mix_frames = "accurate"
   on the device, gamegear.opt: genesis_plus_gx_no_sprite_limit = "enabled"
genesis_plus_gx_overscan = "full"
   on the device, snes.slangp: #reference "/data/user/0/com.retroarch.aarch64/shaders/shaders_slang/crt/crt-royale.slangp"
   on the device, Mupen64Plus-Next.opt: mupen64plus-43screensize = "960x720"
   on the device, gc/gamelist.xml: <?xml version="1.0"?>
<alternativeEmulator>
	<label>Dolphin (Standalone)</label>
</alternativeEmulator>
<gameList>
	<game>
		<path>./Game.rvz</path>
	</game>
</gameList>
$ reap by-hand
[exit 0]
$ reap apply --yes
  … 47 lines as printed before
  warning          writing settings closes flycast: save any game in progress first
  … 42 lines as printed before
[exit 2]
$ reap plan
  … 73 lines as printed before
[exit 2]
-- you change things on the device: region and variant in ES-DE, a palette in RetroArch, a shader's number, whole-number scaling, and another account
nes preset there: False
$ reap plan
  … 40 lines as printed before
  warning          writing settings closes esde: save any game in progress first
  … 6 lines as printed before
  note             retroarch: Gambatte/Gambatte.opt gambatte_gb_internal_palette was changed on the device ('GB - Light'; your config gives 'GB - Pocket'); reap leaves it
  note             retroarch: Genesis Plus GX/mastersystem.slangp was changed on the device (sat 0.9; your config gives 1.05); reap leaves it
  … 26 lines as printed before
  note             esde: es_settings.xml ScraperRegion is 'eu' on the device and 'us' in your config; left as set on the device
  note             esde: es_settings.xml InputTouchOverlay is 'true' on the device and 'false' in your config; left as set on the device
  note             esde: es_settings.xml ThemeVariant is 'grid' on the device and 'list' in your config; left as set on the device
  … 2 lines as printed before
[exit 2]
$ reap apply --yes
  … 85 lines as printed before
[exit 2]
$ reap plan
  … 78 lines as printed before
[exit 2]
$ reap by-hand
  … 45 lines as printed before
[exit 0]
  … 1 line as printed before
```

## A device in use, with ES-DE's data on the card and an older PPSSPP

```
$ reap plan
  … 6 lines as printed before
  upgrade          ppsspp         org.ppsspp.ppsspp                  90 -> 100 (v2.0.2)  from https://www.ppsspp.org/files/2_0_2/ppsspp.apk
  … 44 lines as printed before
  set              retroarch      retroarch.cfg            video_driver                   'gl' -> 'vulkan'
  … 60 lines as printed before
  by hand          duckstation    folders.saves = /storage/emulated/0/Saves, in DuckStation's settings
  … 38 lines as printed before
  pick             watermelonds   pick /storage/emulated/0/Saves as watermelonds's saves folder; first set use_rom_dir = false in the app
  … 28 lines as printed before
  copy theme       esde           made-up-es-de -> /storage/1234-ABCD/ES-DE/themes   (581 B, 4 files)
  … 23 lines as printed before
  library          artwork        17 systems, 3.3 GB -> /storage/1234-ABCD/ES-DE/downloaded_media   (fits: 112.3 GB spare, keeping 10)
  … 8 lines as printed before
  note             ppsspp: v1.20.4 is newer than its mapping (v2.0.2); written anyway
  … 1 line as printed before
  note             ppsspp keeps its saves in /storage/emulated/0/Android/data/org.ppsspp.ppsspp/files/PSP/SAVEDATA
  note             ppsspp keeps its states in /storage/emulated/0/Android/data/org.ppsspp.ppsspp/files/PSP/PPSSPP_STATE
  … 24 lines as printed before
[exit 2]
$ reap apply --yes
  … 241 lines as printed before
  ok    ppsspp: upgraded v2.0.2
  … 86 lines as printed before
  ok    duckstation: folders.saves = /storage/emulated/0/Saves, in DuckStation's settings
  … 22 lines as printed before
  ok    watermelonds: pick /storage/emulated/0/Saves as watermelonds's saves folder; first set use_rom_dir = false in the app
  … 18 lines as printed before
  ok    esde: copied made-up-es-de to /storage/1234-ABCD/ES-DE/themes
  … 17 lines as printed before
  the artwork copy starts now: 3.3 GB. Ctrl-C stops it; the next apply goes on from there
  … 4 lines as printed before
[exit 2]
$ reap by-hand
[exit 0]
$ reap apply --yes
  … 62 lines as printed before
  note             watermelonds keeps saves for a game under its ROM folder beside the game; /storage/emulated/0/Saves for the rest
  … 25 lines as printed before
[exit 2]
$ reap plan
  … 71 lines as printed before
[exit 2]
$ reap by-hand
  … 17 lines as printed before
  check  folders.saves = /storage/emulated/0/Saves, in DuckStation's settings
  … 27 lines as printed before
[exit 0]
LEAKS ['zqUSER: device /storage/1234-ABCD/ES-DE/settings/es_settings.xml', 'zqPASS: device /storage/1234-ABCD/ES-DE/settings/es_settings.xml']
-- the card out, then in
$ reap plan
NOVA0001 (Moorechip Retroid Pocket Nova)
  problem          settings.folders.roms (card:ROMs), settings.folders.system_files (card:BIOS): this device has no SD card. Put a card in, or give the folder another path in a profile for this device; planning stopped, so nothing is applied to this device
[exit 1]
$ reap plan
  … 71 lines as printed before
[exit 2]
```

## The same, and a data folder for ES-DE that isn't where its data is

```
$ reap plan
  … 180 lines as printed before
  copy theme       esde           made-up-es-de -> /storage/emulated/0/ES-DE/themes   (581 B, 4 files; once you have picked its data folder)
  … 16 lines as printed before
  warning          esde           4 items in /storage/1234-ABCD/ES-DE won't be seen after the change; `reap apply --move-files` moves them
  … 1 line as printed before
  pick             esde           pick /storage/emulated/0/ES-DE as esde's data folder
  … 38 lines as printed before
  note             esde: its theme's settings wait for made-up-es-de to be on the device
  … 1 line as printed before
  note             library: artwork isn't copied: library.artwork puts it on the card, and esde's data folder, which has the es_settings.xml that says so, is still to be picked: pick it, then run reap apply again
  … 1 line as printed before
[exit 2]
$ reap apply --yes
  … 370 lines as printed before
  ok    esde: made-up-es-de is copied once you have picked its data folder; do that, then run again
  ok    esde: wrote 5 keys in es_settings.xml
  … 11 lines as printed before
  ok    esde: pick /storage/emulated/0/ES-DE as esde's data folder
  … 7 lines as printed before
[exit 2]
$ reap by-hand
[exit 0]
$ reap apply --yes
  … 102 lines as printed before
[exit 2]
$ reap plan
  … 83 lines as printed before
[exit 2]
$ reap by-hand
  … 2 lines as printed before
NOVA0001 (Moorechip Retroid Pocket Nova): 34 things for you to do
  … 45 lines as printed before
[exit 0]
  … 1 line as printed before
```

## The library unreachable

```
==================== unreachable: the library's machine is off, on a new handheld, then on one that is set up
$ reap plan
  … 60 lines as printed before
  warning          retroarch      cbs_colecovision may not work without Machines/COL - ColecoVision/config.ini and Machines/COL - ColecoVision/coleco.rom: none in /storage/1234-ABCD/BIOS/cbs_colecovision or /storage/emulated/0/RetroArch/system; RetroArch's Online Updater > Core System Files Downloader > blueMSX.zip brings both
  warning          retroarch      nec_turbografx_cd may not work without syscard3.pce: none in /storage/1234-ABCD/BIOS/nec_turbografx_cd or /storage/emulated/0/RetroArch/system
  warning          retroarch      nintendo_famicom_disk_system may not work without disksys.rom of 8 KiB or FdsBios.bin of 8 KiB: none in /storage/1234-ABCD/BIOS/nintendo_famicom_disk_system or /storage/emulated/0/RetroArch/system
  warning          retroarch      nintendo_super_game_boy may not work without SGB1.sfc of 256 KiB: none in /storage/1234-ABCD/BIOS/nintendo_super_game_boy or /storage/emulated/0/RetroArch/system
  warning          retroarch      sega_cd may not work without bios_CD_U.bin, bios_CD_E.bin or bios_CD_J.bin: none in /storage/1234-ABCD/BIOS/sega_cd or /storage/emulated/0/RetroArch/system
  warning          retroarch      sega_saturn may not work without saturn_bios.bin, sega_101.bin or mpr-17933.bin: none in /storage/1234-ABCD/BIOS/sega_saturn or /storage/emulated/0/RetroArch/system
  warning          retroarch      snk_neo_geo may not work without neogeo.zip: none in /storage/1234-ABCD/BIOS/snk_neo_geo, /storage/emulated/0/RetroArch/system/fbneo or /storage/1234-ABCD/ROMs/neogeo
  … 15 lines as printed before
  warning          duckstation    sony_playstation may not work without a file of 512 KiB, 4089584 bytes or 4 MiB: none in /storage/1234-ABCD/BIOS/sony_playstation
  … 56 lines as printed before
  warning          flycast        sega_naomi may not work without naomi.zip or naomi.7z: none in /storage/1234-ABCD/BIOS/sega_naomi, /storage/emulated/0/Android/data/com.flycast.emulator/files/data or /storage/1234-ABCD/ROMs/naomi
  … 10 lines as printed before
  warning          armsx2         sony_playstation_2 may not work without a file of 4 MiB to 8 MiB: none in /storage/1234-ABCD/BIOS/sony_playstation_2 or /storage/emulated/0/Android/data/com.armsx2/files/bios
  … 18 lines as printed before
  note             library: couldn't reach your library or the device (nas.example: connection timed out): not checked
  … 32 lines as printed before
[exit 2]
$ reap apply --yes
  … 295 lines as printed before
[exit 2]
$ reap by-hand
  … 1 line as printed before
NOVA0001 (Moorechip Retroid Pocket Nova): 46 things for you to do
  … 4 lines as printed before
library
  check  run `reap apply` again once reap can see your library: couldn't reach your library or the device (nas.example: connection timed out): not checked
  … 57 lines as printed before
[exit 1]
$ reap plan
  … 41 lines as printed before
  note             library: couldn't reach your library or the device (nas.example: connection timed out): not checked. It last reported everything copied on 2027-01-01
  … 29 lines as printed before
[exit 2]
$ reap apply --yes
  … 75 lines as printed before
[exit 2]
$ reap by-hand
  … 46 lines as printed before
[exit 0]
```

## Games that don't fit

```
==================== full: the games don't fit the card, and then the artwork doesn't either
$ reap plan
  … 43 lines as printed before
  library          system files   14 systems, 16.0 MB -> /storage/1234-ABCD/BIOS   (fits: 190.0 GB spare, keeping 10)
  … 166 lines as printed before
  note             library: games on the device that are of a set you no longer copy count against the room; your copy tool's `leftovers` lists them
  problem          library: the games need 276.4 GB; the card has 200.0 GB free, keeping 10: short by 86.4 GB. No games are copied. The largest are sony_playstation_2 102.0 GB (best; minimal is 30.6 GB), nintendo_gamecube 39.0 GB (best; minimal is 11.7 GB) and sega_dreamcast 38.0 GB (best; minimal is 11.4 GB). systems.<system>.library.set picks another set, or `none` of a system's games
[exit 1]
$ reap apply --yes
  … 321 lines as printed before
[exit 1]
$ reap by-hand
[exit 1]
$ reap apply --yes
  … 118 lines as printed before
                   sent on 2027-01-01, but it isn't in Obtainium's app list. If you don't want it there, set `obtainium.import: false`
  warning          library: artwork (3.3 GB) waits for the games, which aren't copied to the card: not copied
  … 97 lines as printed before
[exit 1]
$ reap plan
  … 76 lines as printed before
[exit 1]
```

## A theme that isn't in the list, a title, a list that can't be read, a wrong variant

```
==================== theme: one that isn't in the list, its title, one on a host reap can't use, no list, a wrong variant
-- apps.esde.theme.name: no-such-es-de
$ reap plan
  … 39 lines as printed before
  by hand          esde           theme: Main menu > UI Settings > Theme downloader: download no-such-es-de
  … 30 lines as printed before
  note             esde: its theme's settings wait for no-such-es-de to be on the device
  note             esde: its theme list has no theme no-such-es-de: check the name, which is its folder's, or put that folder in themes/ in your workspace
  … 2 lines as printed before
[exit 2]
$ reap apply --yes
  … 77 lines as printed before
  ok    esde: theme: Main menu > UI Settings > Theme downloader: download no-such-es-de
  … 1 line as printed before
[exit 2]
-- apps.esde.theme.name: A Title
$ reap plan
  … 39 lines as printed before
  by hand          esde           theme: Main menu > UI Settings > Theme downloader: download A Title
  … 30 lines as printed before
  note             esde: its theme's settings wait for A Title to be on the device
  note             esde: its theme list has 'A Title' as made-up-es-de, which is the name to write
  … 2 lines as printed before
[exit 2]
$ reap apply --yes
  … 77 lines as printed before
  ok    esde: theme: Main menu > UI Settings > Theme downloader: download A Title
  … 1 line as printed before
[exit 2]
-- apps.esde.theme.name: made-up-es-de
$ reap plan
  … 69 lines as printed before
  problem          esde: made-up-es-de isn't on the device or in themes/, and esde's theme list, which may have it, can't be read: https://gitlab.com/es-de/themes/themes-list/-/raw/HEAD/themes.json: HTTP 503
  … 2 lines as printed before
[exit 1]
$ reap apply --yes
  … 75 lines as printed before
  FAIL  esde: made-up-es-de isn't on the device or in themes/, and esde's theme list, which may have it, can't be read: https://gitlab.com/es-de/themes/themes-list/-/raw/HEAD/themes.json: HTTP 503
  … 1 line as printed before
[exit 1]
-- apps.esde.theme.name: made-up-es-de
$ reap plan
  … 74 lines as printed before
  problem          esde: made-up-es-de has no variant 'gird'; it has: grid, list
  … 2 lines as printed before
[exit 1]
$ reap apply --yes
  … 79 lines as printed before
  FAIL  esde: made-up-es-de has no variant 'gird'; it has: grid, list
  … 3 lines as printed before
[exit 1]
```

## A secret that is missing

```
==================== secret: the password is missing from secrets.yaml; then no secrets.yaml at all
$ reap plan
  … 207 lines as printed before
  problem          esde: accounts.screenscraper.password: secrets.yaml has no screenscraper_password
  … 3 lines as printed before
[exit 1]
$ reap plan
  … 72 lines as printed before
[exit 1]
$ reap apply --yes
  … 75 lines as printed before
  FAIL  esde: accounts.screenscraper.password: secrets.yaml has no screenscraper_password
  … 1 line as printed before
[exit 1]
$ reap by-hand
  … 46 lines as printed before
[exit 1]
$ reap doctor
ok    adb: Android Debug Bridge version 1.0.41
ok    devices: NOVA0001
ok    config: <workspace>/config.yaml (0 systems enabled by name at top level)
FAIL  secrets: secrets.yaml has no screenscraper_password
ok    extra-apks: <workspace>/extra-apks (1 APKs)
ok    library: <python> '<workspace>/copy tool/tool.py': starts
ok    github: 59 of 60 API requests left (anonymous; set GITHUB_TOKEN for more)
ok    obtainium.github_token: secret:obtainium_github: GitHub takes it; 59 of 60 API requests left
ok    buildbot: buildbot.libretro.com reachable
[exit 1]
$ reap plan
  … 69 lines as printed before
  problem          esde: accounts.screenscraper.username: there is no secrets.yaml beside config.yaml
  problem          esde: accounts.screenscraper.password: there is no secrets.yaml beside config.yaml
  … 2 lines as printed before
[exit 1]
$ reap doctor
  … 3 lines as printed before
FAIL  secrets: there is no secrets.yaml beside config.yaml
  … 4 lines as printed before
[exit 1]
  … 1 line as printed before
```

## A secret typed into the config; a secrets.yaml git doesn't ignore

```
==================== token: the real values typed into config.yaml, and a workspace in git that doesn't ignore secrets.yaml
$ reap plan
reap: error: <workspace>/config.yaml:
  accounts.screenscraper.password: this key is a secret, so its value can't be in this file: put it in secrets.yaml, beside config.yaml, as `<name>: <the value>`, and write `secret:<name>` here, with no space after the colon; or write `env:<NAME>`, `command:<command line>`, or `none` to leave what the app has
[exit 1]
$ reap plan
  … 1 line as printed before
  obtainium.github_token: this key is a secret, so its value can't be in this file: put it in secrets.yaml, beside config.yaml, as `<name>: <the value>`, and write `secret:<name>` here, with no space after the colon; or write `env:<NAME>`, `command:<command line>`, or `none` to leave what the app has
[exit 1]
$ reap config show
  … 2 lines as printed before
[exit 1]
$ reap plan
  … 207 lines as printed before
  problem          esde: accounts.screenscraper.username: reap won't read <workspace>/secrets.yaml: git doesn't ignore it, so it could be committed; add the line `secrets.yaml` to <workspace>/.gitignore
  problem          esde: accounts.screenscraper.password: reap won't read <workspace>/secrets.yaml: git doesn't ignore it, so it could be committed; add the line `secrets.yaml` to <workspace>/.gitignore
  … 3 lines as printed before
[exit 1]
$ reap doctor
  … 3 lines as printed before
FAIL  secrets: reap won't read <workspace>/secrets.yaml: git doesn't ignore it, so it could be committed; add the line `secrets.yaml` to <workspace>/.gitignore
  … 4 lines as printed before
[exit 1]
  … 1 line as printed before
```

## Ctrl-C in the system files' copy

```
==================== ctrlc: Ctrl-C in the system files' copy, then in the games'
$ reap apply --yes
  … 252 lines as printed before
Stopped.
asking your copy tool what is left of the system files, which can take minutes: Ctrl-C again leaves that out
  FAIL  library: you stopped the system files copy with 15.4 MB left for 11 systems: the next apply goes on from there
  FAIL  library files: stopped, so settings, obtainium import, library games did not run
[exit 1]
$ reap plan
  … 37 lines as printed before
  library          system files   11 systems, 15.4 MB of 16.0 MB still to copy -> /storage/1234-ABCD/BIOS   (fits: 392.0 GB spare, keeping 10)
  … 56 lines as printed before
  copy             retroarch      1 file /storage/1234-ABCD/BIOS/nec_turbografx_cd -> /storage/emulated/0/RetroArch/system
  copy             retroarch      1 file /storage/1234-ABCD/BIOS/nintendo_famicom_disk_system -> /storage/emulated/0/RetroArch/system
  … 1 line as printed before
  copy             retroarch      2 files /storage/1234-ABCD/BIOS/sega_cd -> /storage/emulated/0/RetroArch/system
  … 145 lines as printed before
[exit 1]
$ reap by-hand
  … 31 lines as printed before
  to do  pick /storage/1234-ABCD/BIOS/nintendo_ds as watermelonds's bios folder (Settings > System > Custom BIOS and firmware: DS BIOS directory, with Use custom BIOS and firmware on) (once copied from your library)
  … 18 lines as printed before
  to do  pick /storage/1234-ABCD/BIOS/sony_playstation_2 on the BIOS page of ARMSX2's setup (once copied from your library)
  … 13 lines as printed before
[exit 1]
$ reap apply --yes --no-library
  … 285 lines as printed before
  FAIL  ppsspp: controls.ini is nowhere reap can see (looked in /storage/emulated/0/Android/data/org.ppsspp.ppsspp/files); set apps.ppsspp.data_folder to where its data is
  FAIL  ppsspp: ppsspp.ini is nowhere reap can see (looked in /storage/emulated/0/Android/data/org.ppsspp.ppsspp/files); set apps.ppsspp.data_folder to where its data is
  … 37 lines as printed before
[exit 1]
$ reap plan
  … 118 lines as printed before
[exit 1]
$ reap apply --yes
  … 79 lines as printed before
  FAIL  library: you stopped the system files copy with 14.7 MB left for 9 systems: the next apply goes on from there
  … 1 line as printed before
[exit 1]
$ reap plan
  … 37 lines as printed before
  library          system files   9 systems, 14.7 MB of 16.0 MB still to copy -> /storage/1234-ABCD/BIOS   (fits: 392.0 GB spare, keeping 10)
  … 37 lines as printed before
[exit 2]
$ reap apply --yes
  … 76 lines as printed before
  the system files copy starts now: 14.7 MB. Ctrl-C stops it; the next apply goes on from there
  … 1 line as printed before
  ok    library: system files for 9 systems copied in 0 s
  … 9 lines as printed before
[exit 2]
$ reap plan
  … 71 lines as printed before
[exit 2]
```

## Ctrl-C in the games' copy; the device gone during it

```
==================== gamesctrlc: Ctrl-C while the games are copied; then a cable out during the copy
$ reap apply --yes
  … 79 lines as printed before
asking your copy tool what is left of the games, which can take minutes: Ctrl-C again leaves that out
  FAIL  library: you stopped the games copy with 270.4 GB left for 12 systems: the next apply goes on from there
  FAIL  library: artwork for 17 systems (3.3 GB) to /storage/1234-ABCD/ES-DE/downloaded_media not copied: you stopped the run
  … 1 line as printed before
[exit 1]
$ reap plan
  … 39 lines as printed before
  library          games          12 systems, 270.4 GB of 276.4 GB still to copy -> /storage/1234-ABCD/ROMs   (fits: 121.6 GB spare, keeping 10)
  library          artwork        17 systems, 3.3 GB -> /storage/1234-ABCD/ES-DE/downloaded_media   (fits: 118.3 GB spare, keeping 10)
  … 33 lines as printed before
[exit 2]
$ reap apply --yes
  … 77 lines as printed before
  the games copy starts now: 270.4 GB. What is listed above is yours to do meanwhile. Ctrl-C stops it; the next apply goes on from there
  … 1 line as printed before
  FAIL  library: the games copy stopped (exit 1) and reap can't ask what is left: run plan
  FAIL  library: artwork for 17 systems (3.3 GB) to /storage/1234-ABCD/ES-DE/downloaded_media not copied: reap can't tell what became of the games copy
  … 1 line as printed before
[exit 1]
```

## ES-DE never opened

```
==================== unopened: ES-DE was never opened, and the apply is run again
$ reap apply --yes
[exit 2]
$ reap by-hand
[exit 1]
$ reap apply --yes
  … 105 lines as printed before
  warning          writing settings closes retroarch, ppsspp and flycast: save any game in progress first
  … 85 lines as printed before
[exit 2]
$ reap plan
  … 85 lines as printed before
[exit 2]
$ reap by-hand
  … 2 lines as printed before
NOVA0001 (Moorechip Retroid Pocket Nova): 35 things for you to do
  … 43 lines as printed before
  to do  tap Continue in its Import apps dialog (pack v9.0.0, sent 2027-01-01); if it isn't open, reap apply opens it again
  … 3 lines as printed before
[exit 0]
```

## The card pulled, and put back

```
==================== card: pulled from a handheld that is set up; between plan and apply; and another card put in
$ reap plan
  … 2 lines as printed before
[exit 1]
$ reap apply --yes
  … 2 lines as printed before
[exit 1]
$ reap by-hand
NOVA0001 (Moorechip Retroid Pocket Nova): settings.folders.roms (card:ROMs), settings.folders.system_files (card:BIOS): this device has no SD card. Put a card in, or give the folder another path in a profile for this device; planning stopped, so this isn't everything
[exit 1]
$ reap plan
  … 71 lines as printed before
[exit 2]
-- pulled while the apps are installed
$ reap apply --yes
  … 326 lines as printed before
[exit 2]
$ reap plan
  … 148 lines as printed before
[exit 1]
```

## The card pulled during apply

```
==================== cardmid: the card is pulled while the apps are installed, and the copy tool sees no card
$ reap apply --yes
  … 253 lines as printed before
  FAIL  library: the system files copy ended (exit 1) with 16.0 MB left for sega_cd, nec_turbografx_cd, nintendo_famicom_disk_system, nintendo_super_game_boy, sega_saturn, snk_neo_geo, sega_dreamcast, sega_naomi, sony_playstation, sony_playstation_2, nintendo_gamecube, nintendo_ds, cbs_colecovision and snk_neo_geo_cd: the next apply goes on from there
  … 2 lines as printed before
  FAIL  retroarch: copying /storage/1234-ABCD/BIOS/cbs_colecovision to /storage/emulated/0/RetroArch/system: 2 files the plan listed can't be copied now, or needn't be; run plan again
  FAIL  retroarch: copying /storage/1234-ABCD/BIOS/nec_turbografx_cd to /storage/emulated/0/RetroArch/system: 1 file the plan listed can't be copied now, or needn't be; run plan again
  FAIL  retroarch: copying /storage/1234-ABCD/BIOS/nintendo_famicom_disk_system to /storage/emulated/0/RetroArch/system: 1 file the plan listed can't be copied now, or needn't be; run plan again
  FAIL  retroarch: copying /storage/1234-ABCD/BIOS/nintendo_super_game_boy to /storage/emulated/0/RetroArch/system: 1 file the plan listed can't be copied now, or needn't be; run plan again
  FAIL  retroarch: copying /storage/1234-ABCD/BIOS/sega_cd to /storage/emulated/0/RetroArch/system: 2 files the plan listed can't be copied now, or needn't be; run plan again
  FAIL  retroarch: copying /storage/1234-ABCD/BIOS/sega_saturn to /storage/emulated/0/RetroArch/system: 1 file the plan listed can't be copied now, or needn't be; run plan again
  FAIL  retroarch: copying /storage/1234-ABCD/BIOS/snk_neo_geo to /storage/emulated/0/RetroArch/system/fbneo: 1 file the plan listed can't be copied now, or needn't be; run plan again
  FAIL  retroarch: copying /storage/1234-ABCD/BIOS/snk_neo_geo_cd to /storage/emulated/0/RetroArch/system/neocd: 1 file the plan listed can't be copied now, or needn't be; run plan again
  … 17 lines as printed before
  FAIL  ppsspp: pick /storage/1234-ABCD/ROMs/psp as ppsspp's roms folder: NOVA0001: `mkdir -p /storage/1234-ABCD/ROMs/psp` failed: /storage/1234-ABCD: No such file or directory
  FAIL  dolphin: copying /storage/1234-ABCD/BIOS/nintendo_gamecube/USA to /storage/emulated/0/Android/data/org.dolphinemu.dolphinemu/files/GC/USA: 1 file the plan listed can't be copied now, or needn't be; run plan again
  FAIL  dolphin: copying /storage/1234-ABCD/BIOS/nintendo_gamecube/EUR to /storage/emulated/0/Android/data/org.dolphinemu.dolphinemu/files/GC/EUR: 1 file the plan listed can't be copied now, or needn't be; run plan again
  … 4 lines as printed before
  FAIL  dolphin: pick /storage/1234-ABCD/ROMs/gc as dolphin's roms folder: NOVA0001: `mkdir -p /storage/1234-ABCD/ROMs/gc` failed: /storage/1234-ABCD: No such file or directory
  FAIL  watermelonds: pick /storage/1234-ABCD/BIOS/nintendo_ds as watermelonds's bios folder (Settings > System > Custom BIOS and firmware: DS BIOS directory, with Use custom BIOS and firmware on): not all of what the plan counted on came from your library; run plan again
  … 8 lines as printed before
  FAIL  watermelonds: pick /storage/1234-ABCD/ROMs/nds as watermelonds's roms folder: NOVA0001: `mkdir -p /storage/1234-ABCD/ROMs/nds` failed: /storage/1234-ABCD: No such file or directory
  … 2 lines as printed before
  FAIL  flycast: copying /storage/1234-ABCD/BIOS/sega_dreamcast to /storage/emulated/0/Android/data/com.flycast.emulator/files/data: 1 file the plan listed can't be copied now, or needn't be; run plan again
  FAIL  flycast: copying /storage/1234-ABCD/BIOS/sega_naomi to /storage/emulated/0/Android/data/com.flycast.emulator/files/data: 1 file the plan listed can't be copied now, or needn't be; run plan again
  … 2 lines as printed before
  FAIL  flycast: pick /storage/1234-ABCD/ROMs/dreamcast as flycast's roms folder: NOVA0001: `mkdir -p /storage/1234-ABCD/ROMs/dreamcast` failed: /storage/1234-ABCD: No such file or directory
  FAIL  flycast: pick /storage/1234-ABCD/ROMs/naomi as flycast's roms folder: NOVA0001: `mkdir -p /storage/1234-ABCD/ROMs/naomi` failed: /storage/1234-ABCD: No such file or directory
  … 1 line as printed before
  FAIL  hakux: pick /storage/1234-ABCD/ROMs/xbox as hakux's roms folder: NOVA0001: `mkdir -p /storage/1234-ABCD/ROMs/xbox` failed: /storage/1234-ABCD: No such file or directory
  FAIL  armsx2: pick /storage/1234-ABCD/BIOS/sony_playstation_2 on the BIOS page of ARMSX2's setup: not all of what the plan counted on came from your library; run plan again
  … 7 lines as printed before
  FAIL  armsx2: pick /storage/1234-ABCD/ROMs/ps2 as armsx2's roms folder: NOVA0001: `mkdir -p /storage/1234-ABCD/ROMs/ps2` failed: /storage/1234-ABCD: No such file or directory
  … 2 lines as printed before
  FAIL  esde: pick /storage/1234-ABCD/ROMs as esde's roms folder: NOVA0001: `mkdir -p /storage/1234-ABCD/ROMs` failed: /storage/1234-ABCD: No such file or directory
  … 4 lines as printed before
  FAIL  library: the games copy ended (exit 1) with 276.4 GB left for nintendo_snes, nintendo_nes, nintendo_game_boy, nintendo_game_boy_color, nintendo_game_boy_advance, sega_game_gear, sega_genesis, sega_cd, nintendo_64, sega_dreamcast, sony_playstation, sony_playstation_2, nintendo_gamecube, sony_playstation_portable, nintendo_ds, arcade_finalburnneo and atari_jaguar: the next apply goes on from there
  … 1 line as printed before
[exit 1]
```

## Another card; a USB stick beside it

```
==================== othercard: another card in the handheld that is set up; then a USB stick beside the card
$ reap plan
  … 37 lines as printed before
  library          system files   14 systems, 16.0 MB -> /storage/5678-EF01/BIOS   (fits: 392.0 GB spare, keeping 10)
  by hand          duckstation    folders.roms = /storage/5678-EF01/ROMs/psx, in DuckStation's settings
  by hand          duckstation    folders.system_files = /storage/5678-EF01/BIOS/sony_playstation, in DuckStation's settings
  pick             ppsspp         pick /storage/5678-EF01/ROMs/psp as ppsspp's roms folder
  pick             dolphin        pick /storage/5678-EF01/ROMs/gc as dolphin's roms folder
  pick             watermelonds   pick /storage/5678-EF01/ROMs/nds as watermelonds's roms folder
  pick             watermelonds   pick /storage/5678-EF01/BIOS/nintendo_ds as watermelonds's bios folder (Settings > System > Custom BIOS and firmware: DS BIOS directory, with Use custom BIOS and firmware on)
  pick             flycast        pick /storage/5678-EF01/ROMs/dreamcast as flycast's roms folder
  pick             flycast        pick /storage/5678-EF01/ROMs/naomi as flycast's roms folder
  pick             hakux          pick /storage/5678-EF01/ROMs/xbox as hakux's roms folder
  … 1 line as printed before
  pick             armsx2         pick /storage/5678-EF01/ROMs/ps2 as armsx2's roms folder
  pick             armsx2         pick /storage/5678-EF01/BIOS/sony_playstation_2 on the BIOS page of ARMSX2's setup
  pick             esde           pick /storage/5678-EF01/ROMs as esde's roms folder
  set              esde           es_settings.xml          MediaDirectory                 '/storage/1234-ABCD/ES-DE/downloaded_media' -> '/storage/5678-EF01/ES-DE/downloaded_media'   (library.artwork)
  warning          esde           is closed for this change
  library          games          17 systems, 276.4 GB -> /storage/5678-EF01/ROMs   (fits: 115.6 GB spare, keeping 10)
  library          artwork        17 systems, 3.3 GB -> /storage/5678-EF01/ES-DE/downloaded_media   (fits: 112.3 GB spare, keeping 10)
  note             settings.folders.roms is /storage/5678-EF01/ROMs, from card:ROMs
  note             settings.folders.system_files is /storage/5678-EF01/BIOS, from card:BIOS
  … 2 lines as printed before
  note             retroarch: 2 files in /storage/5678-EF01/BIOS/cbs_colecovision can't be compared yet with those of the same size that have their places in /storage/emulated/0/RetroArch/system: your library is still to bring some of them. The next plan says if they differ
  note             retroarch: 1 file in /storage/5678-EF01/BIOS/nec_turbografx_cd can't be compared yet with the one of the same size that has its place in /storage/emulated/0/RetroArch/system: your library is still to bring one of them. The next plan says if they differ
  note             retroarch: 1 file in /storage/5678-EF01/BIOS/nintendo_famicom_disk_system can't be compared yet with the one of the same size that has its place in /storage/emulated/0/RetroArch/system: your library is still to bring one of them. The next plan says if they differ
  note             retroarch: 1 file in /storage/5678-EF01/BIOS/nintendo_super_game_boy can't be compared yet with the one of the same size that has its place in /storage/emulated/0/RetroArch/system: your library is still to bring one of them. The next plan says if they differ
  note             retroarch: 2 files in /storage/5678-EF01/BIOS/sega_cd can't be compared yet with those of the same size that have their places in /storage/emulated/0/RetroArch/system: your library is still to bring some of them. The next plan says if they differ
  note             retroarch: 1 file in /storage/5678-EF01/BIOS/sega_saturn can't be compared yet with the one of the same size that has its place in /storage/emulated/0/RetroArch/system: your library is still to bring one of them. The next plan says if they differ
  note             retroarch: 1 file in /storage/5678-EF01/BIOS/snk_neo_geo can't be compared yet with the one of the same size that has its place in /storage/emulated/0/RetroArch/system: your library is still to bring one of them. The next plan says if they differ
  note             retroarch: 1 file in /storage/5678-EF01/BIOS/snk_neo_geo_cd can't be compared yet with the one of the same size that has its place in /storage/emulated/0/RetroArch/system: your library is still to bring one of them. The next plan says if they differ
  … 9 lines as printed before
  note             dolphin: 1 file in /storage/5678-EF01/BIOS/nintendo_gamecube/USA can't be compared yet with the one of the same size that has its place in /storage/emulated/0/Android/data/org.dolphinemu.dolphinemu/files/GC/USA: your library is still to bring one of them. The next plan says if they differ
  note             dolphin: 1 file in /storage/5678-EF01/BIOS/nintendo_gamecube/EUR can't be compared yet with the one of the same size that has its place in /storage/emulated/0/Android/data/org.dolphinemu.dolphinemu/files/GC/EUR: your library is still to bring one of them. The next plan says if they differ
  … 6 lines as printed before
  note             flycast: 1 file in /storage/5678-EF01/BIOS/sega_dreamcast not copied: flycast doesn't look for it there
  note             flycast: 1 file in /storage/5678-EF01/BIOS/sega_dreamcast can't be compared yet with the one of the same size that has its place in /storage/emulated/0/Android/data/com.flycast.emulator/files/data: your library is still to bring one of them. The next plan says if they differ
  note             flycast: 1 file in /storage/5678-EF01/BIOS/sega_naomi can't be compared yet with the one of the same size that has its place in /storage/emulated/0/Android/data/com.flycast.emulator/files/data: your library is still to bring one of them. The next plan says if they differ
  … 12 lines as printed before
  note             29 things for you to do were listed before, and reap can't see whether they are done: `reap by-hand` lists them
[exit 2]
$ reap plan
  … 1 line as printed before
  problem          settings.folders.roms (card:ROMs), settings.folders.system_files (card:BIOS): this device has 2 removable volumes, /storage/5678-EF01 and /storage/ABCD-0001, and reap doesn't guess which is the card: take one out, or give the folder another path in a profile for this device; planning stopped, so nothing is applied to this device
[exit 1]
```

## A second apply beside the games' copy

```
$ reap apply --yes
  … 323 lines as printed before
-- while the games copy of the first apply runs, in another terminal
$ reap by-hand
[exit 1]
$ reap apply --yes
  … 118 lines as printed before
  note             library: reap is copying to this device now (begun by process 52459 at 17:27): left out of this run
  … 90 lines as printed before
[exit 2]
$ reap plan
  … 70 lines as printed before
[exit 2]
$ reap by-hand
  … 43 lines as printed before
[exit 0]
-- the games copy of the first apply ends
  … 3 lines as printed before
[exit 2]
$ reap plan
  … 75 lines as printed before
[exit 2]
$ reap apply --yes
  … 83 lines as printed before
[exit 2]
$ reap plan
  … 71 lines as printed before
[exit 2]
  … 1 line as printed before
```

## The config changed afterwards

```
-- another variant, palette, region; the scale to auto
$ reap plan
  … 37 lines as printed before
  set              retroarch      Gambatte/Gambatte.opt    gambatte_gb_internal_palette   'GB - Pocket' -> 'GB - Light'
  … 1 line as printed before
  set              esde           es_settings.xml          ScraperRegion                  'us' -> 'wor'   (apps.esde.raw)
  set              esde           es_settings.xml          ThemeVariant                   'list' -> 'grid'   (apps.esde.theme)
  warning          writing settings closes retroarch and esde: save any game in progress first
  … 29 lines as printed before
  note             28 things for you to do were listed before, and reap can't see whether they are done: `reap by-hand` lists them
[exit 2]
$ reap apply --yes
  … 75 lines as printed before
  ok    esde: wrote 2 keys in es_settings.xml
  … 1 line as printed before
[exit 2]
$ reap plan
  … 68 lines as printed before
[exit 2]
-- another theme
$ reap plan
  … 1 line as printed before
downloading the theme other-es-de from github.com, which can take minutes
  … 37 lines as printed before
  fetch theme      esde           other-es-de from esde's theme list (github.com/someone/other-es-de), downloaded to this computer
  copy theme       esde           other-es-de -> /storage/emulated/0/ES-DE/themes   (581 B, 4 files)
  set              esde           es_settings.xml          Theme                          'made-up-es-de' -> 'other-es-de'   (apps.esde.theme)
  record           esde           es_settings.xml          ThemeVariant   (as wanted already; reap records it)
  … 31 lines as printed before
[exit 2]
$ reap apply --yes
  … 73 lines as printed before
copying the theme other-es-de (581 B) to the device, which can take minutes
  … 1 line as printed before
  ok    esde: copied other-es-de to /storage/emulated/0/ES-DE/themes
  … 3 lines as printed before
[exit 2]
$ reap plan
  … 68 lines as printed before
[exit 2]
-- lines taken out: artwork: card, the theme, the account, the gamegear option, on_screen
$ reap plan
  … 64 lines as printed before
  note             26 things for you to do were listed before, and reap can't see whether they are done: `reap by-hand` lists them
[exit 2]
$ reap apply --yes
  … 68 lines as printed before
[exit 2]
$ reap plan
  … 65 lines as printed before
[exit 2]
-- a system off, another core, retroarch back on opengl
$ reap plan
  … 36 lines as printed before
  set              retroarch      retroarch.cfg            video_driver                   'vulkan' -> 'gl'
  … 1 line as printed before
  set              esde           gb/gamelist.xml          alternativeEmulator/label      (absent) -> 'mGBA'
  … 5 lines as printed before
  note             retroarch: a shader needs video_driver vulkan and it is gl here, so none is written; apps.retroarch.settings.display.backend: vulkan turns them on
  … 23 lines as printed before
[exit 2]
$ reap apply --yes
  … 69 lines as printed before
  ok    retroarch: wrote 1 key in retroarch.cfg
  … 1 line as printed before
  ok    esde: wrote 1 key in gb/gamelist.xml
  … 1 line as printed before
[exit 2]
$ reap plan
  … 65 lines as printed before
[exit 2]
```

## RetroArch slow to unpack its shaders

```
$ reap apply --yes
[exit 2]
$ reap plan
  … 115 lines as printed before
  note             retroarch: it hasn't unpacked its shaders yet; apply opens it once and waits
  … 32 lines as printed before
[exit 1]
$ reap apply --yes
  … 201 lines as printed before
[exit 1]
$ reap plan
  … 108 lines as printed before
[exit 1]
```

## --move-files

```
$ reap apply --yes --move-files
  … 66 lines as printed before
  move             retroarch      2 items /storage/emulated/0/RetroArch/saves -> /storage/emulated/0/Save Files
  … 122 lines as printed before
  note             retroarch: your own shader global.slangp (handheld/lcd-grid-v2) stays for arcade_finalburnneo, nintendo_game_boy, sega_cd, sega_game_gear, sega_genesis, arcade_mame2003plus, snk_neo_geo_pocket_color, nec_turbografx_16, nec_turbografx_cd, nintendo_nes, snk_neo_geo_cd, sega_32x and nintendo_snes; the built-in look isn't written there. To get it, set display.shader there in your config, or remove yours in the app
  … 63 lines as printed before
  ok    retroarch: moved 2 items from /storage/emulated/0/RetroArch/saves to /storage/emulated/0/Save Files
  … 93 lines as printed before
[exit 2]
$ reap plan
  … 95 lines as printed before
[exit 2]
['/storage/emulated/0/Save Files/Mario.srm', '/storage/emulated/0/Save Files/Zelda.srm']
```

## Data folders for ES-DE and PPSSPP

```
$ reap plan
  … 85 lines as printed before
  pick             ppsspp         pick /storage/emulated/0/Emulators/PPSSPP as ppsspp's data folder
  … 73 lines as printed before
  copy theme       esde           made-up-es-de -> /storage/emulated/0/Emulators/ES-DE/themes   (581 B, 4 files; once you have opened esde and it has made es_settings.xml)
  … 9 lines as printed before
  pick             esde           pick /storage/emulated/0/Emulators/ES-DE as esde's data folder
  … 16 lines as printed before
  note             ppsspp: controls.ini waits for ppsspp's data folder to be picked; its settings follow on a later run
  note             ppsspp: ppsspp.ini waits for ppsspp's data folder to be picked; its settings follow on a later run
  … 27 lines as printed before
[exit 2]
$ reap apply --yes
  … 281 lines as printed before
  ok    ppsspp: pick /storage/emulated/0/Emulators/PPSSPP as ppsspp's data folder
  … 38 lines as printed before
  ok    esde: pick /storage/emulated/0/Emulators/ES-DE as esde's data folder
  … 7 lines as printed before
[exit 2]
$ reap plan
  … 150 lines as printed before
[exit 2]
$ reap by-hand
  … 2 lines as printed before
NOVA0001 (Moorechip Retroid Pocket Nova): 48 things for you to do
  … 20 lines as printed before
  to do  pick /storage/emulated/0/Emulators/PPSSPP as ppsspp's data folder
  … 35 lines as printed before
  to do  pick /storage/emulated/0/Emulators/ES-DE as esde's data folder
  … 6 lines as printed before
[exit 0]
```

## Ctrl-C while plan downloads a theme, before the fix

```
$ reap plan
  … 2 lines as printed before
Traceback (most recent call last): …
KeyboardInterrupt
[exit CRASH KeyboardInterrupt]
left in the theme cache: ['var/cache/themes/esde']
```

## Ctrl-C while ES-DE's settings are written

```
$ reap apply --yes
[exit 2]
$ reap by-hand
[exit 1]
$ reap apply --yes
  … 158 lines as printed before
Traceback (most recent call last): …
  … 1 line as printed before
[exit CRASH KeyboardInterrupt]
  … 1 line as printed before
left: []
$ reap plan
  … 97 lines as printed before
[exit 2]
$ reap apply --yes
  … 121 lines as printed before
[exit 2]
$ reap plan
  … 73 lines as printed before
[exit 2]
```

## Ctrl-C while the theme is copied

```
$ reap apply --yes
[exit 2]
$ reap by-hand
[exit 1]
$ reap apply --yes
  … 158 lines as printed before
Traceback (most recent call last): …
  … 1 line as printed before
[exit CRASH KeyboardInterrupt]
left: ['/storage/emulated/0/ES-DE/themes/made-up-es-de.reap-tmp/theme.xml']
$ reap plan
  … 37 lines as printed before
  remove           esde           made-up-es-de.reap-tmp, a copy that a stopped run left
  … 61 lines as printed before
[exit 2]
$ reap apply --yes
  … 101 lines as printed before
  ok    esde: removed made-up-es-de.reap-tmp, a copy that a stopped run left
  … 24 lines as printed before
[exit 2]
$ reap plan
  … 73 lines as printed before
[exit 2]
```

## An RP5 with no card

```
$ reap plan
RP5A0001 (Moorechip Retroid Pocket 5)
  … 1 line as printed before
[exit 1]
$ reap apply --yes
  … 2 lines as printed before
[exit 1]
$ reap config show
[exit 1]
$ reap plan
  … 3 lines as printed before
RP5A0001 (Moorechip Retroid Pocket 5): pack v9.0.0
  … 39 lines as printed before
  library          system files   14 systems, 16.0 MB -> /storage/emulated/0/BIOS   (fits: 95.0 GB spare, keeping 10)
  … 18 lines as printed before
  copy             retroarch      2 files /storage/emulated/0/BIOS/cbs_colecovision -> /storage/emulated/0/RetroArch/system   (once copied from your library)
  copy             retroarch      1 file /storage/emulated/0/BIOS/nec_turbografx_cd -> /storage/emulated/0/RetroArch/system   (once copied from your library)
  copy             retroarch      1 file /storage/emulated/0/BIOS/nintendo_famicom_disk_system -> /storage/emulated/0/RetroArch/system   (once copied from your library)
  copy             retroarch      1 file /storage/emulated/0/BIOS/nintendo_super_game_boy -> /storage/emulated/0/RetroArch/system   (once copied from your library)
  copy             retroarch      2 files /storage/emulated/0/BIOS/sega_cd -> /storage/emulated/0/RetroArch/system   (once copied from your library)
  copy             retroarch      1 file /storage/emulated/0/BIOS/sega_saturn -> /storage/emulated/0/RetroArch/system   (once copied from your library)
  copy             retroarch      1 file /storage/emulated/0/BIOS/snk_neo_geo -> /storage/emulated/0/RetroArch/system/fbneo   (once copied from your library)
  copy             retroarch      1 file /storage/emulated/0/BIOS/snk_neo_geo_cd -> /storage/emulated/0/RetroArch/system/neocd   (once copied from your library)
  … 9 lines as printed before
  by hand          duckstation    folders.roms = /storage/emulated/0/ROMs/psx, in DuckStation's settings
  by hand          duckstation    folders.system_files = /storage/emulated/0/BIOS/sony_playstation, in DuckStation's settings
  … 4 lines as printed before
  pick             ppsspp         pick /storage/emulated/0/ROMs/psp as ppsspp's roms folder
  … 4 lines as printed before
  set              dolphin        Hotkeys.ini              Hotkeys/Emulation Speed/Disable Emulation Speed Limit (absent) -> '@(`Select`+`Axis 18+`)'
  … 10 lines as printed before
  set              dolphin        GCPadNew.ini             GCPad1/Triggers/L              (absent) -> '`Axis 17+`'
  set              dolphin        GCPadNew.ini             GCPad1/Triggers/L-Analog       (absent) -> '`Axis 17+`'
  set              dolphin        GCPadNew.ini             GCPad1/Triggers/R              (absent) -> '`Axis 18+`'
  set              dolphin        GCPadNew.ini             GCPad1/Triggers/R-Analog       (absent) -> '`Axis 18+`'
  … 12 lines as printed before
  copy             dolphin        1 file /storage/emulated/0/BIOS/nintendo_gamecube/USA -> /storage/emulated/0/Android/data/org.dolphinemu.dolphinemu/files/GC/USA   (once copied from your library)
  copy             dolphin        1 file /storage/emulated/0/BIOS/nintendo_gamecube/EUR -> /storage/emulated/0/Android/data/org.dolphinemu.dolphinemu/files/GC/EUR   (once copied from your library)
  pick             dolphin        pick /storage/emulated/0/ROMs/gc as dolphin's roms folder
  … 8 lines as printed before
  pick             watermelonds   pick /storage/emulated/0/ROMs/nds as watermelonds's roms folder
  … 2 lines as printed before
  pick             watermelonds   pick /storage/emulated/0/BIOS/nintendo_ds as watermelonds's bios folder (Settings > System > Custom BIOS and firmware: DS BIOS directory, with Use custom BIOS and firmware on)
  … 10 lines as printed before
  copy             flycast        1 file /storage/emulated/0/BIOS/sega_dreamcast -> /storage/emulated/0/Android/data/com.flycast.emulator/files/data   (once copied from your library)
  copy             flycast        1 file /storage/emulated/0/BIOS/sega_naomi -> /storage/emulated/0/Android/data/com.flycast.emulator/files/data   (once copied from your library)
  pick             flycast        pick /storage/emulated/0/ROMs/dreamcast as flycast's roms folder
  pick             flycast        pick /storage/emulated/0/ROMs/naomi as flycast's roms folder
  … 1 line as printed before
  pick             hakux          pick /storage/emulated/0/ROMs/xbox as hakux's roms folder
  … 7 lines as printed before
  pick             armsx2         pick /storage/emulated/0/ROMs/ps2 as armsx2's roms folder
  pick             armsx2         pick /storage/emulated/0/BIOS/sony_playstation_2 on the BIOS page of ARMSX2's setup
  … 11 lines as printed before
  pick             esde           pick /storage/emulated/0/ROMs as esde's roms folder
  … 8 lines as printed before
  note             duckstation: its 1x size isn't known, so reap can't work out display.integer_scale for it
  … 16 lines as printed before
  note             flycast: 1 file in /storage/emulated/0/BIOS/sega_dreamcast not copied: flycast doesn't look for it there
  … 12 lines as printed before
  note             library: artwork isn't copied: library.artwork (card): this device has no SD card. Put a card in, or set library.artwork to internal
  … 1 line as printed before
  problem          library: the games need 276.4 GB; internal storage has 105.0 GB free, keeping 10: short by 181.4 GB. No games are copied. The largest are sony_playstation_2 102.0 GB (best; minimal is 30.6 GB), nintendo_gamecube 39.0 GB (best; minimal is 11.7 GB), sega_dreamcast 38.0 GB (best; minimal is 11.4 GB) and sony_playstation_portable 24.0 GB (best; minimal is 7.2 GB). systems.<system>.library.set picks another set, or `none` of a system's games
[exit 1]
$ reap plan
  … 40 lines as printed before
  note             retroarch (systems.sega_game_gear) display.integer_scale: the size genesis_plus_gx draws sega_game_gear at isn't known with genesis_plus_gx_overscan at 'full'
  … 32 lines as printed before
[exit 1]
$ reap apply --yes
  … 73 lines as printed before
RP5A0001:
  … 1 line as printed before
  ok    armsx2: pick /storage/emulated/0/BIOS/sony_playstation_2 on the BIOS page of ARMSX2's setup
  … 1 line as printed before
[exit 1]
$ reap plan
  … 73 lines as printed before
[exit 1]
gamegear.cfg | video_shader_enable = "true";
genesis.cfg | video_shader_enable = "true";
snes.cfg | video_shader_enable = "true";
gb.cfg | video_scale_integer = "true"; video_shader_enable = "true";
nes.cfg | video_shader_enable = "true";
n64.cfg | None
```

## A Thor, whose screen isn't read

```
$ reap plan
  … 3 lines as printed before
THOR0001 (AYN AYN Thor): pack v9.0.0
  … 43 lines as printed before
  set              retroarch      retroarch.cfg            input_menu_toggle_btn          (absent) -> '100'
  … 3 lines as printed before
  set              retroarch      retroarch.cfg            input_fps_toggle_btn           (absent) -> '99'
  … 3 lines as printed before
  set              retroarch      retroarch.cfg            input_player1_a_btn            (absent) -> '97'
  set              retroarch      retroarch.cfg            input_player1_b_btn            (absent) -> '96'
  set              retroarch      retroarch.cfg            input_player1_x_btn            (absent) -> '100'
  set              retroarch      retroarch.cfg            input_player1_y_btn            (absent) -> '99'
  … 27 lines as printed before
  set              dolphin        Hotkeys.ini              Hotkeys/General/Emulation Menu (absent) -> '@(`Select`+`Button Y`)'
  … 7 lines as printed before
  set              dolphin        GCPadNew.ini             GCPad1/Buttons/A               (absent) -> '`Button B`'
  set              dolphin        GCPadNew.ini             GCPad1/Buttons/B               (absent) -> '`Button A`'
  set              dolphin        GCPadNew.ini             GCPad1/Buttons/X               (absent) -> '`Button Y`'
  set              dolphin        GCPadNew.ini             GCPad1/Buttons/Y               (absent) -> '`Button X`'
  … 32 lines as printed before
  set              flycast        pad_map                  btn_menu                       (absent) -> '109,100'
  … 2 lines as printed before
  set              flycast        pad_map                  btn_fforward                   (absent) -> '109,18+'
  … 1 line as printed before
  set              flycast        pad_map                  btn_a                          (absent) -> '97'
  set              flycast        pad_map                  btn_b                          (absent) -> '96'
  set              flycast        pad_map                  btn_x                          (absent) -> '100'
  set              flycast        pad_map                  btn_y                          (absent) -> '99'
  … 6 lines as printed before
  by hand          hakux          controls.layout: Settings > Physical controllers > your controller (check with Test, change with Swap A/B and X/Y) = A on the south button, B east, X west, Y north
  … 8 lines as printed before
  by hand          armsx2         controls.layout: All Settings > Controls > Button Mapping: Cross, Circle, Square, Triangle = Cross on the south button, Circle east, Square west, Triangle north
  … 22 lines as printed before
  note             retroarch hotkeys.fast_forward: r2 sends only an axis on this model; probe it with reap-scan models probe --slots r2
  … 35 lines as printed before
[exit 2]
$ reap plan
  … 72 lines as printed before
[exit 2]
$ reap apply --yes
  … 72 lines as printed before
THOR0001:
  … 3 lines as printed before
[exit 2]
$ reap plan
  … 72 lines as printed before
[exit 2]
  … 3 lines as printed before
gb.cfg | video_shader_enable = "true";
  … 2 lines as printed before
```

## A Pocket DMG

```
$ reap plan
  … 3 lines as printed before
DMGA0001 (AYANEO Pocket DMG): pack v9.0.0
  … 81 lines as printed before
  set              dolphin        Hotkeys.ini              Hotkeys/Device                 (absent) -> 'Android/1/AYANEO Controller'
  … 7 lines as printed before
  set              dolphin        GCPadNew.ini             GCPad1/Device                  (absent) -> 'Android/1/AYANEO Controller'
  … 118 lines as printed before
[exit 2]
$ reap plan
  … 80 lines as printed before
[exit 2]
$ reap apply --yes
  … 80 lines as printed before
DMGA0001:
  … 4 lines as printed before
[exit 2]
$ reap plan
  … 80 lines as printed before
[exit 2]
  … 6 lines as printed before
```

## The Nova with its screen given, resolution_scale auto

```
$ reap plan
  … 37 lines as printed before
  by hand          armsx2         display.resolution_scale: All Settings > Renderer > Display & Resolution: Upscale = 2x (it has Native)
  … 5 lines as printed before
  note             duckstation: its 1x size isn't known, so reap can't work out display.integer_scale and display.resolution_scale for it
  … 26 lines as printed before
[exit 2]
$ reap apply --yes
  … 71 lines as printed before
  ok    armsx2: display.resolution_scale: All Settings > Renderer > Display & Resolution: Upscale = 2x
  … 2 lines as printed before
[exit 2]
$ reap plan
  … 70 lines as printed before
[exit 2]
  … 1 line as printed before
genesis.cfg | video_scale_integer = "true"; video_shader_enable = "true";
snes.cfg | video_scale_integer = "true"; video_shader_enable = "true";
  … 1 line as printed before
nes.cfg | video_scale_integer = "true"; video_shader_enable = "true";
n64.cfg | video_scale_integer = "true";
```

## The Nova with its screen given, resolution_scale 3

```
$ reap plan
  … 72 lines as printed before
[exit 2]
$ reap apply --yes
  … 76 lines as printed before
[exit 2]
$ reap plan
  … 72 lines as printed before
[exit 2]
  … 6 lines as printed before
```

## The built-in display settings on the Nova: its screen given, then as shipped

```
default share 0.93, auto: ['atari5200.cfg', 'colecovision.cfg', 'segacd.cfg', 'genesis.cfg', 'atarilynx.cfg', 'ngp.cfg', 'ngpc.cfg', 'tg16.cfg', 'tg-cd.cfg', 'supergrafx.cfg', 'fds.cfg', 'nes.cfg', 'sgb.cfg', 'gba.cfg', 'n64.cfg', 'neogeocd.cfg', 'sega32x.cfg', 'snes.cfg', 'atari2600.cfg', 'atarijaguar.cfg']
GFX.ini ['InternalResolution = 3', 'InternalResolution = 12', 'InternalResolution = False']
ppsspp.ini ['InternalResolution = 4']
emu.cfg ['rend.Resolution = 1440']
as shipped: []
GFX.ini ['InternalResolution = 1', 'InternalResolution = 12', 'InternalResolution = False']
ppsspp.ini []
emu.cfg ['rend.Resolution = 480']
```

## A theme's title, downloaded in ES-DE as the line says

```
$ reap plan
  … 74 lines as printed before
[exit 2]
-- you download A Title in ES-DE, which makes the folder made-up-es-de
$ reap plan
  … 74 lines as printed before
[exit 2]
```

## The example config

```
$ reap plan
  … 67 lines as printed before
[exit 2]
$ reap config show
accounts.screenscraper.password                   secret:screenscraper_password  config.yaml top level
accounts.screenscraper.username                   secret:screenscraper_username  config.yaml top level
apps.aps3e.hold                                   false                     built-in defaults
apps.aps3e.install                                false                     built-in defaults
apps.aps3e.pack_id                                aenu.aps3e                built-in defaults
apps.armsx1.hold                                  false                     built-in defaults
apps.armsx1.install                               false                     built-in defaults
apps.armsx1.pack_id                               com.nanodata.armsx        built-in defaults
apps.armsx2.hold                                  false                     built-in defaults
apps.armsx2.install                               false                     built-in defaults
apps.armsx2.pack_id                               com.armsx2                built-in defaults
apps.armsx2.settings.display.resolution_scale_max  2                         built-in chipset profile "snapdragon-8-gen-2"
apps.armsx3.hold                                  false                     built-in defaults
apps.armsx3.install                               false                     built-in defaults
apps.armsx3.pack_id                               com.armsx3                built-in defaults
apps.azahar.hold                                  false                     built-in defaults
apps.azahar.install                               false                     built-in defaults
apps.azahar.pack_id                               org.azahar_emu.azahar     built-in defaults
apps.cemu.hold                                    false                     built-in defaults
apps.cemu.install                                 false                     built-in defaults
apps.cemu.pack_id                                 info.cemu.cemu            built-in defaults
apps.dolphin.hold                                 false                     built-in defaults
apps.dolphin.install                              false                     built-in defaults
apps.dolphin.pack_id                              org.dolphinemu.dolphinemu  built-in defaults
apps.duckstation.hold                             false                     built-in defaults
apps.duckstation.install                          false                     built-in defaults
apps.duckstation.pack_id                          com.github.stenzek.duckstation  built-in defaults
apps.eden.hold                                    false                     built-in defaults
apps.eden.install                                 false                     built-in defaults
apps.eden.pack_id                                 dev.eden.eden_emulator    built-in defaults
apps.esde.hold                                    false                     built-in defaults
apps.esde.install                                 false                     built-in defaults
apps.esde.package                                 org.es_de.frontend        built-in defaults
apps.esde.raw.es_settings.xml.ScraperRegion       us                        config.yaml top level
apps.esde.theme.color_scheme                      dark-original             config.yaml top level
apps.esde.theme.name                              art-book-next-es-de       config.yaml top level
apps.esde.theme.variant                           gamelist-list-cover       config.yaml top level
apps.flycast.hold                                 false                     built-in defaults
apps.flycast.install                              false                     built-in defaults
apps.flycast.pack_id                              com.flycast.emulator      built-in defaults
apps.hakux.hold                                   false                     built-in defaults
apps.hakux.install                                false                     built-in defaults
apps.hakux.pack_id                                com.rfandango.haku_x      built-in defaults
apps.hakux.settings.display.resolution_scale_max  2                         built-in chipset profile "snapdragon-8-gen-2"
apps.melonds.hold                                 false                     built-in defaults
apps.melonds.install                              false                     built-in defaults
apps.melonds.pack_id                              me.magnum.melonds         built-in defaults
apps.nethersx2.hold                               false                     built-in defaults
apps.nethersx2.install                            false                     built-in defaults
apps.nethersx2.pack_id                            xyz.aethersx2.android     built-in defaults
apps.obtainium.hold                               false                     built-in defaults
apps.obtainium.install                            true                      built-in defaults
apps.obtainium.package                            dev.imranr.obtainium      built-in defaults
apps.obtainium.source.additionalSettings.apkFilterRegEx  fdroid                    built-in defaults
apps.obtainium.source.additionalSettings.autoApkFilterByArch  true                      built-in defaults
apps.obtainium.source.additionalSettings.fallbackToOlderReleases  true                      built-in defaults
apps.obtainium.source.additionalSettings.invertAPKFilter  true                      built-in defaults
apps.obtainium.source.additionalSettings.sortMethodChoice  date                      built-in defaults
apps.obtainium.source.overrideSource              GitHub                    built-in defaults
apps.obtainium.source.url                         https://github.com/ImranR98/Obtainium  built-in defaults
apps.pico8.hold                                   false                     built-in defaults
apps.pico8.install                                false                     built-in defaults
apps.pico8.pack_id                                io.wip.pico8              built-in defaults
apps.ppsspp.hold                                  false                     built-in defaults
apps.ppsspp.install                               false                     built-in defaults
apps.ppsspp.pack_id                               org.ppsspp.ppsspp         built-in defaults
apps.retroarch.hold                               false                     built-in defaults
apps.retroarch.install                            false                     built-in defaults
apps.retroarch.pack_id                            487343354                 built-in defaults
apps.retroarch.package                            com.retroarch.aarch64     built-in defaults
apps.retroarch.raw.retroarch.cfg.quit_press_twice  false                     config.yaml top level
apps.retroarch.settings.display.backend           vulkan                    config.yaml top level
apps.vita3k.hold                                  false                     built-in defaults
apps.vita3k.install                               false                     built-in defaults
apps.vita3k.pack_id                               org.vita3k.emulator       built-in defaults
apps.watermelonds.hold                            false                     built-in defaults
apps.watermelonds.install                         false                     built-in defaults
apps.watermelonds.pack_id                         me.magnum.melondualds     built-in defaults
apps.xemu.hold                                    false                     built-in defaults
apps.xemu.install                                 false                     built-in defaults
apps.xemu.pack_id                                 com.izzy2lost.x1box       built-in defaults
apps.xendroid.hold                                false                     built-in defaults
apps.xendroid.install                             false                     built-in defaults
apps.xendroid.pack_id                             xendroid.compose          built-in defaults
chipsets.snapdragon_865.description               Snapdragon 865, Adreno 650  built-in defaults
chipsets.snapdragon_865.soc_models                [SM8250]                  built-in defaults
chipsets.snapdragon_8_gen_2.description           Snapdragon 8 Gen 2 class, Adreno 740  built-in defaults
chipsets.snapdragon_8_gen_2.soc_models            [SM8550, QCS8550, SG8275]  built-in defaults
controller                                        Retroid Pocket Nova: xbox, retro  built-in model profile "rp-nova"
cores.a5200.builds                                [{id: a5200}]             built-in defaults
cores.bluemsx.builds                              [{id: bluemsx}]           built-in defaults
cores.fbneo.builds                                [{id: fbneo}]             built-in defaults
cores.gambatte.builds                             [{id: gambatte}]          built-in defaults
cores.gambatte.options.gambatte_gb_colorization   internal                  config.yaml top level
cores.gambatte.options.gambatte_gb_internal_palette  GB - Pocket               config.yaml top level
cores.genesis_plus_gx.builds                      [{id: genesis_plus_gx}]   built-in defaults
cores.handy.builds                                [{id: handy}]             built-in defaults
cores.mame2003_plus.builds                        [{id: mame2003_plus}]     built-in defaults
cores.mednafen_ngp.builds                         [{id: mednafen_ngp}]      built-in defaults
cores.mednafen_pce_fast.builds                    [{id: mednafen_pce_fast}]  built-in defaults
cores.mednafen_supergrafx.builds                  [{id: mednafen_supergrafx}]  built-in defaults
cores.mednafen_vb.builds                          [{id: mednafen_vb}]       built-in defaults
cores.mesen.builds                                [{id: mesen}]             built-in defaults
cores.mesen-s.builds                              [{id: mesen-s}]           built-in defaults
cores.mgba.builds                                 [{id: mgba}]              built-in defaults
cores.mupen64plus_next.builds                     [{id: mupen64plus_next_gles3, min_gles: 3}, {id: mupen64plus_next_gles2}]  built-in defaults
cores.neocd.builds                                [{id: neocd}]             built-in defaults
cores.picodrive.builds                            [{id: picodrive}]         built-in defaults
cores.pokemini.builds                             [{id: pokemini}]          built-in defaults
cores.prosystem.builds                            [{id: prosystem}]         built-in defaults
cores.snes9x.builds                               [{id: snes9x}]            built-in defaults
cores.snes9x.settings.controls.layout             nintendo                  config.yaml top level
cores.stella.builds                               [{id: stella}]            built-in defaults
cores.vice_x64sc.builds                           [{id: vice_x64sc}]        built-in defaults
cores.virtualjaguar.builds                        [{id: virtualjaguar}]     built-in defaults
cores.yabasanshiro.builds                         [{id: yabasanshiro}]      built-in defaults
device.controller_mode                            xbox                      built-in defaults
device.storage                                    /storage/emulated/0       built-in defaults
extra_apks.dir                                    extra-apks                built-in defaults
library.artwork                                   card                      config.yaml top level
library.command                                   <python> '<workspace>/copy tool/tool.py'  config.yaml top level
obtainium.github_token                            secret:obtainium_github   config.yaml top level
obtainium.import                                  true                      built-in defaults
pack.version                                      latest                    built-in defaults
settings.controls.layout                          xbox                      built-in defaults
settings.controls.on_screen                       hidden                    config.yaml top level
settings.display.aspect                           original                  built-in defaults
settings.display.integer_scale                    true                      config.yaml top level
settings.display.integer_scale_share              0.93                      built-in defaults
settings.display.resolution_scale                 auto                      built-in chipset profile "snapdragon-8-gen-2"
settings.display.resolution_scale_max             4                         built-in chipset profile "snapdragon-8-gen-2"
settings.display.resolution_target                1.5                       built-in chipset profile "snapdragon-8-gen-2"
settings.folders.roms                             /storage/1234-ABCD/ROMs (card:ROMs)  config.yaml top level
settings.folders.saves                            Save Files                built-in defaults
settings.folders.states                           Save States               built-in defaults
settings.folders.system_files                     /storage/1234-ABCD/BIOS (card:BIOS)  config.yaml top level
settings.hotkeys.exit                             start                     built-in defaults
settings.hotkeys.fast_forward                     r2                        built-in defaults
settings.hotkeys.load_state                       l1                        built-in defaults
settings.hotkeys.menu                             west                      built-in defaults
settings.hotkeys.modifier                         select                    built-in defaults
settings.hotkeys.save_state                       r1                        built-in defaults
settings.hotkeys.show_fps                         north                     built-in defaults
shaders.crt.parameters.sat                        1.05                      config.yaml top level
shaders.crt.parameters.warpY                      0.0                       built-in defaults
shaders.crt.presets                               [crt/crt-gdv-mini-ultra-trinitron]  built-in defaults
shaders.game-boy.parameters.BACKGROUND_INTENSITY  0.8                       built-in model profile "rp-nova"
shaders.game-boy.parameters.DARKEN_COLOUR         0.25                      built-in model profile "rp-nova"
shaders.game-boy.parameters.DARKEN_GRID           0.15                      built-in model profile "rp-nova"
shaders.game-boy.parameters.GRID_INTENSITY        0.9                       built-in model profile "rp-nova"
shaders.game-boy.presets                          [handheld/simpletex_lcd]  built-in defaults
shaders.game-boy-advance.parameters.brighten_lcd  6.0                       built-in model profile "rp-nova"
shaders.game-boy-advance.parameters.darken_screen  0.4                       built-in model profile "rp-nova"
shaders.game-boy-advance.parameters.mode          2.0                       built-in model profile "rp-nova"
shaders.game-boy-advance.presets                  [handheld/color-mod/gba-color, pixel-art-scaling/pixel_aa, handheld/lcd3x]  built-in defaults
shaders.game-boy-color.parameters.brighten_lcd    5.0                       built-in model profile "rp-nova"
shaders.game-boy-color.presets                    [pixel-art-scaling/pixel_aa, handheld/lcd3x]  built-in defaults
shaders.lcd-grid.presets                          [handheld/lcd-grid-v2]    built-in defaults
system_set                                        up-to-sixth-gen           built-in chipset profile "snapdragon-8-gen-2"
systems.arcade_finalburnneo.core                  fbneo                     built-in defaults
systems.arcade_finalburnneo.emulator              retroarch                 built-in defaults
systems.arcade_finalburnneo.enabled               true                      system set "up-to-sixth-gen"
systems.arcade_finalburnneo.settings.display.shader  crt                       built-in defaults
systems.arcade_mame2003plus.core                  mame2003_plus             built-in defaults
systems.arcade_mame2003plus.emulator              retroarch                 built-in defaults
systems.arcade_mame2003plus.enabled               true                      system set "up-to-sixth-gen"
systems.arcade_mame2003plus.settings.display.shader  crt                       built-in defaults
systems.atari_2600.core                           stella                    built-in defaults
systems.atari_2600.emulator                       retroarch                 built-in defaults
systems.atari_2600.enabled                        true                      system set "up-to-sixth-gen"
systems.atari_5200.core                           a5200                     built-in defaults
systems.atari_5200.emulator                       retroarch                 built-in defaults
systems.atari_5200.enabled                        true                      system set "up-to-sixth-gen"
systems.atari_7800.core                           prosystem                 built-in defaults
systems.atari_7800.emulator                       retroarch                 built-in defaults
systems.atari_7800.enabled                        true                      system set "up-to-sixth-gen"
systems.atari_jaguar.core                         virtualjaguar             built-in defaults
systems.atari_jaguar.emulator                     retroarch                 built-in defaults
systems.atari_jaguar.enabled                      true                      system set "up-to-sixth-gen"
systems.atari_lynx.core                           handy                     built-in defaults
systems.atari_lynx.emulator                       retroarch                 built-in defaults
systems.atari_lynx.enabled                        true                      system set "up-to-sixth-gen"
systems.cbs_colecovision.core                     bluemsx                   built-in defaults
systems.cbs_colecovision.emulator                 retroarch                 built-in defaults
systems.cbs_colecovision.enabled                  true                      system set "up-to-sixth-gen"
systems.commodore_64.core                         vice_x64sc                built-in defaults
systems.commodore_64.emulator                     retroarch                 built-in defaults
systems.commodore_64.enabled                      true                      system set "up-to-sixth-gen"
systems.microsoft_xbox.emulator                   hakux                     built-in defaults
systems.microsoft_xbox.enabled                    true                      system set "up-to-sixth-gen"
systems.microsoft_xbox_360.emulator               xendroid                  built-in defaults
systems.microsoft_xbox_360.enabled                false                     built-in defaults
systems.nec_supergrafx.core                       mednafen_supergrafx       built-in defaults
systems.nec_supergrafx.emulator                   retroarch                 built-in defaults
systems.nec_supergrafx.enabled                    true                      system set "up-to-sixth-gen"
systems.nec_turbografx_16.core                    mednafen_pce_fast         built-in defaults
systems.nec_turbografx_16.emulator                retroarch                 built-in defaults
systems.nec_turbografx_16.enabled                 true                      system set "up-to-sixth-gen"
systems.nec_turbografx_16.settings.display.shader  crt                       built-in defaults
systems.nec_turbografx_cd.core                    mednafen_pce_fast         built-in defaults
systems.nec_turbografx_cd.emulator                retroarch                 built-in defaults
systems.nec_turbografx_cd.enabled                 true                      system set "up-to-sixth-gen"
systems.nec_turbografx_cd.settings.display.shader  crt                       built-in defaults
systems.nintendo_3ds.emulator                     azahar                    built-in defaults
systems.nintendo_3ds.enabled                      false                     built-in defaults
systems.nintendo_64.core                          mupen64plus_next          built-in defaults
systems.nintendo_64.emulator                      retroarch                 built-in defaults
systems.nintendo_64.enabled                       true                      system set "up-to-sixth-gen"
systems.nintendo_ds.emulator                      watermelonds              built-in defaults
systems.nintendo_ds.enabled                       true                      system set "up-to-sixth-gen"
systems.nintendo_famicom_disk_system.core         mesen                     built-in defaults
systems.nintendo_famicom_disk_system.emulator     retroarch                 built-in defaults
systems.nintendo_famicom_disk_system.enabled      true                      system set "up-to-sixth-gen"
systems.nintendo_game_boy.core                    gambatte                  built-in defaults
systems.nintendo_game_boy.emulator                retroarch                 built-in defaults
systems.nintendo_game_boy.enabled                 true                      system set "up-to-sixth-gen"
systems.nintendo_game_boy.settings.display.shader  game-boy                  built-in defaults
systems.nintendo_game_boy_advance.core            mgba                      built-in defaults
systems.nintendo_game_boy_advance.emulator        retroarch                 built-in defaults
systems.nintendo_game_boy_advance.enabled         true                      system set "up-to-sixth-gen"
systems.nintendo_game_boy_color.core              gambatte                  built-in defaults
systems.nintendo_game_boy_color.emulator          retroarch                 built-in defaults
systems.nintendo_game_boy_color.enabled           true                      system set "up-to-sixth-gen"
systems.nintendo_gamecube.emulator                dolphin                   built-in defaults
systems.nintendo_gamecube.enabled                 true                      system set "up-to-sixth-gen"
systems.nintendo_nes.core                         mesen                     built-in defaults
systems.nintendo_nes.emulator                     retroarch                 built-in defaults
systems.nintendo_nes.enabled                      true                      system set "up-to-sixth-gen"
systems.nintendo_nes.settings.display.shader      crt                       built-in defaults
systems.nintendo_pokemon_mini.core                pokemini                  built-in defaults
systems.nintendo_pokemon_mini.emulator            retroarch                 built-in defaults
systems.nintendo_pokemon_mini.enabled             true                      system set "up-to-sixth-gen"
systems.nintendo_snes.core                        snes9x                    built-in defaults
systems.nintendo_snes.emulator                    retroarch                 built-in defaults
systems.nintendo_snes.enabled                     true                      system set "up-to-sixth-gen"
systems.nintendo_snes.settings.display.shader     crt                       built-in defaults
systems.nintendo_super_game_boy.core              mesen-s                   built-in defaults
systems.nintendo_super_game_boy.emulator          retroarch                 built-in defaults
systems.nintendo_super_game_boy.enabled           true                      system set "up-to-sixth-gen"
systems.nintendo_switch.emulator                  eden                      built-in defaults
systems.nintendo_switch.enabled                   false                     built-in defaults
systems.nintendo_virtual_boy.core                 mednafen_vb               built-in defaults
systems.nintendo_virtual_boy.emulator             retroarch                 built-in defaults
systems.nintendo_virtual_boy.enabled              true                      system set "up-to-sixth-gen"
systems.nintendo_wii.emulator                     dolphin                   built-in defaults
systems.nintendo_wii.enabled                      false                     built-in defaults
systems.nintendo_wiiu.emulator                    cemu                      built-in defaults
systems.nintendo_wiiu.enabled                     false                     built-in defaults
systems.pico_8.emulator                           pico8                     built-in defaults
systems.pico_8.enabled                            false                     built-in defaults
systems.sega_32x.core                             picodrive                 built-in defaults
systems.sega_32x.emulator                         retroarch                 built-in defaults
systems.sega_32x.enabled                          true                      system set "up-to-sixth-gen"
systems.sega_32x.settings.display.shader          crt                       built-in defaults
systems.sega_cd.core                              genesis_plus_gx           built-in defaults
systems.sega_cd.emulator                          retroarch                 built-in defaults
systems.sega_cd.enabled                           true                      system set "up-to-sixth-gen"
systems.sega_cd.settings.display.shader           crt                       built-in defaults
systems.sega_dreamcast.emulator                   flycast                   built-in defaults
systems.sega_dreamcast.enabled                    true                      system set "up-to-sixth-gen"
systems.sega_game_gear.core                       genesis_plus_gx           built-in defaults
systems.sega_game_gear.emulator                   retroarch                 built-in defaults
systems.sega_game_gear.enabled                    true                      system set "up-to-sixth-gen"
systems.sega_game_gear.settings.display.shader    lcd-grid                  built-in defaults
systems.sega_genesis.core                         genesis_plus_gx           built-in defaults
systems.sega_genesis.emulator                     retroarch                 built-in defaults
systems.sega_genesis.enabled                      true                      system set "up-to-sixth-gen"
systems.sega_genesis.settings.display.shader      crt                       built-in defaults
systems.sega_master_system.core                   genesis_plus_gx           built-in defaults
systems.sega_master_system.emulator               retroarch                 built-in defaults
systems.sega_master_system.enabled                true                      system set "up-to-sixth-gen"
systems.sega_master_system.settings.display.shader  crt                       config.yaml top level
systems.sega_naomi.emulator                       flycast                   built-in defaults
systems.sega_naomi.enabled                        true                      system set "up-to-sixth-gen"
systems.sega_saturn.core                          yabasanshiro              built-in defaults
systems.sega_saturn.emulator                      retroarch                 built-in defaults
systems.sega_saturn.enabled                       true                      system set "up-to-sixth-gen"
systems.sega_sg_1000.core                         genesis_plus_gx           built-in defaults
systems.sega_sg_1000.emulator                     retroarch                 built-in defaults
systems.sega_sg_1000.enabled                      true                      system set "up-to-sixth-gen"
systems.snk_neo_geo.core                          fbneo                     built-in defaults
systems.snk_neo_geo.emulator                      retroarch                 built-in defaults
systems.snk_neo_geo.enabled                       true                      system set "up-to-sixth-gen"
systems.snk_neo_geo_cd.core                       neocd                     built-in defaults
systems.snk_neo_geo_cd.emulator                   retroarch                 built-in defaults
systems.snk_neo_geo_cd.enabled                    true                      system set "up-to-sixth-gen"
systems.snk_neo_geo_cd.settings.display.shader    crt                       built-in defaults
systems.snk_neo_geo_pocket.core                   mednafen_ngp              built-in defaults
systems.snk_neo_geo_pocket.emulator               retroarch                 built-in defaults
systems.snk_neo_geo_pocket.enabled                true                      system set "up-to-sixth-gen"
systems.snk_neo_geo_pocket_color.core             mednafen_ngp              built-in defaults
systems.snk_neo_geo_pocket_color.emulator         retroarch                 built-in defaults
systems.snk_neo_geo_pocket_color.enabled          true                      system set "up-to-sixth-gen"
systems.snk_neo_geo_pocket_color.settings.display.shader  lcd-grid                  built-in defaults
systems.sony_playstation.emulator                 duckstation               built-in defaults
systems.sony_playstation.enabled                  true                      system set "up-to-sixth-gen"
systems.sony_playstation_2.emulator               armsx2                    built-in defaults
systems.sony_playstation_2.enabled                true                      system set "up-to-sixth-gen"
systems.sony_playstation_3.emulator               aps3e                     built-in defaults
systems.sony_playstation_3.enabled                false                     built-in defaults
systems.sony_playstation_portable.emulator        ppsspp                    built-in defaults
systems.sony_playstation_portable.enabled         true                      system set "up-to-sixth-gen"
systems.sony_playstation_vita.emulator            vita3k                    built-in defaults
systems.sony_playstation_vita.enabled             false                     built-in defaults
updates.apps                                      true                      built-in defaults
updates.cores                                     true                      built-in defaults
[exit 0]
```

## config show, options, keys; doctor; devices

```
$ reap config show
  … 34 lines as printed before
apps.esde.raw.es_settings.xml.ScreensaverTimer    300000                    config.yaml top level
apps.esde.raw.es_settings.xml.StartupSystem       snes                      config.yaml top level
apps.esde.theme.name                              made-up-es-de             config.yaml top level
apps.esde.theme.variant                           list                      config.yaml top level
  … 91 lines as printed before
settings.display.integer_scale_share              0.9                       config.yaml top level
settings.display.resolution_scale                 3                         config.yaml top level
  … 58 lines as printed before
systems.commodore_64.options.vice_mapper_x        RETROK_RETURN             config.yaml top level
  … 75 lines as printed before
systems.sega_game_gear.options.genesis_plus_gx_overscan  full                      config.yaml top level
  … 23 lines as printed before
systems.snk_neo_geo_cd.library.set                none                      config.yaml top level
  … 10 lines as printed before
systems.sony_playstation.library.set              minimal                   config.yaml top level
  … 10 lines as printed before
[exit 0]
$ reap config options gambatte
gambatte: 32 options, set under cores.gambatte.options, or systems.<system>.options for one system that runs on it
gambatte_audio_resampler
  menu     Audio Resampler
  choices  sinc, cc (Cosine)
  default  sinc
gambatte_dark_filter_level
  menu     Dark Filter Level (%)
  choices  0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50
  default  0
gambatte_gb_bootloader
  menu     Use Official Bootloader (Restart Required)
  … the rest of the list left out here
[exit 0]
$ reap config options genesis_plus_gx
genesis_plus_gx: 62 options, set under cores.genesis_plus_gx.options, or systems.<system>.options for one system that runs on it
genesis_plus_gx_add_on
  menu     CD add-on (MD mode) (Requires Restart)
  choices  auto, sega/mega cd, megasd, none
  default  auto
genesis_plus_gx_addr_error
  menu     68K Address Error
  choices  enabled, disabled
  default  enabled
genesis_plus_gx_aspect_ratio
  menu     Core-Provided Aspect Ratio
  … the rest of the list left out here
[exit 0]
$ reap config options vice_x64sc
vice_x64sc: 114 options, set under cores.vice_x64sc.options, or systems.<system>.options for one system that runs on it
vice_analogmouse
  menu     Input > Analog Stick Mouse
  choices  disabled, left (Left Analog), right (Right Analog), both (Both Analogs)
  default  left
vice_analogmouse_deadzone
  menu     Input > Analog Stick Mouse Deadzone
  choices  0 (0%), 5 (5%), 10 (10%), 15 (15%), 20 (20%), 25 (25%), 30 (30%), 35 (35%), 40 (40%), 45 (45%), 50 (50%)
  default  20
vice_analogmouse_speed
  menu     Input > Left Analog Stick Mouse Speed
  … the rest of the list left out here
[exit 0]
$ reap config options nope
reap: error: reap has no facts of a core `nope`, so it knows none of its options (the cores it has facts of: a5200, bluemsx, fbneo, gambatte, genesis_plus_gx, handy, mame2003_plus, mednafen_ngp, mednafen_pce_fast, mednafen_supergrafx, mednafen_vb, mesen, mesen-s, mgba, mupen64plus_next, neocd, picodrive, pokemini, prosystem, snes9x, stella, vice_x64sc, virtualjaguar, yabasanshiro)
[exit 1]
$ reap config keys esde
esde: 204 keys; a key goes under apps.esde.raw.<file>
es_settings.xml  AlternativeEmulatorPerGame                   OTHER SETTINGS: ENABLE ALTERNATIVE EMULATORS PER GAME                                                         true (default), false
es_settings.xml  ApplicationLanguage                          UI SETTINGS: APPLICATION LANGUAGE                                                                             automatic (default), en_US (ENGLISH (UNITED STATES)), en_GB (ENGLISH (UNITED KINGDOM)), bs_BA (BOSANSKI), ca_ES (CATALÀ), cs_CZ (ČEŠTINA), de_DE (DEUTSCH), es_ES (ESPAÑOL (ESPAÑA)), fr_FR (FRANÇAIS), hr_HR (HRVATSKI), it_IT (ITALIANO), nl_NL (NEDERLANDS), pl_PL (POLSKI), pt_BR (PORTUGUÊS (BRASIL)), pt_PT (PORTUGUÊS (PORTUGAL)), ro_RO (ROMÂNĂ), ru_RU (РУССКИЙ), sr_RS (SRPSKI), sv_SE (SVENSKA), vi_VN (TIẾNG VIỆT), ar_SA (العربية), ja_JP (日本語), ko_KR (한국어), zh_CN (简体中文), zh_TW (繁體中文)
es_settings.xml  ApplicationRelease                                                                                                                                         a whole number (default 0)
es_settings.xml  ApplicationUpdaterDownloadDirectory                                                                                                                        text (default '')
es_settings.xml  ApplicationUpdaterFrequency                  OTHER SETTINGS: CHECK FOR APPLICATION UPDATES                                                                 always (default), daily, weekly, monthly, never
es_settings.xml  ApplicationUpdaterLastCheck                                                                                                                                text (default '')
es_settings.xml  AudioDriver                                  SOUND SETTINGS: AUDIO DRIVER (REQUIRES RESTART)                                                               openslES (OPENSL ES, default), AAudio
es_settings.xml  BackEventAppExit                             OTHER SETTINGS: BACK BUTTON/BACK SWIPE EXITS APP                                                              true (default), false
es_settings.xml  CollectionCustomGrouping                     GAME COLLECTION SETTINGS: GROUP CUSTOM COLLECTIONS                                                            unthemed (IF UNTHEMED, default), always, never
es_settings.xml  CollectionSystemsAuto                        GAME COLLECTION SETTINGS: AUTOMATIC GAME COLLECTIONS                                                          text (default '')
  … the rest of the list left out here
[exit 0]
$ reap config keys esde scraper
esde: 55 of its 204 keys have 'scraper'; a key goes under apps.esde.raw.<file>
es_settings.xml  MiximageBoxSize                    SCRAPER > MIXIMAGE SETTINGS: BOX SIZE                                         small, medium (default), large
es_settings.xml  MiximageCoverFallback              SCRAPER > MIXIMAGE SETTINGS: USE COVER IMAGE IF 3D BOX IS MISSING             true (default), false
es_settings.xml  MiximageFileFormat                 SCRAPER > MIXIMAGE SETTINGS: MIXIMAGE FILE FORMAT                             png (default), webp
es_settings.xml  MiximageGenerate                   SCRAPER > MIXIMAGE SETTINGS: GENERATE MIXIMAGES WHEN SCRAPING                 true (default), false
es_settings.xml  MiximageIncludeBox                 SCRAPER > MIXIMAGE SETTINGS: INCLUDE BOX IMAGE                                true (default), false
es_settings.xml  MiximageIncludeMarquee             SCRAPER > MIXIMAGE SETTINGS: INCLUDE MARQUEE IMAGE                            true (default), false
es_settings.xml  MiximageIncludePhysicalMedia       SCRAPER > MIXIMAGE SETTINGS: INCLUDE PHYSICAL MEDIA IMAGE                     true (default), false
es_settings.xml  MiximageOverwrite                  SCRAPER > MIXIMAGE SETTINGS: OVERWRITE MIXIMAGES (SCRAPER/OFFLINE GENERATOR)  true (default), false
es_settings.xml  MiximagePhysicalMediaSize          SCRAPER > MIXIMAGE SETTINGS: PHYSICAL MEDIA SIZE                              small, medium (default), large
es_settings.xml  MiximageRemoveLetterboxes          SCRAPER > MIXIMAGE SETTINGS: REMOVE LETTERBOXES FROM SCREENSHOTS              true (default), false
  … the rest of the list left out here
[exit 0]
$ reap config keys obtainium github
obtainium: 1 of its 91 keys has 'github'; reap sets none of them, so the config takes no apps.obtainium.raw
FlutterSharedPreferences.xml  github-creds  a secret
Of obtainium's 91 keys, reap's scan has the choices of 13.
reap's scan of obtainium has no key's name on screen or menu.
A key without choices shows the kind of value it takes.
[exit 0]
$ reap config keys duckstation
reap: error: reap has no stored scan of an app `duckstation`, so it knows none of its keys (the apps it has one of: armsx2, dolphin, esde, flycast, hakux, melonds, obtainium, ppsspp, retroarch, watermelonds)
[exit 1]
$ reap doctor
  … 3 lines as printed before
ok    secrets: 3 named in your config; 3 in <workspace>/secrets.yaml
  … 5 lines as printed before
[exit 0]
$ reap devices
NOVA0001  (NOVA0001)
  model      Moorechip Retroid Pocket Nova (codename kalama)
  chipset    QCS8550 -> snapdragon_8_gen_2 (Snapdragon 8 Gen 2 class, Adreno 740)
  android    SDK 33, ABIs arm64-v8a
  profiles   built-in: snapdragon-8-gen-2, rp-nova; config.yaml: none
[exit 0]
  … 1 line as printed before
```

## The real theme list, one real theme, doctor against GitHub

```
$ reap plan
  … 1 line as printed before
downloading the theme art-book-next-es-de from github.com, which can take minutes
  … 38 lines as printed before
  fetch theme      esde           art-book-next-es-de from esde's theme list (github.com/anthonycaccese/art-book-next-es-de), downloaded to this computer
  copy theme       esde           art-book-next-es-de -> /storage/emulated/0/ES-DE/themes   (226.7 MB, 1,414 files)
  set              esde           es_settings.xml          Theme                          'linear-es-de' -> 'art-book-next-es-de'   (apps.esde.theme)
  set              esde           es_settings.xml          ThemeVariant                   '' -> 'gamelist-list-cover'   (apps.esde.theme)
  set              esde           es_settings.xml          ThemeColorScheme               '' -> 'dark-original'   (apps.esde.theme)
  set              esde           es_settings.xml          ThemeFontSize                  '' -> 'medium'   (apps.esde.theme)
  set              esde           es_settings.xml          ThemeAspectRatio               'automatic' -> '16:9'   (apps.esde.theme)
  record           esde           es_settings.xml          ThemeTransitions   (as wanted already; reap records it)
  … 33 lines as printed before
[exit 2]
$ reap apply --yes
  … 80 lines as printed before
copying the theme art-book-next-es-de (226.7 MB) to the device, which can take minutes
  … 2 lines as printed before
  ok    esde: copied art-book-next-es-de to /storage/emulated/0/ES-DE/themes
  … 3 lines as printed before
[exit 2]
$ reap plan
  … 71 lines as printed before
[exit 2]
$ reap doctor
  … 6 lines as printed before
ok    github: 60 of 60 API requests left (anonymous; set GITHUB_TOKEN for more)
FAIL  obtainium.github_token: secret:obtainium_github: GitHub refuses it: it's mistyped, has expired or was revoked
  … 1 line as printed before
[exit 1]
$ reap doctor
  … 3 lines as printed before
ok    secrets: 2 named in your config; 3 in <workspace>/secrets.yaml
  … 4 lines as printed before
[exit 0]
REAL
('https://gitlab.com/es-de/themes/themes-list/-/raw/HEAD/themes.json', 200, 'no token')
('https://github.com/anthonycaccese/art-book-next-es-de/archive/HEAD.zip', 200, 'no token')
('https://api.github.com/rate_limit', 200, 'no token')
('https://api.github.com/rate_limit', 401, 'made-up token')
('https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/.index-extended', 200, 'no token')
  … 3 lines as printed before
```

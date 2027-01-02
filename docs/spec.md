# reap: specification

Read this first, every session. It lists what reap does: each feature, **how** it works, and **why**
it works that way. Each feature links to the topic doc that holds the details. When a feature changes,
change it here first and then in its topic doc. Every fact lives in exactly one topic doc, so this file
only summarises. How the code is organised is in [architecture.md](architecture.md).

**Status:** revision 1 covers installation (features 1–11). Revision 2, app settings (features 12–14), is specified and
partly built, and so is copying your library (feature 15). Updated 2027-01-01.

- **Declaring settings (12) is built:** `settings.json`, the default scheme, validation of settings, overrides, an app's own
  keys, secrets by name, an account, ES-DE's theme, a core's options and `data_folder`, `reap config show`,
  `reap config options` and `reap config keys`.
- **Knowing each app's keys (13) is built for nine apps:** RetroArch, ES-DE, PPSSPP, melonDS, WatermelonDS, hakuX, ARMSX2,
  Dolphin and Flycast each have a scanner, a stored scan and a mapping. DuckStation and NetherSX2, with no public source,
  have a mapping that says every setting is by hand. Obtainium, which is no emulator, has a scanner and a stored scan too, and
  reap sets nothing in it. Also built are the cores' facts (`reap-scan cores`), the folder table
  (`reap-scan folders import`), the model probe (`reap-scan models`) and the shader pack's facts (`reap-scan shaders`).
  The four target models' controller facts are imported from the earlier probe; reap has probed the Nova's triggers and
  read the RP5's screen.
- **Writing them (14) is built for the file and by-hand routes.** reap writes keys for RetroArch, ES-DE, PPSSPP, Dolphin and
  Flycast; every setting of melonDS, WatermelonDS, hakuX and ARMSX2 is private, so by hand. The step also covers:
  - an app's own keys, `apps.<app>.raw`: written where adb can, else an instruction;
  - reading back what is by hand, from the settings copy ARMSX2 keeps;
  - the controller mode, and the controller binds and hotkeys, with the key or the file that ties an app's buttons to the pad;
  - the folders: one to pick, such as a ROM folder for each enabled system, stays listed until the app holds it;
  - RetroArch's per-core and per-system files, and ES-DE's emulator for each enabled system;
  - ES-DE's theme and its choices, for a theme that is on the device, or that reap copies there from your workspace's `themes/` or downloads from the
    list ES-DE's own downloader uses; and its ScreenScraper account;
  - ES-DE's settings left as you set them, where you changed one in ES-DE since reap wrote it;
  - a core's own options, for the core or for one system on it, in RetroArch's options files; one you changed on the device since
    is left;
  - the resolution of the Nintendo 64, Jaguar and Saturn cores, which reaches each as one of its own options;
  - a shader for a system, a core or all of RetroArch, from RetroArch's own shader pack: a look is one pack preset or
    several;
  - system files: copied for RetroArch, Dolphin and Flycast, a pick for WatermelonDS, melonDS and ARMSX2, and named for
    DuckStation, with a warning where one of these apps can't run a system without a file you don't have;
  - an app's first run, where it needs no taps, and `plan`'s warning about files left in an old folder, with `reap apply
    --move-files`.
- **Copying your library (15) is built:** reap asks your copy tool what is left to copy, checks that the two agree on the
  folders, and says what fits. `apply` has the tool copy the system files before it sets the apps up, and `plan` counts on them; the
  games and the artwork are copied at the end.
- **Obtainium's GitHub token (8) is built as far as the config:** `obtainium.github_token` names it and `reap doctor` checks it with GitHub.
- **Not built yet:**
  - handing Obtainium that token: `plan` says that it isn't sent;
  - core options where RetroArch keeps every core's in one file (`global_core_options`): `plan` says which it leaves out;
  - the import and automation routes;
  - writing a folder into a key that holds a list of them;
  - the device probe for apps with no public source;
  - the other apps' scanners and mappings: Azahar, Cemu, Eden, Vita3K, aPS3e, Xendroid and Pico8, each a system's default
    emulator, and Xemu, ARMSX1 and ARMSX3. reap installs these and sets nothing in them;
  - the nightly run in [Maintenance](#maintenance).

What still has to be seen on a device is in [devices.md](topics/devices.md#open-checks).

## What reap is

reap is a command-line tool that runs on a computer. Over ADB, it installs and configures emulation
apps on Android retro handhelds such as Retroid, AYN, AYANEO and Anbernic devices. It is a public tool:
documented, and configurable at every level. Its target models are the Retroid Pocket 5, Retroid
Pocket Nova, AYN Thor and AYANEO Pocket DMG. [devices.md](topics/devices.md) records what was
checked, and on which device.

## Terms

- **Device:** one physical handheld you connect, identified by its **serial** (`ro.serialno`), as in
  `adb devices`. Everything reap does in a run, it does to a device.
- **Model:** a product, such as every Retroid Pocket 5. It is identified by `ro.product.model`,
  narrowed by the manufacturer and the **codename** (`ro.product.device`, such as `thor`) when two
  products share a model string.
- **Chipset family:** every SoC part number built from the same silicon, such as
  `snapdragon_8_gen_2`.
- **Profile:** settings plus a `match:` on a chipset family, a model or a serial. reap has built-in
  profiles for its target models and for their two chipset families, and yours can match any of the three.
- **System set:** a named list of systems that ships with reap, such as `up-to-sixth-gen`. `system_set` picks one.
- **Target model:** a model with a built-in profile, and one reap is checked against. The checks test
  Android and app behaviour rather than the handheld, so while the target models share an Android
  version, one test device stands for all of them ([devices.md](topics/devices.md#target-models)).
- **Secret:** a value reap never prints: a password, a token, a stream key, or the name that goes with one. The config names it
  and never holds it.
- **Setting:** one of reap's own settings, such as `hotkeys.save_state`, written once in reap's terms and
  defined in `settings.json`. reap translates it into each app's keys.
- **Key:** an entry in an app's own file, located by its **key path**: the section and name in an INI
  file, the nested names in YAML, TOML or XML, the bare name in RetroArch's cfg. An app's keys are what
  `reap-scan` records.
- **Place:** a folder or file of an app that reap finds or changes. A folder's **purpose** says what reap
  uses it for: `data`, `roms`, `bios`, `saves`, `states` or `firmware`.
- **System files:** the BIOS, firmware and disk images an emulator needs, which you supply.
- **Settings copy:** a file adb can reach that an app writes from its own private keys, such as ARMSX2's
  `armsx2-settings.json`.
- **Stored scan:** `<app>.scan.json`, an app's places and keys, and for a frontend such as ES-DE the systems
  it lists, as `reap-scan` read them from its source at a release.
- **Mapping:** `<app>.yaml`, for one app, the **route** each setting takes to reach it: a file reap writes,
  the app's own import, automation over adb, or by hand.
- **Library:** your games, system files and artwork, on a machine of yours. Your **copy tool** copies it to a device, and a
  **set** is one of the versions of a system's games it offers.
- **Step:** one stage of a run: apps, grants, cores, library files, settings, library artwork, Obtainium import, library games. Something reap asks you to
  do yourself is an **instruction**; what automation does over adb is its **actions**.
- **Tier:** one of the seven sources of the config waterfall. A **layer** is a level of reap's code.
- **Revision:** a numbered stage of reap's scope: revision 1 is installation, revision 2 is settings.
- **People:** "you" is whoever runs reap. A **maintainer** keeps reap's data current with `reap-scan`. "The
  earlier project" is `retro-emulation-scripts`, whose findings seeded reap's data.

## Features

### 1. Desired-state config

- **How:** `config.yaml` says what each device should have. `reap plan` lists every change and why it
  is needed. `reap apply` makes exactly those changes once you confirm. Run `plan` again afterwards
  and it lists nothing but what is left for you to do, such as a folder you haven't picked yet.
- **Why:** running reap again is always safe, and nothing happens to a device that you didn't see first.
- **Details:** [install.md](topics/install.md), [cli.md](topics/cli.md)

### 2. Config waterfall

- **How:** settings come from seven tiers. From lowest to highest:
  1. built-in defaults
  2. built-in chipset profiles
  3. built-in model profiles
  4. the top level of your config
  5. your chipset profiles
  6. your model profiles
  7. your serial profiles.

  Any of your tiers beats any built-in tier, and a more specific match beats a general one. Maps
  merge; other values replace, but the part numbers you give a chipset family add to its own.
  `reap config show` names the tier, or the system set, behind every value.
- **Why:**
  - one config covers many devices;
  - shared hardware gets sensible defaults;
  - you override at the level you mean;
  - the provenance answers "why did it do that?".
- **Details:** [configuration.md](topics/configuration.md)

### 3. Chipset families

- **How:** a table maps SoC part numbers (from `ro.soc.model`) to families. For example,
  `snapdragon_8_gen_2` covers SM8550, QCS8550 and SG8275. You can add families, and part numbers to
  the built-in ones.
- **Why:** the same silicon ships under several part numbers (retail, IoT, gaming bins) and needs the
  same treatment. Model profiles alone don't scale to a public list of models.
- **Details:** [configuration.md](topics/configuration.md), [defaults.md](topics/defaults.md)

### 4. Systems with default emulators

- **How:** there are 49 system IDs, named `<maker>_<system>` (`nintendo_snes`, `sony_playstation_2`).
  Each has a built-in default emulator, plus a core when that emulator is RetroArch, and you can change the
  emulator or core at any tier.

  Which systems are on comes from a **system set** and from you. `system_set: up-to-sixth-gen` turns on the 41 systems up to the
  GameCube, PS2 and Xbox, with the DS and PSP. The built-in Snapdragon 865 and 8 Gen 2 profiles pick it, so all four target
  models get those systems with no config. `systems.<system>.enabled` in your config adds or removes one, and
  `system_set: none` turns on only what you name.
- **Why:**
  - people think in systems, not apps;
  - what a device can run is its chipset's matter, so a chipset profile picks the set; which systems make up an era is the
    same everywhere, so the list is written once and named;
  - a newer system's emulator is installed only when you ask for that system;
  - each ID has one folder under `folders.roms` in the folder table (feature 13), which a file per system
    follows;
  - the defaults make a nearly empty config useful.
- **Details:** [defaults.md](topics/defaults.md)

### 5. Install apps from the Obtainium Emulation Pack

- **How:**
  1. reap fetches the latest release of the
     [Obtainium Emulation Pack](https://github.com/RJNY/Obtainium-Emulation-Pack), or a pinned tag, and
     takes its pack file, the one file that serves every device.
  2. It resolves each app it needs to a single APK on the computer, using the pack's own rules.
  3. It downloads the APK over HTTPS and reads the package, version and signer from the APK.
  4. It installs the APK with `adb install`.

  The build matters. For RetroArch, the pack's source is the libretro buildbot build, which targets an
  old SDK so that it can use legacy storage and reach every folder. The Play Store build can't
  ([retroarch.md](topics/retroarch.md#which-retroarch)).
- **Why:** the pack is a maintained catalogue of official sources and is tested daily, so reap keeps
  no download URLs of its own. Installing from the computer needs no taps on the device.
- **Details:** [pack.md](topics/pack.md), [install.md](topics/install.md)

### 6. Extra APKs

- **How:** every `*.apk` in `extra-apks/` is installed on every device. reap reads the app's identity
  from the APK. If it has the same package as a pack app, reap installs the extra APK instead. If it has
  the package of an app in reap's catalog, it goes by that app's name, so that app's settings reach it:
  ES-DE is in the catalog by its package alone, and comes only from `extra-apks/`.
- **Why:** some apps aren't in the pack; ES-DE, for example, is paid. You bring the file, and reap
  never downloads or redistributes paid apps.
- **Details:** [install.md](topics/install.md)

### 7. RetroArch cores

- **How:** for every enabled system that runs on RetroArch, reap downloads the core from the libretro
  buildbot, which is where RetroArch's own updater gets it. reap checks the core against the
  buildbot's CRC and hands it to RetroArch's exported `CoreSideloadActivity`. It confirms success in
  logcat, and keeps a record of installed cores for each device on the computer. `plan` warns that
  installing cores closes RetroArch.
- **Why:** cores live in RetroArch's private storage, which nothing but RetroArch can write without
  root. The sideload activity is RetroArch's own way to install a core over ADB. `plan` warns because
  a sideload starts RetroArch and reap force-stops it, so a game left open in RetroArch would be closed.
- **Details:** [retroarch.md](topics/retroarch.md)

### 8. Obtainium hand-off

- **How:** reap installs Obtainium and grants it permission to install apps. It then sends the whole
  pack, every entry exactly as published, as an `obtainium://apps/…` link. You tap Continue in
  Obtainium's Import apps dialog on the device. A pack too long for one link goes as several, with a dialog to
  confirm for each, and `plan` says how many. `apply` waits up to a minute for the tap and reads Obtainium's own app list to
  see that it took. A missed tap stays in `plan` until the list has the apps. A new pack release sends only the entries it adds
  or changes, so an app you removed from Obtainium stays removed. A reset device or a reinstalled Obtainium gets the whole pack again. Where
  reap can't read the list, it says so and goes by its record of what it sent. A scanner reads Obtainium's own settings and its
  import from a file, and nothing uses either yet.

  `obtainium.github_token` names a GitHub token for Obtainium's own update checks, as a secret (feature 12). It is never filled in from the
  `GITHUB_TOKEN` reap itself uses. `reap doctor` asks GitHub with each different one in your config, but for one a command gives, and says how much is left, or that GitHub refuses it. reap can't
  hand it to Obtainium yet, and `plan` says so.
- **Why:** the device can then keep itself updated without a computer, as the pack intends. A new pack
  release can only be taken up by importing its entries again, so reap sends them as published rather
  than building a list of its own. Without a token GitHub answers 60 requests an hour, fewer than the pack has GitHub entries, and Obtainium goes on without a
  token that has expired and doesn't say so.
- **Details:** [obtainium.md](topics/obtainium.md)

### 9. Updates from either side

- **How:**
  - `reap apply` upgrades an app when a higher versionCode resolves, and re-sideloads a core whose CRC
    has changed.
  - Obtainium updates the same apps on the device. An app whose pack id is a placeholder, such as
    RetroArch, needs one Install tap in Obtainium first.
  - `hold` freezes one app, and switches turn app or core updates off.
  - Nothing is ever downgraded.
- **Why:** you choose whether updates come from the computer or the device. versionCode is the only
  version number that compares across every source.
- **Details:** [install.md](topics/install.md), [obtainium.md](topics/obtainium.md)

### 10. Safety

- **How:**
  - reap never uninstalls, downgrades or clears an app's data;
  - it deletes no file on the device except its own staged copies, and moves files only when you tell it
    to, with `--move-files`, never over a file already there and never out of a folder something else uses
    ([writing.md](topics/writing.md#moving-files-when-a-folder-changes));
  - it copies your system files to an app, never over a file already there
    ([writing.md](topics/writing.md#system-files));
  - a signer mismatch blocks that app and says why;
  - downloads use HTTPS only and send the headers a browser sends.
- **Why:** saves live inside the apps, so uninstalling destroys them. A public tool must not do
  irreversible things on its own.
- **Details:** [install.md](topics/install.md)

### 11. Honest status

- **How:**
  - anything reap can't check is reported as unverified;
  - facts about the target models that haven't been confirmed are kept as open checks;
  - facts about other projects' apps cite the source they came from.
- **Why:** a run must never report "done" for something nobody checked.
- **Details:** [devices.md](topics/devices.md)

### 12. App settings in config

- **How:**
  - `settings:` holds the settings: hotkeys, controls, folders and display, in reap's own terms. Buttons
    are named by their position on the handheld. reap ships a default scheme, so a near-empty config
    configures every app reap has a mapping for. A setting with no default, such as whether the on-screen controls are
    drawn, is left to each app until you set it.
  - Each app, core and system can override the settings for itself (folders only per app). An app also takes its
    own keys, which beat a setting that writes the same key. `reap config keys <app>` lists them, each with its choices, the app's name for it
    and its menu, as far as the app's scan has them, and takes a word to look for. A value that isn't one of a key's choices is refused when the config loads.
  - A secret key, such as an app's password or Obtainium's GitHub token, takes the name of a secret and never the value: `secret:<name>` for an
    entry of `secrets.yaml`, `env:<NAME>` for an environment variable, `command:<command line>` for what a password manager's own
    command prints, or `none`. A value typed there is refused. `secrets.yaml` is beside `config.yaml`, and where your workspace
    is in git, reap reads it only if git ignores it.
  - An account of yours is `accounts.<name>`, with a user name and a password that each name a secret. Today there is one,
    `screenscraper`, which ES-DE's scraper takes. It reaches only the apps that have it, and one with a part missing is refused.
  - A RetroArch core takes its own options, by the core's names for them and for their values, for the core or for one system
    on it. `reap config options <core>` lists a core's options, their choices and their defaults. An option or a value the
    core hasn't got is refused before anything reaches a device: a core's when the config loads, a system's once the tiers have
    merged. One a system can't use, because it runs on another core or in another
    app, is only unused, and `reap config show` marks it.
  - One of reap's settings can reach a core as one of those options: `display.resolution_scale` does for three cores. An option you name
    beats a setting of yours at its own level, and a more specific level beats a less specific one.
  - `device.controller_mode` picks the handheld's controller arrangement, `xbox` unless you say
    otherwise.
  - Folders are relative to `device.storage`, which is `/storage/emulated/0` unless you say otherwise. `card:ROMs` is the folder `ROMs` on
    the device's SD card, whose path differs per card; `folders.roms` and `folders.system_files` take it.
    reap points each app at your folders where the app allows it. Saves and states an app fixes stay where it
    keeps them, and `plan` says where. A ROM, save or state folder set to `none`, for one app or for all, stays where
    the app keeps it.
  - BIOS and other system files are yours to supply, in a folder for each system. reap copies them where each app
    looks, or says where in the app to bring them in. `plan` warns when an app's mapping says a system can't work
    without one and none is there.
  - An app that lets you move its own data folder takes `data_folder`, for example `Emulators/PPSSPP`.
  - ES-DE's theme is `apps.esde.theme`: the theme's name, and its variant, colour scheme, font size, aspect ratio and
    transitions, each by the name the theme itself gives it. A theme you keep in `themes/` in your workspace, reap puts on the device. Any other it
    downloads from the list ES-DE's own downloader uses, once, and then puts there too.
  - When a folder changes, `plan` warns about files left in the old folder, and
    `reap apply --move-files` moves them, but nothing out of a ROM folder it knows, nor, with `folders.roms: none`, out of
    one that may hold your games.
  - Whole-number scaling, and an app's or a core's resolution, can be worked out: reap goes by the model's screen, and by the size each
    core and app draws at. A core's size holds for the options it was read at, and grows with its resolution. Where any other of those
    options has another value on a system, from your config or from RetroArch's menu, reap doesn't know the size: whole-number
    scaling is off there, and `plan` names the option.
  - A shader is a **look**: a name in `shaders:`, a table that merges through the waterfall like everything else, so a
    model's profile or yours changes one number of a look. `display.shader` takes a name, or `none`. reap manages a
    system's shader only where a look is set for it: thirteen systems have one built in, which loads once RetroArch
    draws with Vulkan.
  - Any value you set beats a built-in one, whether it's for every app or for one app, core or system. A setting nobody sets
    is left as the app has it.
  - Everything merges through the waterfall. Settings are checked against reap's own list, an app's
    own keys against its stored scan, and a core's options against its stored facts (feature 13).
- **Why:**
  - one scheme across every emulator, so muscle memory carries over;
  - the defaults make a near-empty config useful;
  - a misspelt key fails before anything reaches a device;
  - a config that holds no password can be committed and shared as it is;
  - an account is yours and not an app's, so it is written once, and a password without its user name is caught before anything
    reaches a device;
  - a theme's choices are in no list but the theme's own, so they are checked in `plan`, against the theme itself: the one on the
    device, or the one reap is to copy there, which `plan` therefore downloads;
  - a system's option for a core it no longer runs on is unused and not an error, because the waterfall has no unset: a line a
    lower tier set would otherwise fail every switch of the system's core.
- **Details:** [settings.md](topics/settings.md), [configuration.md](topics/configuration.md)

### 13. Knowing each app's keys

- **How:**
  - A maintainer command, `reap-scan`, runs one scanner for each app. The scanner reads named files of
    the app's source at a release, and records:
    - every key in the files it parses, with the app's own name for it, the values it takes and where in the app's
      menus it is, where its scanner reads them (what a scanner promises, and what it can't see, is in
      [Maintenance](#maintenance));
    - which build that describes;
    - its places: where its data folder, its files and its BIOS, save, save-state and ROM folders live,
      and what moves each one: a key, a private preference, a first-run pick, Android's folder picker, or
      the launcher; and the files the app looks for in each BIOS folder;
    - a settings copy, where the app keeps one: which of its keys the copy carries, and when the app writes it;
    - for a frontend such as ES-DE, the systems it lists, each with its folder under the ROM folder and the
      commands that launch it, and its themes: where it looks for them, and what each one in its source declares.

    reap ships that stored scan. It keeps the facts and the commit they came from, which is enough to
    compare the next release. An app with no public source is to get the same scan from a device
    probe, which isn't built yet.
  - Each app's mapping says how each setting reaches it. The routes are a file adb can write,
    the app's own settings import, scripted taps over adb, or by hand; the middle two aren't built yet. Three cores have a mapping
    too: which of the core's options a setting sets, and which of its choices each value is.
  - `reap-scan models` probes a model's controller: what each button sends, in each arrangement the
    model offers. It also reads the model's screens: each one's size as held, its panel and its refresh rates.
  - `reap-scan cores` reads three facts of each RetroArch core from its source, at the head of the branch the libretro
    buildbot builds it from: its `library_name`, which RetroArch names the core's own folder and files after, the
    size and shape it draws each system at, with the options that size goes by, and the core's own options, each with its choices and its default, as the
    core's Android build has them. It then looks for each option's name in the built core reap installs, and stops where
    one isn't there. An option or a choice that has gone, and that a core's mapping, a built-in value or a stored size uses, is Broken. FinalBurn Neo and MAME 2003-Plus also make options as they run, such as one for each DIP switch of the
    game; for those reap keeps how their names are formed. PPSSPP's, Dolphin's, Flycast's, hakuX's and ARMSX2's scanners read their
    app's own size.
  - `reap-scan folders import` stores each system's folder under `folders.roms`, from a library layout
    (copy-library's ES-DE layout), checked against ES-DE's systems.
  - `reap-scan shaders` reads the shader pack inside the RetroArch APK reap installs: every preset, the values files
    presets reference, and every parameter declared by a shader file a preset uses. The pack isn't in RetroArch's source, so this part
    reads an APK where the others read git. A look in your config is checked against these facts when the config loads,
    and a scan says Broken when a release takes away what a built-in look uses.
  - A new release is scanned and compared with the stored scan. It's accepted only when nothing a
    mapping uses has gone.
- **Why:**
  - apps keep their settings in different formats and places, and some keep them in private storage
    that adb can't write without root;
  - code that re-reads named files on every release keeps those facts current, so reap can say what
    it can set and what it can't;
  - a core's `library_name` is a folder RetroArch looks in, so it's read from source like a key: a wrong
    one would put the core's file where RetroArch never looks, and no `plan` would show it;
  - the size a core draws at is often not the console's, so what scales it needs the core's own;
  - an option can change that size, so each size says which options it was read at, and a scan stops when one of them has
    another default;
  - a core's options file on a device holds one value for each option and says nothing of the other choices, so the
    choices come from the source;
  - which options a core's Android build has is judged from its build files, and the built core shows whether that is right;
  - a preset or a parameter a RetroArch release renames is caught by a maintainer's scan, before a config that names
    it reaches a device.
- **Details:** [scanning.md](topics/scanning.md)

### 14. Writing app settings

- **How:**
  - A settings step runs after the cores step. It sets the controller mode first, then follows each
    app's mapping.
  - On each device, reap works out what each app can reach and where each of its files is.
  - For a file, reap reads it over adb. `plan` lists each managed key, old → new. `apply`
    closes the app, writes only those keys, and reads the file back.
  - A core's and a system's settings go into RetroArch's file for that core, or for the system's folder,
    each layered over the one below it; each enabled system's emulator goes into ES-DE's file for that
    system. Such a file that isn't there is created, holding only the keys whose wanted value differs from
    what applies without the file. `plan` says why beside a value reap worked out.
  - ES-DE's theme is written once its folder is on the device, each choice checked against what that theme declares. One that isn't
    there is copied first, never over a theme that is there, and only where it fits: from your workspace's `themes/`, or else from
    the computer's cache, into which `plan` downloads a theme that ES-DE's own theme list names. reap takes the newest version once and keeps it. One the list
    doesn't have is yours to get: one instruction, listed until it is there.
  - A folder that only the app's own picker can grant is an instruction. It stays listed until the app holds the folder,
    where reap can read the pick back. reap creates each folder it moves a place to first, before the pick or the key that
    moves it. An app that takes its ROM folder by a pick, or by hand, is asked for each enabled system's own, such as
    `ROMs/gc`. A pick still to make says so when the app has another system's folder, or `ROMs` itself.
  - Your system files are copied where each app looks for them, never over a file already there. An app that takes them
    only through its own screens is an instruction. Those your library is about to bring count as there (feature 15).
  - A setting reap can't write itself is listed with what to do, once for each value it takes, unless the app starts with it.
    That holds for an app's button layout too: it's listed only where the app's own buttons start another way on this model.
    `reap by-hand` lists everything there is for you to do on the device whenever you ask, what you were told before
    included. `plan` reminds you of it while there are steps you were told of before that reap can't check.
  - Where the app keeps a settings copy of the key, reap reads the setting back from it. A step the copy shows done isn't
    listed. One it shows undone, for a value of yours, is listed on every run until it's done, with the value the app has.
  - A key of the app's own goes the same two ways: a file adb can write, listed old → new, or an instruction.
  - A secret is looked up when the plan is worked out, only for a device that needs it, and compared with the device's in memory.
    `plan` says only that the device has none, an empty one or another. It reaches the device inside a file, never on a
    command line, and reap's own copy of that file is removed however the write ends. It is in no record and no kept copy.
  - An account goes into the keys each app's mapping gives its parts. Where one part can't be looked up, none is written.
  - A look goes into RetroArch's preset file for the system's folder, the core or the whole app, written whole, and
    shaders are switched on in that level's file alone. A look of several presets is one file that lists every pass,
    and reap refuses a list RetroArch wouldn't load whole. reap records each preset it wrote. One you changed on the device
    since is left, and `plan` says what differs. A built-in look isn't
    written for a system that a shader you set up in RetroArch covers, and `plan` names that shader and the systems.
  - A core's options go into RetroArch's options file for the core, and a system's into one for the system's folder, which starts as the
    core's. reap writes an option you named the first time and whenever you change it in the config, and records it. One you changed in
    RetroArch's menu since is left, and `plan` says what differs. A value nobody typed, such as a resolution reap worked out, goes only over the option's
    default or reap's own. `apply` writes only the options `plan` listed, and none changed on the device since, not even as RetroArch closes.
  - ES-DE's settings file goes by the same rule: one you changed in ES-DE since reap wrote it is left, and `plan` says what differs. A secret, a key that
    moves a folder and a key ES-DE never saves are outside it, and written like any other app's. Which files go by it is each mapping's to say.
  - reap keeps a copy of every file before it first changes it, with each secret in it emptied.
- **Why:** it's the same promise as installing:
  - you see every change first;
  - a second `plan` lists nothing but what is left for you to do;
  - the person who holds the device may not be the one who ran reap, so what is theirs can be asked for again;
  - ES-DE replaces the name of a theme it can't find with its own default, so a name written too early would be undone and
    listed again on every run;
  - a theme is copied under another name and named once it is whole, so ES-DE never loads half of one;
  - a theme's author publishes it for download, and reap gets it where ES-DE's own downloader does: the list's address is read from ES-DE's source
    (feature 13), and reap redistributes nothing;
  - a core's options are what you try out in RetroArch's menu while a game runs, so what you settled on there stays;
  - ES-DE's look is tuned in ES-DE's own menus, so what you chose there stays too;
  - a changed file can be put back.
- **Details:** [writing.md](topics/writing.md), [configuration.md](topics/configuration.md#secrets)

### 15. Copying your library

- **How:**
  - `library:` in your config names the command that starts your own copy tool, such as copy-library, which kinds it copies
    (games, system files, ES-DE's artwork) and how much to leave free on each storage. Without it nothing is asked or copied.
  - `systems.<system>.library.set` picks which of your library's sets of a system's games to copy, or `none` of them.
  - reap asks the tool for a report on the systems enabled for the device: where each folder goes, its size, and what is still
    to send. It asks twice in a run: about the system files before the settings step, and about the games and the artwork last.
  - It checks that the tool and reap mean the same folders, and works out from the report whether each kind fits. Where
    they differ, or a kind doesn't fit, `plan` says what to change, and that kind isn't copied. For games that is the largest systems with the size of
    each of their sets.
  - The artwork goes where ES-DE looks for it, on a device that has ES-DE. `library.artwork: card` (or `internal`) has the artwork copied to that
    storage and points ES-DE at it there, once it is known to fit; where it doesn't fit, `plan` says whether that line would help.
  - `plan` lists the copies. `apply` starts the tool for the system files before the settings step, and for the games and then the artwork as
    its last step, with the terminal handed to it, and takes what happened from its exit code and a new report.
  - `plan` sets the apps up as if the system files were there already: the report names each one with its size, and the settings step goes
    by those as well as by what is on the device. A copy to an app that waits for them says `once copied from your library`.
  - Each step's results are printed as it ends, so what is yours to do is on screen before the long copy starts. Ctrl-C stops the copy, and
    the next `apply` goes on from there.
  - A second `apply` can run beside the copy: a lock keeps it from starting another, and the copying run leaves `state.json` alone.
  - When your library's machine can't be reached, `plan` says so in a note, and the other steps go on.
  - `--no-library` leaves all of it out of one run.
- **Why:**
  - a new handheld needs the apps and the games, and neither tool's plan showed the other's part;
  - the tool is asked on every run, so "done" means the same thing to both, and reap keeps no second opinion that goes stale;
  - reap does the arithmetic for space itself, so a card is never filled to the brim by a copy it started;
  - the system files are small and some apps can't be set up without them, so they go first and don't wait for room for the games;
  - `apply` makes no copy that `plan` didn't list, so `plan` has to know the files that are on their way;
  - the games take hours and nothing else in a run needs them, so they go last and you make the apps' picks meanwhile;
  - what is left out for room, and where tens of thousands of pictures land, is yours to choose, so reap names the choices and makes none;
  - reap never learns where your library is: that stays in the tool's own config.
- **Details:** [library.md](topics/library.md)

## Commands

`reap devices`, `reap config show`, `reap config options`, `reap config keys`, `reap plan`, `reap apply`, `reap by-hand`, `reap pack`, `reap doctor`. See
[cli.md](topics/cli.md). Maintainers also have `reap-scan` ([scanning.md](topics/scanning.md)).

## Maintenance

The cost of reap over time is keeping its facts about each app true as the apps release. The scanners
exist to make that cost small: code checks each release, and a person or an agent reads source only
where the check points.

- **A nightly run** (not built yet) scans every app's newest release against its stored scan and opens one issue per app
  and release when the report needs attention: a scanner problem, a Broken key, or a New, Gone or Changed
  item. A clean report opens nothing.
- **An agent triages the issue.** It reads the report, the stored scan and the file and line the report
  names; it fixes the scanner, gives a setting another route, or accepts the release; and it records
  what it decided. It reads the whole source only when a scanner problem says the release reshaped
  something the scanner relied on.
- **What a scanner promises:** every key in the files it parses, and, where the app's storage mechanism
  leaves a mark in source (Android's SharedPreferences, or the calls that set one of ES-DE's keys), that no other file the release builds bears
  that mark: a file that does, and that the scanner neither parses nor lists as unread with a reason, is
  a scanner problem naming it. Each scanner states what it knows it doesn't read. A
  mechanism with no mark (an app's own files written through plain file APIs) is the residual: a key
  kept that way is found only by a person reading the source.
- **Why:**
  - the apps release more often than reap changes, and a full read of each source on each release
    costs more than reap is worth;
  - what reap writes is the mapping's keys and the raw keys you name yourself (feature 12). The scan
    checks the mapping's on every release, and a raw key is checked against the stored scan on every
    `reap plan`, so a key a release took away is Broken or fails validation before it is written;
  - a new key a release adds is a candidate for a route, and it has to reach a person without that
    person looking for it.
- **Details:** [scanning.md](topics/scanning.md#keeping-up-with-releases)

## Planned (later revisions)

This lists what the feature does and why. How it works is decided when it is specified. It builds on
features 12–14.

- **Display:** a 120 Hz recipe, and Vulkan as RetroArch's default on the Snapdragon 8 Gen 2, once it is seen to work
  there, so each system looks and runs right on each chipset.
- **Adopting what you set on the device:** reading a look, or any setting, back from an app into the config.

## Not doing

- Root.
- An app on the device.
- Play Store installs.
- Downloading ROMs, BIOS, keys or firmware. Copying your own library from your own machine to your own device is your copy
  tool's work, which reap can start (feature 15).
- Uninstalling.
- Downgrading.

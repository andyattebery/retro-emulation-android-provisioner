# reap: specification

Read this first, every session. It lists what reap does: each feature, **how** it works, and **why**
it works that way. Each feature links to the topic doc that holds the details. When a feature changes,
change it here first and then in its topic doc. Every fact lives in exactly one topic doc, so this file
only summarises. How the code is organised is in [architecture.md](architecture.md).

**Status:** revision 1 covers installation (features 1–11). Revision 2, app settings (features 12–14),
is specified but not yet built. Updated 2026-10-14.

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
  profiles for chipsets and models, and yours can also match a serial.
- **Target model:** a model with a built-in profile, and one reap is checked against. The checks test
  Android and app behaviour rather than the handheld, so while the target models share an Android
  version, one test device stands for all of them ([devices.md](topics/devices.md#target-models)).
- **Shared setting:** a setting you write once in reap's own terms, such as the save-state hotkey. reap
  translates it into each app's own keys.
- **Mapping:** for one app, how each shared setting reaches it: the file and key, or another route when
  adb can't write the place the app keeps it.

## Features

### 1. Desired-state config

- **How:** `config.yaml` says what each device should have. `reap plan` lists every change and why it
  is needed. `reap apply` makes exactly those changes once you confirm. Run `plan` again afterwards
  and it lists nothing.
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
  merge; other values replace. `reap config show` names the tier behind every value.
- **Why:**
  - one config covers many devices;
  - shared hardware gets sensible defaults;
  - you override at the level you mean;
  - the provenance answers "why did it do that?".
- **Details:** [configuration.md](topics/configuration.md)

### 3. Chipset families

- **How:** a table maps SoC part numbers (from `ro.soc.model`) to families. For example,
  `snapdragon_8_gen_2` covers SM8550, QCS8550 and SG8275. You can add families and part numbers.
- **Why:** the same silicon ships under several part numbers (retail, IoT, gaming bins) and needs the
  same treatment. Model profiles alone don't scale to a public list of models.
- **Details:** [configuration.md](topics/configuration.md), [defaults.md](topics/defaults.md)

### 4. Systems with default emulators

- **How:** there are 49 system IDs, named `<maker>_<system>` (`nintendo_snes`, `sony_playstation_2`).
  Each has a built-in default emulator, plus a core when that emulator is RetroArch. You enable the
  systems you want, and you can change the emulator or core at any tier.
- **Why:**
  - people think in systems, not apps;
  - the same IDs name the ROM folders in a later revision;
  - the defaults make a nearly empty config useful.
- **Details:** [defaults.md](topics/defaults.md)

### 5. Install apps from the Obtainium Emulation Pack

- **How:**
  1. reap fetches the latest release of the
     [Obtainium Emulation Pack](https://github.com/RJNY/Obtainium-Emulation-Pack), or a pinned tag. It
     uses the variant each device needs: `standard`, or `dual-screen` for the Thor.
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
  from the APK. If it has the same package as a pack app, reap installs the extra APK instead.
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
  pack for the device's variant, every entry exactly as published, as one `obtainium://apps/…` link.
  You tap Import on the device. reap can't see the tap, and says so. It records the pack tag it sent,
  and sends the pack again only when the tag changes, so each new pack release costs one tap.
- **Why:** the device can then keep itself updated without a computer, as the pack intends. A new pack
  release can only be taken up by importing the whole pack again, so reap sends it as published rather
  than building a list of its own.
- **Details:** [obtainium.md](topics/obtainium.md)

### 9. Updates from either side

- **How:**
  - `reap apply` upgrades an app when a higher versionCode resolves, and re-sideloads a core whose CRC
    has changed.
  - Obtainium updates the same apps on the device.
  - `hold` freezes one app, and switches turn app or core updates off.
  - Nothing is ever downgraded.
- **Why:** you choose whether updates come from the computer or the device. versionCode is the only
  version number that compares across every source.
- **Details:** [install.md](topics/install.md), [obtainium.md](topics/obtainium.md)

### 10. Safety

- **How:**
  - reap never uninstalls, downgrades or clears an app's data;
  - it deletes no file on the device except its own staged copies, and the files you tell it to move
    with `--move-files` ([writing.md](topics/writing.md#moving-files-when-a-folder-changes));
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
  - `settings:` holds the shared settings: hotkeys, controls and folders, in reap's own terms. Buttons
    are named by their position on the handheld. reap ships a default scheme, so a near-empty config
    configures every app.
  - Each app and each core can override the shared settings for itself, and set its own keys.
    `device.controller_mode` picks the handheld's controller arrangement, `xbox` unless you say
    otherwise.
  - Folders are relative to `device.storage`, which is `/storage/emulated/0` unless you say otherwise.
    reap points each app at your folders where the app allows it. Where an app fixes its BIOS folder,
    BIOS placement copies your BIOS files there. Saves and states an app fixes stay where it keeps
    them, and `plan` says where.
  - An app that lets you move its own data folder takes `data_folder`, for example `Emulators/PPSSPP`.
  - When a folder changes, `plan` warns about files left in the old folder, and
    `reap apply --move-files` moves them.
  - Everything merges through the waterfall. Shared keys are checked against reap's list of shared
    settings, and an app's own keys against the list of every setting that app has (feature 13).
- **Why:**
  - one scheme across every emulator, so muscle memory carries over;
  - the defaults make a near-empty config useful;
  - a misspelt key fails before anything reaches a device.
- **Details:** [settings.md](topics/settings.md), [configuration.md](topics/configuration.md)

### 13. Knowing each app's settings

- **How:**
  - A maintainer command, `reap-scan`, runs one scanner for each app. The scanner reads named files of
    the app's source at a release, and records:
    - every setting the app has;
    - which build that describes;
    - what the app asks for in storage access;
    - where its data folder, config files and BIOS, save, state and ROM folders live, and what decides
      each location: the app itself, a setting, a private choice, the folder picker, or the launcher.

    reap ships that list. It keeps the facts and the commit they came from, which is enough to compare
    the next release. An app with no public source gets the same list from a device probe.
  - Each app's mapping says how each shared setting reaches it. The routes are a file adb can write,
    the app's own settings import, scripted taps over adb, or by hand.
  - `reap-scan models` probes a model's controller: what each button sends, in each arrangement the
    model offers.
  - A new release is scanned and compared with the stored list. It's accepted only when nothing a
    mapping uses has gone.
- **Why:**
  - apps keep their settings in different formats and places, and some keep them in private storage
    that adb can't write without root;
  - code that re-reads named files on every release keeps those facts current, so reap can say what
    it can set and what it can't.
- **Details:** [scanning.md](topics/scanning.md)

### 14. Writing app settings

- **How:**
  - A settings step runs after the cores step. It sets the controller mode first, then follows each
    app's mapping.
  - On each device, reap works out what each app can reach and where each of its files is.
  - For a file, reap reads it over adb. `plan` lists each managed key, old → new. `apply`
    closes the app, writes only those keys, and reads the file back.
  - A folder that only the app's own picker can grant is a by-hand step. reap creates the folder first.
  - A setting reap can't write itself is listed with what to do, once for each value it takes.
  - reap keeps a copy of every file before it first changes it.
- **Why:** it's the same promise as installing:
  - you see every change first;
  - a second `plan` lists nothing;
  - a changed file can be put back.
- **Details:** [writing.md](topics/writing.md)

## Commands

`reap devices`, `reap config show`, `reap plan`, `reap apply`, `reap pack`, `reap doctor`. See
[cli.md](topics/cli.md). Maintainers also have `reap-scan` ([scanning.md](topics/scanning.md)).

## Planned (later revisions)

These list what each feature does and why. How it works is decided when each one is specified. Both
build on features 12–14.

- **BIOS placement:** BIOS files you supply are copied to wherever each app looks, so the systems that
  need them start. It serves the apps that don't let reap point them at your BIOS folder (feature 12).
- **Display:** aspect ratio, scaling, filters, shaders and resolution scale, for each app and each
  core, added as shared settings ([settings.md](topics/settings.md#adding-a-setting)), so each system
  looks and runs right on each chipset.

## Not doing

- Root.
- An app on the device.
- Play Store installs.
- Downloading ROMs, BIOS, keys or firmware.
- Uninstalling.
- Downgrading.

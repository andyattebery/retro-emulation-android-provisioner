# Plan: app configuration (revision 2)

Drafted 2026-10-13 22:06 CDT. Approved 23:32 CDT. Status:

- phase 1 (docs) was committed at 23:51 CDT, with the user's one change (`selected_folder`);
- phase 2 is in progress. The impl-05 plan was written and dry-run at 2026-10-14 00:18 CDT, changed in
  review, and dry-run again at 08:17 CDT. The review then redesigned its stored-list schema (v2, in the
  docs; see `plans/2026-10-14-app-facts-review.md`). impl-05's code is to be revised to v2 and dry-run
  again;
- phases 3–6 haven't started.

The working record is `tasks/2026-10-13-app-configuration.md`.

> **Terms (2026-10-14):** this plan predates the glossary in `docs/spec.md` (Terms) and keeps the user's words as
> said. Read it with: "shared setting" = setting; an app's "setting" = key; "stored list" = stored scan
> (`<app>.scan.json`); a place's "default" = `at`, its "choices" = `moved_by`; "by-hand step" = instruction;
> automation "steps" = actions; "controllers" (the app's) = `input`. The review's section 12 has the full table.

## Context

Revision 1 installs apps and RetroArch cores. Revision 2 configures them: the emulators (standalone
apps and RetroArch) get the same settings, written once; ES-DE gets its own setup; and RetroArch cores
get per-core settings. The hard part is knowing each app's config format, where it keeps it, and
whether adb can reach it. Some apps keep settings in private storage, which adb can't write without
root.

The user's earlier project already gathered most of the facts:

- in `retro-emulation-scripts/discovered/apps/` and `discovered/cores/`: every app reap installs, and
  most of its cores, scanned 2026-09-22 to 09-25, with a file and line behind each fact and some
  findings from the Nova;
- in `discovered/device_specs.yaml`: each target model's controller, probed on the device.

That project's scanning wasn't well architected, so reap takes its facts and a few ideas, not its
design. Earlier in this session, agents read app source ad hoc with no plan, and that was stopped.
Planned code that reads named files deterministically is fine.

"User" marks a decision the user made in this session, with their words. "Proposed" marks mine; cut
any of them at approval.

## The three features

| # | feature | what it is | spec | topic doc |
|---|---|---|---|---|
| 1 | **Declaring settings** | what you want: shared settings with built-in defaults, overrides for one app or core, the apps' and cores' own keys; merged by the waterfall and validated | new feature 12 | `settings.md` |
| 2 | **Knowing the settings** | what each app has and how (or whether) to write each setting, and what each model's controller sends: app scanners, the model probe, stored lists and mappings | new feature 13 | `scanning.md` |
| 3 | **Writing the settings** | carrying out each mapping's route on the device, as a step of `plan` and `apply` | new feature 14 | `writing.md` |

**Order:**

- Feature 2 comes first: feature 1 validates raw keys against its stored lists, and feature 3 follows
  its mappings.
- Feature 1 needs only the stored-list format, so it can be built right after feature 2's tooling.
- Feature 3 comes last.

**Scope:**

- **in this plan:** hotkeys, controller mapping and folders (ROMs, BIOS, saves, states);
- **in a later plan:** display, shaders included. User: "shaders too. but i think this should wait
  for a later plan. i just want to make sure that this design can easily add new settings". This
  plan has to make that easy ([Adding a setting](#adding-a-setting));
- ES-DE setup, and RetroArch per-core settings (core options, and shared overrides per core),
  from spec.md's planned list. Per-core shaders wait with display;
- proposed: ES-DE is the first "app like ES-DE", and others use the same mechanism when you want them;
- proposed: "folders" means where each app looks. Copying BIOS files you supply stays the separately
  planned "BIOS placement" feature, because it's a different mechanism.

## Architecture

```
FEATURE 2 · KNOWING                maintainer: `reap-scan` (reap.scan)
  app source at a release ── reap-scan apps ───► data/apps/<app>.keys.json  every setting, generated
    (bare git cache)            + you map ─────► data/apps/<app>.yaml       a route per setting
  a device you hold ──────── reap-scan models ─► data/profiles.yaml         controller: facts
                                                       │
                                                       │ read through reap.appdata, by
                                                       │ features 1 and 3
                                                       ▼
FEATURE 1 · DECLARING              you: `config.yaml` (reap.config)
  data/settings.yaml  shared keys, types ───┐
  data/defaults.yaml  the default scheme ───┼──► waterfall ──► validate ──► resolved settings
  config.yaml         device:, settings:, ──┘    7 tiers       shared keys against   │
                      apps.<k>.settings|raw,                   settings.yaml; raw    │
                      cores.<k>.settings|options               keys against the      │
                                                               stored lists          │
                                                                                     ▼
FEATURE 3 · WRITING                `reap plan` / `reap apply` (reap.settings)
  apps ──► grants ──► cores ──► settings ──► obtainium import
                                   │
                                   ├─ 1. device.controller_mode, through the model's switch
                                   └─ 2. each app, each setting, by its mapping's route:
                                        file        read over adb ─► diff the managed keys ─►
                                                    force-stop, write, read back
                                        import      ┐ recorded in state.json and listed once
                                        automation  ├ per value; pending when it needs you
                                        by hand     ┘
                                        an encoder writes each value in the app's encoding
```

| feature | package | layer | reads | writes |
|---|---|---|---|---|
| 2 | `reap.scan`, with the entry point `reap-scan` | 3 | app source (git), a device, the pack resolver (each app's newest version) | `data/apps/*.keys.json`; `reviewed` in `data/apps/*.yaml`; `controller:` in `data/profiles.yaml` |
| all | `reap.appdata` | 1 | `data/settings.yaml`, `data/apps/*` | nothing |
| 1 | `reap.config` | 2 | built-in data, `config.yaml`, `reap.appdata` | nothing |
| 3 | `reap.settings` (`SettingsStep`) | 5 | the resolved config, `reap.appdata`, the device, `state.json`, the apps step's plan | files and settings on the device, `state.json`, originals under `var/devices/<serial>/` |
| 3 | `reap.pipeline` | 6 | | the step order: apps, grants, cores, settings, obtainium import |

- **The loader sits at layer 1:** `reap.config` (2), `reap.scan` (3) and `reap.settings` (5) all need
  it. `architecture.md` lets a unit import only from lower layers, never from the same one.
- **Where `reap.scan` sits:** it shares layer 3 with `reap.run`, and neither imports the other.
- **Where the settings step goes:** before the Obtainium import, which stays last, so that nothing reap
  starts afterwards covers its dialog. `install.md` gives that rule.
- **`tests/test_architecture.py`** fails until each new package is in the layer table. Each row is
  added in the same change that creates the package.
- **No class per app; the concerns stay separate** (user, 2026-10-14: "keep them separate"). An app is
  data, its stored list and its mapping, and its only code is its scanner. Storage access is its own unit,
  `reap.access` (layer 3), which the grants and settings steps share. The reasons are in
  `plans/2026-10-14-app-facts-review.md`, section 7.4, and the result is in `architecture.md`.

## Feature 1: declaring settings

### Decisions

| decision | why |
|---|---|
| **Shared + raw.** `settings:` applies to every app. Each app and core can override the shared settings for itself (`apps.<key>.settings`, `cores.<key>.settings`) and set its own keys (`apps.<key>.raw`, `cores.<key>.options`). All of it merges through the waterfall. | User: "Shared + raw"; and for the override, "have an option per core/app to use the nintendo layout". The key names are proposed. |
| **A per-system override too:** `systems.<id>.settings`, which beats the core's and the app's. For RetroArch it goes into the content-folder files of the system's folder under `folders.roms`; an app with no per-folder file can't take it, and `plan` says so. | User, 2026-10-14, asked whether config should get a per-system scope: "yeah, i think it has to". The case: 6 of 24 default cores serve several systems, and display settings (a later plan) differ per system (review section 10). |
| **reap ships a default scheme,** so a near-empty config configures every app. reap owns those keys: a change you make in the app shows up in the next `plan` as a change back, and you override it in config instead. | User: "Ship a default scheme". |
| **Hotkeys are a modifier plus one button per action.** The defaults are the old app's, Retro Game Corps' recommended RetroArch hotkeys. | User: "ideally the modifier approach. but not apps support this", and the user pasted the defaults. How each app expresses them is feature 2's job. |
| **Controls:** the device's controller mode is a setting, `device.controller_mode`, which is `xbox` or `retro` and defaults to `xbox`. The Nintendo layout is an option per app or core. `device:` settings apply to the whole handheld, so they have no per-app or per-core override, and validation rejects one. | User: "keep it in xbox mode globally and have an option per core/app to use the nintendo layout"; and "this should be a config with xbox as the default". |
| **Positions are the target:** a button name means the same physical position on every model. | Proposed, inferred from "keep it in xbox mode globally". Correct this if you'd rather the printed labels win on the Thor and the DMG, whose face buttons send the printed letter's keycode. |
| **Raw keys are validated against feature 2's stored lists,** as config validation works today: an unknown key is an error with the closest match suggested, and values are checked against type and allowed values. | User: the full lists exist so "any raw settings were validatable". |
| **Shared settings are defined as data.** `src/reap/data/settings.yaml` lists each shared key with its value type and allowed values, and its default sits in `defaults.yaml` like every built-in value. Validation, `reap config show` and the settings step all read that file, and none of them names a setting in code. | Proposed. User: "i just want to make sure that this design can easily add new settings". |
| **Data folders are set per app, only where the app supports it:** `apps.<key>.data_folder`. That's 8 of 20 apps: ES-DE, PPSSPP, Azahar, Flycast, Vita3K, ARMSX1–3. Validation rejects it for the others, and it has no built-in value. Each app reaches it by its own route: Vita3K's `pref-path` is a setting reap writes, PPSSPP's memstick is a by-hand pick. An earlier draft had a shared `folders.data` defaulting to `/sdcard/Emulators/{app}`; the user rejected it, because most apps would have had nothing for it. | User: "some apps like PPSSPP have you pick the data root. which i want to set to a known like like /sdcard/Emulators/PPSSPP"; then "not all apps support this concept. so idk folders.data is the right way to handle it unless its just going to be null for most apps"; asked: "Per app, where supported". |
| **Folders are relative to `device.storage`, which defaults to `/storage/emulated/0`.** A value that starts with `/` is absolute. `/storage/emulated/0` is the form apps write, and `/sdcard` links to it. The default folders are `ROMs`, `BIOS`, `Save Files` and `Save States`. | User: "/sdcard is an example. this should be a configuration value", and "the same concept as setting saves to /sdcard/Save Files or states to /sdcard/Save States". |
| **When a folder changes, `plan` warns about files left in the old folder, and `reap apply --move-files` moves them.** Moving never overwrites; a name that's taken in both folders is reported and left where it was. Spec feature 10's "deletes no file" rule now allows for the moves. That rule was mine, from revision 1; the user hadn't asked for it. | User: "well you made up the safety rules. it should be a switch when running to move the files with it defaulting to warning". |
| **Folders move to your shared folders where the app allows it; otherwise BIOS files are copied to where the app expects them** (BIOS placement), and saves and states the app fixes stay put, with `plan` saying where. Found in review, 2026-10-14: a key reaches `folders.bios` in 2 of 19 apps and `folders.saves` in 5. A folder only the picker can grant is a by-hand step, after reap creates it. | User, on `plans/2026-10-14-app-facts-review.md`: "the folders should be moved to the shared location if they can be. otherwise the bios files should be copied to where the app expects them"; and "yes" to the picker as a by-hand step. Saves staying put, asked: "yeah, i guess that's all we can do". BIOS placement's timing, asked: "only do now if it will affect this work". It doesn't affect phase 2, because the stored list already records where each app expects BIOS files, so it stays a later plan. Found while answering, 2026-10-14: a path reaches an app only with shared access, so with the picker only, a folder is a by-hand pick even where the app has a path key. |

### The shape

The values shown are the built-in defaults:

```yaml
device:                       # the handheld itself
  controller_mode: xbox
settings:                     # every app
  hotkeys:  {modifier: select, menu: west, save_state: r1, load_state: l1,
             fast_forward: r2, exit: start, show_fps: north}
  controls: {layout: xbox}
  folders:  {roms: ROMs, bios: BIOS, saves: Save Files, states: Save States}   # relative to device.storage
apps:
  <app>:
    settings: {controls: {layout: nintendo}}      # shared settings, for this app only
    raw: {<file>: {<section>: {<key>: <value>}}}  # the app's own keys
cores:
  <core>:
    settings: {controls: {layout: nintendo}}      # shared settings, for this core only
    options: {<option>: <value>}                  # the core's options
```

| key | values | default |
|---|---|---|
| `device.controller_mode` | `xbox`, `retro` (the vendors' names for the two arrangements) | `xbox` |
| `hotkeys.modifier` | a button, or `none` (hotkeys bound directly, with no modifier) | `select` |
| `hotkeys.menu`, `save_state`, `load_state`, `fast_forward`, `exit`, `show_fps` | a button, or `none` | `west`, `r1`, `l1`, `r2`, `start`, `north` |
| `controls.layout` | `xbox`, `nintendo` | `xbox` |
| `device.storage` | an absolute path | `/storage/emulated/0` |
| `folders.roms`, `bios`, `saves`, `states` | a path, relative to `device.storage` unless it starts with `/` | `ROMs`, `BIOS`, `Save Files`, `Save States` |

- **Button names:**
  - they are positions: `north`, `south`, `east`, `west`, `l1`, `r1`, `l2`, `r2`, `l3`, `r3`,
    `select`, `start`, `up`, `down`, `left`, `right`;
  - in Xbox mode, `west` is X and `north` is Y, so the defaults are the old app's `x` and `y`.
- **Precedence, key by key:** a core beats its app, and an app beats `settings`. A raw key beats a
  shared setting that writes the same key, and `plan` names both.
- **`none` is a value,** so the waterfall's "there is no unset" rule still holds.
- **Select and RetroArch:** with `modifier: select`, RetroArch's hotkey block delay swallows Select for
  a few frames, which games that use Select will feel. `hotkeys.modifier: none` on that app or core
  binds the hotkeys directly (from the old app's notes).
- **ROM layout:** `folders.roms` holds ES-DE's system folders, one per system. RetroArch's content-folder
  files are therefore per system (user, 2026-10-14: "its really just es-de's system dirs").

## Feature 2: knowing the settings

### Decisions

| decision | why |
|---|---|
| **The places model is tested by scanners, not by more doc work.** The model was checked against section 9's 19 rows, a table built from the old project's data by the same author, so it can't show a dimension that data never recorded; only RetroArch has been read at source. ES-DE, PPSSPP and melonDS are the first three phase-3 scanners, and `format` is unstable until they reproduce. | User, 2026-10-14, asked whether the docs held enough about the apps or more research was needed; answer: not confident, the research that tests the model is reading source through scanners. User: "ok do that". |
| **App facts come from source scanners:** code that reads named files of each app's source, at a release, deterministically. They're seeded from the earlier data's `source.searched` lists. | User: "my only issue with you reading the source was that you were doing it without a plan. code that deterministically reads certains files like the other app does is fine"; asked whether to switch: "Source scanners". The mechanism comes from the user's `retro-emulation-library-copy/docs/scanning.md`. |
| **Model controller facts come from a probe,** by the same compare-and-accept method. | User: "doing the same needs to be added the device facts, right?" |
| **Each setting's route is chosen setting by setting and recorded in the app's mapping:** **file** → **app import** (even if it needs a tap) → **automation** (scripted adb taps) → **by hand**. | User: "Also use app routes"; "so some apps are going to have to be set up by hand or some scripted automation via adb". One app can split its settings between a reachable file and private preferences. |
| **No `adb root`, even where the firmware allows it.** spec.md's "Not doing: Root" stays. | User: "No". |
| **Hotkey expression in each app:** a native modifier where the app has one (RetroArch and Azahar have a hotkey-enable slot), else a two-button chord where it supports one, else a `plan` note. | Follows from the hotkey decision and "not apps support this". |
| **A full controller binding only for an app that doesn't auto-map the built-in pad.** This is decided for each app on each model, in the arrangement `device.controller_mode` sets, because the pads differ. Where a model's face keycodes follow the printed letter (the Thor, the DMG), the face-button binds are written anyway, so positions hold. | User: "Only where needed". A wrong full binding can leave an app with no input, because Dolphin, for one, ties binds to a device name. |
| **The full setting lists are stored,** generated by the scanner into their own file, separate from the mapping people edit. | User: "the idea of the full dumps was that it was a record of all available settings so if a new universal/canonical setting was added it would know what was available. and any raw settings were validatable". |
| **One maintainer command, `reap-scan`, separate from `reap`:** `reap-scan apps` reads app source and `reap-scan models` probes a model's controller. | Following the user's pointer to `scan-layouts`. Users never run it. |
| **Controller facts go in the built-in model profiles, under `controller:`.** Your own profile can describe a model reap doesn't know. | Proposed. Model profiles already carry per-model facts (the Thor's pack variant). |
| **ARMSX1, ARMSX2 and ARMSX3 join the app catalog**, as options rather than any system's default. | Proposed. You asked for them, and reap only configures apps that are in its catalog. |
| **The scan records what decides each file's location** (the app, a setting in a file reap can read, a private choice, or the launcher), in each file fact's `set_by`, and `docs/topics/scanning.md#locations` tables it. A private choice: reap looks in the places the scan knows about and asks when the file isn't there. A launcher choice: reap manages the file the app's own launcher passes, and keeps ES-DE passing it. Added during review, 2026-10-14. | User: "you can set the location of retroarch's configuration file. this is one of the tricky things for this feature. some apps let you set where its data root is/individual things like configuration files". Asked how: "Known places, then ask" and "One file, the default". |
| **Stored list schema v2** (`docs/topics/scanning.md`), from the review of the old and new schemas (`plans/2026-10-14-app-facts-review.md`): facts per build (packages and flavor); storage kept as what the app asks for (target SDK, permissions with `maxSdkVersion`, legacy flag, picker), with the model worked out per device; locations as roots with a path, a condition, a volume and an SDK range; folders per purpose; settings with enums, labels, `secret` and list keys; a `format` version; no line numbers. Closed-source apps get the same list from a device probe (user: "yeah its all that we can do"). | User: "yes" to builds, storage and locations; "yes" to settings; "i guess" to a schema version and device provenance; and "the new app should just keep track of enough to know how to check for changes between versions and know the facts". |
| **Places: one model for every folder and file an app uses** (`docs/topics/scanning.md#places`, `docs/topics/writing.md#places`). Each place has a `default` (alternatives with conditions), `choices` (how it can be changed) and a `marker` (evidence it's in use). Three rules apply to every place of every app: what the app can reach (per volume), where a place is now, and moving it to your folder. It replaces schema v2's separate data folder, folders, files, `set_by` and picker flag, and absorbs findings F2–F6 of the review's section 8. | User: "sure apply those. but the whole point of this conversation right now is that there are so many dimensions and combinations to this. and the same app can support multiple for different things (the app root vs paths for like saves). i just want to model all of this in a sane way". |

**From the earlier data,** reap takes:

- its facts, cited as the user's earlier work;
- provenance, but structured (repo, commit, path and line, or device and date);
- each package's storage inputs (target SDK, permissions, legacy storage, folder picker);
- files with alternative roots, resolved on the device;
- positional controller slots and named hotkey slots;
- who creates each folder, and whether reap may create it first;
- picker folders declared in config (Azahar, PPSSPP). Superseded during review: reap now sets them,
  through each app's `data_folder`;
- core `library_name`;
- the full setting lists;
- the probed controller facts.

It leaves:

- provenance pointing at test fixtures;
- system data and pack identity inside app files;
- scans of `master` commits;
- reasoning in free-text `at` strings;
- a hardware-facts file outside the config.

### What's already known

From the earlier data, unless marked otherwise. "Private" means adb can't write it. 20 apps: 8 file,
5 split, 7 private.

| app | config | adb reach | notes |
|---|---|---|---|
| RetroArch | `retroarch.cfg`; `Android/data` or `/sdcard/RetroArch`, decided at run time | file | hotkey-enable slot |
| ES-DE | `es_settings.xml` in `/sdcard/ES-DE` | file | all-files access |
| Dolphin | 6 INI files in `Config/`; `Android/data`, or `/sdcard/dolphin-emu` under legacy storage | file | no hotkeys file after a run (Nova) |
| PPSSPP | `ppsspp.ini`, `controls.ini` under the memstick folder | file, once you've picked the folder | Android 12+ has no default memstick |
| Eden | `config.ini` in `Android/data` | file | no hotkey keys |
| Flycast | `emu.cfg`; `Android/data` or `/sdcard/flycast` | file | a private preference can move its home folder |
| Vita3K | `config.yml` in `Android/data` | file | no hotkey keys |
| Azahar | `config.ini` in the folder you pick during onboarding, plus private preferences | file, once you've declared the folder | hotkey-enable slot |
| aPS3e | `config.yml`, `games.yml` in `Android/data`, plus private preferences | split | no hotkey keys |
| Cemu | `settings.xml`, `controller0.xml` in `Android/data`, plus a private `appSettings.json` | split | it writes `settings.xml` on exit |
| Xendroid | TOML files in `Android/data`, plus private DataStore preferences | split | no hotkey keys |
| ARMSX2 (PS2) | `PCSX2-Android.ini` in `Android/data`, plus private preferences | split | all-files access |
| ARMSX3 (PS3) | `config.yml` in `Android/data`, plus private preferences | split | all-files access |
| melonDS | SharedPreferences | private | in-app settings backup and restore: an app-import candidate |
| WatermelonDS | assumed the same as melonDS | private | its own repository wasn't scanned |
| NetherSX2 | private (Nova) | private | Transfer Data export and import: an app-import candidate |
| DuckStation | private; a `settings.ini` pushed to its folder was ignored (Nova, 2026-09-17) | private | |
| Xemu (x1box) | SharedPreferences | private | |
| Pico8 | `settings.cfg` in private storage | private | |
| ARMSX1 (PS1) | SharedPreferences and `settings.toml`, both private | private | |

**Open check 9** (can adb write `Android/data/<pkg>/` on Android 13?) is already answered by the
earlier work: on the Nova, a file pushed into DuckStation's `Android/data` folder landed there.

**The target models' controllers,** from `device_specs.yaml` (probed 2026-09):

| model | arrangement switch | pad in Xbox mode | face keycodes in Xbox mode | printed labels |
|---|---|---|---|---|
| Retroid Pocket Nova | `system flip_button_layout`: retro `0`, xbox `1` | "Xbox Wireless Controller" | follow position | Nintendo (A east) |
| Retroid Pocket 5 | the same | "Xbox Wireless Controller" | follow position | Xbox (A south) |
| AYN Thor | the same | "Xbox Wireless Controller" | follow the printed letter, in both arrangements | Nintendo (A east) |
| AYANEO Pocket DMG | none: one arrangement | always "AYANEO Controller" | follow the printed letter | Nintendo (A east) |

- **Triggers:** in Xbox mode the RP5 and the Thor report them as axes 17 and 18; in retro mode they
  report 23 and 22. The Nova (measured in Xbox mode) and the DMG report 23 and 22.
- **Back buttons:** M1 and M2 are vendor-assigned and differ between units, so they stay unset.
- **The DMG:** its pad powers off when the screen sleeps. `settings put global
  stay_on_while_plugged_in 7` keeps the screen awake during a session.

### The app scan (`reap-scan apps`)

For each app:

1. **Release rule:** maps the APK version reap resolves to the source tag it was built from, for
   example RetroArch 1.22.2 to `v1.22.2`. Vita3K needs its own rule, because its builds are published
   in a different repository from its source.
2. **Fetch:** each repository has a bare git cache under `var/sources/`. A commit is fetched shallow
   and without file contents, and only the files a scanner reads are downloaded. GitHub, GitLab and
   Forgejo are all handled the same way.
3. **Scan:** one function per app reads its named files and returns these facts, each with repo,
   commit, path and line:
   - the config location, classified as shared, app-external, private, or picker;
   - the files and their formats;
   - every setting, with its file or preferences, key, type, default and allowed values;
   - how the app auto-maps controllers, by pad name or by keycodes;
   - any settings import;
   - hotkey chord support;
   - what the first run asks for.
4. **Compare:**
   - **Newest vs stored:** keys or files that are New or Gone, or a changed type, default or allowed
     values, against the stored list. A key the mapping uses that is Gone is Broken. A missing file, a
     parse failure or an empty result is a scanner problem, and it stops the comparison.
   - **Reviewed vs stored:** a scan of the reviewed commit must reproduce the stored list exactly, so
     a scanner change is never mistaken for an app change.
5. **Accept:** writes the newest list into `<app>.keys.json`, and the release, commit and versionCode
   into the mapping's `reviewed`. It refuses while anything is Broken.

**Building a scanner:** read whatever source you need, starting from the earlier `searched` list.
reap's data comes from the scanner, so it can be re-run. Its first output is checked against the
earlier facts, and any difference is explained.

**Two files per app,** in `src/reap/data/apps/`:

- **`<app>.keys.json`:** the stored list, generated by `accept`.
- **`<app>.yaml`:** the mapping, which people edit. It holds:
  - `reviewed`;
  - the storage model and what the first run needs;
  - the files, with their roots and formats;
  - how the app auto-maps controllers;
  - for each shared setting, its route: the file, key and encoding; the import trigger; the
    automation steps; or the by-hand instructions.

A mapping is made only when the match is certain; otherwise the user is asked.

**Cores** get the same pair, listing their core options. Their release rule is the head of the branch
the buildbot builds from. **Closed-source apps** (DuckStation, NetherSX2) have no scanner or stored
list. Their mappings cite the device findings, and they're checked again by hand when their version
changes.

### The model probe (`reap-scan models`)

A person holding the device runs it in their own terminal, because it asks for presses one at a time.
It produces a model profile's `controller:` facts:

1. **Identity:** the model's properties plus `ro.build.fingerprint`, so a firmware update is visible.
   The pad's name, vendor, product and descriptor come from `/proc/bus/input/devices` and
   `dumpsys input`.
2. **Arrangement switch:** read `settings list` for the system, secure and global tables, you flip the
   vendor's controller-style setting once, and they're read again. The key that changed, with its two
   values, is the switch.
3. **Controls, in each arrangement:** you press each control when asked. `getevent` gives the scancode
   or axis, and the pad's key layout turns it into the keycode Android delivers. Between
   arrangements, the probe sets the switch itself.
4. **Faceplate:** you say where the letters are printed, which by-hand instructions need.
5. **Compare and accept,** as for apps. `accept` writes the facts into the built-in model profile.

The probe only reads, apart from flipping the arrangement switch, which it puts back afterwards.

## Feature 3: writing the settings

### Decisions

| decision | why |
|---|---|
| **When the installed app's version differs from its mapping's `reviewed` version, reap writes anyway and `plan` names both.** | User: "Write, with a note". A renamed key shows up as a setting that doesn't stick, and the maintainer scan catches it for the next reap release. |
| **What reap can't check** (an app import, unverifiable automation, a by-hand setting) is recorded in the device's state with its value. It shows again only when the value changes, the way the Obtainium import records its pack tag. | Proposed. It keeps "a second `plan` lists nothing" true. |
| **Before reap first changes a file on a device, it keeps the original** under `var/devices/<serial>/`. | Proposed. It makes changes reversible (spec feature 10), which matters more now that defaults ship. |
| **reap applies `device.controller_mode` through the model's switch:** `settings put system flip_button_layout 1` for `xbox` and `0` for `retro`, on the Nova, the RP5 and the Thor. A model without a switch (the DMG) has only one arrangement. A value that doesn't match it gets a note, not a failure. | User: "this should be a config with xbox as the default". |
| **reap closes an app gently before it reads or writes its files:** it sends the app to the background with the Home key, waits, then force-stops it. Some apps write their config only on exit, as Cemu does. Whether the background is enough for Cemu is a device check. | User: "idk, try to gracefully close the app?" |

### How it works

This matches
[architecture.md "Where revision 2 plugs in"](../docs/architecture.md#where-revision-2-plugs-in):

- a `reap.settings` package at layer 5;
- a `SettingsStep` after the cores step;
- each app is force-stopped before reap writes to it;
- the step plans from the device as it is, and checks again at apply time.

| route | `plan` | `apply` |
|---|---|---|
| file | reads the file over adb and lists each managed key, old → new | force-stops the app, writes only the managed keys, then reads the file back |
| app import, automation, by hand | listed the first time, then only when the value changes | as the mapping says. Pending when it needs you (exit 2) |

- **The controller mode** (`device.controller_mode`) is read and set first, before any app's
  settings, because the apps' binds depend on the arrangement.
- **Formats:**
  - RetroArch's cfg;
  - INI: PPSSPP, Dolphin, Eden, Flycast, Azahar, ARMSX2;
  - XML: ES-DE, Cemu;
  - YAML: Vita3K, aPS3e, ARMSX3;
  - TOML: Xendroid.
- **Files that don't exist yet:** if the first run creates them without taps, reap launches the app
  once and force-stops it, as the cores step does with RetroArch. If the first run needs you, as
  PPSSPP's folder pick does, the outcome is pending, and it says what to do.
- **A shared setting an app can't express** gets a note, not a failure.
- **Apps with all-files access** get the app op in the grants step, as RetroArch gets its permissions.
- **Value encoders:** each value type is written in each app's encoding by one encoder, for example a
  button as RetroArch's keycode or as Dolphin's bind expression. The mapping names the encoder, and the
  step knows nothing about any particular setting.

## Adding a setting

This is how display, shaders included, gets added later, and any other shared setting after it. Each
of the three features takes one change:

| feature | change | code? |
|---|---|---|
| 1, declaring | one entry in `settings.yaml` (the key, its value type and allowed values) and its default in `defaults.yaml`, or in a chipset profile, like a resolution scale | no |
| 2, knowing | a line in each app's mapping, pointing at a key found in that app's stored list. The lists already hold every setting, so nothing is rescanned. An app without such a key gets no line, and `plan` notes that | no |
| 3, writing | nothing, unless the value needs an encoding no app uses yet, such as a shader preset path. Then that one encoder is added | only a new encoder |

**Structural check:** a test defines a made-up shared setting in test data only, maps it for a fake
app, and sees it validated, shown by `reap config show`, planned and written. If adding a setting
ever needs code outside an encoder, that test fails.

## Phases

0. **On approval:**
   - take timestamps from the shell;
   - create `tasks/2026-10-13-app-configuration.md`;
   - copy this plan to `plans/2026-10-13-app-configuration.md`;
   - save a feedback memory: reading source is fine when planned code reads named files
     deterministically, and not when agents read it ad hoc;
   - add the `discovered/` folders and `device_specs.yaml` to the `reference-projects-not-patterns`
     memory: named by the user, facts usable, design not.
1. **Docs, spec first** (project CLAUDE.md):
   - `docs/spec.md` gets features 12–14, and its planned list shrinks to what's left;
   - `docs/topics/settings.md` (feature 1), `scanning.md` (feature 2) and `writing.md` (feature 3);
   - `configuration.md`: the new keys and `none`;
   - `defaults.md`: the default scheme, the `controller:` facts, and ARMSX1–3;
   - `devices.md`: check 9, the controller facts, and the probe under "To support another model";
   - `install.md`: the settings step in "Order of an apply";
   - `docs/architecture.md`: "Where revision 2 plugs in" rewritten with:
     - the diagram above;
     - `reap.appdata` (1), `reap.scan` (3, with the entry point `reap-scan`, which runs `git` that only
       maintainers need) and `reap.settings` (5);
     - mappings as data, plus format handlers and encoders, in place of one adapter per app.

     *As executed:* the diagram went into "Where revision 2 plugs in" and not Shape, because Shape
     describes the code as it is. The new units are described there in prose. Each joins the enforced
     layer table in the change that creates it, as the Architecture section above says. (The test
     doesn't reject rows for units that don't exist, but a row would claim code that doesn't exist.)
   - `docs/topics/retroarch.md`: its intro points to the settings docs (added during execution).

   You review these docs before phase 2 starts.
2. **Feature 2's tooling, then feature 1.** Each plan is written with superpowers:writing-plans and
   runs like impl-02–04 (subagents on a branch) unless you say otherwise:
   - **impl-05, the app scan,** with RetroArch's scanner first, tested on fakes and made-up trees;
   - **impl-06, the model probe,** tested against `FakeDevice` with `getevent`, `dumpsys input` and
     `settings list` output written for the tests. It also gets the device probe for apps with no public
     source, which shares the device side (user, 2026-10-14: "yeah those plans are fine");
   - **impl-07, declaring settings:** `settings.yaml`, the default scheme, the overrides,
     validation (including raw keys against stored lists), and `reap config show`. It also gets the
     mapping's schema, since phase 3 writes 20 mappings: routes, slots, value tables, lists, device-name
     binds, folder rows, `first_run`, chords, and the version each was checked on.
3. **Feature 2's data:**
   - a scanner, stored list and mapping for each app, one app per task. **The first three test the places
     model** with the shapes RetroArch doesn't use: ES-DE (`none`, `first_run`, `at_volume_root`, a marker),
     PPSSPP (an `sdk` range, a `picker` kept privately) and melonDS (`beside_rom`, two `bios` places, private
     preferences). Then the 24 default cores (`library_name` and core options; the earlier data lacks mesen-s
     and yabasanshiro), then the other standalone apps, ARMSX1–3 included, in an order you pick;
   - **the schema is unstable until those three reproduce.** A scanner that needs a shape the schema lacks
     changes `reap.appdata` and `scanning.md`, bumps `format`, and re-accepts every stored app in the same
     change. Only RetroArch is stored by then, so that costs one re-accept. After the three, a `format` bump
     is a decision for you;
   - mapping questions come to you;
   - one device step: you run the model probe on the Nova, and its facts must match the imported ones,
     or the difference gets explained. Other models are probed only for a new model, a firmware
     update, or a controls failure.
4. **Gate:** count the routes for each app and setting, then decide:
   - whether automation is worth building, and how its steps are stored. Seven of the 20 apps are
     private;
   - the app imports: melonDS's backup and restore, and NetherSX2's Transfer Data.

   You approve the result.
5. **Feature 3,** each plan written with writing-plans:
   1. impl-08: the settings step, the file route, format handlers, value encoders and the controller
      mode. Also `reap.access` (what an app can reach on a device), reading storage facts from the APK,
      and the grants step granting what each app asks for;
   2. impl-09: RetroArch per-core settings and ES-DE;
   3. impl-10: app imports, and automation if the gate kept it.
6. **On the devices:**
   - `reap apply` sets the settings, the next `reap plan` lists nothing, and each app shows the
     settings. A file an app ignores or rebuilds shows up as a second `plan` that isn't empty;
   - the controls on each target model, since the pads differ;
   - WatermelonDS on the Thor, which settles open check 8.

## Verification

- **Phase 1:** each new spec feature links to a topic doc that exists, and searching `docs/` for
  `TBD` and `TODO` finds nothing.
- **Phase 2:**
  - impl-05, impl-06 and impl-07 pass their tests;
  - `tests/test_architecture.py` passes with the new package;
  - a raw key not in its stored list fails validation, with a suggestion.
- **Phase 5:** the structural check in [Adding a setting](#adding-a-setting) passes. It needs the
  settings step, so it lands with impl-08.
- **Phase 3:**
  - every scanner has a test on a made-up tree;
  - a scan of each reviewed commit reproduces its stored list exactly;
  - ES-DE, PPSSPP and melonDS reproduce before any other scanner is written, and every `format` bump
    re-accepts every stored app in the same commit (checked by `reap-scan apps scan --reviewed` over all);
  - first outputs agree with the earlier data, or the difference is explained in the task file;
  - every mapping has a route for every setting in scope;
  - the Nova's probe matches its imported facts.
- **Phase 6:**
  - on the Nova, `reap plan` after `reap apply` lists no setting changes;
  - an item reap can't check appears once for each value;
  - on each target model, a button name does the same thing at the same position.

## Open until the gate

- Whether automation gets built, and in what form.
- ES-DE's custom systems.
- How many apps get a scanner, which follows from the systems you enable.

## Later plans

- **Display, shaders included,** added the way [Adding a setting](#adding-a-setting) describes. The
  comments in `device_specs.yaml` say the earlier project kept per-emulator resolution ceilings per
  SoC family in `config/performance.yaml`. It wasn't read, because it wasn't named, and that plan can
  start from it.

# App facts: what the old and new schemas model, and what's missing

Written 2026-10-14 for the user, before any more of impl-05 is built. The user: "much of the bad iteration
of the old app was because it missed critical thing and the schema kept having to be re-built. so i want
you to list/evaluate what the old and new schemas model and think through what you already know and see
what's missing".

- **Section 5** lists the decisions and the user's answers. Section 6 applies them.
- **Section 7** holds what came after: storage facts from the APK and the device, folders needing
  access, the step order, and the architecture decision (separate concerns).
- **Section 8** verifies the schema and approach against the case set. Findings F1–F8 change the schema,
  the run-time rules or the wording.
- **Section 9** replaces the location, folder and file parts of the schema with one model, places. It
  absorbs F2–F6 and is checked against all 19 apps.
- **Section 10** adds files per core, folder or game to that model, from RetroArch's source, and asks
  about a per-system scope.

**Sources:**

- **The old schema, as its data shows it.** A script read all 31 files in
  `retro-emulation-scripts/discovered/apps/` and all 93 in `discovered/cores/` (all `format: 2`). It
  counted every field, its types and its values. The old project's code wasn't read, so a field that its
  code knows but no file uses is missing here.
- **Which apps the counts cover:** unless a count says "all 31", it covers the 19 of reap's 20 apps that
  have a file there. WatermelonDS has none.
- **The new schema:** impl-05 and the docs as they stand, including today's uncommitted fixes (typed
  facts, keys as places, closed vocabularies).
- **Facts found since:** RetroArch's source at v1.22.2 (`69a4f0e`), and the old data's device findings.

## 1. The short version

The new schema models the generic part well: a full setting list per app, compared release by release,
with where each config file lives and what can move it. It models storage and folders far too thinly,
and those are the areas where the old project kept rebuilding its schema.

1. **Storage access is a set of capabilities, not one mode** ([2.2](#22-storage-access)).
2. **Locations need a path, a condition for each root, and a volume** ([2.3](#23-where-a-file-lives)).
3. **Each folder purpose needs its own facts.** For most apps, BIOS and saves are fixed folders inside the
   app's data folder. So `folders.bios` and `folders.saves` reach only a few apps, which contradicts
   `settings.md`'s "reap points each app at each folder" ([2.4](#24-folder-purposes-data-roms-bios-saves)).
4. **A picked folder needs a grant that only the system picker gives**
   ([2.5](#25-the-folder-picker-saf)).
5. **Some files appear only on a normal exit, which a force-stop never gives**
   ([2.6](#26-when-files-appear-and-change)).
6. **Facts belong to a build, not an app.** RetroArch's buildbot build and its Play Store "Plus" build
   share a package name and have opposite storage ([2.1](#21-which-build-the-facts-describe)).
7. **Smaller gaps:**
   - labels, enums, secrets and list-shaped keys ([2.7](#27-settings));
   - the mapping's shapes ([2.8](#28-how-a-shared-setting-reaches-an-apps-keys));
   - device provenance and a schema version ([2.9](#29-provenance-and-versioning)).

## 2. Dimension by dimension

Each dimension has four parts: what the old schema holds, what the new one holds, what's known, and what's
missing. "Proposed" marks my suggestions.

### 2.1 Which build the facts describe

- **Old:**
  - `identity` lists 40 packages for the 31 apps, and products with a default;
  - `coexist` says whether two builds can be installed side by side (4 of all 31);
  - it also records the role (emulator or frontend) and the systems each app runs;
  - `shared_access` is kept per package. melonDS has three: `me.magnum.melonds`, `.nightly` and
    `me.magnum.melondualds`.
- **New:** one stored list per reap app, scanned from one flavor (RetroArch's `aarch64`). Nothing records
  which package or build it describes.
- **Known:**
  - **RetroArch's two builds share a package.** The `aarch64` flavor (`build.gradle:53`) and the
    Play Store's `playStorePlus` (`build.gradle:84`) are both `com.retroarch.aarch64`. The first targets
    SDK 28 (`defaultConfig`, `:41`) and gets legacy storage; the second targets 35 (`:86`) and gets
    scoped storage. Only the signer tells them apart.
  - PPSSPP has a Gold package. Eden and NetherSX2 each have two builds that can sit side by side.
- **Missing:** which packages and build (signer) a stored list covers, and a check at run time that
  the installed app is one of them. *Proposed:* the stored list names them. Another build gets "no
  facts for this build" rather than wrong facts.

### 2.2 Storage access

- **Old:** per package, the target SDK, each storage permission with its `maxSdkVersion`, the legacy
  flag, whether the app uses the folder picker, and the build flavor.
- **New:** one `storage.model` (`legacy`, `all_files` or `scoped`), plus the target SDK, the legacy flag
  and the permission names.
- **Known**, across the 19 apps:
  - **all-files access:** 9 request it (ARMSX1–3, Azahar, Eden, ES-DE, Pico8, Vita3K, Xendroid). It
    works only once it's granted;
  - **permissions that stop at an SDK level:** 7 cap a storage permission with `maxSdkVersion`.
    ARMSX1–3's write permission stops at 28, so on Android 13 they don't have it;
  - **the folder picker:** 8 use it, most alongside another mode;
  - **the legacy flag:** 4 set it. Android ignores it for apps that target 30 or later, which rules out
    Dolphin (37), Flycast (35) and PPSSPP (36). Only RetroArch (28) gets legacy storage;
  - **no record:** DuckStation and NetherSX2.
- **Missing:** one model can't say "all files once granted, otherwise the picker", or "this permission
  stops at SDK 28". *Proposed:* store the raw facts, including `maxSdkVersion` and picker use. Then work
  out the effective access on each device at run time, from its SDK level and what's granted. reap
  already reads grants from `dumpsys package`.

### 2.3 Where a file lives

- **Old:** each file has a name, a path under its root (`Config/Dolphin.ini`, `PSP/SYSTEM/ppsspp.ini`),
  a format, and its roots in order. The roots are:
  - `app_external`, `app_private` and `shared:<folder>`;
  - a bare `shared`, for PPSSPP's memstick, wherever it is;
  - `saf:<where the URI is kept>`: Azahar's config sits in the folder picked at onboarding.

  Each file also has its boolean form (`true`, `True` or `yes`).
- **New:** a format, roots (`app_external`, `private`, `shared:<folder>`), and `set_by` (a setting, a
  preference, a folder pick, or a launcher). There's no path under the root.
- **Known:**
  - **a config inside the data folder moves with it:** PPSSPP's is under `<memstick>/PSP/SYSTEM`,
    Azahar's under `<user folder>/config`, Dolphin's under `<user folder>/Config`;
  - **conditions pick the root:**
    - RetroArch's data folder is `<SDCARD>/RetroArch` when shared storage is writable, otherwise the
      `EXTERNAL` folder, otherwise private storage (`platform_unix.c:1670`);
    - Dolphin uses `/sdcard/dolphin-emu` only under legacy storage;
  - **volumes:**
    - NetherSX2 creates its folders on both volumes;
    - redream used the internal volume's `Android/data`, and the SD card's stayed empty.
- **Missing:**
  - the path under the root;
  - two kinds of root: the app's data folder, and a picked folder;
  - what picks one root over another. `writing.md`'s rule, "the first root the file exists under",
    would edit a stale copy left by an older install or by another storage mode;
  - the volume.

  *Proposed:* each root carries its condition, checked at run time. The conditions would be: the
  default, shared storage writable, all files granted, a `set_by` choice, or an SDK range.

### 2.4 Folder purposes: data, ROMs, BIOS, saves

The old schema records each purpose separately; the new one has only the data folder. This table shows
how each purpose can be set, classified by script from the old data:

| purpose | a key in a file reap can write | a key in private storage | the picker's URI in a key | the owner picks, no key known | fixed by the app | absent | no facts |
|---|---|---|---|---|---|---|---|
| data folder | 5 | | 1 (Azahar) | 6 | 6 | | 1 |
| ROMs | 3 (Dolphin, as a list; ES-DE; Flycast) | 2 (Pico8, Xendroid) | 2 (Eden, as a list; Xemu) | 7 | | 3 (PPSSPP, RetroArch, Vita3K) | 2 |
| BIOS | 2 (RetroArch, Flycast) | 2 (ARMSX1, Xemu) | | | 9 | 2 (PPSSPP, Xendroid) | 4 |
| saves | 5 (ARMSX2, Dolphin, Eden, Flycast, RetroArch) | | | | 7 | 1 (Xemu) | 6 |

melonDS's keys are in a file the old data doesn't name, so it's counted under "no facts".

- **Old:** for each purpose:
  - who places it (`app`, `owner` or `absent`);
  - whether reap can create it before the first run (`seedable`);
  - its root;
  - the subfolders the app makes. For example, Azahar uses `sysdata` for BIOS and `sdmc` for saves,
    PPSSPP uses `PSP/SAVEDATA` and `PSP/PPSSPP_STATE`, and Vita3K uses `os0`, `vs0` and `sa0`;
  - for ES-DE, a flag that its data folder sits at the root of a volume.
- **New:** `data_folder` only. `folders.*` are shared settings, and each app's mapping gives their route.
- **Missing:** for each purpose:
  - how it's set (the table's columns);
  - the subfolders;
  - whether reap can create it first;
  - its slots. Dolphin's saves are two memory-card files and a Wii SD image, not one folder.

  **A design consequence:** a key reaches `folders.bios` in 2 apps and `folders.saves` in 5. Where an
  app fixes those folders, reap has only two levers: moving the data folder (8 apps), or copying files
  in (BIOS placement). `settings.md`'s "reap points each app at each folder" doesn't hold, and `plan`
  would mostly print notes.

  **Narrower still, found later ([7.2](#72-a-path-needs-access)):** a path key only works when the app
  can reach your folder on that device. On Android 13 that leaves RetroArch for BIOS files. For saves it
  leaves RetroArch, and ARMSX2 and Eden once their all-files access is granted.

### 2.5 The folder picker (SAF)

- **Old:**
  - a folder key's value has the form `saf_tree` in 6 of all 31 apps: Azahar's user folder, and ROMs
    in Citron, Eden, haku-x, Xemu and redream;
  - picker use is recorded per package;
  - DuckStation keeps its game folder as a tree URI in private preferences.
- **New:** nothing.
- **Known,** from Android's documented behaviour, not checked on the devices:
  - **access needs the pick:** an app without legacy or all-files access reaches a shared folder only
    after the owner picks it in the system picker, which grants that app access. Writing a folder's URI
    into the app's config grants nothing. I know of no adb command that grants it;
  - **what the picker refuses:** from Android 11 it refuses the storage root, `Download`,
    `Android/data` and `Android/obb`, so a picked folder must be a subfolder;
  - **the URI can be read back:** it names the volume and the path. Where it sits in a file reap can
    read, such as redream's `gamedir` or Eden's `config.ini`, reap can decode it and check that it names
    the wanted folder.
- **Missing:** for each folder key, the form of its value (a path, a tree URI, or a list of either), and
  whether it needs a grant. With those, a picked folder becomes a by-hand step: reap creates the folder
  first where it can, and checks the result where the URI is readable. Whether `dumpsys` shows the grants
  is open.

### 2.6 When files appear and change

- **Old:** notes only:
  - Cemu writes `settings.xml` on exit, not at first launch;
  - DuckStation reads no file pushed to it;
  - the NetherSX2 probe sent the app to the background so that its stop handlers ran.

  `retroarch.md` adds that RetroArch rewrites its config on a normal exit.
- **New:** the mapping's `first_run` (nothing, a tap, or a folder pick). For a missing file,
  `writing.md` says `apply` launches the app, waits for the file, and force-stops it.
- **Missing:** for each file, when it's created (first launch, going to the background, a normal exit,
  or a settings change), and whether the app rewrites it on exit. A force-stop is not a normal exit. A
  file written only on exit never appears while the app runs, so the wait for Cemu's would time out.

### 2.7 Settings

- **Old:** 10,382 settings in 25 of all 31 apps:
  - **types:** `string`, `int`, `bool`, `float`, `path`, and `enum` (301). 516 settings name an enum
    domain whose labels are listed;
  - **RetroArch only:** its menu labels (591), the macro behind each default, and `secret` on 12
    settings (`cheevos_password`, `cheevos_token` and others);
  - **other fields:** `repeated` (14), and values seen on a device (116);
  - **one write template:** PPSSPP writes `GraphicsBackend` as `"{value} ({label})"`;
  - **keys** joined with `.`, although keys contain `.`, `/`, `\` and `%20`.
- **New:** a file, a key as a place, a type (10), a default, and allowed values (no labels).
- **Missing:**
  - **labels,** to tell a person what to pick by hand;
  - **an enum type** with its labelled values;
  - **`secret`:** `plan` and `config show` print values, so a password set as a raw key would be printed;
  - **list-shaped keys:** Dolphin's ROM folders are a count plus `ISOPath{n}`, and Eden's are
    `gamedirs\size` plus `gamedirs\{n}\path`. These need a key template with a count;
  - **a value's written form,** where the app adds to the value.

### 2.8 How a shared setting reaches an app's keys

- **Old:** each topic has a shape:
  - **one key:** 83;
  - **a key per slot:** 37, for hotkeys, binds, saves, and BIOS per system;
  - **a value table:** 28;
  - **an indexed list:** 3.

  Bind slots include stick directions, hat directions, the C-stick, and the pad's device name (Dolphin's
  `GCPad1.Device`). Azahar keeps a bind under a key made from the keycode.
- **New:** a mapping line has a route, a file, a key and an encoder. Each shared setting gets one key.
- **Missing:**
  - slot maps for binds, and a slot vocabulary that includes sticks and hats. `settings.md` names only
    16 buttons;
  - value tables and lists;
  - the binding to a device name.

  These belong in the mapping, not the stored list, but the mapping's shape has to hold them before
  phase 3 writes mappings.

### 2.9 Provenance and versioning

- **Old:** `from` (`source` or `device`) plus free text. Some device evidence cites test fixtures:
  Dolphin's boolean form, and redream's settings. The files carry `format: 2`.
- **New:** `where`, a path and line at the commit. There's no device provenance and no schema version.
- **Missing:**
  - **a device kind** (model, Android build, app version, date). Closed-source apps need it, and so
    does anything only a device shows;
  - **a schema version.** Without one, an older file fails as "changed by hand" instead of "written by
    an older reap-scan".

### 2.10 Launchers

- **Old:** nothing.
- **New:** `set_by` launcher, for RetroArch's config and its data folder.
- **Known:**
  - ES-DE passes `CONFIGFILE` in all 434 of its RetroArch commands;
  - whether it passes `SDCARD` and `EXTERNAL` hasn't been checked;
  - an app that reaches only picked folders needs a launcher to hand it each game as a URI with a
    grant, not as a path.
- **Missing:** for each app, what a launcher must pass, and in which form. That belongs to ES-DE's plan
  (impl-09), but storage access ([2.2](#22-storage-access)) decides it.

### 2.11 Files per core and per game

- **Old:** a config folder and a remap folder, one app each. For cores: `library_name`, plus options with
  domains and labels.
- **New:** cores get the same two files, and RetroArch's per-core files are named by `library_name`.
- **Missing:** file name templates for files that exist once per core or once per game, such as
  RetroArch's per-core options and Dolphin's and PPSSPP's per-game settings.

### 2.12 Display (deferred)

The old schema has three things for display:
- the native resolution per system (6 of all 31 apps, and 24 cores);
- resolution-scale units and limits;
- value tables for the graphics backend.

Nothing is needed now. The display plan starts from them.

## 3. What the old schema got wrong

These are the patterns the new schema shouldn't repeat:

- **Mixed answers:** per-topic `answers` put facts, mapping and display rules in one bag, keyed by names
  like `roms (app)`.
- **Weak provenance:** provenance is free text, and test fixtures stand in for device evidence.
- **Enum maps in both directions:** they run from label to value in the RPCS3-family apps, but from
  value to label in Dolphin and the cores.
- **Joined keys:** keys are joined with `.`, which collides with characters inside the keys.
- **Loose roots:** a bare `shared`, and `saf:` followed by prose.
- **Hidden conditions:** storage modes and conditions live only in notes.
- **No validation:** Dolphin's hotkeys answer is `{from: device}`, with no keys.

## 4. What the new design already does better

- the generated list and the mapping that people edit are separate files;
- the list is deterministic and diffable, compared release by release, with Broken and the reproduce
  check;
- `set_by` records what decides a location. The old schema had that only in notes;
- typed facts and closed vocabularies (today's fixes);
- keys as places.

## 5. Decisions

1. **Builds:** is a stored list kept per reap app, or per package and build?
   ([2.1](#21-which-build-the-facts-describe))
2. **Storage:** should reap store capabilities and work out access per device, instead of storing one
   model? ([2.2](#22-storage-access))
3. **Locations:** should a location gain a path under its root, data-folder and picked-folder roots,
   volumes, and a condition for each root, replacing "the first root the file exists under"?
   ([2.3](#23-where-a-file-lives))
4. **Folders:** should each purpose get its own facts? And what should `folders.bios` and
   `folders.saves` mean when most apps fix those folders: a note, moving the data folder, or copying
   files in? ([2.4](#24-folder-purposes-data-roms-bios-saves))
5. **The picker:** is a picked folder always a by-hand step, with reap creating the folder first and
   checking the URI where it can read it? ([2.5](#25-the-folder-picker-saf))
6. **Files written on exit:** should reap record when each file appears, and what should it do for a file
   written only on exit? ([2.6](#26-when-files-appear-and-change))
7. **Settings:** should they gain labels, enums, secrets and list-shaped keys?
   ([2.7](#27-settings))
8. **The mapping's shapes:** these are needed before phase 3, not in impl-05.
   ([2.8](#28-how-a-shared-setting-reaches-an-apps-keys))
9. **Provenance:** should facts gain a device kind and a schema version?
   ([2.9](#29-provenance-and-versioning))

**Proposed order:**
- settle everything that changes the stored list's shape (1–7 and 9) before impl-05 runs, because
  phase 3 then fills many lists at once;
- the mapping's shapes come before phase 3;
- launchers come with impl-09, files per core with the cores, and display later.

### The user's answers (2026-10-14)

1–3: "yes".

4: "the folders should be moved to the shared location if they can be. otherwise the bios files should
be copied to where the app expects them".

5: "yes".

6: "idk, try to gracefully close the app?"

7: "yes".

8: not answered. It was marked as not needed before phase 3.

9: "i guess". Then on provenance generally: "so the old app was really anchored on provanance. i think
some of that is good but the new app should just keep track of enough to know how to check for changes
between versions and know the facts".

How each answer is applied is in [section 6](#6-schema-v2-against-the-19-apps) and in the docs.

## 6. Schema v2 against the 19 apps

Schema v2, as `docs/topics/scanning.md` now describes it, is the answers above applied:

- **build scope** (1);
- **storage** kept as what the app asks for, with the model worked out per device (2). Changed later: the
  stored list keeps only `picker`, and reap reads the rest from the APK and the device
  ([7.1](#71-where-storage-facts-come-from));
- **locations** as roots with a path, a condition, a volume and an SDK range, plus `data_folder` and
  `picked` (3);
- **`folders`** per purpose (4, 5);
- **a graceful close** (6);
- **labels, enums, secrets and list keys** (7);
- **`format`** and a device `source` (9).

Following the provenance answer, it keeps no line numbers. The scan reports them, but the stored list
keeps only the facts and the commit, or the device, they came from.

This table puts each of the 19 apps into v2's terms. It's the check that the schema can hold every case
known so far:
- the facts are from the old data and this session;
- `?` marks what's unknown, not what v2 can't hold;
- "both volumes" means the app creates its `Android/data` folders on the SD card too.

The storage column is the old data's record of what each app asks for. reap now reads that from the APK
and the device at run time, not from the stored list ([7.1](#71-where-storage-facts-come-from)).

| app | storage: what it asks for | data folder | config files | BIOS · saves · states · ROMs |
|---|---|---|---|---|
| RetroArch | target 28, legacy flag, read/write, picker in source | `shared/RetroArch` when shared access, else `app_external`, `private` as fallback; launcher `SDCARD`/`EXTERNAL` | `retroarch.cfg`: `app_external`, `private` fallback; launcher `CONFIGFILE`, preference `global_config_enable` | `system` · `saves` · `states` (each with a key) · none |
| ES-DE | all-files | `picked` at setup (the Nova's owner chose the SD card); must sit at a volume root | `settings/es_settings.xml` in the data folder | – · – · – · key `ROMDirectory` |
| Dolphin | target 37, legacy flag (ignored), read/write, picker | `shared/dolphin-emu` when shared access, else `app_external` | 6 INI files in `Config/` in the data folder | `GC` · `GC`, `Wii` + keys for 2 memory cards and the SD image · ? · list key `ISOPath{n}` |
| PPSSPP | target 36, legacy flag (ignored), read/write, picker | `picked` from SDK 31 (required); below that ? | `PSP/SYSTEM/ppsspp.ini`, `controls.ini` in the data folder | none · `PSP/SAVEDATA` · `PSP/PPSSPP_STATE` · none |
| Eden | target 36, read/write ≤ 32, all-files | `app_external` | `config/config.ini` in the data folder | `keys`, `nand/system/...` · key `save_directory` · ? · list key, `picker_uri` |
| Flycast | target 35, legacy flag (ignored), read/write, picker | chosen by a private preference, else `app_external`; `shared/flycast` when shared access | `emu.cfg` in the data folder | `data` + key `BiosPath` · keys for saves, states, VMU · (keys) · key `ContentPath` |
| Vita3K | target 35, read/write ≤ 29, all-files | chosen by the setting `pref-path`, else `app_external/vita` | `config.yml` in `app_external` | `os0`, `vs0`, `sa0` (firmware) · `ux0/user/00` · ? · none (installed) |
| Azahar | target 37, all-files | `picked` at first run (required); the URI is in the preference `CITRA_DIRECTORY` | `config/config.ini` in the data folder | `sysdata` · `sdmc` · ? · picked, no key |
| aPS3e | read/write ≤ 32, picker | `app_external`, both volumes | `aps3e/config/config.yml` in `app_external` | ? · ? · ? · picked, no key |
| Cemu | target 35, picker | `app_external` | `settings.xml` (written on exit), `controllerProfiles/controller0.xml` in `app_external`; `appSettings.json` private | `.` · `mlc01/usr/save` · ? · picked, no key |
| Xendroid | target 35, read ≤ 32, write ≤ 29, all-files | `app_external`, both volumes | `compose/*.toml` in `app_external`; DataStore private | none · `compose/content` · ? · private key |
| ARMSX2 | target 37, write ≤ 28, all-files | chosen at first run (internal, SD card or own folder, kept privately), else `app_external` | `PCSX2-Android.ini` in the data folder | `bios` · keys for memory cards, states · (key) · picked, no key |
| ARMSX3 | target 37, write ≤ 28, all-files | as ARMSX2 | `config/config.yml` in the data folder | `config/dev_flash` (firmware) · fixed · ? · picked, no key |
| ARMSX1 | target 36, write ≤ 28, all-files | as ARMSX2 | `settings.toml` private | private key · ? · ? · picked, no key |
| melonDS (3 packages) | target 36, picker | `app_external` | preferences, private | picked · beside the ROM by default (`use_rom_dir`), or picked · ? · picked |
| NetherSX2 (2 builds) | ? | `app_external`, 15 folders on both volumes | none reachable | ? · ? · ? · ? |
| DuckStation | ? | `app_external` (from its own log) | none reachable; a pushed `settings.ini` was ignored | `bios` · `memcards` · `savestates` · `picker_uri` in private preferences |
| Xemu | target 36, picker | `app_external/x1box`, `private` as fallback | preferences, private | private keys · none · none · `picker_uri` in a private key |
| Pico8 | target 28, all-files | `shared/Documents/pico8` | `settings.cfg` private | `.` · ? · ? · `data/carts` + private key |

**What v2 still can't hold:** four cases, each needing one small addition:

1. **ES-DE's data folder must sit at the root of a volume.** That's a check on the `data_folder` you
   give it, not a location fact. *Proposed:* a per-app check in its mapping.
2. **melonDS keeps saves beside the ROM.** *Proposed:* a `beside_rom` placement in `folders`.
3. **Firmware isn't BIOS files.** Vita3K's `os0`/`vs0`/`sa0`, Eden's `nand/system`, and ARMSX3's
   `dev_flash` are filled by the app installing a firmware package. BIOS placement can't copy files into
   them. *Proposed:* a separate `firmware` purpose. It can wait for the BIOS placement plan, since
   adding it doesn't change any existing field.
4. **ARMSX1–3's three first-run choices:** which root each choice means is unknown. v2 can hold each
   choice once its root is known (`app_external` on the SD card volume, or `picked`).

None of these changes what impl-05 builds for RetroArch. They're for the scanners that hit them.

## 7. After the answers (2026-10-14)

### 7.1 Where storage facts come from

The user asked: "so how is all of the storage permission stuff being discovered? source? app manifest?
on device?" Until then it was mostly source: impl-05's RetroArch scanner read `build.gradle` and the
source's `AndroidManifest.xml`, and reap would have worked out the model by Android's rules.

What each place can tell:

| fact | source code | the APK's manifest | the device |
|---|---|---|---|
| target SDK | `build.gradle`, parsed per app (Groovy or Kotlin, variables, version catalogs, flavor overrides) | exact, for the build reap installs | `dumpsys package` |
| storage permissions and their limits | the app's own manifest, before library manifests merge in | the final, merged list | requested, and whether granted |
| legacy flag | yes | yes | the `LEGACY_STORAGE` app op, which also says whether it's in effect (open check 10) |
| what's granted | no | no | yes. The grants step already reads it |
| whether the app uses the picker | yes, in the code | only by searching the compiled code for the picker's name | no |
| where the app puts files with and without access | yes | no | no |

**Decided** (user: "if that truly is the best place for it yes"). Checking that it truly is the best place
refined the proposal:
- **once installed, the device is the truth.** Android has already dropped permissions above their
  `maxSdkVersion` and decided legacy storage;
- **before install, the APK predicts,** for `plan`. reap already downloads and inspects every wanted APK
  on each run;
- **source gives only behaviour:** `picker`, and the location conditions. The stored list keeps `picker`,
  plus `build.target_sdk` as the build check's fingerprint.

In the docs: `install.md` (Download and inspect, Storage access), `scanning.md`, and open checks 10 and 11
in `devices.md`.

### 7.2 A path needs access

Found while answering 7.1. Writing a folder's path into an app's config helps only if the app can reach
that folder on the device: through legacy storage, or all-files access once granted. With the picker only,
a path gets the app nothing, even when it has a path key. Dolphin (SDK 37, no all-files access) has
memory-card path keys, but on Android 13 it can't open `/storage/emulated/0/Save Files`.

So `writing.md`'s Folders section now asks first whether the app can reach your folder, and only then how
it takes the folder. Where it can't, the folder is a pick in the app.

### 7.3 The other follow-ups

- **Saves and states an app fixes stay where it keeps them:** "yeah, i guess that's all we can do".
- **BIOS placement:** "only do now if it will affect this work". It doesn't: the stored list already
  records where each app expects BIOS files (`folders.bios`). So it stays a later plan.
- **The device probe for closed-source apps:** "yeah its all that we can do".
- **The steps:** "this does mean the steps need to be well defined since those will have to happen before
  the config writing". The order is now in `writing.md`, The settings step:

  ```
  apps      install; each APK says what its app asks for
  grants    grant what apps ask for (storage permissions, the all-files app op)
  cores     sideload cores
  settings  per app:
              1 build      is the installed app the build the facts describe?
              2 access     what can it reach here?   plan: predicted from the APK + planned grants
                                                     apply: read from the device
              3 locations  data folder and files, from the stored list's conditions + access
              4 read       each file (apply closes the app first, then reads again)
              5 changes    each setting by its route; each folder by access
              6 write      apply only: managed keys, then read back; by-hand steps listed
  obtainium import
  ```

### 7.4 One class per app, or separate concerns?

The user asked: "should each app just have one class and different interfaces for these concerns (config
writing, device reading, etc) or should these be completely seperate".

**Decided: separate** (user: "keep them separate"). It's applied in `architecture.md`, "Where revision 2
plugs in". The proposal it was decided on:

```
per app: data, no code
  <app>.keys.json   facts, written by the scanner
  <app>.yaml        routes, written by people

reap: one unit per concern, none of which names an app
  reap.apk        what an APK asks for
  reap.device     what the device reports: package state, app ops, files
  access (new)    what an app can reach here; used by the grants and settings steps
  reap.settings   locations → format handlers → encoders → routes

reap-scan: the only per-app code
  scan/apps/<app>.py   one scanner per app: source → facts
```

Why not one class per app:
1. **Different times, different people.** Scanning is maintainer-only, needs git, and `reap` must never
   import it. A per-app class would mix it with on-device code, and end up split in two anyway.
2. **Data is checked on every release; code isn't.** When an app drops a key, a mapping line using it
   shows up as Broken in the scan report. The same key hard-coded in a class silently stops working.
3. **New settings stay code-free** ("i just want to make sure that this design can easily add new
   settings"). With classes, one new setting means editing every class.
4. **One tested path, no drift.** Twenty classes would each re-implement locating, closing and reading
   files, slightly differently. That's how the old project piled up quirks.

**The cost:** the data has to describe every app, which is what this review was for. A quirk the data
can't express gets a named handler that the mapping refers to, such as an encoder for Azahar's
keycode-based binds, not an app class. If one app needs several such handlers, the data model is missing
something.

**Why `access` is its own unit:** the grants step needs it too. The all-files grant would come from what
the APK asks for, and so could RetroArch's two storage-permission grants, which are hard-coded today.


## 8. Verification (2026-10-14)

The user: "i think you need to read plans/2026-10-14-app-facts-review.md and reallly think through all of
these concerns and verify that the schema and approach trully handles this".

### The case set

- **Concerns:** the 12 dimensions in section 2, the 9 decisions in section 5, the 4 gaps in section 6, and
  the 4 follow-ups in section 7.
- **Apps:** the 19 apps with data in the old project, plus WatermelonDS, which has none. reap's catalog
  maps each app key to exactly one package (`src/reap/data/defaults.yaml:80-89`). For example, `melonds` is
  `me.magnum.melonds` and `watermelonds` is `me.magnum.melondualds`.
- **Facts re-checked from data or source this session, not taken from earlier sections:**
  - storage access per package, by script;
  - how each folder purpose can be set, by script;
  - RetroArch's `build.gradle` and `platform_unix.c`, at the lines cited.
- **Docs read end to end for this:** `writing.md` (all 303 lines), `scanning.md` 16–230 (the schema),
  `install.md` 118–172, `configuration.md` 95–136, `settings.md` 111–165, `architecture.md` 161–240, and
  the app-configuration plan's phases (421–447).

### What holds, and the cases it was checked against

- **Storage read from the device** needs no stored facts. So DuckStation and NetherSX2, which have no
  storage record, are handled the same way as every other app (`install.md:156-161`).
- **Conditions on roots** express the location cases in the data:
  - RetroArch's three data-folder cases;
  - Dolphin's folder that exists only with shared access;
  - PPSSPP's pick, required from SDK 31 (`scanning.md:62-71`).
- **Files inside the data folder** cover PPSSPP, Azahar, Dolphin, ARMSX2, ARMSX3, Eden, Flycast and ES-DE
  (`scanning.md:91-92`).
- **Settings:**
  - list keys cover Dolphin's ROM folders and Eden's, whose items have several fields each (`path`,
    `deep_scan`);
  - enum labels now go one way only;
  - `secret` covers RetroArch's 12 keys. The scanner's rule must match whole suffixes, because
    `netplay_show_passworded` is a switch, not a secret.
- **A stale copy** in another root is reported and never edited (`writing.md:90-92`).
- **RetroArch's folders don't depend on its launcher, once written.** If reap writes `system_directory`,
  `savefile_directory` and the others explicitly, they no longer depend on whether a launcher passes
  `SDCARD`. That makes the open ES-DE question ([2.10](#210-launchers)) matter less for folders.
- **Separate concerns** (7.4) show no conflict with any case.

### Findings that change the schema or the approach

**F1. A build is one package, and a mismatch shouldn't skip** ([2.1](#21-which-build-the-facts-describe)).
- **Where:**
  - `scanning.md:41` gives `build` a list of `packages`, but one `flavor` and one `target_sdk`;
  - `writing.md:73-77` skips every setting when the target SDK doesn't match.
- **Cases:**
  - reap's catalog has one package per app;
  - melonDS's repository builds three packages from two flavors, and two of those packages are reap
    apps (`melonds`, `watermelonds`);
  - RetroArch's two builds share a package.
- **Problems:**
  - a list of packages with one flavor can't say which flavor makes which package;
  - skipping contradicts `writing.md:246-251`, which writes anyway with a note (the user's "Write, with a
    note"). The conditions already adapt locations to storage, so the Play Store RetroArch's facts mostly
    hold;
  - the fingerprint comes from per-app Gradle parsing, which 7.1 rejected as fragile. A misread would
    skip every setting.
- *Proposed:*
  - `build` is one `package` (the catalog's `pack_id`), its `flavor`, and its `target_sdk`;
  - a mismatch writes, with a note, as a version mismatch does;
  - `watermelonds` gets its own list, from melonDS's repository.

**F2. A chosen location doesn't say which choice gives it** ([2.3](#23-where-a-file-lives)).
- **Where:**
  - `scanning.md:59-60`: the root kinds; `picked` is "a folder the owner picks in the app";
  - `scanning.md:67`: `chosen`;
  - `scanning.md:72-76`: `set_by`.
- **Cases:**
  - Vita3K's data folder is the plain path in the setting `pref-path`, which reap writes;
  - Flycast's is a private preference;
  - ARMSX1–3's is a first-run choice kept privately;
  - PPSSPP's, Azahar's and ES-DE's are picked folders;
  - RetroArch's `retroarch.cfg` has two `set_by` entries.
- **Problem:** the only root kind for "wherever the choice points" is `picked`, which doesn't fit a
  setting's path. A chosen root also doesn't say which `set_by` entry supplies its place.
- *Proposed:* a root `chosen` that names the `set_by` entry whose value is the place. `folder_pick` stays
  as one kind of choice.

**F3. Access is per volume, and per read and write** ([2.2](#22-storage-access), [7.2](#72-a-path-needs-access)).
- **Where:** all three treat shared access as "can use any path":
  - `scanning.md:64-66`;
  - `writing.md:162-163`;
  - `install.md:139-140`.

  But `settings.md:128-129` lets `device.storage` be an SD card.
- **Cases:**
  - the user's devices use SD cards. On the Nova, ES-DE's folder was put on the card, and DuckStation's
    game folder URI names a removable volume (old data);
  - RetroArch has legacy storage.
- **Problem:**
  - since Android 4.4, an app writes to a removable volume only inside its own app folders, unless it
    goes through the picker. That's Android's documented rule, not checked on the devices;
  - so with `folders.saves` on an SD card, RetroArch could read ROMs there but not write saves;
  - whether all-files access covers removable volumes isn't known;
  - `dumpsys` and `appops` report permissions, not what each volume allows.
- *Proposed:*
  - access becomes, for each volume, whether the app can read and whether it can write. Legacy storage
    reads and writes the primary volume and only reads a removable one;
  - all-files access on a removable volume is a device check;
  - the Folders rule asks for write access for saves, states and the data folder, and read access for
    ROMs and BIOS files.

**F4. Changing a data folder that's picked by hand** ([2.3](#23-where-a-file-lives)).
- **Where:**
  - `writing.md:86-88`: `chosen` holds for "one it made itself";
  - `writing.md:94-96`: a missing file makes reap ask for a `data_folder`;
  - `writing.md:237-242`: `--move-files` moves before the pick is listed;
  - `writing.md:273-275`: reap records only that a by-hand step was listed;
  - `scanning.md:183`.
- **Cases:** 7 of the 8 apps with a data folder you can set do it by hand (ES-DE, PPSSPP, Azahar, Flycast,
  ARMSX1–3). Only Vita3K's is a setting reap writes.
- **Problems:**
  - between listing the pick and the user doing it, reap treats its own value as in effect;
  - the app's files are still in the old folder, which isn't a root the scan knows. So reap says
    "nowhere" and asks for a `data_folder` that's already set;
  - with `--move-files`, the files move before the pick, so the app sees an empty folder until the user
    picks.
- *Proposed:*
  - `state.json` records each app's data folder in use, and a pick that's due;
  - while the pick is due, reap keeps using the previous folder and says the pick is due;
  - the pick counts as done once the app's file shows up in the new folder.

**F5. `picker` for an app read on a device** ([2.5](#25-the-folder-picker-saf), [2.9](#29-provenance-and-versioning)).
- **Where:** `scanning.md:44` makes `picker` required, but the probe at `scanning.md:214-219` reads only
  the manifest, folders and files.
- **Case:** DuckStation keeps its game folder as a picker URI (old data), so it uses the picker. A probe
  can't see code.
- *Proposed:* `picker` can be `null`, meaning unknown. The probe searches the APK's compiled code for the
  picker's action, `android.intent.action.OPEN_DOCUMENT_TREE`, and otherwise leaves `null`.

**F6. Cores' files** ([2.11](#211-files-per-core-and-per-game)).
- **Where:**
  - `scanning.md:87-92`: files have fixed names;
  - `scanning.md:202-206`: the mapping holds `library_name`;
  - `writing.md:224-226`.
- **Cases:**
  - the 24 default cores in phase 3 (plan `:429-430`);
  - a core's options live in RetroArch's data folder, under a folder named by its `library_name`;
  - the old data has `library_name` from source for all 93 cores.
- **Problems:**
  - a stored list can't name a file per core, or a file in another app's folder;
  - `library_name` is a source fact, yet it's put in the mapping.

  This hits phase 3, not impl-05.
- *Proposed:*
  - RetroArch's stored list gets file names with a `{library_name}` slot;
  - a core's list holds its `library_name` and its options;
  - settle this before phase 3.

**F7. The mapping's shape, the device probe and `reap.access` have no plan** ([2.8](#28-how-a-shared-setting-reaches-an-apps-keys)).
- **Where:**
  - section 5's item 8 says the shapes are needed before phase 3 (`:315`), but phases 2–5 don't assign
    them (plan `:421-447`);
  - the docs already depend on the mapping: `writing.md:181-182` (the folder rows), `:187` (chords), and
    `scanning.md:163-166` (`first_run`, and the version each fact was checked on).
- **Cases:** phase 3 writes 20 apps' mappings.
- *Proposed:*
  - the mapping's schema as a task in impl-07, or a design step before phase 3;
  - the device probe joins impl-06;
  - `reap.access`, reading storage facts from the APK, and the grants change join impl-08.

**F8. Stale and conflicting text** from today's changes:
- `install.md:124`: "every app whose stored list requests all-files access". The stored list no longer
  holds permissions (`scanning.md:51-54`).
- `install.md:122` hard-codes RetroArch's grant, while `architecture.md:221-222` has the grants step grant
  the storage permissions each app asks for.
- `writing.md:40`: "Steps 2 to 4 only read, so plan runs them too". But `plan` runs steps 1 and 5 too: it
  lists the changes.
- `writing.md:175` and `settings.md:120-121` state BIOS copying as if it happens now. It's a later plan, so
  until then `plan` only says where the app expects BIOS files.
- `scanning.md:334`: WatermelonDS's "its own repository wasn't scanned". The catalog's
  `me.magnum.melondualds` is, in the old data, a build from melonDS's repository.

### Smaller findings

- `writing.md:205-211` needs `controllers.auto_map` for binds, but `controllers` can be `null`
  (`scanning.md:48`). There's no rule for "unknown".
- `writing.md:67` lists a by-hand step with its value, but `scanning.md:117` says a secret is never
  printed.
- `scanning.md:80-82`: `picked` can't tell a folder pick from file picks. melonDS asks for each BIOS file.
- `scanning.md:153-154`: `reviewed` holds a release and a commit, which a device-probed list doesn't
  have.
- `settings.md:137-138` says a picked folder must be a subfolder, and ES-DE's must sit at a volume root
  (section 6, gap 1). `configuration.md:129-132` checks neither.
- `writing.md:178` creates the folder before a pick, but says nothing about a path key. An app may fail on
  a missing folder.
- A file whose location is `data_folder`, in an app whose `data_folder` is `null`: the loader should
  refuse it.
- **Open facts for scanners, not schema gaps:** aPS3e, Xendroid and NetherSX2 keep folders on both
  volumes, and which copy is live is unknown. The default rule takes the primary one.

### Device checks to add

- **12:** adb can write a folder on the SD card.
- **13:** an app reads, and later rewrites, a config file that reap replaced in its `Android/data` folder.
  Check 9 showed only that adb can write there.
- **14:** RetroArch (legacy) can read the SD card outside its own folder but not write it, and an
  all-files app (ES-DE or ARMSX2) can write it.
- **15:** whether `dumpsys` shows an app's picker grants (open since 2.5).

### Conclusion

- **What holds:** the schema and approach handle the cases checked, apart from F1–F8.
- **Before impl-05's code:** F1, F2 and F5 change `reap.appdata`'s schema. F3 changes what `when` means.
  F4 changes the run-time rules and `state.json`.
- **Before phase 3:** F6 and F7.
- **Wording:** F8.

Section 6 said "None of these changes what impl-05 builds" (`:408`). That was true of its four gaps, but
not of F1, F2 and F5.

### The user's answers to section 8

- **F1:** "yea write with a note". Applied: `build` is one `package`, and a different build is written to
  with a note (`scanning.md`, `writing.md`).
- **F7:** "yeah those plans are fine". Applied to the app-configuration plan's phases:
  - impl-06 gets the device probe;
  - impl-07 gets the mapping's schema;
  - impl-08 gets `reap.access`, the APK's storage facts, and the grants change.
- **F8:** applied. Correcting it also found that Pico8, like RetroArch, targets SDK 28 and asks for both
  storage permissions, so the legacy grant row now names both.
- **F3:** "that's not the case with SAF right?" Right: a folder picked through the system picker can be on
  the SD card, and the app can write there through the grant. The restriction is on plain paths.
  - **What it narrows to:** a path route to a folder on the SD card. Legacy storage can read it but not
    write it outside the app's own folder there. All-files access can probably write it (device check
    14).
  - **Where it bites:** RetroArch, whose saves and states can't go to the SD card by path. They can go on
    the primary volume, in RetroArch's own folder on the card, or through its picker, if the buildbot
    build enables it (open).
  - *Proposed change:* the Folders rule checks the folder's volume against the app's access for path
    routes only. Waiting for the user.
- **F4:** "how does reap know what folder is currently in use? i thought these apps kept that in
  perferences or private data". It doesn't, from the preference: reap can't read private storage. So the
  first proposal, recording the folder in use, was wrong as stated. What reap can see is evidence:
  - **the app's own file:** for most of the 8 apps, the stored list names a file that lives inside the
    data folder. That's ES-DE's `settings/es_settings.xml`, PPSSPP's `PSP/SYSTEM/ppsspp.ini`, Azahar's
    `config/config.ini` and Flycast's `emu.cfg`; ARMSX2's and ARMSX3's are to confirm. Vita3K's choice is
    a setting reap can read (`pref-path` in `config.yml`). ARMSX1 keeps its settings private, so only its
    data subfolders are evidence, which is weak;
  - **where reap looks:** the folder you set, the stored list's roots, and the folder where reap last
    found the app's file. `state.json` would record that last folder as an observation, not as a wish;
  - **maybe the picker grant:** if `dumpsys` shows it (device check 15), it names the picked folder
    directly.

  *Proposed rule:*
  - the file in the folder you set means that folder is in use;
  - the file only in another folder means that one is in use. reap writes there and says the pick is
    due;
  - files in two folders: reap reports both and edits neither;
  - the file nowhere: reap asks.

  Waiting for the user.
- **F2, F5 and F6:** no answer yet. They're applied together with F3 and F4 once the user confirms.

## 9. One model: places (2026-10-14)

The user, approving F2–F6: "sure apply those. but the whole point of this conversation right now is that
there are so many dimensions and combinations to this. and the same app can support multiple for
different things (the app root vs paths for like saves). i just want to model all of this in a sane way".

So F2–F6 aren't applied as patches. They're folded into one model, in `scanning.md` (Places) and
`writing.md` (Places).

### The model

Everything reap finds or changes is a **place**: the app's data folder, each config file, the folders behind
`settings.folders`, and any other place a rule needs. Every place has the same three facts, all from the
scan:

| fact | answers | values |
|---|---|---|
| `default` | where is it, unless something changes it? | alternatives in order, each a `base` (`app_external`, `private`, `shared`, `beside_rom`, another place, or `none`), a `path`, a `when` (`always`, `path_access`, `setting`, `fallback`), a `volume`, and an `sdk` range |
| `choices` | how can it be changed? | `setting`, `picker` (with where the URI is kept), `preference`, `first_run` or `launcher`; none means it's fixed |
| `marker` | how can reap tell it's in use? | a file the app keeps in it |

Three rules apply to every place of every app:
1. **What the app can reach:** read and write by path on each volume, from the device (`install.md`,
   By volume), plus anything picked through the picker.
2. **Where a place is now:**
   - fixed, or moved only by a launcher: its default;
   - moved by a readable setting: the setting;
   - moved by the picker with a readable URI: the URI;
   - moved privately: evidence, meaning the marker in the folders reap knows;
   - inside another place: wherever that place is.
3. **Moving it to your folder:** the first choice that works on this device.
   - A setting works only if the app can reach your folder by path.
   - Anything else is a step you do in the app. A first-run choice works only before the app has first
     run.
   - A place with no working choice stays put, moves with the data folder, or gets BIOS files copied in
     later.

The app with different mechanisms for different things is the normal case. RetroArch's `data` moves only by
its launcher, while its `saves` move by a setting. PPSSPP's `data` moves by the picker, while its saves sit
fixed inside it.

### How it absorbs F2–F6

- **F2:** a choice names its own mechanism and where its value is kept, so nothing has to point from a
  root to a `set_by` entry.
- **F3:** rule 1 works out access per volume, and rule 3 asks for read access for ROMs, BIOS files and
  firmware, and read and write access for the rest.
- **F4:** rule 2 uses evidence. `state.json` keeps where a marker was last seen, which is something reap
  saw, not a wish.
- **F5:** the app-wide `picker` flag is gone. A picker is a choice on the places that have one, so a
  device probe records it per place, asking the person running it.
- **F6:**
  - a path can hold `{library_name}`;
  - a core's settings name a place of RetroArch's, such as `retroarch:core_options`;
  - `library_name` moves into the core's stored list;
  - `when: setting` covers RetroArch's `global_core_options`, which is off by default (from the scan).

### Correction found while writing it

Section 8 said "melonDS asks for each BIOS file". The old data says otherwise: melonDS has two BIOS
*folders*, `bios_dir` (DS) and `dsi_bios_dir` (DSi), each picked. The app that has you pick BIOS files is
Xemu (`flash`, `hdd`, `mcpx`). So one purpose can take more than one place, and a `file` place with a
picker choice is real.

### The 19 apps as places

This is the check that the model holds every case. The facts are from the old data and this session; `?`
means unknown, not something the model can't hold. "In data" means `base: data`.

| app | `data` | config files | BIOS · saves · states · ROMs |
|---|---|---|---|
| RetroArch | `shared/RetroArch` if path access, else `app_external`, `private` as fallback; `launcher` | `retroarch.cfg` in `app_external`; `launcher`, `preference` | `system`, `saves`, `states` in data, each with a `setting` · none |
| ES-DE | `none`; `first_run` (setup picker); marker `settings/es_settings.xml`; `at_volume_root` | `settings/es_settings.xml` in data | none · none · none · `setting` `ROMDirectory` |
| Dolphin | `shared/dolphin-emu` if path access, else `app_external` | 6 INI files in `Config/`, in data | `GC` in data · `GC`, `Wii` in data (the memory-card keys are file settings) · ? · `setting`, a list (`ISOPath{n}`) |
| PPSSPP | `none` from SDK 31; `picker` (URI private); marker `PSP/SYSTEM/ppsspp.ini` | `PSP/SYSTEM/ppsspp.ini`, `controls.ini` in data | none · `PSP/SAVEDATA` in data · `PSP/PPSSPP_STATE` in data · none |
| Eden | `app_external` | `config/config.ini` in data | `keys` in data; `firmware` in data (app installs) · `setting` `save_directory` · ? · `picker`, URI in a readable list setting |
| Flycast | `app_external`, or `shared/flycast` if path access; `preference` (home); marker `emu.cfg` | `emu.cfg` in data | `data` in data + `setting` `BiosPath` · `setting`s (saves, VMU) · `setting` · `setting` `ContentPath` |
| Vita3K | `app_external/vita`; `setting` `pref-path` | `config.yml` in `app_external` | `firmware` `os0`, `vs0`, `sa0` in data (app installs) · `ux0/user/00` in data · ? · none |
| Azahar | `none`; `picker` (URI in preference `CITRA_DIRECTORY`); marker `config/config.ini` | `config/config.ini` in data | `sysdata` in data · `sdmc` in data · ? · `picker` (private) |
| aPS3e | `app_external` (both volumes) | `aps3e/config/config.yml` in `app_external` | ? · ? · ? · `picker` (private) |
| Cemu | `app_external` | `settings.xml`, `controllerProfiles/controller0.xml` in data; `appSettings.json` private | data · `mlc01/usr/save` in data · ? · `picker` (private) |
| Xendroid | `app_external` (both volumes) | `compose/*.toml` in data; DataStore private | none · `compose/content` in data · ? · `preference` |
| ARMSX2 | `app_external`; `first_run` (internal, SD card, own folder); marker to confirm | `PCSX2-Android.ini` in data | `bios` in data · `setting`s (memory cards) · `setting` · `picker` (private) |
| ARMSX3 | as ARMSX2 | `config/config.yml` in data | `firmware` `config/dev_flash` in data · fixed · ? · `picker` (private) |
| ARMSX1 | as ARMSX2, with no reachable marker (settings private) | `settings.toml` private | `preference` · ? · ? · `picker` (private) |
| melonDS | `app_external` | preferences, private | two places (DS, DSi), each `picker` · `beside_rom` by default, or `picker` · ? · `picker` |
| NetherSX2 | `app_external`, 15 folders on both volumes | none reachable | ? · ? · ? · ? |
| DuckStation | `app_external` (from its log) | none reachable | `bios` in data · `memcards` in data · `savestates` in data · `picker` (private) |
| Xemu | `app_external/x1box`, `private` as fallback | preferences, private | three `file` places (BIOS image, hard disk, boot ROM), each picked · none · none · `picker` (URI private) |
| Pico8 | `shared/Documents/pico8` | `settings.cfg` private | ? · ? · ? · `data/carts` in data, + `preference` |

**What's left, all facts for the scanners and probes rather than gaps in the model:**
- what ARMSX1–3's three first-run choices point at;
- which copy is live for the apps with folders on both volumes (aPS3e, Xendroid, NetherSX2);
- NetherSX2's places;
- the `?` cells.

## 10. Files per core, folder or game (2026-10-14)

The user: "so retroarch might need a special case but the way to configure per system/game/dir settings are
config files in those locations. that doesn't really affect the retroarch.cfg facts but will matter for
setting things like the per system nintendo layout and shaders".

**RetroArch's facts, read in its source** (v1.22.2, `configuration.c`):
- **overrides** (`config_load_override`, `:4577`): `<config folder>/<library_name>/<library_name>.cfg`,
  then `<content folder>.cfg`, then `<game>.cfg`, each appended over the last, so the game's file wins.
  The core's folder name is its `library_name` (`:4586-4587`);
- **remaps** (`config_load_remap`, `:4868`): the same three names with `.rmp`, under
  `input_remapping_directory`. A controller's folder is added when `input_remap_sort_by_controller_enable`
  is on (default off). The game's file is tried first, and each found file jumps to `success`, so only the
  most specific one is read. Remaps don't stack;
- **switches,** all from the scan: `auto_overrides_enable` (on), `auto_remaps_enable` (on),
  `game_specific_options` (on) and `global_core_options` (off) (`:1795-1799`).

**Not a special case.** Per-core, per-folder and per-game files fit the places model with four additions,
now in `scanning.md` (Places):
- `scope` (`core`, `content_folder`, `game`);
- path names (`{library_name}`, `{content_folder}`, `{game}`, `{game_id}`, `{controller}`);
- `keys` (its own, or `like` another file's);
- `layering` (`stack` or `first`).

RetroArch only has more of these places than other apps. Other emulators' per-game settings files are the
same kind of place, and their scanners will say which they have.

**Writing them** (`writing.md`, ES-DE and RetroArch's cores):
- `cores.<key>.settings` and `options` go to the core's files;
- reap reads folder and game files and says when they override the core's.

**Per system, from the case set** (`defaults.yaml`):
- 49 systems; 33 run on RetroArch, across 24 cores;
- 6 cores serve more than one system: `fbneo` (2), `gambatte` (2), `genesis_plus_gx` (5),
  `mednafen_ngp` (2), `mednafen_pce_fast` (2) and `mesen` (2). Two standalone apps do too: Dolphin
  (GameCube, Wii) and Flycast (Dreamcast, NAOMI);
- every system sharing a core shares a maker, so a per-core Nintendo layout covers the layout. Per system
  matters for display (a Game Gear LCD shader versus a Genesis CRT one on the same core);
- for RetroArch, per system means content-folder files. Those line up with systems only when ROMs sit in
  one folder per system, which is the gate's ROM layout decision.

**Open for the user:**
1. Should config get `systems.<id>.settings`, and if so now, or with display?
2. Should RetroArch's scanner record its override, remap and core-option places, and the remap files' own
   keys (impl-05 drops them today), in impl-05, or in impl-09 where they're first written?

**The user's answers:**
1. A per-system scope: "yeah, i think it has to". So `systems.<id>.settings` goes into config.
2. RetroArch's per-core files: "sure impl-05". So its override, remap and core-option places, and the
   remap keys, are scanned in impl-05.
3. The ROM layout: "idk what the rom layout decision is. because its really just es-de's system dirs". So
   ROMs sit in ES-DE's system folders under `folders.roms`, which makes RetroArch's content-folder files
   per system.

## 11. The places model checked against the docs (2026-10-14)

The user, handing over to a fresh session: "before revising impl-05, check the places model against review
section 9". The check: `scanning.md` Places and its example, and `writing.md` Places, against section 9's
model table, its three rules, the F2–F6 absorption, the 19 app rows, and section 10's four additions.

**Holds:** every value in section 9's table is in `scanning.md`; the three rules are `writing.md`'s three
sub-sections; F2–F6 each have their place; section 10's additions are there; all 19 rows fit, checked one by
one.

**Six gaps, all shapes the code needs that the doc left open, and how each was closed:**

| gap | case that showed it | decided |
|---|---|---|
| G1: several places for one purpose | melonDS's two BIOS folders, Xemu's three BIOS files, Vita3K's three firmware folders, Dolphin's `GC` and `Wii` saves; `places` is keyed by name | a `purpose` field on folders (`data`, `bios`, `saves`, `states`, `roms`, `firmware`); names are free |
| G2: a `setting` choice on a list key | Dolphin's `ISOPath{n}`, Eden's game folders | reap adds your folder to the list |
| G3: `at_volume_root` named, not defined | ES-DE's `data` is `<volume>/ES-DE` | a boolean on the place: only the volume can be chosen |
| G4: `when` at two levels | core options "read only while a setting is on" | one `when`, on alternatives; a place with no alternative that holds isn't in use. An alternative's `when: setting` takes `if`, a list of conditions that must all hold, because a per-controller remap needs two switches on |
| G5: `keys` had no shape | overrides take `retroarch.cfg`'s keys; core-option files take the cores' | `own`, `cores`, or the name of the file place whose keys it takes |
| G6: compare still spoke of files and locations | | compare speaks of settings and places |

**Also decided for RetroArch's scanner:** the remap files' 823 keys are listed once, under `core_remap`, and
the folder and game remaps take `keys: core_remap`; the global core-options file is its own place,
`global_options`, beside `retroarch.cfg`, read while `global_core_options` is on. When it is, impl-09 writes
a core's options there, not to `core_options`.

**Per-system settings and the ROM layout** (the user's answers in section 10) are in the docs: `spec.md`
feature 12, `settings.md`, `configuration.md`, `writing.md`, and the app-configuration plan's gate.

**Honest labelling:** the vocabularies and shapes are structural, because `reap.appdata` refuses any other
value and the dry run's stored list is the proof (4,273 settings in 17 places, reproduced from the reviewed
commit). "Every row fits" is a reading, checked row by row and recorded in the task file, not enforced by
anything.

## 12. Terms (2026-10-14)

The user: "review the docs for conflation of terms. for example 'setting' can mean many different things.
i think before continuing we need to decide on some core terminology to build on".

**Case set:** `spec.md` (Terms, features 12–14), `architecture.md` (Where revision 2 plugs in),
`settings.md`, `scanning.md`, `writing.md`, `configuration.md`, read end to end; `install.md`,
`devices.md` and `defaults.md` by grep. Counts of the overloaded words per doc were taken first
(`setting`/`settings`: 55 in scanning.md, 62 in writing.md, 56 in configuration.md; `key`: 41 in
configuration.md, 35 in scanning.md; `folder`: 47 and 45; `default`: 19 in scanning.md).

### Findings, each with its lines

| term | senses found | where |
|---|---|---|
| **setting** | (1) reap's own setting, `hotkeys.menu`; (2) an entry in an app's file; (3) any config value; (4) an Android system setting; (5) the name of a mechanism; (6) a core option | (1) settings.md:44, spec Terms; (2) scanning.md:10, :46, :52, spec feature 13's title; settings.md:204 "every setting that app or core has" beside :205 "An unknown key", the same thing in two words; (3) configuration.md:27, :186, spec Terms "Profile: settings plus"; (4) writing.md:50–52, scanning.md:333–334; (5) `how: setting` scanning.md:153, `when: setting` :147; (6) scanning.md:243. Also "by-hand setting" settings.md:213 and "file-route setting" writing.md:311, which are routes |
| **key** | a config.yaml key; an app's file key; the keyboard-key type; the app identifier `apps.<key>` (but `systems.<id>` and `<app>`); the place field `keys`; "stream key"; "match key"; "managed keys" | configuration.md:99, :153; settings.md:193; scanning.md:70; configuration.md:163 vs :159 vs settings.md:31; scanning.md:128, :169; :74; configuration.md:38; writing.md:36 |
| **place** | a folder or file of the app; **also** "the key's place in the file" | scanning.md:113 vs :55–57, settings.md:197, configuration.md:169. Two meanings of the model's central word, in the same section |
| **default** | tier-1 built-in defaults; the default scheme; an app key's own default value; a place's locations | configuration.md:17, settings.md:19; settings.md:79; scanning.md:71, :101; scanning.md:134, :89. Two JSON fields called `default` with different types, 12 lines apart (:89, :101). writing.md:155 "its default" (place) and :158 "the default when it's unset" (key) |
| **shared** | a shared setting; shared storage | settings.md:44 vs scanning.md:139 `base: shared`, install.md:134, :166 |
| **config** | reap's resolved config; an app's config file; RetroArch's `config` place and `CONFIGFILE`; `reap config show`; "config has nothing to write" | configuration.md:3; writing.md:18, scanning.md:54; scanning.md:90, :94; writing.md:250 |
| **folder** | any directory; the four `settings.folders` purposes; `data_folder`; a content folder; "your folder" | settings.md:116; scanning.md:123 "the folders behind `settings.folders`" (the four have no name of their own); :165–166; writing.md:163, :179 |
| **map, mapping, remap** | the routes file; a mapping line; "mapped from"; "candidates for mapping"; "Remap it" beside RetroArch's remap files; `auto_map`; YAML maps | scanning.md:214; :234; :108; :401; :400 vs :163, :210; :45, writing.md:223; configuration.md:81 |
| **route vs choice** | a setting's route; a place's `choices`; "route" used for a choice; `choices` vs "a choice from a list" vs ES-DE's "each choice" | writing.md:60; scanning.md:152; settings.md:168; settings.md:225, writing.md:240 |
| **step** | a pipeline step; a by-hand step; automation steps | writing.md:6; :36, :186–188, settings.md:119; scanning.md:224, writing.md:66 |
| **state** | save states; `state.json` | settings.md:29, writing.md:260; writing.md:303, :306 |
| **system** | a console; Android; RetroArch's BIOS folder | `systems.<id>`; scanning.md:154 "the system picker", writing.md:52, scanning.md:333; scanning.md:89 path `system` |
| **plan** | `reap plan`; a project planning doc | settings.md:123, writing.md:193 "a later plan", in docs for users |
| **layer, tier, layout, layering** | waterfall tiers called layers; code layers; `controls.layout`; place `layering` | configuration.md:97, architecture.md:64 vs architecture.md:27; settings.md:54; scanning.md:172 |
| **controller(s)** | a model's controller facts; the app's `controllers`; `{controller}`; `profiles[].controller` | settings.md:74, writing.md:48; scanning.md:45; :168; configuration.md:185 |
| **list** | the stored list; the `list` field; the list of shared settings; a key "as a list"; YAML lists | scanning.md:20; :75; configuration.md:122; scanning.md:55; configuration.md:82. The file is `<app>.keys.json`, called a list, and holds places and the build |
| **source** | app source code; the stored `source`; `apps.<key>.source`, an Obtainium entry; "two sources" | scanning.md:9; :42; configuration.md:165; configuration.md:3 |
| **type** | a setting's "value type"; a key's `type` | settings.md:222 vs scanning.md:58, two vocabularies |
| **people** | "you"; "the owner"; "a person"; "the user's earlier work" | settings.md:3; scanning.md:68; scanning.md:23, :280; settings.md:80, :122, scanning.md:249, :316, :354, writing.md:118, :214, devices.md:83, :142, defaults.md:190. To a reader who is the user, "the user" is someone else |
| **emulator vs app** | `systems.<id>.emulator` takes an app key | configuration.md:108, :160 (revision 1) |
| stale | "Locations still hold": the section is gone | writing.md:77 |

### Proposed core terms

One sense each. The user decides; the recommendation is the whole table.

| term | means only | what changes |
|---|---|---|
| **setting** | one of reap's own: `hotkeys.*`, `controls.layout`, `folders.*`, `device.*`, defined in `settings.yaml` | "shared setting" is dropped; `settings:` in config stays |
| **key** | an entry in an app's own file, located by its **key path** (`[section, name]`) | the scan's `settings` → `keys`; `raw` holds keys; feature 13 "Knowing each app's keys"; `how: setting` → `how: key`; `when: setting` → `when: key`; the type `key` → `keyboard_key`; "the key's place" → "key path". A config.yaml key is a "config key" where it needs saying |
| **place** | a folder or file of an app | nothing else is a place |
| **purpose** | what reap uses a folder for: `data`, `roms`, `bios`, `saves`, `states`, `firmware` | `folders.*` are "the purpose folders"; "your `saves` folder" |
| **at** | where a place can be, in order (the alternatives) | the place field `default` → `at`. `default` then means a key's own default, and "built-in defaults" the tier |
| **moved by** | how a place can move: `key`, `picker`, `preference`, `first_run`, `launcher` | `choices` → `moved_by`, `how` → `by`; "choice" is freed |
| **route** | how a setting reaches an app: file, import, automation, by hand | unchanged |
| **mapping** | the per-app file of routes, and nothing with "map" in it elsewhere | "Remap it" → "give it another route"; "candidates for mapping" → "candidates for a route"; `auto_map` → `autodetect`; "auto-maps a pad" → "detects the pad" |
| **controller** | the physical pad, and the model's facts about it (`controller:`) | the app's field `controllers` → `input` (`autodetect`, `modifier`): how the app handles input, not a second "controller". Prose: "the model's controller facts" and "how the app handles input". User, 2026-10-14: "yeah, 1" to this over renaming the pad |
| **stored scan** | `<app>.scan.json`, what `accept` keeps; compared with a new scan | "the stored list" is dropped; `Facts` → the scan's facts. Alternative: keep `keys.json` and call it "the keys file", though it holds places and the build |
| **tier** | a waterfall tier; **layer** is a code layer only | configuration.md:97 and architecture.md:64 |
| **step** | a pipeline step | a by-hand step → an **instruction**; automation steps → **actions** |
| **save state** | always both words in prose | `state.json` is "the state file" |
| **Android** | the OS, named | "the system picker" → "Android's folder picker"; RetroArch's BIOS folder is "its `system` folder" |
| **you, a maintainer, the earlier project** | the reader; whoever runs `reap-scan`; `retro-emulation-scripts` | "the user's earlier work" → "the earlier project" |
| **revision** | a later version of reap | "a later plan" → "a later revision" |

Not proposed: renaming `systems.<id>.emulator` or `profiles[].controller`, both revision 1 and in users'
configs. Placeholders: `<app>`, `<core>`, `<system>` instead of `<key>` and `<id>`.

**Cost now versus later.** Renaming now is a pass over six docs, the impl-05 plan's code blocks and this
review; no other revision-2 code exists, so impl-05's stored scan and tests come out in the new terms.
Renaming after impl-05 has run is the same pass plus the stored scan, the mapping, five test files and a
`format` bump.

**What enforces it afterwards:** a doc test that greps the docs for the dropped phrasings ("the key's
place", "shared setting", "stored list", "by-hand step", "auto-map", "the user's earlier", "a later plan")
is structural. The glossary in `spec.md` Terms is a place to point at, not a check.

**Done (2026-10-14 14:08 CDT).** The user: "the rest of your suggestions are fine. make those changes now". Applied to
`spec.md` (Terms is now the glossary), `architecture.md`, the topic docs, the impl-05 plan and its code
blocks. Two names settled while applying: the place field that says whose keys a file holds is `keys_from`
(`own`, `cores`, or a file place), so that `keys` means only the scan's list of keys; and a `moved_by` entry
is a `Mover` in code, with `by` naming the mechanism. The dry run was repeated after the rename: 441 tests
pass on both Pythons and RetroArch's scan gives 4,273 keys in 17 places, reproduced. `tests/test_docs_terms.py`
greps the docs for the dropped phrasings.

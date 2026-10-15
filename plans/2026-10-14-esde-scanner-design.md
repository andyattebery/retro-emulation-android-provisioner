# ES-DE's scanner: design view before the plan

Written 2026-10-14, from `tasks/2026-10-14-esde-research.md` (ES-DE v3.5.0, commit `50e4b60`, read through a
planned research pass). Phase 3 of `plans/2026-10-13-app-configuration.md` makes ES-DE the first of three
scanners that test the places model, with the schema's `format` unstable until the three reproduce. This
view lists what the source shows, what it can't, the schema changes ES-DE needs, and the decisions that are
yours. The implementation plan follows your answers.

## The design, for review

This part is the view of `plans/2026-10-14-esde-scanner.md` written for you; the plan itself is written for the
agents that run it. The sections after it are the research summary the plan grew from.

### Pieces

```
                               reap.appdata  (layer 1)                 reap.scan  (layer 3, maintainers only)
                               ─────────────────────────              ────────────────────────────────────────
  src/reap/data/apps/          the closed schema, format 2:            gitcache   bare blob-less clones, keyed on
    esde.scan.json  ◀── dump ──  dataclasses that refuse any value                 the commit ls-remote listed
    esde.yaml       ◀── save ──  outside the vocabularies; dump/load   release    highest vN.N.N tag
    retroarch.scan.json          byte for byte; one place, one system, apps/      one scanner per app, a pure
                                 one key per line                         retroarch  function: named files -> Scan
                                                                          esde       (new)
          ▲                                                            compare    New / Gone / Changed / Broken,
          │ written only by `reap-scan apps accept`                               now for systems too
          │                                                            cli        reap-scan apps scan | accept
          └──────────────────────────────────────────────────────────────┘
```

What each owns, in this plan:

| piece | owns | changed by |
|---|---|---|
| `reap.appdata` | the schema (`format` 2): the vocabularies, the dataclasses, the JSON text, loading | Task 1 |
| `reap.scan.compare` | the report: what is New, Gone, Changed or Broken between two scans, systems included | Task 1 |
| `reap.scan.apps.esde` | ES-DE's facts, read from eleven named files of its source at a tag | Task 2 |
| `src/reap/data/apps/esde.scan.json`, `esde.yaml` | ES-DE's stored scan and mapping, generated | Task 3 |
| `src/reap/data/apps/retroarch.scan.json` | re-written at `format` 2 (two lines differ) | Task 1 |
| `docs/topics/scanning.md`, `writing.md`, `devices.md`, `architecture.md` | the schema, the places rules, the device-check results, the module row | Tasks 1–3 |

### A run, step by step

```
reap-scan apps scan esde                       reap-scan apps accept esde
──────────────────────────                     ──────────────────────────
1 newest(cache)      highest vN.N.N tag on      1-3 as scan
                     GitLab, via ls-remote      4 compare: Broken? -> refuse, write nothing
2 fetch              the tag's commit, shallow  5 save_reviewed  esde.yaml gets one line:
                     and blob-less; only the      reviewed: {release, commit, version}
                     11 files the scanner        (this call can refuse; it runs first)
                     reads are downloaded      6 save_stored    esde.scan.json, byte-identical
3 scan(read)         Settings.cpp ─► 203 keys     on every run
                     ANDROID.md + main.cpp ─►
                       data, roms places       reap-scan apps scan esde --reviewed
                     SystemData/Gamelist ─►    ──────────────────────────────────
                       gamelist.xml place,     scans the reviewed commit and diffs the text
                       its one key              against esde.scan.json; any difference exits 1
                     es_systems.xml +           ("the scanner or the stored scan has changed")
                       es_find_rules.xml ─►
                       195 systems
4 compare            against the stored scan,
                     or counts only
```

Where a fact comes from, and what happens when the source changes:

| fact | read from | if the next release reshapes it |
|---|---|---|
| a key, its type, default, `saved` | `Settings.cpp`: `setDefaults()` under the `#if`s Android takes; `settingsSkipSaving` | a definition the parser can't read, or a `#if` naming a macro the scanner doesn't know, is a **scanner problem** (exit 1, no comparison) |
| `es_settings.xml`'s path and XML form | `Settings.cpp`: `saveFile()` tokens | a changed writer is a scanner problem |
| `data` and `roms` places | `ANDROID.md`'s sentences (the default folders, the picker), `main.cpp`'s calls into the closed configurator, the files ES-DE writes into both folders | a reworded sentence or a renamed call is a scanner problem; a maintainer re-reads and fixes the scanner |
| `gamelist.xml` place and key | `SystemData.cpp`, `GamelistFileParser.cpp` tokens | scanner problem |
| `downloaded_media`, `custom_systems` | `FileData.cpp`, `SystemData.cpp` tokens | scanner problem |
| `systems` | `es_systems.xml` (195 systems), `es_find_rules.xml` (packages) | a system or label that moved is **Changed**; an emulator with no rule is a scanner problem |
| `build`, `version`, `input` | `CMakeLists.txt`, `ApplicationVersion.h`, `InputManager.cpp` | scanner problem |

### File formats, from real output

The pre-flight (`tasks/2026-10-14-esde-preflight.md`) applied Tasks 1–2's code in a scratch copy and ran the
scanner on the v3.5.0 clone offline. The text below is what it wrote, abridged; the one correction since is that
`ps2`'s last command now carries its emulator (`PLAY!`), after the regex fix the pre-flight found.

**`src/reap/data/apps/esde.scan.json`** (`format` 2; one place, one system, one key per line; written only by
`accept`; loading refuses any other byte form):

```json
{
  "format": 2,
  "app": "esde",
  "build": {"package": "org.es_de.frontend", "flavor": null, "target_sdk": null},
  "source": {"repository": "https://gitlab.com/es-de/emulationstation-de.git", "release": "v3.5.0", "commit": "50e4b600ae533d772bae3ff880d11a09b05dbe84"},
  "version": "3.5.0",
  "places": {
    "custom_systems": {"kind": "folder", "at": [{"base": "data", "path": "custom_systems", "when": "always"}], "moved_by": []},
    "data": {"kind": "folder", "purpose": "data", "at": [{"base": "shared", "path": "ES-DE", "when": "always"}], "moved_by": [{"by": "picker", "kept": "grant"}], "marker": "settings/es_settings.xml"},
    "downloaded_media": {"kind": "folder", "at": [{"base": "data", "path": "downloaded_media", "when": "always"}], "moved_by": [{"by": "key", "file": "es_settings.xml", "key": ["MediaDirectory"]}]},
    "es_settings.xml": {"kind": "file", "format": "es_settings_xml", "keys_from": "own", "at": [{"base": "data", "path": "settings/es_settings.xml", "when": "always"}], "moved_by": []},
    "gamelist.xml": {"kind": "file", "format": "es_gamelist_xml", "keys_from": "own", "scope": "system", "layering": "first", "at": [{"base": "data", "path": "gamelists/{system}/gamelist.xml", "when": "always"}], "moved_by": []},
    "roms": {"kind": "folder", "purpose": "roms", "at": [{"base": "shared", "path": "ROMs", "when": "always"}], "moved_by": [{"by": "picker", "kept": "grant"}], "marker": ".nomedia"}
  },
  "input": {"autodetect": "by_guid", "modifier": null},
  "systems": {
    "ags": {"folder": "ags", "commands": []},
    "n64": {"folder": "n64", "commands": [{"label": "Mupen64Plus-Next", "emulator": "RETROARCH", "packages": ["com.retroarch.aarch64", "com.retroarch.ra32", "com.retroarch"], "core": "mupen64plus_next_gles3"}, {"label": "M64Plus FZ (Standalone)", "emulator": "M64PLUS-FZ", "packages": ["org.mupen64plusae.v3.fzurita.amazon", "org.mupen64plusae.v3.fzurita.pro", "org.mupen64plusae.v3.fzurita"]}, {"label": "Mupen64Plus AE (Standalone)", "emulator": "MUPEN64PLUS-AE", "packages": ["org.mupen64plusae.v3.alpha"]}, {"label": "ParaLLEl N64", "emulator": "RETROARCH", "packages": ["com.retroarch.aarch64", "com.retroarch.ra32", "com.retroarch"], "core": "parallel_n64"}, {"label": "Native port"}]},
    "ps2": {"folder": "ps2", "commands": [{"label": "PCEE2", "emulator": "RETROARCH", "packages": ["com.retroarch.aarch64", "com.retroarch.ra32", "com.retroarch"], "core": "pcee2"}, {"label": "LRPS2", "emulator": "RETROARCH", "packages": ["com.retroarch.aarch64", "com.retroarch.ra32", "com.retroarch"], "core": "pcsx2"}, {"label": "NetherSX2 (Standalone)", "emulator": "NETHERSX2", "packages": ["xyz.aethersx2.android"]}, {"label": "NetherSX2-Turnip (Standalone)", "emulator": "NETHERSX2-TURNIP", "packages": ["xyz.aethersx2.tturnip"]}, {"label": "NetherSX2-Turnip Classic (Standalone)", "emulator": "NETHERSX2-TURNIP-CLASSIC", "packages": ["xyz.aethersx2.cturnip"]}, {"label": "AetherSX2 (Standalone)", "emulator": "NETHERSX2", "packages": ["xyz.aethersx2.android"]}, {"label": "ARMSX2 (Standalone)", "emulator": "ARMSX2", "packages": ["come.nanodata.armsx2", "com.armsx2", "com.armsx2.nightly", "come.nanodata.armsx2.debug"]}, {"label": "EmuCoreX (Standalone)", "emulator": "EMUCOREX", "packages": ["com.sbro.emucorex"]}, {"label": "Play! (Standalone)", "emulator": "PLAY!", "packages": ["com.virtualapplications.play"]}]},
    … 192 more systems …
  },
  "keys": [
    {"file": "es_settings.xml", "key": ["Scraper"], "type": "string", "default": "screenscraper"},
    {"file": "es_settings.xml", "key": ["ScraperPasswordScreenScraper"], "type": "string", "default": "", "secret": true},
    {"file": "es_settings.xml", "key": ["ScraperRetryOnErrorCount"], "type": "int", "default": "3"},
    {"file": "es_settings.xml", "key": ["ScraperUseAccountScreenScraper"], "type": "bool", "default": "true"},
    {"file": "es_settings.xml", "key": ["ScreenWidth"], "type": "int", "default": "0", "saved": false},
    … 198 more es_settings.xml keys …
    {"file": "gamelist.xml", "key": ["alternativeEmulator", "label"], "type": "enum", "values_from": "systems"}
  ]
}
```

| field | type | meaning |
|---|---|---|
| `format` | `2` | the schema version; another number is refused |
| `app` | text | reap's key for the app |
| `build` | `package`, `flavor`, `target_sdk` | the build the facts describe; null where the source has no build file (ES-DE's is closed) |
| `source` | `repository`, `release`, `commit` | where the facts were read |
| `version` | text | the version name the source declares |
| `places` | object, sorted by name | each a `kind` (`folder`/`file`), optional `purpose`, for a file its `format` and `keys_from`, for a per-something file its `scope` and `layering`, then `at` (alternatives: `base`, `path`, `when`, optional `if`, `volume`, `sdk`), `moved_by` (movers: `by`, with `file`+`key`, `name` or `kept`), optional `marker` |
| `input` | `autodetect` (`by_name`/`by_keycode`/`by_guid`/`none`), `modifier` | or null |
| `systems` | object, sorted by name, or null | each a `folder` and `commands`: `label`, optional `emulator`, `packages` (omitted when empty), `core` |
| `keys` | array, sorted by file then key path | each `file`, `key` (a path), `type`, then optional `default`, `values` or `values_from`, `label`, `secret` (only `true`), `saved` (only `false`), `list` |

Counts in the real file: 204 keys (119 bool, 29 int, 55 string, 1 enum), 6 places, 195 systems (12 with no
command), 3 secrets, 26 `saved: false`.

**`src/reap/data/apps/esde.yaml`**, as `accept` writes it (the mapping; people edit everything but the
`reviewed` line, and `accept` rewrites only that line):

```yaml
# esde's mapping (docs/topics/scanning.md#the-two-files-for-each-app).
reviewed: {"release": "v3.5.0", "commit": "50e4b600ae533d772bae3ff880d11a09b05dbe84", "version": "3.5.0"}
settings: {}
```

No system table: that comes through the copy-library dependency in a later plan.

**`src/reap/data/apps/retroarch.scan.json`** changes by two lines: `"format": 2` and a new `"systems": null,`
line after `"input"`.

### Decisions, with why

| decision | why | alternative not taken |
|---|---|---|
| `format` 2 now, RetroArch re-accepted in the same commit | phase 3 declared the schema unstable until the first three scanners reproduce; a bump that leaves a stored app at the old format would make `reap-scan` refuse it | staying at 1 and bolting the new fields on as optional: a reader would then accept two shapes of one format |
| two named XML formats, `es_settings_xml` and `es_gamelist_xml` | ES-DE's files aren't nested XML (type-as-tag with `name`/`value` attributes and no root; an element beside the root); a named format is what architecture.md says a quirk gets, and writing.md's format handler is where the encoding lives | one `xml` format with per-place encoding parameters: heavier, and no second app needs it |
| a `system` scope with `{system}` | one `gamelist.xml` per system; `content_folder` is the folder a game sits in, which differs for a game in a subfolder | reusing `content_folder` and documenting the exception |
| a `systems` field (folder, commands with label, emulator, packages, core) | the per-system emulator route needs each system's labels and what each launches; a label renamed upstream then shows as Changed instead of ES-DE's `<INVALID>` dialog on the device | keeping the table in the mapping by hand: not release-checked |
| `values_from: systems` on the emulator key | its allowed values differ per system, so one `values` list can't hold them | 195 keys, one per system: no file holds them |
| `saved: false` on 26 keys | ES-DE reads them from the file but never writes them back, so a raw write lasts until it next saves; writing.md's warning needs the flag | dropping them: then `apps.esde.raw` couldn't name them at all |
| `kept: grant` on the picker mover | the device check showed the two picks in the system's URI-grant table, which adb reads; that is "where it is now" evidence for every picker-moved place of every app | treating the picks as private and relying on markers alone |
| `at_volume_root` removed | the picker takes any folder, so ES-DE isn't `<volume>/ES-DE`, and no other app needs the flag | keeping it unused |
| `by_guid` for `input.autodetect` | ES-DE matches pads by SDL GUID; the vocabulary had no value for it | forcing `by_name` |
| the picks' facts from `ANDROID.md`, checked word for word | the configurator is closed code; the doc is in the same repository at the same tag, so it is release-checked the way code is | facts asserted in the mapping (not release-checked), or a device probe |
| `build` with `flavor` and `target_sdk` null | ES-DE's Android build files are closed; the APK carries them at run time | reading them from the installed APK into the scan: a scan is of a source |
| the mapping holds no system table | you decided reap will depend on copy-library for systems and layouts, so the table has one home | copying `esde.json`'s 49 rows into `esde.yaml` |
| three secrets: the scraper's user name and password, `UIMode_passkey` | the passkey unlocks kiosk mode; a user name is treated as RetroArch's was | passkey as plain text |
| folder-valued strings stay `string` | the scanner records the declared type; corrections are a design question for impl-07, as ruled for RetroArch's `SETTING_PATH` keys | a name rule typing `*Directory` as `path` |

### Enforced by code, or convention

| | how |
|---|---|
| **Enforced** | every vocabulary value: a dataclass refuses anything else when built, so a scanner can't invent one; the file's byte form: loading refuses a stored scan not in the form `accept` writes; a format-1 file: refused with "accept the app again"; cross-references: a key's file must be a file place, a `values_from: systems` key needs `systems`, a `system` place's path must hold `{system}`, two commands of a system can't share a label; `accept` writes nothing while anything is Broken or a scanner problem is open; the layer rule (`tests/test_architecture.py`); dropped terms in docs (`tests/test_docs_terms.py`) |
| **Enforced, per release** | every token the scanner relies on: its absence is a scanner problem, never a silent change (26 tests on a made-up tree pin the main ones) |
| **Convention** | which files a scanner reads and which tokens it checks (a judgment per app); that a doc sentence is a fair stand-in for closed code; the three secrets; that the picks are "readable" (the grant table) rather than "writable" (nothing grants a URI over adb); that `first_run` stays for picks made on an app's own screens |

## The research summary the plan grew from (2026-10-14, before the plan)

### What the source shows

| fact | where | reap's shape |
|---|---|---|
| release | highest `vN.N.N` tag on GitLab; 27 of 28 tags fit, `v1.0.0-alpha` doesn't; tags are annotated | `highest_tag`, peeled |
| version | `PROGRAM_VERSION_STRING` in `es-core/src/ApplicationVersion.h`, equal to the tag | `version` |
| package | `ANDROID_APPLICATION_ID="org.es_de.frontend"` in `CMakeLists.txt:285`; the Galaxy Store build is `org.es_de.frontend.galaxy` (docs only) | `build.package`; `flavor` and `target_sdk` null: the Android build files are closed |
| keys | `es-core/src/Settings.cpp`, `setDefaults()`: 203 keys in an Android build (119 bool, 29 int, 55 string), Android-only ones under `#if defined(__ANDROID__)`; 26 are read but never saved (`settingsSkipSaving`) | `keys`, types `bool`/`int`/`string`, defaults as text |
| settings file | `<data>/settings/es_settings.xml`; no root element; one element per key, the type as the tag, `name` and `value` attributes | a file place; **needs a format** (below) |
| secrets | the two ScreenScraper credential keys; `UIMode_passkey` is a candidate | `secret: true` |
| data folder | `<volume>/ES-DE` by default, picked in a closed first-run configurator; ES-DE always creates `settings/es_settings.xml` in it | `data`: base `shared`, path `ES-DE`, moved by `picker` kept in the grant table, marker `settings/es_settings.xml` (encoding from the device check) |
| ROM folder | **no key on Android** (`ROMDirectory` is compiled out); picked in the same configurator, default `<volume>/ROMs`, can sit on another volume than `data`; ES-DE creates `.nomedia` in it on every start | `roms`: base `shared`, path `ROMs`, moved by `first_run`, marker `.nomedia`. The earlier project's `ROMDirectory` mapping was wrong for Android |
| media folder | `<data>/downloaded_media`, moved by the key `MediaDirectory` | a folder place moved by a key |
| per-system emulator | `<data>/gamelists/<system>/gamelist.xml`, `<alternativeEmulator><label>…</label></alternativeEmulator>` as a sibling *before* `<gameList>`; the label must be one of that system's `<command label>`s in the bundled `es_systems.xml`; the default command removes the element | one file per system; **needs a scope and a values source** (below) |
| systems | `resources/systems/android/es_systems.xml`: 195 systems, each with `name`, `path` under `%ROMPATH%`, commands with labels; `es_find_rules.xml` maps each `%EMULATOR_X%` to Android packages; `es_systems_saf.xml` is loaded instead when `RetroArchSAFMode` is on | **needs a field** (below) |
| input | pads matched by SDL GUID with SDL's mapping database; `es_input.xml` and `controllers/es_controller_mappings.cfg` | `input.autodetect` **needs a value** |
| RetroArch launches | ES-DE always passes `CONFIGFILE` = `Android/data/<pkg>/files/retroarch.cfg`, never `SDCARD`/`EXTERNAL` | settles `devices.md` open check 10 from source |

### What the device showed (Thor and Nova, 2026-10-14)

ES-DE's first-run wizard: all-files access, then Android's folder picker for the data folder and for the ROM
folder, each any folder you browse to, each with a persistable grant; then an optional "create system
directories" step. Afterwards `dumpsys activity permissions` lists both picks per app UID
(`tree/6AA3-1574:ES-DE`, `tree/6AA3-1574:ROMs` on the Nova; `primary:ES-DE` and `75D7-DC5F:ROMs` on the Thor), and
the same table lists Azahar's, Cemu's and DuckStation's picked folders. No adb command grants a URI
permission without root. ES-DE created nothing under `Android/data` and accepted an existing data folder whose
`settings/es_settings.xml` was already there.

What this changes:

- **`at_volume_root` goes.** The picker takes any folder, so ES-DE's data folder isn't `<volume>/ES-DE`, and
  no other app needs the flag. scanning.md:180-181 is corrected; the field leaves the schema in the `format`
  bump.
- **ES-DE's data and ROM places are moved by `picker`,** offered at first run and again whenever a picked folder
  is missing, with the pick kept in the app's private preference *and* in the system's grant table.
- **A new `kept` value, `grant`:** the picked URI is readable in `dumpsys activity permissions`. That is
  "where it is now" evidence for every picker-moved place of every app (writing.md's places rules), and
  `reap.access` reads one more `dumpsys` section. `first_run` stays for picks that aren't Android's picker
  (ARMSX1–3's onboarding).
- **Devices.md:** open check "whether dumpsys shows picker grants" is settled (yes); check 10 (ES-DE and
  SDCARD/EXTERNAL) is settled from source (ES-DE always passes CONFIGFILE); a new check records this wizard
  walk on the Nova and the Thor's grants.

### What the source can't show

The Android layer (first-run configurator, where the two picks are kept, the external data directory) is
closed. `main.cpp` shows the calls into it, so the scanner can check they still exist, but not what they do.
The facts about the picks come from `ANDROID.md`, `FAQ-ANDROID.md` and `CHANGELOG.md` in the same repository.

**Decision A: where do facts the code can't show come from?**

| option | release-checked | where recorded |
|---|---|---|
| **A1 (recommended): the scanner reads the repository's docs as named files,** with exact-phrase tokens ("placed in the _ES-DE_ directory in the root", "ROMs", "SAF directory picker"). A reworded doc is a scanner problem, so a maintainer re-reads it | yes, as prose | the stored scan, like every other fact |
| A2: the mapping carries maintainer-asserted place facts (`places:` in `<app>.yaml`, merged over the scan's), each with the version it was checked on | no | the mapping; needs mapping-schema work that impl-07 owns |
| A3: a device probe supplies them, as for closed-source apps | no, until re-probed | the stored scan's `source` names the device |

A1 keeps "the stored scan is generated" true and tests the places model the way phase 3 intends. A2 is the
fallback for facts no file holds. The picker's behaviour was such a fact until the device check above settled it.
**Recommended:** A1 for the two picks (the docs name the picker, the defaults and the re-offer), with the
encoding (`by: picker`, `kept: grant`) fixed by the device check above and recorded in devices.md.

### Schema changes (a `format` bump to 2; RetroArch re-accepted in the same change)

| gap | proposal |
|---|---|
| 1. ES-DE's XML forms | two named formats, `es_settings_xml` (type-tag, `name`/`value` attributes, no root) and `es_gamelist_xml` (an element beside the root). `architecture.md` already says a quirk gets a named handler; writing.md's format handlers follow. **Alternative:** one `xml` format with per-place encoding parameters; heavier, and no second app needs it yet |
| 2. one file per system | a scope `system`, placeholder `{system}`: the ES-DE system name, which is also the folder under `folders.roms` (settings.md lays `folders.roms` out as ES-DE's system folders). `content_folder` doesn't fit: a game in a subfolder has a different folder name |
| 3 and 4. per-system allowed values, launch options | a top-level stored-scan field `systems` (null for apps without one): per system `{name, folder, commands: [{label, emulator, packages, core}]}`, read from `es_systems.xml` and `es_find_rules.xml`. The `alternativeEmulator` key's values are "that system's labels", written as `values_from: systems`. compare reports a label renamed or a system gone, which otherwise surfaces only as ES-DE's `<INVALID>` dialog on the device |
| 5. keys read but never saved | a key flag `saved: false` (26 keys). writing.md: a raw write to such a key lasts until ES-DE next saves, so `plan` warns |
| 7. USB storage | not added: `device.storage` is a path, and no target model's flow uses `/mnt/media_rw`. Noted in scanning.md's `volume` line |
| 8. pad matching | `by_guid` joins `AUTODETECT` |
| 9. the pick's evidence | `kept: grant` joins `KEPT`; `at_volume_root` leaves the schema |
| `first_run` / `picker` wording | scanning.md: a picker mover may be offered at first run and again whenever the picked folder is missing (ANDROID.md:27) |
| 6. custom systems | not modelled; open until the gate, as the app-configuration plan says. If reap later writes `custom_systems/es_systems.xml`, an element picked by a child's value needs a key-path form |

### ES-DE's places, as the scanner would record them

| place | kind | at | moved_by | marker | notes |
|---|---|---|---|---|---|
| `data` | folder, purpose `data` | `shared`/`ES-DE` | `picker`, `kept: grant` | `settings/es_settings.xml` | the default from the docs (A1); the encoding from the device check |
| `roms` | folder, purpose `roms` | `shared`/`ROMs` | `picker`, `kept: grant` | `.nomedia` | may be on another volume than `data` |
| `es_settings.xml` | file, `es_settings_xml`, `own` | `data`/`settings/es_settings.xml` | none | itself | 203 keys |
| `gamelist.xml` | file, `es_gamelist_xml`, `own`, scope `system`, layering `first` | `data`/`gamelists/{system}/gamelist.xml` | none | | one key, `alternativeEmulator/label`, `values_from: systems` |
| `downloaded_media` | folder | `data`/`downloaded_media` | key `MediaDirectory` | | |
| `custom_systems` | folder | `data`/`custom_systems` | none | | recorded, not written |
| `themes` | folder | `app_external`/`themes` (inferred) | none | | device check 10 confirms |

### Decisions put to the user, and the answers

The user, 2026-10-14: "do the updates" (the recommendations stand), the system names follow copy-library's
`layouts/esde.json`, and reap will depend on copy-library for systems and layouts; both devices run the Patreon
build `org.es_de.frontend`. The questions as they were asked:

1. **A1, A2 or A3** for the facts the closed code hides (above). Recommended A1, with the device check fixing the
   encoding (`picker`, `kept: grant`) and `at_volume_root` removed.
2. **The schema changes** as proposed, with `format` 2 and RetroArch re-accepted in the same commit. Each
   row above can be taken or left.
3. **ES-DE's app key and build:** `esde` (the earlier project's name); package `org.es_de.frontend`. Which
   build do you have, Patreon or Galaxy Store? ES-DE is an extra APK with no catalog entry; matching the
   installed APK to `esde` by package is impl-07/08's concern, recorded there.
4. **reap system → ES-DE system name** (and so the folder under `folders.roms`), where ES-DE has several:
   `sega_genesis` → `genesis` or `megadrive`; `nintendo_snes` → `snes`, `sfc` or `snesna`; the arcade split
   (`arcade`, `mame`, `fbneo`, …); `sega_naomi` → `naomi`, `naomi2` or `naomigd`. The research has the full
   list. I can propose the table in the plan if you'd rather review it there.
5. **`nintendo_64`:** ES-DE has no label for `mupen64plus_next`, only `mupen64plus_next_gles3`. Change reap's
   default core, or map to that label? Recommended: the label (reap's core stays; the label names the GLES3
   build RetroArch's Android buildbot ships anyway: to confirm against the cores index).
6. **PS2:** `nethersx2` matches "NetherSX2 (Standalone)" and "AetherSX2 (Standalone)", same emulator.
   Recommended: NetherSX2's label.
7. **`UIMode_passkey` secret?** Recommended yes.
8. **Folder-valued strings typed `path` by name** (`MediaDirectory`, two more)? Recommended no, as ruled for
   RetroArch: the scanner records the declared type; corrections are a design question for impl-07.
9. **The 26 never-saved keys:** keep them with `saved: false` (recommended), or drop them.
10. **`accept --reviewed`** (parked by impl-05's final review): the `format` bump re-accepts RetroArch at
    its newest release, which is still v1.22.2, so it isn't needed for this step. Build it later.

### Device checks this adds (`devices.md`)

- done 2026-10-14: the wizard walk on the Nova and the grant table on both devices (above); check 10 settled from
  source. Still open: where the themes folder lands (Thor: `Android/data/org.es_de.frontend/files/themes`, seen).
- RetroArch and ES-DE: `RetroArchSAFMode` and `es_systems_saf.xml` relate to open check 11 (`HAVE_SAF`).

### What the plan was to hold (superseded by the plan itself)

One task each: the schema changes with the `format` bump and RetroArch's re-accept; ES-DE's scanner on a
made-up tree (Settings.cpp forms, the docs' phrases, `es_systems.xml` and `es_find_rules.xml`, `main.cpp`'s
calls into the closed layer as release checks); the real scan, the comparison with the earlier project's
211 keys (differences: 8 keys removed or renamed between v3.4.1 and v3.5.0, the Android `#if` set, the
never-saved keys), accept, and the mapping with the per-system emulator route; docs (`scanning.md` for every
new shape, `settings.md` and `writing.md` for the ROM folder as a first-run pick rather than a key,
`devices.md` checks). Run as impl-05 was.

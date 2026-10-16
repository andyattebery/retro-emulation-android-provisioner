# melonDS's scanner: design view before the plan

Written 2026-10-15, from `tasks/2026-10-15-melonds-research.md` (melonDS-android `2.0.1`, commit `5ec3648d`, read
through a planned research pass). Phase 3 of `plans/2026-10-13-app-configuration.md` makes melonDS the third of three
scanners that test the places model; PPSSPP is merged (`dd6840b`, `format` 4). The schema stays unstable until
melonDS reproduces; after it, a `format` bump is your decision. This view lists what the source shows, what it
can't, the schema changes melonDS needs, and the decisions that are yours. The implementation plan follows your
answers. Two findings reach beyond melonDS and come first.

## Beyond this plan, found on the way

1. **WatermelonDS is not a build of melonDS.** `me.magnum.melondualds` is a separate GitHub fork
   (`SapphireRhodonite/WatermelonDS`, its own `0.x` versions, resolving to `0.8.0.rc2`, its own native library),
   with about 71 keys melonDS lacks. One melonDS scan can't cover it. scanning.md:439 says the opposite, from the
   earlier project. And melonDS `2.0.0` itself added dual-screen support (a layouts feature, not a preference), so
   whether the Thor still needs WatermelonDS is an open question (devices.md check 8).
2. **The pack's `v8.0.0`, released today, ships one file.** The dual-screen file is gone ("Azahar and MelonDS absorbed
   their dual-screen forks", though WatermelonDS is still an entry). reap expects an asset per variant and errors
   when a device's variant asset is missing (pack.md:16–19); the Thor's built-in profile picks `dual-screen`
   (pack.md:30). So the Thor errors on `pack.version: latest` now. Inferred from pack.md, not run. This is a
   revision-1 fix outside this plan: the resolver should take the one file when a release has one, and the variant
   notion may go.

## Pieces

```
reap.appdata (layer 1), format 5                 reap.scan (layer 3, maintainers only)
───────────────────────────────                  ─────────────────────────────────────
src/reap/data/apps/                              apps/      retroarch, esde, ppsspp, melonds (new): named files -> Scan
  melonds.scan.json  ◀── dump ── the closed      compare    the new fields join Changed
  melonds.yaml       ◀── save ── schema, widened  cli        reap-scan apps scan | accept (unchanged)
  retroarch, esde, ppsspp .scan.json
    re-written at format 5 (re-accepted)
```

| piece | owns | changed by |
|---|---|---|
| `reap.appdata` | `format` 5: a widened `picker_uri`, an `at` condition for "the game is under the ROM place", a mover precondition (rows 1, 4, 6 below) | Task 1 |
| `reap.scan.compare` | the new fields in the Changed lists | Task 1 |
| `reap.scan.apps.melonds` | melonDS's facts from about 20 named files (Kotlin, preference XML, resource XML, Gradle) | Task 2 |
| `melonds.scan.json`, `melonds.yaml` | the stored scan and mapping, generated | Task 3 |
| the three stored scans | re-accepted at `format` 5 | Task 1 |
| `scanning.md`, `writing.md`, `devices.md`, `architecture.md` | the schema; the private-condition rule; the hotkey and backup corrections; the module row | Tasks 1–3 |

The scanner reads a new kind of source: Kotlin and Android XML, not C++. The C++ helpers don't apply; the XML is
parsed with `xml.etree` (as ES-DE's scanner does), the Kotlin by line tokens and small regexes, every token
required.

## A run, step by step

```
reap-scan apps scan melonds
1 newest(cache)   highest (\d+)\.(\d+)\.(\d+) tag on GitHub            -> 2.0.1 (5ec3648d)   (decision 9)
2 fetch           shallow, blob-less; only the named files are downloaded
3 scan(read)      res/xml/pref_*.xml (main, with gitHub's)    -> 50 screen keys: key, type from the tag, default,
                                                                 enum values (arrays.xml) and labels (strings.xml)
                  impl/SharedPreferencesSettingsRepository.kt -> the code-only keys, code defaults, which file
                  gitHubProd/.../GitHubProdModule.kt          -> the second preferences file's name
                  common/contracts/DirectoryPickerContract.kt, common/UriPermissionManager.kt
                                                              -> the picker and the persisted grant
                  impl/emulator/SramProvider.kt, impl/FileSystemSaveStatesRepository.kt
                                                              -> saves beside the ROM, the unscanned-ROM fallback,
                                                                 the states rule and its preference
                  domain/services/ConfigurationDirectoryVerifier.kt, lib firmware paths
                                                              -> the two BIOS folders and nand.bin
                  impl/input/DefaultControllerConfigurationFactory.kt, ui/emulator/input/InputProcessor.kt
                                                              -> by_keycode, no modifier
                  buildSrc/.../AppConfig.kt, app/build.gradle.kts, .github/workflows/release.yaml
                                                              -> version 2.0.1; build me.magnum.melonds, gitHubProd, 36
4 compare         against the stored scan, or counts only
```

| fact | read from | if the next release reshapes it |
|---|---|---|
| a screen key, its type, default, values, label | a preference element in `res/xml/pref_*.xml`; `arrays.xml`; `strings.xml` | an element type the scanner doesn't know, an unresolved `@string`/`@array`: **scanner problem** |
| a code-only key | `get*/put*("key", …)` calls in the settings repository | a call whose key is a variable: counted and reported, never guessed |
| a key renamed | | Gone + New |
| the picker and the grant | `ACTION_OPEN_DOCUMENT_TREE`, `takePersistableUriPermission` | scanner problem |
| saves beside the ROM; the fallback; the states rule | the tokens in `SramProvider.kt` and the states repository | scanner problem |
| the two BIOS folders and `nand.bin` | the verifier's file lists | scanner problem |

## File formats, proposed (the real output comes from the pre-flight, as before)

**`src/reap/data/apps/melonds.scan.json`**, abridged; `format` 5 shapes marked ⟵:

```json
{
  "format": 5,
  "app": "melonds",
  "build": {"package": "me.magnum.melonds", "flavor": "gitHubProd", "target_sdk": 36},
  "source": {"repository": "https://github.com/rafaelvcaetano/melonDS-android.git", "release": "2.0.1", "commit": "5ec3648d68382dea9c17d6fbf02544e5c2c0afed"},
  "version": "2.0.1",
  "places": {
    "bios_ds":  {"kind": "folder", "purpose": "bios", "at": [{"base": "none", "when": "always"}], "moved_by": [{"by": "picker", "kept": "grant"}]},
    "bios_dsi": {"kind": "folder", "purpose": "bios", "at": [{"base": "none", "when": "always"}], "moved_by": [{"by": "picker", "kept": "grant"}], "marker": "nand.bin"},
    "me.magnum.melonds_preferences.xml": {"kind": "file", "format": "preferences", "keys_from": "own", "at": [{"base": "private", "path": "shared_prefs/me.magnum.melonds_preferences.xml", "when": "always"}], "moved_by": []},
    "preferences-github.xml": {"kind": "file", "format": "preferences", "keys_from": "own", "at": [{"base": "private", "path": "shared_prefs/preferences-github.xml", "when": "always"}], "moved_by": []},
    "roms":  {"kind": "folder", "purpose": "roms", "at": [{"base": "none", "when": "always"}], "moved_by": [{"by": "picker", "kept": "grant"}]},
    "saves": {"kind": "folder", "purpose": "saves",
              "at": [{"base": "beside_rom", "when": "in_roms"},                                   ⟵ row 4
                     {"base": "app_external", "path": "saves", "when": "always"}],
              "moved_by": [{"by": "picker", "kept": "grant",
                            "needs": [{"file": "me.magnum.melonds_preferences.xml", "key": ["use_rom_dir"], "is": "false"}]}]},   ⟵ row 6
    "states": {"kind": "folder", "purpose": "states", "at": [{"base": "saves", "when": "always"}], "moved_by": [{"by": "preference", "name": "save_state_location"}]}
  },
  "input": {"autodetect": "by_keycode", "modifier": null},
  "systems": null,
  "keys": [
    {"file": "me.magnum.melonds_preferences.xml", "key": ["bios_dir"], "type": "picker_uri", "label": "DS BIOS directory"},      ⟵ row 1
    {"file": "me.magnum.melonds_preferences.xml", "key": ["ra_token"], "type": "string", "secret": true},
    {"file": "me.magnum.melonds_preferences.xml", "key": ["use_rom_dir"], "type": "bool", "default": "true", "label": "Save next to ROM file"},
    {"file": "me.magnum.melonds_preferences.xml", "key": ["video_renderer"], "type": "enum", "default": "software", "values": [{"value": "software", "label": "Software"}, {"value": "opengl", "label": "OpenGL"}], "label": "Renderer"},
    {"file": "preferences-github.xml", "key": ["github_updates_last_check"], "type": "int", "default": "-1"}
  ]
}
```

Every key of melonDS's is in a private file. Nothing here is a file adb can write, so melonDS's settings routes are
by hand (the gate in phase 3 step 4 decides what that means); the places are what `plan` tells you about where
saves and BIOS go. There is no `data` place: melonDS has no data folder, so it takes no `data_folder`.

**`src/reap/data/apps/melonds.yaml`:** the `reviewed` line and `settings: {}`, as the others.

## Schema changes (a `format` bump to 5; RetroArch, ES-DE and PPSSPP re-accepted in the same change)

| # | what melonDS has | why `format` 4 can't say it | proposal |
|---|---|---|---|
| 1 | 5 keys stored as a one-element **string set** holding a picker URI: 4 folders (`rom_search_dirs`, `sram_dir`, `bios_dir`, `dsi_bios_dir`) and 1 file (`dsi_camera_static_image`) | `picker_uri` is "a folder you pick"; nothing is a set or a file | **Recommended:** widen `picker_uri` to "a folder or file you pick, kept as the picker's URI"; the `preferences` encoder owns the `<set>` wrapper. Alternative: a type `string_set`, which says the container, not the meaning |
| 2 | 3 keys are Java `long`s; list values are stored as `<string>` even when numeric | no `long`; `enum` doesn't say string vs int | **Recommended:** doc only: the 3 longs are `int` (a whole number), and the `preferences` encoder writes each key in the element Android uses (`<long>`, `<int>`, `<string>`) |
| 3 | the 21 binds live in a private JSON **list of objects keyed by a member** (`inputMapper[*].input`), two binds each | key paths are nested names; a list element picked by a member's value isn't a name | **Recommended:** leave `controller_config.json` out; the file is private, no route reaches it, and the 8 hotkey actions get their names from the mapping for by-hand instructions. Cost: an app that needs a keyed-list key path later means a bump then |
| 4 | saves go beside the ROM only for a ROM melonDS has scanned under its ROM folder; a ROM launched from a frontend saves to `Android/data/<pkg>/files/saves` | `when` is `always` / `path_access` / `key` / `fallback`; none says "the game is under the app's ROM place", and `fallback` means a working device never gets there, which is false here | **Recommended:** a `when` value `in_roms`: the game is under the app's `roms` place. It keeps the field's point of view (a condition the app evaluates on its own, like `path_access` and `key`). Then `{base: app_external, path: saves, when: always}` |
| 5 | `when: key` conditions on keys reap can't read (`use_rom_dir`; `save_state_location`'s three choices) | `when: key` exists, but writing.md's "Where a place is now" has no rule for a condition in a private file | **Recommended:** no new field; one rule in writing.md: a condition reap can't read is "can't tell", and reap falls back to the marker, else to an instruction. Here `states` keeps one `at` (its default) and the preference as its mover |
| 6 | the saves picker takes effect only once "Save next to ROM file" is off | a mover has no precondition; `moved_by` is "the first that works" | **Recommended:** an optional mover field `needs`, a list of `{file, key, is}` like `at`'s `if`, so the instruction reads "turn off Save next to ROM file, then pick". Alternative: a mapping note, but folders are meant to need no mapping line |
| 7 | the BIOS folders matter only when custom BIOS is on **or** the console is DSi (global or per ROM, the latter in a private JSON) | `if` conditions are ANDed; the per-ROM console isn't a key | **Recommended:** later, with BIOS placement; a maintainer note in the mapping now |
| 8 | each BIOS folder must hold named files of given sizes | nothing says what a `bios` place must hold | **Recommended:** later, with BIOS placement (a `holds` field then) |
| 9 | markers: `nand.bin` is unique to the DSi folder; the DS folder's three files are all in the DSi one too; the ROM and saves folders have no fixed file | `marker` is one file name | **Recommended:** no change: `bios_dsi` gets `nand.bin`, the others none, so reap can't tell the ROM, saves and DS-BIOS grants apart by marker and says so (an instruction). A size-aware marker is more model than one app justifies |
| 10 | per-game config (console, mic, layout, GBA slot) inside one private `rom_data.json` | `scope: game` assumes a file per game | **Recommended:** leave it out; private, and no reap setting reaches it |

Rows 1, 4 and 6 are the `format` 5 changes. Rows 2, 5 and 9 are doc rules. Rows 3, 7, 8 and 10 are deferred.

## Decisions for you

Each with my recommendation; the plan follows your answers.

1. **Scope and app key.** Scan melonDS only (`me.magnum.melonds`, flavor `gitHubProd`, app key `melonds`).
   WatermelonDS is a separate repository: its own scanner later, or dropped from reap's catalog if the Thor no
   longer needs it (melonDS `2.0.0` does dual screens). **Recommended:** melonDS only; decide WatermelonDS with
   the pack fix (Beyond, 2), not here.
2. **The pack's single file** (Beyond, 2): fix now, before or alongside this plan, or after? **Recommended:** a
   small separate change first; it is a live error for the Thor and touches only the resolver and pack.md.
3. **Where a pick is kept.** Every picked folder is kept twice: in a private key reap can't read, and in Android's
   grant table. **Recommended:** `kept: grant` on every picker, and the private keys listed in `keys` as usual
   (`picker_uri`), as the readable fact and the written one.
4. **No `data` place.** **Recommended:** none; melonDS takes no `data_folder`; its private files are file places
   with `base: private`.
5. **The backup is not an import route.** It is hidden by a feature switch at `2.0.1` and has no adb trigger.
   **Recommended:** no backup place; melonDS's settings go by hand; correct scanning.md:438 (the "candidate").
6. **Hotkeys.** melonDS has 8 bindable actions (Pause, Fast Forward, Toggle Microphone, Reset, Swap Screens,
   Quick Save, Quick Load, Rewind), no modifier, no chords; the earlier data and writing.md:225–227 say it has
   none. **Recommended:** `input: {autodetect: by_keycode, modifier: null}`; correct writing.md; the action names
   live in the mapping (row 3).
7. **Which keys.** 61 found: 58 in the default file, 3 in `preferences-github`. `input_show_soft` is a
   migration-only key removed on every first start; `github_check_for_updates` and its pair are dead but declared.
   **Recommended:** 60 (drop `input_show_soft`).
8. **Secrets.** `ra_token`, `ra_username`, and `firmware_settings_nickname` (the DS nickname other players see, as
   PPSSPP's `NickName`). **Recommended:** all three.
9. **Release rule.** The pack resolves the newest non-prerelease GitHub release (`2.0.1`). A git-only rule, highest
   `N.N.N` tag, agrees today but skips a `beta-` release and counts `1.0.0`, which has no release.
   **Recommended:** git-only, as RetroArch and PPSSPP; a skipped release shows up as an installed version that
   doesn't start with the reviewed one, which reap already notes.
10. **Defaults.** 43 keys declare an XML default, 8 a code literal, 10 none. Two traps: `theme` declares `light`
    but the first start writes `system` on SDK ≥ 29; `enable_jit` declares `true` but the code default is
    "64-bit available". **Recommended:** store the declared defaults (what the source gives), and the mapping
    notes the two effective ones; no effective-default reading, as ruled for PPSSPP's portrait keys.
11. **Labels.** Every screen key has a title in `strings.xml` (50 of 50); the 11 code-only keys have none.
    **Recommended:** store them; it is cheap here (unlike PPSSPP's) and instructions for by-hand settings use them.
12. **Saves and states (rows 4–6).** Take the three changes now, or store the lossy shape (saves `beside_rom`
    always) and let the mapping explain? **Recommended:** take them; they change what `plan` tells you about
    where saves are and how to move them.
13. **BIOS facts (rows 7–9).** **Recommended:** later; now only `bios_dsi`'s `nand.bin` marker.

## Device checks this adds (`devices.md`)

- `dumpsys activity permissions` lists melonDS's picks (ROM, saves, DS BIOS, DSi BIOS) under its uid, and melonDS
  never releases one, so old picks stay listed: how reap tells them apart is by marker where one exists (`nand.bin`)
  and by instruction otherwise. A confirmation when you next hold the Nova.
- Check 8 (WatermelonDS on the Thor) now has a prior question: does melonDS `2.0.x` itself drive both screens?

## Enforced by code, or convention

| | how |
|---|---|
| **Enforced** | the widened `picker_uri` doc, `when: in_roms` (allowed only on a `beside_rom` alternative of an app with a `roms` place), a mover's `needs` (only on a `picker` or `first_run` mover; each entry names a file place and a key): dataclasses refuse anything else; every preference element's type is known or the scan is a scanner problem; every `@string`/`@array` resolves; the named tokens; the layer rule; dropped terms |
| **Enforced, per release** | every token in the research's section G |
| **Convention** | which keys are stored (decision 7); the three secrets; the declared-not-effective defaults (decision 10); that `controller_config.json` and `rom_data.json` are left out |

## What the source can't show

Which folder each persisted grant is (no marker but `nand.bin`); what `dumpsys` shows for melonDS's grants; whether
`adb backup` really carries nothing (Android's rule for SDK 31+, not checked). Everything else above is in public
source at the tag.

## Decisions put to the user, and the answers

The user, 2026-10-15: on Beyond 1, "WatermelonDS should be the default but both apps should be supported. eventually
i want coverage for most of the apps in the pack even if they aren't the defaults" (done for the default in
`fb38fff`; a WatermelonDS scanner is later work); on Beyond 2, "fix this" (merged as `fb38fff`); decisions 3, 4, 5
and 7–12: "your recommendations"; decision 6: asked what `input` does, answered, stands; decision 13: asked whether
deferring the BIOS facts just defers a schema change and a revisit of every app; answered that `holds` costs nothing
extra now because no stored app has a `bios` place, and the "in use" condition is a BIOS-placement spec question;
the user: "yes". So `format` 5 is rows 1, 4, 6 and 8 (`holds`); rows 2, 5 and 9 are doc rules; rows 3, 7 and 10 are
deferred. The plan follows.

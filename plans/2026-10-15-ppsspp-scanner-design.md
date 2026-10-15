# PPSSPP's scanner: design view before the plan

Written 2026-10-15, from `tasks/2026-10-15-ppsspp-research.md` (PPSSPP v1.20.4, commit `fa50bb1`, read through a
planned research pass). Phase 3 of `plans/2026-10-13-app-configuration.md` makes PPSSPP the second of three scanners
that test the places model; ES-DE is merged (`f243cb4`, `format` 2). The schema stays unstable until PPSSPP and
melonDS reproduce. This view lists what the source shows, what it can't, the schema changes PPSSPP needs, and the
decisions that are yours. The implementation plan follows your answers.

## Pieces

```
reap.appdata (layer 1), format 3                 reap.scan (layer 3, maintainers only)
───────────────────────────────                  ─────────────────────────────────────
src/reap/data/apps/                              release    highest_tag takes an optional third number
  ppsspp.scan.json  ◀── dump ── the closed        apps/      retroarch, esde, ppsspp (new): named files -> Scan
  ppsspp.yaml       ◀── save ── schema, widened   compare    the new fields join Changed
  retroarch.scan.json, esde.scan.json             cli        reap-scan apps scan | accept (unchanged)
    re-written at format 3 (re-accepted)
```

| piece | owns | changed by |
|---|---|---|
| `reap.appdata` | `format` 3: the new key fields and place fields (below), the vocabularies, dump/load | Task 1 |
| `reap.scan.release` | `highest_tag` with a missing third number read as 0 (`v1.20` sorts as 1.20.0) | Task 1 |
| `reap.scan.compare` | the new fields in the Changed lists | Task 1 |
| `reap.scan.apps.ppsspp` | PPSSPP's facts from about 15 named files of its source at a tag | Task 2 |
| `ppsspp.scan.json`, `ppsspp.yaml` | the stored scan and mapping, generated | Task 3 |
| `retroarch.scan.json`, `esde.scan.json` | re-accepted at `format` 3 | Task 1 |
| `scanning.md`, `writing.md`, `settings.md`, `devices.md`, `architecture.md` | the schema, the never-saved rule, the SDK-30 correction, the module row | Tasks 1–3 |

## A run, step by step

```
reap-scan apps scan ppsspp
1 newest(cache)   highest v(\d+)\.(\d+)(?:\.(\d+))? tag on GitHub, missing part 0, peeled  -> v1.20.4 (fa50bb1)
2 fetch           shallow, blob-less; only the named files are downloaded
3 scan(read)      Core/Config.cpp           -> 731 ppsspp.ini keys from 16 tables under Android's #ifs,
                                               their sections (g_sectionMeta), per-game and never-saved flags
                  Core/ConfigSettings.h, Config.h, ConfigValues.h -> types from the C++ member, struct defaults
                  Common/Log/LogManager.cpp -> the 82 [Log] keys
                  Core/KeyMap.cpp           -> 68 controls.ini keys (24 buttons, 8 stick directions, 36 actions)
                  Core/Util/PathUtil.cpp    -> saves, states, the per-game file, the "PSP" folder-name rule
                  UI/NativeApp.cpp, android/jni/app-android.cpp, PpssppActivity.java,
                    DocumentResultProxyActivity.java, Core/Util/MemStick.cpp, UI/MemStickScreen.cpp
                                            -> the memstick: its default per storage mode, the picker, the grant,
                                               the private memstick_dir.txt, the "App Private Data" choice
                  android/build.gradle.kts  -> build: org.ppsspp.ppsspp, normal, 36
4 compare         against the stored scan, or counts only
```

Where a fact comes from, and what happens when the source changes:

| fact | read from | if the next release reshapes it |
|---|---|---|
| a key, its section, type, default, flags | one `ConfigSetting(` line per key in 16 tables; `g_sectionMeta` maps table to section | a line that doesn't parse, a table without a section row, a `#if` naming an unknown macro, a constructor of an unknown type: **scanner problem** |
| a key renamed | | Gone + New, the release change it is |
| the memstick's default and the SDK threshold | `NativeInit`'s scoped-storage branch; `androidVersion >= 30` | the tokens vanish: scanner problem; the number changes: a Changed `sdk` range |
| the picker and the grant | `browse_folder` → `ACTION_OPEN_DOCUMENT_TREE`; `takePersistableUriPermission(READ \| WRITE)` | scanner problem |
| folders under the memstick, the `PSP` name rule, the per-game file | `GetSysDirectory`, `strcasecmp(…, "PSP")`, `"_ppsspp.ini"` | scanner problem |
| the bindings' encoding | `"%d-%d"`, `AXIS_BIND_NKCODE_START = 4000`, `DEVICE_ID_PAD_0 = 10` | scanner problem |

## File formats, proposed (the real output comes from the pre-flight, as for ES-DE)

**`src/reap/data/apps/ppsspp.scan.json`**, abridged:

*Written before the scan ran. The stored scan (`src/reap/data/apps/ppsspp.scan.json`) is the fact; this sample
illustrates the shapes and differs from it, for example `AutoRun` is not `per_game` and `GraphicsBackend` has no
default `3`.*

```json
{
  "format": 3,
  "app": "ppsspp",
  "build": {"package": "org.ppsspp.ppsspp", "flavor": "normal", "target_sdk": 36},
  "source": {"repository": "https://github.com/hrydgard/ppsspp.git", "release": "v1.20.4", "commit": "fa50bb1976065c4f8b1b47af227d367fe9771555"},
  "version": "v1.20.4",
  "places": {
    "controls.ini": {"kind": "file", "format": "ini", "keys_from": "own", "keeps_foreign": true, "at": [{"base": "data", "path": "PSP/SYSTEM/controls.ini", "when": "always"}], "moved_by": []},
    "data": {"kind": "folder", "purpose": "data", "at": [{"base": "shared", "when": "path_access"}, {"base": "none", "when": "always", "sdk": [30, null]}], "moved_by": [{"by": "picker", "kept": "grant"}, {"by": "first_run", "to": "app_external"}], "marker": "PSP/SYSTEM/ppsspp.ini"},
    "game_config": {"kind": "file", "format": "ini", "keys_from": "ppsspp.ini", "scope": "game", "layering": "stack", "at": [{"base": "data", "path": "PSP/SYSTEM/{game_id}_ppsspp.ini", "when": "always"}], "moved_by": []},
    "game_controls": {"kind": "file", "format": "ini", "keys_from": "controls.ini", "scope": "game", "layering": "first", "at": [{"base": "data", "path": "PSP/SYSTEM/{game_id}_ppsspp.ini", "when": "always"}], "moved_by": []},
    "ppsspp.ini": {"kind": "file", "format": "ini", "keys_from": "own", "keeps_foreign": true, "at": [{"base": "data", "path": "PSP/SYSTEM/ppsspp.ini", "when": "always"}], "moved_by": []},
    "saves": {"kind": "folder", "purpose": "saves", "at": [{"base": "data", "path": "PSP/SAVEDATA", "when": "always"}], "moved_by": []},
    "states": {"kind": "folder", "purpose": "states", "at": [{"base": "data", "path": "PSP/PPSSPP_STATE", "when": "always"}], "moved_by": []}
  },
  "input": {"autodetect": "by_keycode", "modifier": null},
  "systems": null,
  "keys": [
    {"file": "controls.ini", "key": ["ControlMapping", "Cross"], "type": "binding", "per_game": true},
    {"file": "controls.ini", "key": ["ControlMapping", "Save State"], "type": "binding", "per_game": true},
    {"file": "ppsspp.ini", "key": ["Achievements", "AchievementsToken"], "type": "string", "default": "", "secret": true, "saved": false},
    {"file": "ppsspp.ini", "key": ["General", "AutoRun"], "type": "bool", "default": "True", "per_game": true},
    {"file": "ppsspp.ini", "key": ["Graphics", "GraphicsBackend"], "type": "enum", "default": "3", "values": [{"value": "0", "label": "OPENGL"}, {"value": "2", "label": "DIRECT3D11"}, {"value": "3", "label": "VULKAN"}], "written_as": "{value} ({label})", "per_game": true},
    {"file": "ppsspp.ini", "key": ["Log", "AudioEnabled"], "type": "bool", "default": "True"},
    {"file": "ppsspp.ini", "key": ["Recent", "FileName{n}"], "type": "string", "list": {"first": 0, "count": ["Recent", "MaxRecent"]}},
    {"file": "ppsspp.ini", "key": ["PinnedPaths", "Path{n}"], "type": "string", "list": {"first": 0, "count": null}}
  ]
}
```

Counts expected (from the research's case sets): about 731 + 82 + 2 `ppsspp.ini` keys and 68 `controls.ini` keys, 7
places, 4 secrets, 16 `saved: false`, 588 + 68 `per_game`; `systems: null`.

**`src/reap/data/apps/ppsspp.yaml`**, as `accept` writes it (routes are later work):

```yaml
# ppsspp's mapping (docs/topics/scanning.md#the-two-files-for-each-app).
reviewed: {"release": "v1.20.4", "commit": "fa50bb1976065c4f8b1b47af227d367fe9771555", "version": "v1.20.4"}
settings: {}
```

**`retroarch.scan.json` and `esde.scan.json`** change by the `format` line and nothing else, unless a decision
below adds a field with a non-default value for them (none proposed does).

## Schema changes (a `format` bump to 3; RetroArch and ES-DE re-accepted in the same change)

Each row can be taken or left. "Recommended" is my proposal.

| # | what PPSSPP has | why `format` 2 can't say it | proposal |
|---|---|---|---|
| 1 | One per-game file holds the per-game subset of `ppsspp.ini`'s keys (588 of 731) **and** all of `controls.ini`'s; settings layer over the main file, controls replace it outright | `keys_from` names one file; nothing marks a key as per-game; `layering` is one value per place | **Recommended:** two file places with the same path, `game_config` (`keys_from: ppsspp.ini`, `stack`) and `game_controls` (`keys_from: controls.ini`, `first`), and a closed key field `per_game` (written only when `true`) saying which keys the per-game file takes. Alternative: `keys_from` as a list and `layering` per source: heavier for one app |
| 2 | A never-saved key written into `ppsspp.ini` stays there: PPSSPP keeps every line it doesn't write. ES-DE drops them | `saved: false` is defined as "lasts until the app next saves", ES-DE's behaviour | **Recommended:** redefine `saved: false` as "the app never writes it back", and add a file-place field `keeps_foreign` (`true`: the app keeps lines it doesn't write; `false`: it rewrites the file from its own state). writing.md's warning then fires only where `keeps_foreign` is false. ES-DE's two files get `false`, RetroArch's `retroarch.cfg` whatever its source says (its scanner reads the writer; a check in Task 1) |
| 3 | A memstick folder named `PSP` holds `SYSTEM/` directly; any other name holds `PSP/SYSTEM/` | `at.path` and `marker` are fixed strings | **Recommended:** no schema change; the stored scan describes the normal case, and settings validation refuses a `data_folder` for PPSSPP whose last part is `PSP` (any case), with the reason. Alternative: a place field naming the folder name that collapses the prefix, which only PPSSPP would use |
| 4 | First run offers the picker **or** a fixed folder, `Android/data/<pkg>/files` ("Skip for now"), kept privately | `when`'s four values are conditions the app evaluates on its own (`always`, `path_access`, `key`, `fallback`); a user's choice isn't one. `moved_by` is where choices live, and its `first_run` ("a pick the app offers on its own screens when it first runs, kept privately") fits, but has no way to say the pick leads to one fixed folder | **Recommended:** no new `when`. The mover `{by: first_run, to: app_external}`, where `to` is a new optional base on a `first_run` mover for a choice with a fixed destination; and writing.md's marker search covers every `at` base plus every mover's `to`. The user, 2026-10-15: the `when` values "should have consistency and coherence from a POV and shape what the new value should be"; an earlier draft had `when: offered` |
| 5 | `controls.ini` values are lists of alternatives, each a `:` chord of `<device>-<code>`, a code ≥ 4000 being an axis direction | `button` and `axis` are single inputs | **Recommended:** a type `binding`: the app's binding list in its own encoding; the encoder owns lists, chords and axes |
| 6 | `[PinnedPaths] Path{n}`, `[PostShaderList] PostShader{n}` have no count key | `list.count` is a key path or a number | **Recommended:** allow `count: null`: as many as are present, contiguous from `first` |
| 7 | `[PostShaderSetting]`, `[HostAliases]`, `[PlayTime]` have free key names | keys are listed one by one | **Recommended:** leave them out of `keys`; reap never writes them, and a raw key there is refused (say so in settings.md) |
| 8 | `GraphicsBackend` is written `3 (VULKAN)` and read by its leading number | `values` can't say the written form; writing `3` reads fine but never compares equal | **Recommended:** a key field `written_as`, a template over `{value}` and `{label}`, owned by the encoder; `values` keep the number. Alternative: `value: "3 (VULKAN)"`, which changes what a raw key must be given |
| 9 | uint32/uint64 keys are written `0x…` | `hex` says "hexadecimal digits", no prefix | **Recommended:** doc only: a `hex` value is written in the app's own form; the encoder owns the prefix |
| 10 | No pad detection: every pad is device 10, and the default map is picked once by the device's model name (any `Retroid:` model gets its own, Cross on B) | `autodetect` is `by_name`, `by_keycode`, `by_guid` or `none` | **Recommended:** `by_keycode` (a standard pad works through the default keycode map); the model-name rule is a mapping fact, checked on a device |
| 11 | `General.CurrentDirectory` is a path on legacy storage and a `content://` URI on scoped storage | `path` and `picker_uri` are separate types | **Recommended:** `path`, its C++ type; reap doesn't map it |

**Expressible as it stands:** the memstick (`data`) with `shared` under `path_access` and `none` from SDK 30, moved
by `picker` kept in the grant table, marker `PSP/SYSTEM/ppsspp.ini`; the two INI files; `saves` and `states` under
the memstick, fixed; no `bios`, `roms` or `firmware` (none exist); `build` with a flavor and target SDK;
`systems: null`.

## Decisions for you

Each with my recommendation; the plan follows your answers.

1. **Which build and app key.** The pack's APK and the website's are the `normal` flavor, `org.ppsspp.ppsspp`. Gold
   (`org.ppsspp.ppssppgold`) shares every file and key. **Recommended:** scan `normal`; one app key `ppsspp`; a
   Gold install is written to anyway with the usual "different build" note.
2. **The memstick's default and its movers.** `at`: `{base: shared, when: path_access}` (the storage root, `PSP/`
   beneath it) then `{base: none, sdk: [30, null]}`, the `sdk` range the plan set out to test. `moved_by`: the
   picker kept in the grant table, and the "App Private Data" choice as `{by: first_run, to: app_external}` (row 4).
   **Recommended:** as stated. Also correct reap's docs: the switch is SDK 30 (Android 11), not 31 / "Android 12+"
   (`scanning.md`, two places).
3. **Secrets.** `AchievementsToken` (never saved; the real token lives in `PSP/SYSTEM/ppsspp_retroachievements.dat`,
   which reap must never print or copy), `AchievementsUserName`, `InfrastructureUsername`; and `NickName`, the name
   other players see. **Recommended:** all four. No password key exists.
4. **Folder-valued strings as `path`.** `RemoteISOSharedDir`, two achievement sound files, `AdhocServerListUrl`.
   **Recommended:** no, as ruled for RetroArch and ES-DE: only `CurrentDirectory` is `path`, from its C++ type.
5. **Release rule.** Highest two- or three-part `vN.N[.N]` tag (git only; `highest_tag` learns an optional group),
   or the version the download page offers (an HTTP fetch). **Recommended:** the highest tag; the hours a new tag
   leads the page show up as an installed version older than the reviewed one, which reap already notes.
6. **`version` keeps the `v`:** the APK's `versionName` is the tag itself (`v1.20.4`), and reap's "installed version
   starts with the reviewed version" check compares against it. **Recommended:** store `v1.20.4`.
7. **Which defaults to store.** Plain literals (273); named constants resolved from `ConfigValues.h` and
   `sceUtility.h` (30); the custom-button initializers (100, five keys each); the struct initializers that the three
   block tables reset to (306, read from `Config.h`); none for the 22 function defaults (computed on the device).
   **Recommended:** all but the functions. Note one trap the research found: the block tables' line literals are
   ignored by PPSSPP (`SwipeSmoothing` reads 0.3 on its line, is 0.5 in effect), so the scanner takes the struct's.
8. **Dynamic sections.** Store `[Log]`'s 82 fixed keys and `[Recent]` (`MaxRecent` plus the numbered list); leave
   out the free-keyed sections (row 7). **Recommended:** yes.
9. **Never-saved keys.** Keep the 16 `DONT_SAVE` keys with `saved: false` under row 2's definition.
   **Recommended:** keep; for PPSSPP a written value lasts.
10. **Labels.** The UI binds 228 of the 367 settings members to a label (`&g_Config.<member>` with `->T("…")`
    across `UI/*.cpp`). **Recommended:** not in this scanner; adding labels later is a scanner change that shows as
    Changed, no `format` bump. Instructions for PPSSPP's by-hand settings can take the label from the mapping
    meanwhile.
11. **`input.autodetect`.** `by_keycode` or `none` (row 10). **Recommended:** `by_keycode`.
12. **The `PSP` folder name** (row 3): refuse `data_folder` ending in `PSP` for PPSSPP, or model it.
    **Recommended:** refuse, in settings validation, when impl-07 builds `data_folder`; the scanner records the
    normal case and the task file records the rule.

## Device checks this adds (`devices.md`)

- Check 15 already names PPSSPP: after picking a folder in PPSSPP, `dumpsys activity permissions` should list it under
  PPSSPP's uid. Not blocking the plan (ES-DE settled `kept: grant`); a confirmation when you next hold the Nova.
- New: the Retroid default map on reap's models (`Build.MANUFACTURER` starts with `Retroid`): Cross on `BUTTON_B`,
  Circle on `BUTTON_A`. A mapping fact for impl-07, not a scanner fact.

## Enforced by code, or convention

| | how |
|---|---|
| **Enforced** | the new vocabulary and fields (`binding`, a mover's `to`, `per_game`, `keeps_foreign`, `written_as`, `count: null`): dataclasses refuse anything else; `to` is allowed only on a `first_run` mover and must be a base; a `written_as` template must name `{value}`; `per_game` is written only when true; a `game` place's path holds `{game_id}`; two places may share a path only with different `keys_from` (a check); every `ConfigSetting(` line parses or the scan is a scanner problem; `#if`s name only the ten known macros; the `g_sectionMeta` row for every table; the layer rule; dropped terms |
| **Enforced, per release** | every token in the research's section F; the SDK threshold is read (a change is Changed, not a problem) |
| **Convention** | which defaults are stored (decision 7); that `[Log]` and `[Recent]` are keys and the free-keyed sections are not; the four secrets; the `PSP`-name refusal living in validation, not the schema |

## What the source can't show

Nothing closed: every fact above is in public source at the tag. What a device must confirm: the grant table's
entry for PPSSPP's pick (check 15), and the Retroid default map in practice. What no file says: which of the three
first-run choices a user made (only the private `memstick_dir.txt` records it); reap finds the memstick by the
marker in the folders it knows about, which row 4 widens to every mover's `to`, so the App Private Data folder.

## Decisions put to the user, and the answers

The user, 2026-10-15: PPSSPP was chosen as the second scanner for "the sdk and first run data dir picker"; after the
`when: offered` discussion (row 4 now reads as the `first_run` mover with a `to`), "the rest of your recommendations
for the decisions are fine". Every recommendation above stands; the plan follows them.

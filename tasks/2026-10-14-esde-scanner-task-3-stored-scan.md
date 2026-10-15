# esde-scanner task 3: ES-DE's stored scan

## Status: Done
Started: 2026-10-14 23:56 CDT · Updated: 2026-10-15 08:35 CDT
ES-DE v3.5.0 (`50e4b60`) accepted with no scanner change: 204 keys in 6 places, 195 systems. Every difference
from the earlier data is the expected one; all 49 copy-library folders are scan systems. `--reviewed`
reproduces, a rescan says No change. Whole suite 531 passed, 2 skipped on 3.13 and 3.11; committed on
`esde-scanner` (`8f788dd`), then the task review's four doc fixes in a second commit.

## Goal

Task 3 of the esde-scanner plan, run as a subagent on branch `esde-scanner`: the ES-DE scanner's first
real run. Scan ES-DE's source from GitLab, compare the result with the earlier project's
`discovered/apps/esde.json` and copy-library's `layouts/esde.json` (read-only, through scripts), `accept`,
check that the scan is deterministic, record the facts in `docs/topics/scanning.md` and
`docs/topics/devices.md`, and commit `src/reap/data/apps/esde.scan.json` and `esde.yaml`. Brief:
the Task 3 section of `plans/2026-10-14-esde-scanner.md`, plus the controller's four doc additions in
the dispatch (the `enum` row, the "Files per core, folder, game or system." label, "every system it lists",
and check 15's fallback text covering a grant-kept pick).

## Decisions

- **Compare before accepting.** Step 2 runs on a scan accepted into a scratch data folder, so a scanner miss
  would be fixed before anything lands in `src/reap/data/apps/`. The real accept then wrote a byte-identical
  file.
- **The "why" column is checked in the source, not taken from the brief.** The 11 compiled-out keys and
  `ScrapeControllers` against v3.5.0's `Settings.cpp`, read from reap's own cache; the 4 new keys against
  v3.4.1's, the earlier data's commit (`5db4e2a`), fetched as one file into a separate scratch cache so
  reap's `var/sources` stays as the scanner left it.
- **Check 15's last cell keeps the table's four columns.** The brief's new sentence says what reap does;
  the fallback for a grant-kept pick that `dumpsys` doesn't show (the controller's addition 4) is a second
  sentence in the same cell, since the table has no separate fallback column.

## Progress

- 2026-10-14 23:56 CDT: read the brief, the plan's Global Constraints and Review Focus, `docs/spec.md`,
  `docs/architecture.md`, and Task 2's task file.
- ~2026-10-14 23:57 CDT: Step 1, `uv run python -m reap.scan apps scan esde`: `esde v3.5.0 (50e4b60) against
  no stored scan` / `No stored scan yet: 204 keys in 6 places, with 195 systems. Accept to store them.`,
  exit 0. Exactly the brief's expected output; v3.5.0 is still the newest release the release rules pick.
- ~2026-10-14 23:58 CDT: the same scan accepted into a scratch data folder (not the repo), for Step 2's
  comparison before the real accept: `esde: accepted v3.5.0 (50e4b60): 204 keys in 6 places`.
- 2026-10-15 07:59 CDT: Step 2, both comparisons and the two route notes (sections below). Every difference
  is the expected one; nothing shows the scanner missing a real key, so no scanner change.
- 2026-10-15 07:59 CDT: Step 3, `uv run python -m reap.scan apps accept esde`: `esde: accepted v3.5.0
  (50e4b60): 204 keys in 6 places`, exit 0. The stored scan is byte-identical to the scratch accept.
  `esde.yaml` is the header comment, `reviewed: {"release": "v3.5.0", "commit":
  "50e4b600ae533d772bae3ff880d11a09b05dbe84", "version": "3.5.0"}` on one line, and `settings: {}`.
- 2026-10-15 08:00 CDT: Step 3's checks by eye, printed by a `python3 -I` script over the stored scan:
  - `format` 2; the top level in the order `format`, `app`, `build`, `source`, `version`, `places`, `input`,
    `systems`, `keys`; LF line ends, final LF, 419 lines;
  - `build` is `{"package": "org.es_de.frontend", "flavor": null, "target_sdk": null}`; `input` is
    `{"autodetect": "by_guid", "modifier": null}`;
  - `data` and `roms` are each moved by `[{"by": "picker", "kept": "grant"}]`, markers
    `settings/es_settings.xml` and `.nomedia`; the 6 places are `custom_systems`, `data`,
    `downloaded_media`, `es_settings.xml`, `gamelist.xml`, `roms`;
  - `gamelist.xml` has `"scope": "system"`; its one key, `alternativeEmulator/label`, has
    `values_from: systems`;
  - exactly 3 keys carry `"secret": true`: `ScraperPasswordScreenScraper`, `ScraperUsernameScreenScraper`,
    `UIMode_passkey`;
  - exactly 26 keys carry `"saved": false`, and they're the 26 names of `settingsSkipSaving`
    (`Settings.cpp:27`-`:59`): `ScreenWidth`, `ScreenHeight`, `ScreenOffsetX`, `ScreenOffsetY`,
    `FullscreenPadding`, `VSync`, `IgnoreGamelist`, `SplashScreen`, `ForceFull`, `ForceKiosk`, `ForceKid`,
    `Debug`, `DebugFlag`, `PortableMode`, `DetectedLocale`, `DebugGrid`, `DebugText`, `DebugImage`,
    `ScraperFilter`, `GameLaunchTime` and the 6 `Transitions*`;
  - `systems` has 195 entries, sorted; `n64`'s first command is `Mupen64Plus-Next` (`RETROARCH`, core
    `mupen64plus_next_gles3`); `ps2` has `NetherSX2 (Standalone)` and `AetherSX2 (Standalone)`, both on
    `NETHERSX2`, package `xyz.aethersx2.android`.
- 2026-10-15 08:00 CDT: Step 4. `scan esde --reviewed`: `esde v3.5.0: reproduces the stored scan`, exit 0.
  `scan esde`: `esde v3.5.0 (50e4b60) against the stored scan (v3.5.0)` / `No change.`, exit 0.
  `scan retroarch --reviewed`: `retroarch v1.22.2: reproduces the stored scan`, exit 0.
- 2026-10-15 08:01 CDT: before writing check 10's sentence, checked it on v3.5.0's
  `resources/systems/android/es_systems.xml` with a `python3 -I` script: 747 commands, 434 of them RetroArch's;
  all 434 pass `%EXTRA_CONFIGFILE%=%EXTERNALDATA%/Android/data/%ANDROIDPACKAGE%/files/retroarch.cfg`; no
  command passes `%EXTRA_SDCARD%` or `%EXTRA_EXTERNAL%`, and neither word appears in the file. The only extras
  in the file are `CONFIGFILE` (434), `LIBRETRO` (434) and `ROM` (432).
- 2026-10-15 08:01 CDT: Step 5. `scanning.md`: ES-DE's Starting facts row as the brief gives it; the `enum`
  row ("or of the labels `values_from` names"); the label "**Files per core, folder, game or system.**";
  "every system it lists" in `### Systems`. `devices.md`: the two check-15 Results rows after check 9's; the
  ES-DE sentence at the end of check 10's last cell; check 15's last cell is the brief's sentence plus "Where
  `dumpsys` doesn't show a `kept: grant` place's grant, reap uses its marker, as for a private pick."
- 2026-10-15 08:02 CDT: Step 6. `uv run pytest -q` (3.13.16): 531 passed, 2 skipped; `uv run --isolated
  --python 3.11 pytest -q` (3.11.17): 531 passed, 2 skipped.
- 2026-10-15 08:03 CDT: self-review. The brief's five exact doc texts are each in the docs verbatim
  (checked by script); the stored scan holds no source line numbers; no committed file holds a scratch
  path. Step 7: the two data files, the two docs and this file, added by name. Committed as `8f788dd`.
- 2026-10-15 08:13 CDT: task review, four doc fixes (the controller's rulings):
  - `scanning.md`'s `systems` row and `### Systems`: a command names an `emulator` rule only "if it names
    one". Six stored commands have a `label` alone (`androidapps`, `androidgames`, `emulators`, `epic`,
    and `n64`'s and `ports`' `Native port`), as `appdata.Command` allows; checked by script on the stored
    scan, and no command has an `emulator` without `packages`. The row's "the systems it launches" is now
    "the systems it lists", as `### Systems` says.
  - `writing.md`'s `kept: grant` bullet: where `dumpsys` doesn't show the grant, reap looks for the marker,
    as for a place moved privately; it now says what check 15's cell in `devices.md` says.
  - `spec.md`'s Status: ES-DE's scanner and stored scan are built; Updated 2026-10-15 (`date +%F`).
  - This file and Task 2's cite the plan's Task 3 and Task 2 sections, not the ignored brief files.
  `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`: 4 passed. `uv run pytest -q`:
  531 passed, 2 skipped; `uv run --isolated --python 3.11 pytest -q`: 531 passed, 2 skipped.
- 2026-10-15 08:35 CDT: the final review's fix wave: Open gains the re-picked grant item; the Task 1 citation
  item is closed (Task 1's file now cites the plan's Task 1 section).

## Comparison with the earlier data (Step 2)

`retro-emulation-scripts`' `discovered/apps/esde.json`, scanned 2026-09-22 at v3.4.1 (`5db4e2a`): 211
`settings`, all `"file": "es_settings.xml"` (124 bool, 31 int, 56 string). The scan, v3.5.0 (`50e4b60`):
204 keys, 203 in `es_settings.xml` (119 bool, 29 int, 55 string) and 1 in `gamelist.xml`
(`alternativeEmulator/label`, `enum`). Compared by name with a `python3 -I` script in the session's scratch
folder; the "why" column was checked in ES-DE's `es-core/src/Settings.cpp` at v3.5.0 (from reap's cache)
and at v3.4.1 (one file, fetched into a scratch cache).

| group | count | names | why |
|---|---|---|---|
| only earlier | 11 | `AntiAliasing`, `DisplayIndex`, `ApplicationUpdaterPrereleases`, `HideTaskbar`, `RunInBackground`, `VideoHardwareDecoding`, `DisableComposition`, `ShowQuitMenu`, `ImporterStripSpecialChars`, `ROMDirectory`, `UserThemeDirectory` | compiled out on Android; the earlier project read them without evaluating `#if`. At v3.5.0: `AntiAliasing` under `#if !defined(USE_OPENGLES)` (`:272`); `DisplayIndex`, `ROMDirectory`, `UserThemeDirectory` under `!defined(__ANDROID__) && !defined(__IOS__)` (`:275`, `:380`, `:385`); `ApplicationUpdaterPrereleases`, `RunInBackground` under `!defined(__ANDROID__)` (`:287`, `:293`); `HideTaskbar` under `defined(_WIN64)` (`:290`); `VideoHardwareDecoding` under `defined(VIDEO_HW_DECODING)` (`:296`); `DisableComposition` under `defined(__unix__) && !defined(__ANDROID__)` (`:321`); `ShowQuitMenu` under `!defined(__APPLE__) && !defined(__ANDROID__)` (`:332`); `ImporterStripSpecialChars` under `(defined(__linux__) \|\| defined(__FreeBSD__)) && !defined(__ANDROID__)` (`:339`) |
| only earlier | 1 | `ScrapeControllers` | a commented-out line, `// mBoolMap["ScrapeControllers"] = {true, true};` (`:113` at both tags) |
| only scan, `es_settings.xml` | 4 | `CustomEventScriptsBrowsingNonBlocking`, `RetroArchCoreQueryExperimental`, `RetroArchSAFMode`, `SplashScreenProgressBarColor` | added after v3.4.1: none of the four is in v3.4.1's `Settings.cpp`; at v3.5.0 they're at `:316` (under `!defined(__IOS__)`), `:304` and `:305` (under `defined(__ANDROID__)`), `:382` (no condition) |
| only scan, `gamelist.xml` | 1 | `alternativeEmulator/label` | the earlier data had no place for `gamelist.xml` |
| in both | 199 | | same type for all 199 |

211 − 12 + 4 = 203 `es_settings.xml` keys, as the scan has. By type: bool 124 − 8 + 3 = 119, int 31 − 2 = 29,
string 56 − 2 + 1 = 55. Every other earlier key is in the scan with the same type. The earlier data's
`ROMDirectory` was its mapping for the ROM folder; on Android that key doesn't exist, and the ROM folder has
no key (it's picked).

Defaults, compared as a side check (not asked for): 23 of the 199 differ, none a scanner miss.
- 15 have `""` in the scan and none in the earlier data (an empty-string default, written two ways).
- `DefaultSortOrder`: the earlier data has `"name` (a broken parse); the scan has `name, ascending`, the
  source's value (`:176`).
- `ScreensaverTimer`: the earlier data has the expression `5 * 60 * 1000`; the scan has `300000` (`:200`).
- the 6 `Transitions*` keys: the earlier data has `ViewTransitionAnimation::INSTANT`; the scan has no default
  (`_default` gives an enum constant none). All 6 are in `settingsSkipSaving` (`:52`-`:57`), stored
  `saved: false`, so the file never holds them.

## copy-library's layout against the scan (Step 2)

`retro-emulation-library-copy`'s `layouts/esde.json` (format 6, reviewed at v3.5.0, commit `50e4b60`, the
same commit as the scan): 49 systems, each with one `rom_dirs` folder, 49 distinct names. Every one is a
system name in the scan's `systems` (195): none missing. Nothing for the user here.

## For the ES-DE route (impl-09)

- **The gamelist's other location.** `SystemData::getGamelistPath` (`es-app/src/SystemData.cpp:1719-1730` at
  v3.5.0): when `<ROM folder>/<system>/gamelist.xml` exists and `LegacyGamelistFileLocation` is on (bool,
  default `false`, `Settings.cpp:375`), ES-DE returns that file for reading and for writing, instead of the
  data folder's `gamelists/<system>/gamelist.xml`. With the setting off it logs a warning and ignores the
  file. That's a condition on a key *and* a file's existence, which the schema's `when: key` can't fully
  express; the stored `gamelist.xml` place is the data-folder one, `when: always`.
- **The 12 unlabelled commands** in `resources/systems/android/es_systems.xml` are all `PLACEHOLDER %ROM%`,
  each the only command of its system: `ags`, `android`, `desktop`, `fpinball`, `kodi`, `lutris`,
  `mame-advmame`, `mugen`, `solarus`, `trs-80`, `xboxone`, `zxnext`. Exactly those 12 are the scan's
  systems with no commands.

## Open / blocked

- `plans/2026-10-14-esde-scanner.md`, which this file, Task 1's and Task 2's now cite, isn't in any commit yet
  (`git log --all` on that path is empty); the citation resolves once the plan is committed.
- For the ES-DE route (impl-09): what reap does with a grant whose folder was re-picked or renamed. ES-DE
  reruns its configurator when a picked folder is missing ("rename either the ES-DE or ROMs directory as
  this will also trigger the configurator", `ANDROID.md:27` at v3.5.0). Undecided; `writing.md` says
  nothing about stale grants.
- The brief's doc texts carry 2026-10-14: "Scanned 2026-10-14" (Step 1's scan did run then; the accept ran
  2026-10-15 07:59) and "read from the source on 2026-10-14" for check 10 (the pre-flight's reading; this
  task re-checked it on 2026-10-15). Kept verbatim.

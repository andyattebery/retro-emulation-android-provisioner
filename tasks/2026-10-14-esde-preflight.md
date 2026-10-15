# ES-DE scanner plan: pre-flight

## Status: Done
Started: 2026-10-14 21:40 CDT · Updated: 2026-10-14 21:55 CDT
Tasks 1 and 2 applied verbatim in a scratch copy: 2 failures, both stale format tests. The real v3.5.0 scan runs clean
with the plan's exact counts, but it stores 17 commands without their emulator or core and raises no ScanError.

## Goal

A read-only pre-flight of `plans/2026-10-14-esde-scanner.md`, as impl-05 had. It applies Tasks 1 and 2 verbatim in a
scratch copy, runs the suites, and runs the scanner offline on ES-DE v3.5.0 (commit `50e4b60`). It also compares the
output with the earlier project's facts and copy-library's layout. Nothing in the repository was changed apart from
this file.

## Decisions

- **Scratch copy.** It holds `src/`, `tests/`, `docs/`, `pyproject.toml` and `uv.lock` from `main` at `a8ba628`, plus
  an empty `git init`. The repo has no `README.md`. The baseline before any edit was 490 passed, 2 skipped, as the
  plan's prerequisite says.
- **How the plan's code was applied.** Code edits went in by exact-match replacement scripts, each asserting that its
  match appeared exactly once. `esde.py` and `test_scan_esde.py` were cut from the plan by line range (plan 1318–1743
  and 787–1296), not retyped.
- **Two doc edits needed a choice of mine:**
  - Step 6 item 9 (plan 686): I dropped the "or" before `{game_id}`, so the list has one "or".
  - Step 6 item 11 (plan 688): the plan gives no position, so I appended the two lines at the end of "The cases
    behind it".
- **Step 9 (network) was not run.** I checked it offline instead (Seam checks).
- **The real scan.**
  - It read the ES-DE clone through a scratch `read(path)` that decodes UTF-8 with `errors="replace"`, as
    `GitCache._git` does.
  - The clone's `HEAD` is `50e4b600ae533d772bae3ff880d11a09b05dbe84`, which is what the annotated tag `v3.5.0`
    peels to in `packed-refs`. Nothing from the clone was run.
- **Reference files.** The earlier project's `esde.json` and copy-library's layout were read only by scratch
  scripts (`compare_earlier.py`, `defaults_diff.py`, `layout_check.py`, `shape.py`). They were run with
  `python3 -I` from the scratchpad, with the paths passed as arguments.
- **My fixes are labelled as mine.**
  - The two stale tests were fixed in the scratch copy.
  - The scanner's regex fix was only monkeypatched in `fixed_scan.py`, so the scratch `esde.py` stays the plan's
    verbatim code.
  - `esde.scan.json` is the plan-verbatim output and `esde.fixed.scan.json` is the output with my fix.

## Progress

- 2026-10-14 21:40 CDT: scratch copy made; baseline 490 passed, 2 skipped.
- 2026-10-14 21:54 CDT: Tasks 1 and 2 applied and run on both Pythons, the seam checks done, the real scan and the
  comparisons done. The regex fix was checked against the 26 ES-DE tests (26 passed), then reverted in the scratch
  `esde.py`.
- 2026-10-14 21:55 CDT: report written.

## Test counts, per task

**Task 1** (all of Steps 1, 3, 4, 6 and 7 applied):

| run | result |
|---|---|
| Step 5 set (`test_appdata`, `test_scan_compare`, `test_scan_cli`, `test_scan_retroarch`) | 2 failed, 99 passed |
| Step 5 set plus `test_docs_terms` and `test_architecture` | 2 failed, 103 passed |
| whole suite, `uv run pytest -q` | 2 failed, 497 passed, 2 skipped |
| whole suite, `uv run --isolated --python 3.11 pytest -q` | 2 failed, 497 passed, 2 skipped |

That's 499 tests, the 490 + 9 that Step 10 expects, but two of them fail. The failures, verbatim:

```text
____________________ test_another_format_version_is_refused ____________________
    def test_another_format_version_is_refused(tmp_path):
        path = tmp_path / "retroarch.scan.json"
        path.write_text(dump_stored(STORED).replace('"format": 1', '"format": 2'), encoding="utf-8")
>       with pytest.raises(ConfigError, match="format 2.*accept"):
E       Failed: DID NOT RAISE ConfigError
tests/test_appdata.py:167: Failed

__________ test_accept_again_replaces_a_stored_scan_in_another_format __________
    def test_accept_again_replaces_a_stored_scan_in_another_format(tmp_path):
        run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
        path = apps_dir(tmp_path) / "app.scan.json"
        path.write_text(path.read_text(encoding="utf-8").replace('"format": 1,', '"format": 2,'), encoding="utf-8")
        code, _out, err = run(tmp_path, FakeCache({"v1": V1, "v2": V2}), "apps", "scan")
>       assert code == 1
E       assert 0 == 1
tests/test_scan_cli.py:132: AssertionError
```

- **Category:** both are (c), a mismatch with today's code. They are existing tests the plan leaves unchanged, and
  once `FORMAT = 2` their `1 → 2` rewrite does nothing. See finding I1.
- **Docs:** `test_docs_terms` and `test_architecture` pass. No `at_volume_root` remains in `src/` or `docs/`.

**Task 2** (all of Steps 1, 3 and 5 applied):

| run | result |
|---|---|
| `uv run pytest -q tests/test_scan_esde.py` | 26 passed |
| whole suite, 3.13 | 2 failed, 523 passed, 2 skipped (the same two failures) |
| whole suite, 3.11 | 2 failed, 523 passed, 2 skipped (the same two failures) |
| whole suite with my I1 fix, 3.13 and 3.11 | 525 passed, 2 skipped |

Task 2 adds no failure. Its interfaces match Task 1's.

## Seam checks

- **A format-1 file is refused.** I ran `load_stored` on the scratch copy's
  `src/reap/data/apps/retroarch.scan.json` (format 1). It raises
  `ConfigError: <apps>/retroarch.scan.json: stored scan format 1, not 2; accept the app again`.
  - By code reading: the format check sits inside the `try`, and `except ConfigError: raise` passes it through.
  - `reap.scan.cli._accept` catches `ConfigError` from `load_stored` (`src/reap/scan/cli.py:170–175`), prints the
    "can't be read" note to stderr and goes on with `stored = None`. That is the path Step 9 expects.
  - `_scan` doesn't catch it, so `apps scan retroarch --reviewed` before the re-accept would exit with the error.
    The plan runs `accept` first.
- **Step 9's diff, offline.** I upgraded the format-1 file by hand (`"format": 2` and a `"systems": null,` line before
  `"keys"`).
  - The new loader reads it, and `dump_stored` gives byte-identical text (5541 keys, 17 places).
  - Against format 1 the diff is exactly `-  "format": 1,`, `+  "format": 2,` and `+  "systems": null,`.
  - RetroArch's scanner is untouched, so the re-accept should give that diff. Note that `git diff --stat` will show
    2 insertions and 1 deletion (M8).
- **Task 1 → Task 2.** Every name `esde.py` imports from `reap.appdata` exists after Task 1. `test_architecture`
  passes with `esde` in `reap.scan.apps`.
- **Task 3 Step 1's expected text.** I ran `compare` on the real scan with no stored scan. It renders exactly:

  ```text
  esde v3.5.0 (50e4b60) against no stored scan
    No stored scan yet: 204 keys in 6 places, with 195 systems. Accept to store them.
  ```

## The real scan (ES-DE v3.5.0, offline)

**It ran clean, with no ScanError.** `load_stored` reads the written file back equal to the `StoredScan`, and a
second `scan(read)` gives byte-identical text (419 lines).

| fact | value |
|---|---|
| keys | 204: `es_settings.xml` 203 (119 bool, 29 int, 55 string, 0 float), `gamelist.xml` 1 |
| places | 6: `custom_systems`, `data`, `downloaded_media`, `es_settings.xml`, `gamelist.xml`, `roms` |
| systems | 195. 12 have no command (`ags`, `android`, `desktop`, `fpinball`, `kodi`, `lutris`, `mame-advmame`, `mugen`, `solarus`, `trs-80`, `xboxone`, `zxnext`). Every folder equals its system name |
| commands | 735. 434 on `RETROARCH`, 103 distinct emulator rules, 8 with no emulator (6 `%ANDROIDAPP%=%FILEINJECT%` and the 2 Play! commands of C1) |
| secrets | 3: `ScraperPasswordScreenScraper`, `ScraperUsernameScreenScraper`, `UIMode_passkey` |
| `saved: false` | 26, the whole `settingsSkipSaving` list |
| `default: null` | 6, the `Transitions*` enum constants (all 6 are on the skip list too) |
| version | `3.5.0` (`es-core/src/ApplicationVersion.h:18`) |
| build | `org.es_de.frontend`, flavor `null`, target_sdk `null` (`CMakeLists.txt:285`) |
| input | `by_guid`, modifier `null` (`es-core/src/InputManager.cpp:542`) |

**`where` covers every item exactly.** `set(where)` is `{build, version, input}` plus the 6 places, the 204 keys
and the 195 systems: 408 entries, none missing and none extra. The place entries are:

- `data`: `ANDROID.md:17`
- `roms`: `ANDROID.md:19`
- `es_settings.xml`: `es-core/src/Settings.cpp:422`
- `gamelist.xml`: `es-app/src/SystemData.cpp:1722`
- `downloaded_media`: `es-app/src/FileData.cpp:315`
- `custom_systems`: `es-app/src/SystemData.cpp:1329`

**The key count, checked against the source by hand:**

- **214 keys defined.** `setDefaults()` (`Settings.cpp:91–417`) has 217 definition lines. One is commented out
  (`ScrapeControllers`), and two are second branches of an `#if`/`#else` (`KeyboardQuitShortcut`,
  `VideoUpscaleFrameRate`).
- **11 compiled out on Android.** These blocks fail for Android: `:271`, `:274`, `:286`, `:289`, `:292`, `:295`,
  `:320`, `:331`, `:338`, `:379`, `:384`. That leaves 203.
- **Every macro is known.** The `#if`s in `setDefaults` name `__ANDROID__`, `__IOS__`, `USE_OPENGLES`, `__APPLE__`,
  `_WIN64`, `VIDEO_HW_DECODING`, `STEAM_DECK`, `RETRODECK`, `__unix__`, `__linux__` and `__FreeBSD__`, all of them
  in `KNOWN_MACROS`.
- **`saved: false` holds for every type.** `saveMap` (`Settings.cpp:66`) and `saveFile`'s string loop
  (`Settings.cpp:431`) both skip `settingsSkipSaving`.

## The stored scan, abridged (plan-verbatim output, `esde.scan.json`)

The first 14 lines, verbatim. That is the first 12 lines the brief asked for, and with them all 6 place lines:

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
```

Then the `input` and `systems` openings, three systems (lines 19, 117 and 145), the `keys` opening (line 213) and six
key lines (lines 356, 349, 334, 362, 345 and 417):

```json
  "input": {"autodetect": "by_guid", "modifier": null},
  "systems": {
    "ags": {"folder": "ags", "commands": []},
    "n64": {"folder": "n64", "commands": [{"label": "Mupen64Plus-Next", "emulator": "RETROARCH", "packages": ["com.retroarch.aarch64", "com.retroarch.ra32", "com.retroarch"], "core": "mupen64plus_next_gles3"}, {"label": "M64Plus FZ (Standalone)", "emulator": "M64PLUS-FZ", "packages": ["org.mupen64plusae.v3.fzurita.amazon", "org.mupen64plusae.v3.fzurita.pro", "org.mupen64plusae.v3.fzurita"]}, {"label": "Mupen64Plus AE (Standalone)", "emulator": "MUPEN64PLUS-AE", "packages": ["org.mupen64plusae.v3.alpha"]}, {"label": "ParaLLEl N64", "emulator": "RETROARCH", "packages": ["com.retroarch.aarch64", "com.retroarch.ra32", "com.retroarch"], "core": "parallel_n64"}, {"label": "Native port"}]},
    "ps2": {"folder": "ps2", "commands": [{"label": "PCEE2", "emulator": "RETROARCH", "packages": ["com.retroarch.aarch64", "com.retroarch.ra32", "com.retroarch"], "core": "pcee2"}, {"label": "LRPS2", "emulator": "RETROARCH", "packages": ["com.retroarch.aarch64", "com.retroarch.ra32", "com.retroarch"], "core": "pcsx2"}, {"label": "NetherSX2 (Standalone)", "emulator": "NETHERSX2", "packages": ["xyz.aethersx2.android"]}, {"label": "NetherSX2-Turnip (Standalone)", "emulator": "NETHERSX2-TURNIP", "packages": ["xyz.aethersx2.tturnip"]}, {"label": "NetherSX2-Turnip Classic (Standalone)", "emulator": "NETHERSX2-TURNIP-CLASSIC", "packages": ["xyz.aethersx2.cturnip"]}, {"label": "AetherSX2 (Standalone)", "emulator": "NETHERSX2", "packages": ["xyz.aethersx2.android"]}, {"label": "ARMSX2 (Standalone)", "emulator": "ARMSX2", "packages": ["come.nanodata.armsx2", "com.armsx2", "com.armsx2.nightly", "come.nanodata.armsx2.debug"]}, {"label": "EmuCoreX (Standalone)", "emulator": "EMUCOREX", "packages": ["com.sbro.emucorex"]}, {"label": "Play! (Standalone)"}]},
  "keys": [
    {"file": "es_settings.xml", "key": ["ScraperUseAccountScreenScraper"], "type": "bool", "default": "true"},
    {"file": "es_settings.xml", "key": ["ScraperRetryOnErrorCount"], "type": "int", "default": "3"},
    {"file": "es_settings.xml", "key": ["Scraper"], "type": "string", "default": "screenscraper"},
    {"file": "es_settings.xml", "key": ["ScreenWidth"], "type": "int", "default": "0", "saved": false},
    {"file": "es_settings.xml", "key": ["ScraperPasswordScreenScraper"], "type": "string", "default": "", "secret": true},
    {"file": "gamelist.xml", "key": ["alternativeEmulator", "label"], "type": "enum", "values_from": "systems"}
```

Task 3 Step 3's by-eye checks all pass on this file. `ps2`'s last command, `{"label": "Play! (Standalone)"}`, is
finding C1.

## Comparison with the earlier facts

**The earlier project's `retro-emulation-scripts/discovered/apps/esde.json`.** Its `settings` is a dict of 211
entries, all `file: es_settings.xml` (124 bool, 31 int, 56 string). The scan has 203 `es_settings.xml` keys and the
one `gamelist.xml` key.

- **Only in the earlier data (12),** exactly the plan's list: `AntiAliasing`, `ApplicationUpdaterPrereleases`,
  `DisableComposition`, `DisplayIndex`, `HideTaskbar`, `ImporterStripSpecialChars`, `ROMDirectory`,
  `RunInBackground`, `ScrapeControllers`, `ShowQuitMenu`, `UserThemeDirectory`, `VideoHardwareDecoding`. Eleven are
  the compiled-out blocks above, and `ScrapeControllers` is the commented-out line.
- **Only in the scan (4),** exactly the plan's list: `CustomEventScriptsBrowsingNonBlocking`,
  `RetroArchCoreQueryExperimental`, `RetroArchSAFMode`, `SplashScreenProgressBarColor`.
- **In both:** 199 keys, with no type differences. 211 − 12 + 4 = 203.
- **Defaults differ on 23 keys,** which the plan doesn't mention. None of them shows the scanner missing a key:
  - 15 are `null` in the earlier data and `""` in the scan. The earlier project wrote empty strings as null.
  - `DefaultSortOrder` is `"name` in the earlier data, split at the comma inside the string, and `name, ascending`
    in the scan.
  - `ScreensaverTimer` is `5 * 60 * 1000` in the earlier data and `300000` in the scan.
  - The 6 `Transitions*` keys are `ViewTransitionAnimation::INSTANT` in the earlier data and `null` in the scan,
    by the plan's rule.

**copy-library's `retro-emulation-library-copy/layouts/esde.json`.** Its `systems` has 49 entries, each with
`rom_dirs` as a one-entry list, giving 49 distinct folders. Every one is a system name in the scan's `systems`, so
there are no exceptions.

## Findings

### Critical

**C1: the scanner stores a RetroArch command without its core, and a standalone command without its emulator, with
no ScanError.** Nothing in the plan catches this: the 26 tests pass, the real scan runs clean, and the counts and
Task 3's by-eye checks all match.

- **The emulator.** `_EMULATOR = re.compile(r"%EMULATOR_([A-Za-z0-9_.+-]+)%")` (plan 1379) doesn't match
  `%EMULATOR_PLAY!%` (`es_systems.xml:405`, `:1563`), although there's a `PLAY!` rule at `es_find_rules.xml:498`.
  - So `consolearcade` and `ps2` store `{"label": "Play! (Standalone)"}`, with no emulator and no packages.
  - That is the shape Review Focus 2 (plan 98–99) says must be a scanner problem.
- **The core.** `_CORE = re.compile(r"/cores/([A-Za-z0-9_]+?)(?:_libretro_android|_libretro)\.so")` (plan 1380)
  has no `-` in its character class.
  - 15 RetroArch commands in 9 systems (`gb`, `gbc`, `quake`, `satellaview`, `sfc`, `sgb`, `snes`, `snesna`,
    `sufami`) store no `core`: `mesen-s` ×7, `bsnes-jg` ×5, and `vitaquake2-rogue`, `-xatrix` and `-zaero`.
  - That contradicts Task 1's own `systems` row in scanning.md ("the `core` file where the emulator is
    RetroArch").
- **Smallest fix (mine).**
  - `_EMULATOR = re.compile(r"%EMULATOR_([^%]+)%")`. That is ES-DE's own rule: `FileData.cpp:1366–1369` takes the
    name up to the next `%`.
  - `_CORE = re.compile(r"/cores/([^/\s]+?)(?:_libretro_android|_libretro)\.so")`.
  - Two guards in `_systems` (plan 1700–1710), each a ScanError naming the system and the label: a command whose
    text holds `%EMULATOR_` but yields no emulator, and a `RETROARCH` command with no core read.
  - A made-up-tree test: add a `%EMULATOR_PLAY!%` command with a `PLAY!` rule, and a `mesen-s_libretro_android.so`
    core, to `SYSTEMS_XML` and `RULES_XML`.
- **What I verified with the two regexes monkeypatched** (`fixed_scan.py`):
  - The 26 tests still pass.
  - All 434 RetroArch commands have a core, and only the 6 `%ANDROIDAPP%=%FILEINJECT%` commands lack an emulator.
  - The counts stay 204 / 6 / 195.
  - 11 system lines change: `consolearcade`, `gb`, `gbc`, `ps2`, `quake`, `satellaview`, `sfc`, `sgb`, `snes`,
    `snesna`, `sufami`.
  - I didn't run the guards.

### Important

**I1: two existing tests contradict format 2.** Category (c). This blocks Task 1 Step 5 ("Expected: all pass", plan
665–667) and Step 10 (plan 749–750).

- **What's stale.** Both rewrite `"format": 1` to `"format": 2`, which does nothing once `FORMAT = 2`:
  - `tests/test_appdata.py:128–132` (`test_another_format_version_is_refused`), which plan 103 marks "(kept)";
  - `tests/test_scan_cli.py:127–132` (`test_accept_again_replaces_a_stored_scan_in_another_format`).
- **A wrong name in the plan.** Plan 104 cites `tests/test_scan_cli.py::test_an_unreadable_stored_scan_is_replaced_by_accept`
  "(exists)". No test has that name: it is the second test above, and it fails.
- **Smallest fix:**
  - in `test_appdata.py`, `.replace('"format": 2', '"format": 1')` with `match="format 1.*accept"`;
  - in `test_scan_cli.py`, `.replace('"format": 2,', '"format": 1,')`;
  - correct the test name at plan 104.
- **Verified:** with the fix applied in the scratch copy, 525 passed, 2 skipped on both Pythons.

**I2: the `saved: false` warning has no text in writing.md.**

- **The design decided it.** Decision 5 (design doc lines 93 and 182) says: "writing.md: a raw write to such a key
  lasts until ES-DE next saves, so `plan` warns".
- **The plan leaves it out but relies on it.**
  - Step 7 (plan 710–727) edits writing.md only for the grant.
  - Review Focus 5 (plan 105) says "so writing.md's warning can fire".
  - Step 6 item 4's `saved` bullet links `writing.md#the-file-route`. That section (`writing.md:71–100`) says
    nothing about it, and no doc mentions it.
  - "Not in this plan" doesn't defer it.
- **Smallest fix:** in Task 1 Step 7, add a sentence to "The file route", step 4 "Compare": "A key the stored scan
  marks `saved: false` is one the app reads but never writes back: `plan` says the value lasts until the app next
  saves its settings."

### Minor

- **M1: a qualifier is lost in "Running it".** The new text (plan 707–708) drops "unless something is Broken".
  - `Report.render` still prints the counts line only when nothing else is listed.
  - `test_accept_with_no_stored_scan_refuses_a_used_key_the_scan_lacks` asserts that.
  - **Fix:** keep the qualifier ("…isn't listed key by key: unless something is Broken, the report gives the number
    of keys, places and systems…").
- **M2: `LegacyGamelistFileLocation` isn't in the gamelist place.**
  - `SystemData.cpp:1719–1730`: with that key on (`Settings.cpp:375`, bool, default false) and
    `<ROM folder>/<system>/gamelist.xml` present, ES-DE reads that file instead.
  - The scan's `gamelist.xml` has one `always` alternative (plan 1626–1628).
  - The schema can say "while the key is on" (`when: key`) but not "and that file exists", so this is a question
    for the ES-DE route (impl-09), not a scanner fix now.
  - **Fix:** record it in Task 3's task file.
- **M3: an unlabelled command is dropped without a word** (plan 1702–1704).
  - In v3.5.0 all 12 unlabelled commands are `PLACEHOLDER %ROM%`: 747 commands, 735 of them labelled. So it
    doesn't occur today.
  - **Fix, if wanted:** skip only text that starts with `PLACEHOLDER`, and make any other unlabelled command a
    ScanError.
- **M4: the scanner's `eval`s can escape as a SyntaxError** (plan 1480, 1552).
  - `_run_scanner` catches only `ValueError` (`cli.py:106–108`), so the CLI would show a traceback, not a Scanner
    problem.
  - Checked: `_default("int", "(3 , 3", 1)` and `_condition("defined(__ANDROID__) &&", 5)` both raise SyntaxError.
  - `_ARITHMETIC` also lets `**` through.
  - It doesn't occur in v3.5.0, whose only arithmetic default is `5 * 60 * 1000`.
  - **Fix:** catch `SyntaxError` and raise ScanError, and refuse `**`.
- **M5: the saving check doesn't cover the skip list.** `_SAVE_TOKENS` (plan 1393–1401) doesn't check that saving
  still consults `settingsSkipSaving` (`Settings.cpp:66`, `:431`).
  - A release that starts saving those keys would keep `saved: false`.
  - **Fix:** add `settingsSkipSaving.cbegin()` to the tokens checked in `saveFile`'s body.
- **M6: `USE_OPENGLES` is assumed, not read** (plan 1365).
  - CMake has no Android `set(GLES ON)`.
  - It's inferred because the Android branch that links OpenGLES3 is reached only with GLES on
    (`CMakeLists.txt:96–113`), so the closed Gradle build must pass it.
  - Only `AntiAliasing` depends on it. `VIDEO_HW_DECODING` defaults to OFF (`CMakeLists.txt:48`).
  - **Fix:** say this in the comment above `ANDROID_MACROS`.
- **M7: two doc-edit instructions are ambiguous.**
  - Item 9 (plan 686): taken literally, it leaves two "or"s.
  - Item 11 (plan 688): it gives no position, and appending leaves the old last bullet's "." in the middle of the
    list.
  - **Fix:** spell out both edits.
- **M8: Step 9's "two lines changed" (plan 744) is loose.** `git diff --stat` will report 2 insertions and 1
  deletion. Offline, the diff is exactly those lines.

## Open / blocked

- **C1, I1 and I2 need the controller's ruling before Task 1 is dispatched.** C1's fix belongs in Task 2's code and
  tests, and I1 and I2 in Task 1's.
- **M2 needs a decision with the user** when the ES-DE route is designed.
- **The network steps were not run:** Task 1 Step 9 and Task 3.

# scanner-sweep task 2: the sweep in the Android readers; `BEYOND` on every scanner

## Status: Done
Started: 2026-10-16 23:22 CDT · Updated: 2026-10-16 23:33 CDT
The Android readers sweep when a `Spec` has markers (none does yet: Task 3); every scanner has `BEYOND`, 9 of the
brief's 12 lines kept by the check below; whole suite 726 passed, 1 skipped on 3.13 and 3.11. Committed on
`scanner-sweep` with this file.

## Goal

Task 2 of the scanner-sweep plan, run as a subagent on branch `scanner-sweep`: `android.py` gains `Unread`, the
`Spec` fields `built`, `unbuilt`, `markers`, `unread`, `beyond`, and `sweep(tree, spec, parsed)`: every Kotlin and
Java file in a built source set of every module `settings.gradle.kts` includes, whose text holds a marker
(`sharedpreferences`, any case), is parsed or listed as `Unread(path, why)`, else a ScanError naming the file.
`scan` sweeps when `spec.markers` is non-empty. `_STRING_CONST` reads a value on the line after `=`. Every scanner
module gets `BEYOND`, checked by a registry test. melonDS's and WatermelonDS's `Spec`s get no markers here (Task 3),
so their scans don't change. Brief: SDD workspace `task-2-brief.md`; rulings `task-2-rulings.md` (P-6: check every
`BEYOND` line against the module docstring and the stored scan's places, drop what can't be confirmed; counts 726
passed, 1 skipped).

## Decisions

- **`Unread` is imported on the test file's existing import line** (`from reap.scan.apps.android import CodeFile,
  Spec, Unread`), not by a second import appended mid-file as the brief's Step 1 block shows: no test file in the
  repository imports below its definitions. Same name, same effect.
- **`SETTINGS`, `_INCLUDE` and `_SOURCE` sit right after `WORKFLOW`**, the build-file path constants, as the brief
  says ("beside the other path constants").
- **`BEYOND`: the check's criterion (Step 5, P-6).** The brief says to drop a line that can't be confirmed from the
  module's own docstring and the app's stored scan's places, without saying what confirms one. Read fully strict
  (every item a line names must appear in one of the two), neither of ES-DE's lines survives and its `BEYOND` would
  be empty, against the registry test; read fully loose (the docstring doesn't say it reads it), PPSSPP's second
  line survives, which the pre-flight couldn't confirm. The criterion used, the same for all 12 lines: **every file
  a line names is named by the docstring or by a place, and every folder it puts storage under is a place; nothing
  in either says the scanner reads that storage's keys or contradicts what the line says about it.** Kinds of file
  under a place-folder (playlists, collections) pass on the folder; the two sources are silent on the kinds.
- **`BEYOND`, line by line** (12 lines in the brief: RetroArch 2, ES-DE 2, PPSSPP 2, melonDS 2, WatermelonDS 4;
  9 kept, 3 dropped):
  - RetroArch 1, "the keys inside core option files: each core's, from the cores' stored scans": **kept**. Places
    `core_options`, `game_options`, `content_folder_options`, `global_options` have `keys_from: "cores"`, which
    scanning.md:211 defines as the options in the cores' stored scans; the docstring reads runloop.c for "the core
    option places" only (retroarch.py:10).
  - RetroArch 2, "files RetroArch writes under its data folder that hold no retroarch.cfg key: playlists, input
    autoconfig profiles, shader presets, cheats": **kept**. The folder is the `data` place; the docstring reads
    platform_unix.c for "the data folder and the folders under it" (retroarch.py:9), and the places there are
    `bios` (system), `config`, `saves`, `states`, and `remaps` under config: none of the four. Neither source names
    the four kinds or says what keys they hold (silent, not contradicted). The module's code agrees: `_folders`
    skips every other `DEFAULT_DIR_*` (retroarch.py:398–399), and `_other_keys` leaves autoconfig code out
    (retroarch.py:253–254).
  - ES-DE 1, "es_input.xml, the controller bindings the first-run configurator writes": **dropped**. Neither the
    docstring nor any place names es_input.xml (only the module's code, as a token in InputManager.cpp,
    esde.py:385). And the writer it names isn't the docstring's: the docstring's configurator is closed and has you
    pick the data and ROM folders (esde.py:7–10); es_input.xml's path is built in InputManager.cpp, ES-DE's own
    code. The ES-DE research cites ES-DE's own InputConfig.cpp and InputManager.cpp for the per-pad configs in
    es_input.xml (tasks/2026-10-14-esde-research.md:381–383), not the configurator.
  - ES-DE 2, "collections and theme files under the data folder": **kept**. The folder is the `data` place; the
    docstring reads nothing of either, and no place is either (silent on the kinds).
  - PPSSPP 1, "the per-game config and controls files' contents: they take ppsspp.ini's and controls.ini's keys":
    **kept**. Places `game_config` (`keys_from: ppsspp.ini`, `takes: per_game`) and `game_controls` (`keys_from:
    controls.ini`, `takes: all`); the docstring reads the per-game file's rules (ppsspp.py:5, :9, :26).
  - PPSSPP 2, "PSP/SYSTEM/lang.ini and the shader .ini files under PSP/SYSTEM": **dropped** (P-6). lang.ini is named
    by neither source, and PSP/SYSTEM isn't a place: the places that sit there are `ppsspp.ini`, `controls.ini` and
    the per-game file, and the docstring's PathUtil.cpp line gives "the folders under the memstick" with no lang or
    shader file. The PPSSPP research puts the language files in the APK's `assets/lang/`
    (tasks/2026-10-15-ppsspp-research.md:302), not PSP/SYSTEM.
  - melonDS 1, "controller_config.json, the binds": **kept**; the docstring: "The private binds file
    controller_config.json ... not places" (melonds.py:8–9).
  - melonDS 2, "rom_data.json, the per-ROM settings": **kept**; the docstring: "the per-ROM rom_data.json"
    (melonds.py:9).
  - WatermelonDS 1, "controller_config.json, the binds": **dropped**. WatermelonDS's own docstring doesn't name it
    (its "not places" sentence, watermelonds.py:11–14, lists the receiver, melonDualDS.opts, the per-ROM .opts, the
    DLDI SD folder, the shader root and shader_compile_times.xml), and no place does. melonDS's docstring names it,
    but the rule is the module's own. Task 3's planned `beyond` has it again; it needs the same check there.
  - WatermelonDS 2, "the per-ROM .opts files": **kept**; the docstring's "the per-ROM .opts".
  - WatermelonDS 3, "shader_compile_times.xml, free-keyed": **kept**; "the free-keyed shader_compile_times.xml".
  - WatermelonDS 4, "melonDualDS.opts, the settings mirror": **kept**; "the mirror file melonDualDS.opts" and "the
    settings mirror's manager".
- **`"BEYOND"` joins melonds.py's `__all__`**, after `"SPEC"`: the list names the module's whole public surface
  (SOURCE, FLAVOR, SECRETS, SPEC, newest, is_secret, scan), and a new public constant left out would make it stale.
  watermelonds.py has no `__all__`.
- **The test helper `spec()`'s docstring says "what code_keys and the sweep read"**: it said "only what code_keys
  reads", and the helper now carries the sweep's fields too.
- **The sweep sits after `fill_default`**, the last of `code_keys`'s helpers, before `# --- places ---`; no section
  header of its own (the brief gives none).

## Progress

- 2026-10-16 23:24 CDT: Step 1: the nine tests appended to `tests/test_scan_android.py`, `spec()` passes `built`,
  `unbuilt`, `markers`, `unread`, `beyond` through. Step 2: `uv run pytest -q tests/test_scan_android.py` failed at
  collection, `ImportError: cannot import name 'Unread' from 'reap.scan.apps.android'`.
- 2026-10-16 23:25 CDT: `Unread` added alone, to see each test fail on its own shape: 24 failed, 7 passed. 7
  `AttributeError: module 'reap.scan.apps.android' has no attribute 'sweep'` (the seven sweep tests); 17
  `TypeError: Spec.__init__() got an unexpected keyword argument 'built'` (the two new `spec(...)` tests, and the 15
  existing `code_keys` tests, which now go through the extended `spec()` helper: the brief's "the existing 22 pass"
  can't hold between Step 1 and Step 3, since Step 1 extends the helper before `Spec` has the fields).
- 2026-10-16 23:27 CDT: Step 3: `Spec`'s five fields and `__post_init__`, `SETTINGS`, `_INCLUDE`, `_SOURCE`,
  `_STRING_CONST` with `=\s*"`, `sweep`, and `scan`'s call before `input_mode`, all as the brief gives them. Step 4:
  `uv run pytest -q tests/test_scan_android.py tests/test_scan_melonds.py tests/test_scan_watermelonds.py` 97 passed
  (31 + 48 + 18, each file run alone).
- 2026-10-16 23:29 CDT: Step 5: `tests/test_scan_apps.py` as the brief gives it; `uv run pytest -q
  tests/test_scan_apps.py` 1 failed, `AssertionError: retroarch` (`isinstance(None, tuple)`). Then `BEYOND` after
  `SOURCE` in retroarch.py, esde.py, ppsspp.py; `beyond=` in both `Spec`s and `BEYOND = SPEC.beyond` after them; the
  package docstring's sentence. Lines kept and dropped as in Decisions. `uv run pytest -q tests/test_scan_apps.py`
  1 passed.
- 2026-10-16 23:30 CDT: the seven scanner test files together (apps, android, melonds, watermelonds, retroarch,
  esde, ppsspp): 228 passed.
- 2026-10-16 23:31 CDT: Step 6: `uv run pytest -q` 726 passed, 1 skipped; `uv run --isolated --python 3.11 pytest -q`
  726 passed, 1 skipped (the rulings' expectation: Task 1's 716 + 9 reader tests + 1 registry test). No warnings.
  The brief's code blocks (the tests, `Unread`, the `Spec` fields, `sweep`, `scan`'s call, `_INCLUDE`,
  `_STRING_CONST`, the registry test) checked by script to appear verbatim in the files; each kept `BEYOND` line
  verbatim from the brief.
- 2026-10-16 23:32 CDT: `spec()`'s docstring; `uv run pytest -q tests/test_scan_android.py tests/test_scan_apps.py`
  32 passed. Committed with the brief's file list and message.

## Open / blocked

- **For Task 3:** its planned WatermelonDS `beyond` has "controller_config.json, the binds" again, which this task
  dropped (WatermelonDS's own docstring doesn't name it). Its planned melonDS `beyond` is this task's two lines.
- **Not tested here, by the brief's design:** `sweep`'s "no include line" error, a `.java` file, and `scan`'s call
  of `sweep` (no `Spec` has markers until Task 3, whose melonDS test runs it).
- **The brief's `_INCLUDE` reads one module per `include(...)` call:** a multi-argument `include(":a", ":b")` or a
  nested `":a:b"` doesn't match, so that line's modules aren't swept, and only a settings file with no matching
  line at all is an error. The pre-flight (its M4) found both apps' `settings.gradle.kts` with four includes, one
  module per call, which `_INCLUDE` reads in full. A module whose `projectDir` is moved isn't under `<name>/src/`
  and isn't swept either. Kept verbatim: it matters only when a release reshapes the settings file.
- android.py's module docstring doesn't mention the sweep (the function's own docstring does); left as it is.

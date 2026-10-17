# scanner-sweep task 2: the sweep in the Android readers; `BEYOND` on every scanner

## Status: Done
Started: 2026-10-16 23:22 CDT · Updated: 2026-10-16 23:49 CDT
The Android readers sweep when a `Spec` has markers (none does yet: Task 3), and after the review's fix round a
getter or setter in a file read only for its opener, an include the sweep can't read, and an included module with
no source set are each loud. Every scanner has `BEYOND` (10 lines: 9 of the brief's, and ES-DE's binds file in new
words). Whole suite 730 passed, 1 skipped on 3.13 and 3.11. Committed on `scanner-sweep` (`7769a8c`, then the fix
round with this file).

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
  at `7769a8c` 9 kept, 3 dropped; after the fix round 10, ES-DE's first restored in new words):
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
  - ES-DE 1, **restored in the review fix round as "es_input.xml, the per-pad bindings InputManager writes"**
    (the controller's ruling on the review's finding 3): esde.py's docstring now names it in its InputManager.cpp
    bullet, "es_input.xml, the per-pad bindings InputManager writes, is checked for its path's token only and not
    read" (esde.py:13–14; the token at esde.py:386), so the line passes the criterion. The brief's wording and why
    it was dropped at `7769a8c`:
    "es_input.xml, the controller bindings the first-run configurator writes": **dropped**. Neither the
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
- **Review fix round: the sweep's invariants, and how each holds** (the controller fixed the invariants and the
  messages; the mechanism is this task's):
  - *A getter or setter in a file read only for its opener is loud.* `scan` hands `sweep` `parsed` (code files and
    editors) and `opened` (the named-file modules and `APP_MODULE`, minus `parsed`, so WatermelonDS's debug state
    store and tracker, which are code files too, stay parsed). A marked file in `opened` raises "<path> holds a
    preferences getter or setter the scanner doesn't read" when `_CALL` matches its text; `_CALL` runs on the text as
    written, since it is case-sensitive and the marker check lower-cases. An `opened` file is checked even when an
    `Unread` entry lists it, so a listing can't hide a getter in it (one test assertion pins that).
  - *Every `include(` call yields exactly one module the sweep sees.* `_INCLUDE_CALL` (`\binclude\s*\(`) counts the
    calls; a count unequal to `_INCLUDE`'s matches is "an include the scanner can't read". The mismatch check runs
    before the "no include" check, so a settings file whose only include is `include(":a", ":b")` gets the precise
    message; a file with no include at all still gets "no include(\":module\") line". `includeBuild(` doesn't count.
  - *Every included module yields at least one source set*, else "<module>/src/ has no source set at this commit":
    a submodule gitlink, a moved `projectDir`, a module with only a manifest under `src/`. A commented-out
    `// include(":old")` counts as an include too, so it fails loudly here rather than pass silently; that is the
    safe direction, and neither app's settings file has one (pre-flight M4).
  - *`Spec` refuses a marker not in lower case and a set both built and unbuilt*, the two silent no-ops.
  - A scratch probe (not kept) ran 14 shapes through the new code: `include (":app")` with a space, a gitlink path
    `sub`, a module with only `sub/src/AndroidManifest.xml` and a commented include each raised the expected error;
    `includeBuild("build-logic")` stayed quiet; an opened file with `putString`, or with `getFloat`, raised; one with
    the opener alone, and one in the unbuilt `debug` set, stayed quiet; the same opener file not in `opened` raised
    "touches"; a marked `.java` file raised; and both `ValueError`s fired.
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
- 2026-10-16 23:33 CDT: committed `7769a8c`; report written; handed back.
- 2026-10-16 23:45 CDT: review fix round (Important 1–3, Minor 4–5, all pulled in by the controller). Tests first:
  the `swept` helper takes `opened` and `settings` and its tree holds a `common` file (every included module now
  needs a source set); `.java` case in the marker test; four new tests (an include the sweep can't read, with the
  "no include" message; an included module with no source set, empty and moved; a getter in an opened module, also
  when listed as unread, and the opener alone quiet; the two `Spec` `ValueError`s). `uv run pytest -q
  tests/test_scan_android.py`: 11 failed, 24 passed: 10 `TypeError: sweep() takes 3 positional arguments but 4 were
  given`, 1 `DID NOT RAISE ValueError`.
- 2026-10-16 23:46 CDT: android.py: `_INCLUDE_CALL`; `Spec.__post_init__`'s two checks; `scan` passes `parsed` and
  `opened`; `sweep(tree, spec, parsed, opened)` with the include count, the no-source-set error and the opened-file
  rule. esde.py: the InputManager bullet names es_input.xml; `BEYOND` gains "es_input.xml, the per-pad bindings
  InputManager writes" first. `uv run pytest -q tests/test_scan_android.py tests/test_scan_esde.py
  tests/test_scan_apps.py tests/test_scan_melonds.py tests/test_scan_watermelonds.py` 135 passed (35 + 33 + 1 + 48
  + 18). The scratch probe (Decisions) behaved as expected on all 14 shapes.
- 2026-10-16 23:48 CDT: `uv run pytest -q` 730 passed, 1 skipped; `uv run --isolated --python 3.11 pytest -q` 730
  passed, 1 skipped (726 + the four new tests). No warnings.

## Open / blocked

- **For Task 3:** its planned WatermelonDS `beyond` has "controller_config.json, the binds" again, which this task
  dropped (WatermelonDS's own docstring doesn't name it). Its planned melonDS `beyond` is this task's two lines.
- **For Task 3: every included module now needs a source set.** melonDS's and WatermelonDS's made-up trees
  (`tests/melonds_tree.py`, the WatermelonDS overlay) hold no file under `common/`, `masterswitch/` or
  `rcheevos-api/`, so once Task 3 adds the four-include `settings.gradle.kts` and markers, each scan stops on
  "common/src/ has no source set at this commit" unless the trees gain one file under each `<module>/src/main/`.
  The pre-flight's case set says those modules hold no marked file, not that each has a `src/<set>/` directory in
  the real clones; if one is a submodule gitlink (rcheevos-api is a candidate), the real scan stops there too, and
  the `Spec` will need a way to name a module it doesn't sweep. Task 3's dispatch should check both.
- **For Task 3: the opened modules.** The made-up trees' `APP_MODULE` and `GITHUB_MODULE` texts hold no `_CALL`
  match (checked), so the opened-file rule is quiet on them.
- **Not tested here, by the brief's design:** `scan`'s call of `sweep` (no `Spec` has markers until Task 3, whose
  melonDS test runs it).
- **docs/topics/scanning.md's sweep paragraph** doesn't name the three loud cases this round added (a getter or
  setter in an opened file, an include the sweep can't read, an included module with no source set). Not false,
  less detailed; Task 4 edits that section.
- android.py's module docstring doesn't mention the sweep (the function's own docstring does); left as it is.

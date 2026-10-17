# watermelonds-scanner task 3: WatermelonDS's scanner on the shared Android readers

## Status: Done
Started: 2026-10-16 15:59 CDT · Updated: 2026-10-16 16:04 CDT
`reap.scan.apps.watermelonds` exists and is registered as `SCANNERS["watermelonds"]`. Offline on the 0.8.0.rc2
clone it prints the brief's block exactly (128 keys in 9 places), and melonDS still reproduces byte for byte.
Whole suite: 708 passed, 1 skipped on 3.13 and on 3.11. Committed on `watermelonds-scanner`.

## Goal

Task 3 of the watermelonds-scanner plan, run as a subagent on branch `watermelonds-scanner`: add
`src/reap/scan/apps/watermelonds.py` (a `Spec` and the fork's constants; `newest` through `pack_release`),
register it in `SCANNERS`, and test it on melonDS's made-up tree overlaid with the fork's files. melonDS must
still reproduce its stored scan byte for byte. Brief: the plan's Task 3 section
(`plans/2026-10-16-watermelonds-scanner.md`, "### Task 3"); the controller's five rulings amend it.

## Decisions

- The brief's test file and module went in by `sed` line ranges from the brief (brief lines 29–1061 and
  1074–1203), spliced rather than retyped. The `__init__.py` change and the two `docs/architecture.md` cells went
  in by exact-match replacement, each asserted to match once.
- Ruling 1: the `scan/apps/` row says "`find`, which `esde`, `ppsspp` and `android` use"; the rest is the
  brief's text. Checked with `grep -cxF`: the brief's line, with only that substitution, matches line 80 once.
- Ruling 2, rechecked, no wording changed. The Testing seams `app source` cell now reads "…and WatermelonDS's
  tests overlay it with the fork's files". `tests/melonds_tree.py`'s docstring reads "WatermelonDS's tests
  overlay it with the fork's files." Both are current fact: `tests/test_scan_watermelonds.py` builds
  `FILES = {**base.FILES, …}` (line 767). Of melonDS's 44 files it replaces 15 and keeps 29, and it adds 15
  (59 in all; counted from the two `FILES` dicts).
- Ruling 3: counts as the rulings give them (18 + 48 + 20 at Step 4; 708 passed, 1 skipped at Step 7).
- Ruling 5: the stricter rules didn't raise on the clone. The three skipped functions in
  `SettingsBackupManager.kt` are at lines 251 (`restore`), 341 (`restoreSettingsJson`) and 401
  (`createCheatsJson`). `getEnumPreference` is at `SharedPreferencesSettingsRepository.kt:122`. All four close
  as rule (a) requires. In `GitHubProdUpdatesRepository.kt` both setters sit inside an `edit {` block in their
  own function (80–81, 97–98), as rule (b) requires.
- `newest`'s default pack folder: `cache.root.parent / "cache" / "packs"`. `scan/cli.py:62` builds
  `GitCache(workspace.var / "sources")`, so that is `var/cache/packs`, the folder `reap pack` and the pipeline
  pass to `fetch_pack` (`ctx.workspace.cache / "packs"`).
- The fork-only path `RA_ENDPOINT` is `RetroAchievementsEndpointProvider.kt`. Its `object
  RetroAchievementsEndpointStorage` is at line 121 of that file in the clone, so the path is right even though
  the object's name differs.
- The module docstring's "not places" (release receiver, `melonDualDS.opts`, per-ROM `.opts`, DLDI SD folder,
  shader root, `shader_compile_times.xml`) are recorded in `tasks/2026-10-16-watermelonds-scanner.md` and
  `plans/2026-10-16-watermelonds-scanner-design.md`, as the docstring says.

## Progress

- 2026-10-16 15:59 CDT: Step 1: `tests/test_scan_watermelonds.py` from the brief. Step 2:
  `uv run pytest -q tests/test_scan_watermelonds.py` gave a collection ImportError,
  `cannot import name 'watermelonds' from 'reap.scan.apps'`, so every test failed, as expected.
- ~2026-10-16 16:00 CDT: Step 3: `src/reap/scan/apps/watermelonds.py` from the brief; `SCANNERS` registers it.
  Step 4: `uv run pytest -q tests/test_scan_watermelonds.py tests/test_scan_melonds.py tests/test_scan_android.py`
  gave 86 passed (18 + 48 + 20). The two `where` line numbers (`DebugCommandStateStore.kt:9`,
  `HardcoreOfflineLossTracker.kt:4`) hold as written.
- ~2026-10-16 16:01 CDT: Step 5: the plan's offline script (Task 3 Step 5), a scratch script (not kept), run on
  the 0.8.0.rc2 clone, printed the block below. `cmp` against the brief's expected block: identical.

  ```text
  128 keys in 9 places: ['bios_ds', 'bios_dsi', 'debug_command_state.xml', 'hardcore_offline_loss_tracker.xml', 'me.magnum.melondualds_preferences.xml', 'preferences-github.xml', 'roms', 'saves', 'states']
    debug_command_state.xml: 1 (string 1)
    hardcore_offline_loss_tracker.xml: 5 (int 2, string 3)
    me.magnum.melondualds_preferences.xml: 120 (bool 49, enum 26, int 15, picker_uri 7, string 23)
    preferences-github.xml: 2 (int 1, string 1)
  Build(package='me.magnum.melondualds', flavor='gitHubProd', target_sdk=36) 0.8.0.rc2 Input(autodetect='by_keycode', modifier=None)
  ```

  Task 1's melonDS offline check printed `60 keys in 7 places; byte-identical (13664 vs 13664 bytes)`.
  An extra check: the real scan marks exactly the five `SECRETS` names secret (`user_id` in the tracker file,
  the other four in the default file), and every one of them is found.
- ~2026-10-16 16:01 CDT: Step 6: `docs/architecture.md`'s `scan/apps/` row (ruling 1) and the `app source` seam
  cell. `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py` gave 4 passed.
- 2026-10-16 16:02 CDT: Step 7: `uv run pytest -q` gave 708 passed, 1 skipped (3.13.16).
  `uv run --isolated --python 3.11 pytest -q` gave 708 passed, 1 skipped (3.11.17).
- 2026-10-16 16:04 CDT: Step 8: committed on `watermelonds-scanner`.

## Open / blocked

- Nothing blocked. Task 4 runs the CLI on the real source and stores the scan. `docs/spec.md`'s Status sentence
  and `docs/topics/scanning.md` change in that task, not this one.
- Minor, left as the brief wrote it: the module docstring (line 6) says the settings mirror's manager has "its
  restore functions … skipped by name", but `createCheatsJson`, which reads a database cursor, is skipped too.
  The `Spec`'s comment (line 67) names all three skips.

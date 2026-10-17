# scanner-sweep task 4: re-accept WatermelonDS; the other four reproduce; the docs say the sweep is built

## Status: Done
Started: 2026-10-17 00:25 CDT · Updated: 2026-10-17 10:18 CDT
WatermelonDS's stored scan was regenerated at the reviewed rc2 commit (`6f716d7`) and gains the receiver's key; its
`--reviewed` scan reproduces. The pack's pick is 0.8.0.rc3 (`9bd6a0d`), where the reader stops on
`MultiSelectListPreference`; that triage is open. The other four reproduce, and the docs say the sweep is built.

## Goal

Task 4 of the scanner-sweep plan, run as a subagent on branch `scanner-sweep`: scan WatermelonDS over the network
and accept its one new key (`video_vulkan_fastpath_enabled`, from the release receiver, now a code file); check that
melonDS, RetroArch, ES-DE and PPSSPP reproduce their stored scans with `--reviewed`; make `docs/spec.md`,
`docs/topics/scanning.md` and `docs/architecture.md` say the sweep is built. No code or test change. Brief: SDD
workspace `task-4-brief.md`; rulings `task-4-rulings.md` (they win), and the coordinator's ruling on the BLOCKED
report (below).

## Decisions

- **No scanner fix for rc3.** The dispatch says that when the real result differs (another release, a scanner
  problem) I stop after one round of understanding and change no scanner or `Spec`. The brief and rulings say "one
  round of fixing". I followed the dispatch: it is the narrower instruction, and this task adds no code. rc3 is
  also a full release review, not one fix (Progress, 00:28).
- **Step 2 ran while Step 1 was blocked.** The four `--reviewed` scans only read, and their results don't depend
  on WatermelonDS.
- **The coordinator's ruling on the BLOCKED report:** the re-accept is a scope decision for the user, so it waits.
  What doesn't depend on it goes ahead: Step 3's docs (the brief's three edits and the rulings' items 1–5), the
  whole suite, and a commit of the three docs and this file only. Nothing in the docs may claim that WatermelonDS's
  stored scan holds the receiver's key or was re-accepted. The Starting-facts row keeps "Scanned 2026-10-16". The
  commit message is the coordinator's.
- **The spec's `Updated` stamp moves to 2026-10-17** (`date +%F`). Earlier commits that changed the Status
  paragraph also moved it: `eb781b9` and `3e58841` (`git log -S"Updated 2026-10-1" -- docs/spec.md`).
- **The git floor's failure is worded as "the scan stops with `git`'s error",** not as a scanner problem.
  `fetch_files` runs inside the scanner (`GitTree.paths`, `tree.py:66–67`), and `_git` raises `ScanError` with
  git's stderr on a non-zero exit (`gitcache.py:32–33`). `scan` therefore shows the error as a scanner problem
  (`cli.py:118–122`), but `--reviewed` (`cli.py:143`) and `accept` let it propagate. "Stops with git's error"
  holds for all three. **Not run on an old git:** that git < 2.36 rejects `--refetch` with a non-zero exit is
  inferred from git's usual handling of unknown options and from the docstring at `gitcache.py:102`.
- **The receiver clause in the Starting-facts row** reads "(the scanner reads the receiver as a code file)". It
  describes the scanner and makes no claim about the stored scan, which was scanned 2026-10-16 without the key.
- **The architecture row** follows ruling 5: "sweeps every built source file for one that touches
  SharedPreferences and isn't parsed or listed, and fails on a build it can't follow". It doesn't list the five
  loud cases one by one.
- **The user chose (c): regenerate the stored scan at the reviewed commit** through the functions `accept` calls,
  because `accept` takes only the newest release and the pick had moved to rc3. Only the stored scan is written
  (`appdata.save_stored`); `save_reviewed` isn't called, since the mapping's `reviewed` line already names rc2 at
  `6f716d7`, and `watermelonds.yaml` is unchanged.

## Progress

- 2026-10-17 00:25 CDT: Step 1, `uv run python -m reap.scan apps scan watermelonds` (exit 1):
  ```
  watermelonds 0.8.0.rc3 (9bd6a0d) against the stored scan (0.8.0.rc2)
    Scanner problem (1):
      app/src/main/res/xml/pref_input.xml: a MultiSelectListPreference element, which this scanner doesn't know
  ```
  Expected was `watermelonds 0.8.0.rc2 (6f716d7) against the stored scan (0.8.0.rc2)` with one New key.
  `git --version`: `git version 2.56.0`. The worktree had no `var/` before this run, so the scan created
  `var/sources/github.com/SapphireRhodonite/WatermelonDS` and `var/cache/packs/v8.0.1`.
- 2026-10-17 00:26 CDT: `uv run python -m reap.scan apps scan watermelonds --reviewed` (exit 1):
  ```
  watermelonds 0.8.0.rc2: the scan doesn't reproduce the stored scan, so the scanner or the stored scan has changed:
    --- stored
    +++ scanned
    @@ -144,0 +145 @@
    +    {"file": "me.magnum.melondualds_preferences.xml", "key": ["video_vulkan_fastpath_enabled"], "type": "bool", "default": "false"},
  ```
  This is the network side of Task 3's offline result: at rc2, the scanner differs from the stored scan by exactly
  the receiver's key.
- 2026-10-17 00:26 CDT: `uv run python -m reap.scan apps accept --help` lists only `APP`, and
  `uv run python -m reap.scan apps scan --help` lists only `--reviewed` and `APP ...`. `accept` takes the newest
  scan (`cli.py:164`, `scanner.newest(cache)`), so with the pick at rc3 it can't store rc2's scan.
- 2026-10-17 00:27 CDT: Step 2, each exit 0:
  - `uv run python -m reap.scan apps scan melonds --reviewed`: `melonds 2.0.1: reproduces the stored scan`
  - `uv run python -m reap.scan apps scan retroarch --reviewed`: `retroarch v1.22.2: reproduces the stored scan`
  - `uv run python -m reap.scan apps scan esde --reviewed`: `esde v3.5.0: reproduces the stored scan`
  - `uv run python -m reap.scan apps scan ppsspp --reviewed`: `ppsspp v1.20.4: reproduces the stored scan`
- 2026-10-17 00:28 CDT: one round of understanding rc3, read from the bare cache (`git --git-dir=… show/diff/grep`):
  - rc3 is `9bd6a0db59f944cda961e1df7f6e692eb6d4e65b`, committed 2026-10-16T17:15:04-06:00, "Improve Vulkan
    rendering, DSi support, RetroAchievements and Android UI."
  - The problem element: `pref_input.xml` gains
    `<MultiSelectListPreference android:key="input_cycle_layout_ids" android:title="@string/cycle_layouts" …>`.
    It has no `entries`, `entryValues` or `defaultValue`. Android stores the element as a string set; going by the
    key, its entries are layout ids set in code (inferred, the code not read). The reader has no case for the
    element (no `MultiSelect` in `src/reap/scan/apps/*.py`). Its type, and whether it is `list` or `values_from`,
    is a schema decision.
  - `git diff --no-renames --name-status 6f716d7 9bd6a0d -- app/src` lists 175 entries. Among them are seven
    preference screens (`pref_custom_firmware`, `pref_general`, `pref_input`, `pref_internal_firmware_settings`,
    `pref_roms`, `pref_system`, `pref_video`), `SharedPreferencesSettingsRepository.kt`,
    `SettingsBackupManager.kt`, `di/MelonModule.kt`, and the General, Input, Video, System, Firmware and
    CustomFirmware preference fragments.
  - `git grep -il sharedpreferences <commit> -- '*.kt' '*.java'` gives 32 files at rc2 and 36 at rc3. The four
    new marked files are all under `app/src/main`: `impl/FreedrenoSettings.kt` (new),
    `ui/settings/fragments/FreedrenoRestartDialog.kt` (new), and `ui/settings/fragments/FirmwarePreferencesFragment.kt`
    and `ui/settings/fragments/SystemPreferencesFragment.kt` (both unmarked at rc2). None of the four names
    appears in `src/reap/scan/apps/*.py`. **Unverified:** whether the sweep flags each one, because the scan stops
    at the first scanner problem.
- 2026-10-17 00:31 CDT: the coordinator's ruling arrived (Decisions). Step 3, `docs/spec.md:11–12` (Status): "and
  the nightly run and the sweep in [Maintenance](#maintenance), are not built yet. Updated 2026-10-16." became "and
  the nightly run in [Maintenance](#maintenance), are not built yet. Updated 2026-10-17."
- 2026-10-17 00:32 CDT: Step 3, `docs/topics/scanning.md`:
  - `:378` ("The app scan" step 4, ruling 2): the list of scanner problems gains "or a sweep's one-go fetch leaves
    a file missing" (`fetch_files` raises "the files of … didn't arrive" inside the scanner, `gitcache.py:112–113`,
    and `cli.py:118–122` reports it as a problem).
  - `:467` (the Starting-facts WatermelonDS row, ruling 4): "route candidates, not places" gains "(the scanner
    reads the receiver as a code file)". "Scanned 2026-10-16" is unchanged.
  - `:506–510` ("Running it", ruling 3): "`reap-scan` needs `git` 2.36 or later", and a new sentence: "A scanner
    that sweeps fetches its files in one go with `git fetch --refetch`, which `git` has from 2.36; an older `git`
    fails that fetch, and the scan stops with `git`'s error."
  - `:514–515` ("Keeping up with releases", brief): "The run is specified and not yet built; the sweep is built,
    in the Android readers."
  - `:541–544` (the sweep paragraph, ruling 1): "So are a preferences getter or setter in a file the scanner reads
    only for the call that opens its preferences file, an `include` line in `settings.gradle.kts` the sweep can't
    read (it reads one module per `include(":module")` call), an included module with no source set, and a source
    set the scanner names neither as built nor as unbuilt, so no module goes unswept." Checked against
    `android.py:616–653`: the raises are at `:627` (include), `:636` (no source set), `:641` (unnamed set), `:651`
    (marked file) and `:653` (getter or setter in an opened file).
  - `docs/architecture.md:81` (brief and ruling 5): after "the build)", ", and sweeps every built source file for
    one that touches SharedPreferences and isn't parsed or listed, and fails on a build it can't follow, all driven
    by each app's `Spec`".
  - `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`: `4 passed in 0.09s`. After
    rewrapping two paragraphs and rewording the floor sentence, at 00:33: `4 passed in 0.08s`.
  - `grep -rn -i sweep docs/`: no other line says the sweep isn't built. `grep -rn 'MultiSelect\|0.8.0.rc3\|video_vulkan' docs`
    finds nothing, so no doc claims a re-accept.

- 2026-10-17 00:34 CDT: whole suite: `uv run pytest -q` `735 passed, 1 skipped in 4.17s`;
  `uv run --isolated --python 3.11 pytest -q` `735 passed, 1 skipped in 4.34s` (Task 3's count; no test added).
  Committed on `scanner-sweep`: the three docs and this file, not the WatermelonDS data files.
- 2026-10-17 10:18 CDT: Step 1, by the user's choice (c): the stored scan regenerated at the reviewed commit. A
  one-off script (scratchpad `reaccept/reaccept_rc2.py`) does what `accept` does, at `refs/tags/0.8.0.rc2`
  (`6f716d7`, the tag checked with `tag_release`): `cache.fetch`, `cli._run_scanner` over
  `GitTree(cache, watermelonds.SOURCE, "refs/tags/0.8.0.rc2", commit)`, `compare` against the stored scan, then
  `appdata.save_stored` with `Source(watermelonds.SOURCE, "0.8.0.rc2", commit)`. Its output:
  ```
  watermelonds 0.8.0.rc2 (6f716d7) against the stored scan (0.8.0.rc2)
    New (1):
      key me.magnum.melondualds_preferences.xml video_vulkan_fastpath_enabled (app/src/release/java/me/magnum/melonds/debug/ReleaseStateCommandReceiver.kt:108)
  watermelonds: stored 0.8.0.rc2 (6f716d7): 129 keys in 9 places
  ```
  `git diff --stat`: `src/reap/data/apps/watermelonds.scan.json | 1 +`, the one line
  `{"file": "me.magnum.melondualds_preferences.xml", "key": ["video_vulkan_fastpath_enabled"], "type": "bool", "default": "false"},`;
  the file still ends with a newline. `watermelonds.yaml` is unchanged.
  - `uv run python -m reap.scan apps scan watermelonds --reviewed` (exit 0): `watermelonds 0.8.0.rc2: reproduces the stored scan`
  - `uv run python -m reap.scan apps scan watermelonds` (exit 1, at rc3, expected):
    ```
    watermelonds 0.8.0.rc3 (9bd6a0d) against the stored scan (0.8.0.rc2)
      Scanner problem (1):
        app/src/main/res/xml/pref_input.xml: a MultiSelectListPreference element, which this scanner doesn't know
    ```
  - `uv run python -m reap.scan apps scan melonds --reviewed` (exit 0): `melonds 2.0.1: reproduces the stored scan`
  - `uv run pytest -q`: `738 passed, 1 skipped in 4.53s`; `uv run --isolated --python 3.11 pytest -q`:
    `738 passed, 1 skipped in 4.55s` (the final wave's count).

## Open / blocked

- **rc3's triage.** The pack's pick is `0.8.0.rc3` at `9bd6a0d`, and `scan watermelonds` stops there on
  `MultiSelectListPreference` in `pref_input.xml` (Progress 10:18). Its size is measured in
  `tasks/2026-10-17-watermelonds-rc3-measurement.md` (untracked).

# WatermelonDS rc3, Task 4: scan and accept 0.8.0.rc3; the docs say so

## Status: Done
Started: 2026-10-18 00:00 CDT · Updated: 2026-10-18 00:16 CDT
WatermelonDS's stored scan is at `0.8.0.rc3` (`9bd6a0d`), 141 keys in 9 places; the other four reproduce; the docs
say rc3, including its 12 hotkey actions (review fix round). Committed on `watermelonds-rc3` with this file.

## Goal

Task 4 of `plans/2026-10-17-watermelonds-rc3.md`: scan WatermelonDS's release through the pack's pick, accept it if
the report is the expected 12 New and 2 Changed, check the other four apps still reproduce, and make
`docs/topics/scanning.md` say rc3. Branch `watermelonds-rc3`, base `3f729cb`.

## Decisions

- **Accepted although the report says `Changed (3)`, not the brief's `Changed (2)`.** The third item is
  `version: "0.8.0.rc2" -> "0.8.0.rc3"`. `compare.py:132-133` adds a version line to Changed for every release whose
  version differs, so every new release prints it. The brief's "Changed 2" came from the offline runs, which compare
  keys and places only (the SDD workspace's `offline-sweep-run.py`: `added`/`removed`/`changed` over keys, `places equal`). The plan
  expects version `0.8.0.rc3` (Task 3's `APP_CONFIG_KT`). The 12 New keys, the 2 Changed keys and what changed in
  each match Task 3's offline run name for name. Nothing Gone, nothing Broken, no place items, so places are
  unchanged as the offline run found. The release the pack picks is rc3 at `9bd6a0d`, the commit the facts were
  read from.
- **"Scanned 2026-10-18"**, the date of the accept from `date +%F`, not the plan's 2026-10-17. The task file keeps
  the plan's filename.
- **The places clause of the WatermelonDS row** is split: the ROM, saves and DS BIOS folders keep "picked in
  Android's folder picker, kept in the grant table and in a key"; the DSi BIOS folder "is picked there from the
  DSi-profiles dialog, kept in the grant table and in a JSON profile string". "There" because rc3's
  `DirectoryPickerContract` is still Android's folder picker (facts F2). This matches the Places section's line
  (scanning.md:259-261).
- **The release-rule row** (scanning.md:396) says `0.8.0.rc3` (ruling R-4).
- **`docs/spec.md` unchanged**: its Status paragraph names no release.
- **`docs/topics/defaults.md:90` says `0.8.0.rc3`** (review finding 1). At first I left it unchanged, thinking the
  claim went beyond its key. The review pointed out that the claim's only source evidence is the key in its
  parenthesis (`external_display_mode`, default `melon_dual_ds`), and the rc3 stored scan holds that key unchanged
  (`watermelonds.scan.json:54`).

## Progress

- ~2026-10-18 00:01 CDT: Step 1, `uv run python -m reap.scan apps scan watermelonds` (fetched the pack and the bare
  cache into the empty `var/`):
  ```
  watermelonds 0.8.0.rc3 (9bd6a0d) against the stored scan (0.8.0.rc2)
    New (12):
      key me.magnum.melondualds_preferences.xml dsi_profiles (app/src/main/java/me/magnum/melonds/impl/SharedPreferencesSettingsRepository.kt:607)
      key me.magnum.melondualds_preferences.xml input_cycle_layout_ids (app/src/main/res/xml/pref_input.xml:19)
      key me.magnum.melondualds_preferences.xml rom_covers_enabled (app/src/main/res/xml/pref_roms.xml:34)
      key me.magnum.melondualds_preferences.xml rtc_offset_minutes (app/src/main/java/me/magnum/melonds/impl/SharedPreferencesSettingsRepository.kt:371)
      key me.magnum.melondualds_preferences.xml screenshot_directory (app/src/main/res/xml/pref_general.xml:57)
      key me.magnum.melondualds_preferences.xml sync_rtc_on_resume (app/src/main/res/xml/pref_system.xml:19)
      key me.magnum.melondualds_preferences.xml video_freedreno_fd_dev_features (app/src/main/res/xml/pref_video.xml:198)
      key me.magnum.melondualds_preferences.xml video_freedreno_fd_mesa_debug (app/src/main/res/xml/pref_video.xml:210)
      key me.magnum.melondualds_preferences.xml video_freedreno_tu_debug (app/src/main/res/xml/pref_video.xml:204)
      key me.magnum.melondualds_preferences.xml video_low_latency (app/src/main/res/xml/pref_video.xml:146)
      key me.magnum.melondualds_preferences.xml wfc_settings_dir (app/src/main/res/xml/pref_internal_firmware_settings.xml:62)
      key me.magnum.melondualds_preferences.xml wfc_settings_file (app/src/main/java/me/magnum/melonds/impl/SharedPreferencesSettingsRepository.kt:372)
    Changed (3):
      key me.magnum.melondualds_preferences.xml dsi_bios_dir: type "picker_uri" -> "string_set", label "DSi BIOS directory" -> null (app/src/main/java/me/magnum/melonds/impl/SharedPreferencesSettingsRepository.kt:601)
      key me.magnum.melondualds_preferences.xml system_app_log_file_enabled: label "Write app log to ROM folder" -> "WatermelonDS Log" (app/src/main/res/xml/pref_system.xml:62)
      version: "0.8.0.rc2" -> "0.8.0.rc3" (buildSrc/src/main/kotlin/AppConfig.kt:8)
  ```
  Checked the extra Changed item before accepting (see Decisions).
- ~2026-10-18 00:02 CDT: `… apps accept watermelonds`: `watermelonds: accepted 0.8.0.rc3 (9bd6a0d): 141 keys in 9
  places`. `… scan watermelonds --reviewed`: `watermelonds 0.8.0.rc3: reproduces the stored scan`. `… scan
  watermelonds`: `watermelonds 0.8.0.rc3 (9bd6a0d) against the stored scan (0.8.0.rc3)` / `No change.`
- ~2026-10-18 00:02 CDT: Step 2, `--reviewed` for the other four: `melonds 2.0.1: reproduces the stored scan`;
  `retroarch v1.22.2: reproduces the stored scan`; `esde v3.5.0: reproduces the stored scan`; `ppsspp v1.20.4:
  reproduces the stored scan`.
- ~2026-10-18 00:03 CDT: the accept's diff. `git diff --stat`: `watermelonds.scan.json | 20 ++++++++++++++++----`,
  `watermelonds.yaml | 2 +-` (2 files, 17 insertions, 5 deletions). The scan's 16 added and 4 removed lines: source
  and version (2/2); `dsi_bios_dir` `picker_uri` + label → `string_set` (1/1); `system_app_log_file_enabled`'s
  label (1/1); the 12 New keys (12/0). No places hunk. The mapping's `reviewed` line → rc3, `9bd6a0db…`, `0.8.0.rc3`.
- ~2026-10-18 00:05 CDT: Step 3, scanning.md: the release-rule row, the WatermelonDS row's places clause and its
  date. `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`: `4 passed`. A grep of `docs/` for
  `rc2` and `2026-10-16`: the melonDS row's `Scanned 2026-10-16` (melonDS's scan) and `defaults.md:90` (see
  Decisions); nothing else.
- 2026-10-18 00:06 CDT: Step 4, `uv run pytest -q`: `756 passed, 1 skipped`; `uv run --isolated --python 3.11
  pytest -q`: `756 passed, 1 skipped`.
- 2026-10-18 00:16 CDT: review fix round, two Important findings, both about docs holding current facts.
  (1) defaults.md:90 `0.8.0.rc2` → `0.8.0.rc3` (see Decisions). (2) WatermelonDS has 12 hotkey actions at rc3, not
  9. I checked the reviewer's references read-only against the rc3 clone at `9bd6a0d`. `ControllerConfiguration.kt`
  lists 25 configurable inputs: the 13 DS inputs (:9–21, `HINGE` included) and 12 frontend actions (:22–33). rc2 had
  22, 13 plus 9 (research :397–398, the same counting that gives melonDS 8). The three new actions are `CYCLE_LAYOUT`,
  `EXIT_GAME` and `SCREENSHOT` (`Input.kt:37–39`). `InputSetupScreen.kt:518–520` maps them to the strings at
  `values/strings.xml:1148`, `:1149` and `:1167`: "Cycle layout", "Exit game", "Take screenshot". scanning.md:473
  now says "12 hotkey actions". writing.md:236–237 now says "twelve" and names the three by those labels, with every
  other clause unchanged. `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`: `4 passed`. A grep
  of `docs/` for `rc2`, `nine with` and `9 hotkey` finds nothing.

## Open / blocked

- None from this task. The review's deferred items (rc3's two-button chords in the binds file; the hotkey count
  kept in two docs) go to the backlog through the controller.

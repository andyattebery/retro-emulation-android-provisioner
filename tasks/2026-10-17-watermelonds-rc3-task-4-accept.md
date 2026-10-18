# WatermelonDS rc3, Task 4: scan and accept 0.8.0.rc3; the docs say so

## Status: Done
Started: 2026-10-18 00:00 CDT · Updated: 2026-10-18 00:06 CDT
WatermelonDS's stored scan is at `0.8.0.rc3` (`9bd6a0d`), 141 keys in 9 places; the other four reproduce; the docs
say rc3. Committed on `watermelonds-rc3` with this file.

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
- **`docs/topics/defaults.md:90` unchanged**: "WatermelonDS's source at `0.8.0.rc2` drives a secondary display by
  default" says where the fact was checked. The key behind it is the same at rc3 (`external_display_mode`, default
  `melon_dual_ds`, not in the scan diff), but the rest of the claim wasn't checked again at rc3, so changing it to
  rc3 would claim more than was checked. Left for the controller.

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

## Open / blocked

- The WatermelonDS row's "9 hotkey actions" comes from the rc2 research (`HOLD_FAST_FORWARD` plus melonDS's 8). rc3
  adds `input_cycle_layout_ids`, whose summary names a "Cycle layout shortcut" (facts F8). Whether that is a new
  hotkey action wasn't measured, and no scanner reads hotkeys. Left for the controller.
- `defaults.md:90` still says `0.8.0.rc2` (see Decisions).

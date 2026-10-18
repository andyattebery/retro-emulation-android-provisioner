# WatermelonDS 0.8.0.rc3: the size of the triage (read-only measurement, Opus, 2026-10-17 ~00:30–00:38 CDT)

rc3 is `9bd6a0db59f944cda961e1df7f6e692eb6d4e65b` (`refs/tags/0.8.0.rc3`), a GitHub release (`prerelease: false`),
published 2026-10-17T02:18:41Z; rc2 is `6f716d7`. Scripts and raw outputs:
`<the session's scratchpad>/rc3/`
(`m1.py`…`m4.py`, `*.out`, `gh/releases.json`). The cache under the worktree's `var/sources/` now holds rc3's files.

| | result |
|---|---|
| M1 the sweep alone | first ScanError `impl/FreedrenoSettings.kt touches SharedPreferences, and the scanner neither parses it nor lists it as unread`. 32 marked files in built sets: 13 parsed, 2 opened, 13 listed, **4 unlisted** (`impl/FreedrenoSettings.kt`, `ui/settings/fragments/FreedrenoRestartDialog.kt`, `…/FirmwarePreferencesFragment.kt`, `…/SystemPreferencesFragment.kt`, all `app/src/main`). No set named neither way (the fork's 10 sets, the three modules' `main`); 4 includes, all read; no opened file holds a call; every Spec path exists. |
| M1b the unread files rc2→rc3 | 4 changed (`MelonModule.kt`, `GeneralPreferencesFragment.kt`, `InputPreferencesFragment.kt`, `VideoPreferencesFragment.kt`). **`InputPreferencesFragment.kt`'s reason ("writes none") is false at rc3:** :39 `isPersistent = false`, :43–44 `putStringSet(cycleLayoutsPreference.key, …)` = `input_cycle_layout_ids`, :87 `getStringSet(preference.key, null)`. The sweep can't see a change inside a listed file (the residual, as documented). |
| M2 MultiSelectListPreference | 1 element: `pref_input.xml:19` `input_cycle_layout_ids`, no entries/entryValues/default (the fragment sets them at runtime from the layouts' UUIDs). Value: `<set name="input_cycle_layout_ids"><string>{UUID}</string>…</set>` in the default file; absent → every layout. Read by the repository at :1631 through `UUID.fromString`. 0 such elements at rc2. |
| M3 the full scan (patched) | with `kind` returning a placeholder for the element, stops at `SharedPreferencesSettingsRepository.kt:602` (`context.getString(me.magnum.melonds.R.string.dsi_profile_initial)`: `_CALL` takes it for a getter; also :1762); with that patched too, stops at `AndroidRAUserProfileStore.kt:81` (`readScore(key: String)`: `getLong`, fallback `getInt`, then `putLong`; a key helper not in `KNOWN_HELPERS`). |
| M3c projection past the stops | New 13 (12 from rc3 + Task 3's receiver key), Gone 0, Changed 2 (`dsi_bios_dir` left its screen, label gone; `system_app_log_file_enabled` relabelled "WatermelonDS Log"), Unknown 3 (`ra_profile_*`, their file stops), Broken 0 (the mapping uses no keys). |
| Places | `bios()` stops: no screen picks the DSi BIOS folder (`pref_custom_firmware.xml:35–38` is now `<Preference android:key="dsi_profiles">`); `getDsiBiosDirectory()` reads `getDsiProfile()?.directoryUri` from the JSON string `dsi_profiles` (repository :597, :607, :640); `dsi_bios_dir` is read only by a migration (:601) and cleared (:646). The other 8 places are the same. |

**The 12 new rc3 keys** (all in `me.magnum.melondualds_preferences.xml`): `dsi_profiles` (string, JSON; code),
`input_cycle_layout_ids` (the multi-select; screen), `rom_covers_enabled` (bool, true), `rtc_offset_minutes` (int, 0;
code), `screenshot_directory` (picker_uri; a new folder pick), `sync_rtc_on_resume` (bool, true),
`video_freedreno_fd_dev_features`, `video_freedreno_tu_debug`, `video_freedreno_fd_mesa_debug` (string, ""; read at
startup through `preferences.all[...]` into environment variables), `video_low_latency` (bool, false),
`wfc_settings_dir` (picker_uri), `wfc_settings_file` (string; code).

**The four files the sweep found (M4),** all `app/src/main`:
- `impl/FreedrenoSettings.kt` (new): reads `preferences.all["video_freedreno_…"]` by computed keys (:11, :19), writes
  nothing; the 3 keys are on `pref_video.xml:198–210` → an unread candidate with that reason.
- `ui/settings/fragments/FreedrenoRestartDialog.kt` (new): `putString(key, value)` from its Bundle arguments
  (:42–46); as a code file it stops at :42 (Bundle `getString` is a `_CALL` false positive) → unread, "writes the
  key its arguments carry".
- `ui/settings/fragments/FirmwarePreferencesFragment.kt` (marked since rc3): `putString("wfc_settings_file", …)`
  (:48–50), `remove` on reset (:61–63); as a code file it reads 1 key, which the repository also reads (:372). It
  also creates `wfcsettings.bin` (2304 bytes) in the picked `wfc_settings_dir`, or `filesDir`: storage with no place.
- `ui/settings/fragments/SystemPreferencesFragment.kt` (marked since rc3): reads `ra_hardcore_enabled` by literal
  (:255); reads and writes `rtc_offset_minutes` through `clockPreference.key` (:256–284); as a code file it stops at
  :256.

**What the triage has to clear, in the order a fix meets each:**
1. A type for `MultiSelectListPreference` (`android.py:302–307`): a string set of free ids; `picker_uri` (a folder
   pick) and `list` (a numbered repeating key) don't fit → **a schema decision** (the user's).
2. The `_CALL` false positive on `context.getString(R.string…)` (repository :602, :1762) → a reader fix.
3. `readScore(key)` in `AndroidRAUserProfileStore.kt:81–87` → a reader fix (a helper rule or a `KNOWN_HELPERS`
   entry with its token).
4. The DSi BIOS folder moved into the `dsi_profiles` JSON string → **a place decision** (the user's): `bios_dsi`'s
   `moved_by` and `at` can no longer come from a picked key.
5. The 4 sweep files: two unread entries, one code file (`FirmwarePreferencesFragment.kt`), one that needs the
   `.key`-through-element shape or an unread entry (`SystemPreferencesFragment.kt`).
6. `InputPreferencesFragment.kt`'s reason, false at rc3.
7. 12 new keys and 2 changes to accept; `wfcsettings.bin` and `screenshot_directory` as place candidates.

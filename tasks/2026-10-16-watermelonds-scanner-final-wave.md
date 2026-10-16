# watermelonds-scanner final wave: the whole-branch review's findings, in one commit

## Status: Done
Started: 2026-10-16 17:29 CDT · Updated: 2026-10-16 17:49 CDT
All nine items done in one commit on `watermelonds-scanner`. Both stored scans reproduce byte for byte; the suite is
710 passed, 1 skipped on 3.13 and 3.11. A scoped re-review is the controller's next step.

## Goal

The single fix wave after the whole-branch review of `watermelonds-scanner`, run as a subagent on that branch: nine
items. A: `docs/topics/writing.md`'s set-of-folders rule names only WatermelonDS (melonDS 2.0.1's pick replaces the
set). B: `android.py` reads a skipped or known-helper body for named keys (a literal, or a constant the file
resolves) and pins `getEnumPreference` by a token its body must hold; two tests. C: `watermelonds.py`'s docstring
names all three skips. D–G: record fixes in the task files and the accepted plan's copy. H: the suite on 3.13 and
3.11. I: one commit, files by name.

## Decisions

- **One existing test's fixture changed, which the brief didn't foresee.** The brief expected every existing skip
  test to pass unchanged, but `test_a_brace_that_opens_again_continues_a_skipped_body` puts
  `editor.putString("settings_restore_error", e.message)` in the `catch` that continues the skipped
  `restoreSettingsJson`: a literal key in a skipped body, which the new rule makes a scanner problem (it raised
  `SettingsBackupManager.kt:24: restoreSettingsJson is skipped, but it names the key 'settings_restore_error'`). The
  call now names `errorKey`, a key the file doesn't resolve. The test still proves the `catch` belongs to the
  skipped body: read by the main loop, that call would raise "the key is errorKey".
- `_HELPER_CALL` is built from `KNOWN_HELPERS`' keys, as the brief says. Its reading (a string, the default the
  constant's lower-cased name) is `getEnumPreference`'s; the mapping's comment says the token is what pins that
  reading.
- The named-key check covers `lines[index + 1 : end]` as the brief says, so a body on its signature's line (an
  expression body) isn't checked; no real skipped or helper body is one (case set below).
- Test (b) carries one assertion beyond the brief's: a named key added inside the helper's body raises "is a key
  helper, but it names the key", so that branch of the new check is tested too. The test count is the brief's.
- Item E also covers task 1's "Both scripts are in the session scratchpad" (line 30), a scratch-script citation the
  brief's line list left out. Task 1's Step 7 command keeps its `<scratch>/melonds_offline.py` placeholder, which is
  the plan's own command form.
- Item F's Review Focus 4 keeps the brief's "only when the entry has no fallback". Read against `pack/github.py`'s
  `_select`, that is a necessary condition, not a sufficient one: without fallback a newer prerelease is still
  skipped when `includePrereleases` is off; a release with no APK is what stops the search.
- This file is added to the commit by name, as each task's file was; the brief's file list didn't name one.

## Progress

- 2026-10-16 17:32 CDT: baseline, before any edit. The plan's two offline scripts (Task 1 Step 7, Task 3 Step 5;
  scratch copies, not kept) print `60 keys in 7 places; byte-identical (13664 vs 13664 bytes)` on melonDS 2.0.1, and
  Task 3's block (128 keys in 9 places) on WatermelonDS 0.8.0.rc2.
- 2026-10-16 17:32 CDT: B's case set, from a scratch script (not kept) that lists every body `code_keys` treats
  specially (a skip, or a function taking `key: String`) in each app's code files and editors on the real clones,
  with each call in it. WatermelonDS: 9 bodies. Three skips in `SettingsBackupManager.kt`: `restore` (251, 13
  calls), `restoreSettingsJson` (341, 13 calls), `createCheatsJson` (401, 2 calls); every key in them is the loop's
  `key`, a JSON array's index `i` or a cursor's `columnIndex`, and the 6 Float calls have no getter or setter shape.
  One helper, `getEnumPreference` (`SharedPreferencesSettingsRepository.kt:122`), whose one call is `getString(key,
  …)` and whose body holds the token at 123. Five take a key and make no call (`getTreeDocument`, three
  `onSharedPreferenceChanged`, `restoreJsonFile`). melonDS: 1 body, `onSharedPreferenceChanged` (593), no call. So
  no real body names a key, and only the fork's helper meets the token check.
- 2026-10-16 17:36 CDT: B done in `android.py`: `_no_named_key` reads a skipped or helper body (`lines[index + 1 :
  end]`, calls joined by `_whole_call`) and raises on a literal or resolved constant key; `KNOWN_HELPERS` is
  `{"getEnumPreference": "getString(key, default.name.lowercase())"}`, the helper's body must hold it, and
  `_HELPER_CALL` is built from the mapping's keys like `_ANY_HELPER_CALL`; the `CodeFile` and `code_keys` docstrings
  say so. Two tests added (the skip, literal and constant; the token, plus one assertion for a named key in the
  helper's body). Both fail on `HEAD`'s `android.py` and pass on the new one. Three test files: 88 passed (22 + 48 +
  18). Offline: melonDS `60 keys in 7 places; byte-identical (13664 vs 13664 bytes)`; WatermelonDS's block
  `cmp`-identical to Task 3's. `--reviewed`: `melonds 2.0.1: reproduces the stored scan`, `watermelonds 0.8.0.rc2:
  reproduces the stored scan`. A probe on the real 0.8.0.rc2 source (each change in memory): a key inserted into
  each of the three skipped bodies raises the new message at the inserted line, and the helper's token changed
  raises at `SharedPreferencesSettingsRepository.kt:122`.
- ~2026-10-16 17:38 CDT: A: writing.md:172's parenthetical is "(WatermelonDS's ROM folders)", after re-checking
  melonDS 2.0.1 (`StoragePickerPreference.kt:44` `setOf(uri.toString())`;
  `SharedPreferencesSettingsRepository.kt:533` `putStringSet("rom_search_dirs", setOf(...))`).
  `tests/test_docs_terms.py` 1 passed. C: `watermelonds.py`'s docstring names the restore functions' mirror or
  backup file and the cheats export's cursor, all three skipped by name; the paragraph rewrapped (a word diff shows
  only those words).
- ~2026-10-16 17:40 CDT: D: task 4's shader-source sentence names the video preferences fragment's write
  (`VideoPreferencesFragment.kt:1079`) and the repository's read (the scan's `where`, checked:
  `SharedPreferencesSettingsRepository.kt:840`); "17 rows name 70 keys" (counted in the research's table). E: tasks
  1–3 cite the plan's Task sections and call their scratch scripts "a scratch script (not kept)".
- ~2026-10-16 17:43 CDT: F: the plan's two `find` rows say `android`; Review Focus 4 reworded; 63 in the default
  file; the folder-grant candidate sentence; the receiver's two reads (re-checked: its preference reads are lines 51
  and 108 of `app/src/release/…/ReleaseStateCommandReceiver.kt`, and no other file in `app/src` names
  `video_vulkan_fastpath_enabled`) and its logcat-only results (the research's F; its capture commands also write
  files, which aren't a read-back); the writing.md quote as writing.md has it; 37 step boxes ticked (the header's
  `(- [ ])` syntax note left); the run sentence at the end of "How to run this plan".
- 2026-10-16 17:44 CDT: G: the planning task file is Done, its status line, Progress entry and Open / blocked as the
  brief gives them; the Handoff untouched.
- 2026-10-16 17:46 CDT: H: `uv run pytest -q` 710 passed, 1 skipped (3.13.16); `uv run --isolated --python 3.11
  pytest -q` 710 passed, 1 skipped (3.11.17).
- 2026-10-16 17:49 CDT: I: committed on `watermelonds-scanner` with the brief's message, files by name.

## Open / blocked

- For the controller's re-review, not fixed here (each outside the brief): a known helper's call
  (`getEnumPreference("…", …)`) inside a skipped or helper body isn't checked, only `_CALL` calls; a skipped body on
  its signature's line isn't checked (above); `_HELPER_CALL`'s reading is fixed to the enum helper's, so a second
  helper with another reading would need its own call pattern, not just a mapping entry.

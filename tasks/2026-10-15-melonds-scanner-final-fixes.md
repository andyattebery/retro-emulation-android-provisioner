# melonds-scanner final fixes: the whole-branch review's wave

## Status: Done
Started: 2026-10-16 02:02 CDT · Updated: 2026-10-16 02:17 CDT
Both commits made: the scanner (`2cc90d9`; the real `2.0.1` scan byte-identical, `--reviewed` reproduces) and
the docs and records, committed with this file. Suite 663 passed, 1 skipped on 3.13 and 3.11.

## Goal

The final fix wave on branch `melonds-scanner` (plan `plans/2026-10-15-melonds-scanner.md`), run as a subagent
after the whole-branch review (`.superpowers/sdd/2026-10-15-melonds-scanner/final-review.md`). Brief:
`final-wave-brief.md` in the same folder. Two commits:
- **A, the scanner:** follow `app:fragment` and read a keyed element's editor fragment as a code file (I-1); pin
  the saves rule's ROM branch body (I-2); pin `sram_dir`'s grant attributes and the three getters behind `at:
  none` (M-2); refuse an `applicationIdSuffix` on the released variant (M-3); `_LIBRARY`'s comment (M-4); a
  custom class's error names its screen; the `holds` duplicate message and `cpp`'s docstring.
- **B, docs and records:** spec feature 13 names what a BIOS folder holds (M-10); the `preferences` format
  sentence (M-5); the DSi sizes (M-6); "hotkey actions" (M-7); task-file wording and end states (M-8, M-9); the
  plan's Run outcome; the plan's task file closed; this file.

## Decisions

- **An editor fragment must make a getter or setter call (controller's ruling, option A).** The brief's rule (b)
  — a keyed element whose class stores something — also fits a master switch (`enable_rewind`, bool), so
  dropping its `ms_includedPrefScreen` would have made `RewindPreferencesFragment` an "editor" and let
  `pref_rewind` drop out silently, the very case I-1 stops; the existing master-switch test caught it. With the
  extra condition that test stands unchanged (its comment now names the edge), and tests (a)–(c) all hold,
  (c)'s expression key included since `getString(macKey(), null)` is still a call. Rejected: never counting a
  `_LIBRARY` element as an editor (ad hoc), or changing the test to expect no error (weakens the guard).
- **The made-up tree mirrors the real shape where a test needs it.** `GRADLE_KTS` gets a `buildTypes` block with
  `getByName("release")` and a `debug` `.dev` suffix, as `app/build.gradle.kts` has, so M-3 is tested on the
  release type too and a non-released suffix is shown to pass. `REPOSITORY_KT`'s `getRomParentDirectory` goes
  at the class's end rather than after `getSaveStateDirectory` as in the real file, so no line assertion moves.
- **The BIOS and ROM getters are pinned where each place is built** (`_roms`, `_bios`), not in one shared tuple:
  each `at: none` rests on its own getter.

## Progress

- 2026-10-16 02:02 CDT: read the brief, the final review, `docs/topics/scanning.md` (Places, The app scan,
  Building or fixing a scanner), `src/reap/scan/apps/melonds.py` and `tests/test_scan_melonds.py` whole, and in
  the `2.0.1` source `pref_input.xml`, `SoftInputBehaviourPreferencesFragment.kt`, `pref_save_files.xml`, the
  repository's saves rule and `getRomParentDirectory`, and `app/build.gradle.kts`.
- 2026-10-16 02:04 CDT: tests first. The made-up tree: pref_system's custom-firmware row opens its fragment by
  `app:fragment`; `GRADLE_KTS` gains a `buildTypes` block (`release`, and `debug` with a `.dev` suffix as the
  real file has); `REPOSITORY_KT` gains `getRomParentDirectory` at the class's end (no line assertion shifts).
  Seven new tests (I-1 ×3, I-2, M-2 ×2, M-3) and item 6's regex. RED: 29 of 48 fail, nearly all on "no screen
  picks the DS BIOS folder", since the `app:fragment` row isn't followed.
- 2026-10-16 02:05 CDT: I-1 implemented as worded. 6 of 48 still fail: the five items not yet built (each
  DID NOT RAISE or, for item 6, the old message), and
  `test_a_master_switch_fragment_may_name_no_screen_when_the_switch_includes_one`, whose second half drops
  `enable_rewind`'s `ms_includedPrefScreen` and expects "names no R.xml screen". Under rule (b) the master switch
  has `android:key` and stores a bool, so `RewindPreferencesFragment` becomes its "editor": no error, and
  `pref_rewind` drops out silently. The real `RewindPreferencesFragment.kt` has no getter or setter call.
  Handed back NEEDS_CONTEXT.
- 2026-10-16 02:07 CDT: ruling A applied (Decisions); the master-switch test passes again, 5 RED left (I-2,
  M-2 ×2, M-3, item 6), each DID NOT RAISE or the old message. Then I-2, M-2, M-3, M-4, item 6 and item 7
  built: `uv run pytest -q tests/test_scan_melonds.py tests/test_appdata.py tests/test_architecture.py`, 98
  passed (48 melonDS tests, 41 before). The BackupFragment case was given a getter call so that only "a keyed
  plain row stores nothing" can trip it.
- 2026-10-16 02:09 CDT: the scanner offline on the `2.0.1` clone (`final-wave/realrun.py` in the session's
  scratch folder, `python -I`): 14 screens, one editor (`SoftInputBehaviourPreferencesFragment.kt`), 60 keys in
  7 places, `where` as the pre-flight recorded (`saves` repository:385, `states` :401, `build` gradle:28); the
  stored-scan text, written with the full commit, is byte-identical to `melonds.scan.json` (13664 bytes each).
  No new guard tripped. `uv run python -m reap.scan apps scan melonds --reviewed`: `melonds 2.0.1: reproduces
  the stored scan`.
- 2026-10-16 02:10 CDT: Commit A, the four files by name: `2cc90d9`.
- 2026-10-16 02:16 CDT: Commit B's edits. `spec.md` feature 13's places bullet ends "the launcher; and the files
  each BIOS folder must hold;". `scanning.md`: the formats sentence's `preferences` entry is the brief's text
  (`float` listed; the element clause on SharedPreferences only; "or a DataStore file"), its paragraph
  reflowed at 108 by a script; the DSi sentence names its sizes. `writing.md`: "its eight hotkey actions". The
  task-3 file: "recorded here for the mapping's routes". Task files 1 and 2: Status lines no longer await the
  controller, each Open item closed with its commit (`3e58841`, `70be093`, and `2cc90d9` for the `holds`
  message), each commit re-checked with `git show`. The plan: `## Run outcome` before Task 1's separator, every
  correction with its commit, lines ≤114 as the plan's prose. The plan's task file: Done, the brief's status
  line, one Progress entry, its last Open item now the merge.
- 2026-10-16 02:17 CDT: `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`: 4 passed.
  `uv run pytest -q`: 663 passed, 1 skipped; `uv run --isolated --python 3.11 pytest -q`: 663 passed, 1 skipped
  (656 + 7). Commit B: the three docs, the plan and five task files, by name.

## Open / blocked

- The plan's task file has two `## Open / blocked` headings; the first holds its Progress entries from 19:19 on
  (written that way before this run). Its new Progress entry follows them, in time order; the headings are left
  as they were.

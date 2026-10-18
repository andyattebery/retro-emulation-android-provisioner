# watermelonds-rc3 task 1: `string_set`, in the schema and the shared Android readers

## Status: Done
Started: 2026-10-17 23:07 CDT · Updated: 2026-10-17 23:18 CDT
`string_set` is a schema type; the Android readers type a `MultiSelectListPreference` and a code-only
`getStringSet` read as `string_set`, and a `picker_uri` screen key still agrees with a string-set read. A
multi-select with entries, entry values or a default is a scanner problem. Whole suite 744 passed, 1 skipped on 3.13
and 3.11 after the review's fix round; melonDS 2.0.1 and WatermelonDS 0.8.0.rc2 reproduce byte-identically offline.
Committed on `watermelonds-rc3` with this file (`4a0bf06`, then the fix round).

## Goal

Task 1 of the WatermelonDS 0.8.0.rc3 plan, run as a subagent on branch `watermelonds-rc3`: the schema type
`string_set` in `reap.appdata.TYPES`; the shared Android readers type a `MultiSelectListPreference` and a code
`getStringSet` read on a key no screen declares as a pick as `string_set`, and a `picker_uri` screen key still
agrees with a string-set read. Brief: SDD workspace `task-1-brief.md`. The stored scans don't change (melonDS
2.0.1 and WatermelonDS 0.8.0.rc2 reproduce byte-identically offline).

## Decisions

- **The entry-values guard keys on the kind, not the tag:** `stored == "string_set"` right after `kind(...)`, beside
  the enum line that does the same. A custom class extending `MultiSelectListPreference` gets `string_set` from its
  parent through `custom_kind`, so it is guarded too; for the built-in tag the result is the same as a tag test.
- **`_KINDS`' comment sits on the line above it,** as `_BUILT_IN`'s does, not trailing an already long line.
- **spec.md is unchanged:** feature 13 and Maintenance name no types; the type table lives in
  `docs/topics/scanning.md`, which gains the brief's row.
- **The offline check** is `scratchpad/task1/offline.py` (session scratch, not kept): the sweep run's `CloneTree`,
  and for each app `dump_stored(StoredScan(app, Source(SOURCE, release, commit), facts))` against the stored file,
  plus WatermelonDS's key diff. Both clones checked clean at the stated commits (`5ec3648`, `6f716d7`) first.

## Progress

- 2026-10-17 23:07 CDT: Steps 1–2: the schema test; `uv run pytest -q tests/test_appdata.py -k string_set` failed,
  `ValueError: type must be one of bool, int, …, binding, not 'string_set'`.
- ~2026-10-17 23:08 CDT: Steps 3–4: `string_set` after `picker_uri` in `TYPES`; no test enumerates `TYPES`;
  `uv run pytest -q tests/test_appdata.py` 48 passed.
- ~2026-10-17 23:09 CDT: Steps 5–6: the four reader tests; 4 failed as the brief says (the first two on "a
  MultiSelectListPreference element, which this scanner doesn't know", the third on `picker_uri` vs `string_set`,
  the fourth on "read as picker_uri, but its screen stores string_set").
- ~2026-10-17 23:09 CDT: Steps 7–8: `_BUILT_IN`, `_KINDS`, `compatible`, `fill_default`, the entry-values guard;
  4 passed; `tests/test_scan_android.py tests/test_scan_melonds.py tests/test_scan_watermelonds.py` 113 passed.
  Every `StringSet(` call in the made-up trees (grep: melonds_tree.py, test_scan_melonds.py, test_scan_watermelonds.py)
  is on `rom_search_dirs`, `bios_dir`, `dsi_bios_dir` or `sram_dir`, all `picker_uri` screen keys.
- ~2026-10-17 23:10 CDT: Step 9: scanning.md's type-table row; `tests/test_docs_terms.py tests/test_architecture.py`
  4 passed.
- 2026-10-17 23:11 CDT: Step 10: offline, from the worktree:
  `melonds: 60 keys in 7 places; byte-identical` and `watermelonds: 129 keys in 9 places; byte-identical` (places
  equal, no key diff). `uv run pytest -q` 743 passed, 1 skipped; `uv run --isolated --python 3.11 pytest -q` 743
  passed, 1 skipped.
- ~2026-10-17 23:12 CDT: committed `4a0bf06`; report written; handed back.
- 2026-10-17 23:18 CDT: review fix round (two findings). Tests first: the entry-values test loops over
  `android:entryValues` and `android:entries` alone (finding 2); a new
  `test_a_multi_select_with_a_default_is_a_scanner_problem` (finding 1). `-k "multi_select or string_set"`: 1 failed
  (`DID NOT RAISE ScanError`, the default test), 4 passed: the `entries` case passed before any code change, since
  the guard already tested both attributes; only its test was missing. Then `screen_keys`: beside the `picker_uri`
  check, `elif stored == "string_set" and default is not None` raises "… is a MultiSelectListPreference with a
  default, which this scanner doesn't record". Same command 5 passed; the three scanner files 114 passed; whole
  suite 744 passed, 1 skipped on 3.13 and 3.11 (the controller expected 745, counting finding 2 as its own test; it
  is a second case inside the existing one). Offline rerun: both lines byte-identical as before.

## Open / blocked

- `fill_default`'s `string_set` exclusion has no test that reaches it; no `getStringSet` default is a literal
  `literal()` returns (only `null`, `emptySet()` or computed), so it is defensive, as the `picker_uri` exclusion
  already was. Reported; no action proposed.

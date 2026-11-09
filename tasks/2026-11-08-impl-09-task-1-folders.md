# impl-09 Task 1: the folder table

## Status: Done
Started: 2026-11-08 23:06 CST · Updated: 2026-11-08 23:17 CST
`reap-scan folders import`, `data/folders.json` (49 systems, from layouts/esde.json at v3.5.0) and `Apps.folders`
are built; 1121 passed, 1 skipped on 3.13 and 3.11. Committed on `impl-09-scoped-files`.

## Goal
`src/reap/data/folders.json` (each of the 49 system ids' folder under the ROM folder), imported from
copy-library's `layouts/esde.json` by `reap-scan folders import PATH [--frontend APP]`; `Folders`,
`FOLDERS_FORMAT`, `dump_folders`, `save_folders`, `load_folders`, `Apps.folders` in `reap.appdata`;
`read_layout`, `check_against_scan` in `reap.scan.folders`. Brief: `.superpowers/sdd/impl-09-scoped-files/task-1-brief.md`.

## Decisions
- **The label is read by a second function, `layout_label(path)`:** the import's report names the layout's `label`,
  but `read_layout` returns a `Folders`, which has no label field (the brief fixes both shapes). Both read the file
  through one `_layout` that checks its shape; the CLI reads the label before it saves, so a failure there writes
  nothing. Cost: the layout file is read twice.
- **`read_layout` requires `reviewed` to be a map holding `release` as text** (the brief says only "lacks
  `reviewed`"): the import's report prints `reviewed <release>`, so without it the line would print `None` or crash.
  `label` must be non-empty text for the same reason. `Folders` itself only requires `reviewed` to be a map, as the
  brief's `Folders("esde", {}, …)` tests need.
- **`check_against_scan` with a stored scan that lists no systems returns one problem**
  (`"<app>'s stored scan lists no systems, so it can't check the folders"`), not `[]`: the brief covers a frontend's
  scan and no scan; `--frontend retroarch` would otherwise pass unchecked. No scan still returns `[]`, as the brief says.
- **Refusal order in `read_layout`:** shape (JSON object, the three fields, their types), then the system set, then
  each entry's `rom_dirs`, then `Folders`' own checks (empty name, `/`), each as a `ScanError` naming the path.
- **The CLI prints a scan-check refusal itself** (a header line naming the frontend, then each problem indented), which
  is what `_folders`' `err` parameter is for; a layout refusal is a `ScanError` that `main` prints.
- **The parser's description** now says "apps, models and systems' folders"; scanning.md's matching first line is
  Task 8's.

## Progress
- 2026-11-08 23:06 CST: case set from the real layout (`/Users/andy/Projects/retro-emulation-library-copy/layouts/esde.json`,
  read-only): format 6, label `ES-DE`, `reviewed` = `{commits: {es-de/emulationstation-de: 50e4b60…}, release: v3.5.0}`,
  49 systems, every one with a one-element `rom_dirs`; entries hold `rom_dirs` and sometimes `bios_dirs`. ES-DE's
  stored scan has 195 systems, each named for its own `folder`.
- ~2026-11-08 23:10 CST: RED: tests written (17 in test_appdata, 18 in test_scan_cli, 1 in test_builtin_data);
  `uv run pytest tests/test_appdata.py tests/test_scan_cli.py tests/test_builtin_data.py -q -k folders`: 3 collection
  errors (`cannot import name 'FOLDERS_FORMAT'` / `'load_folders'`).
- ~2026-11-08 23:13 CST: GREEN for the unit and CLI tests: 34 passed with `-k folders`. The shipped-data test (its name
  says "folder", so `-k folders` skips it) failed until the import ran.
- ~2026-11-08 23:14 CST: `uv run reap-scan folders import …/layouts/esde.json` → `folders: imported 49 systems from …
  (ES-DE, reviewed v3.5.0)`; run again, the file's sha is the same. Checked against the shipped esde scan: every folder
  is a system. `--frontend retroarch` refuses (no systems). copy-library's `git status` is clean.
- ~2026-11-08 23:15 CST: full suite 1121 passed, 1 skipped on 3.13 and on `--isolated --python 3.11` (baseline 1085 + 36).
- 2026-11-08 23:16 CST: self-review: label read moved before `save_folders`; parser description updated.

## Open
- `reap/scan/folders.py`'s docstring links `docs/topics/scanning.md#the-folder-table`, the section Task 8 writes.

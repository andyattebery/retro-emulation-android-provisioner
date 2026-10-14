# impl-05 task 4: comparing a scan with the stored scan

## Status: Done
Started: 2026-10-14 15:55 CDT · Updated: 2026-10-14 16:05 CDT
Built (`63094e7`), then review round 1's two Minors fixed by ruling: changed values print as JSON, and
`reproduce` splits on LF only. 10 tests pass; whole suite 468 passed, 2 skipped on 3.13 and 3.11.

## Goal

Task 4 of impl-05, run as a subagent on branch `impl-05-app-scan`: `src/reap/scan/compare.py` (`Report`,
`compare` giving New / Gone / Changed / Broken with each item's `where`, `reproduce` giving the diff
between the stored text and what `accept` would write), `tests/test_scan_compare.py`, and the Modules row
in `docs/architecture.md`. Brief: `.superpowers/sdd/2026-10-13-impl-05-app-scan/task-4-brief.md`. Task 5
(the CLI) prints the `Report` and the `reproduce` diff.

## Decisions

- Code and tests were copied from the brief's code blocks by line range, not retyped, and `diff`ed
  against the brief afterwards: identical. `Report` counts keys in `keys`, not the Interfaces prose's
  `settings` (controller's naming note; the code and `Facts.keys` agree).
- scanning.md corrected in the same change, where the code contradicts it:
  - step 4 listed the place fields a Changed place names without `at_volume_root`; `_place_diff`
    compares every field of `place_json`, `at_volume_root` included. Added to the list.
  - step 4 said "each item in the report gives its path and line in the new scan", and "Running it"
    said New, Gone and Changed come "each with its file and line". A Gone (or Broken) item isn't in the
    new scan; its line names the stored scan's release (`(was in v1)`). Both now say New and Changed
    give the file and line, step 4 adds that a Gone item gives the stored scan's release.
- First round: `_key_diff`, the build line and the input line printed values with `str()` as the brief
  had them, reported as a concern. Superseded by the ruling below.
- Review ruling (controller): every changed value is printed with `_json`, so one rule covers every
  line. Why: with `str()`, a `""` -> `"x"` default printed `default  -> x` and a `None` -> `""` one
  `default None -> `, `values` and `Input` printed as Python reprs, and Task 5's CLI tests will pin the
  rendered lines, so a later fix would touch both tasks' tests. Now `default "1" -> "2"`,
  `default null -> ""`, `version: "1.0" -> "1.1"`, `build: target_sdk 30 -> 33`,
  `input: null -> {"autodetect": ..., "modifier": ...}`.
- `input_json(Input)` added to `reap.appdata`, and `dump_stored` uses it. Why: the ruling says a
  dataclass is printed through its JSON form from appdata, as places are with `place_json`; Input's form
  was written inline in `dump_stored`, so it now has one definition that both use. `dump_stored`'s
  output is unchanged (`test_appdata.py` passes).
- Review ruling: `reproduce` splits with `.split("\n")`, not `str.splitlines()`. Why: `splitlines`
  also splits on U+2028, U+2029 and U+0085, which `json.dumps(ensure_ascii=False)` leaves in the text,
  so a default `1<U+2028>2` and one `1<U+2029>2` gave the same lines and `reproduce` returned `[]`.
  `dump_stored` ends lines with LF only, so splitting on LF is exact.

## Progress

- 2026-10-14 15:56 CDT: `tests/test_scan_compare.py` from the brief. RED: collection error,
  `ModuleNotFoundError: No module named 'reap.scan.compare'`, as the brief expected.
- 2026-10-14 15:56 CDT: `src/reap/scan/compare.py` from the brief: 8 passed. Modules row for
  `scan/compare.py` added to architecture.md after `scan/apps/` (no layer-table change: `reap.scan` is
  already layer 3, and `compare` imports only `reap.appdata`).
- 2026-10-14 15:57 CDT: scanning.md corrections (see Decisions).
- 2026-10-14 15:58 CDT: whole suite 466 passed, 2 skipped on 3.13 and on 3.11 (`--isolated`, Python
  3.11.17); `-W error` on `test_scan_compare.py`, `test_architecture.py`, `test_docs_terms.py`: 12 passed.
- 2026-10-14 16:04 CDT: review round 1 received (Approved; two Minors fixed by ruling). Tests first:
  `default "1" -> "2"`, `version: "1.0" -> "1.1"`, a new test for `null -> ""` and an input change
  (`null -> {...}` with its `where`), and a new test that `reproduce` sees U+2028 vs U+2029 in a
  default. RED: 4 failed, each on the old output (`default 1 -> 2`, `version: 1.0 -> 1.1`,
  `default None ->  (...)`, and `reproduce` returning `[]`). GREEN: 10 passed;
  `test_scan_compare.py` + `test_appdata.py` 33 passed; whole suite 468 passed, 2 skipped on 3.13 and
  3.11.

## Open / blocked

- Not reached by any test through `compare`: a key's `type`, `values`, `label`, `secret` or `list`
  change (only `default` changes are tested; all go through the same `_key_diff` expression), a build
  `package` or `flavor` change (only `target_sdk`), an input change from one `Input` to another or to
  None (only None -> `Input`), and a place's fields other than `at`.

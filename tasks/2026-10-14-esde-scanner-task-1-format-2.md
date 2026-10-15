# esde-scanner task 1: stored scan format 2, RetroArch re-accepted

## Status: Done
Started: 2026-10-14 23:25 CDT · Updated: 2026-10-15 08:37 CDT
Format 2 built test-first, RetroArch re-accepted (2-line diff), whole suite 499 passed, 2 skipped on 3.13
and 3.11; committed on `esde-scanner`.

## Goal

Task 1 of the esde-scanner plan, run as a subagent on branch `esde-scanner`: widen the stored scan's
schema to `format` 2 in `reap.appdata` (systems, `saved`, `values_from`, `kept: grant`, scope `system`,
new formats and autodetect, `at_volume_root` removed), teach `reap.scan.compare` about systems, update
`docs/topics/scanning.md`, `docs/topics/writing.md` and `docs/architecture.md`, and re-accept RetroArch's
stored scan at the new format. Brief: the Task 1 section of `plans/2026-10-14-esde-scanner.md`, plus the
controller's six corrections in the dispatch.

## Decisions

- Code and tests are the brief's blocks, applied verbatim, with the controller's corrections 1–5 on top
  (format 1 pattern in `test_another_format_version_is_refused`; `test_scan_cli.py` committed; writing.md's
  three bullets replace the old two whole; Systems section and Changed line positions; "or once per system",
  "core, folder, game or system", architecture.md's "every key, place and system").
- The bold paragraph label "**Files per core, folder or game.**" in scanning.md is left as it was: no
  correction names it, though its sentence now also covers systems.
- Cosmetic only, beyond the brief: the module docstring and scanning.md's two new key bullets
  (`values_from`, `saved`) rewrapped to the files' width; the formats sentence rewrapped around the insert.
- `system_item` stays imported but unused in `tests/test_appdata.py`, as the brief's import list has it.

## Progress

- 2026-10-14 23:27 CDT: Step 1 tests written. Step 2 RED: `uv run pytest -q tests/test_appdata.py
  tests/test_scan_compare.py` gave 2 collection errors, `ImportError: cannot import name 'Command' from
  'reap.appdata'` for each file.
- 2026-10-14 23:29 CDT: Steps 3–4 in `appdata.py` and `compare.py`. Step 5 GREEN: `tests/test_appdata.py
  tests/test_scan_compare.py tests/test_scan_cli.py tests/test_scan_retroarch.py` 101 passed.
- 2026-10-14 23:30 CDT: Steps 6–7 (scanning.md items 1–14 plus correction 5, writing.md, architecture.md).
  Step 8: `tests/test_docs_terms.py tests/test_architecture.py` 4 passed.
- 2026-10-14 23:31 CDT: Step 9 (network). `uv run reap-scan apps accept retroarch`, exit 0:
  `retroarch: the stored scan can't be read, so it's replaced as if there were none: …/retroarch.scan.json:
  stored scan format 1, not 2; accept the app again` then `retroarch: accepted v1.22.2 (69a4f0e): 5541 keys
  in 17 places`. `uv run reap-scan apps scan retroarch --reviewed`, exit 0: `retroarch v1.22.2: reproduces
  the stored scan`. `git diff --stat`: `1 file changed, 2 insertions(+), 1 deletion(-)`, the `"format"` line
  and `"systems": null,` only. The mapping's `reviewed` line didn't change.
- 2026-10-14 23:32 CDT: Step 10: `uv run pytest -q` 499 passed, 2 skipped; `uv run --isolated --python 3.11
  pytest -q` 499 passed, 2 skipped (490 + 9).
- 2026-10-15 08:37 CDT: Task 3's docs commit `8f788dd` closed the check 15 item below (`devices.md` now
  covers a `kept: grant` place's fallback) and the label kept in Decisions (now "**Files per core, folder,
  game or system.**"). The `compare` item stays open: `compare.py:116` still reads `or {}`.

## Open / blocked

- `compare` reads `systems` as `stored.facts.systems or {}`, so a change between `null` and `{}` reports
  No change; `scan --reviewed` (`reproduce`, a text diff) still catches it. Brief's code, left as is.
- `docs/topics/devices.md` open check 15's "if it fails" column still says a privately moved place uses its
  marker alone; it doesn't mention `kept: grant`. Not in this task's edits. Closed by `8f788dd` (Progress).

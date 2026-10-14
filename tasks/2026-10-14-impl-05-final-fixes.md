# impl-05 final fixes: the whole-branch review's fix wave

## Status: Done
Started: 2026-10-14 16:57 CDT · Updated: 2026-10-14 17:00 CDT
All five fixes in one commit; whole suite 490 passed, 2 skipped on 3.13.16 and 3.11.17.

## Goal

One bounded fix wave on branch `impl-05-app-scan`, from the final whole-branch review: docs that contradict
the code (architecture.md, spec.md's status), the no-keys check for every scanner in `_run_scanner`,
settled terms in names (a Key is a key, a Setting is reap's own), and the missing "accept again" assertion.
No design changes. Report: `.superpowers/sdd/2026-10-13-impl-05-app-scan/final-fix-report.md`.

## Decisions

- **The no-keys check goes after the scanner returns, outside the `ValueError` catch.** `_run_scanner` is
  the one place every scan passes through (`scan`, `scan --reviewed`, `accept`), so the scanning.md rule
  holds for any scanner. RetroArch's own `no keys found` check stays: it fires earlier, naming the file.
  Message: `<app>'s scanner found no keys`.
- **The test accepts first, then scans with a keyless scanner.** Without a stored scan the old code
  printed "0 keys ... Accept to store them." (exit 0); with one, it reported every key Gone (exit 0). The
  second is the failure the rule exists to stop, so the test asserts `Gone` isn't in the output, like
  `test_a_missing_file_is_a_scanner_problem_not_everything_gone`. `run()` gained `scanner=FAKE`.
- **Fix 5's assertion is the whole sentence** ("not exactly what accept writes, so it was edited by hand;
  accept the app again"), so dropping the instruction fails the test (checked by mutating the message).
- **Renames, judged sites.** Also renamed `test_a_config_with_no_settings_is_a_scanner_problem` (it
  asserts "no keys found"). Kept: `Mapping.settings` and the mapping's `settings:` (reap's Settings);
  `settings.txt`/`scan_settings_txt` in test_scan_cli.py (a made-up app's file name, like Cemu's
  `settings.xml`); `_SETTING`, `_ANY_SETTING`, `test_a_setting_line_...` and the C fixture text
  (RetroArch's own `SETTING_` lines and source). Single-letter `s` for Key objects (appdata.py:231, 375,
  460; compare.py:88, 93, 94; test_scan_retroarch.py `by_key`) left: not a word.
- **architecture.md:** the appdata row's "writes" names both writers and that they're for `accept`; the
  three new seam rows follow the table's "seam | in code | in tests" shape; the revision-2 "New testing
  seams" bullet said "made-up git trees for the scanners", which is not what was built (scanners read
  made-up trees through `read`; the git cache uses a local repository), so it now says both and points
  at the table.
## Progress

- 2026-10-14 16:57 CDT: read the brief's files; grepped `setting` across `src/reap/appdata.py`,
  `src/reap/scan/`, `tests/test_scan_*.py`, `tests/test_appdata.py`.

- 2026-10-14 16:58 CDT: fix 3 RED: `test_a_scan_with_no_keys_is_a_scanner_problem_not_everything_gone`
  failed `assert 0 == 1` (test_scan_cli.py:172). Added the check in `_run_scanner`: 17 passed.
- 2026-10-14 16:58 CDT: fix 5: the assertion passes; with "; accept the app again" cut from appdata.py's
  message (scratch copy, restored) it fails.
- 2026-10-14 16:59 CDT: fix 4 renames; no duplicate test names in the touched files; re-grepped `setting`.
- 2026-10-14 17:00 CDT: fixes 1 and 2 in architecture.md and spec.md.
- 2026-10-14 17:00 CDT: `uv run pytest -q`: 490 passed, 2 skipped (3.13.16); `uv run --isolated --python
  3.11 pytest -q`: 490 passed, 2 skipped (3.11.17). `test_docs_terms` and `test_architecture` pass.

## Open / blocked

- None from this wave. The scan of a keyless app under `--reviewed` or `accept` now stops with
  `reap-scan: error: <app>'s scanner found no keys` (the ScanError isn't caught there, as before for
  other scanner problems in those paths); only `scan` shows it as a Scanner problem section.

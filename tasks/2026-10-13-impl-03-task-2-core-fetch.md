# impl-03 Task 2: downloading and checking a core

## Status: Done
Started: 2026-10-13 12:50 CDT · Updated: 2026-10-13 13:01 CDT
Implemented with rulings 1 and 2, 7 tests pass, whole suite green on 3.13 and 3.11; committed on the
branch. Two filesystem edge cases still escape as raw `OSError`s (Open), left to the controller.

## Goal

Task 2 of `plans/2026-10-12-impl-03-retroarch-cores.md`, run as a subagent on branch
`impl-03-retroarch-cores`. Adds `reap.cores.fetch.fetch_core(http, cache_dir, abi, build_id, crc) -> Path`:
download `<build>_libretro_android.so.zip` from the buildbot, unpack its one `.so`, check its CRC32
against the index's, and cache it as `cache_dir/<build>-<crc>.so`. Every failure is a `ReapError`
(`NetError` or `CoreError`) and leaves no file behind; Task 5 counts on that with `except ReapError`.
Tests in `tests/test_core_fetch.py`.

Requirements: `.superpowers/sdd/2026-10-12-impl-03-retroarch-cores/task-2-brief.md` (code and tests
verbatim), plus the controller's two rulings (below). Mechanism: `docs/topics/retroarch.md#index-and-crc`.

## Decisions

- **Ruling 1 (controller):** everything zipfile raises becomes a `CoreError`. The brief's catch
  (`BadZipFile`, `OSError`, `zlib.error`, `EOFError`) lets `NotImplementedError` (unknown compression
  method) and `RuntimeError` (encrypted entry) escape; the pre-flight (finding F3) saw a raw
  `NotImplementedError` end a whole `reap apply` with a traceback. Same fix as `inspect_apk`
  (`src/reap/apk/inspect.py`): only the zipfile work runs inside `except Exception`; the
  "expected one .so" check sits outside it so its message isn't rewrapped. A 4th parametrized case,
  `unknown-method`, covers it: 7 tests, not the brief's 6.
- **Ruling 2 (controller):** `docs/topics/retroarch.md:46` said a CRC mismatch "deletes the cached zip".
  No zip is cached (install.md's cache layout keeps only checked `.so` files; the zip is a `.part` that
  is always removed). Reworded to "reap discards the download, caches nothing for that core, and that
  core fails."

## Progress

- ~2026-10-13 12:50 CDT: baseline `uv run pytest -q`: 318 passed, 2 skipped.
- ~2026-10-13 12:52 CDT: tests written (the brief's, plus the `unknown-method` case built by a local
  `zip_with_method`). RED: `uv run pytest tests/test_core_fetch.py -v` fails at collection with
  `ModuleNotFoundError: No module named 'reap.cores.fetch'`, as the brief expects.
- 2026-10-13 12:53 CDT: the brief's `fetch.py` verbatim (compared with the brief's code block:
  identical). RED for ruling 1: 6 passed, 1 failed, `unknown-method`, with a raw
  `NotImplementedError: That compression method is not supported` from `bundle.read(names[0])`.
- 2026-10-13 12:53 CDT: catch widened per ruling 1. GREEN: 7 passed.
- ~2026-10-13 12:55 CDT: throwaway probe (scratch only), 3.13.16 and 3.11.17, same results: two `.so`
  and no `.so` give "expected one .so in the zip, found 2/0" (not rewrapped); unknown method,
  encrypted entry, corrupt deflate stream and an HTML page give "the download could not be unpacked
  (...)"; short body and HTTP 404 give `NetError`; none leaves a file. A cache folder that doesn't
  exist yet is created by `Http.download`. Two raw exceptions remain, both outside the rulings (see
  Open).
- ~2026-10-13 12:55 CDT: `docs/topics/retroarch.md:46` reworded per ruling 2 (re-wrapped to the doc's
  width). Whole suite: `uv run pytest -q` 325 passed, 2 skipped; `uv run --isolated --python 3.11
  pytest -q` 325 passed, 2 skipped (318 + 7).
- 2026-10-13 12:56 CDT: self-review of the diff (the test file differs from the brief's only by the
  ruling's helper and case; `fetch.py` only by the catch). Committed on the branch with this file as
  `feat: download and CRC-check cores`. Report for the controller:
  `.superpowers/sdd/2026-10-12-impl-03-retroarch-cores/task-2-report.md`.
- ~2026-10-13 12:58 CDT: live check (scratch only), because the tests' zips are stored, not deflated.
  `IndexCache` read the arm64-v8a index (243 entries), and `fetch_core` fetched `2048`. The result: a
  76,264-byte ELF `.so`, CRC `2c8a2e1e`, equal to the index's. Afterwards the folder held only
  `2048-2c8a2e1e.so`. Both suites re-run on the committed state, 325 passed and 2 skipped on each.
- 2026-10-13 13:01 CDT: the live `2048` zip holds one entry, `2048_libretro_android.so`, deflated
  (method 8, 33,397 -> 76,264 bytes). Only that one zip was checked. These two entries were folded into
  the same commit.

## Open / blocked

- **Two filesystem cases still escape as raw `OSError`s** (verified on 3.13.16 and 3.11.17, not
  fixed: outside the brief and the rulings; left to the controller):
  - a file where the cache folder should be: `Http.download`'s mkdir fails and becomes a `CoreError`,
    but the `finally`'s `archive.unlink(missing_ok=True)` then raises `NotADirectoryError` (ENOTDIR
    isn't "missing"), which replaces it;
  - a cache folder without search permission (mode 000): `dest.exists()`, before the `try`, raises
    `PermissionError`.
  `ApkCache.fetch` has the same `finally` pattern.
- `test_zip_must_hold_exactly_one_so` matches with `re.search`, so it would also pass if the count
  error were rewrapped as "could not be unpacked (... expected one .so ...)". The structure (the check
  after the `try`) is what keeps it unwrapped; the probe above shows the message. Test left as the
  brief has it.

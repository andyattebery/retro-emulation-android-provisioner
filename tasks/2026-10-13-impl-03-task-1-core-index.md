# impl-03 Task 1: the buildbot core index and build choice

## Status: Done
Started: 2026-10-13 12:31 CDT · Updated: 2026-10-13 12:36 CDT
Implemented with ruling F4, 8 tests pass, whole suite green on 3.13 and 3.11; committed on the branch.

## Goal

Task 1 of `plans/2026-10-12-impl-03-retroarch-cores.md`, run as a subagent on branch
`impl-03-retroarch-cores`. Creates the `reap.cores` package (layer 5) with `cores/index.py`:
`BUILDBOT`, `SUFFIX`, `parse_index`, `core_url`, `IndexCache`, `choose_build`; adds `CoreError` to
`reap.errors`; tests in `tests/test_core_index.py`.

Requirements: `.superpowers/sdd/2026-10-12-impl-03-retroarch-cores/task-1-brief.md` (code and tests
verbatim), plus the controller's ruling F4 (below). Mechanism: `docs/topics/retroarch.md#index-and-crc`,
`#build-choice`.

## Decisions

- **Ruling F4 (controller):** `parse_index` takes a line only when it has exactly 3 whitespace-separated
  fields and the CRC field is exactly 8 hex digits, either case, stored lowercased. *Why:* nginx's
  standard 502 page, served as a 200 by a proxy or captive portal, has two 3-word lines, so the brief's
  parser returns two bogus entries, `IndexCache`'s "lists no cores" guard never fires, and every core
  would show "no Android build". No file-name suffix check: one live index line is
  `azahar_libretro.so.zip`.
- The no-entries test is parametrized over the brief's error page and nginx's 502 page, so the file
  has 8 tests, not 7.
- The filter is a module-level compiled pattern, `_CRC32 = re.compile(r"[0-9a-fA-F]{8}")`, used with
  `fullmatch`. *Why:* that is how the codebase keeps its patterns (`device/facts.py`, `device/adb.py`,
  `config/validate.py`). `[0-9a-fA-F]` is ASCII only, so no other Unicode digit passes.

## Progress

- 2026-10-13 12:31 CDT: tests written (brief's 7, with the no-entries test parametrized per F4). RED:
  `uv run pytest tests/test_core_index.py -v` fails at collection with
  `ModuleNotFoundError: No module named 'reap.cores'`, as expected.
- 2026-10-13 12:32 CDT: `CoreError`, the empty `cores/__init__.py` and the brief's `cores/index.py`
  verbatim (diffed against the brief: identical). 7 passed, 1 failed: the nginx-502 case,
  `DID NOT RAISE CoreError`. The brief's `parse_index` turns that page into
  `{'Gateway</title></head>': 'bad', 'Gateway</h1></center>': 'bad'}`, so the guard can't fire. This is
  the check F4 asks for before the filter goes in.
- ~2026-10-13 12:33 CDT: F4 filter added. GREEN: 8 passed.
- ~2026-10-13 12:33 CDT: re-checked F4's "every live line passes" claim instead of inheriting it. The live
  `arm64-v8a/.index-extended`, fetched today: 243 lines, all 3 fields, all CRCs 8 lowercase hex digits,
  no duplicate names, one name without the `_libretro_android.so.zip` suffix (`azahar_libretro.so.zip`).
  The filtered `parse_index` equals the brief's on it (243 entries). `choose_build` finds a build for all
  24 default cores (`src/reap/data/defaults.yaml`) at GLES 3 and at GLES 2; `mupen64plus_next` takes
  `_gles3` at 3 and `_gles2` at 2.
- ~2026-10-13 12:34 CDT: whole suite `uv run pytest -q` 318 passed, 2 skipped (3.13.16);
  `uv run --isolated --python 3.11 pytest -q` 318 passed, 2 skipped (3.11.17). Baseline was 310 + 2.
- 2026-10-13 12:35 CDT: self-review of the diff. Fixed: the comment said an error page "has" 3-word
  lines (the brief's page has none), now "can have"; the first test id was "html" (both pages are HTML),
  now "no-3-word-line". Tests and both suites re-run green. Committed on the branch with this file as
  `feat: buildbot core index and build choice`. Report for the controller:
  `.superpowers/sdd/2026-10-12-impl-03-retroarch-cores/task-1-report.md`.

## Open / blocked

- `docs/topics/retroarch.md#index-and-crc` doesn't say what happens when the index can't be fetched or
  lists no cores ("could not read the core index for <abi>"). Ruling F2 puts the routing rule in
  `docs/architecture.md` in Task 5. Left to the controller; no doc change in Task 1 (outside the brief).
- No test covers `IndexCache`'s fetch-failure branch (`NetError` -> `CoreError`), here or in the
  Task 2-5 briefs. Checked by hand at 12:36 CDT with a throwaway script: HTTP 502 and 404 each give
  `could not read the core index for arm64-v8a: <url>: HTTP 502` (or 404), and a failure isn't
  cached, so the next call fetches again. Not added as a test: ruling F4 fixes the file at 8 tests.
  Left to the controller.

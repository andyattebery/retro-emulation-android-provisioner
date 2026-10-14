# impl-03 follow-up 2: the pack and signer caches fail cleanly too

## Status: Done
Started: 2026-10-13 21:58 CDT · Updated: 2026-10-13 22:25 CDT
Both items committed (ac890d7, 248b86b) and approved in review; fix round 1 committed (9235f37 and the
pinned-version test with this file). Whole suite 373 passed, 2 skipped on 3.13 and 3.11.

## Goal

`.superpowers/sdd/2026-10-12-impl-03-retroarch-cores/followup2-brief.md`, run as a subagent on branch
`impl-03-retroarch-cores` (head 746e617). Working rules: `implementer-rules.md` in the same folder.
Report: `followup2-report.md` in the same folder.

1. `fetch_pack` (`src/reap/pack/fetch.py`): every `OSError` from the cache folder (the two cache-hit
   checks, the two cached reads, the write) becomes `CacheError("the pack cache can't be read or written
   (…)")`. `plan_device` already catches `ReapError` before the steps, so that device stops and the run
   goes on.
2. `InstalledSigners.__call__` (`src/reap/install/plan.py`): the folder creation and the record write
   turn an `OSError` into `CacheError("<package>: the signer cache can't be read or written (…)")`. The
   apps step catches `ReapError` per app, so that app fails.
3. `docs/topics/install.md` Errors: the cache row covers all four folders under `var/cache/`.

One commit per item, staged by path.

## Decisions

- **Item 1, wrap only the cache operations, not the whole of `fetch_pack`.** `fetch_core` and
  `ApkCache.fetch` use one broad `try`, but there the download writes into the cache folder. In
  `fetch_pack` the network calls (`get_json`, `get`) touch no file, so precise wraps keep the brief's "network
  and data errors keep their types" true by construction rather than by `Http` never leaking an `OSError`.
- **Item 1, one helper `_read_cached` for both cache-hit checks and both reads** (they were the same two
  lines twice), plus a `try` around the `_write_atomic` call. `_write_atomic` itself is unchanged: with its
  `mkdir` inside its own `try`, a failed `mkdir` would run the cleanup `unlink` in a folder that isn't
  there, and the `unlink`'s own error would replace the real one. The error text comes from
  `_cache_error`, next to `_unreadable`, which builds the module's `ResolveError` the same way.
- **Item 1, one test case beyond the brief's two:** `a-folder-in-place-of-the-pack-file`. The brief's
  What names the cached reads (`read_bytes()`), and its (a) and (b) never reach them: with a file in place,
  `exists()` returns False (ENOTDIR is ignored) and the write's `mkdir` fails; at mode 000, `exists()`
  raises. Mutations confirmed each wrap is caught by a test (see Progress).
- **Item 1, the docs row for the pack goes in item 1's commit, and the signer half in item 2's**, so the
  Errors table is true at each commit. A second row for the pack, as the brief allows: its effect (the
  device stops) differs from the APK/core row's (that app or core fails).
- **Item 1, the mode-000 test case also serves the pack asset.** On Python 3.14, `exists()` returns False
  on a mode-000 folder instead of raising, and the call reaches the write; `FakeWeb` fails on a URL it
  doesn't know, so without the asset that case would end in an `AssertionError` there.
- **Item 2, two small `try` blocks (folder creation, record write) sharing `_cache_error(package, exc)`**,
  not one `try` around the pull too. The pull's own `except OSError` turns its errors into `ApkError`, and
  nesting it inside a `CacheError` `try` would make the reader work out which handler wins.
- **Item 2, one test case beyond the brief's one:** `a-folder-in-place-of-the-record`, so the record write's
  wrap is tested too (the pull works, then `write_json_atomic`'s `os.replace` fails). The brief's case
  fails at the folder creation, before the write.
- **Item 2, the Errors row keeps the brief's statement for the signer folder and adds one exception:** a
  signer folder that exists but can't be written. *Why:* there, as the brief says, the `adb pull` into it
  fails first, and a failed pull is a `DeviceError` (`device/adb.py` `_check`), which the apps step
  re-raises (`install/step.py:175`) and the pipeline turns into "planning stopped" for the whole device.
  The brief's row alone would claim "that app fails" for the case the brief calls most plausible (a
  root-owned folder after `sudo reap`), whenever a record is missing. Not verified on a device: it rests on
  the brief's premise and on `_check` raising for any non-zero adb exit. `FakeDevice.pull` writes with
  Python, so a test with the fake would show an `ApkError` (app fails) instead; that is why it isn't tested.

## Progress

- 2026-10-13 21:58 CDT: read `implementer-rules.md`, `followup2-brief.md`, `docs/spec.md`,
  `docs/architecture.md`, `docs/topics/install.md`, the touched modules (`pack/fetch.py`,
  `install/plan.py`, `install/step.py`, `pipeline.py`, `net.py`, `errors.py`, `state.py`), 47d6b11's diff
  and their tests. Baseline `uv run pytest -q`: 364 passed, 2 skipped.
- 2026-10-13 22:02 CDT: item 1 done.
  - RED (4 failed), against 746e617's `fetch.py`: `[a-file-in-its-place]` raw `NotADirectoryError` from
    `_write_atomic`'s `mkdir` of `packs/v7.19.0`; `[mode-000]` raw `PermissionError` from `exists()`'s stat
    of `packs/v7.19.0/standard.json`; `[a-folder-in-place-of-the-pack-file]` raw `IsADirectoryError` from
    `read_bytes()`; the `reap plan` test the same `NotADirectoryError` out of `cli.main`.
  - GREEN: 59 passed in `test_pack_fetch.py` + `test_plan_apply_commands.py` + `test_pipeline.py`.
  - Mutations, each restored from a scratch copy (`cmp` identical): the write unwrapped fails
    `[a-file-in-its-place]` and the `reap plan` test; the reads unwrapped fail `[mode-000]` and
    `[a-folder-in-place-of-the-pack-file]`.
  - Probe through `cli.main` (scratch script, not committed): `reap plan --all` with two devices prints the
    problem line for each device and exits 1; `reap pack` prints `reap: error: the pack cache can't be read
    or written (…)` and exits 1.
  - Whole suite 368 passed, 2 skipped on 3.13 and 3.11 (`--isolated`, checked it runs 3.11.17).
    Committed ac890d7 `fix: a broken pack cache stops the device, not the run`.
- 2026-10-13 22:07 CDT: item 2 done.
  - RED (2 failed), against 746e617's `plan.py`: `[a-file-in-its-place]` raw `FileExistsError` from
    `self._dir.mkdir`; `[a-folder-in-place-of-the-record]` raw `IsADirectoryError` from
    `write_json_atomic`'s `os.replace` (`state.py:23`).
  - GREEN: 54 passed in `test_app_plan.py` + `test_plan_apply_commands.py` + `test_apps_plan.py`.
  - Mutations: the first pass gave a wrong result for the second signer mutation (it failed the same case
    as the first). Both mutations remove byte-identical lines, so the two files had the same size and
    mtime second, and Python reused the first one's `.pyc`. Re-run with `__pycache__` deleted before each
    run: folder creation unwrapped fails `[a-file-in-its-place]`; record write unwrapped fails
    `[a-folder-in-place-of-the-record]`. Item 1's two mutations re-run the same way, same results as
    before. Both files restored (`cmp` identical to the good copies).
  - Probe through `cli.main` (scratch script, not committed), ppsspp an upgrade so the signer check runs:
    with a file in place of `var/cache/signers` or `var/cache/signers/THOR0001`, `reap plan` prints
    `problem ppsspp: org.ppsspp.ppsspp: the signer cache can't be read or written (…)`, still plans
    obtainium's install and grant, pulls nothing, and exits 1.
  - Errors row: the signer folder joins the APK/core row, with the exception sentence (see Decisions).
  - Whole suite 370 passed, 2 skipped on 3.13, on 3.11 (`--isolated`) and on 3.13 with `-W error`; the
    skips are the two live tests. Committed with this file as `fix: a broken signer cache fails the app,
    not the run`.
- 2026-10-13 22:25 CDT: fix round 1 done. The review approved both items, and the controller ruled to fix
  its two Minor findings.
  - The signer exception sentence named "a signer folder", which can be read as `var/cache/signers/`
    itself. When that folder can't be written and the device's folder doesn't exist, the folder creation
    fails and only the app fails. "An `adb` failure stops the device" was also broader than the code:
    `adb install` returns an `InstallResult` without `_check` (`device/adb.py:134-137`), and a failed
    grant fails only that grant (`install/step.py:241`). Both checked in the code before the edit.
    install.md now has the reviewer's wording: "the device's own signer folder (`var/cache/signers/<serial>/`)
    when it exists but can't be written: … a failed pull stops the device, as a lost device does".
    Committed 9235f37 `docs: the signer cache exception names the device's own folder`.
  - The pinned-version cache-hit site (`pack/fetch.py:70-72`) had no test: every broken-cache case
    called `fetch_pack` with `"latest"`. The test now also runs with `"v7.19.0"`, through a stacked
    `version` parametrize, and `FakeWeb` serves `releases/tags/v7.19.0`. That gives six cases. The pair
    the review asked for is `[mode-000-v7.19.0]` and `[a-folder-in-place-of-the-pack-file-v7.19.0]`;
    `[a-file-in-its-place-v7.19.0]` comes with the stacking. With the raw `exists()`/`read_bytes()` put
    back at :70-72 (`__pycache__` cleared), exactly those two fail, with a raw `PermissionError` and a raw
    `IsADirectoryError`. With the wrap restored (src matches HEAD), all six pass.
  - `uv run pytest tests/test_pack_fetch.py -v`: 25 passed. Whole suite 373 passed, 2 skipped on 3.13,
    on 3.11 (`--isolated`) and on 3.13 with `-W error`. Committed with this file as `test: a broken pack
    cache with a pinned version`.

## Open / blocked

- None. The exception sentence that was open here was kept, at the controller's ruling, with the
  reviewer's narrower wording.

# impl-04 task 1: the Obtainium link, and sending it

## Status: Done
Started: 2026-10-13 23:28 CDT · Updated: 2026-10-13 23:31 CDT
Link and send built test-first and committed on the branch; whole suite 378 passed, 2 skipped on 3.13
and 3.11 (baseline 373 + the 5 new tests).

## Goal

Task 1 of impl-04, run as a subagent on branch `impl-04-obtainium`: `Pack.published` (the pack's
`apps` list as published), `reap.obtainium.link.pack_link` and `send`, and their tests. Brief:
`.superpowers/sdd/2026-10-12-impl-04-obtainium/task-1-brief.md`. Task 2 wires `send` into a step.

## Decisions

- Controller ruling: the staged script line ends with ` 2>&1`. `AdbDevice.shell` returns only stdout
  when the exit code is 0 (`src/reap/device/adb.py`), and `am` may print its `Error` line on stderr.
  `docs/topics/obtainium.md` "How it is sent" steps 2 and 3 say so.
- `docs/topics/devices.md` (results, check 6) still shows the script line without ` 2>&1`. Left as is:
  it records what check 6 ran on the device, not what reap runs.
- `reap.obtainium.link` has its own `STAGING` constant, the same path as `reap.cores.sideload.STAGING`.
  It can't import it: both packages are layer 5, and same-layer imports are refused.
- `Pack.published` is `compare=False, repr=False`: the whole `apps` list would otherwise dominate a
  `Pack`'s repr and make equality depend on raw JSON that `entries` already reflects.

## Progress

- 2026-10-13 23:28 CDT: wrote `tests/test_obtainium_link.py` (5 tests, the ruling's bytes in
  `test_send_runs_a_staged_script_then_deletes_it`). RED: collection error,
  `ModuleNotFoundError: No module named 'reap.obtainium'`.
- 2026-10-13 23:29 CDT: `Pack.published`, `src/reap/obtainium/__init__.py`, `src/reap/obtainium/link.py`
  as the brief gives them, plus ` 2>&1`. GREEN: `tests/test_obtainium_link.py tests/test_pack_model.py`
  16 passed. Doc steps 2 and 3 edited.
- 2026-10-13 23:30 CDT: whole suite 378 passed, 2 skipped on 3.13 and on 3.11 (`--isolated`).

## Open / blocked

- Whether `am start` prints its `Error` line on stderr on the target models isn't shown on a device;
  ` 2>&1` makes the check work either way.

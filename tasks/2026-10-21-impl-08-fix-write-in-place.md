# impl-08 fix: the file route writes into the app's file, keeping its owner

## Status: Done
Started: 2026-10-21 17:18 CDT · Updated: 2026-10-21 17:25 CDT
`rewrite` copies into the file; docs, check 13's result and the backlog updated; 1071 passed, 1 skipped on 3.13
and 3.11; committed on `impl-08-settings-step`. The rewrite half of check 13 waits on the Nova.

## Goal

On the Nova (Android 13), `apply`'s push-then-`mv -f` replaced RetroArch's `retroarch.cfg` (RetroArch's uid,
mode 660) with a file owned by the adb shell user (uid 2000, mode 644, group 1078). RetroArch read it but couldn't
write it back on a normal quit. Write into the existing file instead (`cp -f` keeps the destination's inode,
owner and mode), remove the temporary copy, and record check 13's result.

## Decisions

- **No `mv` path for a missing file.** `rewrite` reads the file first (`dev.read(file.path)`, line 97), so a
  missing file raises MissingFile before any write, and `_write_files` skips a file that isn't present before it
  calls `_write`. The file is always there at the copy; a comment says so.
- **`cp -f`, then `rm -f`, then the read-back,** as asked. A refused or lost `cp` leaves `<file>.reap-tmp` on the
  device, as a failed `mv` did; no `finally` rm, which would mask the first error when adb has lost the device
  (the backlog's impl-04 line about `rm -f` in a `finally`).
- **The fake pins "written in place" with `FakeDevice.deleted`.** The fake can't model ownership, and before this
  change its `mv -f` and a `cp -f` looked the same in `remote_files` (dict assignment keeps the entry). Now `mv -f`
  drops the destination's entry first and records it in `deleted` (a rename replaces the file: on a device, a new
  file with the mover's owner), `rm -f` records what it removes, and `cp -f` writes into the entry. The apply test
  asserts `deleted == [<cfg>.reap-tmp]`: the cfg was never removed or replaced.
- **spec.md unchanged.** Feature 14 says "`apply` closes the app, writes only those keys, and reads the file
  back", and feature 10 "deletes no file on the device except its own staged copies": both still true. The
  mechanism lives in writing.md.

## Progress

- 2026-10-21 17:22 CDT: RED: `tests/fakes.py` handles `cp -f` and `rm -f` (and records `deleted`); five tests in
  `tests/test_settings_step.py` expect `cp -f` + `rm -f` (apply order, folder before the copy, the two read-back
  tests now patch `cp -f`, the lost-device test patches `cp -f`); `tests/test_adb.py`'s fake test covers cp and rm.
  `pytest tests/test_settings_step.py tests/test_adb.py`: 5 failed (each on the `mv` the code still sent), 51 passed.
- 2026-10-21 17:22 CDT: GREEN: `rewrite` sends `cp -f <tmp> <file>` then `rm -f <tmp>`, both quoted. Same run:
  56 passed.
- 2026-10-21 17:25 CDT: docs: writing.md "The file route" step 5.4 and "Safety" (copy into the file, remove the
  copy, the file keeps the app's owner and mode, the app closed); devices.md check 13 reworded from "replaced" to
  "wrote", with the owner and time as what to look for, and its Results row (passed for reading; failed for the
  rewrite with push-then-mv, the Nova, Android 13, 2026-10-21; fixed by copying into the file; the rewrite half to
  be checked again); architecture.md's `settings/files.py` row and the devices seam's fake commands. install.md's
  safety rule names only the `<file>.reap-tmp` copies, not the move: unchanged. Backlog: one line under "Waits on
  the user" for the re-check, and the 2026-10-12 device-checks line no longer lists 13 as having no result. No line
  mentioned `mv` or the ownership risk before.
- 2026-10-21 17:25 CDT: `uv run pytest -q`: 1071 passed, 1 skipped; `uv run --isolated --python 3.11 pytest -q`:
  1071 passed, 1 skipped (the baseline count: tests changed, none added).

## Open / blocked

- Check 13's rewrite half on the Nova after this fix: RetroArch quits normally, the cfg's time changes, its owner
  stays RetroArch's. On the backlog (2026-10-21 impl-08 device step line). If the owner changes, `cp -f` fell back
  to removing a destination it couldn't open for writing (toybox and GNU `-f`), and plain `cp` (which would fail
  the file instead) or a shell redirect is the next thing to try.
- A refused `rm -f` after a `cp -f` that landed fails the file with the rm's error, although the content was
  written. Parked on the backlog ("Anyone, when passing", fix-write-in-place line).

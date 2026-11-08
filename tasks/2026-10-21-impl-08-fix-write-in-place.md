# impl-08 fix: the file route writes into the app's file, keeping its owner

## Status: Done
Started: 2026-10-21 17:18 CDT · Updated: 2026-10-21 17:37 CDT
`rewrite` copies into the file with plain `cp` (no `-f`, by the coordinator's ruling); docs, check 13's result and
the backlog updated; committed on `impl-08-settings-step`. The rewrite half of check 13 waits on the Nova.

## Goal

On the Nova (Android 13), `apply`'s push-then-`mv -f` replaced RetroArch's `retroarch.cfg` (RetroArch's uid,
mode 660) with a file owned by the adb shell user (uid 2000, mode 644, group 1078). RetroArch read it but couldn't
write it back on a normal quit. Write into the existing file instead (`cp` keeps the destination's inode,
owner and mode), remove the temporary copy, and record check 13's result.

## Decisions

- **No `mv` path for a missing file.** `rewrite` reads the file first (`dev.read(file.path)`, line 97), so a
  missing file raises MissingFile before any write, and `_write_files` skips a file that isn't present before it
  calls `_write`. The file is always there at the copy; a comment says so.
- **`cp`, then `rm -f`, then the read-back.** A refused or lost `cp` leaves `<file>.reap-tmp` on the device, as a
  failed `mv` did; no `finally` rm, which would mask the first error when adb has lost the device (the backlog's
  impl-04 line about `rm -f` in a `finally`).
- **Plain `cp`, not `cp -f` (rejected; the coordinator's ruling, 17:28).** The brief asked for `cp -f`, and it
  shipped first that way (e3a8a4f). But `-f` in toybox and GNU cp removes a destination it can't open for writing and
  makes a new one, which would be the shell user's again: the defect back, with the bytes reading back fine. Plain
  `cp` fails that file instead, visibly. The fake refuses `cp -f`, so it can't creep back.
- **The fake allows no removal but reap's own copies (the review's round, 17:37).** The fake can't model
  ownership. First the fake modelled `mv -f` as replacing the destination and recorded it in `deleted`; the review
  dropped `mv -f` from the fake altogether (`src/` never sends it), and restricted `rm -f` to a path ending
  `.reap-tmp`. So any `mv`, `cp -f` or other `rm` is an unexpected command in every test that doesn't register its
  own handler for it (the Obtainium and core tests do, for their own `rm -f`; three step tests script `cp `), so
  "deletes nothing but its temporary copies" is enforced wherever `rewrite` runs. `deleted` lists the copies removed; the apply test asserts
  `deleted == [<cfg>.reap-tmp]`. The other `rm -f` senders (the Obtainium script, the staged core) register their
  own handlers (`tests/fakeretroarch.py:41`, `test_obtainium_link.py:31`, `test_obtainium_commands.py:46`,
  `test_plan_apply_commands.py:52`); the suite passing confirms it.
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
  1071 passed, 1 skipped (the baseline count: tests changed, none added). Committed as e3a8a4f.
- 2026-10-21 17:28 CDT: the coordinator ruled on the `-f` concern: plain `cp`. RED: the fake handles `cp <a> <b>`
  only (a `cp -f` is an unexpected command, asserted in `tests/test_adb.py`); the settings tests expect and patch
  `cp `. `pytest tests/test_settings_step.py tests/test_adb.py`: 14 failed (each on the `cp -f` the code still
  sent), 42 passed. GREEN: `rewrite` sends `cp <tmp> <file>`, with a comment on why no `-f`: 56 passed. Docs:
  architecture.md's fake commands; writing.md 5.4 adds "a file reap can't write into fails, and is never replaced".
  Backlog: the re-check line names `cp` and says `apply` must write the cfg with no failure; the rm line says `cp`.
  Committed as ce6e9c3.
- 2026-10-21 17:37 CDT: the review's five minors. (1) devices.md check 13's how and its Results row, and the
  backlog's re-check line, name the mode (stays 660) and a second `apply` writing with no failure. (2) writing.md
  5.4 limits the shell-owner fact to a file in an app's `Android/data` folder, RetroArch's cfg on the Nova; shared
  storage not checked. (3) the fake's `mv -f` handling is gone, with its docstring mention and architecture.md's;
  `test_adb.py` asserts `mv -f` is refused. (4) the fake's `rm -f` takes only a `.reap-tmp` path; `test_adb.py`
  asserts `rm -f /sdcard/a/x.cfg` is refused. (5) new
  `test_a_refused_copy_fails_that_file_leaves_it_as_it_was_and_the_next_app_is_written`: the cfg's `cp` refused,
  then `true`, no `rm -f`, the cfg's bytes unchanged, its `.reap-tmp` left, PPSSPP's `controls.ini` written. The
  PPSSPP bench moved into `with_ppsspp`, shared with the refused-push test. It passed on its first run: it pins
  what the code already did. `pytest tests/test_settings_step.py tests/test_adb.py`: 57 passed. Full suite: 1072
  passed, 1 skipped on 3.13 and on `--isolated --python 3.11`.

## Open / blocked

- Check 13's rewrite half on the Nova after this fix: `apply` writes the cfg with no failure (plain `cp` fails a
  file the shell user can't open for writing), RetroArch quits normally, the cfg's time changes, its owner stays
  RetroArch's and its mode 660, and a second `apply` writes with no failure. On the backlog (2026-10-21 impl-08
  device step line).
- A refused `rm -f` after a `cp` that landed fails the file with the rm's error, although the content was
  written. Parked on the backlog ("Anyone, when passing", fix-write-in-place line).

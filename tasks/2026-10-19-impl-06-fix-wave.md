# impl-06 fix wave: the whole-branch review's findings in the probe session, its CLI and docs

## Status: Done
Started: 2026-10-19 13:32 CDT · Updated: 2026-10-19 13:45 CDT
Every brief item built, tested and documented; 885 passed, 1 skipped on 3.13 and 3.11; committed by name with
the rest. Report at `.superpowers/sdd/impl-06-model-probe/fix-wave-report.md`.

## Goal
The fix wave after impl-06's whole-branch review (brief: `.superpowers/sdd/impl-06-model-probe/fix-wave-brief.md`),
on branch `impl-06-model-probe` from 947b816: the pad's candidate rule no longer depends on a `jsN` handler, and
the poll waits for its `dumpsys input` block; a `settings put` that doesn't move the pad is warned; the
diagnostics the first Nova run needs (each capture echoed, qualified slot names, "saw nothing" and the lines a
capture printed, the restore's error keeping the first, an abort's raw kept, `warnings.txt`, `accept PROFILE`);
configuration.md's thor line; the four stale task files. One commit at the end.

## Decisions
Ruled by the controller (the brief), not re-decided: the candidate rule (`jsN` or a GAMEPAD/JOYSTICK class),
the vendor fallback, the dumpsys wait inside the same 10 s, the put warning, the ten diagnostics.

Made here, where the brief is silent:
- **The node list's change, not the game pads', tells when the pad is back.** The poll used to compare the `jsN`
  nodes; with candidates that can come from dumpsys, that would need a dumpsys read per poll, and on a pad
  with neither rule no candidate ever changes, so every change would wait the full 10 s. Every node with an
  event handler is compared instead ("changed and as many listed again"), and `_PadRead.nodes` holds them all,
  which is also what the put warning compares.
- **One budget of POLLS - 1 sleeps per pad read,** spent first on the node list and then on dumpsys input;
  the first read (no change) waits for neither and refuses a missing block at once, as before.
- **dumpsys input is read before the pad is chosen** (the class rule needs it), and kept after the wait, so
  the kept text is the last read and a refusal still carries it.
- **No node with a vendor is still a refusal** (`no input node in /proc/bus/input/devices has a vendor`):
  there is nothing to ask among. Replaces the old "no game pad node" refusal.
- **The capture command gained `2>&1`.** `Adb.shell` returns stdout only (adb's shell protocol keeps stderr
  apart), so `timeout: not found` and getevent's "could not open" would never reach the capture text the
  brief wants shown. getevent's own header (`add device N:`, `name:`) is not shown.
- **The restore's failure is printed and noted** (`add_note`) on the first error, which stays the one raised;
  with no first error the restore's own error is raised after the message.
- **An abort becomes `Aborted(folder, raw)`,** raised from `probe` with the `EOFError`/`KeyboardInterrupt` as
  its cause, as `Refused` carries its raw; the CLI's old "nothing was written" line stays only for a Ctrl-C
  while getprop is read, before the session has a name.
- **`accept`'s refusal lists the model-matched built-in profiles as `name (model)`**, so a model string
  typed in place of a name shows which name to use.

## Progress
- 2026-10-19 13:32 CDT: baseline `uv run pytest -q` → 875 passed, 1 skipped.
- 2026-10-19 13:36 CDT: tests first in `tests/test_scan_models.py` and `tests/test_scan_cli.py`. The `Nova` fake
  gained `js`, `classes`, `dumpsys_lag` and `follows` (the changes the pad follows), and a capture that is an
  exception is raised. RED (with `Aborted`/`write_aborted` stubbed so the files import): 16 failed, each on the
  old behaviour (`Refused: no game pad node` for the class and fallback rules; `no block for event5` for the
  lagging dumpsys; 3 sleeps instead of 39; no warning for the ignored put; the restore's `DeviceError` raised in
  place of the capture's; no `warnings.txt`; the old `|| true` command and prompt names), and the stopped-probe
  test ends the run with the `KeyboardInterrupt` it expects to be wrapped.
- 2026-10-19 13:40 CDT: implemented in `src/reap/scan/models.py` (`DumpsysPad.classes`, `_game_pads`,
  `which_pad`, the two-stage poll on one budget, `_pad_moved` and `warn`, `restore`, the echo, `_control`,
  `_printed`, `Aborted`, `write_aborted`, `warnings.txt`) and `src/reap/scan/cli.py` (`PROFILE`, the profile
  list, `Aborted`). GREEN: 72 passed in the two files; `uv run pytest -q` and
  `uv run --isolated --python 3.11 pytest -q` → 884 passed, 1 skipped each (875 + 9).
- ~2026-10-19 13:43 CDT (between the 13:42 and 13:44 shell stamps): docs. scanning.md's model probe: the candidate rule as built (`jsN` or a GAMEPAD/
  JOYSTICK class; the vendor list; no vendor stops it), the dumpsys wait within the 10 s, the put warning, the
  prompt names, the echo, "saw nothing" and the lines a capture printed, the restore's failure, `warnings.txt` in
  the files table, the `-aborted` folder, `accept`'s profile list, Running it's `accept PROFILE`;
  configuration.md:213 (thor's controller facts, no settings); architecture.md's `scan/models.py` row (classes,
  `Refused`/`Aborted`, `write_refused`/`write_aborted`). The four task files: `## Status: Done` lines with a
  13:42 stamp, a re-review line each, task-2's and task-3's done Open items removed. Self-review read of the
  whole diff: fixed the Restore step's wording (it claimed a first error always exists) and added a CLI test for
  the kept "nothing was written" path (a Ctrl-C during getprop; passes before and after, it pins a kept path).
- 2026-10-19 13:44 CDT: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q` → 885 passed, 1
  skipped each (875 + 10).

## Open / blocked
For the controller's triage (none blocks the merge; each is in the report's concerns):
- A restore that fails after a complete session raises its own error, and the 48 presses aren't written.
- With a lagging dumpsys and no `jsN`, the class rule can't see the new pad yet, so the vendor list is asked
  for after a change (one extra question; the answer then waits for the block).
- Not run on a device: `2>&1` under mksh, the Classes line and joydev on the Nova are the Nova run's to show.

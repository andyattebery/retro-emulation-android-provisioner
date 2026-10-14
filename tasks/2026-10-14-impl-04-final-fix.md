# impl-04 final fix: send the pack again on a new tag, variant or Obtainium install

## Status: Done
Started: 2026-10-14 08:25 CDT · Updated: 2026-10-14 09:50 CDT
Docs, code and tests committed on `impl-04-obtainium`; 388 passed, 2 skipped on 3.13 and 3.11. Awaiting the
controller's re-review.

## Goal

Final review of impl-04 (`.superpowers/sdd/2026-10-12-impl-04-obtainium/final-review.md`), finding I1 with
pre-flight D4, Minor M1, and the untested apply-time re-check. The user's ruling, "do 1": the import is sent
again when the pack tag, the variant, or Obtainium's `firstInstallTime` changes, as the cores step treats
RetroArch's `firstInstallTime`. `plan` prints why the import is due.

Order (project rule): `docs/spec.md` feature 8, then `docs/topics/obtainium.md` and `install.md`, then code
and tests. Not touched: `src/reap/pipeline.py`, the other deferred Minors (M2, M3, D3, `STAGING`).

## Decisions

- **The order of the reasons is the brief's:** `--reimport`; no record; Obtainium not installed now; its
  `firstInstallTime` differs; the tag differs; the variant differs. `_due` in `obtainium/step.py` returns the
  first that holds, and `plan` prints it on the line under the import line, `  {'':<16} {reason}`, the same
  indent the apps and cores reason lines use for their first column.
- **`package_info` is read only when a record exists and Obtainium is in `run.installed`.** Obtainium not in
  `run.installed` can only mean "the apps step installs it this run", because `plan` already returned the
  SKIPPED note when it isn't in `installed_after`.
- **`package_info` returning None counts as not installed,** as `cores.plan.effective_record` treats it: the
  record doesn't count, and the reason is the not-installed one. In `apply`, None is recorded as None, which
  never matches, so a device whose dumpsys can't find an installed Obtainium is sent the pack on every run.
  Cores do the same (they re-sideload every run while `package_info` is None). Not reachable on a real device
  as far as known: pm lists the package but dumpsys can't find it.
- **An empty `firstInstallTime` is compared like any other value,** so the record settles, as for cores. One
  test pins it (`test_without_a_first_install_time_in_dumpsys_the_record_still_settles`), because treating
  "" as unknown would re-send the pack, and show the dialog, on every run.
- **`apply` reads `firstInstallTime` after a successful send,** as the brief says. Reading it before the send
  would shut one more benign window (the device lost between `rm -f` and `dumpsys`: link delivered, nothing
  recorded, a second dialog next run, the M3 class). Left as the brief has it; flagged in the report.
- **`InstallingDevice` now answers `dumpsys package` for its installs,** with a new `firstInstallTime` for each
  new install (not an upgrade): `2026-10-12 11:00:<n>`. Needed because, with None counting as not installed,
  every test that applies twice with Obtainium (`test_apply_installs_and_a_second_plan_is_empty`, the
  not-sent-again test) would otherwise send again. Handlers still win over the dict, so
  `tests/fakeretroarch.py` is unaffected. `architecture.md`'s testing-seams row says so.
- **A pre-change record** (`{"tag", "sent_at"}`) has no `obtainium_first_install_time`, so it trips the
  reinstalled reason, not a variant one. No special path: Task 3 hasn't run, and main has no import step, so
  no such record should exist outside a hand test of this branch.
- **Renamed `test_sent_again_only_when_the_tag_changes`** to `test_not_sent_again_while_nothing_changed_and_sent_on_a_new_tag`:
  its old name stated the rule this change removes.
- **`--reimport` text** (cli.md and the argparse help) now reads "even when nothing reap records has
  changed", since the tag is no longer the only thing compared.

## Progress

- 2026-10-14 08:25 CDT: baseline `uv run pytest -q`: 384 passed, 2 skipped.
- ~2026-10-14 08:40 CDT: docs committed (9e76411): spec feature 8, obtainium.md "When it is sent" (a table of
  conditions and reasons, plus the two blind spots from retroarch.md), install.md (device facts and the
  record), cli.md `--reimport`.
- ~2026-10-14 09:20 CDT: tests written first. RED: 6 failed in `test_obtainium_commands.py` (no reason line;
  not sent after an uninstall, a hand reinstall or a variant switch; the old two-field record). The re-check
  asserts in `test_plan_apply_commands.py` passed at once (existing behaviour); verified by mutation: with the
  re-check disabled, the test fails on the missing FAIL line.
- ~2026-10-14 09:35 CDT: code: `record_obtainium_import(tag, variant, first_install_time)`, `_due` and the
  reason line in the step, the argparse help. GREEN: 39 passed in the two files. Added the empty
  `firstInstallTime` test; mutation (treat "" as not installed) makes it fail.
- 2026-10-14 09:49 CDT: whole suite 388 passed, 2 skipped on 3.13 and on `--isolated --python 3.11`.

## Open / blocked

- The apply-time `firstInstallTime` read could move before the send (see Decisions). The controller decides.
- `install.md` "Device facts" says reap reads these once per device per run; RetroArch's and now Obtainium's
  `firstInstallTime` are read in `plan` and again in `apply`. Pre-existing for RetroArch; not changed here.

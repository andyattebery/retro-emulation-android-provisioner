# impl-03 final fix wave (F-1 to F-7)

## Status: Done
Started: 2026-10-13 18:13 CDT · Updated: 2026-10-13 18:24 CDT
F-1 to F-7 made and committed on the branch in four commits (this file with the last); whole suite
356 passed, 2 skipped on 3.13 and 3.11.

## Goal

The seven fixes the controller ruled after the final whole-branch review of impl-03 (base 54d8db6,
head 58cacb4), as `.superpowers/sdd/2026-10-12-impl-03-retroarch-cores/final-fixes.md` lists them.
Run as a subagent on branch `impl-03-retroarch-cores`. Working rules: `implementer-rules.md` in the
same folder. Report: `final-fixes-report.md` in the same folder.

- F-1 `docs/topics/install.md` (Order of an apply): cores not reached after a lost device are "not
  attempted" too.
- F-2 `docs/topics/retroarch.md` (The record): a changed build counts like a changed CRC; with
  `updates.cores` off a changed core is "update available"; plus one clause each for F-3 and F-4.
- F-3 `--reinstall-cores` with `updates.cores: false` on a changed core: reason "installs the
  buildbot's current build, not the recorded one (updates.cores is off)".
- F-4 a record dropped because RetroArch's `firstInstallTime` changed: each formerly recorded core
  planned "install" gets "RetroArch was reinstalled (its firstInstallTime changed), so its cores are
  gone". Not with `--reinstall-cores`, not for a core that wasn't recorded.
- F-5 step-level test of the record reset in `CoresStep.apply`.
- F-6 test: a failed index fetch is never cached.
- F-7 `src/reap/cores/sideload.py`: two failure hints reworded.

## Decisions

- F-4's logic lives in `plan_cores`, as a `dropped` argument (the cores of the record dropped because
  RetroArch was reinstalled). *Why:* every other core reason ("no Android build", "updates.cores is
  off", F-3's) is decided in `plan_cores`, and a unit test there pins F-4's two exclusions
  (`--reinstall-cores`, a core not in the old record) without a command-level setup per case. The
  step computes `dropped` with the same comparison `apply` uses for its reset (`info` found, the
  recorded `first_install_time` differs), not by inferring it from an empty `effective_record`, so
  plan and apply visibly agree on "RetroArch was reinstalled".
- F-5 is two tests: the success path (plan reason, sideload, new time and a fresh entry), and the
  failure path the reviewer named. *Why:* deleting only the reset line fails the second; deleting the
  whole reset block fails the first (old `first_install_time` kept) and the second's state check.
- In `plan_cores`, the "record matches the chosen build" flag is named `matches`, not `current`.
  *Why:* F-3's comment and reason talk about the buildbot's "current build"; one word in two senses
  in three lines would mislead.
- Commits: F-1 alone (docs); F-2 to F-5 together (F-2 documents F-3 and F-4, and F-5's test is F-4's
  test); F-6 alone (test only); F-7 with this file.

## Progress

- 2026-10-13 18:13 CDT: read `implementer-rules.md`, `final-fixes.md`, `docs/spec.md`,
  `docs/architecture.md`, `docs/topics/retroarch.md`, `docs/topics/install.md`, `task-5-rulings.md`,
  `src/reap/cores/*.py`, the cores tests and fakes. Baseline `uv run pytest -q`: 350 passed, 2
  skipped.
- 2026-10-13 18:15 CDT: F-7's two claims checked against RetroArch 1.22.2's
  `CoreSideloadActivity.java` (raw.githubusercontent.com, tag v1.22.2): the input check is
  `File.exists()` only; `Log.d("sideload", "Copying …")` runs before the `try` that opens the streams;
  the `IOException` catch calls `ex.printStackTrace()` (System.err) and shows the message on screen.
  Both hints reworded in `src/reap/cores/sideload.py`. F-1's sentence reworded in
  `docs/topics/install.md`.
- 2026-10-13 18:17 CDT: F-6 test `test_a_failed_index_fetch_is_not_cached` in
  `tests/test_core_index.py`: passes on the current code; with `crcs` temporarily caching `{}` on a
  `NetError` it fails ("DID NOT RAISE CoreError" on the second call). `index.py` restored from a
  scratch copy; `git diff --quiet` on it confirms it matches HEAD.
- 2026-10-13 18:19 CDT: F-3/F-4/F-5 tests written. RED against the unchanged `plan.py`/`step.py`: 4
  failed (F-3 unit: reasons empty; F-4 unit: `plan_cores` has no `dropped`; F-3 command: the line
  after `install core` is the outcomes' device header; F-5 success path: `IndexError`, the install
  line is the plan's last line). F-5's failure path passes (existing behaviour). GREEN after the
  change: 20 passed in `tests/test_core_plan.py` + `tests/test_cores_commands.py`.
- 2026-10-13 18:20 CDT: F-5 guard checked. Reset line `run.state.data["cores"] = {}` deleted: only the
  failure-path test fails (next plan shows `unchanged core snes9x`, `nothing to do`). Then the whole
  reset block deleted: 6 tests fail, both F-5 tests among them. `step.py` restored from a scratch copy
  of the fixed version; `git diff` afterwards showed only the F-4 change.
- 2026-10-13 18:21 CDT: F-2 written in `docs/topics/retroarch.md` (The record). Whole suite 356
  passed, 2 skipped on 3.13.16 and 3.11.17 (`--isolated`), also with `-W error`.
- 2026-10-13 18:22 CDT: self-review of the diff; renamed `current` to `matches` in `plan_cores`.
  Focused tests 37 passed; whole suite 356 passed, 2 skipped on both Pythons. Committed a15f09f
  (F-1), f70aef8 (F-2 to F-5), 7b29a2f (F-6); F-7 and this file in the next commit.

## Open / blocked

For the controller; not in the fix list, so not changed:

- `docs/topics/retroarch.md`, "What `CoreSideloadActivity` does", says "Errors appear on screen
  only". F-7 now sends the user to `System.err` for a copy error, where the activity prints its stack
  trace. The doc's other claim there ("copy errors never reach the `sideload` tag") is still true.
- `docs/topics/configuration.md`, the `updates.cores` row: "Re-sideload a core when its buildbot CRC
  changes." A changed build is governed by the same switch (F-2), and the row doesn't say so.

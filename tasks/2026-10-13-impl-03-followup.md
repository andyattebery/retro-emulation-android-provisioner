# impl-03 follow-up: APK cache errors, the cores warning, core cache pruning

## Status: Done
Started: 2026-10-13 21:13 CDT · Updated: 2026-10-13 21:27 CDT
All three items made and committed, one commit each (this file with item 3's); whole suite 364 passed,
2 skipped on 3.13 and 3.11. One open item for the controller, below.

## Goal

The three items the user approved after impl-03's final review, as
`.superpowers/sdd/2026-10-12-impl-03-retroarch-cores/followup-brief.md` lists them. Run as a subagent on
branch `impl-03-retroarch-cores` (head a2d7460). Working rules: `implementer-rules.md` in the same
folder. Report: `followup-report.md` in the same folder.

1. `ApkCache.fetch` (`src/reap/install/cache.py`): every `OSError` from the cache folder becomes a new
   `CacheError(ReapError)`, so the apps step fails that app and the run goes on. Docs: install.md Errors.
2. `CoresStep.plan` (`src/reap/cores/step.py`): one warning line when any core installs or updates:
   installing cores closes RetroArch. Docs: spec.md feature 7 first, then retroarch.md Procedure.
3. `fetch_core` (`src/reap/cores/fetch.py`): once the checked `.so` is in place, delete the same build's
   other versions (`<build>-<8 hex>.so`), best effort. Docs: install.md State and cache.

One commit per item, staged by path.

## Decisions

- **Item 1, the install.md Errors row names `var/cache/apks/` and `var/cache/cores/`, not all of
  `var/cache/`** as the brief's text has it. *Why:* a probe through `cli.main` (`reap plan`, a file in
  place of the folder) showed that a broken `var/cache/packs/` or `var/cache/signers/<serial>/` still ends
  the run with a raw `NotADirectoryError`, before and after this fix (`pack/fetch.py` `_write_atomic`,
  `install/plan.py` `InstalledSigners`). The brief's row would claim "that app or core fails" for those.
  Making them fail cleanly is outside the brief; reported to the controller instead.
- **Item 1, `CacheError` was added to `errors.py` before the RED run.** *Why:* the brief asks for RED to
  show the raw `NotADirectoryError` / `PermissionError`; without the class, the test file fails at
  import and shows nothing about the cache.
- **Item 1, the index write moved inside the `try`** (it was after the `finally`). After `os.replace`,
  `download.part` is gone, so the `finally`'s unlink running after the save instead of before changes
  nothing.
- **Item 2, the warning is appended in `CoresStep.plan`, not in `_lines`.** *Why:* `plan` already
  computes whether any core changes; `_lines` would have to compute it again, and its docstring says it
  prints one line per core.
- **Item 2, the "installs a core" case is a new three-core `reap plan` test**, so "once per device
  plan" and "after the core lines" are checked against three install lines. The existing second-plan
  test also checks that `apply` prints the warning in its plan, and that the unchanged plan doesn't.
- **Item 3, pruning is called at the two points where the checked `.so` is at `dest`** (the cache hit's
  early return, and after the `try`), not once in a wrapper. *Why:* the smallest change to
  `fetch_core`; a wrapper would rename the existing function. A failed fetch prunes nothing, as the
  brief says ("once the checked `.so` is at `dest`").
- **Item 3, two nested `suppress` blocks:** one for listing the folder, one per delete. *Why:* "best
  effort" — one entry that can't be deleted doesn't stop the build's other old versions going.
- **Item 3, one test beyond the brief's list:** `test_clearing_older_versions_never_fails_the_core`
  (an old version that is a folder, so unlink refuses it; a folder at mode 0o300, which can't be listed).
  *Why:* the brief's "best effort: an OSError never fails the core" had no test, and on the download
  path an escaping `OSError` would end the run with a traceback, the defect item 1 fixes for APKs.

## Progress

- 2026-10-13 21:13 CDT: read `implementer-rules.md`, `followup-brief.md`, `docs/spec.md`,
  `docs/architecture.md`, `docs/topics/install.md`, `docs/topics/retroarch.md`, `docs/topics/cli.md`, the
  touched modules and their tests. Baseline `uv run pytest -q`: 356 passed, 2 skipped.
- 2026-10-13 21:21 CDT: item 1 done.
  - RED (3 failed): `[a-file-in-its-place]` raw `NotADirectoryError` from the `finally`'s unlink,
    masking the `FileExistsError` from `Http.download`'s `mkdir`; `[mode-000]` raw `PermissionError`;
    the `reap plan` test the same `NotADirectoryError` out of `cli.main`. GREEN after the change: 41
    passed in `test_apk_cache.py` + `test_plan_apply_commands.py`.
  - Probes (scratch scripts, not committed): after the fix a broken `var/cache/apks/` gives exit 1
    with a problem line per app; a broken `var/cache/cores/` fails each core in `apply`, exit 1;
    `packs/` and `signers/` still raise (see Decisions).
  - Whole suite 359 passed, 2 skipped on 3.13 and 3.11 (`--isolated`). Committed 47d6b11 `fix: a broken
    APK cache fails the app, not the run`.
- 2026-10-13 21:24 CDT: item 2 done. spec.md feature 7 (How, Why), then retroarch.md Procedure.
  - RED (2 failed): the new three-core plan test (`assert 0 == 1`, no warning line) and the
    second-plan test's check of `apply`'s printed plan. The two negative checks (unchanged plan,
    "update available" plan) pass before the change, as they must.
  - GREEN: 12 passed in `test_cores_commands.py`.
  - Mutation, then restored from a scratch copy (`git diff` showed only the intended change): warning
    whenever any core is planned (`if cores:`) fails exactly the two negative checks.
  - Whole suite 360 passed, 2 skipped on 3.13 and 3.11. Committed 2738438 `feat: plan warns that
    installing cores closes RetroArch`.
- 2026-10-13 21:27 CDT: item 3 done; install.md State and cache says only the latest version of each
  build is kept.
  - RED (2 failed): both cases of `test_the_cache_keeps_only_the_latest_version_of_each_build`
    (downloaded, already cached): `snes9x-0badc0de.so` is still in the folder. The two best-effort
    cases pass before the change, as they must.
  - GREEN: 25 passed in `test_core_fetch.py` + `test_cores_commands.py`.
  - Mutations, each restored from a scratch copy (`git diff` and a grep confirm no trace): a prefix
    match (`startswith(build_id)`) fails both retention cases (`snes9x2010-` and `snes9x-bar-` files
    deleted); both `suppress` blocks removed fails both best-effort cases (raw `PermissionError`).
  - Whole suite 364 passed, 2 skipped on 3.13 and 3.11, and on 3.13 with `-W error`. Committed with
    this file as `feat: the core cache keeps only the latest build`.

## Open / blocked

- For the controller: a broken `var/cache/packs/` or `var/cache/signers/<serial>/` still ends `reap plan`
  with a raw `NotADirectoryError` (probed on head and after item 1). Not in the brief.

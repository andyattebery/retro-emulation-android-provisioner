# Fold the step-design review's findings 1–4 into the plans and docs

## Status: Done
Started: 2026-10-12 13:48 CDT · Updated: 2026-10-12 13:55 CDT
Findings 1–4 are in impl-02, impl-03, impl-04, `docs/architecture.md` and `docs/install.md`, and every check
passes. The doc changes are committed as `d368a53` on `main` (2026-10-12 14:32 CDT, on the user's "commit"); the plans are gitignored.

## Goal

The user chose "1–4 (Recommended)" when asked which review findings to fold in:

1. **Grants re-check the device.** A grant for an app whose install failed isn't attempted.
2. **The pipeline catches step errors.**
   - At apply time, a `ReapError` from a step stops that device's remaining steps. What was done is still
     reported, and the run goes on to the next device.
   - At plan time, a device whose plan raised is reported and not applied.
3. **The contract says what the working steps do:** plan predicts, apply re-checks.
   - Structural part: the pipeline re-reads `run.installed` before each step's apply after the first, so it is
     current during apply.
4. **A typed apps plan.** `AppsPlan` in `reap.install.step` has `get(key)`, `installed_after(installed)` and
   iteration. Cores and the import step use it instead of re-deriving from `AppPlan` fields.

The user also said, mid-turn: "conceptually this is like ansible: applying state changes to a host idempotently",
and explicitly not as a design to copy. Saved as a project memory. It agrees with fixes 2 and 3: a failed host
stops while others continue, and check mode can only predict dependent tasks.

## Decisions

- **On a step error at apply time, stop that device, not just that step.**
  - *Why:* the realistic cause is adb losing the device, and later steps depend on earlier ones. One line names
    the steps that didn't run.
- **On a step error at plan time, don't apply that device at all** (`DevicePlan.error`).
  - *Why:* applying a partly planned device would carry out work the user never saw in full. Plan errors change
    nothing, so stopping costs nothing.
- **Re-read `run.installed` before each step's apply after the first, not after each step.**
  - *Why:* the invariant is "current when a step starts". Re-reading after the last step would add a pointless
    adb call. It would also break impl-04's test that the refresh link is the last command.
- **`InstallingDevice` moves from impl-03's `tests/fakeretroarch.py` to `tests/fakes.py` in impl-02**, gains
  `fail_packages`, and adds a package only when its install succeeds.
  - *Why:* fix 1 makes grants check the device, so impl-02's command tests need a fake whose package list follows
    installs. Before, the fake recorded a package even when the install failed.
- **No change to `docs/spec.md`.**
  - *Why:* no feature changes. The fixes make the plans match `install.md`'s "the run carries on" and feature 11
    (honest status). `install.md` gains the rule for errors that belong to no single app.

## Progress

- 2026-10-12 13:48 CDT: task file created. Confirmed `InstallResult.failure_code` matches
  `Failure [INSTALL_FAILED_INSUFFICIENT_STORAGE]` (impl-01 regex `\b(INSTALL_[A-Z_]+)\b`).
- 2026-10-12 13:55 CDT, done (pre-edit copies of the three plans and two docs are in the session scratchpad):
  - **impl-02 Task 16:**
    - added `AppsPlan` (`items`, iteration, `get`, `installed_after`), now `AppsStep`'s data;
    - `GrantsStep.apply` skips, as a failed `Outcome`, a grant whose app isn't in `run.installed`;
    - `DevicePlan.error`;
    - `plan_device` stops a device on a step's `ReapError`;
    - `apply_device` re-reads `run.installed` before each step after the first, catches `ReapError` per
      step ("…; stopped, so X did not run"), and saves state in `finally`;
    - `render_plan` prints the error;
    - `InstallingDevice(fail_packages=…)` is in `tests/fakes.py`.
  - **impl-02 tests:**
    - `test_pipeline.py` grows from 3 to 6 tests: the re-read, an apply error and a plan error;
    - new `test_apps_plan.py`, 2 tests;
    - `test_plan_apply_commands.py` uses `InstallingDevice` and gains
      `test_a_failed_install_is_reported_and_not_granted`;
    - Review Focus item 6 added.
  - **impl-03:** `fakeretroarch.py` imports `InstallingDevice` instead of defining it. `CoresStep` reads RetroArch
    with `AppsPlan.get` and checks `run.installed` at apply time.
  - **impl-04:** the import step uses `AppsPlan.installed_after` and `run.installed`, and no longer imports
    `CHANGES` or `installed_packages`. The helper text for impl-02's tests no longer imports from
    `fakeretroarch`.
  - **`docs/architecture.md`:**
    - the contract now says plan predicts and apply re-checks, and that `installed` is re-read;
    - `AppsPlan` paragraph;
    - Errors rule;
    - testing seams;
    - the settings-step note;
    - the modules table.
  - **`docs/install.md`:** the failure rule now covers dependent work and errors that belong to no single app.
  - **Checks:**
    - imports: 452 names in 117 blocks, 0 problems, also at each prefix;
    - layer test: passes at 01–02, 01–03 and 01–04;
    - counts: 31 of 31;
    - links: 308, with the same 7 expected misses;
    - leftover grep: clean.
  - **Traced by hand:** the new and changed tests, plus the impl-03 and impl-04 command tests that now run
    with the re-read (the refresh link is still the last command, because the re-read happens before a step,
    not after).
  - **Slow read, two wording fixes in `architecture.md`:** the Errors rule said steps "should" catch per item,
    which the grants step doesn't (it can't tell an appops failure from adb loss), so it now just describes
    what happens. The settings bullet's "it" was ambiguous.

## Open / blocked

- **Docs move:** `docs/topics/` is next, as its own task (`tasks/2026-10-12-docs-topics-folder.md`).
- **Not done:** finding 5 (declaring `reads` and enforcing step order); the user chose 1–4.

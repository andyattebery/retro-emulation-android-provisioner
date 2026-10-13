# Architecture doc for reap, and the plan changes it implies

## Status: Done
Started: 2026-10-12 12:54 CDT · Updated: 2026-10-12 13:32 CDT
`docs/architecture.md` is written. Its layer table is enforced by impl-01 Task 12. impl-02 to impl-04 now share one step
design, and every check below passes. The docs are committed as `d368a53` on `main` (2026-10-12 14:32 CDT, on the user's "commit").

## Goal

The user asked whether an architecture doc should come before or after executing the plans. I answered "first",
on two conditions:

- **Derive it from the plans,** and change the plans in the same pass wherever writing it changes a decision.
  Otherwise the doc and the plans disagree before any code exists.
- **Enforce it.** Add a test (in impl-01) that fails when the doc's module table or the allowed import directions
  don't match `src/reap/`.

The user replied "yes".

## Decisions

- **Layers are enforced at the package and top-level-module level, not file by file.** A layer table in
  `architecture.md` between markers is parsed by `tests/test_architecture.py`. The test checks two things: every
  unit under `src/reap/` is in the table, and every `reap` import points to a lower layer.
  - *Why:* a per-file table can't hold during the partial state between plans (impl-01 runs before impl-02's files
    exist). Package boundaries are the part worth enforcing anyway. File lists stay descriptive.
- **Steps replace the central `build_device_plan` / `DevicePlan`.**
  - Each concern (apps, grants, cores, Obtainium import) becomes a `Step` with `plan(run, earlier)` and
    `apply(run, plan, earlier)`.
  - The order lives only in `pipeline.default_steps`. Flags go to the step that uses them.
  - *Why:* impl-03 and impl-04 each replaced `build_device_plan` and `DevicePlan` wholesale and grew the signature;
    revision 2's settings would do it a fourth time.
- **`DeviceState` moves to `reap/state.py`,** and `record_app` takes plain values instead of `ApkInfo`.
  - *Why:* every step uses state, so it must sit at the bottom layer. It can only do that if it imports nothing.
- **Obtainium's checksum check reaches the apps step as an injected verifier,** assembled in `pipeline.py`, not as
  an import.
  - *Why:* `install` sits below `obtainium`.
- **Revision 2's settings are reserved as a seam,** not designed: a `reap.settings` package and a `SettingsStep`
  after cores.
- **`reap.__main__` has a layer of its own (9).**
  - *Why:* it imports `reap.cli`, and two units in one layer may not import each other. The layer check found it.
- **The import step sends to any Obtainium that's on the device, even one whose own plan is blocked.**
  - *Why:* `docs/obtainium.md#install` says the import runs whenever Obtainium is already there. The old
    `_plan_import` skipped it and printed a false "not installed".
- **No guard against an empty import.**
  - *Why:* with the real pack it can't happen. v7.19.0 has 4 track-only entries in both variants (65 standard,
    69 dual-screen), and those are always sent. Only impl-02's test pack has none.
- **`split_links` raising during apply isn't caught.**
  - *Why:* it raises only for a single entry over 100,000 bytes. Real entries average about 1.7 KB (110,754 B for
    65), and the `ReapError` still reaches the CLI as exit 1.

## Progress

- 2026-10-12 12:54 CDT: task file created.
- ~13:00–13:20 CDT, done:
  - wrote `docs/architecture.md`: layers table between `<!-- layers:begin -->` and `<!-- layers:end -->`, modules,
    steps, testing seams, the revision-2 seam;
  - added pointers to it in `spec.md` (header) and `CLAUDE.md`;
  - impl-02:
    - Task 14 now uses `src/reap/state.py`, with `record_app` taking plain values;
    - Task 15 calls the new `record_app`;
    - Task 16 is rewritten: `run.py` (contract), `install/step.py` (`AppsStep(http, verifiers)`, `GrantsStep`),
      `pipeline.py` (`default_steps(ctx, args)`, `plan_device`, `apply_device`, render), and `commands/plan_apply.py`,
      which exits 2 on a pending `Outcome`;
    - the header now names steps and layers;
  - impl-03: Task 5 is rewritten as `cores/step.py` (`CoresStep(http, reinstall)`), registered in `default_steps`,
    with `--reinstall-cores`; the header is updated.
- 2026-10-12 13:19 CDT: resumed in a new session (the previous one ran out of context). Re-read impl-02 Tasks
  11–16, impl-03 Tasks 3–5, impl-04 in full, `docs/obtainium.md`, `docs/install.md#order-of-an-apply` and
  `docs/cli.md#exit-codes` before editing.
  - Finding, impl-04 Task 5: the old `_plan_import` skipped the import when Obtainium's own plan was
    `blocked`, even with Obtainium installed, and then printed "Obtainium is not installed", which is false.
    `docs/obtainium.md#install` says the import runs whenever Obtainium is already on the device. The new
    step drops that clause: blocked but installed (for example an F-Droid build, so a signer mismatch) still
    gets the import.
  - Confirmed: `FakeWeb` raises `AssertionError` on an unknown URL, and `FakeDevice` on an unknown shell
    command. So impl-02's `web()` must serve Obtainium's `.sha256`, and its `device()` must answer `am start`,
    once impl-04 is in. The old Task 5's helper changes are still needed.
- 2026-10-12 13:27 CDT, done:
  - impl-04 Task 5 is replaced with `obtainium/step.py` (`ObtainiumImportStep(reimport)`), registered in
    `default_steps` with `AppsStep(ctx.http, verifiers={"obtainium": check_download})`, plus `--reimport`. The
    six command tests are kept, now importing `reap.state`. The header now names the step and the verifier, and
    gains a Layers line.
  - Layers lines are added to impl-03's and impl-04's Global Constraints.
  - Drafted `tests/test_architecture.py` in `scratchpad/arch/`. Ran it with `scratchpad/layer_check.py`, which
    builds `src/reap` from the plans' code blocks (imports only, lazy ones included; all 114 Python blocks map
    to a file) and calls the test functions directly (no pytest on this machine).
  - **Finding:** `src/reap/__main__.py` (`from reap.cli import main`) broke the rule, because the table put
    `reap.cli` and `reap.__main__` in the same layer. Fixed in `architecture.md`: `reap.__main__` is now layer 9.
    After the fix, all 3 tests pass with impl-01 alone and with impl-01–04 together.
  - **Proved it bites:**
    - Caught: an unlisted module, an upward absolute import, an upward relative import (`from ..pipeline`), and
      `from reap import pipeline`.
    - Correctly allowed: `from reap import __version__` and `from . import importset`.
    - The readability test fails on missing markers, a duplicated unit and a dotted non-unit.
- 2026-10-12 13:32 CDT, checks (scripts in the session scratchpad):
  - **Leftovers:** grepped plans, docs and `CLAUDE.md` for `build_device_plan`, `APPLY_STEPS`, `report.py`,
    `install.state`, `device_plan`, `_plan_import`, `_obtainium_step`, `_plan_cores`, `import_due`,
    `obtainium_package`, `_settle_packages`, `index_cache` and `core_abi`. None found. `DevicePlan` appears only
    as `reap.pipeline.DevicePlan`.
  - **Imports resolve:** `import_check.py`. Every `from reap…`/`from tests…` import names a module and symbol a
    plan defines: 448 names in 115 blocks, 0 problems. It also passes on each prefix (01; 01–02; 01–03), so no
    plan imports something a later plan defines.
  - **Layers:** `layer_check.py` with the final test. 3 passed on each prefix and on 01–04. The built tree has
    exactly the table's 18 units, and only `reap.pipeline` imports `reap.obtainium`.
  - **Test counts:** `count_tests.py`. 31 of 31 "Expected: N passed" lines match the tests written, including
    Task 12's 3.
  - **Links:** 307 doc links and plan `docs/…#anchor` references checked. The only misses are 7 references to
    `devices.md#recorded-properties`, which impl-00 Task 1 creates by design (already in the previous task's
    log).
- 2026-10-12 13:32 CDT, review (slow read of everything edited this session):
  - **impl-04:** lines 1–41 and 457–766.
    - Fixed line 597: Step 2 said "FAIL", but `test_import_is_not_resent_when_nothing_changed` passes before the
      step exists. It now says 5 failed, 1 passed.
    - Traced all 6 tests in Task 5 and the 6 impl-02 command tests through the new step.
  - **impl-03 and impl-04 Layers lines:** they listed three higher units as if the list were complete, leaving
    out `reap.cli` and `reap.__main__`. Both are now stated as "layers 0–4 only, never the same-layer neighbour".
  - **impl-01:** lines 5–24 and 2808–2965. The expected units and messages in Task 12 match the bite run.
  - **`docs/architecture.md`:** lines 27–49 after the layer-9 change.
  - **State record:** `{ids, pack_tag, sent_at}` matches `docs/install.md` line 181.
  - **Accepted-plan copy:** `plans/2026-10-12-spec-installation.md` now has a follow-up note pointing here.

## Open / blocked

- **Execution method:** the user hasn't picked one for impl-01 to impl-04 (subagent-driven or native).
  Subagent-driven was recommended. impl-00 needs the user and the four devices.
- **Commits:** resolved. `.gitignore`, `CLAUDE.md` and `docs/` were committed as `d368a53` on `main` (2026-10-12 14:32 CDT, on the user's "commit"). By then `docs/` held 10 files, after
  the move to `docs/topics/`. `plans/` and `tasks/` are gitignored.

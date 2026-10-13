# Design review of the step pipeline (plans impl-02 to impl-04, docs/architecture.md)

## Status: Done
Started: 2026-10-12 13:34 CDT · Updated: 2026-10-12 13:42 CDT
Review reported to the user. No plan or doc changed. Whether to fold in the fixes is the user's call.

## Goal

The user asked: "have you done a code/architecture review on this design? the steps is an interesting choice. i
think its probably right since there will be the app/core configuration and other steps in the future".

The literal answer was no. The previous task ran consistency checks (imports, layers, test counts, links), which
show the plans agree with each other and the doc. They say nothing about the design itself. This file holds the
design review that followed. It is a read of the plans' code, not of running code.

## Decisions

- **Steps are the right shape. Keep them.**
  - *Why:* before steps, impl-03 and impl-04 each replaced `build_device_plan`/`DevicePlan` wholesale (see
    `2026-10-12-architecture-doc.md`, Decisions). With steps, each adds one class and one line in `default_steps`
    (impl-03 line 16, impl-04 line 18).
  - Revision 2's settings (`docs/architecture.md`, "Where revision 2 plugs in") fit as one more step after cores.
- **Findings 1–3 should be fixed before implementation; 4 is cheap now; 5 is optional.** Not applied, because the
  user asked a question rather than for changes (global rule: a question is not a work order).

## Case set (written before reading)

- **Steps:** 4 now (apps, grants, cores, obtainium import). 3 of them read another step's plan, all of them
  `apps`.
- **Revision 2:** `docs/spec.md` lists 6 planned features. Settings (ROM folder, saves, hotkeys, RetroArch per-core
  settings, ES-DE) would be a `SettingsStep` after cores, per the architecture seam. BIOS placement is undesigned;
  my guess is a file-copy step.
- **Apply failure inputs:**
  - an install fails: storage, signer or SDK, the most common;
  - adb drops (`DeviceError`);
  - the network fails (`NetError`);
  - one device, or `--all`.

## Findings (line numbers as of 13:42 CDT)

1. **A failed install crashes the grants step and hides why.**
   - At plan time, `needed_grants` (impl-02 line 2923) plans a grant for a fresh install without asking the
     device.
   - At apply time, `GrantsStep.apply` (impl-02 3706–3711) runs `appops set` even when that install just failed.
   - `AdbDevice.shell` raises `DeviceError` on any non-zero exit (impl-01 580–582, `_check` at 575). So either
     finding 2 applies, or, if appops exits 0 on a missing package (unverified), reap prints "granted" for an app
     that isn't installed. Either way it's wrong.
   - Cores (impl-03 854) and the import (impl-04 652) re-check the device at apply time. Grants doesn't.
   - No test covers a failed install followed by grants.
2. **One exception ends the run and loses its report.**
   - `apply_device` (impl-02 3765–3773) has no try around `step.apply`. `run_apply` prints outcomes only after
     `apply_device` returns (3844–3845).
   - Any `ReapError` outside a step's own try ends the run with only `reap: error: …`. Examples: finding 1,
     `first_launch` (impl-03 861, outside the try at 864), `send` (impl-04 657).
   - The apps that did install go unreported in that run's output (`state.json` has them). With `--all`, the
     remaining devices are skipped.
   - This contradicts `docs/install.md` line 100: "The run carries on".
   - Fix, once, in the pipeline: catch `ReapError` per step, record it as that step's failed `Outcome`, stop that
     device's remaining steps, and continue with the next device. Do the same for `step.plan`.
3. **The contract says the opposite of what the working steps do.**
   - `docs/architecture.md` line 94 says apply "carries out its own plan and nothing else".
   - `run.installed` is read once (impl-02 3758) and is stale once the apps step has applied. The steps that work
     re-read the device.
   - Settings make this the normal case: config files that only exist after an app's first run, and RetroArch's
     config rewritten by the sideload.
   - Fix: reword the contract ("plan predicts from the snapshot; apply re-checks the device"). Optionally,
     `apply_device` refreshes `run.installed` after each step.
4. **The apps plan is an untyped interface that every reader re-derives.**
   - Grants (impl-02 3702), cores (impl-03 823–832) and the import (impl-04 634–640) read `earlier["apps"].data`
     by attribute. Each works out on its own whether an app will be present after the apps step.
   - Cores avoids importing `reap.install` on purpose (impl-03 675). The import step imports
     `reap.install.plan.CHANGES` (impl-04 611). That's two policies for one dependency, and `docs/architecture.md`
     line 49 allows the import.
   - Settings adapters would be the fourth reader.
   - Fix: a small typed apps-plan object in `reap.install`, with `get(key)` and the set of packages expected
     after apply. Readers import it.
5. **(Optional) Step order is exhortation in apply.**
   - In plan, a step sees only earlier steps by construction (impl-02 3761).
   - In apply, a step gets every step's plan, later ones included (3771). A reordered `default_steps` fails only
     as a runtime `KeyError`.
   - Fix: each step declares `reads = ("apps",)`, the pipeline passes only those plans, and a test checks each
     read names an earlier step. That makes `docs/architecture.md` lines 111–113 structural.

## Checked, no finding

- **Run-wide caches shared across devices** (`docs/architecture.md` line 116): the `Resolver` memo key includes
  the ABI tuple (impl-02 1647), and `IndexCache` is keyed by ABI (impl-03 154–159). Devices with different ABIs
  can't get each other's results.
- **Hooks:** one (the Obtainium verifier), passed in by `default_steps`.

## Progress

- 2026-10-12 13:34 CDT: started. Re-read the step contract, the pipeline and the three steps; greps confirmed every
  cited line.
- 2026-10-12 13:42 CDT: findings written here, then reported.

## Open / blocked

- **Resolved at 13:55 CDT:** the user chose findings 1–4. They are applied in
  `tasks/2026-10-12-step-design-fixes.md`. Finding 5 isn't done.
- **Resolved at 13:57 CDT:** the user picked `topics`. The topic docs are in `docs/topics/`
  (`tasks/2026-10-12-docs-topics-folder.md`). Paths in this file are the old ones.

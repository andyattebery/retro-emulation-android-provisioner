# Spec and docs for reap, revision 1 (installation)

## Status: Done
Started: ~2026-10-12 10:15 CDT · Updated: 2026-10-12 12:45 CDT
Written and self-reviewed: spec, 8 topic docs, 5 implementation plans and the CLAUDE.md pointer.
The docs were committed later as `d368a53`. The device checks (impl-00) wait on the physical devices.

## Goal

Write the docs for `reap`, a public CLI (Python, over ADB) that installs and configures emulation apps on
Android retro handhelds. This revision covers installation only. The user's requirements:

1. pull the latest Obtainium Emulation Pack (standard, or dual-screen for the Thor; configurable);
2. a configuration waterfall;
3. built-in system → emulator/core defaults;
4. the enabled systems decide which apps and cores are installed;
5. `extra-apks/`;
6. install Obtainium and import into it;
7. updates from reap or from Obtainium.

Approved plan: `plans/2026-10-12-spec-installation.md`.

Deliverables:
- `docs/spec.md`: features, each with a how and a why. Read every session.
- 8 topic docs.
- 5 implementation plans in `plans/`.
- A project `CLAUDE.md` pointer.

## Decisions

- **The spec is short and lists features, each with a how and a why. Details go in topic docs, implementation in plan docs.**
  - *Why:* the user rejected three larger drafts. The spec is read every session to prevent drift.
- **Runs on the computer over ADB, not on the device, and without root.**
  - *Why:* the user's choice; ADB has shell-level rights.
  - *Rejected:* an on-device app, which can't write other apps' configs on Android 11+ without root or Shizuku.
- **The install source is the pack's release JSON, resolved on the computer by a port of the pack's `scripts/test-apps.py` plus Obtainium's APK choice.**
  - *Rejected:* Obtainium-only installs (one tap per app, not reproducible).
- **Obtainium import = what reap installed plus Track Only entries, not the whole pack.** The user confirmed this choice.
  - *Why:* a deep link drops the pack's Obtainium settings, and the full pack is 110,754 / 117,518 B URL-encoded against a 131,072 B argument limit.
- **Cores via RetroArch's exported `CoreSideloadActivity`.**
  - The user pointed out RetroArch has an exported activity. It turned out to be a sideload, not a download.
  - The user's earlier `retro-emulation-scripts/src/handheld/provisioning/cores.py` (reference only, design not copied) confirmed the mechanism. It also gave facts: staging in `/data/local/tmp` worked on the Nova; logcat tag `sideload`; CRC of the `.so`; mupen64plus_next is gles2/gles3 only.
- **System IDs = the 49 IDs from the user's `retro-emulation-library-copy/src/library/systems.py`.**
  - *Rejected:* ES-DE's names. They get mapped in the later ES-DE revision.
- **Chipset = a family (e.g. `snapdragon_8_gen_2` = SM8550, QCS8550, SG8275), the user's request.**
  - The part numbers come from the user's `retro-emulation-scripts/config/performance.yaml` (reference only).
  - The `chipsets:` table is read from the built-in data and the user's top level only, to avoid circular matching.
- **The 7-tier waterfall: every user tier beats every built-in tier; within a tier, chipset < model < serial.**
- **The Thor's DS default is WatermelonDS.** The user confirmed it supports two screens. The pack and repo descriptions don't say so.
- **CLI name `reap`,** confirmed by the user.

## Progress

- ~2026-10-12 10:15 CDT: brainstorming. The user chose a public tool, a computer CLI over ADB, all four extras, and 4 verified devices (RP5, RP Nova, Thor, Pocket DMG).
- 2026-10-12 ~10:30–11:04 CDT: research (read-only, GitHub API).
  - Pack v7.19.0: structure, 65/69 entries, variants, sources, the `id` quirk, the `test-apps.py` resolver.
  - Obtainium: the manifest, the `interpretLink` deep links, import by id, temporary-id swap, the APK filter order.
  - RetroArch: the 1.22.2 manifest, `CoreSideloadActivity`, `InstalledCoresReceiver` being master-only, the `config.def.h` nightly URL, `task_core_updater.c` CRC, gradle flavors.
  - Buildbot: all 24 default cores present on arm64-v8a.
  - ES-DE: Android `es_systems.xml` system names and labels.
- 2026-10-12 11:04–11:45 CDT: the plan went through 5 revisions on user feedback, then was approved.
- 2026-10-12 11:48 CDT: copied the plan into `plans/`, created this file.
- 2026-10-12 ~11:50–12:00 CDT: wrote `docs/spec.md`, 8 topic docs and the project `CLAUDE.md`.
  Findings while writing, each changing the plan:
  - **Codeberg dropped.** Every v7.19.0 entry sets `overrideSource`: GitHub 58/62, HTML 7, Codeberg 0.
    Implementing it would be a code path for a case that doesn't happen.
  - **`verifyLatestTag` must be implemented, not refused.** Six standard and seven dual-screen entries
    set it, including Vita3K, a default app.
  - **The pack's `test-apps.py` isn't the authority.** It skips `verifyLatestTag`, release sorting and
    the CPU and index choice. `docs/pack.md` now makes Obtainium's code the authority ("pick what
    Obtainium would"), with the script as a Python reference only.
  - **`useLatestAssetDateAsReleaseDate` changes sort order,** so it moved from "ignored" to "refused".
    Only MelonDS Nightly sets it, and it isn't a default.
  - **Bundles stay candidates** (`.xapk`, `.apkm`, `.apks`), as in Obtainium's `apkContainerExtensions`.
    reap refuses only when the *chosen* file is a bundle; filtering earlier would break parity with
    Obtainium.
  - **Cores are staged in `/data/local/tmp/reap/`.** `CoreSideloadActivity` keeps the file name, so
    staged files can't be renamed with a prefix. A subfolder means reap only ever deletes inside its
    own folder. Added to open check 2, with fallbacks.
  - **logcat is read from a timestamp (`-T`), not cleared.** The reference cleared it, which destroys
    other apps' logs.
  - **ES-DE launches the four experimental defaults.** `es_find_rules.xml` maps X1-BOX →
    `com.izzy2lost.x1box`, XENDROID → `xendroid.compose`, APS3E → `aenu.aps3e` and PICO-8 →
    `io.wip.pico8`, and also has WATERMELONDS.
  - **RetroArch's package is confirmed:** the v1.22.2 manifest declares `package="com.retroarch"`, and
    the aarch64 flavor adds `.aarch64`.
  - **Obtainium's releases include a `.sha256` per APK and `fdroid` flavors.** The inline source filters
    out `fdroid` (inverted), and reap checks the `.sha256`.
  - **"Verified" was an overclaim.** No check has run, so the docs say "target devices" (`spec.md`,
    `defaults.md`, `install.md`, `configuration.md`). `devices.md` states that a device becomes verified
    once the checks pass.

- 2026-10-12 ~12:00–12:30 CDT: wrote the 5 implementation plans in `plans/` with the writing-plans skill:
  - impl-00 device checks: 8 tasks, procedural;
  - impl-01 foundation: 11 tasks;
  - impl-02 pack and install: 17 tasks;
  - impl-03 cores: 5 tasks;
  - impl-04 Obtainium: 5 tasks.

  Choices made while writing:
  - **androguard rejected.** v4.1.4 (2026-06) depends on Rust packages installed straight from git, a
    poor fit for a public pip install. The plans use reap's own AXML and signing-block parsers instead,
    tested with fixtures built in code (`tests/apkbuild.py`).
  - **Obtainium's own code was ported, not the pack's script.** Its GitHub sort and select, and its
    HTML `grabLinksCommon`, were read from Obtainium's `github.dart`, `html.dart` and
    `string_compare.dart`. The pack's `test-apps.py` differs from them: it ignores `verifyLatestTag`,
    merges link sources differently, uses a different URL regex, and doesn't skip intermediate steps
    that have no regex.
- 2026-10-12 ~12:30–12:45 CDT: self-review.
  - **Case set:** 11 features, 7 requirements, 9 docs, 5 plans, 4 devices, 2 chipset families,
    2 variants, 49 systems (33 RetroArch + 16 standalone), 17 apps, 24 cores, 7 tiers. Every
    requirement maps to a feature, a topic doc and a plan task.
  - **Findings (line numbers are as read, before each fix):**
    - `spec.md` L99–104: "one link … tap once" was contradicted by splitting above 100,000 B. Fixed.
    - `configuration.md` L68: "reap warns" was false for `plan`/`apply`. Now names `reap devices` and `config show`.
    - `defaults.md` L187–189: "the user confirmed" was conversation residue. Reworded.
    - `pack.md` L181–182: **real bug.**
      - Checked against the case set with a script over both v7.19.0 files, the "missing
        `sortMethodChoice` is refused" rule refused **all 7 HTML entries**, RetroArch, Dolphin, PPSSPP,
        DuckStation and Eden among them.
      - The rule now applies to GitHub entries only. A re-run shows only MelonDS Nightly refused, in
        both variants, which matches the doc.
      - Also added the unknown `intermediateLink` step-key refusal (L185), and fixed the User-Agent
        wording to match `PROJECT_URL` being unset (L203).
    - `install.md`:
      - L16: `dumpsys` is used for RetroArch only;
      - L44: v1 signers are not read (the doc claimed they were);
      - L65: install uses `-r`;
      - L78: the shared-certificate match rule was missing;
      - L134–136: "blocked" vs "reported";
      - L159–168: cache layout. Added `cores/<abi>/` and `signers/`, and dropped `logs/`, which no plan
        writes; also removed from `cli.md` and impl-01 `Workspace`.
    - `retroarch.md` L24: the ABI fallback during a same-run install was missing.
    - `obtainium.md`:
      - L15: a missing `.sha256` is a warning;
      - L46: the import set is installed, not-blocked pack apps;
      - L66: the message matches the code.
    - `devices.md`:
      - L21: the warning claim;
      - L54: check 6 uses a scheme no app handles, as impl-00 does.
    - `cli.md`:
      - "no family", not "unknown";
      - exit code 2 includes declining `apply`.
    - impl-01:
      - `check_chipsets` named the second spelling, so its own test would fail;
      - `_check_devices` hard-coded `user=True`;
      - fixed `sortMethodChoice` / `fallbackToOlderReleases` on Obtainium's inline source (otherwise it
        was refused as Obtainium's default sort).
    - impl-02:
      - the `Http` parameter shadowed `user_agent()`;
      - private `_token` access is now a property;
      - removed a tautological assert;
      - fixed the sort rule and split its test;
      - expected counts: Task 6 13 → 12, Task 12 restored to 9 after a bad `sed`.
    - impl-03:
      - the fake `appops get` returned "", so the second-plan test would get exit 2;
      - `build_device_plan` is now shown in full;
      - an index fetch failure becomes a problem rather than aborting.
    - impl-04: impl-02's test device had to become `InstallingDevice`, or the import step sees Obtainium
      as missing.
  - **Structural checks:**
    - 30 of 30 "Expected: N passed" lines match the tests written, parametrize included;
    - 103 of 103 doc links and anchors resolve;
    - 139 doc references in the plans resolve, except the 7 forward references to
      `devices.md#recorded-properties`, a section impl-00 Task 1 creates (impl-01 depends on impl-00);
    - no TBD/TODO.
- 2026-10-12 12:45 CDT: done. Handed over without committing.

## Open / blocked

- The device checks (impl-00) need the four physical devices. Nothing has been run on a device yet,
  and every device-dependent fact is listed in `docs/devices.md#open-checks`.
- `reap.PROJECT_URL` stays unset until the repository is published, so the User-Agent has no URL until then.
- Not checked: whether the name `reap` is free on PyPI. It only matters when publishing.
- Commit, resolved later: `.gitignore`, `CLAUDE.md` and `docs/` were committed as `d368a53` on `main` (2026-10-12 14:32 CDT, on the user's "commit"), after the architecture doc
  and the move to `docs/topics/`. `plans/` and `tasks/` are gitignored.

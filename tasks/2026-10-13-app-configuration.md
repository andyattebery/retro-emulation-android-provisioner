# App configuration (revision 2): plan, then docs

## Status: In progress
Started: 2026-10-13 22:06 CDT · Updated: 2026-10-14 18:52 CDT
The core terms are settled (spec.md Terms) and applied to the docs and impl-05; the dry run holds. Everything
from 2026-10-14 12:18 onwards is uncommitted. Committed (2026-10-14, `04ad3c1`) and impl-04 merged. Next: a fresh session runs impl-05 (Handoff).

The start time is the first timestamp taken from the shell this session, when the plan was drafted.
The planning itself began a little earlier.

## Goal

Revision 2 configures the apps reap installs, as three features:

1. **declaring** settings (shared settings with a default scheme, per-app and per-core overrides, raw
   keys);
2. **knowing** each app's settings and how or whether each can be written (source scanners, a model
   probe, stored lists, mappings);
3. **writing** them on the device (a settings step).

The plan holds the decisions. This file holds the record.

## Decisions

Full table with the user's words: `plans/2026-10-13-app-configuration.md`. These are the turns that
shaped it, with the options that were rejected:

- **Agents reading app source ad hoc: rejected, and stopped mid-run.** Three Explore agents were
  launched to read about 18 apps' source with no plan. The user stopped them ("stop", repeatedly):
  "the solution to this is not reading all of the source for the apps. that is a huge waste of tokens
  and not repeatable". Later: "my only issue with you reading the source was that you were doing it
  without a plan. code that deterministically reads certains files like the other app does is fine".
  No findings from those agents were used.
- **A device scan as the main source of facts: proposed by me, then dropped.** The idea was to diff
  files on the device before and after a change. The user asked "why are you wanting to derive this
  from the device vs the source?". My answer:
  - adb reach depends on the storage class, not the app, so one device check covers every app;
  - the device can't see private storage at all, and source can;
  - device probes need the user for every setting.

  Switched to source scanners ("Source scanners").
- **`adb root` where the firmware allows it: rejected** ("No"). The spec's "Not doing: Root" stays.
- **`adb backup`/`restore` for private settings: not pursued.** It works only for apps targeting SDK
  below 31, needs a tap, and as I understand it clears the app's data first, which reap's safety rule
  forbids. I didn't verify the data-clearing part.
- **Storing only the keys the mapping uses (library-copy's diff-only approach): rejected.** The user:
  "the idea of the full dumps was that it was a record of all available settings so if a new
  universal/canonical setting was added it would know what was available. and any raw settings were
  validatable". The full list is stored, and a scan of the reviewed commit must reproduce it exactly,
  which keeps the scanner-quirk argument.
- **A full controller binding into every app: rejected** ("Only where needed"). A wrong full binding
  can leave an app with no input.
- **Display, shaders included: deferred to a later plan** ("shaders too. but i think this should wait
  for a later plan. i just want to make sure that this design can easily add new settings"). That led
  to settings as data, and a structural test that adds a made-up setting through data only.
- **The controller mode: a setting, not hard-coded** ("this should be a config with xbox as the
  default").
- **The earlier project's data** (`retro-emulation-scripts/discovered/apps/`, `cores/`,
  `device_specs.yaml`) is used for facts, and its design isn't copied. The user: "do not blindly take
  design cues from this ... that apps scanning was not architected well at all". Read only through
  summarising scripts: no whole files, except `device_specs.yaml` (402 lines, named by the user).

## Progress

- Before 22:06: research agents launched and stopped (above). No files changed.
- 22:06: the plan drafted around a device scan.
- 22:23: revised to source scanners, after the user's question.
- 22:26: revised to build on the earlier `discovered/` data (31 app files, 93 core files, read by
  script).
- 22:40: full setting lists stored, and raw keys validated against them.
- 22:51: shared settings decided, with the user's old default hotkeys.
- 23:02: ARMSX1–3 added; the controller facts read from `device_specs.yaml`.
- 23:08: the model probe added.
- 23:11: organised as three features.
- 23:20: display deferred, and settings as data.
- 23:24: the controller mode made a setting.
- 23:30: architecture diagram and package layers added.
- 23:32: plan approved. Copied to `plans/2026-10-13-app-configuration.md`, and this file created.
  Memories saved: `planned-source-scanners` (new); `reference-projects-not-patterns` (the named files
  added).
- 23:34: `main` had moved to `b3d1bdb` (impl-03 merged by the other session). Checked the docs diff
  since the session started: small changes to `architecture.md`, `spec.md`, `install.md` and
  `retroarch.md`. All edits below are targeted, on the current text.
- 23:35 to 23:44: phase 1 docs written:
  - `spec.md`: status line, two terms, features 12–14, the `reap-scan` line, and "Planned (later
    revisions)" cut to BIOS placement and display;
  - new: `topics/settings.md`, `topics/scanning.md`, `topics/writing.md`;
  - edited: `configuration.md` (none, validation, 10 key rows), `defaults.md` (ARMSX1–3, a Settings
    section, controller facts), `devices.md` (Controllers, check 9, the probe step), `install.md`
    (order of an apply, the all-files grant, var tree, state, the storage-access closing sentence),
    `retroarch.md` (intro), `architecture.md` (Shape note, "Where revision 2 plugs in" rewritten).
- 23:45: self-review.
  - Case set, counted from the files: 14 spec features, 13 default keys, 10 new key rows, 20 apps
    (8 file, 5 split, 7 private), 4 models, 4 routes. Each matches what the docs claim.
  - A scratchpad link checker, self-tested on planted bad links, found 0 broken links across `docs/`
    and the plan.
  - No TBD or TODO. `tests/test_architecture.py`: 3 passed.
  - Fixed from the slow read:
    - `settings.md` L68 ("In Xbox mode, west is X" mixed naming with keycodes), L87 (`modifier:
      none` didn't say each button then does only its hotkey), L96–100 ("main button" was vague);
    - `scanning.md` L24 (`preferences` was wrong for private files), L39 (a duplicate storage model),
      L61 (circular link via `retroarch.md`), L67 ("no source to scan" overstated);
    - `writing.md` L176 (a redundant sentence).

**Decided while writing the docs** (not in the plan as approved; for the user's review):

- **`apps.<key>.selected_folder`:** the plan said picker folders are "declared in config" without naming
  the key.
- **`controller` facts allowed in model and serial profiles:** M1 and M2 differ between units, per
  `device_specs.yaml`.
- **The all-files grant row in `install.md`,** with the check-7 sentence corrected: check 7 covered only
  RetroArch's and Obtainium's grants.
- **`architecture.md`:** the diagram went into "Where revision 2 plugs in", not Shape, and the new units
  stay out of the enforced layer table until their packages exist. The plan copy records this. The
  test accepts rows for units that don't exist, but such a row would claim code that doesn't exist.
- **Commands named in `scanning.md`:** `reap-scan apps scan [APP ...]`, `--reviewed`, `accept`;
  `reap-scan models probe`, `accept`.

- 23:51: renamed `picked_folder` to `selected_folder` (user: "use selected_folder instead of
  picked_folder"). It's in `settings.md`, `configuration.md` and this file.
- 23:51: phase 1 committed on `main` (user: "commit your changes"), staged by path:
  - `docs/spec.md`, `docs/architecture.md`;
  - `docs/topics/{settings,scanning,writing}.md` (new);
  - `docs/topics/{configuration,defaults,devices,install,retroarch}.md`;
  - `plans/2026-10-13-app-configuration.md`;
  - this file.

  `plans/2026-10-12-impl-04-obtainium.md`, modified by the other session's work, was left out.

- 2026-10-14 00:05: phase 2 started, on the user's "continue". The writing-plans skill is loaded.
  impl-05 is written first, and handed over alone before impl-06 and impl-07, because they use its
  formats (`reap.appdata`, the stored list).
- 00:05 to 00:18: `plans/2026-10-13-impl-05-app-scan.md` written, with 7 tasks: docs, `reap.appdata`,
  the git cache and release rules, RetroArch's scanner, compare, the CLI, and storing RetroArch's list.
  - **The RetroArch facts behind it** came from a bounded read of RetroArch v1.22.2 at commit
    `69a4f0ea1e8a`: a blob-less, shallow fetch into the scratchpad, then only the named files, at the
    lines the scanner parses. The files: `configuration.c`, `config.def.h`, `UserPreferences.java`,
    `platform_unix.c`, `AndroidManifest.xml`, `build.gradle`.
  - **Found in that read:**
    - `retroarch.cfg` sits in `getExternalFilesDir(null)`, the app's `Android/data` folder. The earlier
      data had its roots partly wrong;
    - `/sdcard/RetroArch` is the data folder (saves, states, system, config) when shared storage is
      writable;
    - the buildbot versionCode is the build time, so `reviewed` records a version name instead. Task 1
      fixes the docs to match.
  - **The plan was dry-run.** Its code blocks went into a scratch clone, extracted by a script:
    - the whole suite passed, 420 passed and 2 skipped, on 3.13 and on 3.11;
    - the real RetroArch scan gave 3,450 settings, `accept` wrote both files, the reviewed scan
      reproduced the stored list exactly, and a rescan reported "No change";
    - all of Task 1's replacement targets exist in the current docs.
  - **The dry run caught a gap.** Nine keys are read or written by name in direct
    `config_get_*`/`config_set_*` calls, five of which the earlier data had. The fix: a rule for direct
    calls, where a read call's type wins and code for other files (remap, autoconf, salamander) is left
    out. Fixed in the plan and re-run.
  - **Comparison with the earlier data:** 4,352 − 1,652 (labels and remap keys) + 750 (keyboard binds,
    per-player and per-port keys, four keys written by name) = 3,450. Every other earlier key is in the
    scan.

- ~00:20 to 07:53 (no stamps taken in between; the end time is from the shell): the user's review of
  impl-05.
  - **"you can set the location of retroarch's configuration file … some apps let you set where its
    data root is/individual things like configuration files".**
    - Checked in RetroArch's source first. RetroArch uses whatever `CONFIGFILE` its launcher passes. Its
      own icon passes `getDefaultConfigPath()`, which a private preference, `global_config_enable`,
      can change. ES-DE passes `%EXTERNALDATA%/Android/data/%ANDROIDPACKAGE%/files/retroarch.cfg` in all
      434 of its RetroArch commands (`resources/systems/android/es_systems.xml`, one grep).
    - Decided with the user: the scan records what decides each location (the app, a readable setting,
      a private choice, the launcher); for a private choice, "Known places, then ask"; for the launcher,
      "One file, the default".
  - **"some apps like PPSSPP have you pick the data root. which i want to set to a known like like
    /sdcard/Emulators/PPSSPP. the same concept as setting saves to /sdcard/Save Files or states to
    /sdcard/Save States".**
    - `folders.data` was added, defaulting to `/sdcard/Emulators/{app}`, with `{app}` taken from the
      mapping's new `folder`.
    - The saves and states defaults changed to `/sdcard/Save Files` and `/sdcard/Save States`.
    - `selected_folder` and `files.<file>` were removed, because setting the data folder covers what
      declaring it did.
  - **Docs updated directly, spec first:** `spec.md` (features 12 and 13), `scanning.md` (the stored
    list holds every scanned fact, Locations, the mapping's `folder` and `reviewed` version name,
    fetching, release rules, exit codes), `writing.md` (the lookup order, version names), `settings.md`
    (`folders.data`, `{app}`), `configuration.md`, `defaults.md`, `install.md`. This includes the
    corrections that were impl-05's Task 1. Links checked: 0 broken; no stale references; no TBD.
  - **impl-05 changed:**
    - its docs task is gone (the docs are done) and the tasks are renumbered 1–6;
    - `FileFact` gains `set_by`;
    - RetroArch's scanner records `CONFIGFILE` (the launcher) and `global_config_enable` (a preference)
      for `retroarch.cfg`;
    - the comparison reports a change to what decides a location, with a new test.
  - **Dry run again:** 421 passed and 2 skipped, on 3.13 and 3.11. The real scan: 3,450 settings,
    reproduces, no change, and `retroarch.cfg`'s `set_by` matches the real source lines
    (`platform_unix.c:1430`, `UserPreferences.java:58`).
  - Recorded in `plans/2026-10-13-app-configuration.md` as two decisions, one each in features 1 and 2.

- 07:53 to 08:03: the user's next review message, on the folder design.
  - **"/sdcard is an example. this should be a configuration value."** `device.storage` was added,
    defaulting to `/storage/emulated/0`, which is the form apps write; `/sdcard` links to it. Folders
    are relative to it unless they start with `/`. The defaults are `ROMs`, `BIOS`, `Save Files` and
    `Save States`.
  - **"not all apps support this concept … unless its just going to be null for most apps".**
    - Counted in the earlier data (`answers.data_root.placed_by`): 8 of 20 apps let the owner choose
      their data folder. They're ES-DE, PPSSPP, Azahar, Flycast, Vita3K (`config.yml: pref-path`) and
      ARMSX1–3.
    - Asked, the user chose "Per app, where supported". `apps.<key>.data_folder` is accepted only where
      the stored list says the data folder can move, and has no built-in value.
    - `folders.data`, `{app}` and the mapping's `folder` are gone.
  - **Moving files: "well you made up the safety rules. it should be a switch when running to move the
    files with it defaulting to warning".**
    - The fix: `reap apply --move-files` (it never overwrites; a name that's taken in both folders is
      reported and left where it was). Without it, `plan` and `apply` warn about files left in the old
      folder.
    - Spec feature 10, `install.md`'s safety rules and `writing.md`'s Safety now allow for the moves.
    - The "deletes no file" rule was my revision-1 proposal. The memory `no-invented-policy-rules` now
      records that the agent's own past proposals aren't the user's rules.
  - **Docs edited:** `spec.md` (features 10 and 12), `settings.md` (Folders, the new "An app's data
    folder"), `writing.md` (lookup order, the new "Moving files when a folder changes", Safety),
    `configuration.md`, `defaults.md`, `scanning.md`, `install.md`, `cli.md`. Links checked: 0 broken; no
    stale references.
  - `plans/2026-10-13-app-configuration.md`: the `folders.data` row was replaced by three decision rows,
    plus the shape and the table.

- 2026-10-14 ~08:10: the user asked whether data under `src/` is idiomatic. Answer: yes for run-time
  package data, read with `importlib.resources`. But `reap-scan accept` wrote through the installed
  package's path, which could be `site-packages`. impl-05 changed (user: "yes make that change"):
  - `reap-scan` writes into the source checkout at or above the current folder, or `--repo`, and
    refuses outside one (`_checkout_data`);
  - there's a new test, `test_outside_a_source_checkout_is_an_error`;
  - **not dry-run yet.**

- 2026-10-14 08:13: a new session picked up from the Handoff below, after the previous one ran out of
  context. Read `spec.md`, `architecture.md`, impl-05 in full, and the app-configuration plan.
- 08:13 to 08:17: **impl-05 dry-run again,** in a scratch `git clone --local` of `main` at `bc4d84f`.
  - The 13 code blocks were written by a script (path line, blank lines, then the fenced block), then
    the manual edits: an empty `scan/__init__.py`, `ScanError`, the `reap-scan` script, and the layer
    rows for layers 1 and 3.
  - 422 passed and 2 skipped (the live test) on 3.13.16 and on 3.11.17. Per task: 10, 6, 14, 8 and
    11, as the plan says.
  - `python -m reap.scan --help`, and `reap-scan apps --help` after `uv sync`, both exit 0.
  - The real scan of RetroArch v1.22.2 (`69a4f0e`) gave 3,450 settings. `accept` wrote both files,
    `--reviewed` reproduces, and a rescan says "No change".
  - The checkout rule, run for real: outside a checkout, `reap-scan: error: no reap source checkout at
    or above …` and exit 1; with `--repo`, it works; from `docs/` inside the checkout, it finds the
    checkout.
- 08:17: **two gaps found while checking, both fixed:**
  - the checkout rule was in impl-05 but not in the docs. It's now in `scanning.md` "Running it";
  - impl-05's `FileFact` docstring cites `scanning.md#locations`, which exists only in the review's
    uncommitted docs. impl-05's Prerequisite now says those docs must be committed on `main` before its
    branch is created. `bc4d84f` alone isn't enough.
- 08:17: impl-04's branch (`impl-04-obtainium`, 2 commits ahead of `main`, run by another session)
  touches none of impl-05's files.
- 08:20 to 08:29: the user: "the plan is written for an agent. which is fine but its hard for me to know
  what it really is doing or the design. i'm most interested in the architecture/design", and "what is
  the schema for the json". Answered in chat, with the schema taken from the dry run's real
  `retroarch.keys.json` (3,462 lines; 3,450 settings, all in `retroarch.cfg`; 554 with a default, none
  with `allowed`; 10 types). Saved the memory `plan-review-design-view`.
  **Design questions raised, waiting on the user** (plan line numbers as of 08:29):
  1. **`facts` has no schema, but later code reads most of it:** `storage` (grants, `install.md:122`),
     `first_run` (`writing.md:111`), `controllers` (`writing.md:119-142`), `data_root`
     (`configuration.md:132`, `writing.md:58-61`). `load_stored` checks only that `facts` exists, and
     `accept` reads only `version.name` (L2131). Proposed: typed fields in `reap.appdata`, like `FileFact`.
  2. **A bug, shown in the scratch clone:** `compare` drops only a fact's top-level `where`
     (`_without_where`), so a moved line inside `data_root.set_by` is reported as Changed. That breaks
     L69 ("Line numbers in `where` never count") for the 8 apps whose data folder can move. No test
     covers it. Item 1 would fix it; so would a recursive strip.
  3. **No type vocabulary:** RetroArch's list uses 10 types. impl-07 checks raw values against `type`
     (`settings.md:182`), and `load_stored` accepts any string.
  4. **`first_run` and `imports` aren't read from source:** they're constants in the scanner
     (L1264-1265), with no `where`. `scanning.md:40` says every fact has its file and line. Proposed:
     move asserted facts to the mapping, which people own.
  5. **Minor:** L63 says every JSON object has sorted keys. The top level has a fixed order instead.
- 08:30 to 08:48: the user: "do the fixes", and asked how closed-source apps will work ("i think some
  have configuration that can be accessed via adb. those will probably need some device based scanning
  and stored in this schema too"), pointing at the earlier `duckstation.json`.
  - **Case set, from a script over the 31 earlier app files:** 7 have no scanned source (citra, daijisho,
    duckstation, nethersx2, redream, swiff, x360-mobile). In reap's catalog only DuckStation and
    NetherSX2: both keep settings private (a pushed `settings.ini` ignored; nothing written anywhere
    reachable), and both have data folders adb reaches (DuckStation: `bios/`, `memcards/`,
    `savestates/`, `shaders/` in `Android/data`; NetherSX2: 15 app-external folders). redream, closed and
    not in the pack, has a reachable `files/redream.cfg` (50 `key=value` lines, Nova 2026-09-18); its
    earlier provenance points at a test fixture.
  - **Found while designing the fixes,** from the docs the schema serves:
    - `settings.md:172-174` addresses a raw key as the file, then its place (section and key for INI,
      nested keys for YAML, TOML and XML). impl-05's `Setting` had no place, because RetroArch is flat;
    - `scanning.md:27-28` promises "whether adb can reach that file", which nothing recorded;
    - RetroArch's real source (bounded read through the scratch clone's cache): the data folder has
      three cases in `platform_unix.c`'s `switch (storage_permissions)` (`<SDCARD>/RetroArch`, the
      `EXTERNAL` folder, the private app folder), and both paths arrive as launcher intent extras
      (`SDCARD` L1523, `EXTERNAL` L1567). `retroarch.cfg` is in `getExternalFilesDir(null)`, else
      `getFilesDir()` (private). The plan's scanner asserted the second data root and missed the third.
  - **Decided (fixes 1-5 as the user accepted them, made consistent):**
    - the stored list becomes a closed, typed schema in `reap.appdata`: `version`, `storage`,
      `data_folder` (a `Location`), `controllers` (`auto_map`, `modifier`); `files` with a `Location`;
      settings as a list of `{file, key: [place], type, default, allowed, where}`;
    - closed vocabularies, checked when a value is built: types, formats, roots (`app_external`,
      `private`, `shared:<folder>`), `set_by` kinds, storage models, `auto_map`;
    - every setting's file must be one of the scan's files, so private preferences are declared as a
      file whose root is `private`;
    - loading refuses a stored list that isn't byte for byte what `accept` writes, so "never edited by
      hand" is checked, not just stated;
    - asserted facts leave the stored list: `first_run`, `imports` and `chords` belong in the mapping
      (impl-08 defines their shape; phase 3 fills them in);
    - "the data folder can move" means a setting, a preference or a folder pick decides it. A launcher's
      choice doesn't count;
    - `compare` strips `where` at every depth, with a test for a moved line inside a location.
  - **Closed-source apps: answered with a proposal, not built.** A device probe would write the same
    two files, with device provenance. It waits for the user's yes.
  - **Open, parked:** whether ES-DE passes `SDCARD` and `EXTERNAL` when it starts RetroArch. If it
    doesn't, RetroArch started from ES-DE could keep its data in `Android/data`. Not checked; it
    matters for impl-08 and impl-09.
- 08:48 to 08:53: **docs edited for the fixes** (uncommitted): `scanning.md` (the stored list section
  is now the schema: fields, locations, keys as places, the type vocabulary, a RetroArch example; the
  mapping holds `first_run` and chords; "can move" defined under Locations; scan step 3 and compare
  step 4), and `writing.md` (first run and chords come from the mapping). The example's line numbers
  were checked against the source, after two guesses turned out wrong (switch L1670;
  `input_autodetect_enable` L2175).
  - **Code started in a scratch copy only:** a rewritten `reap/appdata.py` in the scratchpad's
    `work05/`. Not run, and not in the plan.
  - **08:53, the user: "wait on the code. there are still more design issues".** Stopped. The plan
    hasn't changed; the fixes resume after the design discussion.
- 08:55 to 09:12: the user: "you are re-discovering things the previous app took 5 tries to handle",
  naming storage modes, config files that move, and folders whose storage model (SAF) decides how
  they're picked. They asked to "list/evaluate what the old and new schemas model ... and see what's
  missing". **Written up in `plans/2026-10-14-app-facts-review.md`,** for their decisions.
  - **Method:** a schema-inventory script (scratchpad `tools/schema_inventory.py`) over all 31 app and 93
    core files of the earlier data: every field path, count, type and small enum. Then classification
    scripts over reap's 19 catalog apps that have a file. The old project's code wasn't read.
  - **Main findings:**
    - storage is a set of capabilities: 9 apps request all-files, 7 cap a permission with
      `maxSdkVersion`, 8 use the picker, and the legacy flag works only for RetroArch;
    - a key in a writable file reaches `folders.bios` in 2 apps and `folders.saves` in 5. Most apps fix
      them inside their data folder;
    - SAF folders need the picker's grant;
    - Cemu's config appears only on exit;
    - RetroArch's buildbot and Play Store "Plus" builds share `com.retroarch.aarch64` but target 28
      and 35 (`build.gradle:41`, `:53`, `:84`-`:90`).
  - Links checked in the review, `scanning.md` and `writing.md`: 0 broken.
  - **Waiting on:** the user's answers to the review's section 5. impl-05's code stays paused.
- 09:12 to 09:41: **the user's answers:**
  - 1–3, 5 and 7: "yes";
  - 4: "the folders should be moved to the shared location if they can be. otherwise the bios files
    should be copied to where the app expects them";
  - 6: "idk, try to gracefully close the app?";
  - 9: "i guess";
  - on provenance: "the new app should just keep track of enough to know how to check for changes between
    versions and know the facts".

  Recorded in the review's section 5 and in three decision rows of `plans/2026-10-13-app-configuration.md`.
  - **Applied to the docs:**
    - `spec.md`: features 12–14, BIOS placement, the date;
    - `scanning.md`: the schema v2 section, the mapping, Locations, apps with no public source, scan and
      compare;
    - `settings.md`: Folders, the picker, secrets, enum values;
    - `writing.md`: the build check, the file route by conditions, closing an app, a new Folders
      section, safety;
    - `install.md`: storage access worked out per device, the all-files row;
    - `configuration.md`: secrets in `config show`;
    - `retroarch.md` and `architecture.md`: force-stop becomes the gentle close.
  - **Schema v2:**
    - `format`, `build`, `source`, `version`;
    - `storage` as what the app asks for, with `maxSdkVersion` and `picker`;
    - locations as roots with `path`, `when` (`default`, `shared_access`, `chosen`, `fallback`),
      `volume` and `sdk`;
    - `folders` per purpose;
    - files with a path and a location or `data_folder`;
    - settings with enums, labels, `secret` and `list`;
    - **no line numbers**, following the provenance answer. The scan still reports them.
  - **Checked against the case set** (review section 6). Every one of the 19 apps fits, apart from four
    cases that each need a small addition, all proposed:
    - ES-DE's "volume root";
    - melonDS's saves beside the ROM (`use_rom_dir`, default true);
    - firmware that the app installs itself (Vita3K, Eden, ARMSX3);
    - ARMSX1–3's three first-run choices, whose roots are unknown.
  - **Verified in RetroArch's source on the way:**
    - `playStorePlus` shares `com.retroarch.aarch64` with `aarch64` but targets 35 (`build.gradle:41`,
      `:53`, `:84`-`:90`);
    - the picker code exists (`platform_unix.c:616`, under `HAVE_SAF`), but whether the buildbot build
      enables it is open;
    - BIOS, saves and states default to `system`, `saves` and `states` under the data folder.
  - **Fixed in the read-through:** `plan` must not close apps, since it changes nothing, so only `apply`
    closes them. Also three wording inconsistencies in `scanning.md`.
  - Links: 0 broken across 15 docs and plans.
  - **My readings, flagged to the user:**
    - saves and states that an app fixes stay put (the answer to 4 named BIOS files only);
    - BIOS copying is the planned BIOS placement feature, and its timing is the user's call;
    - the gentle close is Home, wait, force-stop. Whether that's enough for Cemu is a device check;
    - the device probe for closed-source apps is taken as accepted in principle.
- 09:41 to 09:58: **the user on the flagged readings:**
  - saves and states stay put: "yeah, i guess that's all we can do";
  - BIOS placement: "only do now if it will affect this work". It doesn't affect phase 2, because the
    stored list already records where each app expects BIOS files, so it stays a later plan;
  - the device probe: "yeah its all that we can do".

  They also asked: "so how is all of the storage permission stuff being discovered? source? app
  manifest? on device?"
  - **Checked in the code for the answer:**
    - `reap.apk.axml` reads only the package, both versions and `minSdkVersion` (`_WANTED`, L15);
    - `DeviceFacts.sdk` comes from `ro.build.version.sdk`;
    - the grants step reads `granted=true` from `dumpsys package` and the app op from `appops get`
      (`install/grants.py:31-33`).
  - **Found while answering: a path key needs shared access.** On a device where the app has only the
    picker, a path written into its config gets it nothing. Dolphin (SDK 37, no all-files) has
    memory-card path keys it can't use for `/storage/emulated/0/...`. `writing.md`'s Folders section was
    rewritten with access as the first question, and the `settings.md` summary line to match.
  - **Answered with a proposal, not built:**
    - read what the app asks for from the APK manifest reap already downloads and parses;
    - read the effective state on the device;
    - keep only code behaviour (location conditions, `picker`) from source.

    Waiting for the user's answer.
- 09:58 to 10:12: **the user: "if that truly is the best place for it yes."** They added: "this does
  mean the steps need to be well defined since those will have to happen before the config writing".
  And they asked: "should each app just have one class and different interfaces for these concerns
  (config writing, device reading, etc) or should these be completely seperate".
  - **Checked that it truly is the best place.** reap downloads and inspects every wanted APK on each
    run (`install.md`, Download and inspect).
    - **Refined:** for an installed app the device is the truth, not the APK. Android has already
      dropped permissions above their `maxSdkVersion` and decided legacy storage, as `dumpsys package`
      and the `LEGACY_STORAGE` app op show.
    - The APK is the prediction, for `plan` before install.
  - **Docs:**
    - `install.md`: Download and inspect reads the storage facts; Storage access says where each fact
      comes from;
    - `scanning.md`: `storage` leaves the stored list, apart from `picker`; `build` gains `target_sdk`
      as the build check's fingerprint;
    - `writing.md`: the settings step's order per app (build, access, locations, read, changes,
      write); the build check uses `build.target_sdk`;
    - `devices.md`: open checks 10 (the device reports storage access) and 11 (Cemu and the gentle
      close).
    - Links: 0 broken.
  - **The architecture question: answered with a recommendation, waiting for the user.** The
    recommendation:
    - keep the concerns separate, as `architecture.md` already says ("There is no adapter per app");
    - per-app knowledge is data (the stored list and the mapping);
    - per-app code only in scanners (maintainer side) and in named handlers for real quirks;
    - a new, small storage-access unit, shared by the grants and settings steps.

    `architecture.md` is unchanged until the user picks.
- 10:12 to 10:27: the user asked whether everything discussed is in a file, or some only in the chat.
  - **Checked by reading the review end to end.** Four gaps:
    - section 6 still described storage as stored-list facts;
    - section 2.4's counts ignored the access rule;
    - the user's later answers weren't in it;
    - the storage-source comparison and the architecture question were only in the chat.
  - **Fixed:**
    - a new section 7 in the review: 7.1 storage sources, 7.2 a path needs access, 7.3 the
      follow-ups and the step order, 7.4 the open architecture question with the recommendation;
    - notes in 2.4 and 6, and a new intro;
    - this Handoff now describes the extraction script, rather than pointing at a scratchpad path a new
      session won't have.
  - **Still only in a scratchpad:** the extraction and schema-inventory scripts. The method is described
    here and in the review.
- 10:27 to 10:29: **the user: "keep them separate".** The architecture question is decided: no class per
  app.
  - **Recorded:** review 7.4 marked decided; a bullet in the app-configuration plan's Architecture section.
  - **`architecture.md`, "Where revision 2 plugs in":**
    - the decision with its reasons;
    - the new `reap.access` unit (layer 3, shared by the grants and settings steps);
    - `reap.apk` and `reap.device` growing;
    - the per-app order in the diagram;
    - a `FakeDevice` seam for `dumpsys package` and `appops get`.

    The enforced layer table is unchanged, because units join it in the change that creates them.
  - `tests/test_architecture.py`: 3 passed. Links: 0 broken, after fixing one anchor of my own.
  - **The design questions raised so far are all answered.** impl-05's code stays paused until the user
    lifts "wait on the code".
- 10:29 to 10:43: the user: "i think you need to read plans/2026-10-14-app-facts-review.md and reallly
  think through all of these concerns and verify that the schema and approach trully handles this".
  Verification written as section 8 of the review.
  - **Case set:** 12 dimensions, 9 decisions, 4 gaps, 4 follow-ups; 19 apps with data plus WatermelonDS.
    The catalog maps one package per app (`defaults.yaml:80-89`).
  - **Docs read end to end:** `writing.md` in full; the relevant ranges of `scanning.md`, `install.md`,
    `configuration.md`, `settings.md` and `architecture.md`; the plan's phases.
  - **New fact:** `watermelonds` is `me.magnum.melondualds`, which the old data lists as a build from
    melonDS's repository. That contradicts `scanning.md:334`.
  - **Findings F1–F8:**
    - F1: a build is one package, and a mismatch should write with a note rather than skip, per the
      user's earlier "Write, with a note";
    - F2: a chosen root doesn't name its `set_by` entry;
    - F3: access is per volume and per read/write. Under Android's 4.4 rule, legacy apps can't write a
      removable volume, and the user's devices use SD cards;
    - F4: a data folder changed by a by-hand pick has a window where reap's value isn't in effect yet;
    - F5: `picker` is unknown for device-probed apps;
    - F6: cores need file-name templates, and `library_name` belongs in the stored list;
    - F7: the mapping's schema, the device probe and `reap.access` have no plan slot;
    - F8: stale text in `install.md:122,124`, `writing.md:40,175`, `settings.md:120-121` and
      `scanning.md:334`.
  - **Also:** 7 smaller findings; device checks 12–15 proposed. They're in the review only, not yet in
    `devices.md`.
  - **Nothing fixed yet.** Waiting for the user on F1, F3, F4 and F7. Those are design calls; F8 is
    wording.
- 10:43 to 11:15: **the user's answers:**
  - F1: "yea write with a note";
  - F7: "yeah those plans are fine";
  - F3, a question: "that's not the case with SAF right?";
  - F4, a question: "how does reap know what folder is currently in use? i thought these apps kept that
    in perferences or private data".
  - **Applied:**
    - F1: `build` has one `package`, and a mismatch is written to with a note, in `scanning.md` and
      `writing.md`;
    - F7: slots for the device probe (impl-06), the mapping's schema (impl-07), and `reap.access` with
      the grants change (impl-08), in the plan's phases;
    - F8: `install.md` grants rows, `writing.md:40` and the BIOS-copying wording, `settings.md`, and
      `scanning.md`'s WatermelonDS row.
  - **Correction on the way:** Pico8 also targets SDK 28 and asks for read/write (old data), so it's
    named beside RetroArch in the legacy grant row.
  - **Answered, not applied** (the questions aren't work orders); both answers are in the review's
    section 8:
    - F3: yes, the picker works on the SD card. The restriction only hits path routes there;
    - F4: reap can't read the choice. Proposed instead: evidence, meaning the app's own file in the
      folders reap knows, plus the picker grant if `dumpsys` shows it.
  - **Waiting:** F2–F6 for the user's confirmation.
- 11:15 to 11:42: the user: "sure apply those. but the whole point of this conversation right now is that
  there are so many dimensions and combinations to this. and the same app can support multiple for
  different things (the app root vs paths for like saves). i just want to model all of this in a sane
  way".
  - **Done: one model, places, instead of F2–F6 as patches.**
    - Each place has `default` (alternatives with base, path, when, volume, sdk), `choices` (setting,
      picker with `kept`, preference, first_run, launcher) and `marker`.
    - Three rules apply to every place: what the app can reach (per volume), where a place is now
      (evidence for private choices), and moving it to your folder (first working choice).
  - **Docs:**
    - `scanning.md`: the stored list's `places` replaces `picker`, `data_folder`, `folders` and `files`.
      The Places section is new; Locations is gone; Cores gets `retroarch:<place>` and `library_name`; the
      probe asks for choices;
    - `writing.md`: Places, with three rules, replaces Folders. The file route and the step order refer
      to it, and `state.json` keeps where a marker was last seen;
    - `install.md`: a By volume table (legacy storage writes an SD card only in its own folder; all-files
      is check 14);
    - `settings.md` and `architecture.md`: links and wording.
  - **Corrected on the way:**
    - section 8's smaller finding said melonDS picks each BIOS file. The old data has two BIOS folders
      (`bios_dir`, `dsi_bios_dir`); the per-file picker is Xemu's (`flash`, `hdd`, `mcpx`);
    - `first_run` choices work only before the app first runs.
  - **Verified:** RetroArch's `system_directory`, `savefile_directory`, `savestate_directory`,
    `rgui_config_directory` and `global_core_options` (default false) exist in the real scan.
  - Review section 9: the model, how it absorbs F2–F6, and all 19 apps as places. Every case fits, and
    what's left are facts for scanners: ARMSX's first-run roots, the both-volume apps, NetherSX2, the `?`
    cells.
  - Decision row added to the app-configuration plan. Links: 0 broken.
  - **Not done yet:**
    - device checks 12–15 are now in `devices.md`, because `install.md` and `writing.md` cite them;
    - impl-05's code waits for the user to lift "wait on the code".
- 11:42 to 12:07: the user, on RetroArch's per-system, per-game and per-directory config files ("will
  matter for setting things like the per system nintendo layout and shaders").
  - **Verified in RetroArch's source** (`configuration.c`):
    - overrides at `:4577`, layered core, then folder, then game, keyed by `library_name` (`:4586`);
    - remaps at `:4868`: the most specific only (`goto success`), with an optional controller folder;
    - the switches' defaults from the scan.
  - **The places model gains `scope`, path names, `keys`/`like` and `layering`** (`scanning.md`), and
    `writing.md` says how core files are written and how folder and game files are read.
  - **Case set:** 6 of 24 default cores serve several systems, plus Dolphin and Flycast. Each group shares
    a maker, so a per-core layout suffices. Per system matters for display, and for RetroArch it depends
    on the ROM layout.
  - Review section 10 records it all. **Asked:** a `systems.<id>.settings` scope (now, or with display),
    and whether RetroArch's scoped places and remap keys go in impl-05 or impl-09.
- 2026-10-14 12:18 to 12:27: a new session picked up from the Handoff. The user: "before revising impl-05,
  check the places model against review section 9". **Checked:** `scanning.md` Places (L107-203) and the
  example (L87-93), and `writing.md` Places (L142-200), against section 9's model table (L789-818), its
  three rules, F2–F6 (L821-835), the 19 app rows (L844-870) and section 10's four additions (L897-902).
  - **Holds:** every value in section 9's table is in `scanning.md` (bases L130-136, `when` L138-142,
    `volume`/`sdk` L143-144, choices L145-151, marker L152-153); the three rules are `writing.md`
    L147-151, L153-177 and L179-195; F2–F6 each have their place (`kept` L147; per volume L149 and L185;
    `state.json` L165; picker per place L147 and the probe L250; `{library_name}` L137,
    `retroarch:<place>` L235, `global_core_options` L197). Section 10's additions are L155-168. All 19
    rows fit, checked one by one.
  - **Gaps, all shapes the code needs that the doc leaves open:**
    - G1: several places for one purpose (melonDS's two BIOS folders, Xemu's three BIOS files, Vita3K's
      three firmware folders, Dolphin's `GC` and `Wii` saves). L114-120 give one name per purpose and
      `places` is keyed by name, so `settings.folders.bios` can't find them all. Decided: a `purpose`
      field (`data`, `bios`, `saves`, `states`, `roms`, `firmware`), names free;
    - G2: a `setting` choice on a `list` key (Dolphin `ISOPath{n}`, Eden's game folders): L146 and
      `writing.md:185` speak of one path. Decided: reap adds your folder to the list;
    - G3: `at_volume_root` (L170) is named, not defined. Decided: a boolean on the place; the place sits
      at its `path` directly under a volume, so only the volume can be chosen;
    - G4: `when` at two levels (alternatives L138-142; place-level L168, L197-198). Decided: one `when`,
      on alternatives. "Read only while a setting is on" is an alternative with `when: setting`; a place
      with no alternative that holds isn't in use;
    - G5: `keys` (L162) has no shape. Decided: `own`, `cores` (core options come from the cores' lists),
      or the name of the file place whose keys it takes;
    - G6: compare (L272-277) still says "key or file", "location", "picker, data folder, folders".
  - **Source for the revision:** the earlier session's scratchpad (`6f0ab90c…/scratchpad/dry05`) still
    holds RetroArch's blob-less git cache and `probe/` has `configuration.c`, `platform_unix.c` and
    `UserPreferences.java` from v1.22.2.
- 12:35: **docs edited** (uncommitted), spec first:
  - **Handoff item 1a, per-system settings:** `spec.md` feature 12 (one line); `settings.md` (the shape,
    "Overrides for one app, core or system", with the system beating core and app, and where a system's
    settings go); `configuration.md` (key reference row, validation); `writing.md` (ES-DE and RetroArch's
    cores: `scope: content_folder` with `{content_folder}` the system's folder under `folders.roms`).
    The anchor `#overrides-for-one-app-or-core` became `#overrides-for-one-app-core-or-system`, in its
    two references.
  - **Handoff item 1b, the ROM layout:** `settings.md` Folders says `folders.roms` is laid out as ES-DE's
    system folders; the gate items in `plans/2026-10-13-app-configuration.md` (phase 4, "Open until the
    gate", and the sub-folders line) are gone, and a decision row records the per-system override.
  - **G1–G6 from the check,** in `scanning.md`: `purpose` on folders (names free, `places` keyed by
    name); `keys` is `own`, `cores` or a file place's name; one `when`, on alternatives; `at_volume_root`
    defined; `list` has `first` and `count`; compare speaks of settings and places. The example gained
    `config`, `core_options` and `core_override`. `writing.md`'s `setting` row covers a `list` key.
  - Links: 0 broken across `docs/` and `plans/` (the checker's 8 hits are architecture.md table rows
    quoted inside impl-05's code blocks).
- 12:35 to 13:21: **impl-05 revised to the places model and dry-run.**
  - **The plan** (`plans/2026-10-13-impl-05-app-scan.md`, rewritten in full): Task 1 is the closed schema in
    `reap.appdata` (vocabularies as tuples, every dataclass checked in `__post_init__`, cross-references in
    `Facts`, a fixed dump order, loading that refuses anything but `dump_stored`'s bytes); Task 2 unchanged;
    Task 3 is RetroArch's scanner with 17 places (`data`, `retroarch.cfg`, five folders, nine scoped places,
    `global_options`) and the remap files' 823 keys under `core_remap`; Task 4 compares settings and places
    and reproduces by text diff; Task 5's CLI reports a `ValueError` from a scanner as a scanner problem;
    Task 6's expected counts are from this dry run. Places are read as shape checks on the functions the
    code states them in (tokens present, else `ScanError`), with the facts' line numbers in the task's
    header, not as a C parser.
  - **Decided while writing it,** beyond the check's G1–G6: a `when: setting` alternative takes `if`, a
    list of conditions that must all hold, because a per-controller remap is read only while both
    `auto_remaps_enable` and `input_remap_sort_by_controller_enable` are on (`configuration.c:4899`); the
    remap keys are listed once, under `core_remap`, and the folder and game remaps take `keys: core_remap`;
    the global core-options file is its own place, `global_options`, beside `retroarch.cfg`. `scanning.md`
    says so (`if`; the example).
  - **Dry run,** in a scratch `git clone --local` (`dc5d3bcb…/scratchpad/dry05b`), the 13 code blocks
    written by the extraction script, then the manual edits. Three fixes went back into the plan: `Facts`
    sorts its settings so a loaded list equals the scan; a YAML key path with `{n}` must be quoted in the
    test; a folder's `where` is its `fill_pathname_join` line.
    - 441 passed, 2 skipped on 3.13 and on 3.11 (373 before; 17 + 6 + 25 + 8 + 12 new).
    - the real scan of v1.22.2 (`69a4f0e`), with the earlier session's git cache copied in: **4,273 settings
      in 17 places** (3,450 in `retroarch.cfg`, 823 in `core_remap`); `accept` wrote both files (4,302
      lines); `--reviewed` reproduces; a rescan says "No change". 12 secrets, `cheevos_password` to
      `youtube_stream_key`.
    - `python -m reap.scan --help` exits 0.
- 13:38: the user asked whether the docs held enough about the apps, or more research was needed. Answer:
  not confident. The check's case set was section 9's table, built by me from the old data; only RetroArch
  has been read at source, and it exercises none of `none`, `first_run`, `picker` kept privately,
  `beside_rom`, `at_volume_root`, an `sdk` range or a marker. **Decided** ("ok do that"): phase 3 starts
  with ES-DE, PPSSPP and melonDS, and the schema's `format` is unstable until they reproduce; a bump
  re-accepts every stored app in the same change. In `plans/2026-10-13-app-configuration.md` (phase 3, its
  verification, and a feature 2 decision row).
- 13:40 to 13:48: the user: "review the docs for conflation of terms ... before continuing we need to decide on
  some core terminology". **Review written as section 12 of the facts review:** 21 terms with several senses,
  each with lines (`setting` has six; `place` means both a folder-or-file and a key's position in a file;
  two JSON fields named `default` with different types; `shared` is both a setting and storage), one stale
  reference (`writing.md:77` "Locations"), and a proposed set of core terms with the renames each implies.
  Nothing renamed yet: the user decides. The rename is cheap now and expensive after impl-05 runs.
- 13:50 to 14:08: **the terms applied** (user: "yeah, 1" for `input` over "pad"; "the rest of your suggestions
  are fine. make those changes now"). `spec.md` Terms is the glossary. Renames across the topic docs,
  `architecture.md`, and impl-05's prose and code: setting (reap's own) / key (an app's, by key path);
  stored scan (`<app>.scan.json`, field `keys`); place `at` and `moved_by` (`by`: `key`, `picker`, …);
  `keys_from` for whose keys a file holds; `input` (`autodetect`, `modifier`) for the app field; type
  `keyboard_key`; instruction and actions for the two kinds of non-pipeline step; tier for the waterfall;
  "the earlier project" for retro-emulation-scripts; `<app>`, `<core>`, `<system>` placeholders.
  - **Dry run repeated** in the scratch clone after the rename: 441 passed, 2 skipped on 3.13 and 3.11; the
    real scan gives 4,273 keys in 17 places, `accept` writes `retroarch.scan.json`, `--reviewed` reproduces,
    rescan "No change".
  - **New test** `tests/test_docs_terms.py` greps `docs/` for the dropped phrasings; it passes. Suite: 374.
  - Not renamed: the app-configuration plan's and the review's earlier sections, which are records and hold
    the user's words; a note at the top of the plan maps old terms to new.

- 2026-10-14 18:52 CDT: **impl-05 run and merged** (`a8ba628`; record in `tasks/2026-10-14-impl-05-run.md`). Suite 490
  passed, 2 skipped. What differs from the plan: `GitCache.fetch(url, ref, commit)` keyed on the listed commit;
  RetroArch's scanner release-checks its key families and gradle blocks; the stored scan has **5541 keys** (the
  1,268 `*_label` keys are read from `retroarch.cfg`, never written) in 17 places, four purposed folders;
  `compare` renders changes as JSON and makes a used key the scan lacks Broken with no stored scan; `accept`
  writes `reviewed` first and survives an unreadable stored scan. Parked for the user: `accept --reviewed`
  (before phase 3's first scanner fix); the ten `SETTING_PATH` keys that aren't paths (impl-07 must not check
  them as paths). The user: "ok merge and continue" → phase 3, ES-DE first.

## Handoff

impl-05 is merged (`a8ba628`; the suite on `main` is 490 passed, 2 skipped). For a fresh session, the next step is
phase 3's first scanner (step 3 below); step 1 is done and kept for the record.

1. **Run `plans/2026-10-13-impl-05-app-scan.md`** as its header says: superpowers:subagent-driven-development,
   one fresh Opus subagent per task, branch `impl-05-app-scan` from `main` in a worktree. Its Prerequisite
   holds. Task 6 needs the network. Each implementer commits on the branch (the user's standing words are
   quoted in Global Constraints). Merging needs the user's word.
2. **Before the worktree is removed,** copy its `tasks/` and `plans/` files to the main checkout, then ask.
3. **Then phase 3's first three scanners,** ES-DE, PPSSPP and melonDS, one task each, with the schema's
   `format` unstable until they reproduce (`plans/2026-10-13-app-configuration.md`, phase 3).
4. **Then impl-06 and impl-07,** each with superpowers:writing-plans and a design view first.

Read first: `docs/spec.md` (Terms is the glossary), `docs/architecture.md`, `docs/topics/scanning.md`, the
plan. The review (`plans/2026-10-14-app-facts-review.md`) sections 9–12 hold the decisions; this file's
Progress from 2026-10-14 12:18 holds the record. The dry run's scratch clone is disposable and not needed.

## Open / blocked

- **The user's review** of the 2026-10-14 decisions, the doc edits and impl-05 (Handoff 1). Nothing from
  today's sessions is committed.
- **Open checks** (`devices.md` 10–15): ES-DE and `SDCARD`/`EXTERNAL`; whether RetroArch's buildbot build
  enables `HAVE_SAF`; Cemu and the gentle close; whether `dumpsys` shows picker grants.
- **The gate items in the plan:** automation and app imports. The ROM layout is decided (ES-DE's system
  folders); ES-DE's custom systems stay open.
- **For impl-09:** when `global_core_options` is on, a core's options go to RetroArch's `global_options`
  place, not `core_options`; the writer picks by the switch.

# App configuration (revision 2): plan, then docs

## Status: Blocked
Started: 2026-10-13 22:06 CDT · Updated: 2026-10-13 23:51 CDT
Phase 1 (docs) is committed, with the user's one change (`selected_folder`). Phase 2 (the impl-05 to
impl-07 plans) waits for the user's word.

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

## Open / blocked

- **Phase 2** (writing the impl-05, impl-06 and impl-07 plans) waits for the user's word.
- **The gate items in the plan:** automation, app imports, the ROM folder layout.

# Backlog

Every item a run or a review left over, in one place. A run is not done until its leftovers are here, and its
final message links the lines it added. Each plan's pre-flight lists the lines that touch the plan's files. A line
leaves when its item is done or dropped (git keeps the history). One line per item: date, the run it came from,
the item, and where the detail is.

## Waits on the user

- 2026-10-20 impl-06: Task 5 of `plans/2026-10-19-impl-06-model-probe.md`, the device probe for an app with no public
  source (`reap-scan apps probe`, `Source`'s device form, format 6, `accept --reviewed`), was not run: the user wanted
  "configure these manually" without a probe, which the `by_hand` mapping block now gives DuckStation and NetherSX2.
  The probe is still what would give them places (where saves live) and keys for `raw`; run it when those matter.
  (tasks/2026-10-20-by-hand-without-a-scan.md)
- 2026-10-20 by-hand-without-a-scan → phase 6 on a device: DuckStation's and NetherSX2's `by_hand.where` are coarse
  ("in <app>'s settings"); the earlier project recorded no settings facts for either, so the screens that hold the
  hotkeys and the face-button layout are unknown until someone looks in the app and refines the text.
  (tasks/2026-10-20-by-hand-without-a-scan.md)
- 2026-10-17 impl-07: `esde` is not in `defaults.yaml`'s `apps`, so `apps.esde.raw` or `apps.esde.data_folder`
  passes every tier and then fails "needs a `pack_id`". A gap for extra APKs with settings; needs a decision on how
  an extra APK enters the catalog. (tasks/2026-10-16-impl-07-settings.md)
- 2026-10-17 impl-07, updated 2026-10-19 impl-06: split `reap.appdata` (about 1,540 lines: the stored scan, the
  settings list, the mapping schema, `Apps`, and since impl-06 the controller facts) into a package with `scan.py`,
  `settings.py`, `mapping.py`, `controller.py`; a package is one unit, so the layer table doesn't change. Recommended
  by two whole-branch reviews.
- 2026-10-17 impl-07: PPSSPP's `PSP` data-folder refusal compares the last segment exactly, so `Emulators/psp`
  passes. Whether PPSSPP matches case-insensitively is a fact in its source.
- 2026-10-12 impl-01: `spec.md:27` gives `thor` as an example codename, but the Thor reports `kalama`; proposed
  `kona` or `PocketDMG`. (tasks/2026-10-12-impl-01-run.md)
- 2026-10-12 spec-installation: whether the name `reap` is free on PyPI; it matters only when publishing.
  (tasks/2026-10-12-spec-installation.md)
- 2026-10-14 impl-05: `reap-scan apps accept APP --reviewed`, to store the reviewed commit again. The trigger set on
  2026-10-14 (an app's newest release past its reviewed one) fired with WatermelonDS rc3, and rc2 was re-stored by a
  one-off script. (tasks/2026-10-14-impl-05-run.md, 2026-10-14-esde-scanner.md,
  2026-10-16-scanner-sweep-task-4-accept.md)
- 2026-10-14 impl-05: where type corrections live for the ten `retroarch.cfg` keys RetroArch declares `SETTING_PATH`
  (URLs, passwords, an IP, a nickname): the mapping, or a list in the scanner. (tasks/2026-10-14-impl-05-run.md)
- 2026-10-14 impl-05: whether `netplay_nickname` is a secret; whether a successful `accept` prints the report (a tag
  cut between `scan` and `accept` is stored unseen); one Broken rule for both stored-scan cases
  (`scan/compare.py:88-102`). (tasks/2026-10-14-impl-05-run.md)
- 2026-10-13 app-configuration: ES-DE's custom systems: does reap write `custom_systems/es_systems.xml` (a system's
  folder on another volume), or leave ES-DE's systems as bundled? (tasks/2026-10-13-app-configuration.md,
  2026-10-14-esde-research.md)
- 2026-10-14 esde-scanner: how reap depends on copy-library for ES-DE's systems and layouts, and whether its system
  list replaces reap's; nothing in `docs/` says yet. (tasks/2026-10-14-esde-scanner.md, 2026-10-14-esde-scanner-run.md)
- 2026-10-16 watermelonds-scanner: `writing.md:174-175` ends "you say which are ROM folders" without a mechanism
  (`settings.folders.roms` takes one path); for phase 3's gate. (tasks/2026-10-16-watermelonds-scanner-run.md)
- 2026-10-16 watermelonds-scanner: two parked reader rules: a typed `android:persistent="false"` element is dropped
  without looking for its writer; a list with no arrays is a `string` without the design view's class condition.
  (tasks/2026-10-16-watermelonds-scanner-run.md)
- 2026-10-16 scanner-coverage: the nightly run (plan 3) needs your decisions on the repository it runs in, the token
  and the issue format. (tasks/2026-10-16-scanner-coverage.md)
- 2026-10-16 scanner-sweep: `spec.md:277-279`'s promise is a shade stronger than the code for files read only for
  their opener (`AppModule.kt` is quiet unless it holds a getter); `Tree.reads` has no consumer: keep it or drop it.
  (tasks/2026-10-16-scanner-sweep-run.md)
- 2026-10-12 device-checks: `devices.md` open checks 8, 10, 11, 12, 13 and 14 have no result; check 4's third clause
  has no Thor fact; check 5's `adb install -r` half waits for Android 14+. (tasks/2026-10-12-device-checks.md,
  2026-10-13-app-configuration.md, 2026-10-13-impl-04-run.md)
- 2026-10-16 watermelonds-scanner: on the Thor, beyond `devices.md`: the release receiver behind `setprop
  debug.melonds.release_state_commands 1`, and a write with the app closed; the settings mirror's restore dialog;
  `dumpsys activity permissions` with several ROM-folder grants. (tasks/2026-10-16-watermelonds-research.md,
  2026-10-16-watermelonds-scanner.md)
- 2026-10-13 impl-03: fbneo's sideload copy time on a slower target model (the RP5) against the 4 s ceiling; 1.74 s
  on the Nova. (tasks/2026-10-13-impl-03-run.md)
- 2026-10-15 ppsspp-scanner: on a device: PPSSPP's Retroid default map (`Cross` on `BUTTON_B`) on reap's models;
  melonDS's first-start writes (`theme`, the MAC address) as they land. (tasks/2026-10-15-ppsspp-research.md,
  2026-10-15-melonds-research.md)
- 2026-10-19 impl-06: the Nova probe (plan step 8, `reap-scan models probe` in your terminal), with three read-only
  checks first: `adb shell cat /proc/bus/input/devices` before and after a hand flip (which nodes; whether the pad has a
  `jsN`; whether its `eventN` number changes across the flip, which decides whether the dumpsys wait can pass on a
  stale block); `adb shell dumpsys input` (the pad's `Classes:` line); `adb shell 'timeout 5 getevent
  /dev/input/eventN 2>&1 || true' | cat` while pressing a button (does getevent's output survive `timeout`'s kill; if
  not, the fix is a pty for that one call). During the probe: that the `retro:` line names "Retroid Pocket Controller
  (2022:3001)". The imported rp-nova.json is the comparison.
  (tasks/2026-10-19-impl-06-model-probe.md)
- 2026-10-19 impl-06: Task 5 of the plan (the device probe for an app with no public source: `Source`'s device form,
  format 6, `accept --reviewed`, `reap-scan apps probe`) was not run; the plan says to ask first. Tasks 1–4 stand
  alone. (plans/2026-10-19-impl-06-model-probe.md)
- 2026-10-19 impl-06: whether M1/M2 become slots (`SLOTS` has 24: 16 buttons and 8 stick directions); the design
  defers them, so no controller facts and no serial profile can name the back buttons today.
  (plans/2026-10-19-impl-06-design.md, tasks/2026-10-19-impl-06-model-probe.md)

## Waits on a named plan

- 2026-10-18 phase 3 RetroArch → impl-06 (the model probe): whether the Nova's, RP5's and Thor's triggers send a
  keycode as well as an axis (the earlier probe recorded axes; its 104/105 are the key layout's answer). If only an
  axis, `hotkeys.fast_forward: r2` can't reach `input_toggle_fast_forward_btn`, and a file route needs a second key
  for RetroArch's `input_toggle_fast_forward_axis`. (plans/2026-10-18-phase-3-retroarch-design.md)
- 2026-10-18 phase 3 RetroArch → phase 6 on the devices: three RetroArch facts behind its binds and `none`, from my
  understanding, not the stored scan: a `retroarch.cfg` bind beats the autoconfig profile; the menu's OK and Cancel
  move with the face swap; an unbound bind is written `nul`. (plans/2026-10-18-phase-3-retroarch-design.md)
- 2026-10-18 phase 3 PPSSPP → impl-08: PPSSPP drops a `controls.ini` name with no mapping when it saves, so the
  compare must take an absent key as equal to the mapping's `unbound: ""`, or a second `plan` lists it again; the
  `ppsspp_binding` encoder needs the controller facts to say whether a trigger is a key or an axis (the RetroArch
  triggers line above). (plans/2026-10-18-phase-3-ppsspp-design.md)
- 2026-10-18 phase 3 PPSSPP → phase 6 on the devices: `Pause` opens the in-game menu and `Fast-forward` is the
  hold-or-toggle the user wants (the user took both by name); PPSSPP's Retroid default map is overwritten by reap's
  four face binds. (plans/2026-10-18-phase-3-ppsspp-design.md)
- 2026-10-18 phase 3 ES-DE → impl-09: the mapping has no block for a frontend's per-system emulator:
  `systems.<system>.emulator` isn't a `settings.json` name, so no line can name `gamelist.xml`'s
  `alternativeEmulator/label` (`values_from: systems`). impl-09's plan adds the block with the value mapping
  (reap's emulator and core → that system's command label) and the system-name mapping (the two ES-DE lines under
  "Waits on the user"). (plans/2026-10-18-phase-3-esde-design.md)
- 2026-10-19 phase 3 WatermelonDS → the gate: the settings mirror (`save_internal_config_as_file`, `melonDualDS.opts`
  with `controllerConfig`) is WatermelonDS's import candidate for its hotkeys and `controls.layout`, recorded here and
  not as a line (the user: "by_hand for now"); the restore merges every setting, replaces all cheats, and needs the
  switch on and a folder pick or re-pick; unchecked on a device. (plans/2026-10-19-phase-3-watermelonds-design.md)
- 2026-10-19 phase 3 WatermelonDS → phase 6 on the Thor: the six by-hand instructions as `plan` lists them, with the
  chord form (Select + button). (plans/2026-10-19-phase-3-watermelonds-design.md)
- 2026-10-18 phase 3 melonDS → phase 6 on the devices: the five by-hand instructions (four hotkeys and
  `controls.layout` in Settings > Input > Key mapping) as `plan` lists them, and that the default map is DS A on the
  east button on reap's models. (plans/2026-10-18-phase-3-melonds-design.md)
- 2026-10-18 phase 3 ES-DE → phase 6 on the devices: ES-DE has no binds file reap can write, so on the Thor and the
  DMG (printed-letter keycodes) whether SDL's mapping puts A at the position or the letter, and so whether
  `controls.layout: xbox` needs `InputSwapButtons` flipped there. (plans/2026-10-18-phase-3-esde-design.md)
- 2026-10-17 impl-07 → impl-08: a string raw value may contain a newline; the writer must refuse or escape it on
  line-based formats (retroarch.cfg, INI).
- 2026-10-17 impl-07 → impl-08: `effective()` returns an enum as written, and a YAML number passes validation
  (compared as text), so a route's `values` table is looked up by `appdata.text(value)`.
- 2026-10-17 impl-07 → impl-08: `render(resolved, secret=)` defaults to no mask; the one production caller passes
  it. Consider making it required when `plan` gains its own secret handling.
- 2026-10-17 impl-07 → the core-scans plan: `_check_options` in `config/validate.py` checks nothing once
  `Apps.core` returns a stored scan; that plan replaces the branch.
- 2026-10-17 impl-07 → a small change on `main` now that scanner-sweep merged: the scan report's line for a
  mapping's `first_run`/`chords` `checked_on` that no longer matches the scanned version (design decision 10,
  `scan/compare.py`).
- 2026-10-14 esde-scanner → impl-09: what reap does with a grant whose folder was re-picked or renamed; whether one
  folder may serve both picks; whether both markers exist when reap reads the picks back; `LegacyGamelistFileLocation`'s
  gamelist beside the ROMs. (tasks/2026-10-14-esde-scanner-run.md, 2026-10-14-esde-preflight.md)
- 2026-10-16 melonds-scanner → impl-08: nothing tells several folder grants apart when none of their places has a
  marker (melonDS's `roms`, `saves`, `bios_ds`); `in_roms` holds only for a ROM the app has scanned, and what `plan`
  says then. (tasks/2026-10-16-melonds-scanner-run.md)
- 2026-10-16 impl-07 design → impl-08: a test that every `ENCODERS` name has a handler; a convention until then.
  (tasks/2026-10-16-impl-07-design.md)
- 2026-10-15 melonds-scanner → BIOS placement: melonDS's BIOS folders are used only while `use_custom_bios` is on or
  the console is DSi; the user put that "in use" condition with the BIOS placement spec.
  (tasks/2026-10-15-melonds-scanner.md)
- 2026-10-15 ppsspp-scanner, melonds-scanner → phase 3's routes: stored defaults that aren't what a device shows
  (melonDS's and WatermelonDS's `theme` and `enable_jit`, the random MAC; PPSSPP's 58 touch `Show…` keys store none);
  WatermelonDS's receiver writes `frame_limit_speed_multiplier` as `1.0` where the stored value is `1`.
  (tasks/2026-10-15-melonds-scanner-task-3-stored-scan.md, 2026-10-15-ppsspp-scanner-task-3-stored-scan.md,
  2026-10-16-watermelonds-scanner-task-4-stored-scan.md)
- 2026-10-14 impl-05 → the core-scans plan: `--reviewed` re-checks a tag release only; a scanner whose release is a
  branch needs a hook. (tasks/2026-10-14-impl-05-run.md)
- 2026-10-16 watermelonds-scanner → the next `preferences` app's scanner (Azahar, Flycast, Xemu, ARMSX1): `android.py`
  is a melonDS-family module (paths, flavors, helpers at module level), so the generic readers split out first;
  reading screen fragments and a DataStore marker wait for it too. (tasks/2026-10-16-watermelonds-scanner-run.md,
  2026-10-16-scanner-coverage.md)
- 2026-10-16 melonds-scanner → melonDS's and WatermelonDS's next accept: pin which preferences file each code class
  is wired to (`RAModule.kt`, `MelonModule.kt`, `MigrationModule.kt`, `GitHubProdModule.kt`), and refuse
  `sharedPreferencesName` or `preferenceDataStore` in the fragments read. (tasks/2026-10-16-melonds-scanner-run.md,
  2026-10-16-scanner-coverage.md)
- 2026-10-16 melonds-scanner → the Android readers' next change: 18 deferred gaps, all zero incidence today, among
  them receiver-less getters (`_CALL` needs `.get`, `android.py:83`), the `.edit` lookback past property accessors, a
  one-line skipped body, `Spec.source` unread and `pack_release`'s untested branches; the lists are in the sources.
  (tasks/2026-10-16-melonds-scanner-run.md, 2026-10-16-watermelonds-scanner-run.md)
- 2026-10-15 ppsspp-scanner → PPSSPP's next accept (hardening, no format bump): 16 deferred minors, among them the
  hard-coded touch and button member types, `_log_keys`' count, the 20-line threshold window, `_ENUM`'s missing end
  anchor and a `nullptr` custom-button key (`ppsspp.py:613-614`). (tasks/2026-10-15-ppsspp-scanner-run.md)
- 2026-10-14 esde-scanner → ES-DE's next accept: 19 deferred scanner minors, among them `_ARITHMETIC` letting `()`
  through, a skip-list entry on the `};` line dropped, `/* */` comments read as live, `is_secret` without `Token`,
  and `Command` taking packages with no emulator. (tasks/2026-10-14-esde-scanner-run.md)
- 2026-10-14 impl-05 → RetroArch's next accept: the scanner's 7 deferred T3 minors (`_on`, `_kind` mapping `path` to
  `string`, the one-line gradle flavor, 16 of 22 ScanError sites untested, …) and the label readers' check, which
  doesn't see whether `input_driver.c` still calls them. (tasks/2026-10-14-impl-05-run.md)
- 2026-10-18 watermelonds-rc3 → the Android readers' next change: `_PERSISTS` still maps `persistStringSet(` to
  `picker_uri`, so a custom class persisting a string set is assumed to be a pick (rc3's only one is
  `StoragePickerPreference`); the resource-read skip lives only in `code_keys`, so `sweep()` is loud on a
  `.getString(R.string.x)` in an opened file and `screens()` quietly makes a fragment whose only call is a resource
  read an editor, and non-string resource getters (`R.bool.x`) are loud false alarms; a wrong-shaped helper call
  blames the key, not the shape; a key-parameter function reading only a resource is "a helper this scanner can't
  read"; a `_record` error can precede "defines no helper"; the multi-select guards run before the missing-key check
  ("None is a…"); the DSi code shape checks the repository getter before the fragment, its two tokens match on any
  line, and `where[bios_dsi]` names only the verifier row; no test for `BiosPick.__post_init__`'s ValueError or for
  the code shape with the profile getter missing; the rc3 sweep test repeats the base one. All zero incidence at rc3.
  (tasks/2026-10-17-watermelonds-rc3-run.md)
- 2026-10-18 watermelonds-rc3 → impl-08 (writing): rc3 keeps several DSi profiles (`DSiProfileSettings.profiles[]`,
  each folder holding `nand.bin` in the grant table) while the scan has one `bios_dsi` place and writing.md tells
  grants apart by marker; and how a `string_set` value is written and validated in `apps.<app>.raw` (no validator
  reads key types yet). (tasks/2026-10-17-watermelonds-rc3-run.md)
- 2026-10-18 watermelonds-rc3 → docs, anyone: the hotkey count is stated in two topic docs (scanning.md's WatermelonDS
  row and writing.md's hotkeys bullet), against "every fact lives in one topic doc". (tasks/2026-10-17-watermelonds-rc3-run.md)
- 2026-10-18 watermelonds-rc3 → anyone, the run's records: the plan copy's Task 1 and Task 2 counts (plan:243, :403)
  disagree with their test listings, which lack the fix rounds' four tests; its Task 4 Files line (:714) names neither
  the release-rule row nor the review-fix edits to defaults.md and writing.md; the final wave's task file
  (`tasks/2026-10-18-watermelonds-rc3-final-wave.md:22`) miscounts `Input.kt`'s -1 inputs (13, not 12; the 12 are
  `ControllerConfiguration.kt`'s configurable list) and its commit stamp (:5, :62) was predicted without a `~`.
  (tasks/2026-10-17-watermelonds-rc3-run.md)

## Anyone, when passing

Parked by impl-07's reviewers (2026-10-17), none load-bearing:

- `_hint` is copied from `config/validate.py` into `appdata.py`; validate.py could import appdata's (layer 2 → 1).
- Untested in-contract refusals: `load_settings`'s non-map entry, extra key, bad `values` and the OSError path;
  `check_mapping`'s "an enum setting's file route needs values", a binds file that isn't own-keys, `binds.device`,
  the route "takes no / takes only" rules, "an import route needs file", mapping memoisation; hex `fullmatch`; the
  below-top-level raw-key hint.
- `Setting.check` adds the quote-it suffix for any int or float an enum refuses, so `controls.layout: 1` is told to
  quote it; `check_raw_value` adds it only for a bool.
- The `settings: {device: …}` pointer message says "goes at the top level" inside a profile too, where `device:`
  goes in the profile.
- `configuration.md:133-134` says the `0x…` sentence twice; `scanning.md:316,324` don't say a list key is named in
  its `{n}` form; `spec.md` feature 12 describes BIOS placement that `Planned` lists as later (pre-existing); the
  spec's Status "rest of 12" list omits "saves and states an app fixes stay put".
- `tests/test_adding_a_setting.py`'s "fails_for_every_device" checks one device; `config/settings.py`'s
  `_leaf_paths` duplicates `show._leaves`; `appdata.py:424` is a one-line chained conditional; `Setting.check`
  falls through to the path check for an unknown type; repeated enum values are accepted; `text` shadows locals
  named `text` in four functions that don't call it.

Recovered from the earlier runs' task files on 2026-10-17 (`tasks/2026-10-17-backlog-sweep.md`):

- 2026-10-12 impl-01: ten final-review minors: `match.chipset` unchecked; `--workspace` only before the command, and
  a mistyped one passes; `doctor`'s `ok config` without resolving; `SDK 0`; `chipsets:` in a profile; shallow list
  copies in merge; `_overrides(entry)`; no adb timeout; `cli.py:20`'s comment. (tasks/2026-10-12-impl-01-run.md)
- 2026-10-12 impl-02: final-review minors still true: per-device fetches the docs call shared (`install.md:38`);
  blocked reasons with no next step; `doctor` ok at 0 API calls left, and "not reachable" for a non-JSON answer; no
  APK cache pruning; `extra-apks/` hard-coded in messages; an unverifiable signer not noted.
  (tasks/2026-10-12-impl-02-run.md)
- 2026-10-12 impl-02: `reap pack --resolve` resolves a pack app an extra replaces; an extra can't stand in for an app
  the pack lacks (`install/wanted.py:52-55`); `settle_packages`' recount and `pack.run`'s repeated lines.
  (tasks/2026-10-12-impl-02-run.md)
- 2026-10-13 impl-03: four doc sentences: `retroarch.md:107` ("on screen only"; a copy error's trace goes to
  `System.err`), `:124-125` (claims more than the code), `configuration.md:172` and `spec.md:156` (a changed build
  counts like a changed CRC). (tasks/2026-10-13-impl-03-run.md, 2026-10-13-impl-03-final-fixes.md)
- 2026-10-13 impl-03: twelve deferred test and message minors (ledger 53's rest, 54, 61–63, 74, 85, 86, 94, 96, 128,
  129), among them the duplicated Content-Length check and messages naming their subject twice.
  (tasks/2026-10-13-impl-03-run.md)
- 2026-10-13 impl-03: a copy cut off at the 4 s ceiling leaves a truncated core in RetroArch's cores folder, which
  `retroarch.md` doesn't say; `install.md:228`'s signer exception is wrong when `var/cache/signers/` itself can't be
  searched. (tasks/2026-10-13-impl-03-task-4-sideload.md, 2026-10-13-impl-03-run.md)
- 2026-10-13 impl-04: deferred minors: `rm -f` in a `finally` masks the error; the push failure untested; `STAGING`
  twice; `Pack.published`'s equality untested; `obtainium.import: false` untested and silent with `--reimport`; an
  `rm` failure after delivery; a `None` `package_info` resends every run; the fake's "tap Import".
  (tasks/2026-10-13-impl-04-run.md)
- 2026-10-13 impl-04: three doc sentences: `install.md:9-10` (`firstInstallTime` is read in `plan` and `apply`),
  `install.md:108` (state is saved after every step), `devices.md:139` (leaves out Android's update prompt).
  (tasks/2026-10-13-impl-04-run.md)
- 2026-10-14 impl-05: `reap.appdata` minors: a place may be its own base or a cycle; `Key.default` and
  `Alternative.sdk` unchecked; keys sorted twice; a mapping with a BOM refused; a PyYAML `ValueError` escapes
  `_read_mapping`; `_REVIEWED` keeps a trailing comment; the CRLF docstring; test gaps.
  (tasks/2026-10-14-impl-05-run.md)
- 2026-10-14 impl-05: git cache and release minors: launch errors other than `FileNotFoundError` escape;
  `highest_tag` on a non-numeric group; `read` lazily fetches an unfetched commit and matches paths exactly;
  `errors="replace"`; the module skipif; untested `.git` stripping; the `fetch` docstring; RF2's test order.
  (tasks/2026-10-14-impl-05-run.md, 2026-10-14-impl-05-task-2-gitcache.md)
- 2026-10-14 impl-05: compare and CLI minors: `_json` twice; untested renders and CLI paths; a multi-app scan stops
  at the first error; bare `error:` lines from `accept` and `--reviewed`; every `ValueError` is "outside the schema";
  "1 keys"; `--reviewed` doesn't check the source's repository. (tasks/2026-10-14-impl-05-run.md)
- 2026-10-14 esde-scanner: doc minors: `devices.md:129`'s check 15 cell opens with the normal path; `scanning.md:286`
  says an app that launches nothing has `systems: null`, `:47` says every other app; `:47`'s "core file" is a stem;
  `:150`'s "`own` unless" against `gamelist.xml`. (tasks/2026-10-14-esde-scanner-run.md)
- 2026-10-14 esde-scanner: ES-DE's themes folder (`Android/data/org.es_de.frontend/files/themes`, seen on the Thor)
  is recorded only in the task file; record it if reap ever places themes. (tasks/2026-10-14-esde-scanner.md)
- 2026-10-15 armsx-catalog: `install.md:124` names RetroArch and Pico8 as the legacy-storage apps, and ARMSX1–3's
  target SDK isn't checked; `defaults.md:78-87`'s PS3 reason ignores that ES-DE also launches ARMSX3.
  (tasks/2026-10-15-armsx-catalog.md)
- 2026-10-15 pack-single-file: `obtainium.md:108-109`'s "the same sources and the same signers" isn't true for an
  extra APK with a pack app's package; `REAP_LIVE=1` hasn't resolved every catalog app at `v8.0.1` (rate limit).
  (tasks/2026-10-15-pack-single-file.md, 2026-10-15-pack-single-file-impl.md)
- 2026-10-15 ppsspp-scanner: labels for PPSSPP's keys; `keeps_foreign` for ES-DE's and RetroArch's files (only
  PPSSPP's stored scan states it). (tasks/2026-10-15-ppsspp-scanner.md, 2026-10-15-melonds-scanner.md)
- 2026-10-16 scanner-sweep: `compare.py:43-44` indents only a problem's first line; `scanning.md:534` says "a source
  set" where the error names `<module>/src/`; `android.py`'s docstring omits the sweep and overstates when an editor
  fragment is read; small test and fixture nits. (tasks/2026-10-16-scanner-sweep-run.md,
  2026-10-16-melonds-scanner-run.md)
- 2026-10-19 impl-06: `reap.appdata` controller minors: `format: true` passes as 1 (unreachable through the byte
  check); a `Switch` with equal values is accepted; YAML-retyped ints and dates in a hand-written `controller:` block
  are refused without the quote-it hint; messages name the absolute path or `models/<name>`; `config show` prints a
  user block's arrangements in typed order; `validate.py:314`'s comment overclaims. (tasks/2026-10-19-impl-06-model-probe.md)
- 2026-10-19 impl-06: `reap.scan.models` parser minors: a bare `getevent` capture merges devices (the probe always
  passes a path); an Event Hub block with no `Descriptor:` gives ""; `parse_key_layout` half-records a split line
  with a non-numeric value; the split `+` rule assumes rest at the split value; untested edge cases (release before
  press, upper-case `0X`, CRLF, no ABS block) and a KEYBOARD-class gpio fixture with an empty KeyLayoutFile.
  (tasks/2026-10-19-impl-06-model-probe.md)
- 2026-10-19 impl-06: probe session minors: the poll's `>=` may stop on a transient dual listing; "which input node"
  re-asked at every pad read; one-sided changed keys say "nothing changed" and an `n` loses their warnings; Ctrl-C
  during `write_session` leaves a `.tmp` folder; `accept` doesn't refuse a profile carrying `controller:` in
  profiles.yaml; a model string with no `[a-z0-9]` slugs to "" and crashes after 48 presses; test gaps (the 10 s cap,
  a refusal after the put, invalid answers re-asked); `scan/models.py` ~630 lines (split with Task 5's
  `scan/session.py`); scanning.md's wrap width. (tasks/2026-10-19-impl-06-model-probe.md)
- 2026-10-19 impl-06: probe session, after the fix wave: a restore that fails after a complete session raises and the
  48 presses are not written (write facts.json first, then restore, or write the session under `-aborted/`); when
  dumpsys lags the node and the pad has no `jsN`, the class rule can't see the new pad yet and the probe falls to the
  vendor-list question (one extra question, never a wrong pick). (tasks/2026-10-19-impl-06-model-probe.md)
- 2026-10-19 impl-06: probe session, after the fix wave's re-review: the dumpsys text read before the "which input
  node" question isn't kept if the user stops there, so `-aborted/raw/` lacks the text that explains why no candidate
  was found; the put warning prints twice (live and in the CLI's end list); the dumpsys wait matches the block by
  `Path:` only, so a pad that re-enumerates to the same `eventN` could pass on a stale block (also require the block's
  `Identifier:` vendor/product); an unrelated node appearing within ~1.5 s of the put ends the poll's first stage
  early and silences the copy warning; after a changed list with no candidate found, spend the remaining budget
  re-reading dumpsys before falling back to the vendor list. (tasks/2026-10-19-impl-06-model-probe.md)
- 2026-10-19 impl-06: `device/adb.py` inherits the terminal's stdin, so keys typed during a 5 s capture go to adb
  (`stdin=DEVNULL` or `adb shell -n`); matters if a pty is added for the getevent buffering fix.
  (tasks/2026-10-19-impl-06-model-probe.md)
- 2026-10-19 impl-06: docs minors: configuration.md:145's "or one unit's" has no doc saying why a unit's pad differs
  from its model's; writing.md:261 builds binds from `arrangements[mode]` while a non-matching mode on a
  one-arrangement model gets a note, and which slots the binds then use is impl-08's to say.
  (tasks/2026-10-19-impl-06-model-probe.md)

# impl-08 pre-flight report

Plan: `plans/2026-10-20-impl-08-settings-step.md` (600 lines). Spec: `plans/2026-10-20-impl-08-design.md`.
Scratch copy: `/private/tmp/claude-501/-Users-andy-Projects-retro-emulation-android-provisioner/9c1c3ef7-e026-4fa3-ab92-1eb67fb38140/scratchpad/preflight-impl-08/`
(baseline there: 894 passed, 1 skipped, matching the plan's line 34).

Counts: **Critical 4, Important 15, Minor 18.**

Line numbers are the plan's unless a file is named.

---

## Critical

**C1. Task 3 breaks five existing tests that its file list (line 303) doesn't name.** Line 331 says "PASS (the existing
inspect and axml tests too)", and line 377 says to grep only for `needed_grants(` callers. As built:
- `tests/test_axml.py:13` (both parametrized cases) and `:26`. These compare `Manifest(...)` built from four fields. Once
  `target_sdk` defaults to `min_sdk` (line 308), the parsed value is 21 or 1, not the dataclass default.
- `tests/test_facts.py:73` (`test_parse_dumpsys_package`). Its text holds `targetSdk=34`, so the parsed `PackageInfo`
  gains `target_sdk=34` and the equality fails.
- `tests/test_apps_plan.py:61-75` (`test_an_extra_that_replaces_a_pack_app_takes_its_key_and_its_grants`). It calls
  `GrantsStep().plan(SimpleNamespace(device=...))`, which now raises AttributeError on `run.facts.sdk`. Its extra's
  `ApkInfo` also declares no permissions, so it gets no grants.
- `tests/test_plan_apply_commands.py:150` (`test_a_failed_grant_fails_only_that_grant`). It uses
  `make_apk("com.retroarch.aarch64", 1)` with no `target_sdk` or permissions, so RetroArch gets no grants and the
  expected FAIL/ok lines vanish.

Change: add these four files to Task 3's list, with the fixes. Give the expected `Manifest`/`PackageInfo` their
`target_sdk`. Give `SimpleNamespace(..., facts=SimpleNamespace(sdk=33))` and the extra's `ApkInfo` the two permissions.
Make RetroArch's APK `target_sdk=28` with READ and WRITE.

**C2. Task 5 adds `SettingsStep` to `default_steps` (line 487), which breaks 21 existing CLI tests.** They are
`tests/test_cores_commands.py` ×10, `tests/test_obtainium_commands.py` ×9 and `tests/test_plan_apply_commands.py` ×2.
`InstallingDevice` and `retroarch_device` have no answer for the step's commands:
- `dumpsys activity permissions`: 11 tests, for PPSSPP once Task 3 gives `InstallingDevice` a `userId=`;
- `appops get <pkg> LEGACY_STORAGE` or `MANAGE_EXTERNAL_STORAGE`: 9 tests;
- later in apply: `input keyevent`, `am force-stop` and `monkey -p`.

I gave `InstallingDevice` quiet fallbacks for those five prefixes, placed below the test's own handlers, plus an autouse
fixture patching `reap.settings.step.sleep`. With them, 20 of the 21 pass. The 21st,
`test_cores_commands.py::test_a_device_lost_during_the_cores_stops_the_loop_and_reports_the_rest`, needs a new expected
line: the settings step is now the one that stops (`FAIL  settings: …; stopped, so obtainium import did not run`).

Those 20 pass only because nothing in them writes a settings file. `TestThor` matches no profile, so it has no controller
facts and no binds or hotkeys, and their RetroArch APKs declare no storage permissions, so the folder keys can't move.
Change: add `tests/fakes.py` (the `InstallingDevice` fallbacks), a `tests/conftest.py` sleep fixture and
`tests/test_cores_commands.py` to Task 5's files (line 453).

**C3. The package-only Problem can't be raised in `wanted_apps`, where line 574 puts it.**
- **It can't be built there.** The rule is "an app in `keys` with `package` only and no extra APK with that package →
  Problem". But `wanted_apps(values, pack, extra_dir)` only lists extra *files*. Their packages are known only after
  `AppsStep.plan` runs `inspect_apk` (`install/step.py:158-164`), which happens after `wanted_apps` returns.
- **Unchanged, it crashes.** A package-only app with `install: true` raises KeyError at `wanted.py:52`
  (`spec["pack_id"]`).
- **What I built.** `wanted_apps` skips a package-only app. The extra takes the key through `take_over`'s `catalog`.
- **Change.** Move the Problem to `AppsStep.plan` after `take_over`: a wanted package-only key that no extra took gets
  the Problem. Or have `wanted_apps` take the inspected extras' packages.

The rest of Task 7's reasoning is right:
- every file in `extra-apks/` is wanted (install.md "Wanted apps" rule 3; `wanted_apps` returns an `extra` Want for
  each), so the ES-DE extra is always in `AppsPlan.items` and in `installed_after`;
- only its key was missing (it was `ES-DE.apk`), which `catalog` fixes;
- my ES-DE end-to-end run through `AppsStep`, `GrantsStep` and `SettingsStep` gives exactly one `InputSwapButtons
  'false' -> 'true'` line, seven "no key for it" notes and no pick.

**C4. Task 7 breaks `tests/test_builtin_data.py:45-47` (`test_every_emulator_is_in_the_app_catalog_of_20`).** It asserts
`len(defaults["apps"]) == 20`, and the catalog becomes 21. Line 571 lists the file only to add `esde`. Change: update
the count (and the test's name). Also add `docs/topics/defaults.md` "Apps" to Task 7's docs list (lines 577-587): its
table describes `defaults.yaml`'s apps (defaults.yaml:2) and has no `esde` row.

---

## Important

**I1. Line 212 against line 253: rule 4 notes RetroArch's `controls.layout`, so the plan's "no notes" test fails.**
RetroArch has no `controls.layout` route; its binds carry the layout through the swap in rule 5. So rule 4 emits
`retroarch controls.layout: no key for it`, and line 253's `[n.text for n in got if isinstance(n, Note)] == []` fails
(run). PPSSPP likewise gets `ppsspp hotkeys.modifier: no key for it` (the modifier is folded into every chord) and
`ppsspp controls.layout: no key for it` (its binds). Change rule 4 to:
- skip `controls.layout` when `mapping.binds` is set;
- skip `hotkeys.modifier` when the shape is `chords`.

With that, every Task 2 test passes as written. ES-DE stays at 7 hotkey notes, and melonDS keeps its modifier note plus
3 "no key" notes.

**I2. Line 403 against line 427: the data place's label.** `move` labels every Instruction `f"folders.{purpose}"`,
which gives `folders.data`. The test expects `Instruction("data_folder", …)` and fails (run). Change: the label is
`data_folder` for the data place, in every branch (key, picker, preference, first_run).

**I3. Lines 400-402 against line 435: melonDS `saves` resolves to `at`, not `unknown`.**
- **What step 3 does.** It takes `at[1]` (`app_external/saves`, `when: always`), giving `how="at"`. The test expects
  `"unknown"` and fails (run).
- **The missing rule.** writing.md:197-199 says a mover's `needs` on a key in a private file means reap can't tell
  whether the place holds, so it does the marker search, and with no marker the place is unknown. melonDS's picker
  `needs` `use_rom_dir` in `me.magnum.melonds_preferences.xml`, whose only `at` is `base: private`.
- **The fix.** I skipped step 3's `at` when any mover's `needs` names a file whose `at` alternatives are all
  `private`, and the test passed. Step 2's "grant equals the wanted folder" still wins first (design decision 8). Add
  that rule to step 3/4.

**I4. Line 316 against line 369: the legacy grant rule ignores capped permissions.** `predict` gives `granted = READ in
planned and WRITE in planned` for `legacy`. The test plans both and expects `Access(LEGACY, False, True)`, because WRITE
is capped at 28 on a device at 33. Change: for `legacy`, also require `requests(READ)` and `requests(WRITE)` on this
device, the same test `storage_grants` uses.

**I5. Lines 491, 497, 505 and 514: the fixture `retroarch.cfg` already holds the modifier.** The fixture is "`CFG`
(Task 1's)", and that already holds `input_enable_hotkey_btn = "109"`, which equals the wanted value. So:
- there is no `input_enable_hotkey_btn … (absent) -> '109'` line (line 497 fails, run);
- apply writes 12 keys, not 13 (line 505);
- the read-back failure names `input_menu_toggle_btn`, the first *changed* key, not `input_enable_hotkey_btn`
  (line 514).

Change: the Task 5 fixture is `CFG` without that line. With it removed, all three hold as written (run: 13 keys,
`(absent) -> '109'`).

**I6. Line 500: there is no display name for "closes RetroArch".** Nothing in a mapping, stored scan or `AppPlan` holds
"RetroArch". The step has the key (`retroarch`) and the package. Change the expected text to `writing settings closes
retroarch` (as built). If a display name is wanted, it needs a data field, which is out of this plan's scope.

**I7. Lines 507 and 519: `shlex.quote` adds no quotes to these paths.** It returns a path of `[\w@%+=:,./-]` bare, so
the commands are `mv -f /storage/emulated/0/Android/data/com.retroarch.aarch64/files/retroarch.cfg.reap-tmp
/storage/…/retroarch.cfg` and `mkdir -p /storage/emulated/0/Emulators/PPSSPP`, with no `'…'`. Change both expected
strings. A test with a space in the path, such as `Save Files`, would exercise the quoting.

**I8. Line 521: melonDS's folders add lines the test doesn't expect.** Every app gets its purpose folders, and melonDS
has `roms` (picker), `saves` (picker with `needs`) and `states` (preference). As built:
- **Default modifier:** by hand `controls.layout`; pick `/storage/emulated/0/ROMs` as melonds's roms folder; pick
  `/storage/emulated/0/Save Files` as melonds's saves folder, with "first set use_rom_dir = false in the app"; by hand
  "set melonds's save_state_location to /storage/emulated/0/Save States in the app".
- **`modifier: none`:** 6 by-hand lines and 2 pick lines, so 8 pending outcomes and 8 `listed` entries, not 5/5/5.

Change the test's counts, or give it a config whose folders match.

**I9. Line 391 says `push` "keeps filling" `remote_files`, but it doesn't.** It fills `pushed` (`tests/fakes.py:90-91`).
There is also no `mv -f` behaviour. Task 5's apply test reads `dev.remote_files[CFG_PATH]` after the
`push … .reap-tmp` / `mv -f`, so it needs both. Change Task 4's fakes item to:
- `push` also writes `remote_files[remote]`;
- `shell` handles `mv -f <a> <b>` (`shlex.split`) by moving the entry;
- `mkdir -p <d>` adds to `remote_dirs`.

**I10. Lines 462, 468, 474 and 485: interface gaps in the step.**
- **No field for found places.** `AppWork` has no field for the places found, yet line 474 makes "a `found` entry now"
  and line 485 records each one. Add `found: dict[str, str]`.
- **`_work` needs the arrangement.** `_work(run, app_plan, grants, predicted)` calls `app_wanted(…, arrangement)`, but
  the arrangement is computed only in `plan` step 1 (line 466). It can't be kept on `self`, because architecture.md says
  `default_steps` builds the steps once and every device shares them. So a multi-device apply would use the last
  planned device's arrangement. Compute it from `run` inside `_work` (I did), or pass it.

**I11. Line 470: "granted-already names" doesn't say how to get the all-files app op.** `info.granted` holds
permissions only. ES-DE's planned access needs `MANAGE_EXTERNAL_STORAGE` when the app op is already `allow`, which the
grants step then doesn't re-plan. Spell it out: `info.granted` ∪ {`MANAGE_OP` if `appops get <pkg>
MANAGE_EXTERNAL_STORAGE` shows `: allow`}. That `appops get` is also a command every CLI fake must answer (see C2).

**I12. Line 475: a file that fails to read is then treated as absent.** A file whose read fails with `FormatError` or
`DeviceError` gets "that file's problem" (line 473), but the grouping then uses "the file's `Document` (or absent)". An
unparseable file therefore lists every key as a change and puts the app in the "closes" warning. I saw it: an ES-DE
`<root>` file gave `closes retroarch and esde`. In apply, the re-parse then raises an uncaught `FormatError`, a
`ReapError`, which stops the device. Change:
- a file with a problem gets no changes;
- apply catches `FormatError` per file as that file's failure.

**I13. Line 484: re-raising after the `echo ok` probe loses the step's outcomes.**
- **What happens.** `pipeline.apply_device` keeps only the outcomes of steps that return (`pipeline.py:87-91`;
  architecture.md "Errors": "which is why the apps and cores steps catch errors per app and per core"). A re-raise
  drops the mode write and every file already written from the report.
- **The precedent.** The cores step (`cores/step.py:105-108`) fails the item, marks the rest `NOT_ATTEMPTED`, and
  returns. The next step's `installed_packages` stops the device anyway.
- **Change.** Follow that pattern, and drop the self-debate in line 484 ("then re-raise if it's a lost device? No: …").

**I14. Line 391: `MissingFile` can't fire on a device (unverified, from my reading of AOSP adb).** The plan detects a
missing file by `exec-out`'s exit code. `adb exec-out` uses the `exec:` service with no shell protocol, so:
- the client returns 0 whatever the remote command did;
- the remote stderr is folded into the stream;
- `cat` of a missing file therefore comes back as rc 0 with the bytes `cat: …: No such file or directory`.

On a device, `MissingFile` would never fire. The step would parse that text as the file: a key-less line for
`retroarch_cfg`/`ini`, a `FormatError` for `es_settings_xml`. It could then write it back, which hits Review Focus 3's
case on a real install. The fake tests can't catch this. Change: `AdbDevice.read` checks `[ -f <q> ]` through `shell`
first (which has an exit status) and raises `MissingFile`, then runs `exec-out`. Worth one read-only check on the Nova:
`adb exec-out cat /nonexistent; echo $?`.

**I15. Lines 392 and 583: check 15 has already passed, but its line format was never recorded.** The plan says check 15
"stays open until the Nova confirms it" and that the devices.md cell says "unconfirmed". devices.md:171-172 records it
as passed on the Thor and the Nova on 2026-10-14, with ES-DE's grants on the SD card (`6AA3-1574:ES-DE`,
`6AA3-1574:ROMs`). What isn't recorded anywhere is the line format: a grep of `tasks/`, `plans/` and `docs/` for
`persistedModeFlags` and `UriPermission{` finds nothing outside this plan. So `uri=content://… persistedModeFlags=0x…`
is a guess.

My recollection of AOSP's `UriGrantsManagerService` dump, unverified, is `* UID <n> holds:` followed by
`UriPermission{<hash> <uri> [user 0]}` lines, with flags as `persisted=0x3` only in the full dump. If the guess is wrong,
`uri_grants` silently returns `[]` and every `kept: grant` place falls back to markers. Change:
- before Task 4, capture `adb shell dumpsys activity permissions` on the Nova (read-only; a device step, so it waits
  for the user);
- or parse any `content://com.android.externalstorage.documents/tree/…` token inside the UID block;
- and fix the two stale sentences.

---

## Minor

- **M1, line 215.** `ModePlan.line` uses `mode`, which isn't one of its fields. Add `mode: str` (I reversed it from
  `switch.values`).
- **M2, line 317.** The signature reads `read(dev, package)`, then the text says to take `device_sdk` as a parameter.
  Write `read(dev, package, device_sdk)`; the test at line 372 already passes three arguments.
- **M3, line 308.** `requestLegacyExternalStorage` in a real APK is `TYPE_INT_BOOLEAN` (0x12, data 0xFFFFFFFF), but
  `axml._value` handles only 0x03/0x10/0x11 and returns None for 0x12, so the flag would read False. The test builder
  emits a Python bool as 0x10/1 (`apkbuild.py:67-68`), so the plan's test passes either way. Change: `_value` maps 0x12
  to `data != 0`, and the builder emits bools as 0x12. Arguably Important for any target-29 app with the flag.
- **M4, lines 308-311.** Give the new `Manifest`, `ApkInfo` and `PackageInfo` fields defaults. `ApkInfo(...)` is built
  positionally in `tests/test_apps_plan.py`, `test_app_plan.py` and `test_apply_apps.py`.
- **M5, lines 401 and 441.** "another place → `locate(...).path`" drops the inner "in a loop" note, so the outer
  `locate(a)` returns `unknown` with `note=None` and line 441's test fails (run). Carry the base's note through.
- **M6, line 522.** "dev.commands has no exec-out" can't fail: `FakeDevice.read` doesn't go through `shell`. Record
  reads (I used `dev.reads`).
- **M7, lines 532-542.** The made-up-setting test needs a config with `settings.display.scale: '2'` (the default is
  "1") and an `appops get` handler. The `default: "1"` edit to the key isn't needed for it. As built it passes.
- **M8, line 479.** `es_settings.xml` (15 characters) overflows `{file:<14}`, and `input_toggle_fast_forward_btn` (29)
  overflows `{key:<28}`. The columns misalign; this is cosmetic.
- **M9, line 400.** `default` as "unset" is RetroArch's word, hard-coded in general `locate`. It is not a name, so it
  is within the letter of line 65, but it is app knowledge in `reap.settings`. Consider the stored key's `default`
  or a data field.
- **M10, line 403.** melonDS's two `bios` places give the same "expects its system files in a folder you pick in the
  app" note twice; design decision 9 says once per app. Two places of one purpose that both returned Instructions
  would also share the label `folders.<purpose>` and overwrite each other in `listed`.
- **M11, lines 475 and 519.** "unless … a data instruction was listed" must count one listed in an earlier run.
  Otherwise the second plan, after the pick instruction is dropped as already listed, turns the `controls.ini` note
  into a problem.
- **M12, line 484.** On Windows, `tempfile.NamedTemporaryFile` with `delete=True` can't be reopened by `adb push`. Use
  `delete=False` and unlink after the push.
- **M13, line 405.** Give `exec-out`'s arguments as one: `["exec-out", f"cat {shlex.quote(remote)}"]`. adb passes
  `argv[1]` raw to `sh -c`, and, as I recall its source, escapes later arguments itself, so a pre-quoted separate
  argument would be double-quoted.
- **M14, line 311.** On Android 11+, `requested permissions:` lines can read `…: restricted=true`. Take the name
  before `:`.
- **M15, lines 167-172.** The `apps` fixture's FACTS has no `netplay_nickname`. Use the shipped Apps (no `apps=`), as
  I did, or `cheevos_password`. Also, `netplay_nickname` is type `path`, not string.
- **M16, lines 99-100.** For `retroarch_cfg` and `ini`, the plan doesn't say what happens to a line that is neither a
  key, a comment nor blank. Say "kept verbatim" (as built).
- **M17, line 204.** The by-hand block's folder lines show the relative value (`folders.roms = ROMs, in DuckStation's
  settings`). Show the absolute folder.
- **M18, line 210.** A chord app's by-hand hotkey set to `none` reads `Pause = select + none`. Drop the chord for
  `none`.

---

## What I built, per task, and the suite in the scratch copy

**Task 1.** Built `reap.settings.formats` (a line list keeping each line's ending; three handlers) and the
`check_raw_value(…, format)` pass-through in validate.py, and added `reap.settings` to the layer table. All nine format
tests pass as written. The validation test passes with the shipped Apps (M15). Suite: 905 passed.

**Task 2.**
- Built `encoders.py` (four handlers), `wanted.py` and `controller.py`.
- **Values checked against `rp-nova.json`, `thor.json` and `pocket-dmg.json`; all hold:**
  - keycode 96 / 97 / 105 / "nul";
  - `10-105`, `10-4036` (Thor axis 18, +), `10-4033` (Nova axis 16, −);
  - `10-109:10-99`;
  - "Xbox Wireless Controller";
  - the DMG's one arrangement `xbox`.
- **Rules checked against the shipped data:**
  - RetroArch's modifier shape comes from `input.modifier: "input_enable_hotkey"`;
  - PPSSPP and WatermelonDS are chords;
  - ES-DE and melonDS are neither;
  - ES-DE gets 7 hotkey notes;
  - DuckStation gets 12 instructions, the first `hotkeys.modifier = select, in DuckStation's settings`;
  - melonDS's first note and its instruction lists match;
  - WatermelonDS gets `Pause = select + west`;
  - the nintendo swap gives `input_player1_a_btn` "97".
- **What failed and what passes.** Only line 253 failed, with I1's extra note; after the rule-4 exemption, all 22 pass.
  The controller tests pass (the mode line text matches line 496 exactly).
- Suite: 933 passed.

**Task 3.** Built the APK fields (resource ids as given), the 0x12 bool, the `apkbuild` options, the dumpsys fields,
`reap.access` and `storage_grants`/`BY_KEY`/`needed_grants(…, device_sdk)`. I also changed `GrantsStep` and added
`userId=`/`targetSdk=` to `InstallingDevice`.
- **APK parsing.** Collecting every `uses-permission` fits `parse_manifest`'s chunk walk once `_element` returns
  `(tag, attrs)`. The builder needs `name` (0x01010003) in `RES_IDS` as an android attribute, and a bool type to emit
  0x12 (M3).
- **Breakage.** Five existing tests broke (C1); I fixed them in scratch.
- **The I4 rule.** The capped-permission test needed I4's extra condition.
- **Suite:** 945 passed, on both 3.13 and 3.11.

**Task 4.** Built `AdbDevice.read`/`exists`, `Adb.run_bytes`, `MissingFile`, `uri_to_path`/`uri_grants`, the FakeDevice
`read`/`exists`/`remote_dirs`, `push` → `remote_files` (I9), and `places.py` with `locate` and `move` in the plan's
order.
- **Checked against the five apps' stored places.** RetroArch `data` (path access → `RetroArch`, else `Android/data`),
  `retroarch.cfg`, `saves` by key, and the `bios` note all hold. PPSSPP `data` holds too: `shared` needs path access;
  `none` from SDK 30 gives no path; the picker/grant step finds nothing without grants; the marker search over
  `data_folder`, `shared`, `first_run.to=app_external` and `last_found` finds `Android/data`; the note says "not yet
  in". ES-DE `data` is found by grant plus marker, and `roms` by the grant equal to the wanted folder.
- **What failed.** I2 (label) and I3 (melonDS `saves`) failed as predicted, and pass after the two fixes. The loop
  note (M5) fails.

**Task 5.** Built the `state.py` records, `step.py` (plan and apply as lines 465-486 say, plus I10's field and the
arrangement), and the `default_steps` entry. The Nova fixture built as `tests/test_apps_plan.py:device_run` does works.
`run.values["controller"]` exists for a `Retroid Pocket Nova` FakeDevice: profile `rp-nova` matches by model, and
`_overrides` keeps `controller`.
- **The 21 CLI tests (C2)** broke as described.
- **The plan's own Task 5 expectations that fail** are I5, I6, I7 and I8.
- **What passes as built:**
  - the 12-key write with tmp + mv and the original kept, and a quiet second plan;
  - the not-yet-installed app: every line `(absent)`, the first-run note, pending when monkey creates nothing;
  - PPSSPP with no memstick: one pick line, `mkdir`, pending, a quiet second plan;
  - PPSSPP picked: `Pause = 10-109:10-99` written, absent Pause compared as `""`;
  - DuckStation: 12 by-hand lines, no file read;
  - `xemu`: one note;
  - mode alone;
  - the lost device;
  - the step order;
  - `test_adding_a_setting`'s plan and write.

With the fixture `CFG` minus the hotkey line, the plan's "13 keys" and `(absent) -> '109'` hold.

**Task 6** (skippable). Not built. Checked only that `add_apply_parser` exists to take `--move-files`, that
`pipeline.default_steps` already reads `args.move_files` with `getattr`, and that `FolderMove`'s count needs a device
call made in `step.py`, not `places.py` (whose `AppContext` holds no device). The fakes will need an `ls -A1` handler.

**Task 7.** Built the `esde` catalog entry, the validate rule (package-only allowed, with the new message),
`take_over(wants, extras, catalog)` with `AppsStep.plan` building `catalog` from `_expected`, and a skip for
package-only apps in `wanted_apps` (C3). The ES-DE end-to-end runs through the real `AppsStep`, `GrantsStep` and
`SettingsStep` and passes as line 577 describes. The catalog-count test broke (C4).

**Final scratch suite: 978 passed, 6 failed, 1 skipped, the same on 3.13 and 3.11.** Each failure is one of the
findings above, kept as written:
- `test_every_emulator_is_in_the_app_catalog_of_20` (C4);
- `test_a_device_lost_during_the_cores_…` (C2);
- the loop note (M5);
- line 497/500 (I5/I6);
- the two melonDS count tests (I8).

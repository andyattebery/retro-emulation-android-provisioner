# impl-08, the settings step

## Status: Blocked
Started: 2026-10-20 20:52 CDT · Updated: 2026-10-21 23:41 CDT
The branch `impl-08-settings-step` is complete with all seven tasks (1085 passed, 1 skipped on both Pythons; whole-branch review clean after one fix wave; the device-found in-place-write fix and Task 6 each reviewed and re-reviewed). The device step on the Nova is done for RetroArch: plan, apply, a quiet second plan, check 13 passed, and `--move-files` moved a save and rewrote the key. Waiting on the user: the merge and worktree removal. Handoff: `tasks/2026-10-20-impl-08-handoff.md`; pre-flight: `tasks/2026-10-20-impl-08-preflight.md`.

## Goal
Phase 5.1 of `plans/2026-10-13-app-configuration.md`: `reap plan`/`apply` write the settings the five mapped apps can
take (13 file routes, 11 by-hand routes, two whole-app by-hand mappings), set the controller mode, and point the apps
at the purpose folders where their places allow it. The design view goes to the user first
(`plans/2026-10-20-impl-08-design.md`), then the plan (`plans/2026-10-20-impl-08-settings-step.md`).

## Decisions
- 2026-10-20: the user accepted design decisions 1–4, 6–8, 10–13 as recommended. 5 was a question (does melonDS
  take a modifier or chord? neither, at 2.0.1; WatermelonDS rc3 does chords). 9 reframed by the user: "system files"
  is the umbrella (bios, firmware, disk images); multiple places per app must be supported (Dolphin's region boot
  files, the Xbox emulators' disk image). The user then deferred the whole system-files design (copy-library copies
  system files; central `system_files/<system>/`; point or copy): impl-08 writes no bios/firmware place, notes only;
  `folders.bios` keeps its name. Backlog line added.
- The design view asks only what spec 14, writing.md and the plan's Feature 3 leave open; it takes the rest as
  settled (the handoff's step 2, after the user's "i thought it was defined already").

## Progress
- 2026-10-20 20:52 CDT — read the handoff's "Read first" set end to end: spec, writing.md, settings.md, scanning.md
  (Places, mapping, probe), install.md, architecture.md, the plan's Feature 3 and Phases, the five mappings and
  stored scans (places, input, build), the Nova's facts, the phase-3 design views, run.py, pipeline.py, state.py,
  cores/step.py, install/step.py, grants.py, obtainium/step.py, adb.py, facts.py, apk/inspect.py and axml.py's
  fields, effective(), appdata's mapping schema, the fakes, test_pipeline and test_adding_a_setting, the backlog.
  Findings that shape the design: `--move-files` is in cli.md but not parsed; the APK reader has no target SDK or
  permissions; `package_info` has no target SDK; `DeviceLike` has no exec-out read; grants are hard-coded by app key;
  writing.md's "an app that detects the pad gets no binds" can't be run literally without contradicting the
  RetroArch design (RetroPad is Nintendo-shaped, so `xbox` needs the four face binds on every model); `folders.bios`
  is one path but melonDS has two bios places with the same file names.

- 2026-10-20 20:58 CDT — design view written: case set from the data, 10 pieces, the step's flow, the `state.json`
  and originals schemas, a `reap plan` sample, 13 decisions with recommendations, enforced-vs-convention, cost (7 tasks).
  Handed over; stopped, as the handoff says.

- 2026-10-20 21:54 CDT — the plan written with superpowers:writing-plans: 7 tasks (formats; encoders, wanted, mode; access and
  grants from the APK; places and the device reads; the step; --move-files, skippable; ES-DE in the catalog and the docs),
  a Running-this-plan section, Global Constraints, Review Focus, self-review. Two fixes on my read-through (RetroArch's key
  count 13 not 11; a muddled access test rewritten). The user answered the melonDS question twice over (what makes it
  unique: the one app with hotkey actions and no way to hold a modifier).

- 2026-10-20 22:24 CDT — the user: "start it". The design, plan and task files committed on main (`59ce5bb`); worktree and
  branch `impl-08-settings-step` from it; SDD workspace under `.superpowers/sdd/impl-08-settings-step/` (ledger with the
  conflict-scan table, seven briefs, the constraints); the pre-flight subagent (Opus 5.5) dispatched against a scratch copy.

- 2026-10-20 22:58 CDT — pre-flight back (31 min, 4 Critical, 15 Important, 18 Minor, all with a fix). Every finding ruled
  on in the ledger; 47 plan edits applied by script, both copies. The four Criticals were tests the plan's file lists
  missed (Task 3 breaks five; adding the step to the pipeline breaks 21 CLI tests; the catalog count) and a Problem
  placed where the extras' packages aren't known yet. Two design-relevant Importants: `adb exec-out` carries no exit
  status (so `read` checks `[ -f ]` first), and the grant table's line shape is recorded nowhere (parse any tree URI;
  capture it on the Nova in the device step).

- 2026-10-20 23:35 CDT — Task 1 complete (86b4868..03b8d66; 918 passed): the three format handlers, byte-exact. One
  concern fix before review (the line-break refusal covers es_settings_xml), one fix round after it (lines end at CR/LF
  only, matching the refusal; `set` refuses a line break). Task 2 dispatched.

- 2026-10-21 00:05 CDT — Task 2 complete (03b8d66..df9ab02; 972 passed): encoders, wanted values, binds, the controller mode.
  Two rulings that moved the design's wording: an app with no modifier key gets no `hotkeys.modifier` note, and an app
  that routes no hotkeys at all gets one note (writing.md:243), so ES-DE has one note, not seven. One-button encoders
  now refuse a chord instead of dropping it. Task 3 dispatched.

- 2026-10-21 00:37 CDT — Task 3 complete (df9ab02..c223785; 991 passed): the APK's storage facts, `reap.access`, grants from
  the APK. Two rules corrected on the implementer's concerns: the storage model follows Android by device SDK (28 and
  below all legacy; 29 by target; 30+ as planned), and `read` judges "granted" per model. The uid is read from `userId=`
  or `appId=`, since nothing in the repo records which Android 13 prints; the Nova capture settles it. Task 4 dispatched.
  Task files are now dated the day each task starts (the user's rule), so Task 3's is `tasks/2026-10-21-…`.

- 2026-10-21 01:07 CDT — Task 4 complete (c223785..7620e83; 1017 passed): places (where each is now, how it moves), the
  exec-out read behind a `[ -f ]` check, the grant table parsed as any tree URI in the uid's block. Three rulings on
  the implementer's concerns: the marker search skips folders the app can't reach; `absolute` drops trailing slashes;
  the picker refuses the `Android/data` and `Android/obb` trees (my knowledge of Android 11+, for phase 6). Review clean,
  no Important; two one-line minors ride into Task 5. Task 5 dispatched.

- 2026-10-21 09:58 CDT — Task 5 landed (03ea53d, d4c5cf1, d2acc10; 1047 passed), re-review running. The implementer took
  about eight hours of wall clock. One ruling of mine reversed on its concern: the `app_external` and `shared` bases are
  on the primary volume whatever `device.storage` is (an SD-card storage would have made RetroArch's cfg unfindable).
  Review approved with no Important; one round took the spec-promise minors (apply keeps to the plan's files and
  instructions; the read-back compares bytes; secret keys print `(secret)`). `step.py` split with `settings/files.py`.
  The user was asked whether Task 6 (`--move-files`) runs or is skipped; no answer yet.

- 2026-10-21 10:05 CDT — Task 5 complete (7620e83..d2acc10; 1047 passed): the step is in the pipeline
  between cores and the Obtainium import; `plan` sends no write command (a reviewer ran it); apply keeps to the plan's
  files and instructions. Task 7 dispatched (ES-DE in the catalog as an extra-APK app; the docs as built; the backlog
  lines closed and the run's leftovers added). Task 6 still waits on the user's word.

- 2026-10-21 10:55 CDT — Task 7 landed (885fdf3, e1516f2, 46896fd, 1d500ac; 1057 passed), re-review running. ES-DE is in the
  catalog by `package` alone and an extra APK takes a catalog app's key by package. Its review caught two doc promises
  weakened to fit the code; ruled the other way, so the grants step now reads each grant back and `plan` says where
  saves beside the ROM go, as the docs always said. The user hasn't answered on Task 6: the whole-branch review runs
  without it; if they say "run 6" later it gets its own review and a scoped re-review.

- 2026-10-21 11:03 CDT — Task 7 complete (d2acc10..1d500ac; 1057 passed). Six of seven tasks done; Task 6 waits on the
  user's word. The whole-branch review (Opus 5.5) dispatched over 59ce5bb..1d500ac with the ledger's deferred minors to
  triage.

- 2026-10-21 11:24 CDT — the whole-branch review: ready with fixes, no Critical. Its three code Importants are the
  likeliest first-run failures: a refused push or `mv` was reported as a lost device (my I13 ruling copied the cores
  step's pattern without its device probe); a fresh PPSSPP failed `plan` instead of a pending first-run outcome (Task 7's
  docs pass had dropped the clause); a folder moved by a key was never created (RetroArch ignores a missing
  `savefile_directory`). The fourth Important is Task 6 itself: without it the first apply moves RetroArch's saves
  folder with no warning about files left behind. One fix wave dispatched with the three, eight cheap minors and two
  parked items; every other parked minor stays parked.

- 2026-10-21 11:52 CDT — the fix wave landed (8a6e7aa, eb2d2fd; 1071 passed) and its re-review found every finding
  addressed and nothing new above Minor. The residuals (three doc sentences that overclaim, a test gap, two
  observations) are on the backlog. The pre-flight report copied to `tasks/2026-10-20-impl-08-preflight.md`; the
  ledger appended below. The branch is done; the merge is the user's.

## Task 6, run after all

- 2026-10-21 21:56 CDT — the user: "i thought you were going to do task 6 since the device was attached" and "the save
  files on the nova don't matter so you can move them". I had read "move them" (17:00) as accepting the move without
  Task 6; it meant Task 6's `--move-files` may move the Nova's saves. Task 6 dispatched (Opus 5.5), BASE 9bb10b6, brief
  re-cut into the scratchpad (the SDD workspace was already removed). Device test to follow: a file in `Save Files`
  (needs the user's ok to create one), `folders.saves` changed in the scratch config, `plan`'s warning, then
  `apply --move-files`.
- 2026-10-21 (later) — Task 6 landed at 3ff6718 + 7c83d11 (1082 passed), with sound additions beyond the brief (never move
  from a volume's root; a pick's files move after the write; one close before any move). Review (Opus 5.5): Needs fixes,
  4 Important reproduced with scratch tests: the root guard too narrow (another app's folders or your ROMs moved out of
  a shared folder); an unplanned move still writes its key; a partial move strands files silently; after a pick's files
  move, the next run tells the user to open the app on the emptied folder. Rulings: a move is refused (note) when `old`
  is or contains any other folder setting, data_folder or located place not moving to the same `new`; the key stays
  unwritten on any unmoved name or an unlisted move; a refused name is reported and skipped, not fatal; a place whose
  pick is recorded and whose marker is in the wanted folder is "pending the pick": no reads or writes, one note. Fix
  round 1 dispatched; the branch isn't merge-ready until it lands.
- 2026-10-21 23:17 CDT (the file's time on the device) — "yes you can create the dummy save file": `reap-test.srm` (empty)
  in `Save Files`; the scratch config now sets `settings.folders.saves: Saves`. The Nova test runs on the fixed code:
  `plan` (the warning line), `apply --move-files`, then the file's new place and the key.
- 2026-10-21 23:41 CDT — Task 6's fix round landed at 5814359 (1085 passed); re-review: all five addressed, four new
  Minors (a listed move apply silently skips when its `new` is shared with a held one; the pending-pick rule misses a
  place found by its marker; four doc sentences overclaim the guard; paths compared as strings, so `/sdcard/X` doesn't
  match). Ruling: a name clash in the new folder doesn't hold the key (both copies stay, the outcome names them, the
  next plan's warning repeats). The reviewer traced the Nova run command by command and cleared it.
  **Task 6 complete** (9bb10b6..5814359). On the Nova: `plan` printed the saves key `Save Files -> Saves` and
  `warning retroarch 1 item in /storage/emulated/0/Save Files won't be seen…`; `apply --yes --move-files`: `moved 1 item`
  and `wrote 1 key`; `reap-test.srm` is in `Saves`, `Save Files` is empty, `savestate_directory` untouched, the cfg still
  RetroArch's (10113, 660, 23:41); a second `plan`: "nothing to do". Toybox `ls -A1` printed one name per line, so
  that backlog line closes.

## Open / blocked
- **The user:** merge (`git merge-tree --write-tree main impl-08-settings-step` first; the main checkout holds an
  uncommitted copy of `plans/2026-10-20-impl-08-settings-step.md` identical to the branch's, which the merge will
  refuse to overwrite until it's reverted or committed); worktree removal. The device step is done apart from a real
  save landing in `Saves` (no SNES game on the Nova) and PPSSPP's pick, which is the user's whenever.
- Parked for the merge or later, all on the backlog: writing.md "Errors" and "Hotkeys" and spec.md feature 14 each
  overclaim one sentence; no test for `apply_mode`'s lost-device branch; a deleted key-moved folder isn't recreated;
  the version compare is a plain prefix.

## The device step (the Nova, 6624e18, Android 13), from the worktree's code, scratch workspace in the scratchpad

- 2026-10-21 17:00 CDT — the user: run from the worktree; move the saves (none there). Two read-only captures:
  - `adb exec-out cat /nonexistent` exits 0 and returns `cat: /nonexistent: No such file or directory` as the stream, so
    `read`'s `[ -f ] && [ -r ]` check first is what makes a missing file detectable (pre-flight I14 confirmed).
  - `dumpsys activity permissions`: `  * UID 10116 holds:` then `    UriPermission{c0f79dd content://com.android.externalstorage.documents/tree/6AA3-1574%3AROMs [user 0] [prefix]}`
    with a detail line below, `mode=0x3 owned=0x0 global=0x0 persistable=0x3 persisted=0x3 persistedCreate=…`. The flag is
    on its own line, so `uri_grants`'s token rule reads the URIs and its `persisted=0x0` skip can't fire (known). ES-DE's
    two picks are on the SD card `6AA3-1574`. devices.md check 15's "line shape unrecorded" is now recorded here.
  - Installed: RetroArch 1763607214, ES-DE 65 (no APK in extra-apks, so not in this run), Obtainium 23563; PPSSPP not.
    `flip_button_layout` is `1`. `RetroArch/saves` and `states` are empty. `retroarch.cfg` dated 2026-10-12 15:53.
  - `reap plan` (config: SNES and PSP enabled, `apps.ppsspp.data_folder: Emulators/PPSSPP`): 13 RetroArch set lines, all
    from `'nul'` (RetroArch's unbound word confirmed on the device: every hotkey and face bind reads `nul`), the two
    folder keys from RetroArch's absolute defaults; PPSSPP's pick line and the wait note for controls.ini; no mode line
    (already xbox); the notes as designed. Also planned by the other steps, since the scratch workspace has no state:
    PPSSPP's install, Obtainium 23563 -> 23593, the snes9x re-sideload, the Obtainium import. Exit 2. Waiting on "ready".
- 2026-10-21 17:10 CDT — "ready": `reap apply --yes`. Every outcome ok: PPSSPP installed, Obtainium upgraded, snes9x
  sideloaded, `retroarch: wrote 13 keys in retroarch.cfg`, the PPSSPP pick listed (pending), the pack sent (the user
  tapped Continue). Second `plan`: "nothing to do" with the five notes. On the device: all 13 keys read back as wanted
  (`input_enable_hotkey_btn = "109"` … `savestate_directory = "/storage/emulated/0/Save States"`); `Save Files`,
  `Save States` and `Emulators/PPSSPP` created (`drwxrws--- 10109 1023`); no `.reap-tmp` left; the original kept under
  `var/devices/6624e18/originals/…/retroarch.cfg`; `state.json` holds the PPSSPP pick record and RetroArch's three found
  places. `dumpsys package` prints `userId=10113` on Android 13, so the `appId` hedge was unneeded (harmless).
  **Finding:** the written `retroarch.cfg` is now `-rw-r--r-- 2000 1078` (owner shell, mode 644); before, it was
  `-rw-rw---- u0_a113 ext_data_rw` (RetroArch's own, 660). RetroArch's gids are 3003, 1023, 1015, not 1078, so on the
  lower filesystem it can read but not write the file; whether Android 13's FUSE layer gives the app write access to
  its own `Android/data` files regardless is the open question. Test: the user opens RetroArch and quits it normally
  (it rewrites the cfg on exit); then `ls -ln` again. If it can't write, the fix is to write into the existing inode
  (`cp`/`cat >` keeps the app's owner and mode; the app is force-stopped, so push-then-`mv`'s atomicity isn't needed),
  with `mv` only when the file didn't exist.
- 2026-10-21 17:17 CDT — the user opened RetroArch (Hotkey Enable showed "button 109", so the file was read), quit it from
  the menu at 17:15:20 (logcat). The cfg is unchanged: owner shell, 644, 17:10, same size, although
  `config_save_on_exit = "true"`. Devices.md check 13 answered: an app reads a file reap replaced in its Android/data
  folder, but can't rewrite it, because push-then-`mv` makes the file the shell user's. Ruling: write into the existing
  file (`cp -f tmp file`, then `rm -f tmp`), keeping the app's owner and mode; the app is force-stopped during the write,
  so the replace's atomicity bought nothing. Fix dispatched on the branch (Opus 5.5). The Nova's cfg stays shell-owned
  until RetroArch recreates it: needs the user's yes to delete it (the kept original can't be restored with RetroArch's
  ownership from the shell), launch RetroArch once, then `apply` again and the quit test.
  Also: the user corrected me on `quit_press_twice`: it applies to the exit hotkey, not the menu's Quit entry (the docs
  say it right; I had conflated them).
- 2026-10-21 17:25 CDT — the user's stronger test: Show Advanced Settings turned off in RetroArch, then quit from the
  menu. The file still reads `menu_show_advanced_settings = "true"`, time 17:10, owner shell: RetroArch cannot write
  the file reap replaced. Cause confirmed. Recovery on the Nova needs the user's yes: delete the shell-owned cfg,
  launch RetroArch once and quit so it recreates its own (defaults), then `apply` with the fixed code and the test again.
- 2026-10-21 (after 17:25 CDT) — the fix landed at e3a8a4f (`cp -f` + `rm -f`; devices.md check 13's result; the fake's
  `deleted` list pins "written in place"; 1071 passed). Ruling on its concern: plain `cp`, since `cp -f` deletes and
  recreates a destination it can't open, shell-owned again and silently. Resumed for that; review follows.
- 2026-10-21 (later) — plain `cp` landed at ce6e9c3. Review (Opus 5.5): Ready, 0 Important, 5 Minor (the re-check should
  name the mode too; writing.md generalised one device's result; the fake still handled `mv -f` and any `rm -f`; no
  refused-`cp` test). All five pulled into one round, since they are the guards this bug slipped past.
- 2026-10-21 17:41 CDT — the round landed at c17bc60 (1072 passed); its re-review passed (one overclaim in the fix's task
  file, corrected here). The branch is complete again at c17bc60. Left on the backlog: the comment in files.py:116-118
  states the shell-owner fact without the `Android/data` scope the doc now has. Waiting on the user's yes to delete the
  Nova's shell-owned cfg, then RetroArch recreates it, `apply`, and the change-and-quit test (check 13's rewrite half).
- ~2026-10-21 21:47 CDT (the fresh cfg's time on the device) — "yes you can delete it": `rm` of the shell-owned cfg; the user opened and quit RetroArch,
  which wrote a fresh `retroarch.cfg` (`-rw-rw---- 10113 1078`, 114234 bytes). `plan`: exactly the 13 set lines again
  (the fresh file holds `nul`s and RetroArch's default folders). `apply --yes` with the fixed code: `wrote 13 keys`;
  afterwards the file is still `-rw-rw---- 10113 1078`, 114220 bytes, every key read back as wanted.
- 2026-10-21 21:51 CDT (the rewrite at ~21:49, the file's time) — the user turned Show Advanced Settings off and quit from the menu: the file is now 114221 bytes,
  21:49 on the device's clock, still `-rw-rw---- 10113 1078`; `menu_show_advanced_settings = "false"`, and reap's keys
  (`input_enable_hotkey_btn = "109"`, `input_player1_a_btn = "96"`, `savefile_directory = …/Save Files`) survived
  RetroArch's rewrite. **Check 13 passes with the in-place write**: an app reads and later rewrites a file reap wrote
  into its Android/data folder, and reap's keys stay. Not done on the Nova: a save landing in `Save Files` (no SNES
  game on the device), PPSSPP's pick (the user's, any time).

## The run's ledger (from `.superpowers/sdd/impl-08-settings-step/progress.md`)
 Device step after the merge: the two read-only captures,
  then plan/apply/plan on the Nova.
# SDD ledger — plan: plans/2026-10-20-impl-08-settings-step.md

Spec: plans/2026-10-20-impl-08-design.md (reachable). Branch impl-08-settings-step from main 59ce5bb. Baseline 894 passed, 1 skipped.
Every subagent on Opus 5.5 (memory subagent-models). Task 6 skippable on the user's word.

## Pre-execution conflict scan (2026-10-20 22:24 CDT)

| pair / task | produces vs consumes | found |
|---|---|---|
| 1 ↔ 5 | `parse(format, data) -> Document`; `Document.get/set(key, value, key_type=)/keys/render` ↔ step reads, compares, sets with `find_key(...).type` | agree |
| 2 ↔ 5 | `KeyChange(file,key,value,label)`, `Instruction(label,text,folder)`, `Note(text)`, `app_wanted(app, mapping, stored, settings, effective, arrangement)`, `arrangement_for`, `plan_mode/apply_mode` ↔ step | agree |
| 2 ↔ 4 | `KeyChange/Instruction/Note` reused by `move()` | agree |
| 3 ↔ 5 | `Access(model, granted, predicted)`, `predict(apk, device_sdk, planned)`, `read(dev, package, device_sdk)`, `PackageInfo.uid/target_sdk` ↔ step's `_work` | Task 3's interface line writes `read(dev, package)` and then says it takes `device_sdk`; its test calls `read(dev, pkg, 33)`. **Ruling:** `read(dev, package, device_sdk)` — the test is the pin — costs a signature edit if wrong |
| 3 ↔ 4 | `Access.can_read/can_write(volume)` ↔ `locate`'s `path_access`, `move`'s key rule | agree |
| 3 ↔ grants step | `needed_grants(device, plans, device_sdk)` changes; Task 5 reads `earlier["grants"].data` (list[Grant]), unchanged | agree |
| 4 ↔ 5 | `AppContext`, `locate`, `move`, `absolute`, `volume_of`; `DeviceLike.read/exists`, `uri_grants(dev, uid)` ↔ step | agree |
| 5 ↔ 6 | `AppWork` gains `moves`; `SettingsStep(move_files=)` exists from Task 5 (`default_steps` passes `getattr(args, "move_files", False)`; the flag is parsed in Task 6) | agree |
| 5 ↔ 7 | ES-DE end-to-end test in Task 7 uses Task 5's step and Task 3's grants; `take_over(wants, extras, catalog)` is Task 7's only signature change | agree; test callers of `take_over` must change (in the brief) |
| 1, 3, 5, 7 ↔ architecture.md | Task 1 adds `reap.settings` (5), Task 3 `reap.access` (3) to the layer table; Task 5 the Steps row; Task 7 completes the module table | agree |
| Task 1 self | tests pin CRLF, repeat keys, es_settings escape and key_type; `check_raw_value(format=)` ↔ test on `netplay_nickname` (a `string` key of retroarch.cfg in the stored scan) | agree |
| Task 2 self | `test_a_by_hand_block_lists_every_setting_once` expects 12 = 14 settings − 2 device | agree |
| Task 5 self | "wrote 13 keys": 7 hotkeys + 4 binds + savefile_directory + savestate_directory (`states` moved by key `savestate_directory` in the stored scan) | agree |
| Task 5 self | `controller_from(run.values["controller"], profile=...)`: `values["controller"]` is the in-profile form, which `controller_from` takes with `profile=` | agree |
| rubric | no task mandates an assertion-free test or a duplicated logic block; `_close`'s launch and `cores.sideload.first_launch` are two lines each in two layer-5 units that can't import each other — accepted duplication | noted |

## Pre-flight (Opus 5.5, read-only, scratch copy; report `preflight-report.md`: 4 Critical, 15 Important, 18 Minor; scratch suite 978 passed, 6 failed, each a finding)

Rulings, applied to the plan by `preflight-edits.py` (47 replacements, each matched once), plan copied to the main checkout:
- C1 accepted: Task 3 names the four existing test files it breaks, with the fixes. Costs nothing if wrong.
- C2 accepted: Task 5 gives `InstallingDevice` quiet fallbacks for the step's commands, a conftest sleep fixture, and the cores device-lost test its new expected line. Cost if wrong: a fake answering too quietly hides a real command; the step's own tests script the commands explicitly.
- C3 accepted: the package-only Problem moves to `AppsStep.plan` after `take_over`; `wanted_apps` skips such an app. Cost if wrong: an unwanted ES-DE catalog entry would be silent, which is the intent.
- C4 accepted: the catalog count test becomes 21; defaults.md's Apps table gains ES-DE.
- I1 accepted: rule 4 exempts `controls.layout` when binds exist and `hotkeys.modifier` under chords.
- I2 accepted: label `data_folder` for the data place. I3 accepted: a mover's `needs` on a private key skips `at` (writing.md:197). I4 accepted.
- I5 accepted: Task 5's fixture is `CFG` without the hotkey line. I6 ruling: the warning names app keys (`retroarch`); display names are a data field this plan doesn't add. I7 accepted (bare paths; melonDS's `Save Files` mkdir exercises the quoting). I8 accepted: 4 lines / 8 lines, 8 pending, 8 records, with the quoted mkdir. I9 accepted: `push` fills `remote_files`; `mv -f`, `mkdir -p` fallbacks in the fake.
- I10 accepted: `AppWork.found`; `_work` computes the arrangement from `run`. I11 accepted: planned = planned grants ∪ granted ∪ MANAGE_OP when the app op is allow. I12 accepted: a file with a problem has no changes; `FormatError` caught per file in apply. I13 accepted: the cores step's pattern, no re-raise.
- I14 accepted: `read` checks `[ -f ]` through `shell` first, then `exec-out` with one argument; the device capture (`exec-out cat /nonexistent; echo $?`) goes into the Running section's device step. Cost if wrong: one extra shell round trip per file.
- I15 ruling: `uri_grants` takes every `content://` token in the UID block (right under both guessed shapes), skipping lines marked not persisted; the stale "stays open" sentences fixed; the Nova capture of `dumpsys activity permissions` added to the device step. Cost if wrong: a transient grant counted as a pick; the wanted-folder rule still has to match it.
- M1–M8, M10–M18 accepted as proposed (mode field; signature; 0x12 bool; dataclass defaults; the loop note carried; `dev.reads`; the made-up test's config; columns 16/30; label `folders.<purpose>.<place>` for a shared purpose and one system-files note per app; an earlier run's listed pick counts; `delete=False`; one `exec-out` argument; `: restricted=true` names; a real `string` key; "kept verbatim"; absolute folders in a by-hand block; no chord for `none`).
- M9 ruling: the word `default` as RetroArch's unset stays in `locate` beside the stored key's `default`, with a backlog line for the RetroArch scanner to record path defaults. Cost if wrong: a general module knows one app's word; the fix is data.

Plan edits committed on the branch as 86b4868 (2026-10-20 23:02 CDT). Briefs re-cut from the edited plan.

## Tasks

Task 1: dispatched (Opus 5.5), BASE 86b4868.
Task 1: DONE_WITH_CONCERNS at 59e1645 (914 passed). Beyond the brief, each with a test: a UTF-8 BOM kept (PPSSPP writes one), indented INI comments, `\xNN` in messages, one configuration.md sentence.
Task 1: Ruling: the line-break refusal covers es_settings_xml too (the handler is line-based; a `\n` value corrupts the file) — fixed before review by resuming the implementer — costs one more refused value shape if wrong.
Task 1: minor (deferred): a `"` inside a retroarch_cfg string value is written as `k = "a"b"`; whether RetroArch's reader copes is unchecked. For the final review / phase 6.
Task 1: concern fix landed b866b1f (+ df5b906, task-file text); 915 passed. Review dispatched (Opus 5.5) on 86b4868..df5b906, package `task-1-review-package.md`.
Task 1: review: spec ✅, quality Needs fixes. 1 Important (plan-mandated conflict: `splitlines` vs the `\n`/`\r` refusal; `\x0c` grows a file every run). Ruling: line ends are `\r\n`, `\n`, `\r` only — matches the refusal and the apps' readers — costs nothing if wrong.
Task 1: Ruling: minors pulled into round 1 as fail-open/constraint gaps: `set` raises FormatError on a line break; a test ties `_LINE_FORMATS` to `FORMATS_HANDLED`; the `Save State` docstring word. Cost: a few minutes.
Task 1: minor (deferred): INI values are trimmed by the key regex, so a raw string with leading/trailing spaces never reads back equal (Task 5's compare, or validation, decides); coverage gaps (INI `_add` into section "" / a header with no keys, repeated INI keys, missing final newline on INI/es); the backlog line for the newline refusal is now done (Task 7 removes it); the task file's Open items need backlog lines at the run's end.
Task 1: ⚠️ for Task 7: writing.md:323-331 still lists the formats as planned; spec Status.
Task 1: fix round 1/5 (4 addressed, 0 open — line ends CR/LF only; `set` refuses a line break; `_LINE_FORMATS` test; docstring; commits df5b906..03b8d66). Re-review: no new Critical/Important.
Task 1: minor (deferred): formats.py:18's comment claims "the apps read lines so" without a source (cite the ruling instead); es_settings_xml writes `\x0b`, `\x0c`, `\x1c`-`\x1e` unescaped, which XML 1.0 forbids (ES-DE's reader unverified; phase 6 or validation).
Task 1: complete (commits 86b4868..03b8d66, review clean). 918 passed, 1 skipped.

Task 2: dispatched (Opus 5.5), BASE 03b8d66.
Task 2: DONE_WITH_CONCERNS at 81d4d69 (967 passed; 18+22+9 tests).
Task 2: Ruling: rule 4 exempts `hotkeys.modifier` whenever the hotkey shape isn't "modifier" (no key could take it; under "none" the app note already says it) — fixed before review — costs one fewer note if wrong.
Task 2: Ruling: `absolute(storage, folder)` lives in `wanted.py`; Task 4's `places.py` imports it (places imports wanted, not the reverse) — carried into Task 4's dispatch — costs nothing if wrong.
Task 2: minor (deferred): `binds.device` (the pad-name key) isn't written; no shipped mapping has one (Dolphin's will).
Task 2: implementer's readings, accepted: `ModePlan.line` is None without a change; the one-arrangement note names `probed.model`; the unbound-word error says "this mapping"; the switch key/value go through `shlex.quote`.
Task 2: concern fix landed 473cc2a (968 passed); ES-DE's notes are 6 under the ruling (the design view said 7; Task 7's docs say 6). `wanted._absolute` is private: Task 4 makes it public as `absolute` and imports it. Review dispatched (Opus 5.5) on 03b8d66..473cc2a, package `task-2-review-package.md`.
Task 2: review: spec ✅, quality Approved, 1 Important (code vs writing.md:243: an app with no hotkey keys gets one note, the code gives six). Ruling: the doc wins — one `"<app>: no hotkey keys"` note when the mapping routes no hotkeys at all; per-action notes stay for partial apps — costs one note's wording if wrong.
Task 2: Ruling: minors pulled into round 1: the chord silently dropped by `text`/`keycode` (fail-open → Unencodable); the by-hand values lookup through `encode("text")`; tests for the per-bind Unencodable path and PPSSPP's nintendo swap.
Task 2: minor (deferred): `(empty)` for an empty `settings get` read; `typing.Iterator` vs `collections.abc`; a 121-column line.
Task 2: ⚠️ for Task 5 (carried into its dispatch): pass `storage=run.values["device"]["storage"]` to `app_wanted`, else by-hand folders on an SD-card device print internal storage; print the no-switch note once (`ModePlan.note` and `arrangement_for`'s note are the same string).
Task 2: fix round 1/5 dispatched (resumed implementer), FIX_BASE 473cc2a.
Task 2: fix landed df9ab02 (972 passed). Re-review dispatched (Opus 5.5) on 473cc2a..df9ab02. Task 7's plan text corrected to one ES-DE note (plan edited in the worktree; brief re-cut at Task 7's dispatch).
Task 2: fix round 1/5 (4 addressed, 0 open — one-note rule; chord refused by one-button encoders; by-hand lookup via encode("text"); two tests; commits 473cc2a..df9ab02). Re-review: no new Critical/Important.
Task 2: minor (deferred): `_text` refuses a chord even for a `none` value (encoders.py:55-58), unlike `_keycode` and `_ppsspp_binding`; no shipped chords app has a text-encoded hotkey route. For the final review.
Task 2: complete (commits 03b8d66..df9ab02, review clean). 972 passed, 1 skipped. Plan's rule-4 text and ES-DE sketch updated to the as-built rule.

Task 3: dispatched (Opus 5.5), BASE df9ab02.
Task 3: DONE_WITH_CONCERNS at 7f26958 (986 passed; 14 new).
Task 3: Ruling: `storage_model` follows Android by device SDK: ≤28 every app legacy, no MANAGE op; 29 target-based, no MANAGE op; ≥30 as the brief — the brief's "below 30 → legacy" was mine and wrong for Android 10 — fixed before review — costs nothing on the SDK-33 target models.
Task 3: Ruling: `read` judges `granted` per model like `predict` (legacy: both permissions; all_files: the op; scoped: False) — fixed before review.
Task 3: accepted: no `targetSdk=` in dumpsys → the device's SDK (scoped on a modern device); grants predicted from the plan's APK for held/newer-installed apps (the device is the truth at apply).
Task 3: concern fixes landed 0bbd26d (990 passed). Plan's `storage_model` text and test sketch updated to the as-built rule. Review dispatched (Opus 5.5) on df9ab02..0bbd26d, package `task-3-review-package.md`.
Task 3: review: spec ✅, quality Approved, 1 Important (plan-mandated `^userId=`; Android 13+ may print `appId=`; nothing in the repo settles it). Ruling: accept both spellings — costs nothing if wrong; the Nova capture in the device step settles it.
Task 3: Ruling: minors pulled into round 1: the dead `MANAGE_EXTERNAL_STORAGE` stub in a test; `grants._in_place` duplicating access's op/granted parsing (layer 4 may import layer 3); the task file renamed to its start date (2026-10-21) per the user's rule — later task files are dated the day they start.
Task 3: minor (deferred): false-boolean and first-element-per-tag coverage in axml; `uses-permission-sdk-23` not read; install.md:139-143 states the storage models by target SDK only (the device-SDK rule goes into Task 7's docs); the ⚠️ that real aapt2 APKs aren't exercised (the device step's `reap plan` is).
Task 3: fix round 1/5 dispatched (resumed implementer), FIX_BASE 0bbd26d.
Task 3: fix landed c223785 (991 passed). Re-review dispatched (Opus 5.5) on 0bbd26d..c223785.
Task 3: fix round 1/5 (4 addressed, 0 open — uid from userId or appId; dead stub; `op_allowed` shared; task file dated; commits 0bbd26d..c223785). Re-review: no new Critical/Important.
Task 3: minor (deferred): no test for `_in_place`'s `info is None` branch (fails safe: the grant is re-planned).
Task 3: complete (commits df9ab02..c223785, review clean). 991 passed, 1 skipped.

Task 4: dispatched (Opus 5.5), BASE c223785.
Task 4: DONE_WITH_CONCERNS at d1ed708 (1015 passed; 24 new).
Task 4: accepted as built: a `when: key` on a private file ends the `at` search and goes to the marker search (writing.md over the brief's literal step); the `persisted=0x0` skip may never fire on the real table (the capture settles it).
Task 4: Ruling: the marker search looks only in `at` alternatives whose `when` holds here (a marker where the app can't reach is stale), plus private-key alternatives, the wanted folder, `to` and last-found — fixed before review — costs a missed stale marker if wrong, which "reported, never changed" already excluded.
Task 4: Ruling: `absolute()` strips trailing slashes — fixed before review.
Task 4: Ruling: picker refusals: the volume root, `Download` itself, `Android/data`, `Android/obb` and anything under the last two; `Download`'s subfolders allowed — from my knowledge of Android 11+, to confirm in phase 6 — fixed before review — costs a wrong refusal note if wrong.
Task 4: concern fixes landed 7620e83 (1017 passed). ⚠️ for Task 7's docs: install.md:189, writing.md:212, settings.md:154-155 (the picker's refusal set) and writing.md:186 (marker-search folders "that may hold here"). Review dispatched (Opus 5.5) on c223785..7620e83, package `task-4-review-package.md`.
Task 4: review: spec ✅, quality Approved, 0 Important, 9 Minor. Checked against the 46 shipped places.
Task 4: Ruling: two minors ride into Task 5's dispatch (same files touched): `absolute()` also strips a trailing slash from `storage`; `AdbDevice.read` checks `[ -f x ] && [ -r x ]`. Task 5 must also print one note per app (the data place's note is carried to every place inside it) and cache `exists`/located places per app (14 adb round trips for PPSSPP's 7 places otherwise).
Task 4: minor (deferred): untested branches (picker `kept: key`, the list-key note, a holding `when: key`, an SDK below a range); `move` for a place with no purpose; the volume-root list in two places; first_run treats `both`/`unknown` as "never run" (brief-mandated; unreached).
Task 4: ⚠️ for Task 7: writing.md:211 says a list key gets the folder added (the code says "isn't built"); the backlog line for RetroArch's scanner recording path `default`s; writing.md:178-181's "set of folders" rule (WatermelonDS ROM folders) isn't built — a backlog line. ⚠️ for the device step: the grant table's line shape; the picker refusal set.
Task 4: complete (commits c223785..7620e83, review clean). 1017 passed, 1 skipped.

Task 5: dispatched (Opus 5.5), BASE 7620e83.
Task 5: DONE_WITH_CONCERNS at 03ea53d (1041 passed; 24 new; `settings/files.py` split out of `step.py` at 471 lines).
Task 5: Ruling: the `app_external` and `shared` bases resolve against the primary root, not `device.storage` (an SD-card storage would make RetroArch's cfg unfindable and every run pending) — my earlier "same storage for AppContext" ruling was wrong — fixed before review — costs nothing on a primary-storage device.
Task 5: accepted beyond the brief: the `files.py` split; `device.storage` stripped of a trailing slash; an unreadable file is a problem, not absent; the first-run launch before any write; 16/30 columns.
Task 5: concern fix landed d4c5cf1 (1042 passed). Note for the device step: PPSSPP's mapping `reviewed.version` is `v1.20.4` while the installed versionName may read `1.20.4`, so the "newer than its mapping" note may fire wrongly on the Nova. Review dispatched (Opus 5.5) on 7620e83..d4c5cf1, package `task-5-review-package.md`.
Task 5: review: spec ✅ (a scratch run confirmed `plan` sends no write command), quality Approved, 0 Important, 11 Minor.
Task 5: Ruling: minors pulled into round 1 as spec-promise gaps: apply's scope is the plan's (an app or file the recompute newly wants is reported, not written); the read-back compares bytes; `(secret)` in set lines; the warning names only apps apply closes; instructions on a lost device get NOT_ATTEMPTED; the leftovers (rstrip, `AppContext.storage`, a shared `DATA_FOLDER` label); the task file's Decisions/Open. Cost: one round.
Task 5: minor (deferred): a local `OSError` writing the original or the temp file escapes `apply_device` as a non-ReapError and stops the run (the cores step has the same exposure); `Reads` built in two phases; coverage gaps (a DeviceError in the recompute, the blocked-app skip, a mixed present/launch app).
Task 5: ⚠️ for the device step: the first-run launch's 3 s; `[ -f ] && [ -r ]` under the adb shell user on `Android/data` (SDK 33+); PPSSPP's versionName vs `reviewed.version` `v1.20.4` (backlog line at the run's end).
Task 5: fix round 1/5 dispatched (resumed implementer), FIX_BASE d4c5cf1.
Task 5: fix landed d2acc10 (1047 passed; apply's scope covers instructions too; `AppContext.storage` removed; step.py 409 lines). Re-review dispatched (Opus 5.5) on d4c5cf1..d2acc10.
Task 5: fix round 1/5 (7 addressed, 0 open; commits d4c5cf1..d2acc10). Re-review: no new Critical/Important; the plan's Task 4 `AppContext`/`absolute` lines updated to as built.
Task 5: minor (deferred): a launcher app set as the device's home (ES-DE) may restart after its force-stop, so a later save could undo a write (the byte read-back catches an immediate one) — phase 6; writing.md:140 says apply closes the app before waiting for a first-run file, which fits the `launch` case only (Task 7's docs).
Task 5: complete (commits 7620e83..d2acc10, review clean). 1047 passed, 1 skipped.

Task 6: not dispatched yet — the plan says to ask; the user was asked at ~09:00 CDT and hasn't answered. Task 7 runs first; Task 6 on the user's word.
Task 7: dispatched (Opus 5.5), BASE d2acc10.
Task 7: DONE_WITH_CONCERNS at e1516f2 (885fdf3 code, e1516f2 docs+backlog; 1054 passed).
Task 7: Ruling: install.md's "reap reads every grant back after making it" is a spec promise; the implementer weakened the doc to match `GrantsStep.apply`. Wrong direction: the code keeps the promise (`_in_place` exists), the doc is restored — goes into the fix round with the review's findings — costs one read per grant made.
Task 7: accepted: exactly one extra takes a catalog key; the clash error wins over "no APK there has package"; failed keys left out of the catalog; scanning.md's `keycode` wording follows the code (`values` read for `none`).
Task 7: review dispatched (Opus 5.5) on d2acc10..e1516f2, package `task-7-review-package.md`.
Task 7: review: spec ❌ (two doc promises weakened to fit the code), quality Needs fixes. Rulings: the code keeps the promise in both — the grants step reads each grant back (`_in_place`); `locate` emits the beside-ROM note the plan specified — and the "says where reap looked" message is restored (the plan had dropped it by omission). Cost: one round; one `dumpsys`/`appops` read per grant made.
Task 7: Ruling: minors pulled in: one fact one doc (the picker's refusal set in install.md only; the record fields in writing.md only); spec Status lists the three remaining unbuilt rules; two wordings.
Task 7: fix round 1/5 dispatched (resumed implementer), FIX_BASE e1516f2.
Task 7: fix landed 46896fd + 1d500ac (1057 passed; `grants.in_place` public; `Located.looked`). Re-review dispatched (Opus 5.5) on e1516f2..1d500ac.
Task 7: fix round 1/5 (5 addressed, 0 open; commits e1516f2..1d500ac). Re-review: no new Critical/Important.
Task 7: minor (deferred): the beside-ROM note is carried from `saves` to `states` (deduped in the step; shows only when `folders.states` is set without `folders.saves`); `looked` lists the marker search's candidates but not the grant folders also checked; spec.md:20 unwrapped.
Task 7: complete (commits d2acc10..1d500ac, review clean). 1057 passed, 1 skipped.

Final review: dispatched (Opus 5.5) on 59ce5bb..1d500ac, package `final-review-package.md` (8,813 lines), with the ledger's deferred/parked lines to triage.

Final review: With fixes. 0 Critical; 4 Important (a refused push/mv/put is reported as a lost device, skipping later apps — I13's premise was incomplete, the cores and install steps probe the device; a fresh PPSSPP with no data_folder fails `plan` instead of a pending first-run outcome — Task 7's docs pass had removed "and the first run doesn't create it" from "Find the file"; a key-moved folder is never created, and RetroArch ignores a savefile_directory that doesn't exist; Task 6 unbuilt means the first Nova apply hides existing saves — the user's decision); 8 Minor. Deferred minors triaged: all stay parked except Task 7's three (need backlog lines), spec.md:20's wrap, and "a DeviceError in the recompute" (part of Important 1).
Final review: Ruling: one fix wave with Importants 1–3, Minors 1–3 and 5–8, L73 and L130c (each a few lines; 1 and 2 are the two likeliest first-run failures; 3 is a silent one). Ruling on 2: an app the apps step installs this run (or not installed) whose data place is unknown and whose `first_run.asks` isn't `nothing` gets a plan note and a pending apply outcome naming the pick; an app installed before keeps the "set data_folder" problem. Ruling on Minor 2: the no-mapping note is for apps that are some system's emulator in the catalog (Obtainium isn't), writing.md's sentence says "emulator". Ruling on Minor 3: compare version names with a leading `v` stripped on both sides. Cost if wrong: a review seat and a few lines each.
Final review: Important 4 (Task 6) → surfaced to the user with the merge question.
Final fix wave: landed 8a6e7aa (code, 9 files) + eb2d2fd (docs, backlog, task file); 1071 passed, 1 skipped (14 tests added). Accepted as built: the first-run note never names `data_folder` (the pick instruction comes first when one is set); "no controller facts" is one note for a modifier app, and `hotkeys.modifier: none` is exempt; a missing or `tap` first_run reads "tap through its setup"; a refused `mkdir` for a pick folder skips the probe (fails as before). Scoped re-review dispatched (Opus 5.5) on 1d500ac..eb2d2fd.

Final fix wave: re-review (1d500ac..eb2d2fd): all 13 findings addressed, no new Critical/Important. Residuals, parked — Ruling: no second wave; three doc overclaims (writing.md "Errors" `true` after every failed command; spec.md "creates each folder it moves a place to" vs a `preference` move; writing.md "Hotkeys" one note for no facts holds for a modifier app only), a test gap (`apply_mode`'s lost-device branch), "N places" wording, a deleted key-moved folder not recreated, the version prefix compare — all on the backlog for the user to pick up or drop. Cost if wrong: a reader of the docs trusts three sentences a little more than the code earns until they're fixed.
Branch complete at eb2d2fd (2026-10-21 11:52 CDT): 36 commits over 59ce5bb; 1071 passed, 1 skipped on 3.13 and 3.11. Merge and worktree removal wait on the user; Task 6 waits on the user's word.

Ruling: the whole-branch review runs after Task 7 without Task 6 (the plan says ask before Task 6; asked ~09:00 CDT, no answer). If the user says "run 6" later, Task 6 gets its task review and a scoped re-review of the final-review range. Cost if wrong: one more review seat.

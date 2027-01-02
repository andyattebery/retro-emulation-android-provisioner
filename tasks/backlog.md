# Backlog

Every item a run or a review left over, in one place. A run is not done until its leftovers are here, and its
final message links the lines it added. Each plan's pre-flight lists the lines that touch the plan's files. A line
leaves when its item is done or dropped (git keeps the history). One line per item: date, the run it came from,
the item, and where the detail is.

## Waits on the user

- 2026-12-26 library copy → the user, in copy-library: one decision there, whether a copy or a report is refused outright
  when every source folder is missing (the library's disk not mounted). Today it reports nothing to send and exits 0.
  reap spots that case in the report and `plan` says nothing was checked, so it doesn't wait on this.
  Its five changes for reap are in its `main`, pushed. (tasks/2026-12-26-copy-library-interface.md)
- 2026-12-24 gc-ps2-rp5 → the user's yes: deleting the 31 merged branches left after their worktrees were removed on
  2026-12-24 (every one is in `main`; the review thread's branch and worktree stay while it works).
  (tasks/2026-12-22-gc-ps2-rp5.md, "Where it stands")
- 2026-12-24 shader plan S4 → the user, with a handheld on Vulkan: the look at `game-boy-advance` and `game-boy-color`
  (check 60 for the two), and then their systems' defaults. The looks are built and usable by name; no device has
  shown them, because the RP5 left before the check. To do: give `nintendo_game_boy_advance` and
  `nintendo_game_boy_color` their look in a config, `reap apply`, start one game of each, and compare with the three
  presets appended in RetroArch's menu. If right: `settings: {display: {shader: …}}` for the two systems in
  `defaults.yaml`, and thirteen becomes fifteen in `tests/test_builtin_data.py`, `tests/test_settings_shaders.py`,
  defaults.md, settings.md, configuration.md and spec.md. (tasks/2026-12-24-shader-plan-s4.md; docs/topics/devices.md,
  check 60)
- 2026-12-22 what-the-tests-catch → whether to close the gaps it found: faults of one line that no test notices, such as
  `--move-files` carrying off another app's folder, or `n` applying the changes. About eight new tests and three stricter
  stand-ins. (tasks/2026-12-22-what-the-tests-catch.md, "What would close them")
- 2026-12-22 what-the-tests-catch → fourteen tests of lines nothing reaches: remove each with its line, or keep both. The
  removal of 2026-12-23 left them in. (tasks/2026-12-22-what-the-tests-catch.md, "Fourteen tests that go
  with their code, or stay with it")
- 2026-12-22 copy-library-facts → copy-library's C3, seven optional BIOS entries (Atari 5200, 7800 and Lynx, Pokémon Mini, Master
  System, Game Gear, Genesis).
  (tasks/2026-12-22-copy-library-facts.md, "What could change in copy-library")
- 2026-11-08 impl-09 plan → decision 6: which of aPS3e's three ES-DE commands (`aPS3e Game Serial (Standalone)`,
  `aPS3e Directory (Standalone)`, `aPS3e ISO (Standalone)`) goes in `esde.yaml`'s `emulator.prefer.aps3e`; it depends on
  how the PS3 library is laid out. Until then `plan` writes the first and notes it. (plans/2026-11-08-impl-09-design.md)
- 2026-11-09 impl-09 → whether to give a place's `at` alternative a file-exists condition. With ES-DE's
  `LegacyGamelistFileLocation` on, ES-DE reads `<ROMs>/<system>/gamelist.xml` when that file exists, else the data
  folder's; a `when` can't say "and the file exists", and the step may name no app's key, so reap always writes the
  data folder's gamelist, and writing.md says the label then has no effect. Building it is a schema change
  and ES-DE's scanner reading that alternative. (plans/2026-11-08-impl-09-design.md, decision 8 and
  its pre-flight note; docs/topics/writing.md "A frontend's emulator for each system")
- 2026-11-09 impl-09 → a handheld with ES-DE and a system on an emulator that isn't ES-DE's default: `docs/topics/devices.md`
  open check 18, that ES-DE accepts a gamelist reap created, with no `<INVALID>` dialog. (plans/2026-11-08-impl-09-design.md, "After the
  merge, on the Nova", "Enforced by code, or convention")
- 2026-11-09 impl-09 → phase 6 with ES-DE: with one folder picked for both its data folder and its ROM folder,
  whether both markers (`settings/es_settings.xml`, `.nomedia`) are there when reap reads the picks back; with both,
  both places are found there and the shared-folder guard refuses any move from it. (plans/2026-11-08-impl-09-design.md,
  decision 9; tasks/2026-10-14-esde-scanner-run.md)
- 2026-11-09 impl-09 → whether reap writes per-game files (RetroArch's `game_override`, PPSSPP's `{game_id}` files) or
  remaps (RetroArch's `*_remap` places; their per-controller paths hold `{controller}`, which nothing fills). None is
  written, and no config key names a game; reap reads a game's override in a core's folder only to note a managed
  key it sets. (plans/2026-11-08-impl-09-design.md, "Not in this plan"; docs/topics/writing.md "RetroArch's per-core
  and per-system files")
- 2026-12-25 library-copy-design → the user, when reap is released: copy-library isn't published, so reap's docs would
  describe a `library.command` nobody else can get. Publish it, or describe the report so another tool could give it.
  (plans/2026-12-25-library-copy-design.md, "What it leaves open")
- 2026-10-20 impl-06: Task 5 of `plans/2026-10-19-impl-06-model-probe.md`, the device probe for an app with no public
  source (`reap-scan apps probe`, `Source`'s device form, format 6, `accept --reviewed`), was not run: the user wanted
  "configure these manually" without a probe, which the `by_hand` mapping block now gives DuckStation and NetherSX2.
  The probe is still what would give them places (where saves live) and keys for `raw`; run it when those matter.
  (tasks/2026-10-20-by-hand-without-a-scan.md)
- 2026-10-20 by-hand-without-a-scan → phase 6 on a device: DuckStation's and NetherSX2's `by_hand.where` are coarse
  ("in <app>'s settings"); the earlier project recorded no settings facts for either, so the screens that hold the
  hotkeys and the face-button layout are unknown until someone looks in the app and refines the text.
  (tasks/2026-10-20-by-hand-without-a-scan.md)
- 2026-10-12 impl-01: `spec.md:27` gives `thor` as an example codename, but the Thor reports `kalama`; proposed
  `kona` or `PocketDMG`. (tasks/2026-10-12-impl-01-run.md)
- 2026-10-12 spec-installation: whether the name `reap` is free on PyPI; it matters only when publishing.
  (tasks/2026-10-12-spec-installation.md)
- 2026-10-14 impl-05: `reap-scan apps accept APP --reviewed`, to store the reviewed commit again. The trigger set on
  2026-10-14 (an app's newest release past its reviewed one) fired with WatermelonDS rc3, and rc2 was re-stored by a
  one-off script. Display plans 2 and 3 (2026-12-23) each do the same by hand or by script: the scanner changed and the
  release didn't. (tasks/2026-10-14-impl-05-run.md, 2026-10-14-esde-scanner.md,
  2026-10-16-scanner-sweep-task-4-accept.md, plans/2026-12-23-display-3-armsx2-hakux.md)
- 2026-10-14 impl-05: where type corrections live for the ten `retroarch.cfg` keys RetroArch declares `SETTING_PATH`
  (URLs, passwords, an IP, a nickname): the mapping, or a list in the scanner. (tasks/2026-10-14-impl-05-run.md)
- 2026-10-14 impl-05: whether a successful `accept` prints the report (a tag
  cut between `scan` and `accept` is stored unseen); one Broken rule for both stored-scan cases
  (`scan/compare.py:88-102`). (tasks/2026-10-14-impl-05-run.md)
- 2026-10-13 app-configuration: ES-DE's custom systems: does reap write `custom_systems/es_systems.xml` (a system's
  folder on another volume), or leave ES-DE's systems as bundled? (tasks/2026-10-13-app-configuration.md,
  2026-10-14-esde-research.md)
- 2026-10-16 watermelonds-scanner: two parked reader rules: a typed `android:persistent="false"` element is dropped
  without looking for its writer; a list with no arrays is a `string` without the design view's class condition.
  (tasks/2026-10-16-watermelonds-scanner-run.md)
- 2026-10-16 scanner-coverage: the nightly run (plan 3) needs your decisions on the repository it runs in, the token
  and the issue format. (tasks/2026-10-16-scanner-coverage.md)
- 2026-10-16 scanner-sweep: `spec.md:277-279`'s promise is a shade stronger than the code for files read only for
  their opener (`AppModule.kt` is quiet unless it holds a getter); `Tree.reads` has no consumer: keep it or drop it.
  (tasks/2026-10-16-scanner-sweep-run.md)
- 2026-10-12 device-checks: `devices.md` open checks 8 (the Thor's second screen) and 11 (Cemu, once it has a mapping) have no
  result; check 5's `adb install -r` half waits for Android 14+. (tasks/2026-10-12-device-checks.md, 2026-10-13-app-configuration.md, 2026-10-13-impl-04-run.md)
- 2026-10-16 watermelonds-scanner: on the Thor, beyond `devices.md`: the release receiver behind `setprop
  debug.melonds.release_state_commands 1`, and a write with the app closed; the settings mirror's restore dialog;
  `dumpsys activity permissions` with several ROM-folder grants. (tasks/2026-10-16-watermelonds-research.md,
  2026-10-16-watermelonds-scanner.md)
- 2026-10-15 ppsspp-scanner: on a device: PPSSPP's Retroid default map (`Cross` on `BUTTON_B`) on reap's models;
  melonDS's first-start writes (`theme`, the MAC address) as they land. (tasks/2026-10-15-ppsspp-research.md,
  2026-10-15-melonds-research.md)
- 2026-10-19 impl-06: Task 5 of the plan (the device probe for an app with no public source: `Source`'s device form,
  format 6, `accept --reviewed`, `reap-scan apps probe`) was not run; the plan says to ask first. Tasks 1–4 stand
  alone. (plans/2026-10-19-impl-06-model-probe.md)
- 2026-10-19 impl-06: whether M1/M2 become slots (`SLOTS` has 24: 16 buttons and 8 stick directions); the design
  defers them, so no controller facts and no serial profile can name the back buttons today.
  (plans/2026-10-19-impl-06-design.md, tasks/2026-10-19-impl-06-model-probe.md)
- 2026-10-21 impl-08 → phase 6 on the Nova, before the first `apply`: two read-only captures. `adb shell dumpsys
  activity permissions`, the grant table's line shape, which no record in the repo holds (`uri_grants` takes any
  tree URI in the uid's block until then); `adb exec-out cat /nonexistent; echo $?`, whether `exec-out` carries an
  exit status (`read` checks `[ -f ] && [ -r ]` first, so doesn't depend on it).
  (plans/2026-10-20-impl-08-settings-step.md, Running this plan, step 8)
- 2026-10-21 impl-08 → phase 6 on the Nova: the folder picker's refusal set in `places.py` (a volume root, `Download`
  itself, `Android/data`, `Android/obb` and everything under them, Android 11+) is from the controller's knowledge,
  not a device. (src/reap/settings/places.py:28-31)
- 2026-10-21 impl-08 → phase 6 on the Nova: `[ -f ] && [ -r ]` on a file in an app's `Android/data` folder under the
  adb shell user on SDK 33+: a false `-r` would make a readable file "there, but reap can't read it".
  (src/reap/device/adb.py, `read`)
- 2026-10-21 impl-08 → phase 6 on the Nova: whether RetroArch's cfg reader copes with a `"` inside a quoted value
  (reap writes `k = "a"b"`). (src/reap/settings/formats.py)
- 2026-10-21 impl-08 → phase 6 on the Nova: whether ES-DE's reader accepts control characters written unescaped in
  `es_settings.xml`. (src/reap/settings/formats.py)
- 2026-10-21 impl-08 → phase 6 on the Nova: whether a launcher set as home (ES-DE) restarts after its force-stop and
  later saves its old settings over the ones reap wrote. (src/reap/settings/step.py, `_close`)
- 2026-10-21 impl-08 Task 6 → phase 6 on a device with an SD card: `--move-files` across volumes (internal storage
  to the card), where `mv` copies then deletes; a big saves folder's time is unmeasured.
  (src/reap/settings/step.py, `_move`)
- 2026-10-21 impl-08 Task 6 review → `mv -n` as a backstop for a dangling symlink at the target, which `exists`
  (`[ -e ]`) calls absent, so plain `mv` would replace it. (src/reap/settings/step.py, `_move`)
- 2026-10-21 impl-08 Task 6 review → `--move-files` runs one `adb shell mv` per item (plus an `exists` each), with no
  progress shown: a saves folder of thousands of items costs thousands of round trips. (src/reap/settings/step.py,
  `_move`)
- 2026-10-21 impl-08 Task 6 review → the volume-root regex covers `/storage/emulated/0`, `/sdcard` and
  `/storage/XXXX-XXXX` only: not `/storage/self/primary`, `/mnt/sdcard`, or an SD card id that isn't 4-4 hex.
  (src/reap/settings/places.py, `_VOLUME_ROOT`)
- 2026-10-21 impl-08 Task 6 re-review → `--move-files`: a move the plan lists is skipped silently by apply when its `new`
  is shared with a move that was held (an old folder that couldn't be listed), since `keyed` is computed before
  `_keeping(held)`; a listed move whose `new` another move holds is skipped the same way. Both keys stay unwritten and
  nothing moves; only the outcome is missing. (src/reap/settings/step.py:356-358, :646, :689)
- 2026-10-21 impl-08 Task 6 re-review → four doc sentences overclaim the shared-folder guard (spec.md feature 10,
  install.md Safety rules, writing.md Safety, architecture.md): the code refuses a move out of your folders and of
  places located in this run, not of "anything another place uses"; items in `old` that belong to no known place do
  move, and an app not in the run doesn't block one. writing.md's own section says it right. Also: a name clash in
  the new folder keeps both copies and doesn't hold the key (ruled); items left behind by a clash in a pending pick's
  old folder aren't warned about again until the pick. (docs/spec.md, docs/topics/install.md, docs/topics/writing.md,
  docs/architecture.md)
- 2026-10-21 impl-08 Task 6 re-review → the guard compares paths as plain strings, so `/sdcard/X` never matches your
  folders under `/storage/emulated/0`. (src/reap/settings/step.py, `_inside`)
- 2026-11-09 impl-09 final review → the next change to how reap creates a file: an override reap creates in RetroArch's
  `Android/data` folder is one RetroArch can't save over, being the shell user's (check 13); in shared storage it can (check 16).
  Either `plan` notes it, as it does since 2026-12-26 for a core's options file, or reap opens the file up: in the earlier project `chmod 666` on the file, and `777` on the folders adb
  made, let RetroArch save over it there (Nova, 2026-09-13). (docs/topics/writing.md "The file route", step 4;
  tasks/2026-12-22-old-project-survey.md, 2.1b)
- 2026-12-22 system-files design → the next change to DuckStation's mapping: it imports a BIOS file you pick, and takes no folder
  (check 51), while its instruction names the folder alone. Where in the app that is wasn't written down.
  (src/reap/data/apps/duckstation.yaml; docs/topics/devices.md, "Results")
- 2026-12-23 folder-check → whether `apps.<app>.data_folder` should take `none` too, to leave one device's or one app's data where it is
  when a lower tier sets a folder: the waterfall has no "unset". Until then `none` is refused there. (src/reap/config/validate.py,
  `_check_data_folder`)
- 2026-12-22 old-project-survey → the order of the next app scans. The report proposes Vita3K, Eden, Azahar, ARMSX1 with
  ARMSX3, Xendroid, Cemu, aPS3e, then Pico8 and DuckStation. (tasks/2026-12-22-old-project-survey.md, 2.2)
- 2026-12-22 old-project-survey → whether RetroArch's saves and states go in a folder per ROM folder (`Save Files/snes/`)
  rather than per core (`Save Files/Snes9x/`), RetroArch's default and so reap's today: four `sort_…` keys in `retroarch.cfg`
  that no doc or mapping mentions. The user chose per ROM folder for the earlier project on 2026-09-24.
  (tasks/2026-12-22-old-project-survey.md, 2.1d)
- 2026-12-23 native-sizes run → whether the nightly run should scan the cores too: it's specified for the apps only, nothing
  says when `reap-scan cores scan` is run, and within a year 8 of the 24 cores reworked a line their `Spec` reads. Such a run
  now needs the buildbot too.
  (docs/topics/scanning.md, "Keeping up with releases")

From the on-screen controls, 2026-12-24 (`tasks/2026-12-24-on-screen-controls-and-nintendo-layout.md`):

- 2026-12-24 on-screen-controls: whether Nintendo systems get the Nintendo layout by default for every reap user; for now it's in the RP5's config only.
  They would see A and B trade places, and X and Y, in the Nintendo systems on RetroArch, GameCube and Wii: A east, B south, but on the N64 A south
  and B west. WatermelonDS's by-hand line would ask for its own default map. On a pad with Xbox letters, A would then be the button marked B.
  (src/reap/data/defaults.yaml)
- 2026-12-24 on-screen-controls: whether on-screen controls are hidden by default, in all but Dolphin, whose Wii games would have no controls.
  (src/reap/data/defaults.yaml)
- 2026-12-24 on-screen-controls (then a design): `controls.layout` turns RetroArch's own pad, not the console's buttons, so no value puts the
  N64's A east and B south, and under `xbox` the Genesis's A, B and C are north, east and south. Where each core takes its console's buttons would have
  to be read by the cores' scanner. The other cores weren't checked. (docs/topics/settings.md, "Controls")

From the deadline review, 2026-12-25 (`tasks/2026-12-24-review-of-the-deadline-work.md`):
- 2026-12-25 private-apps-route → the user, with a handheld: the design's device checks 1 to 15. Checks 1 to 4 (WatermelonDS reads and then keeps a
  settings file) and 7 and 8 (ARMSX2's settings file follows a change; its button-map file is listed) come before pieces 2
  to 4 ship; 5 and 6 need an ARMSX2 never opened; 9 to 13 decide scripted taps; 14 is DuckStation's hotkey list.
  (plans/2026-12-25-private-apps-route-design.md, "What has to be seen on a device")
- 2026-12-25 private-apps-route → the user, on one handheld of their choosing: DuckStation's beta (check 16), which they chose over waiting ("Try the
  beta now"). It replaces DuckStation there. Steps (a) to (g) are in the design; the beta goes in through `extra-apks/`.
  (plans/2026-12-25-private-apps-route-design.md, check 16)
- 2026-12-25 core-options design → the user, when a device is at hand anyway: the Jaguar core at `2x`, which an RP5 now gets by default and nobody has
  tried (check 68), and the N64 core at `1280x960` once an 8 Gen 2 model's screen is read (check 69); a ceiling for one core is one line in a profile.
  (docs/topics/devices.md, "Open checks")

From the review before the device sitting, 2027-01-01 (`tasks/2027-01-01-review-before-the-device-sitting.md`):
- 2027-01-01 review before the device sitting → the orchestration session, before the sitting: the user picked three fixes on a card (2027-01-01 18:58): WatermelonDS's two by-hand lines (the review's A1, A2), Obtainium's import loop (B1), and core options held to the plan's keys, before and after the close (B2, B3). The third is built (tasks/2027-01-01-options-held-to-the-plan.md). (tasks/2027-01-01-review-before-the-device-sitting.md, "The smallest fix for each serious finding")
- 2027-01-01 review before the device sitting → the user: whether removing a theme's folder should take the variant and colours chosen in ES-DE off the record, as the design's words say and the code does, or only `Theme`. (src/reap/settings/step.py:741; the review's B8)
- 2027-01-01 review before the device sitting → the user: whether an app with legacy storage may be pointed at an SD card by path. install.md's table says read and write since `b638325`, `src/reap/access.py:24` says read only, and check 14 saw folders made and no save written. (docs/topics/install.md:224; the review's C1)
- 2027-01-01 review before the device sitting → the user: whether `aspect_ratio: automatic` is taken for a theme that declares no aspect ratio. The design and configuration.md say always; settings.md and the code say only where it declares one, so it is a problem on every run there. (src/reap/appdata/themes.py:95-96; the review's B10)
- 2027-01-01 review before the device sitting → the user, with the Nova in hand: what no open check covers. RetroArch reading an options file for one system's folder; whether RetroArch saves a menu's option on Home or a force-stop; ES-DE as the home app after `apply` (a note on a key nobody touched); the copy tool with no card in; Select+R2 in Dolphin, once, and whether fast-forward stays on; ARMSX2's by-hand lines at 3.0.6, which begin "All Settings"; and checks 20 and 42, which name the RP5 and the Nova can answer. (tasks/2027-01-01-review-before-the-device-sitting.md, section F)
- 2027-01-01 review before the device sitting → the user: two of the last review's five unnoticed faults still have no test, no line and no decision: `integer_scale_share` 0.93 to 0.90, and a system swapped in the set. Data values nobody pins, by the no-golden-tests rule; say so or pin them. (src/reap/data/defaults.yaml:28, src/reap/data/system_sets.yaml; the review's E)

## Waits on a named plan

- 2026-12-31 esde theme selected → whoever next works on `apply`: a key of a planned file that `plan` didn't list is written all the same, since `apply` is held to the planned files, not their
  keys. The keys of a file in `kept_on_device` are held to the listed ones, and those under its rule to the values `plan` showed (`settings/on_record.py`, `held_to_plan`); whether every app's should be.
  (tasks/2026-12-31-esde-theme-selected.md, 2027-01-01-esde-kept-on-device.md)
- 2026-12-31 esde theme copied → the first theme copied to a handheld: checks 80 and 81, that ES-DE loads it and `df` prints what reap reads, and that one on a card doesn't
  slow ES-DE; and how long a real theme of some thousand files takes over adb, which nobody has timed. (docs/topics/devices.md, "Open checks")
- 2026-12-26 library copy 2 → the first `plan` with a library and a handheld: how long the report takes with a real device's side in it
  and with the library's machine not having read those folders lately (12 s without either, since `c5cf070` there), and that
  the tool's scripts run in its shell. (tasks/2026-12-26-library-copy-2-plan-lists-copies.md)
- 2026-12-25 library-copy-design → the first real copy through reap: checks 71 to 74, the copy itself, Ctrl-C and going on, a password
  asked while the tool has the terminal, and the system files the apps get in the same run. 71 also shows whether a handheld that goes to sleep stalls an hours-long copy. If it does, reap keeps the
  device awake while plugged in for the copy and puts the setting back. (docs/topics/devices.md, "Open checks")
- 2026-12-26 library copy 4 → the first run of reap on Windows: the lock of a copy (`msvcrt`) and Ctrl-C during one were only read, never run there. There the
  tool doesn't hold the lock with reap, so one that outlives a killed reap isn't noticed. (src/reap/library/record.py, src/reap/library/tool.py)
- 2026-12-26 library copy 3 → whoever next works on the system files: a file cut short by a stopped copy keeps its own name until the next copy. A run that
  gets no report (`--no-library`, or the library can't be reached) can't tell, so where the app's mapping gives no size for the file it is
  copied to the app, and later keeps the whole one out: `plan` then says to delete it. `library.json` holds how much was left, not of which files; a
  warning from that, or the names kept there, would close it. (src/reap/settings/step.py, `_from_library`; src/reap/library/record.py)
- 2026-12-27 library copy 6 → whoever has a handheld with a card out: check 75, that reap finds the card a `card:` folder is on; and, with a USB stick in
  place of the card, that reap says there is no folder of it. (docs/topics/devices.md, "Open checks"; src/reap/config/card.py)
- 2026-12-27 library copy 6 → the user, if they want it: `card:` for `folders.saves`, `folders.states` and `data_folder` too. The design doesn't list the keys, so
  only the two folders the copy tool fills take it; the others take the card's whole path. (tasks/2026-12-27-library-copy-6-card.md, "Decisions")
- 2026-12-27 library copy 5 → the first real copy of artwork to a card: check 76, that ES-DE shows it from a `MediaDirectory` reap set, and that the copy tool takes
  `--esde-dir sd` and `--rom-variant` from reap. (docs/topics/devices.md, "Open checks")
- 2026-12-27 library copy 5 → whoever next works on ES-DE's places: with `apps.esde.raw` naming a `MediaDirectory` and an ES-DE never opened, the artwork is copied
  there before ES-DE has the key, which the next `apply` writes; with `library.artwork` it waits. (src/reap/settings/artwork.py, `plan_artwork`)
- 2026-12-24 shader plan S3 → whoever first gives the N64 or the Saturn a look: whether a Slang look shows for their cores, which
  draw with OpenGL ES themselves. Neither has one by default. (docs/topics/writing.md, "RetroArch's shader presets")
- 2026-12-24 shader plan S3 → the other half of display plan 4's Task 10 (the 8 Gen 2): thirteen systems have a built-in
  look since S3, and it loads only under Vulkan. The 865's profile sets Vulkan since 2026-12-24; on the 8 Gen 2 an empty
  config still writes no shader and `plan` prints the driver note on every run, until check 52 passes there.
  (docs/topics/defaults.md, "Shaders")
- 2026-12-24 shader plan S4 → the next change to how reap reads a preset back, or the first person who saves over a look of
  several presets: a file that lists its passes. Read from the source, Save > Content Directory Preset over it writes a full preset with each
  pass's path relative to the file, which reap follows, and each texture's path by
  `fill_pathname_abbreviated_or_relative`, which may start with `:` or `~`; reap then leaves the file as one it can't
  follow, though it may be unchanged. `game-boy-advance` has two textures. Nobody has saved over one on a device.
  (src/reap/appdata/presets.py, `_in_pack`)
- 2026-12-24 shader plan S4, its review → the next change to the shader scanner: a preset whose shader samples a pass
  by number (`PassOutputN`, `PassFeedbackN`, `gfx/drivers_shader/slang_reflection.cpp:30-93`) reads the wrong pass
  behind another preset, and a look of several is written without a word: 38 of the 1,343 usable presets, none in a
  built-in look. A check needs the facts to hold what each pass file samples, which the reader would add and
  `reap-scan shaders accept` store; then `chain_problems` refuses such a preset anywhere but first. settings.md says
  the limit meanwhile. (src/reap/appdata/presets.py, `chain_problems`; docs/topics/settings.md, "Shaders")
- 2026-12-24 shader S1 → display plan 4, or whoever routes the aspect ratio: RetroArch's stored scan still holds no values
  for `aspect_ratio_index`. It is what is left of the 2026-12-22 display-research line on the stored scan, and of the
  shader design's line for S1, which are otherwise done. (tasks/2026-12-24-shader-s1-retroarch-scanner.md)
- 2026-12-22 copy-library-facts → the next plan that edits writing.md on RetroArch's overrides (its options files say so now): Famicom Disk System is the case a
  system's RetroArch file misses, since its games are in subfolders; multi-disc games are flat. (tasks/2026-12-22-copy-library-facts.md, R6)
- 2026-11-08 impl-09 plan → when copy-library is published (a git remote, Python 3.11 or reap drops it): the folder table
  imported by `reap-scan folders import` could become a dependency on `retro-emulation-library-copy`, as the user asked
  on 2026-10-14; the import keeps the same data either way.
  (plans/2026-11-08-impl-09-design.md, decisions 1 and 3)
- 2026-12-23 display plan 1 → the Nova, the Thor and the Pocket DMG, when at hand: `reap-scan models probe --screen`, then
  `accept`; nothing to press. Their models files hold `"screen": null` until then, so nothing that depends on the screen is
  worked out for them. (plans/2026-12-23-display-1-screen-facts.md)
- 2026-10-20 probe-slots → the Thor, when at hand: `reap-scan models probe --slots l2,r2`. The Nova's and the RP5's triggers send a
  keycode (104/105) as well as the axis, probed 2026-10-20 and 2026-12-24, so `hotkeys.fast_forward: r2` reaches RetroArch's `_btn` key there; the Thor's
  imported facts still hold the axis alone, from the earlier probe's method. (tasks/2026-10-20-probe-slots.md)
- 2026-10-18 phase 3 RetroArch → phase 6 on the devices: three RetroArch facts behind its binds and `none`, from my
  understanding, not the stored scan: a `retroarch.cfg` bind beats the autoconfig profile; the menu's OK and Cancel
  move with the face swap; an unbound bind is written `nul`. (plans/2026-10-18-phase-3-retroarch-design.md)
- 2026-10-18 phase 3 PPSSPP → phase 6 on the devices: `Pause` opens the in-game menu and `Fast-forward` is the
  hold-or-toggle the user wants (the user took both by name); PPSSPP's Retroid default map is overwritten by reap's
  four face binds. (plans/2026-10-18-phase-3-ppsspp-design.md)
- 2026-11-09 impl-09 → impl-10: the import and automation routes. A setting on either gets a note, and no shipped
  mapping uses one; phase 4's gate decides whether automation is built. (plans/2026-10-13-app-configuration.md,
  phase 5; plans/2026-11-08-impl-09-design.md, "Not in this plan")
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
- 2026-10-17 impl-07 → a small change on `main` now that scanner-sweep merged: the scan report's line for a
  mapping's `first_run`/`chords` `checked_on` that no longer matches the scanned version (design decision 10,
  `scan/compare.py`).
- 2026-10-15 ppsspp-scanner, melonds-scanner → phase 3's routes: stored defaults that aren't what a device shows
  (melonDS's and WatermelonDS's `theme` and `enable_jit`, the random MAC; PPSSPP's 58 touch `Show…` keys store none);
  WatermelonDS's receiver writes `frame_limit_speed_multiplier` as `1.0` where the stored value is `1`.
  (tasks/2026-10-15-melonds-scanner-task-3-stored-scan.md, 2026-10-15-ppsspp-scanner-task-3-stored-scan.md,
  2026-10-16-watermelonds-scanner-task-4-stored-scan.md)
- 2026-10-14 impl-05, updated 2026-12-25 core-options reader → anyone, if a core's stored facts are ever in doubt: `--reviewed` re-checks a tag release only;
  a scanner whose release is a branch needs a hook. `reap-scan cores` offers no `--reviewed`, so nothing re-checks
  that a core's stored commit still reads as its stored facts. (tasks/2026-10-14-impl-05-run.md)
- 2026-10-16 melonds-scanner → melonDS's and WatermelonDS's next accept: pin which preferences file each code class
  is wired to (`RAModule.kt`, `MelonModule.kt`, `MigrationModule.kt`, `GitHubProdModule.kt`), and refuse
  `sharedPreferencesName` or `preferenceDataStore` in the fragments read. (tasks/2026-10-16-melonds-scanner-run.md,
  2026-10-16-scanner-coverage.md)
- 2026-10-16 melonds-scanner → the Android readers' next change: 18 deferred gaps, all zero incidence today, among
  them receiver-less getters (`_CALL` needs `.get`, `android.py:83`), the `.edit` lookback past property accessors, a
  one-line skipped body, `Spec.source` unread and `pack_release`'s untested branches; the lists are in the sources.
  (tasks/2026-10-16-melonds-scanner-run.md, 2026-10-16-watermelonds-scanner-run.md)
- 2026-10-14 esde-scanner → the next ES-DE release (the accept of 2026-12-31 added the theme facts alone): 19 deferred scanner minors, among them `_ARITHMETIC` letting `()`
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
- 2026-10-18 watermelonds-rc3 → docs, anyone: the hotkey count is stated in two topic docs (scanning.md's WatermelonDS
  row and writing.md's hotkeys bullet), against "every fact lives in one topic doc". (tasks/2026-10-17-watermelonds-rc3-run.md)
- 2026-10-18 watermelonds-rc3 → anyone, the run's records: the plan copy's Task 1 and Task 2 counts (plan:243, :403)
  disagree with their test listings, which lack the fix rounds' four tests; its Task 4 Files line (:714) names neither
  the release-rule row nor the review-fix edits to defaults.md and writing.md; the final wave's task file
  (`tasks/2026-10-18-watermelonds-rc3-final-wave.md:22`) miscounts `Input.kt`'s -1 inputs (13, not 12; the 12 are
  `ControllerConfiguration.kt`'s configurable list) and its commit stamp (:5, :62) was predicted without a `~`.
  (tasks/2026-10-17-watermelonds-rc3-run.md)
- 2026-10-21 impl-08 → RetroArch's next accept: RetroArch's path keys carry no `default` in its stored scan, so
  `places.py` treats RetroArch's word `default` as "unset" for every app's key mover, not only RetroArch's.
  (src/reap/settings/places.py:25)
- 2026-11-09 impl-09 final review → the next change to how a core's `library_name` is read (the options reader left it alone): it doesn't strip `/* */`
  block comments; a fact's `where` names the assignment line, not the macro file; a right-hand side that isn't a
  sequence counts as a call under a macro. (src/reap/scan/cores.py)
- 2026-12-22 system-files design → its implementation: the case set's rows that rest on libretro's info files and docs alone,
  all "optional" or "none" (6, 9, 14, 17-19, 23, 26, 29-31 and the four cores with no info entry). The docs were wrong for
  two of the cores read in source, so a system of these that won't start on the RP5 is first a question for its core's
  source. (tasks/2026-12-22-system-files-research.md)
- 2026-12-22 system-files plan → whoever updates a core: a `needs` entry in a mapping's `system_files` block can go stale, and
  no scan compares it with the core's source. (plans/2026-12-22-system-files.md, "Known limits")
- 2026-12-22 system-files design → a later plan, if `plan` should list every optional file a core knows: import the core info
  files (`libretro/libretro-core-info`) into the cores' facts, and `System.dat` for sizes. Left out because neither says what
  a system needs. (plans/2026-12-22-system-files-design.md, "Not in this design")
- 2026-12-22 refactor-split → the next `preferences` app's scanner, what stays of the 2026-10-16 line now that
  `android.py` is generic: it reads no screen fragment's own code, and no scanner has a DataStore marker.
  (tasks/2026-12-22-refactor-split.md, 2026-10-16-scanner-coverage.md)
- 2026-12-22 refactor-split → the first new Android scanner: tests for the generic readers with a `Layout` whose Gradle
  settings file is in a subfolder and with a `Spec` that names no helpers; only a throwaway script has run either.
  (src/reap/scan/apps/android.py, `sweep` and `_helper_calls`; tasks/2026-12-22-refactor-split.md)
- 2026-12-22 ppsspp-2-0-2 → the display settings (spec.md, Planned): PPSSPP 2.0's tables state what its settings screen
  offers for about 40 `int` keys (`.Choices`, some starting at -1 or 1) and bounds for more (`.Range`). The scanner
  reads past both: storing choices would turn those keys into `enum`s, and a raw value the app takes but doesn't offer
  would then be refused. Decide when a setting needs them. (tasks/2026-12-22-ppsspp-2-0-2.md)
- 2026-12-22 ppsspp-2-0-2 → PPSSPP's next accept: the minors left of the 16: no test for the portrait reader's
  never-ends error; `_portrait_reset` and `_known_sections` read `Config.cpp` outside `compiled_lines`; the version's
  `v`, the lists' first numbers and the written forms (`%f`, `0x%08x`) aren't pinned by tokens; `appdata`'s
  `written_as` may name `{label}` where a value has none, and a mover's `to` may name a file place.
  (tasks/2026-12-22-ppsspp-2-0-2.md)
- 2026-12-22 ppsspp-2-0-2 → phase 6, on the RP5 with PPSSPP 2.0.2: after the first-run pick both ini files are there with no
  further tap; Select+R1 saves a state without also pressing R; `plan` is empty after `apply` and after PPSSPP has saved
  its files. (tasks/2026-12-22-ppsspp-2-0-2.md)
- 2026-12-22 hakux-plan → the next change to the Android readers: a scan doesn't notice a Gradle flavor in a second file
  (`apply(from = …)`) or source added with `java.srcDir(…)`, and takes a `Bundle`'s `putBoolean`/`getInt` in a code
  file for a preference's (it shows as New). (plans/2026-12-22-hakux-scanner.md, "What the scanner doesn't see")
- 2026-12-22 hakux-run → the next change to the settings step: a by-hand line is recorded by its text alone, so changing
  `device.controller_mode` later says nothing about an app that keeps a button map per pad (hakuX, melonDS): its map
  for the new pad starts at the defaults. Found by the final review, which ran it. (tasks/2026-12-22-hakux-scanner-run.md)
- 2026-12-22 hakux-run → the next change to the settings step: `plan` lists an app's by-hand lines before its pick, but
  hakuX's first run asks for the pick before its settings can be opened (`first_run.asks: pick`).
  (tasks/2026-12-22-hakux-scanner-run.md)
- 2026-12-22 watermelonds-0-8-1 → the RP5 run and phase 6, on a device with WatermelonDS 0.8.1: a DS game launched from
  ES-DE opens with the ROM folder picked, and is refused ("could not verify the file in a configured, accessible ROM
  folder") without the pick; which picks satisfy it (`ROMs/nds`, and by the source `ROMs` too); its save lands beside
  the game. (tasks/2026-12-22-watermelonds-0-8-1.md)
- 2026-12-22 watermelonds-0-8-1 → WatermelonDS's next accept, what stays of the 2026-10-16 wiring line and the
  2026-10-18 rc3 line: no pin of which preferences file each class is given (`MelonModule.kt`, `MigrationModule.kt`,
  `RAModule.kt`), and no refusal of `sharedPreferencesName` in a parsed or listed fragment. Done for WatermelonDS: the
  sweep marks `preferencedatastore`; `BiosPick`'s ValueError and the missing profile getter have tests; the repeated
  sweep test is gone. (tasks/2026-12-22-watermelonds-0-8-1.md)
- 2026-12-22 watermelonds-0-8-1 → the Android readers' next change: a `persistent="false"` element whose key the code
  stores itself (`ra_loss_alerts`, the first real case of the 2026-10-16 parked rule) has its key, type and default in
  the scan but not its screen's label. In a file with `receivers`, an `.edit` on something unrouted is a scanner problem
  now, so the 2026-10-16 line's `.edit` lookback gap is closed. (src/reap/scan/apps/android.py, `screen_keys`)
- 2026-12-22 flycast design → whoever next works on Flycast's binds: reap doesn't look at Flycast's per-game, `_arcade`
  and descriptor pad files, which win over the one it writes.
  (plans/2026-12-22-flycast-pad-file.md, "Known limits")
- 2026-12-22 flycast stage 2 review → whoever next works on what `plan` says of a first run: where an app's first run needs
  you, `plan` lists the keys with no word that they wait; only `apply` says to open the app (for Flycast, to press a button).
  And that line names reap's own name for the file, `pad_map`, not the file's. (src/reap/settings/step.py, `_work`,
  `_write_files`)
- 2026-12-22 flycast pad-file plan → whoever next works on RetroArch's hotkeys: with a hotkey on the modifier's own
  button (`modifier: start`, Exit on Start), RetroArch is given one button for both; nobody has checked whether Start
  alone then quits. (src/reap/settings/wanted.py, `app_wanted`)
- 2026-12-22 flycast plan → once Flycast's and Dolphin's scanners are both in: each reads C++ enums, Flycast's in
  `flycastoptions._enum`, Dolphin's in the reader its plan adds to `scan/apps/cpp.py`; one would do for both, and
  PPSSPP's `_constants` is a third. So with the `#if` conditions (`flycastoptions._condition_in`, PPSSPP's and ES-DE's own),
  and `flycast._function`, which overlaps `cpp.method`. Since shader plan S1, `cpp.if_holds` reads a `#if` by C's rules
  (RetroArch's scanner uses it), and each of those, and Dolphin's, could pass it its own names. (plans/2026-12-22-flycast-scanner.md; the branch's final review)
- 2026-12-22 flycast plan → whoever next changes the comparison behind "isn't the version its mapping describes" (a plain prefix; see the 1.20.45
  line): a development build named by `git describe` (`v2.7-124-g…`) passes as `v2.7`. (src/reap/settings/step.py, `_build_notes`; plans/2026-12-22-flycast-scanner.md)
- 2026-12-23 display plan 3 → the next change to the melonDS family's scanner: melonDS's and WatermelonDS's readers don't give `menu_path`, so their display
  lines keep a typed path. The change that gives a key one takes its line's `where` out too, or the mapping won't load. (plans/2026-12-23-display-3-armsx2-hakux-design.md)
- 2026-12-24 display plan 3 → whoever needs the label or the place of a setting on another of ARMSX2's tabs: the app's settings
  search has a list of its own, 269 entries over ten tabs, each with its label, tab and sections, and whether only a game's
  own settings show it. It's less to read than the tabs, and could check `menu_path` too.
  (`ui/settingshub/SettingsSearchIndex.kt` in ARMSX2's source; tasks/2026-12-23-display-3-armsx2-hakux-run.md)
- 2026-12-24 display plan 3 → the next change to hakuX's or ARMSX2's scanner: five of the six small points the last re-review left (not
  point 5), each with its fix, none about a fact stored today. Two could store a wrong label or place without a stop, both only after a maintainer
  has listed something. (tasks/2026-12-23-display-3-armsx2-hakux-run.md, "What the last re-review left")
- 2026-12-24 display plan 3 → the next change to PPSSPP's, Dolphin's or Flycast's scanner: each reads a 1x size and doesn't check
  that it was read at the app's defaults, as hakuX's and ARMSX2's do (`at_defaults`, `FRAME_AT`). Flycast's shape rests on
  `rend.Rotate90` and `rend.WideScreen` being off. (src/reap/scan/apps/native.py)
- 2026-12-22 display research → two device checks left of the research's six, neither answered by the read of the Nova
  on 2026-12-25 (tasks/2026-12-25-nova-display-reads.md, which has what was read): what a 120 Hz panel does with a game running in RetroArch
  at its defaults (with no app asking, Android keeps the Nova's panel at 60 Hz, and RetroArch's file says 60); the
  Thor's bottom screen's and the DMG's modes. The first needs a game started on a Nova.
  (tasks/2026-12-22-display-shaders-core-options-research.md, section 9)
- 2026-12-22 display research → a 120 Hz follow-up, after the display plan (the user: "the full on by default120hz
  support should be a follow up item"): 120 Hz on by default on a panel that has the mode, with the CRT systems on the
  beam-simulator recipe and the handheld systems on RetroArch's own `video_black_frame_insertion`, no shader; it needs
  `video_refresh_rate` at 120 and the panel pinned. Until then the recipe is offered and off.
  (tasks/2026-12-22-display-shaders-core-options-research.md, "The user's answers", 8)
- 2026-12-24 display plan 4, Task 12's review → the next change to what `plan` lists by hand: ARMSX2 keeps a copy of its settings in
  its data folder and takes them back on a new install, so after a reinstall over a kept folder a value it starts with goes
  unlisted though the app may hold another. By reading. (docs/topics/writing.md, "What reap records")
- 2026-12-24 display plan 4 → the first device without Vulkan 1.1: ARMSX2 starts at `auto` there, not the `vulkan` its stored scan
  has, so `display.backend: vulkan` isn't listed though the app has it otherwise. Both known chipsets have 1.1.
  (src/reap/settings/wanted.py, `_route`)
- 2026-12-24 display plan 4 → the next change to the resolution rule: it goes by the app's own shape even where
  `display.aspect` forces another, so on a narrow screen the scale can be a step high. (plans/2026-12-24-display-4-settings.md)
- 2026-12-24 display plan 4 → the other half of its Task 10, once `devices.md` check 52 passes on the Nova, the Thor or the Pocket DMG:
  Vulkan as RetroArch's backend on the 8 Gen 2 too, one line in its profile. (plans/2026-12-24-display-4-settings.md)
- 2026-12-23 display design revision → DuckStation and NetherSX2: each app's 1x size, from someone using it, with the
  version and the date; until then `display.resolution_scale: auto` gives them nothing.
  (plans/2026-12-22-display-first-pieces-design.md, section 6)
- 2026-12-22 old-project-survey → the Thor: the 2026-10-20 probe-slots line has evidence now. The earlier project's raw captures show its L2 and R2 sending key
  104 or 105, then the axis, as the RP5's did when probed. (tasks/2026-12-22-old-project-survey.md, 2.1a)
- 2026-12-22 old-project-survey → whoever next works on `uri_grants`: it skips `persisted=0x0` only on the address's own line, and
  in a real capture that is two lines below, so a grant that isn't kept would count as a pick. By reading; none was seen.
  (src/reap/device/facts.py:180; tasks/2026-12-22-old-project-survey.md, 2.1e)
- 2026-12-22 old-project-survey → the next change to how the steps launch an app: with the screen asleep or locked, RetroArch's
  process starts and does nothing, with no log (Nova, twice). reap launches apps and doesn't look.
  (tasks/2026-12-22-old-project-survey.md, 2.5)
- 2026-12-22 old-project-survey, decided by the user → the mappings' other lines (display's are done, worked out from the scan):
- 2026-12-22 old-project-survey, decided by the user → the display settings' design, before their mapping lines are written:
  reap tracks what an app can't do, and nobody types it. A scanner writes it for an app reap can scan; for the others it comes
  from someone using the app. Seven mappings have 23 unexplained gaps today. It meets the display research's own gap, an app
  that takes only some of a setting's values. (tasks/2026-12-22-old-project-survey.md, "What you decided")
- 2026-12-22 old-project-survey, decided by the user → the next change to the settings step: under its list, `plan` gives one
  line for each reason a step is yours to do. (tasks/2026-12-22-old-project-survey.md, "What you decided")
- 2026-12-23 native-sizes run → the next change to the cores' sizes: on Mesen-S a game without colour is 160x144 without the Super Game Boy's BIOS
  and 256x239 with it, so of the two stored entries only one holds on a device. (src/reap/scan/corespecs.py,
  `_MESEN_S_GAME_BOY`)
- 2026-12-23 native-sizes run → the next change to the resolution rule: Dolphin's 528 lines are what its setting multiplies, while a game may draw 448,
  so a scale worked out from 528 can come out one step low. (plans/2026-12-23-display-2-native-sizes.md, "How each core's
  numbers are found")
- 2026-12-23 native-sizes run → whoever plays a SuperGrafx game with reap's settings: its width stays stored as 352,
  1.257, for now (the user). Daimakaimura fits it, 1941 fits 256 at 1.219, and no source says what the others use. RetroArch's
  log gives the size a game sets (`SET_GEOMETRY: <w>x<h>, Aspect: …`). (plans/2026-12-23-display-2-native-sizes.md, "A person's
  judgement")
- 2026-12-23 native-sizes run → the same, with a Jaguar game: its width stays stored as 320 for now (the user), though its
  core draws 352, 281, 469 or 704, by the game, and six games at twice their size. 352x240 is the mode the console starts in.
  (plans/2026-12-23-display-2-native-sizes.md, "What the source says that the design doesn't")
- 2026-12-23 native-sizes run → the same, with a Master System game on PicoDrive: it stays stored as 256x192 for now (the
  user). The console starts at 248 wide, and a game that shows its left column is 256. It decides whole multiples on a 1240x1080
  screen. (plans/2026-12-23-display-2-native-sizes.md, "A person's judgement")
- 2026-12-23 native-sizes run → the same, with a Commodore 64 game whose path says `(USA)`, `(Japan)` or `NTSC`: by
  default it runs on an NTSC machine, 384x247 at 1.166, while the PAL one's 384x272 at 1.322 stays stored for now (the user).
  (plans/2026-12-23-display-2-native-sizes.md, "What the source says that the design doesn't")
- 2026-12-23 native-sizes run → the next change to the resolution rule: Dolphin's aspect stays stored as 1.333 for the GameCube and the Wii both for now
  (the user), but a Wii game is about a third wider by default. A stored scan has one shape for an app, so one for the Wii is a
  change of its shape. (plans/2026-12-23-display-2-native-sizes.md, "What the source says that the design doesn't")
- 2026-12-24 shader design → whoever next has an 8 Gen 2 device: the first design's check A there gates Vulkan, and
  so every shader, on the Nova, the Thor and the Pocket DMG: `devices.md` open check 52.
  (plans/2026-12-24-display-shaders-design.md, decision 5)
- 2026-12-24 shader design → a later piece, its own design (the user: "this needs a follow up later to be able to
  adopt settings that were set in retroarch directly. since testing settings on device is the way to find out what the
  reap settings should be"): reading a look, or any setting, back from the device into the config. Until then reap
  leaves a preset changed on the device and `plan` lists what differs. (plans/2026-12-24-display-shaders-design.md,
  "A preset changed on the device")
- 2026-12-24 shader design → the 120 Hz recipe's own design, when a Nova is connected (the user, decision 10): the panel's
  rate held by reap, `video_refresh_rate` and `video_shader_subframes`, a two-preset name, and the beam simulator's
  two values in the profiles of the models they suit; it waits for a Nova and the research's check 4.
  (plans/2026-12-24-display-shaders-design.md, section 7)
- 2026-12-24 shader design → a later display piece: no look for the fifteen 2D systems outside the decided fifteen
  (the Famicom Disk System and the Neo Geo among them); named looks (design F); no way to hand a system's shader back
  to RetroArch's menu. (plans/2026-12-24-display-shaders-design.md, "Not in this piece")
- 2026-12-24 shader plan S2 → whoever builds the nightly run: `reap-scan shaders scan` isn't in its specification
  (scanning.md, "Keeping up with releases", names `reap-scan apps scan` alone), so a RetroArch release that changes the
  pack is seen only when a maintainer runs it. It downloads a 184 MB APK once for each release. (docs/topics/scanning.md)
- 2026-12-25 private-apps-route → the plans for pieces 3a, 3b and 4 of the approved design, not written: the import route with WatermelonDS's file,
  then ARMSX2's; ARMSX2's button-map file. (plans/2026-12-25-private-apps-route-design.md, "The pieces, in build order")
- 2026-12-25 private-apps-route → scripted taps (piece 5): a design round of its own once checks 9 to 13 are answered; the user chose "After its
  checks". (plans/2026-12-25-private-apps-route-design.md, "Piece 5")
- 2026-12-25 private-apps-route → DuckStation's scanner (piece 6), after check 16: its design has to tell the old build from the rewritten one under
  one package, or a `settings.ini` is written for an app that ignores it. (plans/2026-12-25-private-apps-route-design.md, "DuckStation")
- 2026-12-25 private-apps-route → the plan for piece 3a: decision 2 ("Hold it back") means an app that released since its last accept gets by-hand
  lines on a fresh handheld too, so the docs say to run `reap-scan` for apps with an import before a handheld is set up.
  (plans/2026-12-25-private-apps-route-design.md, "The decisions")
- 2026-12-25 private apps, pieces 1 and 2 → the plan for piece 3a: what piece 2 left to it. The step doesn't read back a settings copy whose
  `written` has conditions (WatermelonDS's), since nothing judges them against the app's private keys (`_copy_shows` in
  `src/reap/settings/step.py`); a copy whose folder hangs on such keys has no way to be located (`in`); and nothing tells which copy
  is this install's own. (plans/2026-12-25-private-apps-pieces-1-2.md, "What differs from the approved design")
- 2026-12-25 private apps, pieces 1 and 2 → the plan for piece 3a, which adds records of what reap asked an app for: record what each
  slot of a by-hand layout was asked to send beside the line's text. The text is in positions, so a change of
  `device.controller_mode` and back, or one under a layout never listed, can leave the buttons wrong with no line.
  (docs/topics/writing.md, "Controller binds"; tasks/2026-12-25-private-apps-pieces-1-2.md)
- 2026-12-25 core-options design → a later plan: RetroArch's one file for every core (`global_core_options: true`) as
  a place to write; the first pieces write no options on such a device and say so.
  (plans/2026-12-25-core-options-design.md, "Not in these pieces")
- 2026-12-25 core-options design → a later plan: options for one game (a file per game; fbneo's DIP switches, cheats,
  patches, RomData and PGM2 cards; mame2003_plus's clock scales), all refused until then, by the `made_keys` in the cores' stored facts. All but
  the PGM2 cards' keys have the game's name in them, and RetroArch keeps a line the running game doesn't declare, so such a key may do its work from the core's own
  file, with no file per game. By reading, not tried; the core makes the choices too, so reap couldn't check a value.
  (plans/2026-12-25-core-options-design.md, "Not in these pieces")
- 2026-12-25 core-options design → a later plan: any setting but resolution reaching a core's option, and the N64
  core's second size and other renderers' scales. (plans/2026-12-25-core-options-design.md, section 4)
- 2026-12-25 core-options design → the adopt-from-device follow-up: options are left when changed on the device (the
  user, decision 1), and so are the keys of ES-DE's settings file (`kept_on_device` in its mapping); every other key in a file is still put back; that follow-up is where the two meet.
  (plans/2026-12-25-core-options-design.md, section 3)
- 2026-12-25 private apps, pieces 1 and 2 → the next change to ARMSX2's scanner: two things its settings copy rests on aren't
  held. `backupFile()` is checked by two tokens, so a new condition in it would pass; and what `forEdit` filters out of the
  copy isn't read. (src/reap/scan/apps/armsx2.py, `_settings_copy`; tasks/2026-12-25-private-apps-pieces-1-2.md)

## Anyone, when passing

- 2027-01-01 gc-ps2-rp5 → whoever next runs the cores scan: two cores' sources moved and changed their options, and nobody has accepted them:
  mame2003_plus (`mame2003-plus_nvram_bootstraps` gone, `mame2003-plus_vector_resolution` with new values) and virtualjaguar (eight new
  developer options). A config that names the gone option still loads against the stored facts. `reap-scan cores scan`, read the comparison,
  then `accept`. (tasks/2026-12-22-gc-ps2-rp5.md, the Progress entry of 2027-01-01 17:20 CST)
- 2026-12-31 esde-settings design → its own design, when wanted: a RetroAchievements account under `accounts:`. Only RetroArch holds a password;
  Dolphin, Flycast, PPSSPP, melonDS and WatermelonDS hold a token their own login makes, so it is mostly by hand.
  (tasks/2026-12-31-esde-settings-research.md, section 4)
- 2026-12-31 esde-settings design → anyone, if people ask for it: updating or removing a theme reap copied. reap copies one only where none is
  there, and keeps the version it first downloaded. (plans/2026-12-31-esde-settings-design.md, "Not in these pieces")
- 2026-12-31 esde theme selected, kept by piece 6 → anyone, if a theme's file can't be read: run `read_capabilities` over the `capabilities.xml` of every theme in ES-DE's list. The
  three in ES-DE's source and `art-book-next-es-de` were read; piece 6 was to fetch no more than one or two. A file ES-DE's parser takes and Python's doesn't (a repeated attribute, a
  second root) is a problem line today. (src/reap/appdata/themes.py)
- 2027-01-01 esde theme fetched → anyone, if people want Modern or Slate by name: `git.es-de.org` gives no archive on its web pages, and whether its API does
  (`/api/v1/repos/<owner>/<theme>/archive/<branch>.zip`) wasn't tried, since its `robots.txt` asks automated clients to keep out. If it does, it is one line in `_ARCHIVES`; if not, `git clone` where
  git is installed is the other way. (src/reap/themelist.py; tasks/2027-01-01-esde-theme-fetched.md, "Decisions")
- 2027-01-01 esde theme fetched → whoever meets it: a theme whose repository holds a link is refused, and downloaded again by each run until it is in `themes/` with the link replaced. None of the themes
  looked at has one. (src/reap/themelist.py, `_unpack`)
- 2026-12-31 esde theme copied → whoever meets it: a theme's copy that was stopped isn't looked for in a data folder ES-DE has left since, and can be hundreds of MB.
  (src/reap/settings/theme_copy.py, `left_themes`)
- 2026-12-31 esde theme copied → whoever next works on `--move-files`: where the old data folder can't be listed, its pick is held back, and the theme's line still says to pick it. The
  problem beside it says why. (src/reap/settings/moving.py, `_left`; src/reap/settings/theme_copy.py, `theme_copy`)
- 2026-12-31 esde theme copied → whoever adds a lock for each device (the line on a second `apply`, under "From secrets by name"): a theme's copy takes minutes, so it gains the most; until then the docs say to
  run nothing else meanwhile. (src/reap/settings/theme_copy.py, `copy_theme`)
- 2026-12-31 esde theme selected → anyone, if someone needs it: one handheld can't opt out of a theme the config's top level names, since the tiers have no
  "unset"; its profile can only name another. (docs/topics/configuration.md, "Merging")
- 2026-12-31 esde-settings design → whoever next extends a scanner's secrets rule: one flag means both "never printed" and "must be named in the
  config", so a nickname under `raw` needs a name in `secrets.yaml`. (plans/2026-12-31-esde-settings-design.md, "What secret covers today")
- 2026-12-31 esde-settings design, kept by piece 7 → anyone, if someone mistypes one: a key ES-DE sets with a slider stays an unchecked number; the scan has its unit
  (`scale`) and no field for its range. (plans/2026-12-31-esde-settings-design.md, "Not in these pieces")
- 2026-12-31 esde menus → anyone, if people ask for it: a key that holds several choices joined by commas, ES-DE's `CollectionSystemsAuto`, is unchecked text. The scan has no type
  for one, and the collections' names are in `CollectionSystemsManager.cpp`, which the scanner doesn't read for them. (src/reap/scan/apps/esdemenus.py, `AS_IT_RUNS`)
- 2026-12-31 esde menus → anyone, if someone needs it: a value ES-DE takes and its menu doesn't offer is refused. `ScraperRegion` is the one a person may want: ES-DE looks for
  any text there, and puts `eu` back once its scraper's other settings are opened and left. (docs/topics/scanning.md, "ES-DE's menus")
- 2026-12-31 esde menus → the next ES-DE release that changes how a menu saves: the reader can't see a choice a menu shows and then doesn't save (an `if` round the save); such a one is
  stored like any other. (src/reap/scan/apps/esdemenus.py, `_Body._save`)
- 2026-12-31 esde-settings design → anyone: whether ES-DE's button pictures (`InputControllerType`) should follow `controls.layout` or the
  model's printed buttons, as `InputSwapButtons` follows the layout today. Not looked into. (tasks/2026-12-31-esde-settings-research.md, section 2)
- 2026-12-31 esde-settings design → anyone, with a device: whether ES-DE's setup keeps an `es_settings.xml` that is already there, which would let a
  new handheld start with its theme and account. Not proposed: reap finds the data folder by that file.
  (plans/2026-12-31-esde-settings-design.md, "A new device")
- 2026-12-24 display plan 3: `android.resource_text` keeps a quote, a line break or two spaces that an app's text has, where
  Android drops the first and shows the others as one space. melonDS's and WatermelonDS's labels go through it; none stored has
  any today. hakuX's scanner refuses such a text itself. (src/reap/scan/apps/android.py)
- 2026-12-24 display plan 3: three helpers in `scan/apps/android.py` (`argument`, `_whole_call`, `_body_end`) do by lines what
  `scan/apps/kotlin.py` does by brackets. Putting melonDS's and WatermelonDS's readers on the second would leave one way.
- 2026-12-24 display plan 4, its code review: a system on a core of yours that has no stored facts gets no whole-number scaling and no
  note, though a general `display.integer_scale: true` asks for it. No shipped core lacks facts. (src/reap/settings/scoped.py, `_layered`)
- 2026-12-23 display plan 1 → the first handheld with two built-in screens that keeps stock Android's naming: both are called
  `Built-in Screen` (`LocalDisplayAdapter.java:699-700`, `android13-release`), so `reap-scan models probe --screen` refuses it, and a full probe
  leaves its screens unread. Both of the lines the probe joins also carry `uniqueId`; joining by that needs the models file to allow two
  screens of one name. None of the four target models is affected: AYN named the Thor's second `Screen-2`. (src/reap/scan/display.py)
- 2026-12-22 dolphin-step Task 2 review: `data_folder: ROMs/psp` passes validation and never settles: PPSSPP takes a
  folder named `psp` in any case as the `PSP` folder itself (`strcasecmp`, `Core/Util/PathUtil.cpp:48` at v1.20.4),
  and the check compares it exactly. Likelier now that `plan` asks for `ROMs/psp`
  as its ROM folder. (src/reap/config/validate.py:294)
- 2026-12-22 dolphin-step Task 2 review: with one folder set as PPSSPP's `data_folder` and as its own `folders.roms`,
  "Skip for now" chosen in the app and only the ROM pick made, reap takes that folder as its data folder too, by the
  "grant on your folder" rule, while PPSSPP uses `Android/data`. (src/reap/settings/places.py, `_grant`)
- 2026-12-22 dolphin-step: `--move-files` can still move ROMs out of a former ROM folder that no frontend in the run
  still has and that has no system's name: an app's saves kept in the old `ROMs` itself, or in `ROMs/megadrive`, once
  `folders.roms` or `device.storage` has changed. Past ROM folders kept in `state.json` would close it.
  (src/reap/settings/moving.py, `_rom_roots`, `_roms_in`)
- 2026-12-22 dolphin-step branch review: with no `data_folder` for PPSSPP, a second `plan` before you have opened it
  says `controls.ini is nowhere reap can see`, a problem, where the first said its settings follow on the next run: the
  first run counts as still to come only in the run that installs the app. Every new handheld meets it: `plan` exits 1 and `apply` has two FAIL lines until
  PPSSPP is opened, while `by-hand` rightly says to open it (tasks/2027-01-01-dress-rehearsal.md, finding 2). (src/reap/settings/step.py, `_files`)
- 2026-12-22 refactor-split: lines written before that date name `settings/step.py`, `appdata.py` and `scan/apps/android.py`
  for code that has moved; the map of where is in tasks/2026-12-22-refactor-split.md, "Old-to-new map".
- 2026-12-22 refactor-split: `settings/places.py` imports `absolute` and doesn't use it. (src/reap/settings/places.py)
- 2026-11-09 impl-09 final review: RetroArch's override could take `savefile_directory` per core, if anyone wants
  per-core folders; validation refuses `folders.*` under `cores.<core>.settings` and `systems.<system>.settings`
  today. (src/reap/config/validate.py, `_check_settings`; docs/topics/settings.md "Overrides for one app, core or
  system")
- 2026-11-09 impl-09 final review: `reap-scan folders import --frontend` naming an app with no stored scan passes
  unchecked (`check_against_scan` gives `[]` with no scan). (src/reap/scan/folders.py)
- 2026-11-09 impl-09 final review: a gamelist with `alternativeEmulator` in both places reads the inner one where
  ES-DE reads the top one; three handler coverage gaps: the three-line form inside `gameList`, a CRLF rewrite, quote
  entities. (src/reap/settings/formats.py)
- 2026-11-09 impl-09 final review: an unfillable placeholder in a scoped path raises ValueError through `_files`, a
  traceback, not a ReapError; latent. (src/reap/settings/places.py)
- 2026-11-09 impl-09 final review: `rewrite` finds a scoped place's stored key with `find_key` on the place, where
  `_files` uses `keys_in`; it matters only for a format whose `_add` needs `key_type`. (src/reap/settings/files.py)
- 2026-11-09 impl-09 final review: the plan line's 24-wide file column overflows for 10 of the 24 core files and 9
  of the 33 system files; display only. (src/reap/settings/step.py, `_lines`)
- 2026-11-09 impl-09 final review: the several-commands note says "set <frontend>'s emulator.prefer.<app> to
  choose" even when a `prefer` that matches none of them is set. (src/reap/settings/wanted.py)
- 2026-11-09 impl-09 final review: a test pins CPython's TypeError text, the `emulator: {file: gamelist.xml}` row of
  `test_a_malformed_mapping_block_is_refused_with_its_reason`. (tests/test_appdata.py)
- 2026-11-09 impl-09 final review: an app's package-or-`pack_id` is derived in `step._frontend` as well as in
  `install.wanted._expected`. (src/reap/settings/step.py)
- 2026-11-09 impl-09 final review: `_listed` and `_layers` catch a lost device as notes, so `plan` shows misleading
  notes before the next command fails. (src/reap/settings/step.py)
- 2026-11-09 impl-09 final review: the own-files guard in `_scoped` treats `below=None` as a change, where `_files`
  compares it with the stored default. (src/reap/settings/step.py)

Parked by impl-08's reviewers (2026-10-20/21), none load-bearing:

- A local `OSError` writing an original or the temp file escapes `apply_device` as a non-ReapError and stops the run;
  the cores step has the same exposure. (src/reap/settings/files.py, `rewrite`)
- `uses-permission-sdk-23` isn't read by the APK reader. (src/reap/apk/)
- `plan`'s controller-mode line prints an empty `settings get` as nothing (`: -> 1`); `(empty)` would read better.
  (src/reap/settings/controller.py)
- The closing warning names app keys, since reap has no display names. (src/reap/settings/step.py)
- `Reads` is built in two phases (`ctx` set after construction). (src/reap/settings/files.py)
- Coverage gaps: INI `_add` into section "" or a header with no keys, repeated INI keys, a missing final newline on
  INI and `es_settings.xml`; axml's false-boolean and first-element branches; `grants.in_place`'s `info is None` branch;
  in places, a picker `kept: key`, the list-key note, a holding `when: key`, an SDK below a range; in the step, the
  blocked-app skip, an app with one file present and one to launch for.
- `formats.py:18`'s comment says "the apps read lines so" without a source.
- `move()` for a place with no purpose. (src/reap/settings/places.py)
- The volume-root list is written twice (`places.py`, `device/facts.py`).
- `first_run` treats a place found in two folders (`both`) or nowhere (`unknown`) as never run.
  (src/reap/settings/places.py, `_by`)
- The beside-ROM note on `saves` is carried to `states` (melonDS's states are inside its saves place). The step
  dedupes it, so it shows on its own only when `folders.states` is set without `folders.saves`: a note about saves
  you didn't ask to move. (src/reap/settings/places.py, `_beside_rom`)
- `Located.looked` lists the marker search's candidates, not the grant folders `_grant` also checked for the marker.
  (src/reap/settings/places.py, `_search`)
- 2026-10-21 impl-08 final fix wave: a place in two folders (`both`) with your folder set still gets its picker move
  listed, although its note says reap changes neither. (src/reap/settings/places.py, `move`)
- 2026-10-21 impl-08 fix-write-in-place: a refused `rm -f <file>.reap-tmp` after a `cp` that landed fails the file
  with the rm's error, although its content was written and read back; the next `plan` lists the copy only where the file can hold a
  secret. (src/reap/device/staged.py, `staged`)
- 2026-10-21 impl-08 fix-write-in-place re-review: the comment in `files.py` near `rewrite`'s copy states "a file adb
  creates belongs to the shell user, which the app can't write back" without the `Android/data` scope writing.md 5.4
  now has (shared storage wasn't checked). (src/reap/settings/files.py:116-118)
- 2026-10-21 impl-08 final re-review, left for the merge: three doc sentences overclaim the code. writing.md "Errors"
  says reap sends `true` after a failed command, but a refused picker-folder `mkdir` and a refused read send no probe
  (the next command or the pipeline's package read still catches a lost device); spec.md feature 14 says reap creates
  each folder it moves a place to first, which isn't so for a `preference` move (melonDS's and WatermelonDS's
  `states`); writing.md "Hotkeys" promises one note for a model with no controller facts, which holds for a modifier
  app (RetroArch) but a chords app (PPSSPP) still gets its per-action notes. Also: no test for `apply_mode`'s
  lost-device branch; "N places (a, b and c); reap changes neither" for three or more; a key move makes its folder only
  when the key changes, so a deleted folder isn't recreated; the version comparison is a plain prefix, so `1.20.45`
  counts as the reviewed `1.20.4`. (tasks/2026-10-20-impl-08-settings-step.md, the ledger's final re-review)

Parked by impl-07's reviewers (2026-10-17), none load-bearing:

- `_hint` is copied from `config/validate.py` into `appdata.py`; validate.py could import appdata's (layer 2 → 1).
- Untested in-contract refusals: `load_settings`'s non-map entry, extra key, bad `values` and the OSError path;
  `check_mapping`'s "an enum setting's file route needs values", a binds file that isn't own-keys,
  the route "takes no / takes only" rules, "an import route needs file", mapping memoisation; hex `fullmatch`; the
  below-top-level raw-key hint.
- `Setting.check` adds the quote-it suffix for any int or float an enum refuses, so `controls.layout: 1` is told to
  quote it; `check_raw_value` adds it only for a bool.
- The `settings: {device: …}` pointer message says "goes at the top level" inside a profile too, where `device:`
  goes in the profile.
- `configuration.md:133-134` says the `0x…` sentence twice; `scanning.md:316,324` don't say a list key is named in
  its `{n}` form.
- `tests/test_adding_a_setting.py`'s "fails_for_every_device" checks one device; `config/settings.py`'s
  `_leaf_paths` duplicates `show._leaves`; `appdata.py:424` is a one-line chained conditional; `Setting.check`
  falls through to the path check for an unknown type; repeated enum values are accepted; `text` shadows locals
  named `text` in four functions that don't call it.

Recovered from the earlier runs' task files on 2026-10-17 (`tasks/2026-10-17-backlog-sweep.md`):

- 2026-10-12 impl-01: ten final-review minors: `match.chipset` unchecked; `--workspace` only before the command, and
  a mistyped one passes; `doctor`'s `ok config` without resolving, so a wrong option of a system's
  passes it too; `SDK 0`; `chipsets:` in a profile; shallow list
  copies in merge; `_overrides(entry)`; no adb timeout; `cli.py:20`'s comment. (tasks/2026-10-12-impl-01-run.md)
- 2026-10-12 impl-02: final-review minors still true: per-device fetches the docs call shared (`install.md:38`);
  blocked reasons with no next step; `doctor` ok at 0 API calls left, and "not reachable" for a non-JSON answer; no
  APK cache pruning; `extra-apks/` hard-coded in messages; an unverifiable signer not noted.
  (tasks/2026-10-12-impl-02-run.md)
- 2026-10-12 impl-02: `reap pack --resolve` resolves a pack app an extra replaces; an extra can't stand in for an app
  the pack lacks (`install/wanted.py:75-78`, and `install/step.py:177`, which keeps such an app's key from an extra
  with its package); `settle_packages`' recount and `pack.run`'s repeated lines.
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
- 2026-10-14 esde-scanner: doc minors: `scanning.md:286`
  says an app that launches nothing has `systems: null`, `:47` says every other app; `:47`'s "core file" is a stem;
  `:150`'s "`own` unless" against `gamelist.xml`. (tasks/2026-10-14-esde-scanner-run.md)
- 2026-10-15 armsx-catalog: `install.md:124` names RetroArch and Pico8 as the legacy-storage apps, and ARMSX1–3's
  target SDK isn't checked; `defaults.md:78-87`'s PS3 reason ignores that ES-DE also launches ARMSX3.
  (tasks/2026-10-15-armsx-catalog.md)
- 2026-10-15 pack-single-file: `obtainium.md:108-109`'s "the same sources and the same signers" isn't true for an
  extra APK with a pack app's package; `REAP_LIVE=1` hasn't resolved every catalog app at `v8.0.1` (rate limit).
  (tasks/2026-10-15-pack-single-file.md, 2026-10-15-pack-single-file-impl.md)
- 2026-10-15 ppsspp-scanner: `keeps_foreign` for ES-DE's and RetroArch's files (only
  PPSSPP's stored scan states it). (tasks/2026-10-15-ppsspp-scanner.md, 2026-10-15-melonds-scanner.md)
- 2026-10-16 scanner-sweep: `compare.py:43-44` indents only a problem's first line; `scanning.md:534` says "a source
  set" where the error names `<module>/src/`; `android.py`'s docstring omits the sweep and overstates when an editor
  fragment is read; small test and fixture nits. (tasks/2026-10-16-scanner-sweep-run.md,
  2026-10-16-melonds-scanner-run.md)
- 2026-10-19 impl-06: `reap.appdata` controller minors: `format: true` passes as 1 (unreachable through the byte
  check); a `Switch` with equal values is accepted; YAML-retyped ints and dates in a hand-written `controller:` block
  are refused without the quote-it hint; messages name the absolute path or `models/<name>`; `config show` prints a
  user block's arrangements in typed order. (tasks/2026-10-19-impl-06-model-probe.md)
- 2026-10-19 impl-06: `reap.scan.models` parser minors: a bare `getevent` capture merges devices (the probe always
  passes a path); an Event Hub block with no `Descriptor:` gives ""; `parse_key_layout` half-records a split line
  with a non-numeric value; the split `+` rule assumes rest at the split value; untested edge cases (release before
  press, upper-case `0X`, CRLF, no ABS block) and a KEYBOARD-class gpio fixture with an empty KeyLayoutFile.
  (tasks/2026-10-19-impl-06-model-probe.md)
- 2026-12-23 display plan 1's pre-flight: probe session minors: two models whose names shorten alike, probed on one day, share a
  folder, so the second's session replaces the first's (neither takes the other's facts); stored facts that change after
  that day's session are put back by its `accept`, which the comparison shows; a full probe whose screens can't be read keeps
  that day's screen facts but not the `dumpsys display` text behind them; a key layout file isn't numbered, so a later read
  replaces one that changed that day. (src/reap/scan/models.py)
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
  from its model's. (tasks/2026-10-19-impl-06-model-probe.md)
- 2026-12-22 armsx2 research → ARMSX1's and ARMSX3's scanners: `settings.md` and `scanning.md` say their data folder
  moves by a first-run pick, from the earlier project; ARMSX2's turned out to be the folder picker with a grant. ARMSX1
  and ARMSX3 weren't read. (tasks/2026-12-22-armsx2-research.md)
- 2026-12-22 armsx2 plan → `places.py`: an app's first-run choice of the SD card's own `Android/data` folder can't be seen
  (ARMSX2's setup offers it), so `plan` names the internal folder for its saves and states, and reads a settings copy left there:
  a setting of yours done on the card is then listed on every run until the old `armsx2-settings.json` is deleted. The marker
  could be looked for on each volume. (tasks/2026-12-22-armsx2-research.md; docs/topics/writing.md, "Reading a setting back")
- 2026-12-22 armsx2 run: `GitCache.read` gives None for a file whose name starts with `:`, which `git ls-tree -- <path>`
  takes as pathspec magic; no scanned app has one. (tasks/2026-12-22-armsx2-scanner-run.md)
- 2026-12-22 armsx2 run → `places.py`: a place whose app keeps its grant after moving back to its default folder reads as
  the old folder, with no note (ARMSX2: Custom folder, then Internal). A ROM folder taken out of the app's library
  keeps its grant too, so it still reads as picked. When the marker is in both the granted folder and
  the `at` folder, say so for both, as for a place moved privately. (tasks/2026-12-22-armsx2-scanner-run.md)
- 2026-12-22 armsx2 run: a hotkey set to `none` reads `= none` where the app says "Not set".
  (tasks/2026-12-22-armsx2-scanner-run.md)

From the Dolphin design, 2026-12-22 (R2 of the GC/PS2 goal):

- 2026-12-22 dolphin design → waits on the user: decision 1, a ROM folder pick for each system (`ROMs/gc`) in place of
  `ROMs`, for every app that picks or is set by hand; it changes what melonDS, WatermelonDS and DuckStation say today,
  and gives PPSSPP a pick it lacks.
  (plans/2026-12-22-dolphin-scanner-design.md)
- 2026-12-22 dolphin design: Dolphin matches section and key names without case, reap's `ini` handler exactly; it
  matters only for a file edited by hand. (src/reap/settings/formats.py, `_Ini`)
- 2026-12-22 dolphin design: Wii has no binds; `WiimoteNew.ini`'s mappings aren't scanned, for a plan that takes Wii.
  (plans/2026-12-22-dolphin-scanner-design.md, decision 7)
- 2026-12-22 dolphin design: Dolphin's per-game files take the main files' keys under other section names
  (`[Video_Settings]`), which `takes` can't say; for a plan that writes game files.
  (tasks/2026-12-22-dolphin-research.md, section G)
- 2026-12-22 dolphin plan: the git cache starts two `git` processes for each file read, so Dolphin's sweep of 1,907 files
  takes 46 seconds; one `cat-file --batch` for a sweep would cut most of it. (src/reap/scan/gitcache.py, `read`)
- 2026-12-22 dolphin plan: `strip_comment` takes a C++ character `'"'` for the start of text, so a comment after it on the
  line stays; no file read today has one. (src/reap/scan/apps/cpp.py)
- 2026-12-22 dolphin plan: on Android 10 and lower, Dolphin uses `/sdcard/dolphin-emu` only if that folder is already
  there and its own is empty; `path_access` can't say so, and reap would look in the wrong folder.
  (src/reap/scan/apps/dolphin.py, `_folder_places`)
- 2026-12-22 dolphin run: a key Dolphin stops loading from `Dolphin.ini` (`s_setting_disallowed`) while the app's Kotlin
  still names it would come back into the scan through the Kotlin reader; none does today.
  (src/reap/scan/apps/dolphin.py, `_kotlin_keys`)
- 2026-12-22 dolphin run: a section read whole through `GetSection(Config::System::X, …)` isn't swept; only `SDL.cpp` does
  it, which Android doesn't compile. (src/reap/scan/apps/dolphin.py, `_sweep_infos`)
- 2026-12-22 dolphin run: with a Wii system on, `plan` lists the GameCube pad's binds and a `ROMs/wii` pick and doesn't
  say that Wii Remote games have no controls; a note needs step code, or the plan that takes Wii. (docs/topics/writing.md,
  "Controller binds")
- 2026-12-22 dolphin run: Dolphin draws its on-screen buttons over a game by default even with a pad mapped
  (`[Android] ShowInputOverlay`); no setting of reap's covers it. (src/reap/data/apps/dolphin.scan.json)
- 2026-12-22 system-files plan: a file whose name has a line break in it isn't copied right; that system's copy fails.
  (plans/2026-12-22-system-files.md, "Known limits")
- 2026-12-22 system-files plan: a folder standing where a system file should go is listed again on every run.
  (plans/2026-12-22-system-files.md, "Known limits")
- 2026-12-22 system-files Task 4: with RetroArch's `systemfiles_in_content_dir` on, a core gets the game's folder as its system
  folder (`runloop.c:1935-1962` at v1.22.2), and reap still copies to `system_directory`; nor does it look at
  `savefiles_in_content_dir` and `savestates_in_content_dir`. All three are off by default. (src/reap/settings/system_files.py)
- 2026-12-22 system-files Task 6 (older than its plan): with `--move-files`, the files a key moves go to the new folder even when
  the app's first run was refused, or never made the settings file that key is in. The app then looks in the old folder until a later
  `apply` writes the key, so RetroArch shows no saves. The first run now comes before the moves, so they could wait for the file.
  (src/reap/settings/step.py, `_apply_app`)
- 2026-12-22 system-files Task 6 (older than its plan): with `--move-files`, when an app can't be closed before its files move and
  the device is still there, the outcome says the device was lost (`not attempted: the device was lost`). The key that names the new
  folder isn't written, and no outcome says so. (src/reap/settings/moving.py, `_move_folders`)
- 2026-12-22 system-files Task 8: `--move-files` moves `Old/SNES`, games included, where it leaves `Old/snes` alone: a system's folder is known
  by its exact name, since a data folder named `PS2` or `PSP` would otherwise never move. (src/reap/settings/moving.py, `_roms_in`)
- 2026-12-22 system-files Task 8 (older than its plan): two places, one inside the other, that both move to one folder with `--move-files`: with
  PPSSPP's data in `Emu/PPSSPP`, RetroArch's saves in `Emu/PPSSPP/saves` and both wanted in `All`, the saves end up in `All/saves`, where
  RetroArch doesn't look, and nothing says so. (src/reap/settings/moving.py, `_holds`)
- 2026-12-22 system-files Task 3: for an app set by hand, `plan` names your system-files folder even when Android's picker would refuse it,
  and an empty file in it gets only the "none in" warning. (src/reap/settings/wanted.py, `_by_hand`)
- 2026-12-22 system-files final review: an app in use for long that never makes a folder of its own is opened for 30 seconds on every
  `apply` while you have a file for that folder. Dolphin makes its folders at every start, by the research, so none does today.
  (src/reap/settings/step.py, `_wait_for`; tasks/2026-12-22-system-files-research.md)
- 2026-12-22 system-files final review → whoever next changes the module or its tests: a small dataclass for the `system, feed, source,
  mine` that most of its functions take; the tests for first runs and for moves in files of their own; and one check of each DS app's
  shipped data in place of the cases run for both. (src/reap/settings/system_files.py, tests/test_settings_system_files.py)
- 2026-12-22 system-files final fixes: with RetroArch's `system_directory` on `folders.system_files` itself, what its cores write there
  (`dc/`, `Mupen64plus/`) is counted on every run among your files in no system's folder. (src/reap/settings/system_files.py, `_loose_notes`)

From the docs pass, 2026-12-23 (`tasks/2026-12-23-docs-pass.md`):

- 2026-12-23 docs pass: no warning for a missing system file where the mapping doesn't say what's needed: NetherSX2 on
  `sony_playstation_2`, and every app with no mapping (aPS3e, Eden and Azahar among them). The docs now say so. A `needs` for
  NetherSX2 could be written as DuckStation's is. (src/reap/data/apps/nethersx2.yaml)
- 2026-12-23 docs pass: `settings.md` "Folders" says most apps fix their BIOS and saves folders, then gives 9 of 19 and 7 of 19 from
  the earlier project's data, which nothing on `main` can check. Count it over the stored scans, or drop the numbers.
- 2026-12-23 docs pass: two lines above look done by hakuX's scanner and are for someone to drop: the tests half of
  "refactor-split → the first new Android scanner" (`tests/test_scan_hakux.py` runs a `Layout` with its Gradle settings in a
  subfolder and a `Spec` with no helpers), and "no scanner has a DataStore marker" in the other refactor-split line.

From the folder check, 2026-12-23 (`tasks/2026-12-23-folder-check-run.md`):

- 2026-12-23 folder-check: a pick whose address reap can't read stays listed for good, made or not: one through the picker's Documents shortcut
  (`home:`, by memory), or on a card whose id isn't `XXXX-XXXX`. Before, it was listed once. Watch for it on the RP5. (src/reap/device/facts.py,
  `uri_to_path`)
- 2026-12-23 folder-check: Dolphin's list keeps an entry whose folder is gone, or on a card that's out, until Dolphin's next scan, and reap
  counts it as picked meanwhile. A grant like that is left out. (src/reap/settings/places.py, `_picked`)
- 2026-12-23 folder-check: a system-files pick kept in a key would stay listed for good: `_picks` looks for a made pick among the grants
  alone, where `places._picked` has both. No shipped app has one. (src/reap/settings/system_files.py, `_picks`)
- 2026-12-23 folder-check: with every app's `folders.roms` on `none` and one app's own set to a folder, that app keeps the old guard: with its
  saves in `ROMs`, `--move-files` still takes the games along. As decided; writing.md says so. And a place that is by default another
  place's own folder (melonDS's states, in its saves folder) counts as a default wherever that one is; no shipped app moves one by a key or a
  pick. (src/reap/settings/moving.py, `_refusals`; src/reap/settings/places.py, `is_default`)
- 2026-12-23 folder-check (older than it): after `--move-files`, until you pick the new folder, `plan` says `ppsspp keeps its saves in
  .../Emulators/PPSSPP/PSP/SAVEDATA` while PPSSPP still uses the old one. It stands beside the pick and its note.
- 2026-12-23 folder-check (older than it): PPSSPP reinstalled with `data_folder: /sdcard/...` and its folder still there is told its data folder
  "is in two places": `_candidates` takes `/sdcard/...` and `/storage/emulated/0/...` for two. (src/reap/settings/places.py)
- 2026-12-23 gc-ps2-rp5 (the display design's review) → whoever next edits `plans/2026-12-22-display-first-pieces-design.md`: the
  review's eleven minor findings got no lines here (its run was limited to two files). Three were answered in the revision
  (0.2, 3.6, 3.7: R10, R8, R9); check the other eight against the design as revised: 0.1, P.1, 1.4, 2.6, 3.8, 4.7, 5.2, 6.2.
  (tasks/2026-12-22-display-design-review.md; tasks/2026-12-22-display-design-revision.md)

From the native-sizes run, 2026-12-23 (`tasks/2026-12-23-display-2-native-sizes-run.md`):

- 2026-12-23 native-sizes run: Mesen-S's `needs` names `SGB1.sfc`, but at the core's default options ("Use SGB2", on) it loads
  `SGB2.sfc`, 512 KiB, so with only the first a Super Game Boy game runs as a plain Game Boy's.
  (src/reap/data/apps/retroarch.yaml:41-44; the core's `Libretro/libretro.cpp:120` and `Core/FirmwareHelper.h:116-120` at
  9e4fdeb; tests/test_settings_system_files.py:533, 539, 606)
- 2026-12-23 native-sizes run: `reap-scan cores scan` reports only the first line a core has lost, so a core that reworked five
  takes five runs to put right. (src/reap/scan/apps/native.py, `_held`)
- 2026-12-23 native-sizes run: a pinned line that no game runs but that matches once passes the scan; Handy's did, until a
  person traced it. Changing the line that counts in a copy, and seeing whether the scan notices, finds one.
  (src/reap/scan/corespecs.py)
- 2026-12-23 native-sizes run: for some aspects no line says how an option's value becomes its mode: Snes9x's `"4:3"` and VICE's
  `"auto"` could come to mean another shape and the scan would say no change. (src/reap/scan/corespecs.py)

From the test measurement, 2026-12-22 (`tasks/2026-12-22-what-the-tests-catch.md`):

- 2026-12-22 what-the-tests-catch: two tests pass with the thing they're named for taken out: `test_scan_ppsspp`'s
  `test_newest_is_the_highest_two_or_three_part_tag` when two-part tags aren't read, so PPSSPP's v2.1 would never be seen, and
  `test_devices_command`'s `test_select_with_no_usable_device_explains_why` without `commands/common.py:131`.
- 2026-12-22 what-the-tests-catch: `scan/compare.py:79` and `:85` list the fields to compare by hand, and 13 of the 22 could
  be lost with no test noticing. Taken from the facts themselves, they'd need no test.
- 2026-12-22 what-the-tests-catch: `is_secret` in `scan/apps/melonds.py:130` and `scan/apps/watermelonds.py:201` is called by
  nothing but its tests.
- 2026-12-22 what-the-tests-catch: no test has a damaged APK in `extra-apks/`, so nothing would notice if `plan` left it out
  without a word (`install/step.py:174-176`).

From shader plan S1, 2026-12-24 (`tasks/2026-12-24-shader-s1-retroarch-scanner.md`):
- 2026-12-24 shader S1 → whoever next works on RetroArch's keys: 88 of the 796 `SETTING_` lines in `configuration.c` sit
  under a `#if` the Android build doesn't take by `Android.mk`'s names (WASAPI, the 3DS, the Switch, Steam), and are stored as
  keys all the same; 44 of them lost their default in S1. Following `#if` for the keys too would drop them, but
  `network_cmd_enable` is among the 88 by `HAVE_COMMAND`, which `Android.mk` doesn't pass and a header may define: that
  has to be read first. (src/reap/scan/apps/retroarch.py, `_key_lines`)
- 2026-12-24 shader S1 → RetroArch's next accept: a macro one of RetroArch's own headers defines reads as not defined
  when a `#if` in `config.def.h` asks for it, and a variable the libretro buildbot passes to `ndk-build` on its command
  line isn't seen (one from `build.gradle` or `Application.mk` stops the scan). `GLES` is the one that would matter:
  unset, `HAVE_OPENGLES2` is passed and `menu_shader_pipeline` defaults to `1`. Nothing checks either.
  (plans/2026-12-24-shader-s1-retroarch-scanner.md, "Enforced by code, or convention")
- 2026-12-24 shader S1 → whoever next changes RetroArch's place readers: the preset reader pins what each stored fact
  rests on (the order and the return of each try, the arguments' order, the early return). The older ones, for the
  overrides, the remaps and the core options, only look for tokens in the function, so a release could change their
  order or layering with every check still passing. (src/reap/scan/apps/retroarch.py, `_overrides`, `_remaps`,
  `_core_options`; the branch's review, finding 1)
- 2026-12-24 shader S1: two things `cpp`'s `#if` readers refuse though C takes them, both loudly and in no file read
  today: `#ifdef X // comment` (`compiled_lines` wraps the comment into `defined(…)`), and a macro whose value has a
  suffix, `-DX=1UL`, used bare. (src/reap/scan/apps/cpp.py)
- 2026-12-24 shader S1 → when a setting needs one: fourteen driver keys take their default as `video_driver` does, from
  a `#if` chain and a `config_get_default_…` function (`audio_driver`, `input_driver`, `input_joypad_driver`,
  `menu_driver` and ten more, `configuration.c:2816` on at `v1.22.2`). Only `video_driver`'s is read.
  (src/reap/scan/apps/retroarch.py, `_video_driver`)
- 2026-12-24 shader S1: RetroArch sets a few keys after the `SETTING_` defaults, which the scanner doesn't read:
  per device model (`video_refresh_rate`, `audio_latency`, `input_overlay_enable`, `materialui_menu_color_theme`;
  `platform_unix.c:1750-1777`, `configuration.c:2985-3027`), none of which has a stored default; and
  `accessibility_enable`, stored as `false`, which on Android is whether a screen reader is on (`configuration.c:3053-3056`).

From shader plan S3, 2026-12-24 (`tasks/2026-12-24-shader-plan-s3.md`):
- 2026-12-24 shader plan S3 → whoever next changes `apply`'s first run: an app's per-core and per-system files, and its
  shader presets, aren't written in the run that installs it: `plan` can't show their changes before the app has made
  its own files, so `apply` says to run reap again. A fresh handheld needs two runs for its shaders. By design, from
  "you see every change first"; a first run that planned them from the stored defaults would close it.
  (src/reap/settings/step.py, `_apply_app`; docs/topics/writing.md, "Files that don't exist yet")
- 2026-12-24 shader plan S3, its review → the next change to `settings/shaders.py`: two lines no test reaches, since
  RetroArch is the only app with a pack and has one file of its own: `_locate_pack`'s check that the shader facts are
  this app's, and `Looks.drop`. (tests/test_settings_shaders.py)
- 2026-12-24 shader plan S3 → whoever sees a preset RetroArch saved with a `:` or `~` path: RetroArch may abbreviate a
  `#reference` it writes (`libretro-common/file/file_path.c:1271-1311`). On the RP5 it kept the absolute path reap
  wrote. reap leaves a preset with such a path, as one it can't follow. (src/reap/appdata/presets.py, `_in_pack`)

From the RP5 run, 2026-12-24 (`tasks/2026-12-23-rp5-run.md`):
- 2026-12-24 rp5-run → the next change to `uri_grants`: `dumpsys activity permissions` can stop part way with a Java exception (`Exception occurred while
  dumping`, a `NullPointerException` in `UriPermission.dump`), seen on the RP5 after the picker showed Dolphin's own folder: a temporary grant from
  Dolphin to `com.android.documentsui` with no owner stays after the picker closes. The grants after that point are missing, so `plan` would list
  picks already made. reap should say it can't read the list. (src/reap/device/facts.py)
- 2026-12-24 rp5-run → whoever next copies or compares many files on a device's card: on the RP5 (Android 13, exFAT card, 0 KB free), after tens of thousands
  of lookups a path returned the size and contents of the file of the same name in a neighbouring folder, until the card was remounted. Whether it needs a full
  card isn't known. A check by content can fail, or pass, for that reason alone. (tasks/2026-12-23-rp5-run.md)
- 2026-12-24 rp5-run, from the user using the app → DuckStation's mapping: version 0.1-8969 has no hotkey for exit (the nearest is `Reset System`; a game is
  left by `Exit game` in its menu) or for the frame rate, so `plan`'s `hotkeys.exit = start` and `hotkeys.show_fps = north` ask for what can't be done. The hotkeys are in Controller Settings, and the save-state ones are
  called `Save To Selected Slot` and `Load From Selected Slot`. (src/reap/data/apps/duckstation.yaml)
- 2026-12-24 rp5-run → the apps step: every `plan` downloads DuckStation's APK again (70 MB), since its address gives no way to tell the version; on a slow
  connection that is most of a run. (src/reap/apk, the cache; tasks/2026-12-23-rp5-run.md)
- 2026-12-24 rp5-run → the next accepts: names the RP5's apps wrote that no scan holds, none of them written by reap: ES-DE's `DisplayIndex`; Dolphin's
  `Hotkeys.ini` outside the hotkeys Android acts on (`Hotkeys/General/Stop` and the like) and most of `WiimoteNew.ini`; Flycast's
  `input/maple_<descriptor>`. (tasks/2026-12-23-rp5-run.md)
- 2026-12-24 rp5-run → whoever next plays these on a handheld reap set up, since the RP5 left untested: `devices.md` open checks 18, 20, 27, 28,
  34, 37, 38, 40 and 42. (docs/topics/devices.md; tasks/2026-12-23-rp5-run.md)

From the on-screen controls, 2026-12-24 (`tasks/2026-12-24-on-screen-controls-and-nintendo-layout.md`):
- 2026-12-24 on-screen-controls → the next change to those scanners: ARMSX2's and hakuX's touch controls are in files their scanners leave unread, so
  `plan` says "no key for it" of apps that have them. (src/reap/scan/apps/armsx2.py:177, src/reap/scan/apps/hakux.py:58)
- 2026-12-24 gc-ps2-rp5 (the on-screen controls merge) → whoever next edits melonDS's or WatermelonDS's mapping: their
  `controls.on_screen` lines are by hand with the two choices' labels typed in (`Always visible`, `Always invisible`) and
  no key. The other by-hand lines there name the file and the key, so the scan vouches for them; this one should name
  `soft_input_behaviour` if the stored scans carry its values. (src/reap/data/apps/melonds.yaml, watermelonds.yaml)

From shader plan S4, 2026-12-24 (`tasks/2026-12-24-shader-plan-s4.md`):

- 2026-12-24 shader plan S4 → whoever meets a look with very many textures: RetroArch reads a preset's `textures` line
  into 1,024 characters (`gfx/video_shader_parse.c:784`), and `chain_problems` counts textures, not that line's
  length. The longest in one pack preset is 378. (src/reap/appdata/presets.py, `chain_problems`)

From the deadline review, 2026-12-25 (`tasks/2026-12-24-review-of-the-deadline-work.md`):
- 2026-12-25 deadline review → the next change to `reap-scan shaders`: a release that rewrites a look's shader file or texture shows only the build
  line, and a built-in number outside a parameter's new range is Changed, not Broken. (src/reap/scan/shaderpack.py:451-474; the review's B9)
- 2026-12-25 deadline review → whoever next edits those mappings: Dolphin's, PPSSPP's, ES-DE's and WatermelonDS's `controls.on_screen` lines can be
  swapped, shown for hidden, with no test failing. (src/reap/data/apps/dolphin.yaml:35, ppsspp.yaml:17, esde.yaml:7; the review's E)
- 2026-12-25 deadline review → the user's open question on the fourteen tests of unreached code: one more guard is in the same state,
  `or change.folder is not None` in `rescope`, which nothing reaches; it has a test again since 2026-12-25.
  (src/reap/settings/wanted.py:410; the review's second ring)
- 2026-12-25 deadline review → the next time a model's screen is accepted: the 8 Gen 2's resolution target and ceilings (4x for Dolphin, PPSSPP and
  Flycast on a 1080-line screen, and for the N64 core) reach nobody today and start applying to every user of that model with the accept. (src/reap/data/profiles.yaml:18;
  the review's B4)

From the Obtainium link's length, 2026-12-25 (`tasks/2026-12-25-obtainium-link-length.md`):
- 2026-12-25 obtainium-link-length → whoever next has a handheld with Obtainium, before the pack grows by about 21 entries: whether two links give two dialogs, cold and
  warm. Until then nobody gets two. (docs/topics/devices.md, check 63)
- 2026-12-25 obtainium-link-length → the next change to the Obtainium import: with `apps.obtainium.install: false` or a hold, a device can have
  an Obtainium older than 1.6.0, which can't read the link, or than 1.7.0, which can lose the second one. reap reads its version from `dumpsys` already
  and could say so in `plan`. (src/reap/obtainium/step.py)

From reading Obtainium's list back, 2026-12-25 (`tasks/2026-12-25-obtainium-import-read-back.md`):
- 2026-12-25 obtainium-import-read-back → the next `reap apply` that imports the pack: that Obtainium takes the link's present form, and that reap sees
  it, are from source alone. The run says so itself. (docs/topics/devices.md, check 62)
- 2026-12-25 obtainium-import-read-back → the next change to the Obtainium import: when a release changes an entry with a placeholder id (six of
  `v9.0.0`'s, RetroArch among them) that you have installed in Obtainium, the import adds it a second time, as every release did before.
  reap could send it under the id it has there. (src/reap/obtainium/step.py, `_due`)

From the scanner fixes, 2026-12-25 (`tasks/2026-12-25-scanner-review-fixes.md`):
- 2026-12-25 scanner fixes → the next change to ARMSX2's scanner: a switch that saves only when a test holds (`if (it) apply(…)`) keeps its label with
  no stop, as a choice did. Only its label and type are recorded, and both would still be true. (src/reap/scan/apps/armsx2settings.py, `_row`)
- 2026-12-25 scanner fixes → whoever next writes the test commands down: with no Python pinned, `uv run` in a new worktree makes its `.venv` on the
  newest Python installed (3.14 here), so `uv run pytest` isn't the 3.13 run; `uv run --isolated --python 3.13 pytest -q` is. (CLAUDE.md, "Tests")

From the review's settings fixes, 2026-12-25 (`tasks/2026-12-25-review-fixes-settings.md`):
- 2026-12-25 review fixes, settings → the next change to the built-in looks: a system you switched shaders off for in RetroArch
  (`video_shader_enable = "false"` in its own override) has them switched on again by its built-in look. The user's "Keep theirs" was asked about a
  saved shader, not about this. (src/reap/settings/shaders.py, `_yours_below`)
- 2026-12-25 review fixes, settings → whoever next has an 865 with RetroArch on `gl`: a preset saved there in RetroArch's older form (`.glslp`)
  should stop loading once reap sets Vulkan, and reap says nothing. The stored scan knows only `.slangp` places; not checked in RetroArch's source or
  on a device. (src/reap/data/profiles.yaml, the 865's backend; src/reap/data/apps/retroarch.scan.json, `global_preset`)
- 2026-12-25 review fixes, settings → whoever next changes the shader chain's checks: an off-by-one at the 64-pass limit fails no test.
  (src/reap/appdata/presets.py:342; the review's E)

From the by-hand list and raw keys, 2026-12-25 (`tasks/2026-12-25-by-hand-list-and-raw-keys.md`):
- 2026-12-25 raw-keys → the next change to raw keys: a run that writes a raw key moving a folder reap has no setting for
  (`rgui_config_directory`, `system_directory`), or `auto_overrides_enable`, goes by the old value for the rest of that run, so what belongs in the
  new place follows on the next one. settings.md says so; `plan` doesn't. (src/reap/settings/places.py, `read_key`)
- 2026-12-25 raw-keys → the next change to the looks: the note for a look that can't load advises `apps.retroarch.settings.display.backend`, which
  does nothing where a raw `video_driver` set the value. (src/reap/settings/shaders.py)
- 2026-12-25 raw-keys → the next change to raw keys: `plan` doesn't notice that a raw value for a private key contradicts a line that names no key:
  melonDS's `use_rom_dir: true` against its saves pick's "first set use_rom_dir = false", and `soft_input_behaviour` against
  `controls.on_screen`. (src/reap/settings/wanted.py, `_with_raw`)
- 2026-12-25 raw-keys → whoever meets it: a raw key in a file the app never makes (Dolphin's `WiimoteNew.ini`, say, if a first launch leaves it out)
  opens the app and waits 30 s on every apply. Simulated only. (src/reap/settings/step.py, `_to_make`)
- 2026-12-25 raw-keys → a device: how each app reads what a raw key writes has been seen for none of them, nor that it stays after the app saves.
- 2026-12-25 raw-keys' review → the tests, if gaps are closed: no test notices the note on a core's own file being skipped where that file's name differs
  in case, nor how a list of text is joined for a person. (tests/test_settings_raw.py)

From the design for the apps reap can't write, 2026-12-25 (`tasks/2026-12-25-private-apps-route.md`):
- 2026-12-25 private-apps-route → anyone: ARMSX2's on-screen controls are a private number, `touch.visibilityMode`, that its scan doesn't hold, so
  `controls.on_screen` has no line for ARMSX2. (the research, "ARMSX2 3.0.5", Where reap's settings live)
- 2026-12-25 private-apps-route → anyone: ARMSX2's setup can be skipped by a start with a game once a BIOS is in its folder (`adoptPreparedSetup`), by
  its source; nobody has tried it. A way to fewer setup taps, not a settings route. (the research, "A first start
  prepared over adb")
- 2026-12-25 private-apps-route → anyone: hakuX lists a GPU driver zip adb puts in `Android/data/com.rfandango.haku_x/files/gpu_drivers/`, one tap to
  use, no picker. (the research, "hakuX v1.3.0", Ways in)
- 2026-12-25 private-apps-route → anyone, with DuckStation on a device: its core scans `<data folder>/games` with no folder picked, by the public
  source (`src/core/game_list.cpp:1009-1011` at `611bb8fb`); not seen on a device. (tasks/2026-12-25-private-apps-route-research.md,
  "DuckStation 0.1-8969")

From the app releases sweep, 2026-12-25 (`tasks/2026-12-25-app-releases-sweep.md`):
- 2026-12-25 dolphin-hotkeys → whoever next sets up Dolphin on a handheld with `reap apply`: open check 66, Select+X opens its menu in a game and Select
  alone doesn't. (docs/topics/devices.md; tasks/2026-12-25-dolphin-hotkeys.md)
- 2026-12-25 app-releases-sweep → the next change to ARMSX2's scanner: a text in frame generation's own file, `I18nLsfg.kt`, could replace one in the
  maps it reads, and the scan wouldn't notice. None does at 3.0.6. (src/reap/scan/apps/armsx2settings.py, `_ENGLISH`)

From core options piece 1, the reader, 2026-12-25 (`tasks/2026-12-25-core-options-reader.md`):
- 2026-12-25 core-options reader, updated by core-options built check → whoever doubts a build judgement: libretro's shared CI templates, which the arm64 jobs
  extend, are in another repository and nobody has read them. The built cores now test 30 of the 55 names the
  `Spec`s settle, those whose settling changes a key. The other 25 rest on their build lines, and `HAVE_OPENGLES` of the N64 core's on two labels too. (src/reap/scan/corespecs.py; tasks/2026-12-25-core-options-built-check.md, "The judgements";
  tasks/2026-12-25-core-options-three-readers.md, "Findings")
- 2026-12-25 core-options reader → whoever meets it: a makefile variable set again in another file the build includes (`HAVE_NETWORK := 0`
  in gambatte's `Makefile.common`) reads with no stop; only the named file is checked for a later line.
  (src/reap/scan/corespecs.py, `_last`)
- 2026-12-25 core-options reader → whoever meets it: shapes C takes that stop the options scan, each naming its line: an `#elif` after a branch
  that was taken asks for its names too, an `#if` on a name defined to another name or to `(0)`, a header guarded by
  `#if !defined(H)`, a `#define` or `#include` inside the list. No core has one today. (src/reap/scan/coreoptions.py)
- 2026-12-25 core-options reader → whoever works in a worktree: its `.venv` may be on another Python than 3.13 (this one's was 3.14), so run the suite by
  `uv run --isolated --python 3.13`, not by `.venv/bin/python`.

From core options piece 2, the check against the built core, 2026-12-25 (`tasks/2026-12-25-core-options-built-check.md`):
- 2026-12-25 core-options built check → whoever wants the check to prove more: an option's label is in the built core only where the build declares
  the option, so looking for the label too would catch an option judged declared that isn't, though the core asks for its name. It would also make
  `by_name` needless. All 775 stored labels are in the cores of 2026-12-25 and 26, and the two N64 options' aren't. Not built: the
  approved design checks keys. (src/reap/scan/builtcore.py, `check`)
- 2026-12-25 core-options built check → whoever meets it: `fetch_core` writes `<build>.zip.part`, so two runs fetching the same new core at once can fail each other,
  each saying so and leaving nothing wrong; the next run clears it. (src/reap/buildbot/fetch.py)
- 2026-12-25 core-options built check → whoever meets it: Stella's and Virtual Jaguar's built cores name a commit that isn't their branch's head (`b5eb57b`, `972d654-dirty`), and
  nobody has looked up why. All their stored options are in them. (docs/topics/scanning.md, "The check against the built core")
- 2026-12-25 core-options built check → whoever meets it: shapes no core has today that the second reading of a list takes wrong. A row whose key goes on in a
  branch for another platform by a name nothing here defines, and an unbalanced brace in a branch the build leaves out, each stop the scan
  with "not found again among the list's rows"; and after such a brace a note can name a row that was read. (src/reap/scan/coreoptions.py, `_keys`)
- 2026-12-25 core-options built check → whoever next changes the `Spec`s of the cores: nothing holds `names_commit` to the source. A core that stopped naming its commit would be told it
  names another; only a finding's wording goes by it. (src/reap/scan/corespecs.py)

From core options piece 3, options in the config, 2026-12-25 (`tasks/2026-12-25-core-options-config.md`):
- 2026-12-25 core-options config → whoever meets it: an unquoted date given to an option is refused without the hint to quote it. No core has a choice that is one.
  (src/reap/config/validate.py, `_check_options`)
- 2026-12-25 core-options config → anyone, if people ask for it: `reap config options sega_game_gear` lists the cores and doesn't say which one the system runs on; the command reads no
  config, so it can't know yours. (src/reap/commands/config.py)

From core options piece 7, the readers for fbneo, mame2003_plus and neocd, 2026-12-26 (`tasks/2026-12-25-core-options-three-readers.md`):
- 2026-12-26 core-options three readers → whoever wants the check to prove more: a text of the built core that starts as the core's keys do, and is no stored option, no
  left-out one and none of `made_keys`, is a key no reader knows of. The three cores' built files hold none today, so looking would add no noise there; the other 21 weren't
  tried. Not built: it changes the check piece 2 built and the design approved. (src/reap/scan/builtcore.py, `check`)
- 2026-12-26 core-options three readers → whoever meets it: likely, harmless edits upstream that stop the scan of one of these cores with a clear message: an option put in the list by an
  `if` with no braces, and any change in how a family's keys are built. While it stops, the core keeps its stored options. (src/reap/scan/assembled.py; src/reap/scan/corespecs.py)
- 2026-12-26 core-options three readers → whoever meets it: what the reader can't see: an option no game gets any more while its statement stays, and a macro that changes an
  option from a header the `Options` doesn't name. (docs/topics/scanning.md, "A core that puts its list together")

From core options piece 4, writing options, 2026-12-26 (`tasks/2026-12-26-core-options-writing.md`):
- 2026-12-26 core-options writing → whoever has a handheld out anyway: check 67, that RetroArch reads an options file reap wrote. (docs/topics/devices.md, "Open checks")
- 2026-12-26 core-options writing → whoever meets it: an option taken out of the config leaves the record only in an `apply` with something else to do for RetroArch. Put back with
  no such `apply` between, after the device's was changed, it's left with "was changed on the device"; another value and then the first one writes it. The same for a key of
  ES-DE's settings file since 2027-01-01.
  (src/reap/settings/step.py, `_apply_app`; src/reap/state.py, `keep_options`)
- 2026-12-26 core-options writing → whoever meets it: a system's options file reap made and you removed is still on record as made by reap, so one you then save from
  RetroArch's menu counts as reap's, and a core's option of yours is written over what it holds, shown by `plan` first. (src/reap/state.py, `OptionsRecord.made`)
- 2026-12-26 core-options writing → whoever meets it: a core's option and one of its systems' both on record, the core's changed in the config, adb lost just after the core's copy
  landed, and then the core's option taken out of the config: the system's value is left, with a note that says the core's file was changed on the device, though reap wrote it.
  Found by a review, with a sequence made for it; no small fix. (src/reap/settings/options.py, `_own`)
- 2026-12-26 core-options writing → the next change to how `plan` lines are laid out: `(new)` after an options file's name, and a long core's name, run over the file's column.
  (src/reap/settings/step.py, `_lines`)

From core options piece 5, frame sizes that know their options, 2026-12-26 (`tasks/2026-12-26-core-options-frame-sizes.md`):
- 2026-12-26 core-options frame sizes → whoever meets it: `apply` writes a core's settings before its options, so an options file it then can't write, or an option held back since it changed after the plan or as RetroArch closed, leaves whole
  steps wrong for that system until the next `apply`, whose `plan` lists it. (src/reap/settings/step.py, `_work`)
- 2026-12-26 core-options frame sizes → whoever meets it: but for a scale of a core's mapping, any other value of a listed option means no size, those that change none included, such as Genesis
  Plus GX's region at `ntsc-u`. (src/reap/scan/corespecs.py, each `at`)
- 2026-12-26 core-options frame sizes → whoever next looks at how long `plan` takes: with an options file there for every core, the sizes add about 55 calls to a run, most of them asking whether a file is
  there, which a list of the core's folder, taken anyway, would answer. (src/reap/settings/options.py, `_there`; src/reap/settings/scoped.py, `_listed`)

From core options piece 6, a mapping per core, 2026-12-26 (`tasks/2026-12-26-core-options-mapping.md`):
- 2026-12-26 core-options mapping → whoever next changes the options record: a write the device refused counts as landed once the file holds anything but the value before, so a value you typed can be left
  with a note though reap never wrote it; naming another value and then the first one writes it. The other way round, after a write that landed and was never confirmed, a menu change back to the value before
  it is taken for a write that never landed, and reap writes its value over it, a worked-out size included. By piece 4's rule; found by a review. A key of ES-DE's settings file goes by the same record. (src/reap/state.py, `OptionsRecord.known`)
- 2026-12-26 core-options mapping → whoever meets it: with `auto_overrides_enable` false, a value set for a core with no mapping, or for one of its systems, gets no `no key for it` note. The same for any setting the
  core can't take, from before this piece. (src/reap/settings/scoped.py, `_layered`)
- 2026-12-26 core-options mapping → anyone, if people ask for it: `reap config show` doesn't say what `auto` comes to for a core; `plan` does, on the line that writes it. (src/reap/settings/rules.py, `answers`)
- 2026-12-26 core-options mapping → whoever maps a core that runs several systems: `auto` gives it something only where all its stored systems share one frame. (src/reap/settings/rules.py, `core_fit`)

From secrets by name, piece 1 of ES-DE's settings, 2026-12-31 (`tasks/2026-12-31-secrets-by-name.md`):
- 2026-12-31 secrets by name → whoever meets it: a copy a stopped run left on a device isn't looked for beside the files of an app that is no longer wanted or was uninstalled, nor beside a core's file that reap no longer reads
  (its system was turned off since). It can hold a secret. (src/reap/settings/kept.py, `left_on_device`)
- 2026-12-31 secrets by name → whoever changes an app's package name: originals kept under the former name aren't looked through for secrets. (src/reap/settings/step.py, `_left`)
- 2026-12-31 secrets by name → anyone, when passing: a secret in a commented-out line (`# cheevos_password = "…"`) stays in a kept original, as no key's value. Dolphin reads its INI names in any case, so a
  key somebody wrote by hand in another case stays too. (src/reap/settings/formats.py, `_Handler.empty`)
- 2026-12-31 secrets by name → anyone, when passing: on a disk that ignores case, `Secrets.yaml` tracked by git is read as `secrets.yaml`, and git says only that the lower-case name is ignored.
  (src/reap/secrets.py, `_could_be_committed`)
- 2026-12-31 secrets by name → the next time a handheld with an account is connected: whether RetroArch empties `cheevos_password` once it has logged in and holds a token. If it does, `plan` lists the password
  on every run. Seen on no device. (docs/topics/writing.md, "Secrets")
- 2026-12-31 secrets by name → piece 3 of `plans/2026-12-31-obtainium-settings-design.md`, the first to look Obtainium's token up in a run: `reap.secrets` has the look-up and the record of a secret handed over (`handed_over`,
  `is_handed_over`), and the settings step takes a `Secrets`; the Obtainium step is to share that one, made in `pipeline.default_steps`, so a command is asked once in a run. (src/reap/settings/step.py, `_look_up`)
- 2026-12-31 secrets by name's review → whoever next touches the INI handler: PPSSPP takes an unescaped `#` in a value as a comment and writes `\#` itself, so a user name or any other text with a `#` is
  cut short in the app, and `plan` lists it again. From before this piece; read in PPSSPP's source, seen on no device. (src/reap/settings/formats.py, `_Ini`)
- 2026-12-31 secrets by name's review → whoever next reads an app's source: whether another app keeps a copy of a secret under a second key, as RetroArch does the stream key in `video_stream_url`. Nobody has
  looked in the other seven, nor at RetroArch's `webdav_url`, which can hold an account in the address. (src/reap/scan/apps/, each secrets rule)
- 2026-12-31 secrets by name's review → if two people or scripts ever share a handheld: a second `apply` on one device at once deletes the first one's copies as leftovers, and the first fails. A lock for each
  device would stop it; the docs say not to. (src/reap/settings/kept.py)
- 2026-12-31 secrets by name's review → anyone, if it happens to somebody: `secret:<the password itself>`, a likely misreading, is taken for a name, and the design has names printed. (src/reap/config/secrets.py)
  One of GitHub's tokens there is refused since 2026-12-31, by how it starts; a token of another shape, GitHub's old 40 hexadecimal digits included, prints as a password does.

From ES-DE's account, piece 2 of its settings, 2026-12-31 (`tasks/2026-12-31-esde-account.md`):
- 2026-12-31 esde account → whoever adds an account whose keys RetroArch's per-core files can hold too: a raw key gets a note where a core's or a system's file has another value for it, and an account's
  key doesn't, since the step keeps only the raw ones for it. (src/reap/settings/step.py, `work.raw`)
- 2026-12-31 esde account → anyone, if it happens to somebody: a password on the line after a bare `password:`, at no indent and with a value of its own after it, is a top-level name, and the message
  quotes one that has a value and no `:` or `=`. From before this piece. (src/reap/config/validate.py, `_Problems.unknown`)
- 2026-12-31 esde account's review → whoever next touches moving files: where the device refuses to remove `<file>.reap-tmp` and `--move-files` then moves the folder, the copy goes along, and `plan` doesn't
  list it until the new folder is picked in the app. It can hold a secret. From before this piece. (src/reap/settings/kept.py, `left_on_device`)
- 2026-12-31 esde account's review → whoever next touches ES-DE's settings format: a tab in a value is written as it is into an XML attribute, where a parser may read a space, and a numeric entity (`&#9;`) is
  read as its text. ES-DE's own reader wasn't looked at. From before this piece. (src/reap/settings/formats.py)
- 2026-12-31 esde account's review → whoever adds a second app to an account: the parts of an account are pooled over the mappings, so a part only one app needs is asked of every config that names it.
  (src/reap/appdata/apps.py, `accounts`)

From what you change in ES-DE stays, piece 4 of its settings, 2027-01-01 (`tasks/2027-01-01-esde-kept-on-device.md`):
- 2027-01-01 esde kept on device → whoever has a handheld with ES-DE out: check 82, that ES-DE saves a change where reap reads it, and changes no key reap wrote by itself. Each key it does change
  shows as a note you can't explain. (docs/topics/devices.md, "Open checks")
- 2027-01-01 esde kept on device → the follow-up that turns `kept_on_device` on for another app's file (the line on adopting from a device, under "Waits on a named plan"): a bind and the pad's name
  count as typed by you (`KeyChange.yours` is only worked out for a setting), and a file your config names no key of any more keeps its record. Neither can happen in ES-DE's file.
  (src/reap/settings/wanted.py; src/reap/settings/step.py, `_files`)
- 2027-01-01 esde kept on device → the user, if they meet it: name another theme in the config, and a variant you had changed in ES-DE for the old one is still left, with a note, though the new theme may
  not have it. The design's table says so; the other way is to take the choices off the record when the name changes. (src/reap/settings/step.py, `_file_keys`)
- 2027-01-01 esde kept on device → whoever meets it: settings ES-DE made afresh with no run of reap in between, in the same place or in another once the old folder is gone, look like ones you put back,
  so none is written and each gets a note. Removing the file, and running `apply` before ES-DE is opened and again after, writes them all. (src/reap/settings/on_record.py, `FileKeys`)
- 2027-01-01 esde kept on device's review → whoever meets it: a theme's name mistyped for one `apply` takes the theme's keys off the record, as a theme that is gone does, so a variant you had chosen in ES-DE
  is written over once the name is right again; `plan` lists it. Going by the theme on record, not the one named, would close it. (src/reap/settings/step.py, `_file_keys`)
- 2027-01-01 esde kept on device → whoever next extends a scanner's secrets rule: a key newly marked secret keeps what `state.json` has of it from before. It had to be typed in `config.yaml` then too.
  (src/reap/state.py, `keep_kept`)

From whether Obtainium can be configured, 2026-12-31 (`tasks/2026-12-31-obtainium-settings-research.md`):
- 2026-12-31 obtainium-settings → the next change to the Obtainium import: clearing Obtainium's data goes unseen, though the docs say it is noticed. Obtainium adds itself to its list at its
  first start, so the list isn't empty as `EMPTIED` wants, and the entries on record still count as arrived. Read in the code, not run. (src/reap/obtainium/step.py, `_reason` and `arrived`;
  docs/topics/obtainium.md, "When it is sent")
- 2026-12-31 obtainium-settings → if the scan's schema ever gets a place for them: the facts about Obtainium's app list are typed in `applist.py`. Its scanner now checks each where Obtainium writes
  it, and stops when one is gone; but the stored scan has no field for an entry's names, a placeholder's form or what Obtainium turns off itself, and no other app would use one. (src/reap/obtainium/applist.py;
  `APP_LIST` and `ENTRY` in src/reap/scan/apps/obtainium.py)
- 2026-12-31 obtainium-scanner → piece 3 of `plans/2026-12-31-obtainium-settings-design.md`: an import also writes `categories` and `categoriesExcludedFromChecks` again, with a random colour for each
  category an app has and the list lacks. So the pack's `categories` have to go in the same file as its entries. (docs/topics/obtainium.md, "Its settings and its import")
- 2026-12-31 obtainium-scanner → the next change to reading Obtainium's list: since 1.7.6, where it turns `versionDetection` off itself it also turns `useVersionCodeAsOSVersion` off, and `_differences` lets
  only the first pass. One entry of pack `v9.0.0` has the second on, so it could be named as not being as the pack has it. Read in the source, seen on no device. (src/reap/obtainium/applist.py)
- 2026-12-31 obtainium-settings → before piece 3 of `plans/2026-12-31-obtainium-settings-design.md` is built, whoever has a handheld out: its check A, that Android's picker shows a file adb
  put in `Download` and Obtainium takes its settings, with the taps counted. No token in it. (the design, "What has to be seen on a device")

From the token in the config, piece 2 of Obtainium's settings, 2026-12-31 (`tasks/2026-12-31-obtainium-token-in-config.md`):
- 2026-12-31 obtainium token → the user, if they keep the token in a password manager: `reap doctor` doesn't ask GitHub about a token that a `command:` gives, since the secrets scheme has it run no command, where the design
  says "each different token". Running that one command would close it, at the cost of an unlock question from `doctor`. (src/reap/commands/doctor.py, `_token_checks`)
- 2026-12-31 obtainium token → piece 3 of the Obtainium design: the note that the token isn't sent goes, and with it "reap can't hand it over yet" in spec.md, obtainium.md and configuration.md. (src/reap/obtainium/step.py, `TOKEN_WAITS`)
- 2026-12-31 obtainium token's review → whoever next touches the config's checks: an unknown name with nothing after it is still shown under `library`, `systems.<system>.library`, `shaders`, `theme`, `match` and a core's
  `builds`, where configuration.md says a name is shown only where it has a value. From before this piece. (src/reap/config/validate.py, the calls of `unknown` with no `value`)
- 2026-12-31 obtainium token's review → anyone, when passing: an answer from GitHub nested thousands deep ends `reap doctor` in a traceback, which holds no token. (src/reap/net.py, `Response.json`)

### From the dress rehearsal of 2027-01-01

Each is a finding of tasks/2027-01-01-dress-rehearsal.md, by its number there.

- 2027-01-01 dress rehearsal → the Nova checks, before the first real `apply` (finding 1): `reap-scan models probe --screen` on the Nova. Without it none of 20 systems gets whole-number
  scaling there, and `auto` gives no app a resolution. The same read as the 2026-12-23 display plan 1 line.
- 2027-01-01 dress rehearsal → anyone, when passing (finding 1): `no screen facts for this model: nothing that depends on the screen is worked out` names no setting, not even one your
  config sets, such as `display.integer_scale: true`. (src/reap/settings/step.py)
- 2027-01-01 dress rehearsal → whoever next works on the DS apps' places (finding 3): WatermelonDS is listed `set watermelonds's save_state_location to <your states folder> in the app`, and its stored scan
  has that key as a choice of three (`Save file directory`, `ROM directory`, `Internal directory`), which takes no folder. The saves pick beside it says `first set use_rom_dir = false in the app`, where
  the app shows `Save next to ROM file`. Both names on screen are in the scan. (src/reap/settings/places.py, the `preference` mover and `needs`)
- 2027-01-01 dress rehearsal → whoever next works on the library's steps (finding 4): games or system files that don't fit are a problem in the plan alone. `apply` then prints only `ok`
  lines and exits 1, and nothing at its end says that no games were copied. (src/reap/library/step.py, src/reap/commands/plan_apply.py)
- 2027-01-01 dress rehearsal → whoever next works on the library's steps (finding 5): on a new handheld the first `apply` goes into the games' copy, hours long, with the shaders, the core options,
  ES-DE, PPSSPP and Flycast still to set up. Nothing on screen says that a second `reap apply` can run in another terminal meanwhile; only library.md does. (src/reap/library/step.py, `_copy`)
- 2027-01-01 dress rehearsal → anyone, when passing (finding 6): Ctrl-C while the settings step writes says only that you stopped it, not which files it had written by then: a step's outcomes are shown as it
  ends. The next `plan` is right. (src/reap/pipeline.py, `apply_device`)
- 2027-01-01 dress rehearsal → the user, whether it's worth changing (finding 7): a `plan` with nothing left for reap to do is 73 lines, 34 of them `unchanged` and 32 notes that are the same on every run. Eleven are `no key for it`,
  seven of those for one `display.integer_scale: true`, which reaches RetroArch alone; two are about ES-DE, which draws no game. (src/reap/settings/wanted.py)
- 2027-01-01 dress rehearsal → anyone, when passing (finding 8): `by-hand` says `something failed in this device's plan, so an app may be missing here` also where a secret is missing or the games don't fit, when no app is.
  (src/reap/pipeline.py, `render_by_hand`)
- 2027-01-01 dress rehearsal → anyone, when passing (finding 9): with the theme's title in the config, `plan` lists `download A Title` in ES-DE and notes that `made-up-es-de` is the name to write. Done as
  listed, the line stays for good. (src/reap/settings/theme.py)
- 2027-01-01 dress rehearsal → anyone, when passing (finding 10): on an empty card, games that don't fit come with the note on games `of a set you no longer copy`. (src/reap/library/step.py, `_files_or_games`)
- 2027-01-01 dress rehearsal → anyone, when passing (finding 11): another card in a handheld that is set up gives a note of its own for each of 12 folders of system files that `can't be compared yet`. (src/reap/settings/system_files.py)

From the review before the device sitting, 2027-01-01 (`tasks/2027-01-01-review-before-the-device-sitting.md`):
- 2027-01-01 review before the device sitting → whoever next touches places: a `preference` mover whose stored key is a choice gets an instruction to set it to a folder (WatermelonDS's and melonDS's `save_state_location`), and a picker's `needs` are worded by key and file value (`use_rom_dir = false`), not by the label and on or off. Two tests pin the first sentence. (src/reap/settings/places.py:484-490; the review's A1, A2)
- 2027-01-01 review before the device sitting → anyone, when passing: `tests/test_themelist.py:92` looks for the word "recursion", which Python 3.14 doesn't say; a fresh `uv run pytest` picks 3.14 where it is installed. (the review's A3)
- 2027-01-01 review before the device sitting → the next change to reading Obtainium's list: where the only entry lacking is one Obtainium rewrites, the import is sent on every `apply` with `--reimport`, no record, or a record from before 2026-12-25; run on the fakes. Two smaller ones: an app removed is offered again by a computer that never saw it arrive, and one or two entries added by hand count as a missed import. (src/reap/obtainium/applist.py:104-138, step.py:155-157; the review's B1, B12)
- 2027-01-01 review before the device sitting → whoever next touches leftovers: a `.reap-tmp` beside a file cut short by a lost device is the one whole copy, and `apply` removes it first; RetroArch's half file then parses and is reported written. (src/reap/settings/kept.py:138-140, step.py:753; the review's B4)
- 2027-01-01 review before the device sitting → the next change to the library's steps: `plan` ends in an IndexError where only 0-byte games files are left and the storage is below `keep_free`; with no `system_files` in `library.copy` and no card in, artwork on a card is asked for and the tool refuses the games with it; system files that can't be copied don't keep their room; an `apply` that leaves the artwork to another run exits 1. `tests/fakelibrary.py` never refuses `--esde-dir sd`, ignores `--keep-free-gb` and keeps `free` the same after a copy. (src/reap/library/step.py:82, :205, :377, :385, :458; the review's B5, B6, B16, B17)
- 2027-01-01 review before the device sitting → the next change to looks: a built-in look turns the switch on over a preset of yours that reap leaves in a system's folder, so a shader you had off loads. (src/reap/settings/shaders.py:149-155, :347-350; the review's B7)
- 2027-01-01 review before the device sitting → check 82, when it is run: with ES-DE as the home app, `apply` and then `plan` must have no note; a write ES-DE undoes is now left for good as set on the device. (src/reap/settings/on_record.py:35; the review's B9)
- 2027-01-01 review before the device sitting → whoever next touches raw keys: a Dolphin hotkey set by `raw` alone is written with no `Device`; ARMSX2's 119 button keys are taken under `raw` and listed as `Menu / Pause = 99`; `by-hand` and `plan`'s reminder call a built-in value "can't see" where ARMSX2's settings copy shows it undone. (src/reap/settings/wanted.py:516, src/reap/appdata/mapping.py:895, src/reap/settings/step.py:373; the review's B13 to B15)
- 2027-01-01 review before the device sitting → anyone, when passing: options for a core no enabled system runs on get no note and no `(unused)`; the options' record doesn't follow RetroArch's config folder, and ES-DE's follows a file moved by hand only at an `apply` with work; `reap config keys eden`, `armsx1` and `armsx3` suggest another app; `apps.obtainium.settings` is taken and does nothing; three messages (a theme's cache gone since the plan, Ctrl-C while the copy tool reports, a report nested deep). (tasks/2027-01-01-review-before-the-device-sitting.md, B18 to B21, B24)
- 2027-01-01 review before the device sitting → the next change to the scan's plumbing: `git grep` is run without `--no-line-number` and `--no-column`, so a maintainer's git config can hide a file that defines a settled name; and four readers take a made-up source shape they should stop on (a list's call the build leaves out, NeoCD's key set in another form, an `#include` in the function that builds a list, an ES-DE choice after an early `return`). (src/reap/scan/gitcache.py, coreoptions.py:180, assembled.py:91, :477, apps/esdemenus.py:657; the review's B22, B23)
- 2027-01-01 review before the device sitting → whoever next edits the docs: 32 rows of sentences the code or data contradicts, in spec.md, architecture.md, ten topic docs, three designs and five comments; nine groups of claims that name no open check; three sentences that are history. (tasks/2027-01-01-review-before-the-device-sitting.md, section C)
- 2027-01-01 review before the device sitting → anyone adding tests: 49 planted faults no test noticed. First among them: an unfinished core copy reported as installed (src/reap/cores/sideload.py:62-63); the wait for Obtainium's first start and the link limit's boundary (src/reap/obtainium/step.py:18, :255, link.py:20, :45); the quoting in `rm -rf` of a leftover (src/reap/settings/kept.py:140); `df` of a folder that may not be there and the age a download is removed at (src/reap/settings/theme_copy.py:59, src/reap/themelist.py:28); `missing` at the two returns settled by hand (src/reap/settings/theme.py:112, :126); the library's lock (src/reap/library/record.py:115, :124); a `Spec`'s key families against the stored `made_keys` (src/reap/scan/corespecs.py:587). And still no test takes a target model through the settings step with the shipped mappings. (tasks/2027-01-01-review-before-the-device-sitting.md, section E)
- 2027-01-01 review before the device sitting → whoever next edits devices.md: no open check for a system's options file, for an option saved as RetroArch closes, for the copy tool with no card, for what Android's picker refuses (install.md:230), or for RetroArch emptying `cheevos_password`; check 70 is in neither table; check 25's "after one launch with no tap" isn't what its record shows. (tasks/2027-01-01-review-before-the-device-sitting.md, section F)
- 2027-01-01 options held to the plan → whoever next touches ES-DE's settings file: a key ES-DE saves at the very value reap is to write, as `apply` closes it, still stops the file with "changed on the device since it was read"; a core's option doesn't. Nothing is written wrong, and the next run is right. (src/reap/settings/files.py, `rewrite`)

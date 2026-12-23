# Display plan 1, screen facts: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Built 2026-12-23,** from this text, on `claude/sad-goldwasser-6a9925`: Task 1 `ea939a2`, Task 2 `f3f5b27`, Task 3 `62c019a`. Each commit is the tree the pre-flight reviewed. Not merged.

**Goal:** reap knows each model's screens: `reap-scan models probe --screen` reads them with nothing to press, `data/models/<profile>.json` stores them beside the controller facts, and a profile carries them as `screen:`.

**Architecture:** `reap.appdata` (layer 1) gains `screen.py`, the closed schema, and `model.py`, the models file with its two blocks; `controller.py` keeps the controller's schema only. `reap.scan` (layer 3) gains `display.py`, a parser of `dumpsys display` with no device access, which the session in `scan/models.py` calls before any press. `reap.config` (layer 2) attaches, checks, merges and shows a `screen:` block by the same code as a `controller:` one.

**Tech Stack:** Python 3.11 and 3.13, PyYAML, pytest, uv, adb through `reap.device`. No new dependency.

**Spec:** section 1 of `plans/2026-12-22-display-first-pieces-design.md`, on branch `claude/display-research-6a517d` at `c0e3bf2` until that merges (`git show claude/display-research-6a517d:plans/2026-12-22-display-first-pieces-design.md`). The user approved the design on 2026-12-23, and this plan the same day ("Approve both", of its two recommendations). Plans 2, 3 and 4 are separate.

## The case set

| | |
|---|---|
| target models | 4: `rp5`, `rp-nova`, `thor`, `pocket-dmg`; each has a models file in today's one-block shape |
| real `dumpsys display` outputs | 3: the RP5's whole dump (512 lines, read 2026-12-23 ~08:00 CST, screen asleep); the Nova's capture (1 `DisplayDeviceInfo` line) and the Thor's (2). The Pocket DMG: none |
| what each parses to | RP5: 1920x1080 as held, rotation 1, panel 1080x1920, 60. Nova: panel 960x1280, 60 and 120. Thor: panel 1080x1920, 60 and 120; "Screen-2" 1080x1240, 60 and 120, for presentations |
| the size as held on real output | the RP5's only. The two captures hold no `mOverrideDisplayInfo` line, so alone they're refused, which is a test; joined, they use the RP5's own line with a made-up size |
| what reads a models file today | `config/builtin.py`, `scan/cli.py`, and 8 test files |
| what reads `controller:` from a config today | `settings/step.py:50-51`, through `controller_from(data, profile=…)`: that call keeps working, so `src/reap/settings/` isn't touched |

## Pieces

```
 dumpsys display ─► scan/display.py ─► scan/models.py: probe ─► var/probes/<profile>-<date>/ ─► accept ─► data/models/<profile>.json
                    parse_screens       the screens first,       facts.json, raw/02-dumpsys-                {controller, screen}
                                        then the controller      display.txt                                     │ appdata/model.py
                                                                                                                 ▼
                       reap config show ◄─ merge (whole) ◄─ validate ◄─ config/builtin.py: controller: and screen: on the profile
```

What a person sees, from the prototype's run on the RP5:

```
$ reap-scan models probe --screen
what isn't probed comes from the stored facts
Built-in Screen: 1920x1080 as held (rotation 1), panel 1080x1920, 60 Hz
wrote …/var/probes/rp5-2026-12-23
New screen.screens.Built-in Screen: {held: [1920, 1080], panel: [1080, 1920], rates: [60]}
$ reap config show
screen    Retroid Pocket 5: Built-in Screen 1920x1080    built-in model profile "rp5"
```

## The schemas

`data/models/<profile>.json`:

| field | holds | checked |
|---|---|---|
| `format` | `1`, unchanged | exact |
| `profile` | the built-in model profile's name | as today |
| `controller` | today's `probed`, `labels`, `switch`, `arrangements`, or `null` | as today; not both blocks `null` |
| `screen` | `{probed, screens}`, or `null` | |
| `screen.probed` | `model`, `fingerprint`, `android`, `date`: its own, not the controller's | as the controller's |
| `screen.screens[]` | `name`, `held`, `panel`, `rates`, and `presentation` where true | at least one; no name twice; `held` and `panel` the same two whole numbers in either order; `rates` ascending, each once, two decimal places at most |

`screen:` in a profile is the file's `screen` block as it is. `controller:` stays as it was.

## The user's decisions

Both as recommended, on 2026-12-23:

1. **A display that isn't built in (type other than `INTERNAL`: a monitor, a screen mirror) is left out, with a warning naming it.** The
   facts are the model's, and a monitor plugged in that day isn't. Known cost: a device whose own second screen reports another
   type would lose it to a warning. Not taken: refusing, which means unplugging a dock or stopping a mirror before every probe.
2. **The note `no screen facts for this model: nothing that depends on the screen is worked out` is built in plan 4,** though the design has it in
   section 1. It prints from the settings step (`src/reap/settings/`), which this plan doesn't touch, and nothing is worked out from
   a screen before plan 4. Known cost: until then the one sign is that `reap config show` has no `screen` row. The backlog holds it for plan 4 (on the branch since the approval was recorded).

## Corrected after approval

Found by reading the project's rules and Android's source again before building:

- **No test of the models file's shape before this plan.** The user's rule on formats is that none is written, and the plan had one. A file in that shape is still refused, as any malformed one is.
- **No test that the RP5's stored screen is what it is.** Two tests compared one copy of the data with another. That the four files are right is Task 2's steps 4 and 5; that a file's blocks reach a profile is tested on a made-up one.
- **Two doc sentences.** `held` was called "what an app gets", which is what device check D is there to find out. And devices.md said all four *files* were imported, which is true of their controller facts only.
- **Three names:** `StoredModel.probed_on()`, `validate.MODEL_FACTS`, `show.MODEL_ROWS`.
- **The parser against Android's source** (`android13-release`: `DisplayDeviceInfo.toString`, `DisplayInfo.toString`, `LogicalDisplay.dumpLocked`, `Display.Mode.toString`, `Display.typeToString`). It reads every line those can print, the optional parts the three outputs don't have (a cutout, rounded corners, an owner) included. One fact changes what a limit means: stock Android calls every built-in screen `Built-in Screen`, in the device's language (`LocalDisplayAdapter.java:699-700`); it's AYN who named the Thor's second. See the join, below.

From the pre-flight (one fresh reviewer on Opus, 2026-12-23, who saw none of the conversation, in two passes). It confirmed that the plan
replays as written and that every controller fact survives, and found one way to lose data. Each finding was checked before it was taken:

- **A probe of a part goes on with that day's session.** As approved, `--screen` copied the controller from the stored file and replaced the
  day's folder. Run after a model's first full probe, it deleted that probe's 48 presses, and `accept` then stored `null` for them, with
  nothing said; and `--screen`, then `--slots`, then one `accept` dropped the screen. Now what isn't probed comes from that day's session
  first and the stored facts second, the probe prints which, and it only adds files to the folder, `facts.json` last, so a stop part
  way loses nothing. This departs from the design's "the controller facts come from the stored file". Cost: some 45 lines, and a
  folder that can hold several runs' raw files. Not taken: refusing until the session is accepted, which a model with no built-in
  profile can't do. On another day a part starts from the stored facts, as designed.
- **A full probe goes on when the screens can't be read,** with a warning, and leaves what's known of them as it is; `--screen` stops, as designed.
  A full probe never read the screens before this plan, so stopping it would keep a maintainer from the controller of any device whose
  display reads oddly, with no way round for a new model. Cost: the warning can be missed, and the model then has no screen.
- **A screen read taller than wide gets a warning.** The plan leaned on the comparison to show a handheld read upright, and a model's first read has nothing to compare with.
- **Displays that aren't built in may share a name, and may have no size as held.** Android calls every external one `HDMI Screen`, so two of them stopped the probe that decision 1 says leaves them out.
- **A profile's mistyped key gets the closest of every key a profile takes,** which configuration.md promises: `screens` was answered with `cores`.
- **scanning.md's step 4 was wrong before this plan:** only `--slots` reads the arrangement off the pad and skips the switch; a full probe asks, stored facts or not.
- **In the plan itself:** Task 3's commit left `tasks/backlog.md` behind; the join's backlog line was promised and in no diff; `Probed` was missing from architecture.md.
- **Left for the backlog (Task 2):** four rare states of the session folder, none of which mixes two models' facts.
- **Not taken:** cutting the 46 lines of the RP5's dump that say when its screen went on and off. The user approved the whole dump with that said.

## How the design is read

Where it left a detail, and each follows from something it decided:

- **`--slots` copies the screens,** as it copies the slots it doesn't press; only a full probe and `--screen` read them. `--slots l2,r2 --screen` does both.
- **`--screen` with nothing known of the controller writes `"controller": null`,** which the schema allows, so a new model's screen can be stored before anyone presses 48 buttons.
- **The screens are read before any press,** so a size that's wrong is seen first. The raw file is `02-dumpsys-display.txt`, numbered like every other, and the later ones move up by one.
- **The comparison names a field by its path in the file,** so the controller's lines now start `controller.`: both blocks have a `probed`.
- **A built-in display that no logical display gives a size as held is refused too,** the converse of the design's case.
- **The join is by name, as designed.** A handheld with two built-in screens under stock Android's one name is refused, not misread. Both lines also carry `uniqueId`, which would join them, but the file would then have to allow two screens of one name. None of the four models is affected; a backlog line (Task 1) holds it for the first device that is.

## Global Constraints

- `format` stays `1`: no format number is bumped before reap's first release.
- All four stored files are rewritten in the commit that changes the loader (Task 2): the RP5's with its screen from a probe session, the other three with `"screen": null`. None is edited by hand.
- `src/reap/settings/` isn't touched. Stop and report if a step seems to need it.
- On the connected RP5, only what `reap-scan models probe --screen` runs: `getprop` and `dumpsys display`. Nothing that installs, pushes, changes a setting or starts an app.
- Imports point to lower layers (`tests/test_architecture.py`); a new module joins `docs/architecture.md`'s table in the same commit.
- Docs before code in each task. `docs/` holds current facts only.
- Commits on the plan's own branch, a subject line only: no body, no trailers. Never merge, push or rebase without the user's word.
- Every subagent runs on Opus.
- Both suites are green at the end of each task. They're independent, so run them at the same time: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`. Baseline at `0148e72`: 2145 passed, 1 skipped. After Tasks 1 to 3: 2180, 2194, 2204 passed, 1 skipped each.

## Review Focus

The inputs likeliest to bite the person at the probe, each with the test that pins it:

1. The handheld was turned upright, or its launcher runs upright, when it was read: `held` is 1080x1920. The probe prints the size with its rotation and warns that it's taller than wide (Task 2, `test_a_screen_read_upright_gets_a_warning`).
2. A part probed after a full probe on the same day, or two parts one after the other: every fact and raw file stays, and one `accept` stores them all (Task 2, `test_a_probe_of_a_part_goes_on_with_that_days_session`).
3. The device is docked to a monitor or mirrored: the built-in screen is stored, the others named in a warning (Task 1, `test_displays_that_arent_built_in_…`).
4. `wm size` was changed on the device: refused, with both sizes in the message, not stored as the model's (Task 1, `size-overridden`).
5. A model reap has no profile for whose name shortens to a profile's (`RP Nova` to `rp-nova`): neither takes the other's facts, and `accept` refuses a session whose blocks are from two models (Task 2, `test_whats_known_is_this_models_own_…`, `test_models_accept_refuses_a_session_whose_blocks_…`).

## Files

| file | task | change |
|---|---|---|
| `src/reap/appdata/screen.py` | 1 | new: `stored_rate`, `Screen`, `ScreenFacts`, `screen_from`, `screen_json`, `screen_lines` |
| `src/reap/appdata/common.py` | 1 | `Probed` and `_built` move here from `controller.py`: both blocks use them |
| `src/reap/scan/display.py` | 1 | new: `Shown`, `parse_screens` |
| `src/reap/appdata/model.py` | 2 | new: `MODEL_FORMAT`, `StoredModel`, `model_from`, `dump_model`, `save_model`, `load_model` |
| `src/reap/appdata/controller.py` | 1, 2 | loses its file functions and `CONTROLLER_FORMAT`; `controller_lines` |
| `src/reap/scan/models.py`, `src/reap/scan/cli.py` | 2 | `probe(…, known_for=, screen=)`, `_controller`, `Session`, `Known`, `known_facts`, `session_facts`, `compare_model`; `--screen`, `accept` |
| `src/reap/data/models/*.json` | 2 | all four, generated |
| `src/reap/config/builtin.py` | 2, 3 | reads through `load_model`; attaches both blocks |
| `src/reap/config/validate.py`, `merge.py`, `show.py` | 3 | `screen:` beside `controller:` |
| `tests/data/dumpsys-display/{rp5,nova,thor}.txt` | 1 | new: the three real outputs |
| `tests/test_scan_display.py` | 1 | new |
| `tests/test_appdata.py`, `test_scan_models.py`, `test_scan_cli.py`, `test_builtin_data.py`, `test_validate.py`, `test_resolve.py`, `test_config_show.py`, `test_settings_{encoders,wanted,controller}.py`, `test_armsx2_plan.py` | 1–3 | tests; the last four only load a model's controller by its new name |
| `docs/architecture.md`, `docs/spec.md`, `docs/topics/{scanning,devices,defaults,configuration}.md`, `tasks/backlog.md` | 1–3 | with the task they belong to |

The diffs come from a prototype that passed both suites after each task. Each applies with `git apply` on the commit before it, starting at this branch as it was when the diffs were made (`41ef527`, whose code is `0148e72`'s). If `main` has moved, use `git apply --3way` and resolve by what the step says.

---

### Task 1: The screen schema and the display parser

**Interfaces:**
- Produces, in `reap.appdata`: `Screen(name: str, held: tuple[int, int], panel: tuple[int, int], rates: tuple[int | float, ...], presentation: bool = False)`; `ScreenFacts(probed: Probed, screens: tuple[Screen, ...])`; `screen_from(data) -> ScreenFacts` (a `ValueError` names the field); `screen_json(facts) -> dict`; `stored_rate(value: float) -> int | float`; in `reap.appdata.screen`, `screen_lines(facts) -> list[str]`, for Task 2's file. `Probed` stays importable from `reap.appdata`.
- Produces, in `reap.scan.display`: `Shown(screen: Screen, rotation: int)`; `parse_screens(text: str) -> tuple[list[Shown], list[str]]`, the screens in `displayId` order and the warnings; a `ValueError` for what can't be told.
- Produces, in tests: `tests.test_appdata.NOVA_SCREEN`; `tests.test_scan_display.NOVA_DISPLAY`, `THOR_DISPLAY`.

- [x] **Step 1: The three outputs, as test data**

```bash
mkdir -p tests/data/dumpsys-display
cp "$HOME/Library/Application Support/Claude/side-session-notes/local_90e316eb-6c5d-466e-ac56-6315f9022168/rp5-dumpsys-display.txt" tests/data/dumpsys-display/rp5.txt
cp ~/Projects/retro-emulation-scripts/tests/fixtures/nova/dumpsys-display.txt tests/data/dumpsys-display/nova.txt
cp ~/Projects/retro-emulation-scripts/tests/fixtures/thor/dumpsys-display.txt tests/data/dumpsys-display/thor.txt
shasum -a 256 tests/data/dumpsys-display/*.txt
```

Expected: `4ff087f2…` for `nova.txt`, `57d09f06…` for `rp5.txt`, `8cbdba4e…` for `thor.txt`. If the RP5's file is gone, read it again with `adb shell dumpsys display > tests/data/dumpsys-display/rp5.txt`, held the usual way round: the tests want `rotation 1`. Its hash will differ, so look through it for anything personal first. The dump holds no serial, account or app name; it does hold the times its screen was last switched on and off.

- [x] **Step 2: The docs and the backlog.** Apply:

````diff
diff --git a/docs/architecture.md b/docs/architecture.md
index ab06dfe..6b740e6 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -67,9 +67,10 @@ pack release ──────fetch──────────────
 | `appdata/settings.py` | the settings list, `data/settings.json` (`Setting`, `load_settings`) | [settings.md](topics/settings.md#how-a-setting-is-defined) |
 | `appdata/mapping.py` | the mappings, `data/apps/<app>.yaml`: their schema (`Mapping`, `Route`, `Binds`, `DeviceKey`, `FirstRun`, `Chords`, `Refusal`, `SystemFiles`, `SystemFeed`, `NeededFile`, `ByHand`, `Emulator`), reading them (`load_mapping`), their one `reviewed` line (`save_reviewed`), and `check_mapping`, what a mapping names against the stored scan and the settings list | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
-| `appdata/controller.py` | the models' controller facts, `data/models/`: their closed schema (`Controller`, `Probed`, `Switch`, `Arrangement`, `Pad`, `Signal`; `controller_from`), a profile's `controller` block (`controller_json`), writing them deterministically (`dump_controller`, `save_controller`), and reading them back, refusing a file edited by hand (`load_controller`) | [scanning.md](topics/scanning.md#the-facts) |
+| `appdata/controller.py` | the models' controller facts, `data/models/`: their closed schema (`Controller`, `Switch`, `Arrangement`, `Pad`, `Signal`; `controller_from`), a profile's `controller` block (`controller_json`), writing them deterministically (`dump_controller`, `save_controller`), and reading them back, refusing a file edited by hand (`load_controller`) | [scanning.md](topics/scanning.md#the-facts) |
+| `appdata/screen.py` | a model's screen facts: their closed schema (`ScreenFacts`, `Screen`; `screen_from`), a profile's `screen` block (`screen_json`), and a refresh rate as reap stores it (`stored_rate`) | [devices.md](topics/devices.md#screens) |
 | `appdata/folders.py` | the folder table, `data/folders.json` (`Folders`; `dump_folders`, `save_folders`, and `load_folders`, refusing a file edited by hand) | [scanning.md](topics/scanning.md#the-folder-table) |
 | `appdata/cores.py` | the cores' facts, `data/cores/` (`StoredCore`, `CoreSource`; `dump_core`, `save_core`, and `load_core`, refusing a file edited by hand) | [scanning.md](topics/scanning.md#cores) |
 | `appdata/apps.py` | `Apps`, the memoised lookup of all of these but the controller facts (`stored`, `mapping`, `settings`, `core`, `folders`) | |
-| `appdata/common.py` | what they share: `BUTTONS` and `SLOTS`, the checks of one value, `text`, the JSON forms, the atomic write, `data_dir` | |
+| `appdata/common.py` | what they share: `BUTTONS` and `SLOTS`, the checks of one value, what a model's facts were read from (`Probed`), `text`, the JSON forms, the atomic write, `data_dir` | |
 | `device/adb.py` | `Adb`, `AdbDevice`, `DeviceLike`, `InstallResult`; a device file's bytes (`read`, through `exec-out cat` after a `[ -f ] && [ -r ]` check, `MissingFile` when it isn't there or can't be read) and whether a path exists (`exists`) | [writing.md](topics/writing.md#the-file-route) |
 | `device/facts.py` | `DeviceFacts`, `read_facts`, `installed_packages`, `package_info` (`PackageInfo`, with an installed app's target SDK, uid, and requested and granted permissions); `uri_grants`, the folders Android's grant table holds for a uid, each tree URI decoded by `uri_to_path` | [devices.md](topics/devices.md#how-a-device-is-identified), [install.md](topics/install.md#storage-access), [writing.md](topics/writing.md#where-a-place-is-now) |
@@ -99,4 +100,5 @@ pack release ──────fetch──────────────
 | `scan/folders.py` | the folder table's import: `read_layout`, a layout file's one folder for each of reap's systems; `check_against_scan`, each folder a system of the frontend's stored scan; `layout_label`, the layout's own name for the report | [scanning.md](topics/scanning.md#the-folder-table) |
 | `scan/models.py` | the model probe's readers: the input nodes in `/proc/bus/input/devices`; the pad's descriptor, key layout file and classes in `dumpsys input`; key layout files; `getevent -p`'s ranges and numeric `getevent` events; the signal a press sent, through `KEYCODES` and `AXES`, Android's numbers; the `settings list` tables and the keys that changed between two reads. The session that drives them (`probe`, a `Session` of the facts, the raw texts and the warnings; `Refused` and `Aborted`, which carry the raw texts read before it stopped; `choose_device`), its folders under `var/probes/` (`write_session`, `write_refused`, `write_aborted`, `latest_session`), and `compare_controller` | [scanning.md](topics/scanning.md#the-model-probe) |
+| `scan/display.py` | the model probe's reader of `dumpsys display`: `parse_screens`, each built-in screen (`Shown`: a `Screen` and the rotation it was read at) and a warning for each display that isn't built in | [scanning.md](topics/scanning.md#the-model-probe) |
 | `scan/cli.py`, `scan/__main__.py` | `reap-scan apps scan` and `accept`, `reap-scan cores scan` and `accept`, `reap-scan folders import`, `reap-scan models probe` and `accept`, and `python -m reap.scan` | [scanning.md](topics/scanning.md#running-it) |
 | `install/wanted.py`, `cache.py`, `plan.py`, `grants.py`, `apply.py` | the wanted apps, the APK cache, per-app outcomes and the signer check, grants (each APK's storage grants, from its storage model on this device, and Obtainium's by key), installing | [install.md](topics/install.md) |
diff --git a/docs/topics/devices.md b/docs/topics/devices.md
index bde82a7..c782f1a 100644
--- a/docs/topics/devices.md
+++ b/docs/topics/devices.md
@@ -131,4 +131,19 @@ attaches them to the model's built-in profile as its `controller:` block when it
   `settings put global stay_on_while_plugged_in 7` keeps the screen awake during a session.
 
+## Screens
+
+A model's screen facts are its built-in screens, in Android's display order, so the first is the one apps open on.
+For each:
+
+- **`name`:** Android's name for it, in the device's language.
+- **`held`:** its whole width and height with the handheld as it's held, system bars included.
+- **`panel`:** its panel's own width and height. A handheld's panel is often mounted on its side, so these are the
+  same two numbers, often the other way round. A size changed with `wm size` is another pair, and the probe
+  refuses it.
+- **`rates`:** the refresh rates of its modes.
+- **`presentation`:** set where Android flags the screen for a second picture, as the Thor's lower one is.
+
+Density isn't kept: the RP5 reports dots per inch that would make its 5.5" panel 6.9". Nor are HDR types and brightness.
+
 ## Open checks
 
diff --git a/tasks/backlog.md b/tasks/backlog.md
index 46d16a9..481e3fc 100644
--- a/tasks/backlog.md
+++ b/tasks/backlog.md
@@ -316,4 +316,8 @@ the item, and where the detail is.
 ## Anyone, when passing
 
+- 2026-12-23 display plan 1 → the first handheld with two built-in screens that keeps stock Android's naming: both are called
+  `Built-in Screen` (`LocalDisplayAdapter.java:699-700`, `android13-release`), so `reap-scan models probe --screen` refuses it, and a full probe
+  leaves its screens unread. Both of the lines the probe joins also carry `uniqueId`; joining by that needs the models file to allow two
+  screens of one name. None of the four target models is affected: AYN named the Thor's second `Screen-2`. (src/reap/scan/display.py)
 - 2026-12-22 dolphin-step Task 2 review: `data_folder: ROMs/psp` passes validation and never settles: PPSSPP takes a
   folder named `psp` in any case as the `PSP` folder itself (`strcasecmp`, `Core/Util/PathUtil.cpp:48` at v1.20.4),
````

- [x] **Step 3: The failing tests.** Apply:

````diff
diff --git a/tests/test_appdata.py b/tests/test_appdata.py
index 2c04ab1..f2c2551 100644
--- a/tests/test_appdata.py
+++ b/tests/test_appdata.py
@@ -33,4 +33,5 @@ from reap.appdata import (
     Reviewed,
     Scan,
+    Screen,
     Setting,
     Signal,
@@ -64,4 +65,7 @@ from reap.appdata import (
     save_reviewed,
     save_stored,
+    screen_from,
+    screen_json,
+    stored_rate,
     key_item,
     system_item,
@@ -1204,4 +1208,46 @@ def test_an_unreadable_models_file_is_a_config_error_naming_it(tmp_path):
 
 
+NOVA_SCREEN = {  # the size as held is made up: the Nova's capture doesn't hold it
+    "probed": {"model": "Retroid Pocket Nova", "fingerprint": "g", "android": 13, "date": "2026-12-23"},
+    "screens": [{"name": "Built-in Screen", "held": [1280, 960], "panel": [960, 1280], "rates": [60, 120]},
+                {"name": "Screen-2", "held": [1240, 1080], "panel": [1080, 1240], "rates": [59.94, 60], "presentation": True}]}
+
+
+def test_screens_round_trip_through_their_json():
+    facts = screen_from(NOVA_SCREEN)
+    assert facts.screens[1] == Screen("Screen-2", (1240, 1080), (1080, 1240), (59.94, 60), presentation=True)
+    assert screen_json(facts) == NOVA_SCREEN
+
+
+@pytest.mark.parametrize("change, message", [
+    ({"name": ""}, "screens[0]: name is non-empty text"),
+    ({"held": [1280]}, "screens[0]: held is a width and a height, two whole numbers, not [1280]"),
+    ({"panel": [960.0, 1280]}, "screens[0]: panel is a width and a height, two whole numbers, not [960.0, 1280]"),
+    ({"held": [1280, 720]}, "screens[0]: held and panel are the same two numbers in either order, not (1280, 720) and (960, 1280)"),
+    ({"rates": []}, "screens[0]: rates lists at least one refresh rate, not []"),
+    ({"rates": [120, 60]}, "screens[0]: rates are ascending, each once, not [120, 60]"),
+    ({"rates": [60.000004]}, "screens[0]: a rate is a number above 0 with at most two decimal places, not 60.000004"),
+    ({"rates": [float("inf")]}, "screens[0]: a rate is a number above 0 with at most two decimal places, not inf"),
+    ({"presentation": "yes"}, "screens[0]: presentation is true or false, not 'yes'"),
+    ({"dpi": 320}, "screens[0]: unknown field dpi; it holds name, held, panel, rates, presentation"),
+])
+def test_a_malformed_screen_is_refused_with_its_reason(change, message):
+    first = {**NOVA_SCREEN["screens"][0], **change}
+    with pytest.raises(ValueError, match=re.escape(message)):
+        screen_from({**NOVA_SCREEN, "screens": [first]})
+
+
+def test_screens_are_at_least_one_each_with_its_own_name():
+    with pytest.raises(ValueError, match="screens lists at least one screen"):
+        screen_from({**NOVA_SCREEN, "screens": []})
+    with pytest.raises(ValueError, match="screens: two are named Built-in Screen"):
+        screen_from({**NOVA_SCREEN, "screens": NOVA_SCREEN["screens"][:1] * 2})
+
+
+@pytest.mark.parametrize("given, stored", [(60.000004, "60"), (120.00001, "120"), (59.94, "59.94"), (90, "90")])
+def test_a_rate_is_stored_to_two_places_and_whole_where_it_is_one(given, stored):
+    assert str(stored_rate(given)) == stored
+
+
 def test_folders_round_trip_and_refuse_a_hand_edit(tmp_path):
     f = Folders("esde", {"release": "v3.5.0"}, {"nintendo_snes": "snes", "sony_playstation": "psx"})
diff --git a/tests/test_scan_display.py b/tests/test_scan_display.py
new file mode 100644
index 0000000..ae92cc3
--- /dev/null
+++ b/tests/test_scan_display.py
@@ -0,0 +1,80 @@
+"""reap.scan.display on real `dumpsys display` output, in tests/data/dumpsys-display/: rp5.txt is a whole dump;
+nova.txt and thor.txt are the earlier project's captures, their DisplayDeviceInfo lines only."""
+
+import re
+from pathlib import Path
+
+import pytest
+
+from reap.appdata import Screen
+from reap.scan.display import Shown, parse_screens
+
+RP5, NOVA, THOR = ((Path(__file__).parent / "data" / "dumpsys-display" / f"{name}.txt").read_text(encoding="utf-8") for name in ("rp5", "nova", "thor"))
+_LOGICAL_LINE = next(line for line in RP5.splitlines() if "mOverrideDisplayInfo=" in line)
+
+
+def logical(name, display_id, held, rotation):
+    """The RP5's own mOverrideDisplayInfo line, made another display's: the captures of the Nova and the Thor hold none,
+    so their sizes as held here are made up."""
+    line = _LOGICAL_LINE.replace('"Built-in Screen", displayId 0"', f'"{name}", displayId {display_id}"')
+    return line.replace("real 1920 x 1080", f"real {held[0]} x {held[1]}").replace("rotation 1,", f"rotation {rotation},")
+
+
+NOVA_DISPLAY = "\n".join([NOVA, logical("Built-in Screen", 0, (1280, 960), 3)])
+THOR_DISPLAY = "\n".join([THOR, logical("Screen-2", 4, (1240, 1080), 1), logical("Built-in Screen", 0, (1920, 1080), 1)])
+_HDMI = THOR.splitlines()[1].replace('"Screen-2"', '"HDMI Screen"').replace("1080 x 1240", "3840 x 2160").replace("height=1240", "height=2160")
+HDMI = _HDMI.replace("width=1080", "width=3840", 1).replace("type INTERNAL", "type EXTERNAL")  # its two modes differ in size
+
+
+def test_the_rp5s_whole_dump():
+    assert parse_screens(RP5) == ([Shown(Screen("Built-in Screen", (1920, 1080), (1080, 1920), (60,)), 1)], [])
+
+
+def test_the_novas_capture():
+    assert parse_screens(NOVA_DISPLAY) == ([Shown(Screen("Built-in Screen", (1280, 960), (960, 1280), (60, 120)), 3)], [])
+
+
+def test_the_thors_capture_has_two_screens_in_display_order():
+    shown, warnings = parse_screens(THOR_DISPLAY)  # its logical displays are listed the other way round
+    assert [each.screen for each in shown] == [
+        Screen("Built-in Screen", (1920, 1080), (1080, 1920), (60, 120)),
+        Screen("Screen-2", (1240, 1080), (1080, 1240), (60, 120), presentation=True),
+    ]
+    assert warnings == []
+
+
+def test_displays_that_arent_built_in_are_left_out_with_a_warning():
+    # Android gives every external display one name, and may show one without a size as held
+    text = "\n".join([RP5, HDMI, HDMI, logical("HDMI Screen", 2, (3840, 2160), 0), "    mOverrideDisplayInfo=null"])
+    shown, warnings = parse_screens(text)
+    assert shown == parse_screens(RP5)[0]
+    assert warnings == ["HDMI Screen isn't built in (its type is EXTERNAL), so it's left out"]
+
+
+_LONG = THOR.splitlines()[1]
+_NAMESAKE = HDMI.replace("HDMI Screen", "Built-in Screen")  # a display that isn't built in, named as one that is
+
+
+@pytest.mark.parametrize("text, message", [
+    ("", "it lists no built-in screen"),
+    (HDMI, "it lists no built-in screen"),
+    (NOVA, "no logical display gives the size of Built-in Screen as held"),
+    ("\n".join([THOR, logical("Built-in Screen", 0, (1920, 1080), 1)]), "no logical display gives the size of Screen-2 as held"),
+    (NOVA_DISPLAY + "\n" + logical("Screen-2", 1, (1240, 1080), 1), "no display device is named Screen-2, as a logical display is"),
+    (NOVA + "\n" + NOVA_DISPLAY, "two displays are named Built-in Screen"),
+    (NOVA_DISPLAY + "\n" + _NAMESAKE, "two displays are named Built-in Screen"),
+    (_NAMESAKE + "\n" + NOVA_DISPLAY, "two displays are named Built-in Screen"),
+    (NOVA_DISPLAY + "\n" + logical("Built-in Screen", 1, (1280, 960), 3), "two logical displays are named Built-in Screen"),
+    (NOVA_DISPLAY.replace("{id=1, width=960, height=1280", "{id=1, width=720, height=960"), "Built-in Screen's modes differ in size: 720x960, 960x1280"),
+    (NOVA_DISPLAY.replace("fps=60.000004", "fps=NaN", 1), "can't read the modes of Built-in Screen"),
+    (NOVA_DISPLAY.replace("supportedModes [", "modes ["), "can't read the modes of Built-in Screen"),
+    (NOVA_DISPLAY.replace("real 1280 x 960", "real 1024 x 768"),  # `wm size 768x1024` set on the device
+     "Built-in Screen: held and panel are the same two numbers in either order, not (1024, 768) and (960, 1280)"),
+    (NOVA + "\n    mOverrideDisplayInfo=null", "no logical display gives the size of Built-in Screen as held"),
+    (_LONG.replace("type INTERNAL", "kind INTERNAL"), f"can't read this line: {_LONG.strip()[:80]}…"),
+], ids=["empty", "no-built-in", "no-logical-displays", "one-logical-display-missing", "no-device", "device-twice", "namesake-after",
+        "namesake-before", "logical-twice", "mode-sizes",
+        "a-mode-unread", "no-modes", "size-overridden", "logical-null", "no-type"])
+def test_what_cant_be_told_is_refused(text, message):
+    with pytest.raises(ValueError, match=f"^{re.escape(message)}$"):
+        parse_screens(text)
````

Run: `uv run --isolated --python 3.13 pytest -q tests/test_scan_display.py tests/test_appdata.py`
Expected: both files fail to import (`cannot import name 'Screen' from 'reap.appdata'`).

- [x] **Step 4: The code.** Apply:

````diff
diff --git a/src/reap/appdata/__init__.py b/src/reap/appdata/__init__.py
index 2bebc9e..57c0432 100644
--- a/src/reap/appdata/__init__.py
+++ b/src/reap/appdata/__init__.py
@@ -5,4 +5,5 @@
 - `mapping`: an app's mapping, data/apps/<app>.yaml, and its check against the stored scan and the settings list;
 - `controller`: a model's controller facts, data/models/<profile>.json;
+- `screen`: a model's screen facts, a profile's `screen:` block;
 - `folders`: the folder table, data/folders.json;
 - `cores`: a core's stored facts, data/cores/<core>.scan.json;
@@ -15,5 +16,5 @@ from __future__ import annotations
 
 from reap.appdata.apps import Apps
-from reap.appdata.common import BUTTONS, SLOTS, data_dir, text
+from reap.appdata.common import BUTTONS, SLOTS, Probed, data_dir, text
 from reap.appdata.controller import (
     ARRANGEMENTS,
@@ -25,5 +26,4 @@ from reap.appdata.controller import (
     Controller,
     Pad,
-    Probed,
     Signal,
     Switch,
@@ -109,3 +109,4 @@ from reap.appdata.scan import (
     you_pick,
 )
+from reap.appdata.screen import Screen, ScreenFacts, screen_from, screen_json, stored_rate
 from reap.appdata.settings import SETTING_TYPES, Setting, load_settings
diff --git a/src/reap/appdata/common.py b/src/reap/appdata/common.py
index 7c6f5a6..92b9458 100644
--- a/src/reap/appdata/common.py
+++ b/src/reap/appdata/common.py
@@ -1,4 +1,4 @@
-"""What every module of reap.appdata uses: the buttons and slots, the checks of one value, a scalar as text, the JSON
-forms, the atomic write, and where the shipped data is."""
+"""What every module of reap.appdata uses: the buttons and slots, the checks of one value, what a model's facts were
+read from, a scalar as text, the JSON forms, the atomic write, and where the shipped data is."""
 
 from __future__ import annotations
@@ -6,4 +6,7 @@ from __future__ import annotations
 import json
 import os
+import re
+from collections.abc import Callable
+from dataclasses import dataclass
 from importlib import resources
 from pathlib import Path
@@ -49,4 +52,33 @@ def _record(data: Any, path: str, required: tuple[str, ...], optional: tuple[str
 
 
+def _built(path: str, build: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
+    try:
+        return build(*args, **kwargs)
+    except ValueError as exc:
+        raise ValueError(f"{path}: {exc}") from None
+
+
+_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
+
+
+@dataclass(frozen=True)
+class Probed:
+    """What a model's facts were read from, which a firmware update changes: the model string, ro.build.fingerprint, the
+    Android version, and the date."""
+
+    model: str
+    fingerprint: str
+    android: int
+    date: str
+
+    def __post_init__(self) -> None:
+        _text_field("model", self.model)
+        _text_field("fingerprint", self.fingerprint)
+        if not isinstance(self.android, int) or isinstance(self.android, bool) or self.android < 1:
+            raise ValueError(f"android is the Android version, a whole number, not {self.android!r}")
+        if not isinstance(self.date, str) or not _DATE.fullmatch(self.date):
+            raise ValueError(f"date is YYYY-MM-DD, not {self.date!r}")
+
+
 def text(value: Any) -> str:
     """A YAML scalar as reap writes it: a bool as true or false, anything else as str gives it."""
diff --git a/src/reap/appdata/controller.py b/src/reap/appdata/controller.py
index 2aa496b..1650aca 100644
--- a/src/reap/appdata/controller.py
+++ b/src/reap/appdata/controller.py
@@ -5,11 +5,9 @@ from __future__ import annotations
 
 import json
-import re
-from collections.abc import Callable
 from dataclasses import asdict, dataclass
 from pathlib import Path
 from typing import Any
 
-from reap.appdata.common import SLOTS, _check, _drop_none, _json, _lines, _record, _text_field, _write_atomic
+from reap.appdata.common import SLOTS, Probed, _built, _check, _drop_none, _json, _lines, _record, _text_field, _write_atomic
 from reap.errors import ConfigError
 
@@ -29,7 +27,4 @@ def _number(name: str, value: Any) -> None:
 
 
-_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
-
-
 @dataclass(frozen=True)
 class Signal:
@@ -88,23 +83,4 @@ class Switch:
 
 
-@dataclass(frozen=True)
-class Probed:
-    """What the facts were probed on, which a firmware update changes: the model string, ro.build.fingerprint, the
-    Android version, and the date."""
-
-    model: str
-    fingerprint: str
-    android: int
-    date: str
-
-    def __post_init__(self) -> None:
-        _text_field("model", self.model)
-        _text_field("fingerprint", self.fingerprint)
-        if not isinstance(self.android, int) or isinstance(self.android, bool) or self.android < 1:
-            raise ValueError(f"android is the Android version, a whole number, not {self.android!r}")
-        if not isinstance(self.date, str) or not _DATE.fullmatch(self.date):
-            raise ValueError(f"date is YYYY-MM-DD, not {self.date!r}")
-
-
 @dataclass(frozen=True)
 class Arrangement:
@@ -159,11 +135,4 @@ _CONTROLLER_FIELDS = ("probed", "labels", "switch", "arrangements")
 
 
-def _built(path: str, build: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
-    try:
-        return build(*args, **kwargs)
-    except ValueError as exc:
-        raise ValueError(f"{path}: {exc}") from None
-
-
 def controller_from(data: Any, *, profile: str | None = None) -> Controller:
     """Controller facts from their JSON: a models file's, which carries its format and profile, or a profile's
diff --git a/src/reap/appdata/screen.py b/src/reap/appdata/screen.py
new file mode 100644
index 0000000..f0ba685
--- /dev/null
+++ b/src/reap/appdata/screen.py
@@ -0,0 +1,104 @@
+"""A model's screen facts (docs/topics/devices.md#screens): a closed schema, held in its models file beside the
+controller facts."""
+
+from __future__ import annotations
+
+import math
+from dataclasses import asdict, dataclass
+from typing import Any
+
+from reap.appdata.common import Probed, _built, _json, _lines, _record, _text_field
+
+
+def stored_rate(value: float) -> int | float:
+    """A refresh rate as reap stores it: to two places, and a whole number where that is one. Android's `60.000004` is
+    60 and its `59.94` stays."""
+    rounded = round(value, 2)
+    return int(rounded) if rounded == int(rounded) else rounded
+
+
+def _size(name: str, value: Any) -> tuple[int, int]:
+    whole = isinstance(value, (list, tuple)) and len(value) == 2 and all(type(n) is int and n > 0 for n in value)
+    if not whole:
+        raise ValueError(f"{name} is a width and a height, two whole numbers, not {value!r}")
+    return (value[0], value[1])
+
+
+@dataclass(frozen=True)
+class Screen:
+    """One built-in screen: Android's name for it, its size with the handheld as it's held, its panel's size, and the
+    rates of its modes, ascending. `presentation` is Android's flag for a display meant for a second picture, as the
+    Thor's lower screen has."""
+
+    name: str
+    held: tuple[int, int]
+    panel: tuple[int, int]
+    rates: tuple[int | float, ...]
+    presentation: bool = False
+
+    def __post_init__(self) -> None:
+        _text_field("name", self.name)
+        for name in ("held", "panel"):
+            object.__setattr__(self, name, _size(name, getattr(self, name)))
+        if sorted(self.held) != sorted(self.panel):
+            raise ValueError(f"held and panel are the same two numbers in either order, not {self.held} and {self.panel}")
+        given = self.rates
+        if not isinstance(given, (list, tuple)) or not given:
+            raise ValueError(f"rates lists at least one refresh rate, not {given!r}")
+        for each in given:
+            if type(each) not in (int, float) or not math.isfinite(each) or each <= 0 or each != stored_rate(each):
+                raise ValueError(f"a rate is a number above 0 with at most two decimal places, not {each!r}")
+        rates = tuple(stored_rate(each) for each in given)
+        if list(rates) != sorted(set(rates)):
+            raise ValueError(f"rates are ascending, each once, not {list(rates)}")
+        object.__setattr__(self, "rates", rates)
+        if not isinstance(self.presentation, bool):
+            raise ValueError(f"presentation is true or false, not {self.presentation!r}")
+
+
+@dataclass(frozen=True)
+class ScreenFacts:
+    """A model's screens, in Android's display order, so the first is the one apps open on, and what they were read
+    from."""
+
+    probed: Probed
+    screens: tuple[Screen, ...]
+
+    def __post_init__(self) -> None:
+        object.__setattr__(self, "screens", tuple(self.screens))
+        names = [screen.name for screen in self.screens]
+        if not names:
+            raise ValueError("screens lists at least one screen")
+        repeated = sorted({name for name in names if names.count(name) > 1})
+        if repeated:
+            raise ValueError(f"screens: two are named {repeated[0]}")
+
+
+def screen_from(data: Any) -> ScreenFacts:
+    """Screen facts from their JSON, a models file's `screen` or a profile's `screen:` block. A ValueError names the
+    field that's wrong."""
+    _record(data, "", ("probed", "screens"))
+    probed = _built("probed", Probed, **_record(data["probed"], "probed", ("model", "fingerprint", "android", "date")))
+    if not isinstance(data["screens"], list):
+        raise ValueError(f"screens: expected a list, not {data['screens']!r}")
+    screens = []
+    for number, given in enumerate(data["screens"]):
+        at = f"screens[{number}]"
+        screens.append(_built(at, Screen, **_record(given, at, ("name", "held", "panel", "rates"), ("presentation",))))
+    return ScreenFacts(probed, tuple(screens))
+
+
+def screen_json(facts: ScreenFacts) -> dict[str, Any]:
+    """The facts as a models file's `screen` and a profile's `screen:` block; `presentation` only where it's true."""
+    screens = []
+    for s in facts.screens:
+        screen = {"name": s.name, "held": list(s.held), "panel": list(s.panel), "rates": list(s.rates)}
+        screens.append({**screen, "presentation": True} if s.presentation else screen)
+    return {"probed": asdict(facts.probed), "screens": screens}
+
+
+def screen_lines(facts: ScreenFacts) -> list[str]:
+    """The block as a models file lays it out: one screen per line."""
+    block = screen_json(facts)
+    screens = [_json(screen) for screen in block["screens"]]
+    return ["{", f'  "probed": {_json(block["probed"])},', '  "screens": [', *_lines(screens), "  ]", "}"]
diff --git a/src/reap/scan/display.py b/src/reap/scan/display.py
new file mode 100644
index 0000000..1dd9d0a
--- /dev/null
+++ b/src/reap/scan/display.py
@@ -0,0 +1,96 @@
+"""The model probe's reader of a device's screens, in `dumpsys display` (docs/topics/scanning.md#the-model-probe)."""
+
+from __future__ import annotations
+
+import re
+from dataclasses import dataclass
+
+from reap.appdata import Screen, stored_rate
+
+# One line for each display device: DisplayDeviceInfo{"Built-in Screen": uniqueId="…", …, type INTERNAL, …}
+_DEVICE = re.compile(r'\s*DisplayDeviceInfo\{"(?P<name>.*?)": uniqueId=(?P<rest>.*)')
+_TYPE = re.compile(r", type (?P<type>[A-Z_]+)[,}]")
+_MODES = re.compile(r", supportedModes \[(?P<modes>.*?)\], colorMode ")  # each mode holds a list of its own
+_MODE = re.compile(r"\{id=\d+, width=(?P<width>\d+), height=(?P<height>\d+), fps=(?P<fps>\d+(?:\.\d+)?),")
+_PRESENTATION = re.compile(r", FLAG_PRESENTATION[,}]")
+# One line for each logical display, with its size as held; `null` where Android's window manager has set none.
+# Android prints a quote after the id: `displayId 0",`
+_LOGICAL = re.compile(r"\s*mOverrideDisplayInfo=(?P<info>.*)")
+_INFO = re.compile(
+    r'DisplayInfo\{"(?P<name>.*?)", displayId (?P<id>\d+)"?,.*?'
+    r", real (?P<width>\d+) x (?P<height>\d+),.*?, rotation (?P<rotation>[0-3]),"
+)
+
+
+@dataclass(frozen=True)
+class Shown:
+    """One built-in screen, and the rotation it was read at (quarter turns from the panel's own way up), which is for
+    the person at the probe to judge its size as held by, and isn't stored."""
+
+    screen: Screen
+    rotation: int
+
+
+def _short(line: str) -> str:
+    line = line.strip()
+    return line if len(line) <= 80 else f"{line[:80]}…"
+
+
+def _panel(name: str, rest: str) -> tuple[tuple[int, int], tuple[int | float, ...]]:
+    """A display device's panel size and its modes' rates, from its supportedModes."""
+    found = _MODES.search(rest)
+    modes = list(_MODE.finditer(found["modes"])) if found else []
+    if not modes or len(modes) != found["modes"].count("{id="):
+        raise ValueError(f"can't read the modes of {name}")
+    sizes = sorted({(int(mode["width"]), int(mode["height"])) for mode in modes})
+    if len(sizes) > 1:
+        raise ValueError(f"{name}'s modes differ in size: {', '.join(f'{w}x{h}' for w, h in sizes)}")
+    return sizes[0], tuple(sorted({stored_rate(float(mode["fps"])) for mode in modes}))
+
+
+def parse_screens(text: str) -> tuple[list[Shown], list[str]]:
+    """The built-in screens `dumpsys display` lists, in displayId order, and a warning for each display that isn't
+    built in, which is left out. Each `DisplayDeviceInfo` line (the panel) is joined by its name to a logical display's
+    `mOverrideDisplayInfo` line (the size as held). A ValueError says what can't be told from the text: nothing is
+    guessed."""
+    panels: dict[str, tuple[tuple[int, int], tuple[int | float, ...], bool]] = {}
+    left_out: dict[str, str] = {}
+    logical: list[tuple[int, str, tuple[int, int], int]] = []
+    for line in text.splitlines():
+        if line.lstrip().startswith("DisplayDeviceInfo{"):
+            device = _DEVICE.fullmatch(line)
+            kind = _TYPE.search(device["rest"]) if device else None
+            if kind is None:
+                raise ValueError(f"can't read this line: {_short(line)}")
+            name = device["name"]
+            built_in = kind["type"] == "INTERNAL"
+            if name in panels or (built_in and name in left_out):
+                raise ValueError(f"two displays are named {name}")
+            if not built_in:
+                left_out[name] = kind["type"]
+                continue
+            panels[name] = (*_panel(name, device["rest"]), _PRESENTATION.search(device["rest"]) is not None)
+        elif (found := _LOGICAL.fullmatch(line)) and found["info"] != "null":
+            info = _INFO.match(found["info"])
+            if info is None:
+                raise ValueError(f"can't read this line: {_short(line)}")
+            logical.append((int(info["id"]), info["name"], (int(info["width"]), int(info["height"])), int(info["rotation"])))
+    if not panels:
+        raise ValueError("it lists no built-in screen")
+    shown: dict[str, Shown] = {}
+    for _id, name, held, rotation in sorted(logical):
+        if name in left_out:
+            continue
+        if name not in panels:
+            raise ValueError(f"no display device is named {name}, as a logical display is")
+        if name in shown:
+            raise ValueError(f"two logical displays are named {name}")
+        panel, rates, presentation = panels[name]
+        try:
+            shown[name] = Shown(Screen(name, held, panel, rates, presentation), rotation)
+        except ValueError as exc:
+            raise ValueError(f"{name}: {exc}") from None
+    missing = [name for name in panels if name not in shown]
+    if missing:
+        raise ValueError(f"no logical display gives the size of {missing[0]} as held")
+    return list(shown.values()), [f"{name} isn't built in (its type is {kind}), so it's left out" for name, kind in left_out.items()]
````

- [x] **Step 5: Both suites, at the same time.** Expected: 2180 passed, 1 skipped on each.

- [x] **Step 6: Commit**

```bash
git add src tests docs tasks/backlog.md
git commit -m "screen facts: the schema, and a parser of dumpsys display"
```

---

### Task 2: The models file in two blocks, and `probe --screen`

One commit, since the loader and the four files change together and the RP5's screen has to come from a probe session.

**Interfaces:**
- Consumes: Task 1's names.
- Produces, in `reap.appdata`: `StoredModel(profile: str, controller: Controller | None, screen: ScreenFacts | None)`, whose `probed_on()` gives the model string each block was read from; `load_model(models_dir, profile) -> StoredModel | None`, `save_model(models_dir, model)`, `dump_model(model) -> str`, `model_from(data) -> StoredModel`, `MODEL_FORMAT`. Gone: `load_controller`, `save_controller`, `dump_controller`, `CONTROLLER_FORMAT`. `controller_from(data, *, profile: str)` takes a block only, no longer a file.
- Produces, in `reap.scan.models`: `probe(dev, ask, out, profiles, today, slots=None, known_for=None, screen=False) -> Session`, where `known_for(profile, model) -> Known | None`; `Known(facts: StoredModel, last: int | None = None)`; `known_facts(probes_dir, models_dir, profile, model, today) -> Known | None`; `Session(folder: str, facts: StoredModel, raw, warnings, continues=False)`; `session_facts(folder) -> StoredModel | None`; `compare_model(new, stored) -> list[str]`, in place of `compare_controller`.
- Produces, in tests: `tests.test_appdata.NOVA_CONTROLLER` (was `NOVA_WITHOUT_FORMAT_AND_PROFILE`) and a two-block `NOVA`.

- [x] **Step 1: The docs and the backlog.** Apply:

````diff
diff --git a/docs/architecture.md b/docs/architecture.md
index 6b740e6..7f2fc03 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -50,5 +50,5 @@ pack release ──────fetch──────────────
   counts as an import of `reap.X` when `X` is a module, and of `reap` (layer 0) otherwise.
 - **`reap.data`** holds YAML and JSON (the stored scans, the settings list, the cores' facts, the folder table and
-  the models' controller facts), not Python, so it has no layer.
+  the models' facts), not Python, so it has no layer.
 - **Why cores and Obtainium sit above install:** their steps read the apps step's plan.
 
@@ -67,9 +67,10 @@ pack release ──────fetch──────────────
 | `appdata/settings.py` | the settings list, `data/settings.json` (`Setting`, `load_settings`) | [settings.md](topics/settings.md#how-a-setting-is-defined) |
 | `appdata/mapping.py` | the mappings, `data/apps/<app>.yaml`: their schema (`Mapping`, `Route`, `Binds`, `DeviceKey`, `FirstRun`, `Chords`, `Refusal`, `SystemFiles`, `SystemFeed`, `NeededFile`, `ByHand`, `Emulator`), reading them (`load_mapping`), their one `reviewed` line (`save_reviewed`), and `check_mapping`, what a mapping names against the stored scan and the settings list | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
-| `appdata/controller.py` | the models' controller facts, `data/models/`: their closed schema (`Controller`, `Switch`, `Arrangement`, `Pad`, `Signal`; `controller_from`), a profile's `controller` block (`controller_json`), writing them deterministically (`dump_controller`, `save_controller`), and reading them back, refusing a file edited by hand (`load_controller`) | [scanning.md](topics/scanning.md#the-facts) |
+| `appdata/model.py` | the models' stored facts, `data/models/`: a file's two blocks (`StoredModel`; `model_from`), writing them deterministically (`dump_model`, `save_model`), and reading them back, refusing a file edited by hand (`load_model`) | [scanning.md](topics/scanning.md#the-facts) |
+| `appdata/controller.py` | a model's controller facts: their closed schema (`Controller`, `Switch`, `Arrangement`, `Pad`, `Signal`; `controller_from`) and a profile's `controller` block (`controller_json`) | [scanning.md](topics/scanning.md#the-facts), [devices.md](topics/devices.md#controllers) |
 | `appdata/screen.py` | a model's screen facts: their closed schema (`ScreenFacts`, `Screen`; `screen_from`), a profile's `screen` block (`screen_json`), and a refresh rate as reap stores it (`stored_rate`) | [devices.md](topics/devices.md#screens) |
 | `appdata/folders.py` | the folder table, `data/folders.json` (`Folders`; `dump_folders`, `save_folders`, and `load_folders`, refusing a file edited by hand) | [scanning.md](topics/scanning.md#the-folder-table) |
 | `appdata/cores.py` | the cores' facts, `data/cores/` (`StoredCore`, `CoreSource`; `dump_core`, `save_core`, and `load_core`, refusing a file edited by hand) | [scanning.md](topics/scanning.md#cores) |
-| `appdata/apps.py` | `Apps`, the memoised lookup of all of these but the controller facts (`stored`, `mapping`, `settings`, `core`, `folders`) | |
+| `appdata/apps.py` | `Apps`, the memoised lookup of all of these but the models' facts (`stored`, `mapping`, `settings`, `core`, `folders`) | |
 | `appdata/common.py` | what they share: `BUTTONS` and `SLOTS`, the checks of one value, what a model's facts were read from (`Probed`), `text`, the JSON forms, the atomic write, `data_dir` | |
 | `device/adb.py` | `Adb`, `AdbDevice`, `DeviceLike`, `InstallResult`; a device file's bytes (`read`, through `exec-out cat` after a `[ -f ] && [ -r ]` check, `MissingFile` when it isn't there or can't be read) and whether a path exists (`exists`) | [writing.md](topics/writing.md#the-file-route) |
@@ -85,5 +86,5 @@ pack release ──────fetch──────────────
 | `data/cores/<core>.scan.json` | each core's stored facts: its `library_name`, with the branch and commit it was read at (generated by `reap-scan cores accept`) | [scanning.md](topics/scanning.md#cores) |
 | `data/folders.json` | the folder table: each system's folder under the ROM folder (generated by `reap-scan folders import`) | [scanning.md](topics/scanning.md#the-folder-table) |
-| `data/models/<profile>.json` | each model profile's controller facts (generated by `reap-scan models accept`; the four target models' imported from the earlier probe) | [scanning.md](topics/scanning.md#the-facts), [devices.md](topics/devices.md#controllers) |
+| `data/models/<profile>.json` | each model profile's controller facts and screen facts, either `null` until it's probed (generated by `reap-scan models accept`; the four target models' controller facts imported from the earlier probe) | [scanning.md](topics/scanning.md#the-facts), [devices.md](topics/devices.md#controllers) |
 | `pack/model.py`, `pack/settings.py` | pack entries and the refusal rules | [pack.md](topics/pack.md#settings-reap-refuses) |
 | `pack/fetch.py` | a release's pack file and its cache | [pack.md](topics/pack.md#releases) |
@@ -99,5 +100,5 @@ pack release ──────fetch──────────────
 | `scan/cores.py` | the core scanner: `Spec` and `SPECS`, each of the 24 cores' repository, branch, file and where its name's value is; `newest`, the head of the core's branch; `library_name`, the one reader; `compare` and `CoreReport`, a core's report against its stored facts | [scanning.md](topics/scanning.md#cores) |
 | `scan/folders.py` | the folder table's import: `read_layout`, a layout file's one folder for each of reap's systems; `check_against_scan`, each folder a system of the frontend's stored scan; `layout_label`, the layout's own name for the report | [scanning.md](topics/scanning.md#the-folder-table) |
-| `scan/models.py` | the model probe's readers: the input nodes in `/proc/bus/input/devices`; the pad's descriptor, key layout file and classes in `dumpsys input`; key layout files; `getevent -p`'s ranges and numeric `getevent` events; the signal a press sent, through `KEYCODES` and `AXES`, Android's numbers; the `settings list` tables and the keys that changed between two reads. The session that drives them (`probe`, a `Session` of the facts, the raw texts and the warnings; `Refused` and `Aborted`, which carry the raw texts read before it stopped; `choose_device`), its folders under `var/probes/` (`write_session`, `write_refused`, `write_aborted`, `latest_session`), and `compare_controller` | [scanning.md](topics/scanning.md#the-model-probe) |
+| `scan/models.py` | the model probe's readers: the input nodes in `/proc/bus/input/devices`; the pad's descriptor, key layout file and classes in `dumpsys input`; key layout files; `getevent -p`'s ranges and numeric `getevent` events; the signal a press sent, through `KEYCODES` and `AXES`, Android's numbers; the `settings list` tables and the keys that changed between two reads. The session that drives them and reads the screens (`probe`, a `Session` of the facts, the raw texts and the warnings; `Refused` and `Aborted`, which carry the raw texts read before it stopped; `choose_device`), its folders under `var/probes/` (`write_session`, `write_refused`, `write_aborted`, `latest_session`, `session_facts`), what a probe of a part copies (`known_facts`, a `Known`), and `compare_model` | [scanning.md](topics/scanning.md#the-model-probe) |
 | `scan/display.py` | the model probe's reader of `dumpsys display`: `parse_screens`, each built-in screen (`Shown`: a `Screen` and the rotation it was read at) and a warning for each display that isn't built in | [scanning.md](topics/scanning.md#the-model-probe) |
 | `scan/cli.py`, `scan/__main__.py` | `reap-scan apps scan` and `accept`, `reap-scan cores scan` and `accept`, `reap-scan folders import`, `reap-scan models probe` and `accept`, and `python -m reap.scan` | [scanning.md](topics/scanning.md#running-it) |
@@ -191,5 +192,5 @@ Rules:
 | the CLI | `reap.cli.main(argv, adb=…, http=…, out=…, err=…, ask=…)` | called directly |
 | the maintainer CLI | `reap.scan.cli.main(argv, out=…, err=…, cache=…, scanners=…, data=…, adb=…, ask=…, clock=…, specs=…)` | called directly in `tests/test_scan_cli.py`, with a fake cache (`FakeCache`), a fake scanner, a temporary `data/`, for `cores` a cache of branch heads (`BranchCache`) and made-up `Spec`s, for `folders` a made-up layout, and for `models` a `FakeAdb`, scripted answers and a fixed date |
-| the model probe | `probe(dev, ask, …)`; `reap.scan.models.sleep` between reads while the pad comes back | `tests/test_scan_models.py`: a `FakeDevice` scripted as a Nova whose pad re-enumerates after each change, and answers scripted by prompt; `sleep` replaced with `monkeypatch` |
+| the model probe | `probe(dev, ask, …)`; `reap.scan.models.sleep` between reads while the pad comes back | `tests/test_scan_models.py`: a `FakeDevice` scripted as a Nova whose pad re-enumerates after each change and which prints a `dumpsys display`, and answers scripted by prompt; `sleep` replaced with `monkeypatch` |
 | git | `GitCache(root, run=…)` | `tests/test_scan_git.py`: a made-up local repository, fetched by `file://` URL, its branch heads listed, and runners that count fetches, move a tag mid-fetch, swallow the one-go fetch so its files never arrive, or fail as a missing `git` does |
 | app source | each scanner's `scan(tree)` | `tests/test_scan_retroarch.py`, `tests/test_scan_esde.py`, `tests/test_scan_ppsspp.py`, `tests/test_scan_melonds.py`, `tests/test_scan_watermelonds.py`, `tests/test_scan_hakux.py`, `tests/test_scan_armsx2.py`, `tests/test_scan_dolphin.py`, `tests/test_scan_flycast.py` and `tests/test_scan_flycastoptions.py`: a `DictTree` over a made-up source tree; melonDS's tree lives in `tests/melonds_tree.py`, and WatermelonDS's tests overlay it with the fork's files; Flycast's lives in `tests/flycast_tree.py` |
@@ -213,5 +214,5 @@ FEATURE 2 · KNOWING                maintainer: `reap-scan` (reap.scan)
   core source at its branch ─ reap-scan cores ─► data/cores/<core>.scan.json library_name, generated
   a library layout ─ reap-scan folders import ─► data/folders.json          each system's ROM folder, imported
-  a device you hold ──────── reap-scan models ─► data/models/<profile>.json a profile's controller: facts, generated
+  a device you hold ──────── reap-scan models ─► data/models/<profile>.json a profile's controller: and screen: facts, generated
                                                        │
                                                        │ read through reap.appdata, by
@@ -247,5 +248,5 @@ FEATURE 3 · WRITING                `reap plan` / `reap apply` (reap.settings)
 | unit | layer | holds | reads | writes |
 |---|---|---|---|---|
-| `reap.appdata` | 1 | loading the settings list, the stored scans, the mappings, the cores' facts, the folder table and the models' controller facts | `data/settings.json`, `data/apps/`, `data/cores/` (`load_core`), `data/folders.json` (`load_folders`), `data/models/` (`load_controller`) | for `reap-scan apps accept`, the stored scan (`save_stored`) and the mapping's one `reviewed` line (`save_reviewed`); for `reap-scan cores accept`, the core's facts (`save_core`); for `reap-scan folders import`, the folder table (`save_folders`); for `reap-scan models accept`, the models file (`save_controller`) |
+| `reap.appdata` | 1 | loading the settings list, the stored scans, the mappings, the cores' facts, the folder table and the models' facts | `data/settings.json`, `data/apps/`, `data/cores/` (`load_core`), `data/folders.json` (`load_folders`), `data/models/` (`load_model`) | for `reap-scan apps accept`, the stored scan (`save_stored`) and the mapping's one `reviewed` line (`save_reviewed`); for `reap-scan cores accept`, the core's facts (`save_core`); for `reap-scan folders import`, the folder table (`save_folders`); for `reap-scan models accept`, the models file (`save_model`) |
 | `reap.config` (already exists) | 2 | the settings, their overrides and raw keys, merged and validated | built-in data, `config.yaml`, `reap.appdata` | nothing |
 | `reap.scan` | 3 | the maintainer command `reap-scan`: release rules, git caches, scanners, the core scanner, the folder import, the model probe, compare and accept | app and core source through `git`, a library layout file, a device, the pack resolver | `data/apps/`, `data/cores/`, `data/folders.json`, `data/models/<profile>.json` (attached to its profile as `controller:` at load); the caches under `var/sources/` and the probe sessions under `var/probes/` |
diff --git a/docs/spec.md b/docs/spec.md
index 2924c58..7f343bc 100644
--- a/docs/spec.md
+++ b/docs/spec.md
@@ -15,5 +15,5 @@ partly built. Updated 2026-12-23.
   have a mapping that says every setting is by hand. Also built are the cores' facts (`reap-scan cores`), the folder table
   (`reap-scan folders import`) and the model probe (`reap-scan models`). The four target models' controller facts are
-  imported from the earlier probe; reap has probed the Nova's triggers.
+  imported from the earlier probe; reap has probed the Nova's triggers and read the RP5's screen.
 - **Writing them (14) is built for the file and by-hand routes.** reap writes keys for RetroArch, ES-DE, PPSSPP, Dolphin and
   Flycast; every setting of melonDS, WatermelonDS, hakuX and ARMSX2 is private, so by hand. The step also covers:
@@ -266,5 +266,5 @@ checked, and on which device.
     the app's own settings import, scripted taps over adb, or by hand; the middle two aren't built yet.
   - `reap-scan models` probes a model's controller: what each button sends, in each arrangement the
-    model offers.
+    model offers. It also reads the model's screens: each one's size as held, its panel and its refresh rates.
   - `reap-scan cores` reads each RetroArch core's `library_name` from its source, at the head of the
     branch the libretro buildbot builds it from. RetroArch names a core's own folder and files after it.
diff --git a/docs/topics/defaults.md b/docs/topics/defaults.md
index ba8c4cb..409e4bc 100644
--- a/docs/topics/defaults.md
+++ b/docs/topics/defaults.md
@@ -6,5 +6,5 @@ This is the data reap ships with. It forms tiers 1–3 of the waterfall
 The source of truth is `src/reap/data/defaults.yaml` (systems, apps, cores, settings, chipset
 families), `src/reap/data/profiles.yaml` (model profiles) and `src/reap/data/models/<profile>.json` (each
-model profile's controller facts). The tables below describe that data; if they disagree, the data
+model profile's controller and screen facts). The tables below describe that data; if they disagree, the data
 files win. Fix the table.
 
@@ -238,8 +238,8 @@ Open check 1 read every part number in this table from a device of each model on
 | pocket-dmg | model | its `ro.product.model` (in `profiles.yaml`) | none; marks it as a target model |
 
-Each target model's controller facts live in `src/reap/data/models/<profile>.json`, a generated file:
-`reap-scan models accept` writes it, and the four target models' files were imported from the earlier
-probe ([devices.md](devices.md#controllers), which tables them). reap attaches each file to its profile
-as `controller:` when it loads, so the resolved profile carries them there. Their fields are in
+Each target model's controller facts and screen facts live in `src/reap/data/models/<profile>.json`, a generated
+file: `reap-scan models accept` writes it. The four target models' controller facts were imported from the earlier
+probe ([devices.md](devices.md#controllers), which tables them). reap attaches each file's controller facts to its
+profile as `controller:` when it loads, so the resolved profile carries them there. Their fields are in
 [scanning.md](scanning.md#the-facts).
 
diff --git a/docs/topics/devices.md b/docs/topics/devices.md
index c782f1a..89742d7 100644
--- a/docs/topics/devices.md
+++ b/docs/topics/devices.md
@@ -37,10 +37,10 @@ To support another model:
    ([configuration.md](configuration.md#matching-a-device)), or contribute a built-in model profile.
 3. If its SoC part number is missing, add it to a chipset family.
-4. Probe its controller with `reap-scan models probe` ([scanning.md](scanning.md#the-model-probe)).
+4. Probe its controller and read its screens with `reap-scan models probe` ([scanning.md](scanning.md#the-model-probe)).
    - For a built-in model profile, `reap-scan models accept <profile>` stores the facts in
      `src/reap/data/models/<profile>.json`. No `controller:` goes into `profiles.yaml` by hand: one there
      beside a models file is refused.
-   - For a profile of your own in `config.yaml`, copy the session's `facts.json` (under `var/probes/`),
-     less its `format` and `profile`, into the profile's `controller:`
+   - For a profile of your own in `config.yaml`, copy the `controller` block of the session's `facts.json` (under
+     `var/probes/`) into the profile's `controller:`
      ([configuration.md](configuration.md#validation)).
 
@@ -89,9 +89,9 @@ left out on purpose: each one identifies a single unit, and nothing built-in use
 ## Controllers
 
-Each target model's controller facts are stored in `src/reap/data/models/<profile>.json`, and reap
-attaches them to the model's built-in profile as its `controller:` block when it loads
+Each target model's controller facts are the `controller` block of `src/reap/data/models/<profile>.json`, which reap
+attaches to the model's built-in profile as `controller:` when it loads
 ([defaults.md](defaults.md#model-profiles)). Their fields are in [scanning.md](scanning.md#the-facts).
 
-- **Imported:** all four files were imported from the earlier project's probe of one device of each model
+- **Imported:** all four models' controller facts, from the earlier project's probe of one device of each model
   (`retro-emulation-scripts/discovered/device_specs.yaml`). That file records no build fingerprint, so
   `probed.fingerprint` is `imported`, and `probed.date` is 2026-09-19, the date it gives for the Thor's
@@ -101,7 +101,7 @@ attaches them to the model's built-in profile as its `controller:` block when it
   pulled trigger. Every direction it did record agrees.
 - **Probed by reap:** the Nova's triggers, `--slots l2,r2` on 2026-10-20, which gave its file reap's own
-  fingerprint and date; the rest of its facts are the imported ones, which the probe's pre-checks confirmed
+  fingerprint and date; the rest of its controller facts are the imported ones, which the probe's pre-checks confirmed
   where they looked (the switch, both pads, the layout file, south). `reap-scan models probe` probes a model again
-  ([scanning.md](scanning.md#the-model-probe)), and `accept` replaces its file. The probe's record, every
+  ([scanning.md](scanning.md#the-model-probe)), and `accept` replaces its file's facts. The probe's record, every
   command's raw output beside the facts, stays under `var/probes/` in the maintainer's workspace
   ([scanning.md](scanning.md#the-files)); `var/` is never committed ([cli.md](cli.md#workspace)).
@@ -144,4 +144,13 @@ For each:
 - **`presentation`:** set where Android flags the screen for a second picture, as the Thor's lower one is.
 
+They're the `screen` block of the model's file, `src/reap/data/models/<profile>.json`
+([scanning.md](scanning.md#the-facts)), `null` until `reap-scan models probe --screen` has read a device of the
+model:
+
+| model | screen facts |
+|---|---|
+| Retroid Pocket 5 | read by reap: one screen, 1920x1080 as held, 60 Hz |
+| Retroid Pocket Nova, AYN Thor, AYANEO Pocket DMG | none yet |
+
 Density isn't kept: the RP5 reports dots per inch that would make its 5.5" panel 6.9". Nor are HDR types and brightness.
 
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index 4290c0a..28ae34b 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -11,5 +11,5 @@ current with `reap-scan`, usually an agent. Users never run `reap-scan`. What th
   says what else a scanner promises).
 - **`reap-scan cores`:** reads each RetroArch core's `library_name` from its source ([Cores](#cores)).
-- **`reap-scan models`:** probes a model's controller on a device you hold.
+- **`reap-scan models`:** probes a model's controller and reads its screens, on a device you hold.
 - **`reap-scan folders`:** imports each system's folder under the ROM folder from a library layout ([The folder
   table](#the-folder-table)).
@@ -618,9 +618,13 @@ Each app's exact rule is written with its scanner.
 ## The model probe
 
-A maintainer holding the device runs `reap-scan models probe` in their own terminal, because it asks for
-one press at a time. It records the model's controller facts, which `accept` stores in
-`data/models/<profile>.json`; reap attaches them to the model's built-in profile as its `controller:` block
-when it loads ([devices.md](devices.md#controllers)). The probe works on the one device adb lists, or the one
-whose connection id `-d` gives.
+A maintainer holding the device runs `reap-scan models probe` in their own terminal, because it asks for one press
+at a time. It records the model's controller facts and its screen facts, which `accept` stores in
+`data/models/<profile>.json` ([devices.md](devices.md#controllers)). The probe works on the one device adb lists,
+or the one whose connection id `-d` gives.
+
+Two options probe a part: `--slots l2,r2` presses only the slots named (step 5), and `--screen` reads only the
+screens (step 2), with nothing to press. Given together, both parts are probed. What isn't probed comes from that
+day's session, if there is one, or else from the stored facts; the probe says which. So a model's parts can be
+probed one after another on one day and accepted once.
 
 1. **Identity:** `getprop` gives the model (`ro.product.model`), `ro.build.fingerprint`, so a firmware update
@@ -628,5 +632,21 @@ whose connection id `-d` gives.
    A model with none is named by its model string, lower case with `-` between words (`Retroid Pocket 9` is
    `retroid-pocket-9`), and the probe warns that there's nothing to accept into.
-2. **The pad:**
+2. **The screens,** before anything is pressed, from `dumpsys display`:
+   - each `DisplayDeviceInfo` line gives a display's name, its modes' size and rates, its type and its flags. Each
+     logical display's `mOverrideDisplayInfo` line gives its name, its `displayId`, its size as held (`real 1920 x
+     1080`) and its rotation. The two are joined by name and listed in `displayId` order;
+   - only a built-in display (type `INTERNAL`) is recorded. Any other, such as a monitor or a screen mirror, is
+     left out with a warning;
+   - a rate is recorded to two places, and as a whole number where that is one: `60.000004` is `60`, `59.94` stays;
+   - the size as held is the one the device has when it's read, so the probe prints each screen with its rotation
+     (`Built-in Screen: 1920x1080 as held (rotation 1), panel 1080x1920, 60 Hz`), and warns of one that is taller
+     than it's wide, as a handheld turned upright gives. Turn it and probe with `--screen` the same day, which
+     keeps the presses;
+   - nothing is guessed. A built-in display whose modes differ in size, one that shares its name with another
+     display (stock Android gives every built-in screen the same one), a size as held that is missing or isn't the
+     panel's own two numbers (`wm size` changes it), a logical display with no display device of its name, and a
+     line that doesn't parse each stop a `--screen` probe. A full probe warns, leaves what's known of the screens
+     as it is, and goes on.
+3. **The pad:**
    - the pad is the node in `/proc/bus/input/devices` with a joystick (`jsN`) handler, or whose block in
      `dumpsys input` has a `Classes:` line naming `GAMEPAD` or `JOYSTICK` (Android 12 and later name the
@@ -637,9 +657,9 @@ whose connection id `-d` gives.
      probe reads with `cat`. A node `dumpsys input` has no block for, or names no key layout for, stops the
      probe.
-3. **The arrangement switch:**
-   - you say which arrangement the controller style is in now, `xbox` or `retro`; with stored facts whose
-     pads tell the two apart, the probe reads it off the pad instead;
-   - with stored facts that hold the switch, that's all: the probe sets the other arrangement itself, as in
-     step 4. Otherwise it has to find the key: it reads `settings list` for Android's system, secure and
+4. **The arrangement switch:**
+   - you say which arrangement the controller style is in now, `xbox` or `retro`. With `--slots`, the probe
+     reads it off the pad instead, where the pads in the facts it copies tell the two apart;
+   - with `--slots` those facts hold the switch, so that's all: the probe sets the other arrangement itself, as in
+     step 5. A full probe has to find the key: it reads `settings list` for Android's system, secure and
      global tables, asks you to set the controller style to the other arrangement and press Enter, and reads
      them again;
@@ -652,6 +672,6 @@ whose connection id `-d` gives.
 
    On a model with one arrangement you answer `n` instead of changing the style, and its one arrangement is
-   named `xbox`; stored facts with one arrangement skip the question.
-4. **Each slot, in each arrangement:**
+   named `xbox`; with `--slots`, facts with one arrangement skip the question.
+5. **Each slot, in each arrangement:**
    - the arrangement the device is in comes first, then the other, which the probe sets with
      `settings put`;
@@ -684,13 +704,13 @@ whose connection id `-d` gives.
 
    **`--slots l2,r2`** presses only the slots named, in each arrangement, and copies every other slot, the switch
-   and the faceplate from the stored facts, so one question (do the triggers send a key?) costs four presses, no
+   and the faceplate, so one question (do the triggers send a key?) costs four presses, no
    change of style by hand, and lands in `data/models/` through `accept` like any probe. It's refused when there
-   are no stored facts for the profile.
-5. **The faceplate:** you say where A is printed, east or south. reap can't read that, and by-hand
+   is no controller to copy them from.
+6. **The faceplate:** you say where A is printed, east or south. reap can't read that, and by-hand
    instructions need it.
-6. **Restore:** once the probe has set the switch, it puts back the arrangement the device was in, even when
+7. **Restore:** once the probe has set the switch, it puts back the arrangement the device was in, even when
    the probe stops part way. When that `settings put` fails (adb gone, say), the probe says the switch
    wasn't put back; if it had already stopped on an error, that first error is the one reported.
-7. **Write and compare:** the session is written under `var/probes/`, and compared with the stored facts.
+8. **Write and compare:** the session is written under `var/probes/`, and compared with the stored facts.
 
 Apart from the arrangement switch and the notification it posts and clears, the probe only reads.
@@ -702,23 +722,27 @@ Apart from the arrangement switch and the notification it posts and clears, the
 | `var/probes/<profile>-<date>/facts.json` | the facts the session recorded, in the form `data/models/` holds them |
 | `var/probes/<profile>-<date>/warnings.txt` | the session's warnings, one per line; empty when there are none |
-| `var/probes/<profile>-<date>/raw/` | the output of each command the probe reads, numbered in the order read and named for what it was (`03-dumpsys-input.txt`, `13-xbox-north.txt`); of the reads while it waits for the pad, the last; and each key layout file read, by its own name |
+| `var/probes/<profile>-<date>/raw/` | the output of each command the probe reads, numbered in the order read and named for what it was (`02-dumpsys-display.txt`, `14-xbox-north.txt`); of the reads while it waits for the pad, the last; and each key layout file read, by its own name |
 | `src/reap/data/models/<profile>.json` | the stored facts, written by `accept` |
 
-A second probe on the same day replaces that day's folder whole. A probe that stops on a refusal writes
-`raw/` only, under `var/probes/<profile>-<date>-refused/`, so the text it stopped on can be read; that day's
-session stays as it was, and the next refusal replaces the folder. A probe you stop (Ctrl-C, or Ctrl-D at a
-question) does the same under `var/probes/<profile>-<date>-aborted/`, so captures that went wrong can be
-read; it writes no `facts.json`, and the next stop replaces the folder. A Ctrl-C before the probe has read
-the model writes nothing.
+A second full probe on the same day replaces that day's folder whole. A probe of a part adds to it: its raw files
+are numbered on from the last, and its warnings follow the earlier ones. On a later day it starts from the stored
+facts, so accept a session the day it's made. A probe that stops on a refusal writes `raw/` only, under
+`var/probes/<profile>-<date>-refused/`, so the text it stopped on can be read; that day's session stays as it was,
+and the next refusal replaces the folder. A probe you stop (Ctrl-C, or Ctrl-D at a question) does the same under
+`var/probes/<profile>-<date>-aborted/`, so captures that went wrong can be read; it writes no `facts.json`, and
+the next stop replaces the folder. A Ctrl-C before the probe has read the model writes nothing.
 
-**The comparison** prints a line for each slot, pad field and switch field that differs, and for `labels`,
-`probed.model` and `probed.android`: `Changed arrangements.xbox.slots.r2: {axis: 22, sign: +} -> {key: 105,
-axis: 22, sign: +}`. A slot that is `null` on one side, an arrangement on one side, or a switch on one side
-is one New or Gone line. The date and the fingerprint aren't compared, since they change with every probe or
-firmware. With nothing stored yet, it says `accept` would store the facts. A model no built-in profile
+**The comparison** names each difference by its path in the file. In the controller it prints a line for each
+slot, pad field and switch field that differs, and for `labels`, `probed.model` and `probed.android`: `Changed
+controller.arrangements.xbox.slots.r2: {axis: 22, sign: +} -> {key: 105, axis: 22, sign: +}`. A slot that is
+`null` on one side, an arrangement on one side, a switch on one side, or the whole controller on one side is one
+New or Gone line. In the screens it prints a line for each field that differs, one for a screen on one side only
+(`New screen.screens.Built-in Screen: {held: [1920, 1080], panel: [1080, 1920], rates: [60]}`), and one when the
+same screens are in another order. The date and the fingerprint aren't compared, since they change with every
+probe or firmware. With nothing stored yet, it says `accept` would store the facts. A model no built-in profile
 matches isn't compared, even when the name it's given is a profile's (a model string `Thor` is named `thor`).
 
 **`reap-scan models accept <profile>`** copies the latest session's `facts.json`, by the date in the
-folder's name, into `data/models/<profile>.json`. It writes one slot per line in a fixed order, so the
+folder's name, into `data/models/<profile>.json`. It writes one slot and one screen per line in a fixed order, so the
 diff of an `accept` is exactly what changed. It refuses:
 
@@ -727,5 +751,5 @@ diff of an `accept` is exactly what changed. It refuses:
   leads to its profile's name (`rp-nova`);
 - a profile with no session under `var/probes/`;
-- a session whose facts are another profile's, or another model's: a `probed.model` other than the
+- a session whose facts are another profile's, or another model's: a block's `probed.model` other than the
   profile's `match.model`, as for that `Thor`;
 - a session whose `facts.json` isn't in the form the probe writes, or is missing.
@@ -740,4 +764,11 @@ to load one that isn't in the form `accept` writes) and closed: each field takes
 | `format` | the schema version, `1` | exact |
 | `profile` | the built-in model profile's name | a built-in profile of that name, and the file's own name |
+| `controller` | the controller facts (below); `null` until they've been probed | not both blocks `null` |
+| `screen` | the screen facts (below); `null` until they've been read | |
+
+`controller` ([devices.md](devices.md#controllers)):
+
+| field | holds | checked |
+|---|---|---|
 | `probed` | what the facts were probed on: the model string, `ro.build.fingerprint`, the Android version and the date | non-empty text; a whole number; `YYYY-MM-DD` |
 | `labels` | where the letters are printed: `nintendo` (A east) or `xbox` (A south) | one of the two |
@@ -745,4 +776,16 @@ to load one that isn't in the form `accept` writes) and closed: each field takes
 | `arrangements` | one for each of the switch's values, or one with no switch (the probe names it `xbox`), each with its `pad` (`name`, `vendor`, `product`, `descriptor`) and its 24 `slots` | `xbox` or `retro`; every slot, each `{key}` (a keycode), `{axis, sign}` (`+` or `-`), both, or `null` |
 
+`screen` ([devices.md](devices.md#screens)):
+
+| field | holds | checked |
+|---|---|---|
+| `probed` | as the controller's; the two blocks can be from different days | as the controller's |
+| `screens` | one for each built-in screen, in Android's display order | at least one; no name twice |
+| `screens[].name` | Android's name for it | non-empty text |
+| `screens[].held` | width and height as the handheld is held | two whole numbers |
+| `screens[].panel` | width and height of the panel's modes | two whole numbers; the same two as `held`, in either order |
+| `screens[].rates` | each mode's refresh rate | at least one, ascending, each once, to two decimal places at most |
+| `screens[].presentation` | `true` where Android flags the display for presentations; left out otherwise | true or false |
+
 ## The folder table
 
@@ -824,5 +867,5 @@ mapping wins, and the row is corrected from it. "Private" means adb can't write
 | `reap-scan cores accept CORE` | stores the `library_name` at the head of the core's branch in `data/cores/<CORE>.scan.json` |
 | `reap-scan folders import PATH [--frontend APP]` | stores each system's folder from the layout file at `PATH` in `data/folders.json`, checked against `APP`'s stored scan (`esde` by default) ([The folder table](#the-folder-table)) |
-| `reap-scan models probe [-d DEVICE] [--slots SLOT,…]` | probes a device's controller, one press at a time, writes the session under `var/probes/`, and compares it with the stored facts ([The model probe](#the-model-probe)); `--slots` presses only those and fills the rest from the stored facts |
+| `reap-scan models probe [-d DEVICE] [--slots SLOT,…] [--screen]` | reads a device's screens and probes its controller, one press at a time, writes the session under `var/probes/`, and compares it with the stored facts ([The model probe](#the-model-probe)); `--slots` presses only those, `--screen` reads only the screens, and the rest comes from that day's session or the stored facts |
 | `reap-scan models accept PROFILE` | stores the latest probe session's facts in `data/models/<PROFILE>.json`; `PROFILE` is a built-in model profile's name (`rp-nova`) |
 
@@ -845,5 +888,5 @@ number of keys, places and systems that `accept` would store.
 `reap-scan` exits 1 when anything is Broken, a scanner problem is open, a fetch fails, or a reviewed scan
 doesn't reproduce its stored scan. `reap-scan models probe` exits 1 when it can't finish (no device to probe,
-a refusal, adb failing, or you stopping it) or the stored facts can't be read; differences from them don't. `reap-scan models accept` exits
+a refusal, adb failing, or you stopping it) or the facts it copies or compares with can't be read; differences from them don't. `reap-scan models accept` exits
 1 when it refuses, and so does `reap-scan folders import`. A core's changed `library_name` isn't Broken, so it
 doesn't make `reap-scan cores scan` exit 1. Otherwise `reap-scan` exits 0.
diff --git a/tasks/backlog.md b/tasks/backlog.md
index 481e3fc..0817cec 100644
--- a/tasks/backlog.md
+++ b/tasks/backlog.md
@@ -160,4 +160,7 @@ the item, and where the detail is.
   24 cores' `libretro_core_options.h` (v2, v1 and `retro_variable` forms), filling `options` in `data/cores/`.
   (plans/2026-11-08-impl-09-design.md, decisions 1 and 3)
+- 2026-12-23 display plan 1 → the Nova, the Thor and the Pocket DMG, when at hand: `reap-scan models probe --screen`, then
+  `accept`; nothing to press. Their models files hold `"screen": null` until then, so nothing that depends on the screen is
+  worked out for them. (plans/2026-12-23-display-1-screen-facts.md)
 - 2026-10-20 probe-slots → the RP5 and the Thor, when at hand: `reap-scan models probe --slots l2,r2`. The Nova's
   triggers send a keycode (104/105) as well as the axis, probed 2026-10-20, so `hotkeys.fast_forward: r2` reaches
@@ -490,4 +493,9 @@ Recovered from the earlier runs' task files on 2026-10-17 (`tasks/2026-10-17-bac
   press, upper-case `0X`, CRLF, no ABS block) and a KEYBOARD-class gpio fixture with an empty KeyLayoutFile.
   (tasks/2026-10-19-impl-06-model-probe.md)
+- 2026-12-23 display plan 1's pre-flight: probe session minors: two models whose names shorten alike, probed on one day, share a
+  folder, so the second's session replaces the first's (neither takes the other's facts); stored facts that change after
+  that day's session are put back by its `accept`, which the comparison shows; a full probe whose screens can't be read keeps
+  that day's screen facts but not the `dumpsys display` text behind them; a key layout file isn't numbered, so a later read
+  replaces one that changed that day. (src/reap/scan/models.py)
 - 2026-10-19 impl-06: probe session minors: the poll's `>=` may stop on a transient dual listing; "which input node"
   re-asked at every pad read; one-sided changed keys say "nothing changed" and an `n` loses their warnings; Ctrl-C
````

- [x] **Step 2: The failing tests.** The models file's round trip takes over from the screens' own in Task 1. Apply:

````diff
diff --git a/tests/test_appdata.py b/tests/test_appdata.py
index f2c2551..3799ae5 100644
--- a/tests/test_appdata.py
+++ b/tests/test_appdata.py
@@ -52,19 +52,19 @@ from reap.appdata import (
     find_key,
     key_json,
-    load_controller,
     load_core,
     load_folders,
     load_mapping,
+    load_model,
     load_settings,
     load_stored,
+    model_from,
     place_item,
     place_json,
-    save_controller,
     save_core,
     save_folders,
+    save_model,
     save_reviewed,
     save_stored,
     screen_from,
-    screen_json,
     stored_rate,
     key_item,
@@ -1149,6 +1149,5 @@ def test_apps_loads_each_app_once_and_checks_its_mapping(tmp_path):
 
 
-NOVA = {  # the design view's example, abridged to one arrangement plus the switch
-    "format": 1, "profile": "rp-nova",
+NOVA_CONTROLLER = {  # a controller block, abridged: most slots send nothing
     "probed": {"model": "Retroid Pocket Nova", "fingerprint": "f", "android": 13, "date": "2026-09-19"},
     "labels": "nintendo",
@@ -1158,29 +1157,49 @@ NOVA = {  # the design view's example, abridged to one arrangement plus the swit
                      "retro": {"pad": {"name": "Retroid Pocket Controller", "vendor": "2022", "product": "3001", "descriptor": "e"},
                               "slots": {s: None for s in SLOTS}}}}
-NOVA_WITHOUT_FORMAT_AND_PROFILE = {k: v for k, v in NOVA.items() if k not in ("format", "profile")}  # a profile's block
+NOVA_SCREEN = {  # the size as held is made up: the Nova's capture doesn't hold it
+    "probed": {"model": "Retroid Pocket Nova", "fingerprint": "g", "android": 13, "date": "2026-12-23"},
+    "screens": [{"name": "Built-in Screen", "held": [1280, 960], "panel": [960, 1280], "rates": [60, 120]},
+                {"name": "Screen-2", "held": [1240, 1080], "panel": [1080, 1240], "rates": [59.94, 60], "presentation": True}]}
+NOVA = {"format": 1, "profile": "rp-nova", "controller": NOVA_CONTROLLER, "screen": NOVA_SCREEN}
 
 
-def test_a_controller_round_trips_through_its_json(tmp_path):
-    c = controller_from(NOVA)
-    assert c.arrangements["xbox"].slots["l2"] == Signal(key=104, axis=23, sign="+")
-    save_controller(tmp_path, c)
+def test_a_model_round_trips_through_its_json(tmp_path):
+    model = model_from(NOVA)
+    assert model.controller.arrangements["xbox"].slots["l2"] == Signal(key=104, axis=23, sign="+")
+    assert model.screen.screens[1] == Screen("Screen-2", (1240, 1080), (1080, 1240), (59.94, 60), presentation=True)
+    save_model(tmp_path, model)
     text = (tmp_path / "rp-nova.json").read_text(encoding="utf-8")
-    assert text.startswith('{\n  "format": 1,\n  "profile": "rp-nova",\n')
-    assert '        "south": {"key": 96},\n' in text and len(text.splitlines()) == 67  # one slot per line, both arrangements
-    assert load_controller(tmp_path, "rp-nova") == c and load_controller(tmp_path, "thor") is None
+    assert json.loads(text) == NOVA
+    assert text.startswith('{\n  "format": 1,\n  "profile": "rp-nova",\n  "controller": {\n    "probed": {')
+    assert '          "south": {"key": 96},\n' in text  # one slot per line, and one screen
+    assert '      {"name": "Built-in Screen", "held": [1280, 960], "panel": [960, 1280], "rates": [60, 120]},\n' in text
+    assert load_model(tmp_path, "rp-nova") == model and load_model(tmp_path, "thor") is None
+
+
+@pytest.mark.parametrize("block", ["controller", "screen"])
+def test_a_models_block_may_be_null_but_not_both(tmp_path, block):
+    model = model_from({**NOVA, block: None})
+    assert getattr(model, block) is None
+    save_model(tmp_path, model)
+    assert f'  "{block}": null' in (tmp_path / "rp-nova.json").read_text(encoding="utf-8").replace(",", "").splitlines()
+    assert load_model(tmp_path, "rp-nova") == model
+    with pytest.raises(ValueError, match="holds neither controller nor screen facts"):
+        model_from({**NOVA, "controller": None, "screen": None})
 
 
 @pytest.mark.parametrize("edit", [
     lambda text: text.replace('\n  "format": 1,', '\n    "format": 1,'),
-    lambda text: text.replace('"labels": "nintendo",\n  "switch"', '"switch"', 1).replace('\n  "arrangements"', '\n  "labels": "nintendo",\n  "arrangements"'),
-], ids=["format-line-re-indented", "labels-moved-after-switch"])
+    lambda text: text.replace('"labels": "nintendo",\n    "switch"', '"switch"', 1).replace('\n    "arrangements"', '\n    "labels": "nintendo",\n    "arrangements"'),
+    lambda text: text.replace('"held": [1280, 960], "panel": [960, 1280]', '"panel": [960, 1280], "held": [1280, 960]'),
+], ids=["format-line-re-indented", "labels-moved-after-switch", "held-moved-after-panel"])
 def test_a_hand_edited_models_file_is_refused(tmp_path, edit):
-    save_controller(tmp_path, controller_from(NOVA))
+    save_model(tmp_path, model_from(NOVA))
     path = tmp_path / "rp-nova.json"
-    edited = edit(path.read_text(encoding="utf-8"))
-    assert json.loads(edited) == NOVA  # the same facts, laid out differently
+    text = path.read_text(encoding="utf-8")
+    edited = edit(text)
+    assert edited != text and json.loads(edited) == NOVA  # the same facts, laid out differently
     path.write_text(edited, encoding="utf-8")
     with pytest.raises(ConfigError, match=r"rp-nova.json: not exactly what accept writes, so it was edited by hand; accept it again"):
-        load_controller(tmp_path, "rp-nova")
+        load_model(tmp_path, "rp-nova")
 
 
@@ -1189,33 +1208,11 @@ def test_a_hand_edited_models_file_is_refused(tmp_path, edit):
     ({"switch": None}, "arrangements: one arrangement without a switch, not xbox, retro"),
     ({"switch": {"table": "system", "key": "k", "values": {"xbox": "1"}}}, "switch: values names both arrangements"),
-    ({"arrangements": {"xbox": {"pad": NOVA["arrangements"]["xbox"]["pad"], "slots": {"south": {"key": 96}}}, "retro": NOVA["arrangements"]["retro"]}}, "arrangements.xbox.slots: missing north, east, west, "),
-    ({"arrangements": {**NOVA["arrangements"], "xbox": {**NOVA["arrangements"]["xbox"], "slots": {**NOVA["arrangements"]["xbox"]["slots"], "south": {"axis": 22}}}}}, "arrangements.xbox.slots.south: an axis needs a sign"),
-    ({"arrangements": {**NOVA["arrangements"], "xbox": {**NOVA["arrangements"]["xbox"], "slots": {**NOVA["arrangements"]["xbox"]["slots"], "south": {}}}}}, "arrangements.xbox.slots.south: a signal has a key, an axis or both"),
-    ({"format": 2}, "format 2 isn't 1; accept it again"),
+    ({"arrangements": {"xbox": {"pad": NOVA_CONTROLLER["arrangements"]["xbox"]["pad"], "slots": {"south": {"key": 96}}}, "retro": NOVA_CONTROLLER["arrangements"]["retro"]}}, "arrangements.xbox.slots: missing north, east, west, "),
+    ({"arrangements": {**NOVA_CONTROLLER["arrangements"], "xbox": {**NOVA_CONTROLLER["arrangements"]["xbox"], "slots": {**NOVA_CONTROLLER["arrangements"]["xbox"]["slots"], "south": {"axis": 22}}}}}, "arrangements.xbox.slots.south: an axis needs a sign"),
+    ({"arrangements": {**NOVA_CONTROLLER["arrangements"], "xbox": {**NOVA_CONTROLLER["arrangements"]["xbox"], "slots": {**NOVA_CONTROLLER["arrangements"]["xbox"]["slots"], "south": {}}}}}, "arrangements.xbox.slots.south: a signal has a key, an axis or both"),
 ])
 def test_a_malformed_controller_is_refused_with_its_reason(change, message):
     with pytest.raises(ValueError, match=re.escape(message)):
-        controller_from({**NOVA, **change})
-
-
-def test_an_unreadable_models_file_is_a_config_error_naming_it(tmp_path):
-    (tmp_path / "rp-nova.json").write_text('{"format": 1,', encoding="utf-8")
-    with pytest.raises(ConfigError, match=r"rp-nova.json: not readable JSON"):
-        load_controller(tmp_path, "rp-nova")
-    (tmp_path / "rp-nova.json").write_text(json.dumps({**NOVA, "labels": "sega"}), encoding="utf-8")
-    with pytest.raises(ConfigError, match=r"rp-nova.json: labels must be one of nintendo, xbox"):
-        load_controller(tmp_path, "rp-nova")
-
-
-NOVA_SCREEN = {  # the size as held is made up: the Nova's capture doesn't hold it
-    "probed": {"model": "Retroid Pocket Nova", "fingerprint": "g", "android": 13, "date": "2026-12-23"},
-    "screens": [{"name": "Built-in Screen", "held": [1280, 960], "panel": [960, 1280], "rates": [60, 120]},
-                {"name": "Screen-2", "held": [1240, 1080], "panel": [1080, 1240], "rates": [59.94, 60], "presentation": True}]}
-
-
-def test_screens_round_trip_through_their_json():
-    facts = screen_from(NOVA_SCREEN)
-    assert facts.screens[1] == Screen("Screen-2", (1240, 1080), (1080, 1240), (59.94, 60), presentation=True)
-    assert screen_json(facts) == NOVA_SCREEN
+        controller_from({**NOVA_CONTROLLER, **change}, profile="rp-nova")
 
 
@@ -1250,4 +1247,17 @@ def test_a_rate_is_stored_to_two_places_and_whole_where_it_is_one(given, stored)
 
 
+def test_an_unreadable_models_file_is_a_config_error_naming_it(tmp_path):
+    def refused(text):
+        (tmp_path / "rp-nova.json").write_text(text, encoding="utf-8")
+        with pytest.raises(ConfigError) as caught:
+            load_model(tmp_path, "rp-nova")
+        return str(caught.value)
+
+    assert "rp-nova.json: not readable JSON" in refused('{"format": 1,')
+    assert "rp-nova.json: controller: labels must be one of nintendo, xbox" in refused(json.dumps({**NOVA, "controller": {**NOVA_CONTROLLER, "labels": "sega"}}))
+    assert "rp-nova.json: screen: needs screens" in refused(json.dumps({**NOVA, "screen": {"probed": NOVA_SCREEN["probed"]}}))
+    assert "rp-nova.json: format 2 isn't 1; accept it again" in refused(json.dumps({**NOVA, "format": 2}))
+
+
 def test_folders_round_trip_and_refuse_a_hand_edit(tmp_path):
     f = Folders("esde", {"release": "v3.5.0"}, {"nintendo_snes": "snes", "sony_playstation": "psx"})
diff --git a/tests/test_armsx2_plan.py b/tests/test_armsx2_plan.py
index 2a30e82..0fb2c92 100644
--- a/tests/test_armsx2_plan.py
+++ b/tests/test_armsx2_plan.py
@@ -1,5 +1,5 @@
 """What `reap plan` lists for ARMSX2: every setting by hand, the ROM folder to pick, and where the rest goes."""
 
-from reap.appdata import data_dir, load_controller, load_mapping, load_stored
+from reap.appdata import data_dir, load_mapping, load_model, load_stored
 from reap.settings.wanted import SWAP
 from tests.test_settings_step import TREE, bench, install, nova_device, planned
@@ -77,5 +77,5 @@ def test_the_layout_texts_follow_the_default_binds_and_the_swap(tmp_path):
     apps = data_dir() / "apps"
     defaults = {key.label: key.default for key in load_stored(apps, "armsx2").facts.keys if key.key[0].startswith("pad.map.")}
-    slots = load_controller(data_dir() / "models", "rp5").arrangements["xbox"].slots
+    slots = load_model(data_dir() / "models", "rp5").controller.arrangements["xbox"].slots
     position = {str(slots[name].key): name for name in ("south", "east", "west", "north")}
     places = [(name, position[defaults[name]]) for name in ("Cross", "Circle", "Square", "Triangle")]
diff --git a/tests/test_builtin_data.py b/tests/test_builtin_data.py
index 0ea62b8..168834c 100644
--- a/tests/test_builtin_data.py
+++ b/tests/test_builtin_data.py
@@ -5,8 +5,8 @@ import pytest
 import yaml
 
-from reap.appdata import controller_from, data_dir, dump_controller, save_controller
+from reap.appdata import data_dir, dump_model, model_from, save_model
 from reap.config.builtin import load_builtin, system_ids
 from reap.errors import ConfigError
-from tests.test_appdata import NOVA, NOVA_WITHOUT_FORMAT_AND_PROFILE
+from tests.test_appdata import NOVA, NOVA_CONTROLLER
 
 SYSTEM_IDS = {
@@ -160,14 +160,19 @@ def shipped_data(tmp_path):
 def test_a_models_file_attaches_to_its_profile(tmp_path):
     data = shipped_data(tmp_path)
-    save_controller(data / "models", controller_from(NOVA))
+    save_model(data / "models", model_from(NOVA))
     nova = next(p for p in load_builtin(data).profiles if p["name"] == "rp-nova")
-    assert nova["controller"]["switch"]["key"] == "flip_button_layout"
-    assert "format" not in nova["controller"] and "profile" not in nova["controller"]
-    assert controller_from(nova["controller"], profile="rp-nova") == controller_from(NOVA)
+    assert nova["controller"] == NOVA_CONTROLLER
+
+
+def test_a_models_block_that_is_null_isnt_attached(tmp_path):
+    data = shipped_data(tmp_path)
+    save_model(data / "models", model_from({**NOVA, "controller": None}))
+    nova = next(p for p in load_builtin(data).profiles if p["name"] == "rp-nova")
+    assert "controller" not in nova
 
 
 def test_a_models_file_for_no_profile_is_refused(tmp_path):
     data = shipped_data(tmp_path)
-    save_controller(data / "models", controller_from({**NOVA, "profile": "rp-nine"}))
+    save_model(data / "models", model_from({**NOVA, "profile": "rp-nine"}))
     with pytest.raises(ConfigError, match="models/rp-nine.json: no built-in profile named rp-nine"):
         load_builtin(data)
@@ -177,7 +182,7 @@ def test_a_profiles_yaml_controller_beside_a_models_file_is_refused(tmp_path):
     data = shipped_data(tmp_path)
     profiles = yaml.safe_load((data / "profiles.yaml").read_text(encoding="utf-8"))
-    next(p for p in profiles["profiles"] if p["name"] == "rp-nova")["controller"] = NOVA_WITHOUT_FORMAT_AND_PROFILE
+    next(p for p in profiles["profiles"] if p["name"] == "rp-nova")["controller"] = NOVA_CONTROLLER
     (data / "profiles.yaml").write_text(yaml.safe_dump(profiles), encoding="utf-8")
-    save_controller(data / "models", controller_from(NOVA))
+    save_model(data / "models", model_from(NOVA))
     with pytest.raises(ConfigError, match=re.escape("built-in profiles.yaml: rp-nova's controller facts live in models/rp-nova.json")):
         load_builtin(data)
@@ -186,5 +191,5 @@ def test_a_profiles_yaml_controller_beside_a_models_file_is_refused(tmp_path):
 def test_a_models_file_named_for_another_profile_is_refused(tmp_path):
     data = shipped_data(tmp_path)
-    (data / "models" / "thor.json").write_text(dump_controller(controller_from(NOVA)), encoding="utf-8")
+    (data / "models" / "thor.json").write_text(dump_model(model_from(NOVA)), encoding="utf-8")
     with pytest.raises(ConfigError, match="models/thor.json: it is rp-nova's, not thor's"):
         load_builtin(data)
diff --git a/tests/test_config_show.py b/tests/test_config_show.py
index 215b76b..63cfad0 100644
--- a/tests/test_config_show.py
+++ b/tests/test_config_show.py
@@ -5,5 +5,5 @@ from reap.config.resolve import Resolved
 from reap.config.show import render
 from tests.fakes import FakeAdb, FakeDevice
-from tests.test_appdata import NOVA_WITHOUT_FORMAT_AND_PROFILE
+from tests.test_appdata import NOVA_CONTROLLER
 
 
@@ -73,5 +73,5 @@ def test_config_show_masks_the_shipped_secret_keys(tmp_path):
 
 def test_config_show_lists_controller_as_one_row():
-    resolved = Resolved(values={"controller": NOVA_WITHOUT_FORMAT_AND_PROFILE, "pack": {"version": "latest"}},
+    resolved = Resolved(values={"controller": NOVA_CONTROLLER, "pack": {"version": "latest"}},
                         sources={("controller",): 'built-in model profile "rp-nova"', ("pack", "version"): "built-in defaults"},
                         family=None, layers=())
diff --git a/tests/test_resolve.py b/tests/test_resolve.py
index 73e5ae0..425b86e 100644
--- a/tests/test_resolve.py
+++ b/tests/test_resolve.py
@@ -7,5 +7,5 @@ from reap.config.settings import effective
 from reap.device.facts import DeviceFacts
 from reap.errors import ConfigError
-from tests.test_appdata import NOVA_WITHOUT_FORMAT_AND_PROFILE
+from tests.test_appdata import NOVA_CONTROLLER
 
 
@@ -170,6 +170,6 @@ def test_effective_settings_go_system_core_app_then_shared():
 
 def test_a_user_profiles_controller_replaces_the_models_whole():
-    nova = Builtin(BUILTIN.defaults, [{"name": "thor", "match": {"model": "TestThor"}, "controller": NOVA_WITHOUT_FORMAT_AND_PROFILE}])
-    one = {**NOVA_WITHOUT_FORMAT_AND_PROFILE, "switch": None, "arrangements": {"xbox": NOVA_WITHOUT_FORMAT_AND_PROFILE["arrangements"]["xbox"]}}
+    nova = Builtin(BUILTIN.defaults, [{"name": "thor", "match": {"model": "TestThor"}, "controller": NOVA_CONTROLLER}])
+    one = {**NOVA_CONTROLLER, "switch": None, "arrangements": {"xbox": NOVA_CONTROLLER["arrangements"]["xbox"]}}
     resolved = resolve(nova, {"profiles": [{"name": "mine", "match": {"serial": "SERIAL1"}, "controller": one}]}, thor())
     assert resolved.values["controller"] == one
@@ -177,3 +177,3 @@ def test_a_user_profiles_controller_replaces_the_models_whole():
     assert [path for path in resolved.sources if path[0] == "controller"] == [("controller",)]
     controller_from(resolved.values["controller"], profile="mine")  # still a whole, valid block
-    assert resolve(nova, {}, thor()).values["controller"] == NOVA_WITHOUT_FORMAT_AND_PROFILE
+    assert resolve(nova, {}, thor()).values["controller"] == NOVA_CONTROLLER
diff --git a/tests/test_scan_cli.py b/tests/test_scan_cli.py
index 00061b8..7ed6979 100644
--- a/tests/test_scan_cli.py
+++ b/tests/test_scan_cli.py
@@ -4,10 +4,11 @@ import re
 import shutil
 import types
+from dataclasses import replace
 
 import pytest
 
 from reap.appdata import (
-    Alternative, Build, Facts, Place, Reviewed, Scan, Key, Source, StoredScan, System, data_dir, load_controller, load_core, load_folders,
-    load_mapping, load_stored, place_item, key_item, save_stored,
+    Alternative, Build, Facts, Place, Reviewed, Scan, Key, Source, StoredScan, System, data_dir, dump_model, load_core, load_folders,
+    load_mapping, load_model, load_stored, place_item, key_item, save_model, save_stored,
 )
 from reap.errors import ScanError
@@ -17,5 +18,6 @@ from reap.scan.cores import Spec
 from reap.scan.release import highest_tag
 from tests.fakes import FakeAdb, FakeDevice
-from tests.test_scan_models import NOVA_DUMPSYS, NOVA_PRESSES, RETRO_CAPTURES, XBOX_CAPTURES, Nova, answers
+from tests.test_scan_display import NOVA_DISPLAY
+from tests.test_scan_models import NOVA_DUMPSYS, NOVA_PRESSES, RETRO_CAPTURES, XBOX_CAPTURES, Nova, answers, press
 
 URL = "https://example.invalid/app.git"
@@ -308,6 +310,6 @@ def test_models_accept_stores_the_latest_session(tmp_path, no_waiting):
     code, out, err = run_models(tmp_path, "accept", "rp-nova")
     assert (code, err) == (0, "")
-    session = load_controller(probes(tmp_path) / "rp-nova-2026-10-19", "facts")
-    assert load_controller(tmp_path / "data" / "models", "rp-nova") == session
+    session = load_model(probes(tmp_path) / "rp-nova-2026-10-19", "facts")
+    assert load_model(tmp_path / "data" / "models", "rp-nova") == session
     assert f"rp-nova: accepted {probes(tmp_path) / 'rp-nova-2026-10-19'}/facts.json" in out
     code, out, _err = run_models(tmp_path, "probe")
@@ -336,5 +338,5 @@ def test_models_accept_refuses_a_session_file_edited_by_hand(tmp_path, no_waitin
     code, _out, err = run_models(tmp_path, "accept", "rp-nova")
     assert code == 1
-    assert f"{facts} isn't what the probe wrote; probe again (not exactly what accept writes, so it was edited by hand)" in err
+    assert f"{facts} isn't what the probe wrote; delete it and probe again (not exactly what accept writes, so it was edited by hand)" in err
     assert "accept it again" not in err
     facts.unlink()
@@ -378,5 +380,5 @@ def test_models_accept_takes_a_profile_name_and_lists_them_for_a_model_string(tm
 def test_a_refused_probe_writes_what_it_read_beside_that_days_session(tmp_path, no_waiting):
     run_models(tmp_path, "probe")
-    good = load_controller(probes(tmp_path) / "rp-nova-2026-10-19", "facts")
+    good = load_model(probes(tmp_path) / "rp-nova-2026-10-19", "facts")
     code, _out, err = run_models(tmp_path, "probe", nova=Nova([], dumpsys=NOVA_DUMPSYS))
     refused = probes(tmp_path) / "rp-nova-2026-10-19-refused"
@@ -384,8 +386,8 @@ def test_a_refused_probe_writes_what_it_read_beside_that_days_session(tmp_path,
     assert f"reap-scan: error: dumpsys input has no block for /dev/input/event6; what it read is in {refused / 'raw'}" in err
     assert sorted(p.name for p in refused.iterdir()) == ["raw"]
-    assert sorted(p.name for p in (refused / "raw").iterdir()) == ["01-getprop.txt", "02-input-devices.txt", "03-dumpsys-input.txt"]
+    assert sorted(p.name for p in (refused / "raw").iterdir()) == ["01-getprop.txt", "02-dumpsys-display.txt", "03-input-devices.txt", "04-dumpsys-input.txt"]
     code, _out, err = run_models(tmp_path, "accept", "rp-nova")
     assert (code, err) == (0, "")
-    assert load_controller(tmp_path / "data" / "models", "rp-nova") == good
+    assert load_model(tmp_path / "data" / "models", "rp-nova") == good
 
 
@@ -399,5 +401,5 @@ def test_an_abort_mid_probe_restores_the_switch_and_keeps_what_it_read(tmp_path,
     assert f"reap-scan: the probe was stopped; what it read is in {aborted / 'raw'}\n" in err
     assert sorted(p.name for p in probes(tmp_path).iterdir()) == ["rp-nova-2026-10-19-aborted"]
-    assert sorted(p.name for p in aborted.iterdir()) == ["raw"] and (aborted / "raw" / "36-xbox-right_stick_right.txt").exists()
+    assert sorted(p.name for p in aborted.iterdir()) == ["raw"] and (aborted / "raw" / "37-xbox-right_stick_right.txt").exists()
     code, _out, err = run_models(tmp_path, "accept", "rp-nova")
     assert code == 1 and f"no probe session for rp-nova under {probes(tmp_path)}" in err
@@ -429,5 +431,5 @@ def test_models_probe_picks_a_device_with_d(tmp_path, no_waiting):
 def test_models_probe_slots_presses_only_those_and_needs_stored_facts(tmp_path, no_waiting):
     code, _out, err = run_models(tmp_path, "probe", "--slots", "l2,r2")
-    assert code == 1 and "--slots needs stored facts to fill the other slots from, and there are none for rp-nova" in err
+    assert code == 1 and "--slots needs the other slots from today's session or the stored facts, and neither has them for Retroid Pocket Nova" in err
     run_models(tmp_path, "probe")
     run_models(tmp_path, "accept", "rp-nova")
@@ -436,5 +438,5 @@ def test_models_probe_slots_presses_only_those_and_needs_stored_facts(tmp_path,
     code, out, err = run_models(tmp_path, "probe", "--slots", "l2,r2", nova=nova)
     assert (code, err) == (0, "")
-    assert "Changed arrangements.xbox.slots.r2: {axis: 22, sign: +} -> {key: 105, axis: 22, sign: +}" in out
+    assert "Changed controller.arrangements.xbox.slots.r2: {axis: 22, sign: +} -> {key: 105, axis: 22, sign: +}" in out
     assert len(nova.dev.streams) == 4
     code, _out, err = run_models(tmp_path, "probe", "--slots", "r2,r9")
@@ -442,4 +444,50 @@ def test_models_probe_slots_presses_only_those_and_needs_stored_facts(tmp_path,
 
 
+def test_models_probe_screen_then_accept_changes_only_the_screen(tmp_path, no_waiting):
+    models_dir = tmp_path / "data" / "models"
+    run_models(tmp_path, "probe")
+    run_models(tmp_path, "accept", "rp-nova")
+    before = load_model(models_dir, "rp-nova")
+    save_model(models_dir, replace(before, screen=None))
+    nova = Nova([])
+    code, out, err = run_models(tmp_path, "probe", "--screen", nova=nova)
+    assert (code, err) == (0, "") and nova.dev.commands == ["getprop", "dumpsys display"]
+    assert out.splitlines()[-1] == "New screen.screens.Built-in Screen: {held: [1280, 960], panel: [960, 1280], rates: [60, 120]}"
+    code, _out, err = run_models(tmp_path, "accept", "rp-nova")
+    assert (code, err) == (0, "") and load_model(models_dir, "rp-nova") == before
+
+
+def test_a_probe_of_a_part_goes_on_with_that_days_session(tmp_path, no_waiting):
+    # a model's first full probe, with one press wrong and the handheld upright: both are put right with nothing pressed twice
+    upright = NOVA_DISPLAY.replace("real 1280 x 960", "real 960 x 1280").replace("rotation 3,", "rotation 0,")
+    run_models(tmp_path, "probe", nova=Nova([press(999), *XBOX_CAPTURES[1:], *RETRO_CAPTURES], display=upright))
+    folder = probes(tmp_path) / "rp-nova-2026-10-19"
+    first, raw = load_model(folder, "facts"), {path.name for path in (folder / "raw").iterdir()}
+    warned = (folder / "warnings.txt").read_text(encoding="utf-8")
+    last = max(int(name[:2]) for name in raw if name[:2].isdigit())
+    code, out, err = run_models(tmp_path, "probe", "--screen", nova=Nova([]))
+    assert (code, err) == (0, "") and "warning" not in out  # the first probe's aren't this one's
+    assert out.startswith("what isn't probed comes from today's session\n")
+    assert {path.name for path in (folder / "raw").iterdir()} == raw | {f"{last + 1}-getprop.txt", f"{last + 2}-dumpsys-display.txt"}
+    assert len(warned.splitlines()) == 2 and (folder / "warnings.txt").read_text(encoding="utf-8") == warned
+    run_models(tmp_path, "probe", "--slots", "north", nova=Nova([NOVA_PRESSES["north"]] * 2))
+    run_models(tmp_path, "accept", "rp-nova")
+    stored = load_model(tmp_path / "data" / "models", "rp-nova")
+    assert stored.screen.screens[0].held == (1280, 960)
+    for name, arrangement in stored.controller.arrangements.items():
+        assert arrangement.slots["north"] is not None
+        assert {**arrangement.slots, "north": None} == {**first.controller.arrangements[name].slots, "north": None}
+
+
+def test_models_accept_refuses_a_session_whose_blocks_are_two_models(tmp_path, no_waiting):
+    run_models(tmp_path, "probe")
+    folder = probes(tmp_path) / "rp-nova-2026-10-19"
+    facts = load_model(folder, "facts")
+    other = replace(facts, screen=replace(facts.screen, probed=replace(facts.screen.probed, model="AYN Thor")))
+    (folder / "facts.json").write_text(dump_model(other), encoding="utf-8")
+    code, _out, err = run_models(tmp_path, "accept", "rp-nova")
+    assert code == 1 and "facts.json is for model AYN Thor, not rp-nova's Retroid Pocket Nova" in err
+
+
 # --- reap-scan folders ---------------------------------------------------------------------------------
 
diff --git a/tests/test_scan_models.py b/tests/test_scan_models.py
index 643de23..2987ff0 100644
--- a/tests/test_scan_models.py
+++ b/tests/test_scan_models.py
@@ -5,5 +5,5 @@ from dataclasses import replace
 import pytest
 
-from reap.appdata import ARRANGEMENTS, SLOTS, Arrangement, Controller, Pad, Probed, Signal, Switch, controller_from, load_controller
+from reap.appdata import ARRANGEMENTS, SLOTS, Arrangement, Controller, Pad, Probed, Screen, ScreenFacts, Signal, StoredModel, Switch, load_model, model_from, save_model
 from reap.errors import DeviceError
 from reap.scan import models
@@ -17,8 +17,10 @@ from reap.scan.models import (
     InputNode,
     KeyLayout,
+    Known,
     Refused,
     Session,
     choose_device,
-    compare_controller,
+    compare_model,
+    known_facts,
     latest_session,
     parse_abs_ranges,
@@ -36,5 +38,6 @@ from reap.scan.models import (
 )
 from tests.fakes import FakeAdb, FakeDevice, device_props
-from tests.test_appdata import NOVA
+from tests.test_appdata import NOVA, NOVA_SCREEN
+from tests.test_scan_display import NOVA_DISPLAY, THOR_DISPLAY
 
 NOVA_DEVICES = """\
@@ -331,4 +334,6 @@ PROFILES = [{"name": "thor", "match": {"model": "AYN Thor"}}, {"name": "rp-nova"
 NOVA_PROPS = {"ro.product.model": "Retroid Pocket Nova", "ro.build.fingerprint": "Retroid/nova/nova:13/TKQ1/2026091:user/release-keys", "ro.build.version.release": "13"}
 
+NOTHING_TO_COPY = "^--slots needs the other slots from today's session or the stored facts, and neither has them for Retroid Pocket Nova$"
+
 RETRO_DEVICES = NOVA_DEVICES.replace("Xbox Wireless Controller", "Retroid Pocket Controller").replace("Product=3002", "Product=3001").replace("event5", "event6")
 GPIO_ONLY = NOVA_DEVICES[NOVA_DEVICES.index("I: Bus=0019") :]
@@ -427,5 +432,5 @@ class Nova:
     flags, as Android did before 12. A capture that is an exception is raised, as adb dropping would."""
 
-    def __init__(self, captures, *, start="0", also=None, extra_node="", dumpsys=None, model="Retroid Pocket Nova", js=True, classes=True, dumpsys_lag=0, follows=("flip", "put")):
+    def __init__(self, captures, *, start="0", also=None, extra_node="", dumpsys=None, model="Retroid Pocket Nova", js=True, classes=True, dumpsys_lag=0, follows=("flip", "put"), display=NOVA_DISPLAY):
         self.tables = {
             "system": {"flip_button_layout": start, "screen_brightness": "102"},
@@ -442,4 +447,5 @@ class Nova:
         self.dev = FakeDevice(props=device_props(**{**NOVA_PROPS, "ro.product.model": model}))
         self.dev.on("cat /proc/bus/input/devices", lambda c: self.stale.pop(0) if self.stale else self._listed())
+        self.dev.on("dumpsys display", lambda c: display)
         self.dev.on("dumpsys input", lambda c: self.stale_dumpsys.pop(0) if self.stale_dumpsys else self._dumpsys())
         self.dev.on("cat /vendor/usr/keylayout/", lambda c: LAYOUTS[c.rsplit("/", 1)[1]])
@@ -510,4 +516,9 @@ def answers(nova, more=None):
 
 
+def known(facts):
+    """A probe of a part's `known_for`: the stored facts, whatever the model."""
+    return lambda profile, model: Known(facts)
+
+
 @pytest.fixture(autouse=True)
 def no_waiting(monkeypatch):
@@ -520,5 +531,5 @@ def test_a_probe_session_records_both_arrangements_and_restores_the_switch():
     out = io.StringIO()
     session = probe(nova.dev, ask, out, PROFILES, "2026-10-19")
-    c = session.controller
+    c = session.facts.controller
     assert c.profile == "rp-nova" and c.labels == "nintendo"
     assert c.probed == Probed("Retroid Pocket Nova", NOVA_PROPS["ro.build.fingerprint"], 13, "2026-10-19")
@@ -537,6 +548,8 @@ def test_a_probe_session_records_both_arrangements_and_restores_the_switch():
     assert all(record[2] - record[1] <= 1 for record in nova.dev.streams)  # each stream closes at the release, before its SYN line
     assert nova.dev.commands.count("pkill -x getevent") == 48 and nova.dev.commands.count("cmd notification cancel reap-probe") == 1
-    assert "02-input-devices.txt" in session.raw and "Vendor_2022_Product_3002.kl" in session.raw
-    assert {"01-getprop.txt", "Vendor_2022_Product_3001.kl", "10-xbox-input-devices.txt", "13-xbox-north.txt"} <= set(session.raw)
+    assert session.facts.screen == ScreenFacts(c.probed, (Screen("Built-in Screen", (1280, 960), (960, 1280), (60, 120)),))
+    assert session.raw["02-dumpsys-display.txt"] == NOVA_DISPLAY and nova.dev.commands[1] == "dumpsys display"  # before any press
+    assert "03-input-devices.txt" in session.raw and "Vendor_2022_Product_3002.kl" in session.raw
+    assert {"01-getprop.txt", "Vendor_2022_Product_3001.kl", "11-xbox-input-devices.txt", "14-xbox-north.txt"} <= set(session.raw)
     assert len([name for name in session.raw if re.fullmatch(r"\d\d-(xbox|retro)-(" + "|".join(SLOTS) + r")\.txt", name)]) == 48
     assert ask.prompts.count("nothing? [y/n]") == 1 and session.warnings == []
@@ -555,5 +568,5 @@ def test_a_flip_that_changed_nothing_is_asked_again():
     session = probe(nova.dev, ask, io.StringIO(), PROFILES, "2026-10-19")
     assert [p for p in ask.prompts if "set the controller style" in p] == [SET, "nothing changed; " + SET]
-    assert session.controller.switch == Switch("system", "flip_button_layout", {"xbox": "1", "retro": "0"})
+    assert session.facts.controller.switch == Switch("system", "flip_button_layout", {"xbox": "1", "retro": "0"})
 
 
@@ -561,5 +574,5 @@ def test_a_model_with_one_arrangement_has_no_switch():
     nova = Nova(XBOX_CAPTURES, start="1")
     ask = answers(nova, {"set the controller style": "n"})
-    c = probe(nova.dev, ask, io.StringIO(), PROFILES, "2026-10-19").controller
+    c = probe(nova.dev, ask, io.StringIO(), PROFILES, "2026-10-19").facts.controller
     assert c.switch is None and list(c.arrangements) == ["xbox"]
     assert c.arrangements["xbox"].pad.name == "Xbox Wireless Controller" and c.arrangements["xbox"].slots["south"] == Signal(key=96)
@@ -577,5 +590,5 @@ def test_a_flip_that_changed_two_keys_asks_which():
     assert "which key is the switch? [1-2]" in ask.prompts
     assert "  1. system flip_button_layout: 0 -> 1\n  2. global boot_count: 7 -> 8\n" in out.getvalue()
-    assert session.controller.switch == Switch("system", "flip_button_layout", {"xbox": "1", "retro": "0"})
+    assert session.facts.controller.switch == Switch("system", "flip_button_layout", {"xbox": "1", "retro": "0"})
     assert session.warnings == ["secure flip_hint_shown is set only after the change, so it can't be the switch"]
 
@@ -585,5 +598,5 @@ def test_several_input_nodes_are_chosen_by_asking():
     out = io.StringIO()
     ask = answers(nova, {"which input node is the pad? [1-2]": "2"})
-    c = probe(nova.dev, ask, out, PROFILES, "2026-10-19").controller
+    c = probe(nova.dev, ask, out, PROFILES, "2026-10-19").facts.controller
     assert ask.prompts.count("which input node is the pad? [1-2]") == 3  # the first read, and after each change
     assert "  1. Retroid Gamepad Helper (1d79:0201)\n  2. Retroid Pocket Controller (2022:3001)\n" in out.getvalue()
@@ -597,7 +610,7 @@ def test_an_empty_capture_says_so_and_answered_n_is_captured_again():
     ask = answers(nova, {"set the controller style": "n", "nothing?": "n"})
     session = probe(nova.dev, ask, out, PROFILES, "2026-10-19")
-    assert session.controller.arrangements["xbox"].slots["north"] == Signal(key=100)
+    assert session.facts.controller.arrangements["xbox"].slots["north"] == Signal(key=100)
     assert out.getvalue().count("press north (top face button)\n") == 2 and ask.prompts.count("nothing? [y/n]") == 1
-    assert [name for name in session.raw if name.endswith("-xbox-north.txt")] == ["08-xbox-north.txt", "09-xbox-north.txt"]
+    assert [name for name in session.raw if name.endswith("-xbox-north.txt")] == ["09-xbox-north.txt", "10-xbox-north.txt"]
     assert "saw nothing\npress north (top face button)\n  north: {key: 100}\n" in out.getvalue() and "the capture printed" not in out.getvalue()
 
@@ -620,5 +633,5 @@ def test_a_capture_with_events_but_no_signal_asks_and_says_what_it_saw():
     out = io.StringIO()
     ask = answers(nova, {"set the controller style": "n", "nothing?": "n"})
-    c = probe(nova.dev, ask, out, PROFILES, "2026-10-19").controller
+    c = probe(nova.dev, ask, out, PROFILES, "2026-10-19").facts.controller
     assert (c.arrangements["xbox"].slots["north"], c.arrangements["xbox"].slots["south"]) == (Signal(key=100), Signal(key=96))
     assert ask.prompts.count("nothing? [y/n]") == 2
@@ -629,5 +642,5 @@ def test_with_no_js_handler_the_pad_is_the_node_dumpsys_input_calls_a_gamepad():
     nova = Nova(XBOX_CAPTURES + RETRO_CAPTURES, js=False, extra_node=HELPER_NODE)  # the helper has no dumpsys block
     ask = answers(nova)
-    c = probe(nova.dev, ask, io.StringIO(), PROFILES, "2026-10-19").controller
+    c = probe(nova.dev, ask, io.StringIO(), PROFILES, "2026-10-19").facts.controller
     assert not any(p.startswith("which input node") for p in ask.prompts)
     assert (c.arrangements["xbox"].pad.name, c.arrangements["retro"].pad.name) == ("Xbox Wireless Controller", "Retroid Pocket Controller")
@@ -638,5 +651,5 @@ def test_with_neither_rule_every_node_with_a_vendor_is_listed_and_the_answer_tak
     out = io.StringIO()
     ask = answers(nova, {"which input node is the pad? [1-2]": "1"})
-    c = probe(nova.dev, ask, out, PROFILES, "2026-10-19").controller
+    c = probe(nova.dev, ask, out, PROFILES, "2026-10-19").facts.controller
     assert ask.prompts.count("which input node is the pad? [1-2]") == 3
     heading = "no node has a jsN handler or a GAMEPAD or JOYSTICK class in dumpsys input; the nodes with a vendor:\n"
@@ -650,8 +663,9 @@ def test_no_node_with_a_vendor_is_refused():
     dev = FakeDevice(props=device_props(**NOVA_PROPS))
     dev.on("cat /proc/bus/input/devices", lambda c: UINPUT_NODE)
+    dev.on("dumpsys display", lambda c: NOVA_DISPLAY)
     dev.on("dumpsys input", lambda c: NOVA_DUMPSYS)
     with pytest.raises(Refused, match=r"^no input node in /proc/bus/input/devices has a vendor$") as refused:
         probe(dev, Ask({}), io.StringIO(), PROFILES, "2026-10-19")
-    assert set(refused.value.raw) == {"01-getprop.txt", "02-input-devices.txt", "03-dumpsys-input.txt"}
+    assert set(refused.value.raw) == {"01-getprop.txt", "02-dumpsys-display.txt", "03-input-devices.txt", "04-dumpsys-input.txt"}
 
 
@@ -659,8 +673,8 @@ def test_after_a_change_the_pad_read_waits_for_dumpsys_input_to_catch_up():
     nova = Nova(XBOX_CAPTURES + RETRO_CAPTURES, dumpsys_lag=2)
     session = probe(nova.dev, answers(nova), io.StringIO(), PROFILES, "2026-10-19")
-    assert session.controller.arrangements["retro"].pad.descriptor == "dc75afea6a3b2f2a3a5a8b4c0c2e1f3d4e5f6a7b"
+    assert session.facts.controller.arrangements["retro"].pad.descriptor == "dc75afea6a3b2f2a3a5a8b4c0c2e1f3d4e5f6a7b"
     assert nova.dev.commands.count("dumpsys input") == 1 + 3 + 3  # the first read, then each change's two lagging reads and one more
     kept = [name for name in session.raw if name.endswith("dumpsys-input.txt")]  # of the reads it waited through, the last
-    assert kept == ["03-dumpsys-input.txt", "11-xbox-dumpsys-input.txt", "38-retro-dumpsys-input.txt"]
+    assert kept == ["04-dumpsys-input.txt", "12-xbox-dumpsys-input.txt", "39-retro-dumpsys-input.txt"]
     assert "Path: /dev/input/event5" in session.raw[kept[1]] and "Path: /dev/input/event6" in session.raw[kept[2]]
 
@@ -682,5 +696,5 @@ def test_a_put_that_doesnt_move_the_pad_after_the_flip_did_is_warned():
     assert session.warnings == [warning]
     assert f"warning: {warning}\nretro: Xbox Wireless Controller (2022:3002)\n" in out.getvalue()  # before its presses
-    assert session.controller.arrangements["retro"].pad == session.controller.arrangements["xbox"].pad
+    assert session.facts.controller.arrangements["retro"].pad == session.facts.controller.arrangements["xbox"].pad
     # a pad that moves with neither isn't a put that failed: there's nothing to tell apart
     nova = Nova(XBOX_CAPTURES + RETRO_CAPTURES, follows=())
@@ -709,5 +723,5 @@ def test_a_pad_dumpsys_input_has_no_block_for_is_refused_with_what_was_read():
         probe(nova.dev, answers(nova), io.StringIO(), PROFILES, "2026-10-19")
     assert refused.value.folder == "rp-nova-2026-10-19"
-    assert set(refused.value.raw) == {"01-getprop.txt", "02-input-devices.txt", "03-dumpsys-input.txt"}
+    assert set(refused.value.raw) == {"01-getprop.txt", "02-dumpsys-display.txt", "03-input-devices.txt", "04-dumpsys-input.txt"}
 
 
@@ -727,5 +741,5 @@ def test_a_stopped_probe_keeps_what_it_read_and_the_next_stop_replaces_it(tmp_pa
         probe(nova.dev, answers(nova), io.StringIO(), PROFILES, "2026-10-19")
     assert stopped.value.folder == "rp-nova-2026-10-19" and isinstance(stopped.value.__cause__, KeyboardInterrupt)
-    assert {"13-xbox-north.txt", "38-retro-dumpsys-input.txt"} <= set(stopped.value.raw) and not any(name.endswith("retro-north.txt") for name in stopped.value.raw)
+    assert {"14-xbox-north.txt", "39-retro-dumpsys-input.txt"} <= set(stopped.value.raw) and not any(name.endswith("retro-north.txt") for name in stopped.value.raw)
     assert nova.dev.commands[-2:] == ["settings put system flip_button_layout 1", "cmd notification cancel reap-probe"]  # restored before it passed through
     folder = write_aborted(tmp_path, stopped.value)
@@ -743,5 +757,5 @@ def test_an_unknown_model_is_named_by_its_slug_with_a_warning():
     nova = Nova(XBOX_CAPTURES, start="1", model="Retroid Pocket 9")
     session = probe(nova.dev, answers(nova, {"set the controller style": "n"}), io.StringIO(), PROFILES, "2026-10-19")
-    assert session.controller.profile == "retroid-pocket-9"
+    assert session.facts.controller.profile == "retroid-pocket-9"
     assert session.warnings == ["no built-in profile matches Retroid Pocket 9; nothing to accept into"]
 
@@ -750,16 +764,16 @@ def test_an_unmapped_scancode_is_warned_with_the_layout_file():
     nova = Nova([press(999), *XBOX_CAPTURES[1:]], start="1")
     session = probe(nova.dev, answers(nova, {"set the controller style": "n"}), io.StringIO(), PROFILES, "2026-10-19")
-    assert session.controller.arrangements["xbox"].slots["north"] is None
+    assert session.facts.controller.arrangements["xbox"].slots["north"] is None
     assert session.warnings == ["xbox north: /vendor/usr/keylayout/Vendor_2022_Product_3002.kl: scancode 999 has no line in the key layout"]
 
 
 def test_write_and_latest_session(tmp_path):
-    nova = controller_from(NOVA)
-    on = {date: replace(nova, probed=replace(nova.probed, date=date)) for date in ("2026-10-18", "2026-10-19")}
-    write_session(tmp_path, Session(on["2026-10-18"], {"01-getprop.txt": "a\n"}, []))
-    write_session(tmp_path, Session(on["2026-10-19"], {"01-getprop.txt": "b\n", "02-stale.txt": "x\n"}, []))
+    nova = model_from(NOVA)
+    on = {date: replace(nova, controller=replace(nova.controller, probed=replace(nova.controller.probed, date=date))) for date in ("2026-10-18", "2026-10-19")}
+    write_session(tmp_path, Session("rp-nova-2026-10-18", on["2026-10-18"], {"01-getprop.txt": "a\n"}, []))
+    write_session(tmp_path, Session("rp-nova-2026-10-19", on["2026-10-19"], {"01-getprop.txt": "b\n", "02-stale.txt": "x\n"}, ["stale"]))
     (tmp_path / "rp-nova-extra-2026-10-20").mkdir()  # another profile whose name starts with this one's
     warnings = ["xbox north: Generic.kl: scancode 999 has no line in the key layout", "secure a is set only after the flip, so it can't be the switch"]
-    folder = write_session(tmp_path, Session(on["2026-10-19"], {"01-getprop.txt": "c\n", "Vendor_2022_Product_3002.kl": "key 304 BUTTON_A\n"}, warnings))
+    folder = write_session(tmp_path, Session("rp-nova-2026-10-19", on["2026-10-19"], {"01-getprop.txt": "c\n", "Vendor_2022_Product_3002.kl": "key 304 BUTTON_A\n"}, warnings))
     assert folder == tmp_path / "rp-nova-2026-10-19" == latest_session(tmp_path, "rp-nova")
     assert sorted(p.name for p in folder.iterdir()) == ["facts.json", "raw", "warnings.txt"]
@@ -768,34 +782,80 @@ def test_write_and_latest_session(tmp_path):
     assert sorted(p.name for p in (folder / "raw").iterdir()) == ["01-getprop.txt", "Vendor_2022_Product_3002.kl"]  # the re-probe cleared the stale file
     assert (folder / "raw" / "01-getprop.txt").read_text(encoding="utf-8") == "c\n"
-    assert load_controller(folder, "facts") == on["2026-10-19"]
+    assert load_model(folder, "facts") == on["2026-10-19"]
     assert (tmp_path / "rp-nova-2026-10-18" / "raw" / "01-getprop.txt").read_text(encoding="utf-8") == "a\n"
     assert latest_session(tmp_path, "thor") is None and latest_session(tmp_path / "nothing", "rp-nova") is None
 
 
-def test_compare_controller_names_each_changed_slot():
-    stored = controller_from(NOVA)
-    xbox, retro = stored.arrangements["xbox"], stored.arrangements["retro"]
-    new = replace(
-        stored,
-        probed=replace(stored.probed, date="2026-10-19", fingerprint="g"),  # neither is compared
+def test_a_stop_while_a_part_is_written_leaves_that_days_session_as_it_was(tmp_path, monkeypatch):
+    whole = model_from(NOVA)
+    folder = write_session(tmp_path, Session("rp-nova-2026-12-24", whole, {"01-getprop.txt": "a\n"}, []))
+    part = Session("rp-nova-2026-12-24", replace(whole, screen=None), {"02-getprop.txt": "b\n"}, [], continues=True)
+
+    def stopped(*args):
+        raise KeyboardInterrupt
+
+    with monkeypatch.context() as patched:
+        patched.setattr(models.os, "replace", stopped)
+        with pytest.raises(KeyboardInterrupt):
+            write_session(tmp_path, part)
+    assert load_model(folder, "facts") == whole and (folder / "raw" / "01-getprop.txt").exists()
+    assert write_session(tmp_path, part) == folder and load_model(folder, "facts") == part.facts
+    assert sorted(path.name for path in folder.iterdir()) == ["facts.json", "raw", "warnings.txt"]
+
+
+def test_compare_model_names_each_changed_slot():
+    stored = model_from(NOVA)
+    pads = stored.controller
+    xbox, retro = pads.arrangements["xbox"], pads.arrangements["retro"]
+
+    def compared(controller):
+        return compare_model(replace(stored, controller=controller), stored)
+
+    assert compared(replace(
+        pads,
+        probed=replace(pads.probed, date="2026-10-19", fingerprint="h"),  # neither is compared
         arrangements={
             "xbox": replace(xbox, slots={**xbox.slots, "south": None, "r2": Signal(key=105, axis=22, sign="+")}),
             "retro": replace(retro, pad=replace(retro.pad, product="3009"), slots={**retro.slots, "l3": Signal(key=106)}),
         },
-    )
-    assert compare_controller(new, stored) == [
-        "Gone arrangements.xbox.slots.south: {key: 96}",
-        "Changed arrangements.xbox.slots.r2: {axis: 22, sign: +} -> {key: 105, axis: 22, sign: +}",
-        "Changed arrangements.retro.pad.product: 3001 -> 3009",
-        "New arrangements.retro.slots.l3: {key: 106}",
+    )) == [
+        "Gone controller.arrangements.xbox.slots.south: {key: 96}",
+        "Changed controller.arrangements.xbox.slots.r2: {axis: 22, sign: +} -> {key: 105, axis: 22, sign: +}",
+        "Changed controller.arrangements.retro.pad.product: 3001 -> 3009",
+        "New controller.arrangements.retro.slots.l3: {key: 106}",
     ]
-    assert compare_controller(replace(stored, probed=replace(stored.probed, date="2026-10-19")), stored) == []
-    one = replace(stored, switch=None, labels="xbox", arrangements={"xbox": xbox})
-    assert compare_controller(one, stored) == [
-        "Changed labels: nintendo -> xbox",
-        "Gone switch: {table: system, key: flip_button_layout, values: {xbox: 1, retro: 0}}",
-        "Gone arrangements.retro",
+    assert compared(replace(pads, switch=None, labels="xbox", arrangements={"xbox": xbox})) == [
+        "Changed controller.labels: nintendo -> xbox",
+        "Gone controller.switch: {table: system, key: flip_button_layout, values: {xbox: 1, retro: 0}}",
+        "Gone controller.arrangements.retro",
     ]
-    assert compare_controller(stored, None) == ["no stored facts for rp-nova; accept would store them"]
+    assert compared(pads) == []
+    assert compared(None) == ["Gone controller: xbox, retro"]
+    assert compare_model(stored, replace(stored, controller=None)) == ["New controller: xbox, retro"]
+    assert compare_model(stored, None) == ["no stored facts for rp-nova; accept would store them"]
+
+
+def test_compare_model_names_each_changed_screen():
+    stored = model_from(NOVA)
+    facts = stored.screen
+    top, lower = facts.screens
+
+    def compared(*screens, **probed):
+        return compare_model(replace(stored, screen=ScreenFacts(replace(facts.probed, **probed), screens)), stored)
+
+    assert compared(top, lower, date="2027-01-01", fingerprint="h") == []  # neither is compared
+    assert compared(replace(top, held=(960, 1280), rates=(60,)), replace(lower, presentation=False), android=14) == [
+        "Changed screen.probed.android: 13 -> 14",
+        "Changed screen.screens.Built-in Screen.held: [1280, 960] -> [960, 1280]",
+        "Changed screen.screens.Built-in Screen.rates: [60, 120] -> [60]",
+        "Changed screen.screens.Screen-2.presentation: true -> false",
+    ]
+    assert compared(lower, top) == ["Changed screen.screens, in order: Built-in Screen, Screen-2 -> Screen-2, Built-in Screen"]
+    top_text = "{held: [1280, 960], panel: [960, 1280], rates: [60, 120]}"
+    lower_text = "{held: [1240, 1080], panel: [1080, 1240], rates: [59.94, 60], presentation: true}"
+    assert compared(top) == [f"Gone screen.screens.Screen-2: {lower_text}"]
+    assert compare_model(stored, replace(stored, screen=None)) == [
+        f"New screen.screens.Built-in Screen: {top_text}", f"New screen.screens.Screen-2: {lower_text}"]
+    assert compare_model(replace(stored, screen=None), replace(stored, screen=None)) == []
 
 
@@ -816,5 +876,6 @@ def test_choose_device_takes_the_one_connected_or_the_one_named():
 def test_slots_press_only_the_named_slots_and_fill_the_rest_from_the_stored_facts():
     full = Nova(XBOX_CAPTURES + RETRO_CAPTURES)
-    stored = probe(full.dev, answers(full), io.StringIO(), PROFILES, "2026-10-19").controller
+    model = probe(full.dev, answers(full), io.StringIO(), PROFILES, "2026-10-19").facts
+    stored = model.controller
     # the l2 and r2 presses, in the arrangement flipped to (xbox) and then the other; a trigger that sends a key too
     both = "0001 0139 00000001\n0003 0009 000000ff\n0000 0000 00000000\n0001 0139 00000000\n0003 0009 00000000\n0000 0000 00000000\n"
@@ -822,6 +883,6 @@ def test_slots_press_only_the_named_slots_and_fill_the_rest_from_the_stored_fact
     ask = answers(nova)
     out = io.StringIO()
-    session = probe(nova.dev, ask, out, PROFILES, "2026-10-20", ("l2", "r2"), lambda profile: stored if profile == "rp-nova" else None)
-    c = session.controller
+    session = probe(nova.dev, ask, out, PROFILES, "2026-10-20", ("l2", "r2"), known(model))
+    c = session.facts.controller
     assert [line for line in out.getvalue().splitlines() if line.startswith("press")] == ["press l2", "press r2"] * 2
     assert "where is A printed? [east/south]" not in ask.prompts and c.labels == stored.labels
@@ -837,11 +898,79 @@ def test_slots_press_only_the_named_slots_and_fill_the_rest_from_the_stored_fact
     assert len(nova.dev.streams) == 4
     assert c.switch == stored.switch and c.probed.date == "2026-10-20"
+    assert session.facts.screen == model.screen and "dumpsys display" not in nova.dev.commands  # copied, not read
     assert "  r2: {key: 105, axis: 22, sign: +}\n" in out.getvalue() and "  south:" not in out.getvalue()
 
 
+def test_screen_reads_the_screens_alone_and_copies_the_controller():
+    stored = model_from(NOVA)
+    nova = Nova([])
+    out = io.StringIO()
+    session = probe(nova.dev, Ask({}), out, PROFILES, "2026-12-24", known_for=known(stored), screen=True)
+    assert nova.dev.commands == ["getprop", "dumpsys display"] and nova.dev.streams == []  # nothing is asked, put or posted
+    assert session.folder == "rp-nova-2026-12-24" and list(session.raw) == ["01-getprop.txt", "02-dumpsys-display.txt"]
+    assert session.facts.controller == stored.controller  # with the date it was probed, not today's
+    assert session.facts.screen.probed == Probed("Retroid Pocket Nova", NOVA_PROPS["ro.build.fingerprint"], 13, "2026-12-24")
+    assert out.getvalue() == "what isn't probed comes from the stored facts\nBuilt-in Screen: 1280x960 as held (rotation 3), panel 960x1280, 60, 120 Hz\n"
+
+
+def test_screen_prints_each_screen_and_warns_of_one_left_out():
+    nova = Nova([], display=THOR_DISPLAY.replace("type INTERNAL", "type EXTERNAL", 1))  # the first device line, the upper screen
+    session = probe(nova.dev, Ask({}), io.StringIO(), PROFILES, "2026-12-24", screen=True)
+    assert session.warnings == ["Built-in Screen isn't built in (its type is EXTERNAL), so it's left out"]
+    out = io.StringIO()
+    probe(Nova([], display=THOR_DISPLAY).dev, Ask({}), out, PROFILES, "2026-12-24", screen=True)
+    assert out.getvalue().splitlines()[-1] == "Screen-2: 1240x1080 as held (rotation 1), panel 1080x1240, 60, 120 Hz, for presentations"
+
+
+def test_a_screen_read_upright_gets_a_warning():
+    upright = NOVA_DISPLAY.replace("real 1280 x 960", "real 960 x 1280")
+    session = probe(Nova([], display=upright).dev, Ask({}), io.StringIO(), PROFILES, "2026-12-24", screen=True)
+    assert session.warnings == ["Built-in Screen is taller than it's wide; if the handheld isn't held that way, turn it and probe with --screen the same day"]
+
+
+def test_screen_with_nothing_known_leaves_the_controller_null():
+    out = io.StringIO()
+    session = probe(Nova([]).dev, Ask({}), out, PROFILES, "2026-12-24", known_for=lambda profile, model: None, screen=True)
+    assert session.facts.controller is None and session.facts.screen is not None
+    assert out.getvalue().startswith("what isn't probed comes from nowhere: nothing is known of this model yet\n")
+    with pytest.raises(Refused, match=NOTHING_TO_COPY):
+        probe(Nova([]).dev, Ask({}), io.StringIO(), PROFILES, "2026-12-24", ("r2",), known(session.facts))
+
+
+def test_whats_known_is_this_models_own_that_days_session_first(tmp_path):
+    # "RP Nova" shortens to rp-nova, a built-in profile's name: neither model takes the other's facts
+    stored = model_from(NOVA)
+    of = lambda model: known_facts(tmp_path / "probes", tmp_path / "models", "rp-nova", model, "2026-12-24")
+    assert of("Retroid Pocket Nova") is None
+    save_model(tmp_path / "models", stored)
+    assert of("Retroid Pocket Nova") == Known(stored) and of("RP Nova") is None
+    theirs = model_from({**NOVA, "controller": None, "screen": {**NOVA_SCREEN, "probed": {**NOVA_SCREEN["probed"], "model": "RP Nova"}}})
+    write_session(tmp_path / "probes", Session("rp-nova-2026-12-24", theirs, {"02-dumpsys-display.txt": "", "Generic.kl": ""}, []))
+    assert of("RP Nova") == Known(theirs, 2) and of("Retroid Pocket Nova") == Known(stored)
+
+
+def test_slots_and_screen_together_probe_both():
+    stored = model_from(NOVA)
+    nova = Nova([NOVA_PRESSES["r2"]] * 2)
+    session = probe(nova.dev, answers(nova), io.StringIO(), PROFILES, "2026-12-24", ("r2",), known(stored), screen=True)
+    assert len(nova.dev.streams) == 2 and session.facts.controller.probed == session.facts.screen.probed
+
+
+def test_screens_that_cant_be_read_stop_a_screen_probe_but_not_a_full_one():
+    nothing = "DISPLAY MANAGER (dumpsys display)\n"
+    with pytest.raises(Refused, match="^dumpsys display: it lists no built-in screen$") as refused:
+        probe(Nova([], display=nothing).dev, Ask({}), io.StringIO(), PROFILES, "2026-12-24", screen=True)
+    assert refused.value.raw["02-dumpsys-display.txt"] == nothing
+    for known_for, screen in ((known(model_from(NOVA)), model_from(NOVA).screen), (None, None)):
+        nova = Nova(XBOX_CAPTURES + RETRO_CAPTURES, display=nothing)
+        session = probe(nova.dev, answers(nova), io.StringIO(), PROFILES, "2026-12-24", known_for=known_for)
+        assert session.warnings == ["the screens weren't read, so what's known of them stays: dumpsys display: it lists no built-in screen"]
+        assert session.facts.screen == screen and session.facts.controller.probed.date == "2026-12-24"
+
+
 def test_slots_without_stored_facts_is_refused():
     nova = Nova([])
-    with pytest.raises(Refused, match="--slots needs stored facts to fill the other slots from, and there are none for rp-nova"):
-        probe(nova.dev, answers(nova), io.StringIO(), PROFILES, "2026-10-20", ("r2",), lambda profile: None)
+    with pytest.raises(Refused, match=NOTHING_TO_COPY):
+        probe(nova.dev, answers(nova), io.StringIO(), PROFILES, "2026-10-20", ("r2",), lambda profile, model: None)
 
 
@@ -855,6 +984,6 @@ def test_a_switch_key_written_from_nothing_asks_for_one_more_flip():
     assert "the change wrote system flip_button_layout, system temp_abxy_layout_mode from nothing; set the controller style back to retro, then press Enter" in ask.prompts
     # two changes by hand, retro -> xbox -> retro: the device is back in retro, which is probed first
-    assert session.controller.switch == Switch("system", "flip_button_layout", {"xbox": "1", "retro": "0"})
-    assert session.controller.arrangements["retro"].slots["south"] == Signal(key=97)
+    assert session.facts.controller.switch == Switch("system", "flip_button_layout", {"xbox": "1", "retro": "0"})
+    assert session.facts.controller.arrangements["retro"].slots["south"] == Signal(key=97)
     assert session.warnings == []
 
@@ -864,7 +993,7 @@ def test_a_capture_closes_the_stream_the_moment_the_press_is_complete():
     nova = Nova([NOVA_PRESSES["north"] + push(0x00, 0, 128) + NOVA_PRESSES["south"], *XBOX_CAPTURES[1:]], start="1")
     session = probe(nova.dev, answers(nova, {"set the controller style": "n"}), io.StringIO(), PROFILES, "2026-10-20")
-    assert session.controller.arrangements["xbox"].slots["north"] == Signal(key=100)
+    assert session.facts.controller.arrangements["xbox"].slots["north"] == Signal(key=100)
     command, taken, total = nova.dev.streams[0]
-    assert (taken, total) == (3, 12) and session.raw["08-xbox-north.txt"] == NOVA_PRESSES["north"][: -len("0000 0000 00000000\n")]
+    assert (taken, total) == (3, 12) and session.raw["09-xbox-north.txt"] == NOVA_PRESSES["north"][: -len("0000 0000 00000000\n")]
 
 
@@ -874,5 +1003,5 @@ def test_a_trigger_is_complete_once_its_key_is_up_and_its_axis_is_back():
     nova = Nova([*XBOX_CAPTURES[:7], pulled + back + NOVA_PRESSES["l3"], *XBOX_CAPTURES[8:]], start="1")  # r2 is the 8th slot
     session = probe(nova.dev, answers(nova, {"set the controller style": "n"}), io.StringIO(), PROFILES, "2026-10-20")
-    assert session.controller.arrangements["xbox"].slots["r2"] == Signal(key=105, axis=22, sign="+")
+    assert session.facts.controller.arrangements["xbox"].slots["r2"] == Signal(key=105, axis=22, sign="+")
     assert nova.dev.streams[7][1] == 6  # the key up alone didn't end it: the axis had to come back
 
@@ -882,9 +1011,9 @@ def test_a_press_that_repeats_an_answered_slot_is_asked_again_twice_then_kept_wi
     out = io.StringIO()
     session = probe(nova.dev, answers(nova, {"set the controller style": "n"}), out, PROFILES, "2026-10-20")
-    assert session.controller.arrangements["xbox"].slots["south"] == Signal(key=96)
+    assert session.facts.controller.arrangements["xbox"].slots["south"] == Signal(key=96)
     assert "that was north again; press south (bottom)\n" in out.getvalue() and session.warnings == []
     nova = Nova([NOVA_PRESSES["north"]] * 4 + XBOX_CAPTURES[2:], start="1")  # north pressed for south three times
     session = probe(nova.dev, answers(nova, {"set the controller style": "n"}), io.StringIO(), PROFILES, "2026-10-20")
-    assert session.controller.arrangements["xbox"].slots["south"] == Signal(key=100)
+    assert session.facts.controller.arrangements["xbox"].slots["south"] == Signal(key=100)
     assert session.warnings == ["xbox south: the same as north, {key: 100}, three times"]
 
diff --git a/tests/test_settings_controller.py b/tests/test_settings_controller.py
index 9db070d..e26e38e 100644
--- a/tests/test_settings_controller.py
+++ b/tests/test_settings_controller.py
@@ -1,9 +1,9 @@
-from reap.appdata import data_dir, load_controller
+from reap.appdata import data_dir, load_model
 from reap.run import Outcome
 from reap.settings.controller import apply_mode, plan_mode
 from tests.fakes import FakeDevice
 
-NOVA = load_controller(data_dir() / "models", "rp-nova")
-DMG = load_controller(data_dir() / "models", "pocket-dmg")
+NOVA = load_model(data_dir() / "models", "rp-nova").controller
+DMG = load_model(data_dir() / "models", "pocket-dmg").controller
 GET = "settings get system flip_button_layout"
 PUT = "settings put system flip_button_layout 1"
diff --git a/tests/test_settings_encoders.py b/tests/test_settings_encoders.py
index d7b50b2..8a65dbb 100644
--- a/tests/test_settings_encoders.py
+++ b/tests/test_settings_encoders.py
@@ -3,11 +3,11 @@ import dataclasses
 import pytest
 
-from reap.appdata import ENCODERS, Signal, data_dir, load_controller
+from reap.appdata import ENCODERS, Signal, data_dir, load_model
 from reap.settings.encoders import DOLPHIN_KEYS, HANDLERS, Unencodable, _axis_first, encode
 
-NOVA = load_controller(data_dir() / "models", "rp-nova")
-THOR = load_controller(data_dir() / "models", "thor")
-RP5 = load_controller(data_dir() / "models", "rp5")
-DMG = load_controller(data_dir() / "models", "pocket-dmg")
+NOVA = load_model(data_dir() / "models", "rp-nova").controller
+THOR = load_model(data_dir() / "models", "thor").controller
+RP5 = load_model(data_dir() / "models", "rp5").controller
+DMG = load_model(data_dir() / "models", "pocket-dmg").controller
 
 
@@ -144,5 +144,5 @@ def test_a_slot_that_sends_both_is_its_axis_alone_for_the_encoders_that_read_it_
 
 def test_dolphin_expression_names_every_keycode_the_models_send():
-    models = [load_controller(data_dir() / "models", path.stem) for path in sorted((data_dir() / "models").glob("*.json"))]
+    models = [load_model(data_dir() / "models", path.stem).controller for path in sorted((data_dir() / "models").glob("*.json"))]
     sent = {signal.key for model in models for arrangement in model.arrangements.values() for signal in arrangement.slots.values() if signal}
     assert len(models) == 4 and sent - {None} == set(DOLPHIN_KEYS)
diff --git a/tests/test_settings_wanted.py b/tests/test_settings_wanted.py
index 1fe8c44..24c8a69 100644
--- a/tests/test_settings_wanted.py
+++ b/tests/test_settings_wanted.py
@@ -6,5 +6,5 @@ import yaml
 
 from reap.appdata import (
-    Alternative, Apps, Binds, Build, Chords, DeviceKey, Facts, Mapping, Place, Route, Source, StoredScan, data_dir, load_controller, load_settings,
+    Alternative, Apps, Binds, Build, Chords, DeviceKey, Facts, Mapping, Place, Route, Source, StoredScan, data_dir, load_model, load_settings,
 )
 from reap.config.builtin import load_builtin
@@ -15,8 +15,8 @@ from reap.settings.wanted import (
 )
 
-NOVA = load_controller(data_dir() / "models", "rp-nova")
-THOR = load_controller(data_dir() / "models", "thor")
-RP5 = load_controller(data_dir() / "models", "rp5")
-DMG = load_controller(data_dir() / "models", "pocket-dmg")
+NOVA = load_model(data_dir() / "models", "rp-nova").controller
+THOR = load_model(data_dir() / "models", "thor").controller
+RP5 = load_model(data_dir() / "models", "rp5").controller
+DMG = load_model(data_dir() / "models", "pocket-dmg").controller
 HOTKEYS = ["hotkeys.modifier", "hotkeys.menu", "hotkeys.save_state", "hotkeys.load_state", "hotkeys.fast_forward", "hotkeys.exit", "hotkeys.show_fps"]
 apps = Apps()
diff --git a/tests/test_validate.py b/tests/test_validate.py
index 1e94449..c19b53e 100644
--- a/tests/test_validate.py
+++ b/tests/test_validate.py
@@ -9,5 +9,5 @@ from reap.config.user import load_user
 from reap.config.validate import check_chipsets, is_package_name, validate_layer, validate_resolved
 from reap.errors import ConfigError
-from tests.test_appdata import FACTS, NOVA_WITHOUT_FORMAT_AND_PROFILE
+from tests.test_appdata import FACTS, NOVA_CONTROLLER
 
 IDS = {"nintendo_snes", "nintendo_ds"}
@@ -369,16 +369,16 @@ def mine(controller):
 
 def test_a_user_profile_may_carry_controller_facts_in_the_same_form():
-    validate_layer(mine(NOVA_WITHOUT_FORMAT_AND_PROFILE), "config.yaml", user=True, system_ids=set())
+    validate_layer(mine(NOVA_CONTROLLER), "config.yaml", user=True, system_ids=set())
     with pytest.raises(ConfigError, match=re.escape("profiles[0].controller: labels must be one of nintendo, xbox")):
-        validate_layer(mine({**NOVA_WITHOUT_FORMAT_AND_PROFILE, "labels": "sega"}), "config.yaml", user=True, system_ids=set())
+        validate_layer(mine({**NOVA_CONTROLLER, "labels": "sega"}), "config.yaml", user=True, system_ids=set())
 
 
 def test_only_a_model_or_serial_profile_carries_controller_facts():
     for match in ({"model": "Retroid Pocket Nova"}, {"serial": "X"}):
-        validate_layer({"profiles": [{"name": "p", "match": match, "controller": NOVA_WITHOUT_FORMAT_AND_PROFILE}]},
+        validate_layer({"profiles": [{"name": "p", "match": match, "controller": NOVA_CONTROLLER}]},
                        "config.yaml", user=True, system_ids=set())
     message = "profiles[0].controller: only a profile that matches by model or serial carries controller facts"
     with pytest.raises(ConfigError, match=re.escape(message)):
-        validate_layer({"profiles": [{"name": "sd8g2", "match": {"chipset": "snapdragon_8_gen_2"}, "controller": NOVA_WITHOUT_FORMAT_AND_PROFILE}]},
+        validate_layer({"profiles": [{"name": "sd8g2", "match": {"chipset": "snapdragon_8_gen_2"}, "controller": NOVA_CONTROLLER}]},
                        "config.yaml", user=True, system_ids=set())
 
@@ -388,3 +388,3 @@ def test_a_profiles_controller_block_carries_no_format_or_profile(field):
     message = "profiles[0].controller: format and profile belong to the file, not a profile"
     with pytest.raises(ConfigError, match=re.escape(message)):
-        validate_layer(mine({**NOVA_WITHOUT_FORMAT_AND_PROFILE, **field}), "config.yaml", user=True, system_ids=set())
+        validate_layer(mine({**NOVA_CONTROLLER, **field}), "config.yaml", user=True, system_ids=set())
````

Run: `uv run --isolated --python 3.13 pytest -q tests/test_appdata.py tests/test_scan_models.py tests/test_scan_cli.py tests/test_builtin_data.py`
Expected: import errors (`cannot import name 'load_model'`, `'dump_model'`, `'StoredModel'` or `'Known'`).

- [x] **Step 3: The code.** Apply:

````diff
diff --git a/src/reap/appdata/__init__.py b/src/reap/appdata/__init__.py
index 57c0432..fa48d21 100644
--- a/src/reap/appdata/__init__.py
+++ b/src/reap/appdata/__init__.py
@@ -4,6 +4,5 @@
 - `settings`: the settings list, data/settings.json;
 - `mapping`: an app's mapping, data/apps/<app>.yaml, and its check against the stored scan and the settings list;
-- `controller`: a model's controller facts, data/models/<profile>.json;
-- `screen`: a model's screen facts, a profile's `screen:` block;
+- `model`: a model's stored facts, data/models/<profile>.json, whose two blocks are `controller`'s and `screen`'s;
 - `folders`: the folder table, data/folders.json;
 - `cores`: a core's stored facts, data/cores/<core>.scan.json;
@@ -19,5 +18,4 @@ from reap.appdata.common import BUTTONS, SLOTS, Probed, data_dir, text
 from reap.appdata.controller import (
     ARRANGEMENTS,
-    CONTROLLER_FORMAT,
     LABELS,
     SETTINGS_TABLES,
@@ -30,7 +28,4 @@ from reap.appdata.controller import (
     controller_from,
     controller_json,
-    dump_controller,
-    load_controller,
-    save_controller,
 )
 from reap.appdata.cores import CORE_FORMAT, CoreSource, StoredCore, dump_core, load_core, save_core
@@ -57,4 +52,5 @@ from reap.appdata.mapping import (
     save_reviewed,
 )
+from reap.appdata.model import MODEL_FORMAT, StoredModel, dump_model, load_model, model_from, save_model
 from reap.appdata.scan import (
     AUTODETECT,
diff --git a/src/reap/appdata/controller.py b/src/reap/appdata/controller.py
index 1650aca..0153c2b 100644
--- a/src/reap/appdata/controller.py
+++ b/src/reap/appdata/controller.py
@@ -1,19 +1,14 @@
-"""Each model's controller facts, reap/data/models/<profile>.json (docs/topics/devices.md#controllers): a closed schema,
-written like the stored scan."""
+"""A model's controller facts (docs/topics/devices.md#controllers): a closed schema, held in its models file beside the
+screen facts."""
 
 from __future__ import annotations
 
-import json
 from dataclasses import asdict, dataclass
-from pathlib import Path
 from typing import Any
 
-from reap.appdata.common import SLOTS, Probed, _built, _check, _drop_none, _json, _lines, _record, _text_field, _write_atomic
-from reap.errors import ConfigError
+from reap.appdata.common import SLOTS, Probed, _built, _check, _drop_none, _json, _lines, _record, _text_field
 
-# A model's controller facts (docs/topics/devices.md#controllers), in data/models/<profile>.json. An arrangement is
-# one of device.controller_mode's values; labels say where A is printed: east (nintendo) or south (xbox); the
-# arrangement switch is a key in one of Android's settings tables.
-CONTROLLER_FORMAT = 1
+# An arrangement is one of device.controller_mode's values; labels say where A is printed: east (nintendo) or south
+# (xbox); the arrangement switch is a key in one of Android's settings tables.
 ARRANGEMENTS = ("xbox", "retro")
 LABELS = ("nintendo", "xbox")
@@ -105,6 +100,5 @@ class Controller:
     """A model's controller facts (docs/topics/devices.md#controllers): the built-in profile they belong to, what they
     were probed on, where the letters are printed, the arrangement switch (None on a model with one arrangement), and
-    each arrangement's pad and slots. data/models/<profile>.json holds them; load_builtin attaches them to the
-    profile as its `controller:` block."""
+    each arrangement's pad and slots."""
 
     profile: str
@@ -135,16 +129,8 @@ _CONTROLLER_FIELDS = ("probed", "labels", "switch", "arrangements")
 
 
-def controller_from(data: Any, *, profile: str | None = None) -> Controller:
-    """Controller facts from their JSON: a models file's, which carries its format and profile, or a profile's
-    `controller:` block, which carries neither, so `profile` names it. The data's own profile wins. A ValueError
-    names the field that's wrong."""
-    if not isinstance(data, dict):
-        raise ValueError(f"expected a map, not {data!r}")
-    if data.get("format", CONTROLLER_FORMAT) != CONTROLLER_FORMAT:
-        raise ValueError(f"format {data['format']!r} isn't {CONTROLLER_FORMAT}; accept it again")
-    _record(data, "", _CONTROLLER_FIELDS, ("format", "profile"))
-    profile = data.get("profile", profile)
-    if profile is None:
-        raise ValueError("needs profile, the name of the model profile the facts belong to")
+def controller_from(data: Any, *, profile: str) -> Controller:
+    """Controller facts from their JSON, a models file's `controller` or a profile's `controller:` block. Neither names
+    the profile they belong to, so `profile` does. A ValueError names the field that's wrong."""
+    _record(data, "", _CONTROLLER_FIELDS)
     probed = _built("probed", Probed, **_record(data["probed"], "probed", ("model", "fingerprint", "android", "date")))
     switch = data["switch"]
@@ -173,5 +159,5 @@ def _signal_json(s: Signal | None) -> dict[str, Any] | None:
 
 def controller_json(c: Controller) -> dict[str, Any]:
-    """The facts as a profile's `controller:` block: a models file's form without its format and profile."""
+    """The facts as a models file's `controller` and a profile's `controller:` block."""
     return {
         "probed": asdict(c.probed),
@@ -185,7 +171,6 @@ def controller_json(c: Controller) -> dict[str, Any]:
 
 
-def dump_controller(c: Controller) -> str:
-    """The facts as data/models/<profile>.json holds them: format and profile, then controller_json's keys, in a fixed
-    order with one slot per line in SLOTS order, so that a diff shows exactly what changed."""
+def controller_lines(c: Controller) -> list[str]:
+    """The block as a models file lays it out: controller_json's keys, with one slot per line in SLOTS order."""
     block = controller_json(c)
     arrangements: list[str] = []
@@ -200,8 +185,6 @@ def dump_controller(c: Controller) -> str:
             "    }" + ("," if i < len(block["arrangements"]) - 1 else ""),
         ]
-    lines = [
+    return [
         "{",
-        f'  "format": {CONTROLLER_FORMAT},',
-        f'  "profile": {_json(c.profile)},',
         f'  "probed": {_json(block["probed"])},',
         f'  "labels": {_json(block["labels"])},',
@@ -212,28 +195,2 @@ def dump_controller(c: Controller) -> str:
         "}",
     ]
-    return "\n".join(lines) + "\n"
-
-
-def save_controller(models_dir: Path, c: Controller) -> None:
-    _write_atomic(Path(models_dir) / f"{c.profile}.json", dump_controller(c))
-
-
-def load_controller(models_dir: Path, profile: str) -> Controller | None:
-    """The facts in <models_dir>/<profile>.json, or None when there's no such file. The profile they belong to is the
-    one the file names, so a probe session's facts.json reads as load_controller(folder, "facts"). A file that isn't
-    exactly what dump_controller writes for its facts is refused, as load_stored refuses a hand-edited stored scan."""
-    path = Path(models_dir) / f"{profile}.json"
-    if not path.exists():
-        return None
-    try:
-        text = path.read_text(encoding="utf-8")
-        data = json.loads(text)
-    except (OSError, ValueError) as exc:
-        raise ConfigError(f"{path}: not readable JSON ({exc})") from exc
-    try:
-        controller = controller_from(data)
-    except ValueError as exc:
-        raise ConfigError(f"{path}: {exc}") from exc
-    if dump_controller(controller) != text:
-        raise ConfigError(f"{path}: not exactly what accept writes, so it was edited by hand; accept it again")
-    return controller
diff --git a/src/reap/appdata/folders.py b/src/reap/appdata/folders.py
index 602d6d4..6541bf2 100644
--- a/src/reap/appdata/folders.py
+++ b/src/reap/appdata/folders.py
@@ -63,5 +63,5 @@ def save_folders(data_dir: Path, f: Folders) -> None:
 def load_folders(data_dir: Path) -> Folders | None:
     """The table in <data_dir>/folders.json, or None when there's no such file. A file that isn't exactly what
-    dump_folders writes for its table is refused, as load_controller refuses a hand-edited models file."""
+    dump_folders writes for its table is refused, as load_model refuses a hand-edited models file."""
     path = Path(data_dir) / "folders.json"
     if not path.exists():
diff --git a/src/reap/appdata/model.py b/src/reap/appdata/model.py
new file mode 100644
index 0000000..ce54d70
--- /dev/null
+++ b/src/reap/appdata/model.py
@@ -0,0 +1,88 @@
+"""Each model's stored facts, reap/data/models/<profile>.json (docs/topics/scanning.md#the-facts): its controller's and
+its screens', either of them null until it has been read."""
+
+from __future__ import annotations
+
+import json
+from dataclasses import dataclass
+from pathlib import Path
+from typing import Any
+
+from reap.appdata.common import _json, _record, _text_field, _write_atomic
+from reap.appdata.controller import Controller, controller_from, controller_lines
+from reap.appdata.screen import ScreenFacts, screen_from, screen_lines
+from reap.errors import ConfigError
+
+MODEL_FORMAT = 1
+
+
+@dataclass(frozen=True)
+class StoredModel:
+    """One models file: the built-in model profile the facts belong to, and its two blocks. load_builtin attaches each
+    block that isn't None to that profile."""
+
+    profile: str
+    controller: Controller | None
+    screen: ScreenFacts | None
+
+    def __post_init__(self) -> None:
+        _text_field("profile", self.profile)
+        if self.controller is None and self.screen is None:
+            raise ValueError("holds neither controller nor screen facts")
+
+    def probed_on(self) -> list[str]:
+        """The model string of the device each block was read from."""
+        return [block.probed.model for block in (self.controller, self.screen) if block is not None]
+
+
+def model_from(data: Any) -> StoredModel:
+    """A models file's facts from its JSON. A ValueError names the field that's wrong, by its path in the file."""
+    if isinstance(data, dict) and data.get("format", MODEL_FORMAT) != MODEL_FORMAT:
+        raise ValueError(f"format {data['format']!r} isn't {MODEL_FORMAT}; accept it again")
+    _record(data, "", ("format", "profile", "controller", "screen"))
+    blocks: dict[str, Any] = {}
+    for name, read in (("controller", lambda block: controller_from(block, profile=data["profile"])), ("screen", screen_from)):
+        try:
+            blocks[name] = None if data[name] is None else read(data[name])
+        except ValueError as exc:
+            raise ValueError(f"{name}: {exc}") from None
+    return StoredModel(data["profile"], **blocks)
+
+
+def dump_model(model: StoredModel) -> str:
+    """The facts as data/models/<profile>.json holds them, in a fixed order with one slot and one screen per line, so
+    that a diff shows exactly what changed."""
+    lines = ["{", f'  "format": {MODEL_FORMAT},', f'  "profile": {_json(model.profile)},']
+    for name, block, end in (
+        ("controller", model.controller and controller_lines(model.controller), ","),
+        ("screen", model.screen and screen_lines(model.screen), ""),
+    ):
+        first, *rest = block or ["null"]
+        lines += [f"  {_json(name)}: {first}", *(f"  {line}" for line in rest)]
+        lines[-1] += end
+    return "\n".join([*lines, "}"]) + "\n"
+
+
+def save_model(models_dir: Path, model: StoredModel) -> None:
+    _write_atomic(Path(models_dir) / f"{model.profile}.json", dump_model(model))
+
+
+def load_model(models_dir: Path, profile: str) -> StoredModel | None:
+    """The facts in <models_dir>/<profile>.json, or None when there's no such file. The profile they belong to is the
+    one the file names, so a probe session's facts.json reads as load_model(folder, "facts"). A file that isn't exactly
+    what dump_model writes for its facts is refused, as load_stored refuses a hand-edited stored scan."""
+    path = Path(models_dir) / f"{profile}.json"
+    if not path.exists():
+        return None
+    try:
+        text = path.read_text(encoding="utf-8")
+        data = json.loads(text)
+    except (OSError, ValueError) as exc:
+        raise ConfigError(f"{path}: not readable JSON ({exc})") from exc
+    try:
+        model = model_from(data)
+    except ValueError as exc:
+        raise ConfigError(f"{path}: {exc}") from exc
+    if dump_model(model) != text:
+        raise ConfigError(f"{path}: not exactly what accept writes, so it was edited by hand; accept it again")
+    return model
diff --git a/src/reap/config/builtin.py b/src/reap/config/builtin.py
index c4e9c2f..1288cc9 100644
--- a/src/reap/config/builtin.py
+++ b/src/reap/config/builtin.py
@@ -10,5 +10,5 @@ from typing import Any
 import yaml
 
-from reap.appdata import Apps, Setting, controller_json, data_dir, load_controller, load_settings
+from reap.appdata import Apps, Setting, controller_json, data_dir, load_model, load_settings
 from reap.config.validate import validate_layer
 from reap.errors import ConfigError
@@ -29,15 +29,17 @@ def _read(name: str, data: Path | None) -> Any:
 
 def _attach_models(profiles: list[dict[str, Any]], models: Path) -> None:
-    """Each models/<profile>.json, as its profile's `controller:` block (docs/topics/devices.md#controllers)."""
+    """Each models/<profile>.json's controller facts, as its profile's `controller:` block (docs/topics/defaults.md#model-profiles)."""
     by_name = {profile.get("name"): profile for profile in profiles if isinstance(profile, dict)}
     for path in sorted(models.glob("*.json")):
-        controller = load_controller(models, path.stem)
-        if controller.profile not in by_name:
-            raise ConfigError(f"models/{path.name}: no built-in profile named {controller.profile}")
-        if controller.profile != path.stem:
-            raise ConfigError(f"models/{path.name}: it is {controller.profile}'s, not {path.stem}'s")
-        if "controller" in by_name[controller.profile]:
-            raise ConfigError(f"built-in profiles.yaml: {controller.profile}'s controller facts live in models/{path.name}")
-        by_name[controller.profile]["controller"] = controller_json(controller)
+        model = load_model(models, path.stem)
+        if model.profile not in by_name:
+            raise ConfigError(f"models/{path.name}: no built-in profile named {model.profile}")
+        if model.profile != path.stem:
+            raise ConfigError(f"models/{path.name}: it is {model.profile}'s, not {path.stem}'s")
+        profile = by_name[model.profile]
+        if "controller" in profile:
+            raise ConfigError(f"built-in profiles.yaml: {model.profile}'s controller facts live in models/{path.name}")
+        if model.controller is not None:
+            profile["controller"] = controller_json(model.controller)
 
 
diff --git a/src/reap/scan/cli.py b/src/reap/scan/cli.py
index f1cda82..1b3130f 100644
--- a/src/reap/scan/cli.py
+++ b/src/reap/scan/cli.py
@@ -52,9 +52,10 @@ def build_parser() -> argparse.ArgumentParser:
     accept_core = core_actions.add_parser("accept", help="store the facts read at the head of the core's branch in data/cores/")
     accept_core.add_argument("core", metavar="CORE")
-    model_part = parts.add_parser("models", help="probe a model's controller on a device you hold")
+    model_part = parts.add_parser("models", help="probe a model's controller and screens on a device you hold")
     model_actions = model_part.add_subparsers(dest="action", metavar="ACTION")
-    probe = model_actions.add_parser("probe", help="probe the connected device's controller, one press at a time")
+    probe = model_actions.add_parser("probe", help="read the connected device's screens, and probe its controller one press at a time")
     probe.add_argument("-d", "--device", help="the ADB connection id, when more than one device is connected")
-    probe.add_argument("--slots", help="press only these slots, comma-separated (l2,r2); the rest come from the stored facts")
+    probe.add_argument("--slots", help="press only these slots, comma-separated (l2,r2); the rest come from today's session or the stored facts")
+    probe.add_argument("--screen", action="store_true", help="read only the screens, with nothing to press; the controller's facts come from today's session or the stored facts")
     accept_model = model_actions.add_parser("accept", help="store the latest probe session's facts in data/models/")
     accept_model.add_argument("profile", metavar="PROFILE", help="the built-in model profile the session is named for: rp-nova, not Retroid Pocket Nova")
@@ -282,5 +283,5 @@ def _models(args: argparse.Namespace, probes_dir: Path, data: Path | None, adb:
         today = clock() if clock else datetime.date.today().isoformat()
         slots = _slots(args.slots)
-        return _probe(args.device, profiles, probes_dir, data_dir / "models", adb or Adb(), ask or _ask, today, out, err, slots)
+        return _probe(args.device, profiles, probes_dir, data_dir / "models", adb or Adb(), ask or _ask, today, out, err, slots, args.screen)
     except ReapError as exc:
         print(f"reap-scan: error: {exc}", file=err)
@@ -322,9 +323,9 @@ def _slots(given: str | None) -> tuple[str, ...] | None:
 def _probe(
     device: str | None, profiles: list[dict], probes_dir: Path, models_dir: Path, adb: Any, ask: Any, today: str, out: TextIO, err: TextIO,
-    slots: tuple[str, ...] | None = None,
+    slots: tuple[str, ...] | None = None, screen: bool = False,
 ) -> int:
     dev = models.choose_device(adb, device)
     try:
-        session = models.probe(dev, ask, out, profiles, today, slots, lambda profile: appdata.load_controller(models_dir, profile))
+        session = models.probe(dev, ask, out, profiles, today, slots, lambda profile, model: models.known_facts(probes_dir, models_dir, profile, model, today), screen)
     except models.Refused as exc:
         folder = models.write_refused(probes_dir, exc)
@@ -341,8 +342,8 @@ def _probe(
     for warning in session.warnings:
         print(f"warning: {warning}", file=out)
-    controller = session.controller
+    facts = session.facts
     # Only a model a built-in profile matches is compared: an unknown model's slug can still be a profile's name.
-    if _matched_model(profiles, controller.profile) == controller.probed.model:
-        for line in models.compare_controller(controller, appdata.load_controller(models_dir, controller.profile)):
+    if _other_model(facts, _matched_model(profiles, facts.profile)) is None:
+        for line in models.compare_model(facts, appdata.load_model(models_dir, facts.profile)):
             print(line, file=out)
     return 0
@@ -354,4 +355,9 @@ def _matched_model(profiles: list[dict], name: str) -> str | None:
 
 
+def _other_model(facts: appdata.StoredModel, model: str | None) -> str | None:
+    """The model string of a block that wasn't probed on `model`, or None when each was."""
+    return next((each for each in facts.probed_on() if each != model), None)
+
+
 def _accept_model(profile: str, profiles: list[dict], probes_dir: Path, models_dir: Path, out: TextIO) -> int:
     """The latest session's facts into data/models/<profile>.json. Only for a built-in profile, and a session of the
@@ -364,17 +370,13 @@ def _accept_model(profile: str, profiles: list[dict], probes_dir: Path, models_d
         raise ScanError(f"no probe session for {profile} under {probes_dir}")
     facts = folder / "facts.json"
-    try:
-        controller = appdata.load_controller(folder, "facts")
-    except ConfigError as exc:
-        # load_controller's advice is to accept again, which can't help with a session's file; its detail can.
-        detail = str(exc).removeprefix(f"{facts}: ").removesuffix("; accept it again")
-        raise ScanError(f"{facts} isn't what the probe wrote; probe again ({detail})") from None
-    if controller is None:  # write_session always writes it, so only a hand deletion gets here
+    model = models.session_facts(folder)
+    if model is None:  # write_session always writes it, so only a hand deletion gets here
         raise ScanError(f"{folder} has no facts.json; probe again")
-    if controller.profile != profile:
-        raise ScanError(f"{facts} is for {controller.profile}, not {profile}")
-    if controller.probed.model != _matched_model(profiles, profile):
-        raise ScanError(f"{facts} is for model {controller.probed.model}, not {profile}'s {_matched_model(profiles, profile)}")
-    appdata.save_controller(models_dir, controller)
+    if model.profile != profile:
+        raise ScanError(f"{facts} is for {model.profile}, not {profile}")
+    matched = _matched_model(profiles, profile)
+    if (other := _other_model(model, matched)) is not None:
+        raise ScanError(f"{facts} is for model {other}, not {profile}'s {matched}")
+    appdata.save_model(models_dir, model)
     print(f"{profile}: accepted {folder / 'facts.json'} into {models_dir / f'{profile}.json'}", file=out)
     return 0
diff --git a/src/reap/scan/models.py b/src/reap/scan/models.py
index 2da0adf..1b66808 100644
--- a/src/reap/scan/models.py
+++ b/src/reap/scan/models.py
@@ -1,7 +1,9 @@
 """The model probe: its readers, for what a device prints about its pad, its presses and its settings tables, and
-the session that drives them, one press at a time (docs/topics/scanning.md#the-model-probe)."""
+the session that drives them, one press at a time, with its screens read by reap.scan.display
+(docs/topics/scanning.md#the-model-probe)."""
 
 from __future__ import annotations
 
+import json
 import os
 import re
@@ -21,11 +23,16 @@ from reap.appdata import (
     Pad,
     Probed,
+    Screen,
+    ScreenFacts,
     Signal,
+    StoredModel,
     Switch,
-    dump_controller,
+    dump_model,
+    load_model,
 )
 from reap.device.adb import DeviceLike
 from reap.device.facts import parse_getprop
-from reap.errors import DeviceError, ScanError
+from reap.errors import ConfigError, DeviceError, ScanError
+from reap.scan.display import Shown, parse_screens
 
 # Android's KeyEvent keycodes and MotionEvent axes, by the names key layout files use.
@@ -370,9 +377,21 @@ class Aborted(Exception):
 @dataclass(frozen=True)
 class Session:
-    """One probe: the facts, every command's output by its file name under raw/, and the warnings."""
+    """One probe: the name of its folder (<profile>-<date>), the facts, every command's output by its file name under
+    raw/, and the warnings. `continues`: it probed a part, and goes on with that day's session, already in the folder."""
 
-    controller: Controller
+    folder: str
+    facts: StoredModel
     raw: dict[str, str]
     warnings: list[str]
+    continues: bool = False
+
+
+@dataclass(frozen=True)
+class Known:
+    """What's known of a model before a probe of a part, which copies what it doesn't probe: that day's session, with the
+    number of its last raw file, or the stored facts, with None."""
+
+    facts: StoredModel
+    last: int | None = None
 
 
@@ -452,8 +471,8 @@ class _Probe:
     under a numbered name, in the order read, and the warnings."""
 
-    def __init__(self, dev: DeviceLike, ask: Callable[[str], str], out: TextIO, folder: str):
+    def __init__(self, dev: DeviceLike, ask: Callable[[str], str], out: TextIO, folder: str, kept: int = 0):
         self.dev, self.ask, self.out, self.folder = dev, ask, out, folder
         self.raw: dict[str, str] = {}
-        self.kept = 0
+        self.kept = kept  # how many are numbered already: a probe that goes on with a session numbers on from its last
         self.warnings: list[str] = []
         self.notify, self.posted = True, False
@@ -495,4 +514,17 @@ class _Probe:
                 pass
 
+    def screens(self, probed: Probed) -> ScreenFacts:
+        """The built-in screens, each printed as it was read, for the user to judge its size as held by. A ValueError says
+        what can't be told from the text."""
+        shown, left_out = parse_screens(self.read("dumpsys display", "dumpsys-display.txt"))
+        for each in shown:
+            print(_shown_text(each), file=self.out)
+            width, height = each.screen.held
+            if height > width:
+                self.warn(f"{each.screen.name} is taller than it's wide; if the handheld isn't held that way, turn it and probe with --screen the same day")
+        for warning in left_out:
+            self.warn(warning)
+        return ScreenFacts(probed, tuple(each.screen for each in shown))
+
     def choose(self, prompt: str, choices: tuple[str, ...]) -> str:
         while True:
@@ -705,4 +737,5 @@ class _Probe:
             text = f"press {_control(slot)}"
 
+
 def probe(
     dev: DeviceLike,
@@ -712,10 +745,12 @@ def probe(
     today: str,
     slots: tuple[str, ...] | None = None,
-    stored_for: Callable[[str], Controller | None] | None = None,
+    known_for: Callable[[str, str], Known | None] | None = None,
+    screen: bool = False,
 ) -> Session:
-    """A probe session (docs/topics/scanning.md#the-model-probe). It only reads, apart from the arrangement switch,
-    which it puts back to the arrangement the device was in, once it has put it. An EOFError or KeyboardInterrupt
-    once the session has its name is raised as Aborted, with what was read, after that restore. With `slots`, only
-    those are pressed; the other slots and the labels come from the stored facts `stored_for(profile)` gives."""
+    """A probe session (docs/topics/scanning.md#the-model-probe): the screens, then the controller. With `slots`, only
+    those slots are pressed, and with `screen` only the screens are read, or both; what isn't probed comes from what
+    `known_for(profile, model)` gives. A full probe goes on to the controller when the screens can't be read, and what's
+    known of them stays. An EOFError or KeyboardInterrupt once the session has its name is raised as Aborted, with what
+    was read."""
     getprop = dev.shell("getprop")
     props = parse_getprop(getprop)
@@ -728,39 +763,62 @@ def probe(
     matched = next((str(entry["name"]) for entry in profiles if (entry.get("match") or {}).get("model") == model), None)
     profile = matched or _slug(model)
-    p = _Probe(dev, ask, out, f"{profile}-{today}")
+    whole = slots is None and not screen
+    known = known_for(profile, model) if not whole and known_for is not None else None
+    controller, screens = (known.facts.controller, known.facts.screen) if known is not None else (None, None)
+    continues = known is not None and known.last is not None
+    p = _Probe(dev, ask, out, f"{profile}-{today}", known.last if continues else 0)
     p.keep("getprop.txt", getprop)
+    if not whole:
+        source = "today's session" if continues else "the stored facts" if known is not None else "nowhere: nothing is known of this model yet"
+        print(f"what isn't probed comes from {source}", file=out)
     if matched is None:
         p.warnings.append(f"no built-in profile matches {model}; nothing to accept into")
-    only = frozenset(slots) if slots else None
-    fill = stored_for(profile) if only is not None and stored_for is not None else None
-    if only is not None and fill is None:
-        p.refuse(f"--slots needs stored facts to fill the other slots from, and there are none for {profile}")
+    if slots is not None and controller is None:
+        p.refuse(f"--slots needs the other slots from today's session or the stored facts, and neither has them for {model}")
     try:
-        first = p.pad("")
-        found = p.switch(first, fill)
-        if found is None:
-            switch, arrangements = None, {"xbox": p.arrangement("xbox", first, only, fill)}
-        else:
-            switch, now = found
-            # after a change by hand the pad is read again; with the switch from the stored facts nothing changed yet
-            current = first if fill is not None and fill.switch is not None else p.pad(f"{now}-", since=first.nodes)
-            arrangements = {now: p.arrangement(now, current, only, fill)}
-            other = next(name for name in ARRANGEMENTS if name != now)
+        if whole or screen:
             try:
-                command = p.put(switch, other)
-                second = p.pad(f"{other}-", since=current.nodes)
-                if _pad_moved(first, current) and not _pad_moved(current, second):
-                    p.warn(f"{command} didn't change the pad; {other} may be a copy of {now}")
-                arrangements[other] = p.arrangement(other, second, only, fill)
-            except BaseException as exc:
-                p.restore(switch, now, exc)
-                raise
-            p.restore(switch, now, None)
-        labels = fill.labels if fill is not None else _LABELS[p.choose("where is A printed? [east/south]", tuple(_LABELS))]
+                screens = p.screens(probed)
+            except ValueError as exc:
+                if screen:
+                    p.refuse(f"dumpsys display: {exc}")
+                p.warn(f"the screens weren't read, so what's known of them stays: dumpsys display: {exc}")
+                known = known_for(profile, model) if known_for is not None else None
+                screens = known.facts.screen if known is not None else None
+        if whole or slots is not None:
+            controller = _controller(p, profile, probed, frozenset(slots) if slots is not None else None, controller)
     except (EOFError, KeyboardInterrupt) as exc:
         raise Aborted(p.folder, dict(p.raw)) from exc
     finally:
         p.hush()
-    return Session(Controller(profile, probed, labels, switch, arrangements), p.raw, p.warnings)
+    return Session(p.folder, StoredModel(profile, controller, screens), p.raw, p.warnings, continues)
+
+
+def _controller(p: _Probe, profile: str, probed: Probed, only: frozenset[str] | None, fill: Controller | None) -> Controller:
+    """The controller's part of a session. It only reads, apart from the arrangement switch, which it puts back to the
+    arrangement the device was in, once it has put it. With `only`, just those slots are pressed; the other slots and
+    the labels come from `fill`, the facts known before."""
+    first = p.pad("")
+    found = p.switch(first, fill)
+    if found is None:
+        switch, arrangements = None, {"xbox": p.arrangement("xbox", first, only, fill)}
+    else:
+        switch, now = found
+        # after a change by hand the pad is read again; with the switch from the stored facts nothing changed yet
+        current = first if fill is not None and fill.switch is not None else p.pad(f"{now}-", since=first.nodes)
+        arrangements = {now: p.arrangement(now, current, only, fill)}
+        other = next(name for name in ARRANGEMENTS if name != now)
+        try:
+            command = p.put(switch, other)
+            second = p.pad(f"{other}-", since=current.nodes)
+            if _pad_moved(first, current) and not _pad_moved(current, second):
+                p.warn(f"{command} didn't change the pad; {other} may be a copy of {now}")
+            arrangements[other] = p.arrangement(other, second, only, fill)
+        except BaseException as exc:
+            p.restore(switch, now, exc)
+            raise
+        p.restore(switch, now, None)
+    labels = fill.labels if fill is not None else _LABELS[p.choose("where is A printed? [east/south]", tuple(_LABELS))]
+    return Controller(profile, probed, labels, switch, arrangements)
 
 
@@ -783,8 +841,43 @@ def _write_folder(folder: Path, raw: dict[str, str], files: dict[str, str]) -> P
 def write_session(probes_dir: Path, session: Session) -> Path:
     """<probes_dir>/<profile>-<date>/: facts.json, as data/models/ holds them; warnings.txt, one per line and empty
-    when there are none; and raw/."""
-    c = session.controller
-    files = {"facts.json": dump_controller(c), "warnings.txt": "".join(f"{warning}\n" for warning in session.warnings)}
-    return _write_folder(Path(probes_dir) / f"{c.profile}-{c.probed.date}", session.raw, files)
+    when there are none; and raw/. A session that goes on with the folder's only adds to it, its facts.json last, so a
+    stop part way leaves that day's facts as they were."""
+    folder = Path(probes_dir) / session.folder
+    facts, warnings = dump_model(session.facts), "".join(f"{warning}\n" for warning in session.warnings)
+    if not session.continues:
+        return _write_folder(folder, session.raw, {"facts.json": facts, "warnings.txt": warnings})
+    (folder / "raw").mkdir(exist_ok=True)
+    for name, text in session.raw.items():
+        (folder / "raw" / name).write_text(text, encoding="utf-8", newline="\n")
+    with (folder / "warnings.txt").open("a", encoding="utf-8", newline="\n") as file:
+        file.write(warnings)
+    building = folder / "facts.json.tmp"
+    building.write_text(facts, encoding="utf-8", newline="\n")
+    os.replace(building, folder / "facts.json")
+    return folder
+
+
+def session_facts(folder: Path) -> StoredModel | None:
+    """The facts of the session in `folder`, or None when it has no facts.json. One that isn't what the probe writes is
+    refused."""
+    facts = Path(folder) / "facts.json"
+    try:
+        return load_model(folder, "facts")
+    except ConfigError as exc:
+        # load_model's advice is to accept again, which can't help with a session's file; its detail can.
+        detail = str(exc).removeprefix(f"{facts}: ").removesuffix("; accept it again")
+        raise ScanError(f"{facts} isn't what the probe wrote; delete it and probe again ({detail})") from None
+
+
+def known_facts(probes_dir: Path, models_dir: Path, profile: str, model: str, today: str) -> Known | None:
+    """What a probe of a part starts from: that day's session, which it goes on with, or else the stored facts. Those read
+    from another model don't count: an unknown model's name can shorten to a built-in profile's."""
+    folder = Path(probes_dir) / f"{profile}-{today}"
+    session = session_facts(folder)
+    if session is not None and set(session.probed_on()) == {model}:
+        numbers = [int(found[1]) for path in (folder / "raw").glob("*") if (found := re.match(r"(\d+)-", path.name))]
+        return Known(session, max(numbers, default=0))
+    stored = load_model(models_dir, profile)
+    return Known(stored) if stored is not None and set(stored.probed_on()) == {model} else None
 
 
@@ -828,14 +921,72 @@ def _switch_text(s: Switch) -> str:
 
 
-def compare_controller(new: Controller, stored: Controller | None) -> list[str]:
-    """New, Gone and Changed lines, one per slot, pad field, switch field, `labels`, `probed.model` and
-    `probed.android`; the date and fingerprint change with every probe or firmware, so they aren't compared."""
+def _shown_text(shown: Shown) -> str:
+    """`Built-in Screen: 1920x1080 as held (rotation 1), panel 1080x1920, 60 Hz`"""
+    s = shown.screen
+    held, panel = ("x".join(map(str, size)) for size in (s.held, s.panel))
+    text = f"{s.name}: {held} as held (rotation {shown.rotation}), panel {panel}, {', '.join(map(str, s.rates))} Hz"
+    return f"{text}, for presentations" if s.presentation else text
+
+
+_SCREEN_FIELDS = ("held", "panel", "rates", "presentation")
+
+
+def _screen_text(s: Screen) -> str:
+    return _flow({name: _field_text(s, name) for name in _SCREEN_FIELDS if name != "presentation" or s.presentation})
+
+
+def _field_text(s: Screen, name: str) -> str:
+    """A field as its file's JSON has it: `[1920, 1080]`, `true`."""
+    value = getattr(s, name)
+    return json.dumps(list(value) if isinstance(value, tuple) else value)
+
+
+def compare_model(new: StoredModel, stored: StoredModel | None) -> list[str]:
+    """New, Gone and Changed lines for both blocks, each by its path in the models file. A block's date and fingerprint
+    change with every probe or firmware, so they aren't compared."""
     if stored is None:
         return [f"no stored facts for {new.profile}; accept would store them"]
+    return _compare_controller(new.controller, stored.controller) + _compare_screen(new.screen, stored.screen)
+
+
+def _differs(lines: list[str], path: str, old: Any, now: Any) -> None:
+    if old != now:
+        lines.append(f"Changed {path}: {old} -> {now}")
+
+
+def _compare_screen(new: ScreenFacts | None, stored: ScreenFacts | None) -> list[str]:
+    """One line for each screen on one side only, each field that differs, and the order, whose first screen is the one
+    apps open on. The model string and the Android version are compared only when both sides were read."""
+    lines: list[str] = []
+    if new is not None and stored is not None:
+        _differs(lines, "screen.probed.model", stored.probed.model, new.probed.model)
+        _differs(lines, "screen.probed.android", stored.probed.android, new.probed.android)
+    was = {s.name: s for s in stored.screens} if stored is not None else {}
+    now = {s.name: s for s in new.screens} if new is not None else {}
+    for name in [*was, *(name for name in now if name not in was)]:
+        at = f"screen.screens.{name}"
+        if name not in was:
+            lines.append(f"New {at}: {_screen_text(now[name])}")
+        elif name not in now:
+            lines.append(f"Gone {at}: {_screen_text(was[name])}")
+        else:
+            for each in _SCREEN_FIELDS:
+                _differs(lines, f"{at}.{each}", _field_text(was[name], each), _field_text(now[name], each))
+    if set(was) == set(now):
+        _differs(lines, "screen.screens, in order", ", ".join(was), ", ".join(now))
+    return lines
+
+
+def _compare_controller(new: Controller | None, stored: Controller | None) -> list[str]:
+    """One line for each slot, pad field and switch field that differs, `labels`, `probed.model` and `probed.android`."""
+    if new is None or stored is None:
+        if new is stored:
+            return []
+        block = new if new is not None else stored
+        return [f"{'New' if stored is None else 'Gone'} controller: {', '.join(block.arrangements)}"]
     lines: list[str] = []
 
     def differs(path: str, old: Any, now: Any) -> None:
-        if old != now:
-            lines.append(f"Changed {path}: {old} -> {now}")
+        _differs(lines, f"controller.{path}", old, now)
 
     differs("probed.model", stored.probed.model, new.probed.model)
@@ -848,12 +999,12 @@ def compare_controller(new: Controller, stored: Controller | None) -> list[str]:
             differs(f"switch.values.{name}", stored.switch.values[name], new.switch.values[name])
     elif new.switch is not None:
-        lines.append(f"New switch: {_switch_text(new.switch)}")
+        lines.append(f"New controller.switch: {_switch_text(new.switch)}")
     elif stored.switch is not None:
-        lines.append(f"Gone switch: {_switch_text(stored.switch)}")
+        lines.append(f"Gone controller.switch: {_switch_text(stored.switch)}")
     for name in ARRANGEMENTS:
         old, now = stored.arrangements.get(name), new.arrangements.get(name)
         if old is None or now is None:
             if old is not None or now is not None:
-                lines.append(f"{'New' if old is None else 'Gone'} arrangements.{name}")
+                lines.append(f"{'New' if old is None else 'Gone'} controller.arrangements.{name}")
             continue
         for pad_field in ("name", "vendor", "product", "descriptor"):
@@ -861,5 +1012,5 @@ def compare_controller(new: Controller, stored: Controller | None) -> list[str]:
         for slot in SLOTS:
             was, is_ = old.slots[slot], now.slots[slot]
-            at = f"arrangements.{name}.slots.{slot}"
+            at = f"controller.arrangements.{name}.slots.{slot}"
             if was == is_:
                 continue
````

- [x] **Step 4: Rewrite the four stored files,** once, with the new dump. The script isn't kept. It checks that every controller fact is unchanged:

```bash
uv run --isolated --python 3.13 python - <<'PY'
import json
from pathlib import Path
from reap.appdata import StoredModel, controller_from, save_model

models = Path("src/reap/data/models")
for path in sorted(models.glob("*.json")):
    old = json.loads(path.read_text(encoding="utf-8"))
    block = {name: old[name] for name in ("probed", "labels", "switch", "arrangements")}
    save_model(models, StoredModel(old["profile"], controller_from(block, profile=old["profile"]), None))
    assert json.loads(path.read_text(encoding="utf-8")) == {"format": 1, "profile": old["profile"], "controller": block, "screen": None}
PY
git diff --stat -- src/reap/data/models
```

Expected: four files changed. Each now holds a `controller` block and ends `"screen": null`.

- [x] **Step 5: The RP5's screen, from a probe session.** With the RP5 connected (add `-d <connection id>` if another device is too):

```bash
uv run --isolated --python 3.13 reap-scan models probe --screen
```

Expected, and nothing asked:

```
what isn't probed comes from the stored facts
Built-in Screen: 1920x1080 as held (rotation 1), panel 1080x1920, 60 Hz
wrote …/var/probes/rp5-<date>
New screen.screens.Built-in Screen: {held: [1920, 1080], panel: [1080, 1920], rates: [60]}
```

If it says anything else, stop and report it; don't accept. If the RP5 isn't connected, its screen still isn't written by hand. It was unplugged before the build on 2026-12-23, so the build accepts a session taken from it that morning (08:05 CST, by the prototype), in this worktree's `var/probes/rp5-2026-12-23/`, once this code has given the same `facts.json` from its two raw files: `reap.scan.cli.main(["models", "probe", "--screen"], …)` over a copy of the data, with a `FakeAdb` whose `FakeDevice` answers `getprop` and `dumpsys display` with them. Then:

```bash
uv run --isolated --python 3.13 reap-scan models accept rp5
```

`rp5.json` now ends (with the day's date), and the other three end `"screen": null`:

```json
  "screen": {
    "probed": {"model": "Retroid Pocket 5", "fingerprint": "qti/kona/kona:13/TKQ1.240621.001/eng.RP5.20251128.173135:user/release-keys", "android": 13, "date": "2026-12-23"},
    "screens": [
      {"name": "Built-in Screen", "held": [1920, 1080], "panel": [1080, 1920], "rates": [60]}
    ]
  }
```

- [x] **Step 6: Both suites, at the same time.** Expected: 2194 passed, 1 skipped on each.

- [x] **Step 7: Commit.** `var/` is ignored, so the session stays out:

```bash
git add src tests docs tasks/backlog.md
git commit -m "models files hold a controller and a screen block; reap-scan models probe --screen reads the screens"
```

---

### Task 3: `screen:` in a profile

**Interfaces:**
- Consumes: `load_model`, `screen_from`, `screen_json`.
- Produces, for plan 4: `resolved.values["screen"]`, the block as the models file or the user's profile has it, absent where the model has none; `screen_from(resolved.values["screen"]).screens[0]` is the screen apps open on.

- [x] **Step 1: The docs and the backlog.** Apply:

````diff
diff --git a/docs/architecture.md b/docs/architecture.md
index 7f2fc03..2b8ec76 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -76,5 +76,5 @@ pack release ──────fetch──────────────
 | `device/adb.py` | `Adb`, `AdbDevice`, `DeviceLike`, `InstallResult`; a device file's bytes (`read`, through `exec-out cat` after a `[ -f ] && [ -r ]` check, `MissingFile` when it isn't there or can't be read) and whether a path exists (`exists`) | [writing.md](topics/writing.md#the-file-route) |
 | `device/facts.py` | `DeviceFacts`, `read_facts`, `installed_packages`, `package_info` (`PackageInfo`, with an installed app's target SDK, uid, and requested and granted permissions); `uri_grants`, the folders Android's grant table holds for a uid, each tree URI decoded by `uri_to_path` | [devices.md](topics/devices.md#how-a-device-is-identified), [install.md](topics/install.md#storage-access), [writing.md](topics/writing.md#where-a-place-is-now) |
-| `config/builtin.py`, `config/user.py` | loading the built-in data, with each `data/models/` file attached to its profile as `controller`, and `config.yaml` | [configuration.md](topics/configuration.md), [defaults.md](topics/defaults.md#model-profiles) |
+| `config/builtin.py`, `config/user.py` | loading the built-in data, with each `data/models/` file's blocks attached to its profile as `controller` and `screen`, and `config.yaml` | [configuration.md](topics/configuration.md), [defaults.md](topics/defaults.md#model-profiles) |
 | `config/validate.py` | checks on each tier and on the resolved config | [configuration.md](topics/configuration.md#validation) |
 | `config/merge.py`, `config/match.py`, `config/resolve.py` | the seven tiers and where each value came from | [configuration.md](topics/configuration.md#the-waterfall) |
@@ -250,5 +250,5 @@ FEATURE 3 · WRITING                `reap plan` / `reap apply` (reap.settings)
 | `reap.appdata` | 1 | loading the settings list, the stored scans, the mappings, the cores' facts, the folder table and the models' facts | `data/settings.json`, `data/apps/`, `data/cores/` (`load_core`), `data/folders.json` (`load_folders`), `data/models/` (`load_model`) | for `reap-scan apps accept`, the stored scan (`save_stored`) and the mapping's one `reviewed` line (`save_reviewed`); for `reap-scan cores accept`, the core's facts (`save_core`); for `reap-scan folders import`, the folder table (`save_folders`); for `reap-scan models accept`, the models file (`save_model`) |
 | `reap.config` (already exists) | 2 | the settings, their overrides and raw keys, merged and validated | built-in data, `config.yaml`, `reap.appdata` | nothing |
-| `reap.scan` | 3 | the maintainer command `reap-scan`: release rules, git caches, scanners, the core scanner, the folder import, the model probe, compare and accept | app and core source through `git`, a library layout file, a device, the pack resolver | `data/apps/`, `data/cores/`, `data/folders.json`, `data/models/<profile>.json` (attached to its profile as `controller:` at load); the caches under `var/sources/` and the probe sessions under `var/probes/` |
+| `reap.scan` | 3 | the maintainer command `reap-scan`: release rules, git caches, scanners, the core scanner, the folder import, the model probe, compare and accept | app and core source through `git`, a library layout file, a device, the pack resolver | `data/apps/`, `data/cores/`, `data/folders.json`, `data/models/<profile>.json` (attached to its profile as `controller:` and `screen:` at load); the caches under `var/sources/` and the probe sessions under `var/probes/` |
 | `reap.access` | 3 | what an app can read and write by path on each volume of a device, and through its picker ([install.md](topics/install.md#by-volume)): predicted from its APK and the planned grants, or read from the device | `reap.apk`'s facts, `reap.device` (`dumpsys package`, `appops get`) | nothing |
 | `reap.settings` | 5 | `SettingsStep`: format handlers, encoders, wanted values, places, the controller mode, the files | the resolved config, `reap.appdata`, `reap.access`, the device, `state.json`, the apps and grants steps' plans | files and the controller switch on the device (a core's, a folder's or a system's file created where it isn't there), copies of your system files in the apps' folders, `state.json` (`settings`, `places`), originals under `var/devices/<serial>/` |
diff --git a/docs/topics/configuration.md b/docs/topics/configuration.md
index cdcada6..7e439fe 100644
--- a/docs/topics/configuration.md
+++ b/docs/topics/configuration.md
@@ -81,4 +81,5 @@ match the device, which is circular.
 - **Maps** merge key by key.
 - **Scalars and lists** are replaced whole by the higher tier.
+- **`controller` and `screen`,** a model's facts, are replaced whole too: each is one device's record.
 
 So setting `systems.nintendo_snes.enabled: true` keeps the `emulator` and `core` that the lower tiers
@@ -153,6 +154,7 @@ reap validates each tier and each device's merged result before doing anything:
     mapping may refuse a folder name the app treats specially, with the reason
     ([settings.md](settings.md#an-apps-data-folder)).
-- **`controller`:** it's allowed only in a profile that matches by model or by serial, because it
-  describes one model's pad, or one unit's ([devices.md](devices.md#controllers)).
+- **`controller` and `screen`:** each is allowed only in a profile that matches by model or by serial, because it
+  describes one model's pad or screens, or one unit's ([devices.md](devices.md#controllers)). Each is checked as
+  the same block of a models file is ([scanning.md](scanning.md#the-facts)).
 
 ## `reap config show`
@@ -167,4 +169,7 @@ systems.nintendo_ds.emulator       watermelonds   built-in defaults
 ```
 
+A model's facts are one row for each block: `controller` shows the model probed and its arrangements, `screen` the
+model and each screen's size as held.
+
 A raw key that the app's stored scan marks `secret` shows `(secret)` instead of its value
 ([settings.md](settings.md#an-apps-own-keys)).
@@ -204,4 +209,5 @@ A raw key that the app's stored scan marks `secret` shows `(secret)` instead of
 | `profiles[].match` | map | — | The keys described under [Matching a device](#matching-a-device). |
 | `profiles[].controller` | controller facts | built in for the target models, from `data/models/` ([defaults.md](defaults.md#model-profiles)) | A model's pad: its arrangement switch, and in each arrangement its identity and what each slot sends ([devices.md](devices.md#controllers); the fields are in [scanning.md](scanning.md#the-facts)). Only in a profile that matches by model or serial. |
+| `profiles[].screen` | screen facts | built in for a target model that has been read, from `data/models/` ([defaults.md](defaults.md#model-profiles)) | A model's built-in screens: each one's size as held, its panel and its refresh rates ([devices.md](devices.md#screens); the fields are in [scanning.md](scanning.md#the-facts)). Only in a profile that matches by model or serial. |
 | `profiles[].<any key above except chipsets, profiles>` | — | — | Values for the devices it matches. |
 
@@ -222,5 +228,5 @@ systems:
   nintendo_3ds:    {enabled: false, emulator: azahar}
 # tier 2: no built-in chipset profiles in revision 1
-# tier 3, built-in model profile "thor": no settings, only its controller facts (data/models/thor.json); it marks the Thor as a target model
+# tier 3, built-in model profile "thor": no settings, only its model's facts (data/models/thor.json); it marks the Thor as a target model
 ```
 
diff --git a/docs/topics/defaults.md b/docs/topics/defaults.md
index 409e4bc..d064fd5 100644
--- a/docs/topics/defaults.md
+++ b/docs/topics/defaults.md
@@ -240,10 +240,10 @@ Open check 1 read every part number in this table from a device of each model on
 Each target model's controller facts and screen facts live in `src/reap/data/models/<profile>.json`, a generated
 file: `reap-scan models accept` writes it. The four target models' controller facts were imported from the earlier
-probe ([devices.md](devices.md#controllers), which tables them). reap attaches each file's controller facts to its
-profile as `controller:` when it loads, so the resolved profile carries them there. Their fields are in
-[scanning.md](scanning.md#the-facts).
+probe ([devices.md](devices.md#controllers), which tables them). reap attaches each file's blocks to its profile
+as `controller:` and `screen:` when it loads, so the resolved profile carries them there; a block that is `null`
+isn't attached. Their fields are in [scanning.md](scanning.md#the-facts).
 
 - **A models file edited by hand** is refused until `accept` writes it again, as a stored scan is.
-- **A `controller:` written into `profiles.yaml`** beside a models file is refused.
+- **A `controller:` or `screen:` written into `profiles.yaml`** beside a models file is refused.
 
 There are no built-in chipset profiles in revision 1. No difference between chipsets affects
diff --git a/docs/topics/devices.md b/docs/topics/devices.md
index 89742d7..d46205b 100644
--- a/docs/topics/devices.md
+++ b/docs/topics/devices.md
@@ -39,8 +39,8 @@ To support another model:
 4. Probe its controller and read its screens with `reap-scan models probe` ([scanning.md](scanning.md#the-model-probe)).
    - For a built-in model profile, `reap-scan models accept <profile>` stores the facts in
-     `src/reap/data/models/<profile>.json`. No `controller:` goes into `profiles.yaml` by hand: one there
+     `src/reap/data/models/<profile>.json`. No `controller:` or `screen:` goes into `profiles.yaml` by hand: one there
      beside a models file is refused.
-   - For a profile of your own in `config.yaml`, copy the `controller` block of the session's `facts.json` (under
-     `var/probes/`) into the profile's `controller:`
+   - For a profile of your own in `config.yaml`, copy each block of the session's `facts.json` (under
+     `var/probes/`) that isn't `null` into the profile, as `controller:` or `screen:`
      ([configuration.md](configuration.md#validation)).
 
@@ -146,5 +146,7 @@ For each:
 They're the `screen` block of the model's file, `src/reap/data/models/<profile>.json`
 ([scanning.md](scanning.md#the-facts)), `null` until `reap-scan models probe --screen` has read a device of the
-model:
+model. reap attaches it to the model's built-in profile as `screen:` when it loads, and a profile of your own may
+hold one ([configuration.md](configuration.md#validation)). Nothing reads it yet: it's for the display settings
+([spec.md](../spec.md#planned-later-revisions)).
 
 | model | screen facts |
diff --git a/tasks/backlog.md b/tasks/backlog.md
index 0817cec..0949c93 100644
--- a/tasks/backlog.md
+++ b/tasks/backlog.md
@@ -487,5 +487,5 @@ Recovered from the earlier runs' task files on 2026-10-17 (`tasks/2026-10-17-bac
   check); a `Switch` with equal values is accepted; YAML-retyped ints and dates in a hand-written `controller:` block
   are refused without the quote-it hint; messages name the absolute path or `models/<name>`; `config show` prints a
-  user block's arrangements in typed order; `validate.py:314`'s comment overclaims. (tasks/2026-10-19-impl-06-model-probe.md)
+  user block's arrangements in typed order. (tasks/2026-10-19-impl-06-model-probe.md)
 - 2026-10-19 impl-06: `reap.scan.models` parser minors: a bare `getevent` capture merges devices (the probe always
   passes a path); an Event Hub block with no `Descriptor:` gives ""; `parse_key_layout` half-records a split line
````

- [x] **Step 2: The failing tests.** Apply:

````diff
diff --git a/tests/test_builtin_data.py b/tests/test_builtin_data.py
index 168834c..90d3210 100644
--- a/tests/test_builtin_data.py
+++ b/tests/test_builtin_data.py
@@ -8,5 +8,5 @@ from reap.appdata import data_dir, dump_model, model_from, save_model
 from reap.config.builtin import load_builtin, system_ids
 from reap.errors import ConfigError
-from tests.test_appdata import NOVA, NOVA_CONTROLLER
+from tests.test_appdata import NOVA, NOVA_CONTROLLER, NOVA_SCREEN
 
 SYSTEM_IDS = {
@@ -162,5 +162,5 @@ def test_a_models_file_attaches_to_its_profile(tmp_path):
     save_model(data / "models", model_from(NOVA))
     nova = next(p for p in load_builtin(data).profiles if p["name"] == "rp-nova")
-    assert nova["controller"] == NOVA_CONTROLLER
+    assert nova["controller"] == NOVA_CONTROLLER and nova["screen"] == NOVA_SCREEN
 
 
@@ -169,5 +169,5 @@ def test_a_models_block_that_is_null_isnt_attached(tmp_path):
     save_model(data / "models", model_from({**NOVA, "controller": None}))
     nova = next(p for p in load_builtin(data).profiles if p["name"] == "rp-nova")
-    assert "controller" not in nova
+    assert "controller" not in nova and nova["screen"] == NOVA_SCREEN
 
 
@@ -179,11 +179,12 @@ def test_a_models_file_for_no_profile_is_refused(tmp_path):
 
 
-def test_a_profiles_yaml_controller_beside_a_models_file_is_refused(tmp_path):
+@pytest.mark.parametrize("facts, block", [("controller", NOVA_CONTROLLER), ("screen", NOVA_SCREEN)])
+def test_a_profiles_yaml_block_beside_a_models_file_is_refused(tmp_path, facts, block):
     data = shipped_data(tmp_path)
     profiles = yaml.safe_load((data / "profiles.yaml").read_text(encoding="utf-8"))
-    next(p for p in profiles["profiles"] if p["name"] == "rp-nova")["controller"] = NOVA_CONTROLLER
+    next(p for p in profiles["profiles"] if p["name"] == "rp-nova")[facts] = block
     (data / "profiles.yaml").write_text(yaml.safe_dump(profiles), encoding="utf-8")
-    save_model(data / "models", model_from(NOVA))
-    with pytest.raises(ConfigError, match=re.escape("built-in profiles.yaml: rp-nova's controller facts live in models/rp-nova.json")):
+    save_model(data / "models", model_from({**NOVA, "screen": None}))  # refused even where the file's own block is null
+    with pytest.raises(ConfigError, match=re.escape(f"built-in profiles.yaml: rp-nova's {facts} facts live in models/rp-nova.json")):
         load_builtin(data)
 
diff --git a/tests/test_config_show.py b/tests/test_config_show.py
index 63cfad0..68c345f 100644
--- a/tests/test_config_show.py
+++ b/tests/test_config_show.py
@@ -5,5 +5,5 @@ from reap.config.resolve import Resolved
 from reap.config.show import render
 from tests.fakes import FakeAdb, FakeDevice
-from tests.test_appdata import NOVA_CONTROLLER
+from tests.test_appdata import NOVA_CONTROLLER, NOVA_SCREEN
 
 
@@ -81,2 +81,7 @@ def test_config_show_lists_controller_as_one_row():
     assert [part.strip() for part in row.split("  ") if part.strip()] == [
         "controller", "Retroid Pocket Nova: xbox, retro", 'built-in model profile "rp-nova"']
+
+
+def test_config_show_lists_the_screens_as_one_row():
+    resolved = Resolved(values={"screen": NOVA_SCREEN}, sources={("screen",): 'built-in model profile "rp-nova"'}, family=None, layers=())
+    assert render(resolved) == 'screen  Retroid Pocket Nova: Built-in Screen 1280x960, Screen-2 1240x1080  built-in model profile "rp-nova"'
diff --git a/tests/test_resolve.py b/tests/test_resolve.py
index 425b86e..4457122 100644
--- a/tests/test_resolve.py
+++ b/tests/test_resolve.py
@@ -7,5 +7,5 @@ from reap.config.settings import effective
 from reap.device.facts import DeviceFacts
 from reap.errors import ConfigError
-from tests.test_appdata import NOVA_CONTROLLER
+from tests.test_appdata import NOVA_CONTROLLER, NOVA_SCREEN
 
 
@@ -178,2 +178,11 @@ def test_a_user_profiles_controller_replaces_the_models_whole():
     controller_from(resolved.values["controller"], profile="mine")  # still a whole, valid block
     assert resolve(nova, {}, thor()).values["controller"] == NOVA_CONTROLLER
+
+
+def test_a_user_profiles_screen_replaces_the_models_whole():
+    nova = Builtin(BUILTIN.defaults, [{"name": "thor", "match": {"model": "TestThor"}, "screen": NOVA_SCREEN}])
+    one = {"probed": NOVA_SCREEN["probed"], "screens": NOVA_SCREEN["screens"][:1]}
+    resolved = resolve(nova, {"profiles": [{"name": "mine", "match": {"serial": "SERIAL1"}, "screen": one}]}, thor())
+    assert resolved.values["screen"] == one
+    assert [(path, source) for path, source in resolved.sources.items() if path[0] == "screen"] == [(("screen",), 'config.yaml profile "mine" (serial)')]
+    assert resolve(nova, {}, thor()).values["screen"] == NOVA_SCREEN
diff --git a/tests/test_validate.py b/tests/test_validate.py
index c19b53e..ec4ef47 100644
--- a/tests/test_validate.py
+++ b/tests/test_validate.py
@@ -9,5 +9,5 @@ from reap.config.user import load_user
 from reap.config.validate import check_chipsets, is_package_name, validate_layer, validate_resolved
 from reap.errors import ConfigError
-from tests.test_appdata import FACTS, NOVA_CONTROLLER
+from tests.test_appdata import FACTS, NOVA_CONTROLLER, NOVA_SCREEN
 
 IDS = {"nintendo_snes", "nintendo_ds"}
@@ -364,27 +364,37 @@ def test_data_folder_only_where_the_app_lets_it_move(apps):
 
 
-def mine(controller):
-    return {"profiles": [{"name": "mine", "match": {"serial": "X"}, "controller": controller}]}
+def mine(match=None, **facts):
+    return {"profiles": [{"name": "mine", "match": match or {"serial": "X"}, **facts}]}
 
 
-def test_a_user_profile_may_carry_controller_facts_in_the_same_form():
-    validate_layer(mine(NOVA_CONTROLLER), "config.yaml", user=True, system_ids=set())
-    with pytest.raises(ConfigError, match=re.escape("profiles[0].controller: labels must be one of nintendo, xbox")):
-        validate_layer(mine({**NOVA_CONTROLLER, "labels": "sega"}), "config.yaml", user=True, system_ids=set())
+BLOCKS = pytest.mark.parametrize("facts, block", [("controller", NOVA_CONTROLLER), ("screen", NOVA_SCREEN)])
 
 
-def test_only_a_model_or_serial_profile_carries_controller_facts():
+def test_a_user_profile_may_carry_a_models_facts_in_the_same_form():
+    validate_layer(mine(controller=NOVA_CONTROLLER, screen=NOVA_SCREEN), "config.yaml", user=True, system_ids=set())
+    message = problems(mine(controller={**NOVA_CONTROLLER, "labels": "sega"}, screen={**NOVA_SCREEN, "screens": []}))
+    assert "profiles[0].controller: labels must be one of nintendo, xbox" in message
+    assert "profiles[0].screen: screens lists at least one screen" in message
+
+
+@BLOCKS
+def test_only_a_model_or_serial_profile_carries_a_models_facts(facts, block):
     for match in ({"model": "Retroid Pocket Nova"}, {"serial": "X"}):
-        validate_layer({"profiles": [{"name": "p", "match": match, "controller": NOVA_CONTROLLER}]},
-                       "config.yaml", user=True, system_ids=set())
-    message = "profiles[0].controller: only a profile that matches by model or serial carries controller facts"
-    with pytest.raises(ConfigError, match=re.escape(message)):
-        validate_layer({"profiles": [{"name": "sd8g2", "match": {"chipset": "snapdragon_8_gen_2"}, "controller": NOVA_CONTROLLER}]},
-                       "config.yaml", user=True, system_ids=set())
+        validate_layer(mine(match, **{facts: block}), "config.yaml", user=True, system_ids=set())
+    message = problems(mine({"chipset": "snapdragon_8_gen_2"}, **{facts: block}))
+    assert f"profiles[0].{facts}: only a profile that matches by model or serial carries {facts} facts" in message
 
 
+@BLOCKS
 @pytest.mark.parametrize("field", [{"format": 1}, {"profile": "rp-nova"}])
-def test_a_profiles_controller_block_carries_no_format_or_profile(field):
-    message = "profiles[0].controller: format and profile belong to the file, not a profile"
-    with pytest.raises(ConfigError, match=re.escape(message)):
-        validate_layer(mine({**NOVA_CONTROLLER, **field}), "config.yaml", user=True, system_ids=set())
+def test_a_profiles_block_carries_no_format_or_profile(facts, block, field):
+    assert f"profiles[0].{facts}: unknown field {next(iter(field))}; it holds probed, " in problems(mine(**{facts: {**block, **field}}))
+
+
+@pytest.mark.parametrize("typed, meant", [("controler", "controller"), ("screens", "screen"), ("mach", "match")])
+def test_a_profiles_mistyped_key_gets_the_closest_one(typed, meant):
+    assert f"profiles[0]: unknown key `{typed}` (did you mean `{meant}`?)" in problems(mine(**{typed: {}}))
+
+
+def test_a_models_facts_belong_in_a_profile():
+    assert "top level: unknown key `screen`" in problems({"screen": NOVA_SCREEN})
````

Run: `uv run --isolated --python 3.13 pytest -q tests/test_builtin_data.py tests/test_config_show.py tests/test_resolve.py tests/test_validate.py`
Expected: 14 failed: in `test_builtin_data.py` a file's two blocks attached, the null block, and `screen` in `profiles.yaml`; the `screen` row; the merge; and in `test_validate.py` the `screen` cases, the two of a `controller:` block holding `format` or `profile`, whose message changes, and the three mistyped keys.

- [x] **Step 3: The code.** Apply:

````diff
diff --git a/src/reap/config/builtin.py b/src/reap/config/builtin.py
index 1288cc9..9df4db9 100644
--- a/src/reap/config/builtin.py
+++ b/src/reap/config/builtin.py
@@ -10,5 +10,5 @@ from typing import Any
 import yaml
 
-from reap.appdata import Apps, Setting, controller_json, data_dir, load_model, load_settings
+from reap.appdata import Apps, Setting, controller_json, data_dir, load_model, load_settings, screen_json
 from reap.config.validate import validate_layer
 from reap.errors import ConfigError
@@ -29,5 +29,6 @@ def _read(name: str, data: Path | None) -> Any:
 
 def _attach_models(profiles: list[dict[str, Any]], models: Path) -> None:
-    """Each models/<profile>.json's controller facts, as its profile's `controller:` block (docs/topics/defaults.md#model-profiles)."""
+    """Each models/<profile>.json, as its profile's `controller:` and `screen:` blocks (docs/topics/defaults.md#model-profiles).
+    A block that is null in the file isn't attached."""
     by_name = {profile.get("name"): profile for profile in profiles if isinstance(profile, dict)}
     for path in sorted(models.glob("*.json")):
@@ -38,8 +39,9 @@ def _attach_models(profiles: list[dict[str, Any]], models: Path) -> None:
             raise ConfigError(f"models/{path.name}: it is {model.profile}'s, not {path.stem}'s")
         profile = by_name[model.profile]
-        if "controller" in profile:
-            raise ConfigError(f"built-in profiles.yaml: {model.profile}'s controller facts live in models/{path.name}")
-        if model.controller is not None:
-            profile["controller"] = controller_json(model.controller)
+        for name, block, as_json in (("controller", model.controller, controller_json), ("screen", model.screen, screen_json)):
+            if name in profile:
+                raise ConfigError(f"built-in profiles.yaml: {model.profile}'s {name} facts live in models/{path.name}")
+            if block is not None:
+                profile[name] = as_json(block)
 
 
diff --git a/src/reap/config/merge.py b/src/reap/config/merge.py
index e707cba..356c495 100644
--- a/src/reap/config/merge.py
+++ b/src/reap/config/merge.py
@@ -9,8 +9,8 @@ from typing import Any
 SourcePath = tuple[str, ...]
 
-# Maps a higher tier replaces whole, never key by key. A profile's controller facts are complete in every tier
-# (validation checks each block), so a key-by-key merge of two of them could be an invalid mix, such as
+# Maps a higher tier replaces whole, never key by key. A profile's controller and screen facts are complete in every
+# tier (validation checks each block), so a key-by-key merge of two of them could be an invalid mix, such as
 # `switch: null` beside two arrangements.
-ATOMIC: frozenset[SourcePath] = frozenset({("controller",)})
+ATOMIC: frozenset[SourcePath] = frozenset({("controller",), ("screen",)})
 
 
diff --git a/src/reap/config/show.py b/src/reap/config/show.py
index c5c8842..2ee1a3c 100644
--- a/src/reap/config/show.py
+++ b/src/reap/config/show.py
@@ -12,8 +12,4 @@ KEY_WIDTH_MAX = 48
 VALUE_WIDTH_MAX = 24
 
-# A model's controller facts are one row, the model probed and its arrangements, not their ~90 leaves: a higher
-# tier replaces them whole (reap.config.merge.ATOMIC), so one tier sets all of them.
-CONTROLLER = ("controller",)
-
 
 def _leaves(values: dict, prefix: tuple[str, ...] = ()) -> Iterator[tuple[tuple[str, ...], Any]]:
@@ -21,5 +17,5 @@ def _leaves(values: dict, prefix: tuple[str, ...] = ()) -> Iterator[tuple[tuple[
         value = values[key]
         path = prefix + (key,)
-        if isinstance(value, dict) and value and path != CONTROLLER:
+        if isinstance(value, dict) and value and path not in MODEL_ROWS:
             yield from _leaves(value, path)
         else:
@@ -41,4 +37,14 @@ def _controller(value: dict) -> str:
 
 
+def _screen(value: dict) -> str:
+    screens = ", ".join(f"{screen['name']} {'x'.join(map(str, screen['held']))}" for screen in value["screens"])
+    return f"{value['probed']['model']}: {screens}"
+
+
+# A model's facts are one row for each block: the model probed and its arrangements, or its screens as held. A higher
+# tier replaces a block whole (reap.config.merge.ATOMIC), so one tier sets all of its leaves.
+MODEL_ROWS = {("controller",): _controller, ("screen",): _screen}
+
+
 def _unused(path: tuple[str, ...], values: dict) -> bool:
     if len(path) == 3 and path[0] == "systems" and path[2] == "core":
@@ -48,5 +54,5 @@ def _unused(path: tuple[str, ...], values: dict) -> bool:
 
 def render(resolved: Resolved, secret: set[tuple[str, ...]] | frozenset[tuple[str, ...]] = frozenset()) -> str:
-    """One row per leaf, and one for the controller facts: its path, its value, and the tier that set it. A path in
+    """One row per leaf, and one for each block of a model's facts: its path, its value, and the tier that set it. A path in
     `secret` (a raw key the stored scan marks secret: reap.config.settings.secret_paths) shows (secret) in place of
     its value."""
@@ -55,6 +61,6 @@ def render(resolved: Resolved, secret: set[tuple[str, ...]] | frozenset[tuple[st
         if path in secret:
             text = "(secret)"
-        elif path == CONTROLLER:
-            text = _controller(value)
+        elif path in MODEL_ROWS:
+            text = MODEL_ROWS[path](value)
         else:
             text = _text(value) + (" (unused)" if _unused(path, resolved.values) else "")
diff --git a/src/reap/config/validate.py b/src/reap/config/validate.py
index 211decd..f4fbeaa 100644
--- a/src/reap/config/validate.py
+++ b/src/reap/config/validate.py
@@ -16,4 +16,5 @@ from reap.appdata import (
     load_settings,
     raw_files,
+    screen_from,
 )
 from reap.config.match import match_tier
@@ -41,4 +42,6 @@ ENTRY_KEYS = {
 BUILD_KEYS = ("id", "min_gles")
 _RENAMED = {"folders.bios": "system_files"}  # a setting's old name, and the leaf it has now
+# A model's facts in a profile (docs/topics/configuration.md#validation), each with what reads its block.
+MODEL_FACTS = {"controller": lambda block, name: controller_from(block, profile=name), "screen": lambda block, name: screen_from(block)}
 MATCH_KEYS = ("chipset", "model", "manufacturer", "codename", "serial")
 BOOL_KEYS = {"install", "import", "apps", "cores", "enabled", "hold"}
@@ -99,5 +102,5 @@ def _check_layer(data, prefix, problems, *, user, system_ids, top, settings, app
         path = f"{prefix}{key}"
         if key not in allowed:
-            problems.unknown(prefix.rstrip(".") or "top level", key, allowed)
+            problems.unknown(prefix.rstrip(".") or "top level", key, allowed if top else ("name", "match", *MODEL_FACTS, *allowed))
         elif key in SECTION_KEYS:
             _check_section(key, value, path, problems)
@@ -318,28 +321,18 @@ def _check_profiles(value, path, problems, *, user, system_ids, settings, apps)
         match = profile.get("match")
         _check_match(match, f"{here}.match", problems)
-        if "controller" in profile and isinstance(match, dict) and match and match_tier(match) == "chipset":
-            # one model's pad, or one unit's (docs/topics/configuration.md#validation); an empty or
-            # malformed match is reported above
-            problems.add(f"{here}.controller: only a profile that matches by model or serial carries controller facts")
-        elif "controller" in profile:
-            # a name that isn't text is reported above; the block is still checked, under a stand-in name
-            named = name if isinstance(name, str) and name else "unnamed"
-            _check_controller(profile["controller"], f"{here}.controller", named, problems)
-        overrides = {k: v for k, v in profile.items() if k not in ("name", "match", "controller")}
+        for facts in [each for each in MODEL_FACTS if each in profile]:
+            if isinstance(match, dict) and match and match_tier(match) == "chipset":
+                # one model's pad or screens, or one unit's; a match that is empty or no map has its own message above
+                problems.add(f"{here}.{facts}: only a profile that matches by model or serial carries {facts} facts")
+                continue
+            try:
+                # a name that isn't text is reported above; the block is still checked, under a stand-in name
+                MODEL_FACTS[facts](profile[facts], name if isinstance(name, str) and name else "unnamed")
+            except ValueError as exc:
+                problems.add(f"{here}.{facts}: {exc}")
+        overrides = {k: v for k, v in profile.items() if k not in ("name", "match", *MODEL_FACTS)}
         _check_layer(overrides, f"{here}.", problems, user=user, system_ids=system_ids, top=False, settings=settings, apps=apps)
 
 
-def _check_controller(value, path, name, problems) -> None:
-    """A profile's `controller:` facts (docs/topics/devices.md#controllers): a models file's form, less the file's
-    format and profile."""
-    if isinstance(value, dict) and {"format", "profile"} & value.keys():
-        problems.add(f"{path}: format and profile belong to the file, not a profile")
-        return
-    try:
-        controller_from(value, profile=name)
-    except ValueError as exc:
-        problems.add(f"{path}: {exc}")
-
-
 def _check_match(match, path, problems) -> None:
     if not isinstance(match, dict) or not match:
````

- [x] **Step 4: Both suites, at the same time.** Expected: 2204 passed, 1 skipped on each.

- [x] **Step 5: What a person sees.** With the RP5 connected, `uv run --isolated --python 3.13 reap config show | grep '^screen'` prints one row: `Retroid Pocket 5: Built-in Screen 1920x1080`, from `built-in model profile "rp5"`. It reads the device's properties only. Without the RP5, `reap.cli.main` with a `FakeDevice` whose `ro.product.model` is `Retroid Pocket 5` prints the same row.

- [x] **Step 6: Commit**

```bash
git add src tests docs tasks/backlog.md
git commit -m "a profile carries screen:, attached from its models file, as it carries controller:"
```

---

## Enforced by code, or convention

| | |
|---|---|
| a models file's shape, and a profile's `screen:` | code: `screen_from`, at load and in validation |
| the four files are what the tool writes | code: `load_model` refuses any other layout |
| a stored screen is the model's, not a monitor's or a changed size | code: type `INTERNAL` only; `held` and `panel` the same two numbers |
| `held` is the way the handheld is held | a person, reading the line the probe prints; code warns of one taller than wide |
| parts probed on one day are stored together, and none is lost | code: `known_facts`, and a session that goes on with its folder |
| the parser reads a Nova's, a Thor's or a Pocket DMG's whole dump | nothing until each is read: only the RP5's is tested whole |
| a session is accepted the day it's made, before a part is probed on another | convention, in scanning.md |

## Not in this plan

The no-screen note (decision 2, plan 4); anything that reads `screen:`; the Nova's, the Thor's and the Pocket DMG's screens, each a `probe --screen` when it's at hand (a backlog line, Task 2); device check D, whether RetroArch gets `real` or `app` as its size.

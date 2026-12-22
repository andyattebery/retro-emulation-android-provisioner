# Dolphin's Settings-Step Changes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** the settings step ties an app's binds to the pad, asks each app for its systems' own ROM folders, and waits for the files an app's first run makes.

**Architecture:** four changes to code that exists; no new module in `src/`. The mapping's `binds` block holds more (`appdata/mapping.py`), one encoder joins `settings/encoders.py`, the ROM folder rule is two functions in `settings/scoped.py` that `step._work` calls once and hands to `wanted._by_hand` and `moving._moves`, and the first run's fixed sleep becomes a poll in `settings/step.py`. PPSSPP's scanner gains one place.

**Tech Stack:** Python 3.11 and 3.13, pytest, uv. No new dependency.

**Spec:** `plans/2026-12-22-dolphin-scanner-design.md` on `claude/dolphin-scanner-a1c630`, sections A, B, C and "Shared changes" (`git show claude/dolphin-scanner-a1c630:plans/2026-12-22-dolphin-scanner-design.md`); its facts are in `tasks/2026-12-22-dolphin-research.md` on the same branch. Approved as recommended on 2026-12-22.

## Global Constraints

- Docs before code in each task; a doc sentence is never weakened to match code. `docs/` holds current facts only.
- `src/reap/settings/` names no app: every rule comes from a place, a mapping or the config. The one app word it holds is an encoder's (`dolphin_expression`), as `ppsspp_binding` is.
- No stored-scan `format` bump: it stays `5`. Stop and report if a step seems to need one.
- `places.move`, `places._by`, `places._path` and `AppWork` don't change, and `_apply_app` only in the call of `_refusals` and in leaving ROM folders out of the moves: Flycast's stage 2 and the system-files piece change them after this merges.
- Not built: "a pick of `ROMs` counts as enough" (it waits on device check 28).
- Not edited: `tasks/2026-12-22-gc-ps2-rp5.md`, `docs/spec.md`'s Status paragraph, count sentences in shared docs.
- Never `adb`. Never merge, push or rebase. Commits on `claude/dolphin-step-cd06d4`, a subject line only: no body, no trailers.
- Every subagent runs on Opus.
- Both suites are green at the end of each task, on 3.13 and 3.11. In a fresh worktree `uv run` may build its `.venv` on another Python (here 3.14), so name both: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`. They can run at the same time. The baseline is 1209 passed, 1 skipped; after Tasks 0 to 3: 1224, 1259, 1271 and 1281 passed, 1 skipped each (the reviews added tests).

## Review Focus

The inputs the design doesn't spell out that are likeliest to bite a person, each with the test that pins it:

1. You picked `ROMs` when an earlier `plan` said to: the system's folder is asked for, once, and the old pick is left alone (Task 1, `test_a_pick_of_roms_made_as_told_before_…`).
2. The app's list holds folders of your own, or a stale entry past its count: neither hides nor stands in for the one reap wants (Task 1, `test_a_pick_kept_in_a_list_…`, `test_a_folder_in_dolphins_list_…`).
3. `folders.roms` is an SD card's root, which Android's picker refuses: the system's folder under it is still asked for (Task 1, `test_a_cards_root_as_the_rom_folder_…`).
4. The device goes away while reap waits for a first run: the file fails at the first look and the run stops, with no 30 seconds of retries (Task 3, `test_a_device_lost_while_it_waits_…`).
5. An app makes its file only as it closes: it is found after the full wait, not reported missing (Task 3, `test_a_file_an_app_writes_only_as_it_closes_…`).

## Where this plan differs from the design

1. **`binds.device`'s encoder can only be `device_name`** (`DeviceKey` refuses another). The design left it open. The device key has no slot or value to encode, so any other encoder would raise a `ValueError` in the middle of `plan`.
2. **No ROM folder is ever moved, ES-DE's included; ES-DE keeps its warning** (the orchestrator's ruling, after the plan was read). The warning no longer offers `--move-files`. Built as `FolderMove.stays` and `step._to_move`.
3. **A system's own ROM folder isn't recorded under `places` in `state.json`.** That record holds one folder for a place, and only the marker search reads it; these places have no marker.
4. **The rule's test for "the picker moves it" is the place's first mover.** Every `roms` place shipped or designed has the picker as its only mover. A place with a key first keeps `folders.roms`.
5. **Two functions, not one:** `_system_folders(values, table, app, root)`, which the system-files piece calls with its own root, and `_rom_folders`, which adds the two exceptions (no system, a folder set for the app).
6. **`join_and` moves from `places.py` to `wanted.py`,** since `_by_hand` needs it and `places` imports `wanted`. `places` still exports it.
7. **PPSSPP's newest tag is no longer `v1.20.4`.** `v2.0`, `v2.0.1` and `v2.0.2` are out (2.0.2 is of 2026-12-22), and the scanner stops on 2.0.2 (`Core/Config.cpp: the tables no longer has '#define SETTING(a, x) &a, &a.x'`). So `reap-scan apps accept ppsspp` can't be used here; Task 2 says what is.
8. **The stick clicks' names,** `Button L3` and `Button R3` (keycodes 106 and 107), weren't in the research; the Dolphin scanner thread read them from the source, and `DOLPHIN_KEYS` has them.
9. **A fourth backlog line closes:** "2026-10-16 watermelonds-scanner", which asked how ROM folders are told apart.
10. **`--move-files` never moves anything out of a ROM folder reap knows, or a folder that holds one** (`moving._rom_roots`, `_roms_in`), which the design doesn't mention. It knows each app's `folders.roms`, where a frontend's ROM folder is now, and any folder with a system's name. Before this, with RetroArch's saves kept beside the games in `ROMs/snes`, it moved the games too, and the rule makes such a shared folder likelier. The cost: saves in `ROMs/saves` aren't moved either, with a note.
11. **A data folder's pick is listed before the ROM folder's** (`moving._moves`' order, Task 2). PPSSPP is the first app here to get both on a fresh device, and it asks for its data folder first.
12. **Two docs outside the brief's list get one clause each,** `docs/topics/cli.md` (`--move-files`) and `spec.md` feature 12, because the changes would make their sentences untrue.
13. **The device checks (25 to 30) aren't added to `devices.md` here.** They are Dolphin's, and the scanner thread's docs. So `writing.md` says that ES-DE's need is unchecked without linking check 28; the link can go in once that row exists.

## Files

| file | task | change |
|---|---|---|
| `src/reap/appdata/mapping.py` | 0 | `ENCODERS`; `DeviceKey.written_as`; new `_key_paths`; `Binds.slots`; `Mapping.uses`; `check_mapping` |
| `src/reap/settings/encoders.py` | 0 | new `DOLPHIN_KEYS`, `_axis_first`, `_dolphin_expression`; `HANDLERS` |
| `src/reap/settings/wanted.py` | 0, 1 | `_binds`; `_by_hand`, `app_wanted`, `join_and` (moved here) |
| `src/reap/settings/scoped.py` | 1 | new `_system_folders`, `_rom_folders` |
| `src/reap/settings/places.py` | 1 | new `_entries`; `_read`; `FolderMove.stays` |
| `src/reap/settings/moving.py` | 1, 2 | new `_asked`, `_rom_roots`, `_roms_in`; `_moves`, `_left`, `_refusals` |
| `src/reap/state.py` | 1 | `DeviceState.record_listed` |
| `src/reap/commands/plan_apply.py` | 1 | `--move-files`' help text |
| `src/reap/settings/step.py` | 1, 3 | `SettingsStep._work`; new `_to_move`; `_closes`, `_lines`, `plan`, `apply` and `_apply_app`, for ROM folders that stay; `LAUNCH_WAIT`, new `_wait_for`, `SettingsStep._write_files` |
| `src/reap/scan/apps/ppsspp.py` | 2 | new `GAME_BROWSER`, `_android_lines`, `_roms`; `scan` |
| `src/reap/data/apps/ppsspp.scan.json` | 2 | generated: one line, the `roms` place |
| `tests/test_settings_scoped.py` | 1 | new |
| `tests/test_appdata.py`, `test_settings_encoders.py`, `test_settings_wanted.py`, `test_settings_places.py`, `test_settings_step.py`, `test_scan_ppsspp.py` | 0–3 | tests |
| `docs/spec.md`, `docs/architecture.md`, `docs/topics/{writing,settings,scanning,cli}.md`, `tasks/backlog.md` | 0–3 | with the task they belong to |

Each diff below applies with `git apply` on the commit before it. Tasks run in order, since tasks 1 and 3 use Task 0's stand-in for Dolphin in `tests/test_settings_step.py`.

---

### Task 0: The device key, slots with several keys, `dolphin_expression`

**Built 2026-12-22,** with its review's fixes on top of the diffs below: a slot that mixes a list and a name, or names a key twice, is refused with its own message (`_key_paths`); tests pin `_axis_first` itself and more of `DOLPHIN_KEYS`; two doc clauses. The code on the branch is the current one.

**Interfaces:**
- Produces, for the Dolphin scanner thread: a mapping whose `binds.slots.<slot>` is one key path or a list of them, `binds.device: {key, encoder: device_name, written_as: "Android/1/{name}"}`, and the encoder name `dolphin_expression`.
- `_binds` skips every bind when the device key can't be encoded. With `device_name` that only happens where the model has no controller facts, which has its own note above it, so the `except` is a guard for the rule rather than a case that occurs; its test patches the handler.
- Produces: `Binds.slots: dict[str, tuple[tuple[str, ...], ...]]` (always a tuple of key paths once loaded); `DeviceKey(key, encoder, written_as: str | None = None)`; `encoders._axis_first(arrangement: Arrangement | None, slot: str) -> Signal`, for Flycast's encoder; `encoders.DOLPHIN_KEYS: dict[int, str]`, for the scanner's test that the two tables agree.
- Produces, in `tests/test_settings_step.py`: `dolphin_apps(tmp_path) -> Apps`, `dolphin_bench(tmp_path, config=GAMECUBE, outcome="unchanged")`, `DOLPHIN`, `DOLPHIN_INI`, `GCPAD`.

- [x] **Step 1: The docs and the backlog.** Apply:

````diff
diff --git a/docs/architecture.md b/docs/architecture.md
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -106,8 +106,8 @@ pack release ──────fetch──────────────
 | `obtainium/link.py` | the pack as one deep link, and sending it from a staged script | [obtainium.md](topics/obtainium.md#import) |
 | `obtainium/step.py` | `ObtainiumImportStep` | [Steps](#steps) |
 | `settings/formats.py` | the format handlers (`retroarch_cfg`, `ini`, `es_settings_xml`, `es_gamelist_xml`): `parse` a file's bytes into a `Document` that reads, changes and adds keys and renders every other line, ending and byte as it was; `FormatError` | [writing.md](topics/writing.md#encoders-and-formats) |
-| `settings/encoders.py` | the encoders, one handler per `ENCODERS` name in `HANDLERS` (`text`, `keycode`, `device_name`, `ppsspp_binding`): `encode` a value or a slot from the route's `values`, the mapping's `unbound` and the arrangement's slots and pad; `Unencodable`, whose message is the plan's note | [writing.md](topics/writing.md#encoders-and-formats), [scanning.md](topics/scanning.md#appyaml-the-mapping) |
-| `settings/wanted.py` | each app's wanted values: `app_wanted` puts the values in effect through the mapping's routes, the hotkey shape (modifier, chords or neither) and the bind slots, swapped by `SWAP` for `controls.layout: nintendo`, giving `KeyChange`s, `Instruction`s and `Note`s; a `by_hand` block's one instruction per setting; `arrangement_for`, the arrangement the binds use; `absolute`, a `folders.*` value on the device; `Scoped`, which file of a scoped place a change is for (the values that fill its path's placeholders), carried by a `KeyChange` with `below`, what a key the file doesn't hold compares as; `rescope`, an app's changes moved to a core's or a content folder's file; `frontend_changes`, a frontend's emulator label for each enabled system | [writing.md](topics/writing.md#routes), [writing.md](topics/writing.md#hotkeys), [writing.md](topics/writing.md#controller-binds), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
+| `settings/encoders.py` | the encoders, one handler per `ENCODERS` name in `HANDLERS` (`text`, `keycode`, `device_name`, `ppsspp_binding`, `dolphin_expression`): `encode` a value or a slot from the route's `values`, the mapping's `unbound` and the arrangement's slots and pad; `_axis_first`, a slot that sends a key and an axis as its axis, for the encoders that write it so; `Unencodable`, whose message is the plan's note | [writing.md](topics/writing.md#encoders-and-formats), [scanning.md](topics/scanning.md#appyaml-the-mapping) |
+| `settings/wanted.py` | each app's wanted values: `app_wanted` puts the values in effect through the mapping's routes, the hotkey shape (modifier, chords or neither), the device key and the bind slots, swapped by `SWAP` for `controls.layout: nintendo`, giving `KeyChange`s, `Instruction`s and `Note`s; a `by_hand` block's one instruction per setting; `arrangement_for`, the arrangement the binds use; `absolute`, a `folders.*` value on the device; `Scoped`, which file of a scoped place a change is for (the values that fill its path's placeholders), carried by a `KeyChange` with `below`, what a key the file doesn't hold compares as; `rescope`, an app's changes moved to a core's or a content folder's file; `frontend_changes`, a frontend's emulator label for each enabled system | [writing.md](topics/writing.md#routes), [writing.md](topics/writing.md#hotkeys), [writing.md](topics/writing.md#controller-binds), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
 | `settings/places.py` | each place of an app: `locate` says where it is now (`Located`: a key reap reads, the grant table, its `at` here, or its marker in the folders reap knows about), a scoped place's one file at a time, from an `AppContext` (the app's facts, its access, the keys read, its grants, the device's paths, where reap last found it); `switched_off`, the key that keeps a place out of use here, with its value; `move` gives the first mover that works here as a `KeyChange`, an `Instruction` or a `Note`; `FolderMove`, the items a key or a pick leaves in the old folder; `within`, whether one place is inside another by its facts; `system_files`, the one note for an app's system-files places; `volume_of`, `is_volume_root` | [writing.md](topics/writing.md#where-a-place-is-now), [writing.md](topics/writing.md#moving-a-place-to-your-folder), [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
 | `settings/controller.py` | the controller mode: `plan_mode` reads the model's switch into a `ModePlan` (its change and plan line, or the note for no switch), `apply_mode` puts it and reads it back | [writing.md](topics/writing.md#the-controller-mode) |
 | `settings/files.py` | an app's files on the device, a scoped place's by each of its files: `Reads`, each file read and parsed once, with where each place is (and `found`, those it has placed) and whether a path is there; `same`, whether a key holds its wanted value (an absent key as the value below it, its default or the unbound word); `rewrite`, one file with only its managed keys changed, its original kept, pushed beside the old one and copied into it (keeping the app's owner), or a scoped file created, then read back and compared with the bytes pushed; `FileWork`, one file's work, `AppWork`, one app's, which the step, `scoped` and `moving` pass between them, and `shown_name`, a file as `plan` names it | [writing.md](topics/writing.md#the-file-route) |
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -333,7 +333,7 @@ settings:
 | `first_run` | `asks`: what the app's first run asks for, `nothing`, `tap` or `pick` (a folder); `checked_on`: the version name that was checked. Absent: reap treats the first run as one that needs you | the vocabulary; text |
 | `chords` | `takes`: whether the app binds two buttons to one action; `checked_on`. Absent: the app takes no chords | true or false; text |
 | `unbound` | what the app writes for a button bound to nothing, such as RetroArch's `nul`: a file route writes it for a button setting's `none` ([writing.md](writing.md#hotkeys)). The app's word, so it's in its mapping, not in an encoder | text; present exactly when a file route serves a button setting, and no such route's `values` names `none` |
-| `binds` | where reap writes the app's controller binds ([writing.md](writing.md#controller-binds)): `file`, `encoder`, `slots` (each slot's key path, written for `controls.layout: xbox`; `nintendo` swaps the four face slots), and `device` (`key`, `encoder`) for an app that ties its binds to the pad's name, such as Dolphin. Absent: the app gets no binds | `file` is a file place with its own keys and no `scope`; every slot is in the list below, and there is at least one; every key path, the device key's too, is one of that file's keys; the encoders are in the list below |
+| `binds` | where reap writes the app's controller binds ([writing.md](writing.md#controller-binds)): `file`, `encoder`, `slots` (each slot's key path, or a list of key paths that all take its input, such as a GameCube trigger's two; written for `controls.layout: xbox`; `nintendo` swaps the four face slots), and `device` (`key`, `encoder`, and optionally `written_as`) for an app that ties its binds to the pad's name, such as Dolphin. `written_as` is the app's own form around the name, a template over `{name}`: Dolphin's is `Android/1/{name}`. Absent: the app gets no binds | `file` is a file place with its own keys and no `scope`; every slot is in the list below, and there is at least one; every key path, the device key's too, is one of that file's keys; `encoder` is in the list below, and `device`'s is `device_name`; `written_as` holds `{name}` once and no other placeholder |
 | `by_hand` | `where`: every setting of the app is set by hand in the app, there; `checked_on`, where a version was checked. An app with no public source says this instead of routes ([Apps with no public source](#apps-with-no-public-source)); `plan` lists each setting's value once, with where ([writing.md](writing.md#routes)) | text; the mapping then takes no `settings`, `binds`, `unbound` or `emulator`; the one block a mapping with no stored scan may hold |
 | `data_folder.refuse` | a list of `{named, why}`: a last path segment the app treats specially, so a `data_folder` ending in it is refused with `why` ([settings.md](settings.md#an-apps-data-folder)) | the app's data place can move by something other than a launcher |
 | `emulator` | for a frontend, where it keeps each system's emulator ([writing.md](writing.md#a-frontends-emulator-for-each-system)): `file`, `key`, and `prefer`, a map from an app to the label to write where more than one of a system's commands launches that app (aPS3e's three for `ps3`). ES-DE's is `emulator: {file: gamelist.xml, key: [alternativeEmulator, label]}`. Absent: reap writes no emulator | the stored scan lists `systems`; `file` is a file place with its own keys and `scope: system`; `key` is one of its keys, with `values_from: systems`; each `prefer` label is a command of some system in the stored scan (whether that command launches the app is the settings step's to check, and a `prefer` naming none of the commands that do is passed over) |
@@ -371,7 +371,7 @@ file whose keys they take, and the settings step chooses the scoped file for a c
 ([writing.md](writing.md#retroarchs-per-core-and-per-system-files)).
 
 The keys a mapping uses, which the scan's Broken check covers ([The app scan](#the-app-scan)), are every
-file route's key, every bind slot's key, the device key, and the `emulator` block's key.
+file route's key, every key of every bind slot, the device key, and the `emulator` block's key.
 
 The vocabularies are closed in `reap.appdata`, as the stored scan's are:
 
@@ -382,14 +382,20 @@ The vocabularies are closed in `reap.appdata`, as the stored scan's are:
 - **Routes:** `file`, `import`, `automation`, `by_hand`.
 - **Encoders:** `text` (the value, or its `values` entry, as text), `keycode` (the position's keycode on this
   model, as a number; a position that sends only an axis there gets a note naming
-  `reap-scan models probe --slots`), `device_name` (the pad's name on this model) and `ppsspp_binding`
+  `reap-scan models probe --slots`), `device_name` (the pad's name on this model), `ppsspp_binding`
   (PPSSPP's `binding` form: `10-<keycode>` for the first pad, or `10-<4000 + axis*2, +1 if negative>` for an
-  axis direction; a hotkey with a modifier is the two joined by `:`). `keycode` and `ppsspp_binding` write a
-  button set to `none` as the line's `values` entry for `none` where it has one, else as the mapping's
-  `unbound`. An encoder that writes one button (`text`, `keycode`, `device_name`) refuses a two-button chord
-  with a note rather than writing the button alone. Each name has one handler in
-  `reap.settings.encoders`, which a test checks. The list is grown by phase 3, one name per form, as an
-  app's mapping needs a form of its own, such as Dolphin's bind expressions.
+  axis direction; a hotkey with a modifier is the two joined by `:`) and `dolphin_expression` (Dolphin's bind
+  expression, the control's name between backticks: `` `Button A` `` for a keycode, by Dolphin's own name for it, or
+  `` `Axis 17+` `` for an axis direction; a keycode reap has no name for gets a note).
+  - **A slot that sends both a key and an axis,** as the Nova's and the Pocket DMG's triggers do: `dolphin_expression`
+    writes the axis, since a key can't say how far a trigger is pressed; `keycode` and `ppsspp_binding` write the key.
+  - **A button set to `none`:** `keycode`, `ppsspp_binding` and `dolphin_expression` write the line's `values` entry
+    for `none` where it has one, else the mapping's `unbound`.
+  - **A two-button chord:** an encoder that writes one button (`text`, `keycode`, `device_name`,
+    `dolphin_expression`) refuses it with a note rather than writing the button alone.
+
+  Each name has one handler in `reap.settings.encoders`, which a test checks. The list grows by one name per form, as
+  an app's mapping needs a form of its own.
 
 A mapping line is written only when the match is certain, meaning the key's name or label names the
 setting. Otherwise, ask the user, giving the key, its label, and its file and line.
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -401,8 +401,12 @@ How the step writes them:
   north's, and the other way round.
 - **A bind that already holds its value isn't listed,** so an app already set costs nothing.
 - **A model with no controller facts** gives its apps no binds, with a note.
-- **`binds.device`,** the key that ties an app's binds to the pad's name (Dolphin), isn't written yet; no
-  shipped mapping has one.
+- **A slot with several keys** gets its input in each of them: a GameCube trigger has one key for the light press and
+  one for the full press.
+- **An app that ties its binds to one pad** names the pad in a key of its own, the mapping's `binds.device`, such as
+  Dolphin's `Device`. reap writes it with the binds: the pad's name in the arrangement the mode sets, in the form the
+  app has around it (`Android/1/Xbox Wireless Controller`). The app ignores every bind without that key, so where reap
+  can't write it, it writes no bind, with a note.
 
 A wrong full binding can leave an app with no input at all (Dolphin, for example, ties its binds to a
 device name), so `plan` lists every bind before `apply` writes it.
diff --git a/tasks/backlog.md b/tasks/backlog.md
--- a/tasks/backlog.md
+++ b/tasks/backlog.md
@@ -252,8 +252,6 @@ the item, and where the detail is.
 - 2026-10-21 impl-08 → the WatermelonDS work (impl-09 didn't take it): writing.md's "set of folders" rule (every
   grant that is no other place's is a candidate ROM folder) isn't built; the step treats WatermelonDS's ROM folders
   as one folder. (docs/topics/writing.md "Where a place is now")
-- 2026-10-21 impl-08 → Dolphin's mapping: `binds.device`, the key that ties an app's binds to the pad's name, isn't
-  written by the step; no shipped mapping has one. (src/reap/settings/wanted.py, `_binds`)
 - 2026-11-09 impl-09 final review → the core options plan, the core reader's next change: it doesn't strip `/* */`
   block comments; a fact's `where` names the assignment line, not the macro file; a right-hand side that isn't a
   sequence counts as a call under a macro. (src/reap/scan/cores.py)
````

- [x] **Step 2: The failing tests.** Apply:

````diff
diff --git a/tests/test_appdata.py b/tests/test_appdata.py
--- a/tests/test_appdata.py
+++ b/tests/test_appdata.py
@@ -1,5 +1,6 @@
 import json
 import re
+from dataclasses import replace
 
 import pytest
 
@@ -790,7 +791,7 @@ def test_a_mapping_carries_first_run_chords_binds_and_refusals(tmp_path):
         "  hotkeys.save_state: {route: automation, actions: ['input keyevent 82'], check: Saved}\n")
     assert mapping.first_run == FirstRun("pick", "1.22.2") and mapping.chords == Chords(True, "1.22.2")
     assert mapping.unbound == "nul"
-    assert mapping.binds.slots == {"south": ("input_player1_b_btn",), "left_stick_up": ("input_player1_l_y_minus_axis",)}
+    assert mapping.binds.slots == {"south": (("input_player1_b_btn",),), "left_stick_up": (("input_player1_l_y_minus_axis",),)}
     assert mapping.binds.device == DeviceKey(("input_device_p1",), "device_name")
     assert mapping.refusals == (Refusal("PSP", "because"),)
     assert mapping.settings["controls.layout"].values == (("xbox", "false"), ("nintendo", "true"))
@@ -819,6 +820,14 @@ def test_a_mapping_carries_first_run_chords_binds_and_refusals(tmp_path):
     ("unbound: [nul]\n", "unbound: what the app writes for a button bound to nothing is text, not ['nul']"),
     ("binds: {file: retroarch.cfg, encoder: keycode, slots: {c_stick_up: [a]}}\n", "binds: slot must be one of north, south, "),
     ("binds: {file: retroarch.cfg, encoder: keycode, slots: {}}\n", "binds: slots lists at least one slot"),
+    ("binds: {file: retroarch.cfg, encoder: keycode, slots: {l2: []}}\n", "binds: l2: a key is a list of names, not []"),
+    ("binds: {file: retroarch.cfg, encoder: keycode, slots: {l2: [[a], b]}}\n", "binds: l2: a key is a list of names, not [['a'], 'b']"),
+    ("binds: {file: retroarch.cfg, encoder: keycode, slots: {l2: [a]}, device: {key: [d], encoder: keycode}}\n",
+     "binds: device: encoder must be one of device_name, not 'keycode'"),
+    ("binds: {file: retroarch.cfg, encoder: keycode, slots: {l2: [a]}, device: {key: [d], encoder: device_name, written_as: Android/1}}\n",
+     "binds: device: written_as is text holding {name} once and no other placeholder, not 'Android/1'"),
+    ("binds: {file: retroarch.cfg, encoder: keycode, slots: {l2: [a]}, device: {key: [d], encoder: device_name, written_as: 'Android/{n}/{name}'}}\n",
+     "binds: device: written_as is text holding {name} once and no other placeholder, not 'Android/{n}/{name}'"),
     ("data_folder: {refuse: [{named: PSP}]}\n", "data_folder: each refusal has named and why"),
     ("emulator: {file: gamelist.xml}\n", "emulator: Emulator.__init__() missing 1 required positional argument: 'key'"),
     ("emulator: {file: gamelist.xml, key: [a], prefer: {aps3e: [x]}}\n", "emulator: prefer maps an app to a command's label, as text"),
@@ -828,6 +837,21 @@ def test_a_malformed_mapping_block_is_refused_with_its_reason(tmp_path, body, me
         write(tmp_path, body)
 
 
+def test_a_bind_slot_takes_one_key_path_or_a_list_of_them(tmp_path):
+    mapping = write(tmp_path,
+        "binds: {file: retroarch.cfg, encoder: keycode, slots: {south: input_a, east: [Pad, B], l2: [[Pad, L], [Pad, L-Analog]]},\n"
+        "        device: {key: [Pad, Device], encoder: device_name, written_as: 'Android/1/{name}'}}\n")
+    assert mapping.binds.slots == {"south": (("input_a",),), "east": (("Pad", "B"),), "l2": (("Pad", "L"), ("Pad", "L-Analog"))}
+    assert mapping.binds.device == DeviceKey(("Pad", "Device"), "device_name", "Android/1/{name}")
+    assert replace(mapping.binds) == mapping.binds  # the slots it holds are slots it takes
+    assert mapping.uses() == {("retroarch.cfg", key) for key in (("input_a",), ("Pad", "B"), ("Pad", "L"), ("Pad", "L-Analog"), ("Pad", "Device"))}
+    stored = StoredScan("retroarch", Source("r", "v1", "abc"), FACTS)
+    bad = write(tmp_path, "binds: {file: retroarch.cfg, encoder: keycode, slots: {l2: [[input_save_state_btn], [input_save_state_bt]]}}\n")
+    with pytest.raises(ConfigError) as info:  # each of a slot's keys is checked, the second as well as the first
+        check_mapping(bad, stored, SETTINGS)
+    assert str(info.value) == "retroarch.yaml:\n  binds.l2: retroarch.cfg has no key input_save_state_bt (did you mean `input_save_state_btn`?)"
+
+
 def test_a_mapping_holds_only_its_blocks(tmp_path):
     # a misspelt block would otherwise read as absent: here, as an app that takes no chords
     with pytest.raises(ConfigError, match=re.escape("retroarch.yaml: unknown key `chord` (did you mean `chords`?)")):
diff --git a/tests/test_settings_encoders.py b/tests/test_settings_encoders.py
--- a/tests/test_settings_encoders.py
+++ b/tests/test_settings_encoders.py
@@ -3,10 +3,11 @@ import dataclasses
 import pytest
 
 from reap.appdata import ENCODERS, data_dir, load_controller
-from reap.settings.encoders import HANDLERS, Unencodable, encode
+from reap.settings.encoders import DOLPHIN_KEYS, HANDLERS, Unencodable, encode
 
 NOVA = load_controller(data_dir() / "models", "rp-nova")
 THOR = load_controller(data_dir() / "models", "thor")
+RP5 = load_controller(data_dir() / "models", "rp5")
 DMG = load_controller(data_dir() / "models", "pocket-dmg")
 
 
@@ -115,3 +116,32 @@ def test_device_name_without_controller_facts_is_unencodable():
 def test_no_controller_facts_is_unencodable_for_a_keycode():
     with pytest.raises(Unencodable, match="no controller facts"):
         encode("keycode", "south", values=None, unbound="nul", arrangement=None)
+
+
+def dolphin(value, arrangement=RP5.arrangements["xbox"], **kwargs):
+    return encode("dolphin_expression", value, **{"values": None, "unbound": None, "arrangement": arrangement, **kwargs})
+
+
+def test_dolphin_expression_names_a_key_or_an_axis_between_backticks():
+    assert dolphin("south") == "`Button A`" and dolphin("south", RP5.arrangements["retro"]) == "`Button B`"
+    assert dolphin("start") == "`Start`" and dolphin("r1") == "`Button R1`"
+    assert dolphin("l2") == "`Axis 17+`" and dolphin("up") == "`Axis 16-`" and dolphin("right_stick_right") == "`Axis 11+`"
+
+
+def test_dolphin_expression_writes_the_axis_of_a_trigger_that_sends_a_key_too():  # keycode writes the key: 104
+    assert NOVA.arrangements["xbox"].slots["l2"].key == 104
+    assert dolphin("l2", NOVA.arrangements["xbox"]) == "`Axis 23+`" and dolphin("r2", DMG.arrangements["xbox"]) == "`Axis 22+`"
+
+
+def test_dolphin_expression_names_every_keycode_the_models_send_but_the_stick_clicks():
+    models = [load_controller(data_dir() / "models", path.stem) for path in sorted((data_dir() / "models").glob("*.json"))]
+    sent = {signal.key for model in models for arrangement in model.arrangements.values() for signal in arrangement.slots.values() if signal}
+    assert len(models) == 4 and sent - {None} - set(DOLPHIN_KEYS) == {106, 107}
+    with pytest.raises(Unencodable, match="^l3 sends keycode 106, which reap has no Dolphin name for$"):
+        dolphin("l3")
+
+
+def test_dolphin_expression_writes_none_as_the_unbound_word_and_refuses_a_chord():
+    assert dolphin("none", unbound="", chord="select") == ""
+    with pytest.raises(Unencodable, match="^dolphin_expression can't write a two-button chord$"):
+        dolphin("west", chord="select")
diff --git a/tests/test_settings_step.py b/tests/test_settings_step.py
--- a/tests/test_settings_step.py
+++ b/tests/test_settings_step.py
@@ -11,7 +11,9 @@ import pytest
 
 from reap.access import LEGACY, Access
 from reap.apk.inspect import inspect_apk
-from reap.appdata import Alternative, Apps, Build, Facts, Input, Key, Mover, Place, Source, StoredScan, data_dir, save_stored
+from reap.appdata import (
+    Alternative, Apps, Build, Facts, Input, Key, ListRule, Mover, Place, Source, StoredScan, data_dir, save_stored,
+)
 from reap.commands.common import load_configs
 from reap.config.resolve import resolve
 from reap.context import Context
@@ -1471,3 +1473,72 @@ def test_a_library_name_with_spaces_is_quoted_in_commands_and_shown_plain(tmp_pa
     naming = [c for c in b.dev.commands if "Genesis Plus GX" in c]
     quoted = [shlex.quote(p) for p in (folder, path, f"{path}.reap-tmp")]
     assert f"ls -A1 {shlex.quote(folder)}" in naming and all(any(q in c for q in quoted) for c in naming)
+
+
+# A stand-in for Dolphin: the places and keys of its design's excerpt, with its mapping's binds, on the Nova, whose
+# triggers send a key and an axis.
+
+DOLPHIN = "org.dolphinemu.dolphinemu"
+DOLPHIN_CONFIG = f"{STORAGE}/Android/data/{DOLPHIN}/files/Config"
+DOLPHIN_INI, GCPAD = f"{DOLPHIN_CONFIG}/Dolphin.ini", f"{DOLPHIN_CONFIG}/GCPadNew.ini"
+GAMECUBE = "systems: {nintendo_gamecube: {enabled: true}}\n"
+PAD_SLOTS = {  # Dolphin's 20 slots; a trigger has two keys
+    "south": ["Buttons/A"], "east": ["Buttons/B"], "west": ["Buttons/X"], "north": ["Buttons/Y"], "r1": ["Buttons/Z"],
+    "start": ["Buttons/Start"], "l2": ["Triggers/L", "Triggers/L-Analog"], "r2": ["Triggers/R", "Triggers/R-Analog"],
+    **{way: [f"D-Pad/{way.title()}"] for way in ("up", "down", "left", "right")},
+    **{f"{stick}_stick_{way}": [f"{group}/{way.title()}"] for stick, group in (("left", "Main Stick"), ("right", "C-Stick"))
+       for way in ("up", "down", "left", "right")},
+}
+
+
+def dolphin_apps(tmp_path):
+    """The shipped folder table, and `dolphin`: Dolphin.ini with its ROM folder list, GCPadNew.ini with pad 1."""
+    apps_dir = tmp_path / "data" / "apps"
+    apps_dir.mkdir(parents=True)
+    shutil.copy(data_dir() / "folders.json", apps_dir.parent / "folders.json")
+    places = {
+        "Dolphin.ini": Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", "Config/Dolphin.ini"),)),
+        "GCPadNew.ini": Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", "Config/GCPadNew.ini"),)),
+        "data": Place("folder", purpose="data", at=(Alternative("shared", "dolphin-emu", when="path_access"), Alternative("app_external"))),
+        "roms": Place("folder", purpose="roms", at=(Alternative("none"),),
+                      moved_by=(Mover("picker", kept="key", file="Dolphin.ini", key=("General", "ISOPath{n}")),)),
+    }
+    keys = [Key("Dolphin.ini", ("General", "ISOPath{n}"), "picker_uri", default="", list_=ListRule(0, ("General", "ISOPaths")))]
+    keys += [Key("Dolphin.ini", ("General", "ISOPaths"), "int", default="0"), Key("GCPadNew.ini", ("GCPad1", "Device"), "string", default="")]
+    keys += [Key("GCPadNew.ini", ("GCPad1", name), "binding", default="") for names in PAD_SLOTS.values() for name in names]
+    facts = Facts(Build(DOLPHIN, None, 37), "2609b", places, Input("none", None), tuple(keys))
+    save_stored(apps_dir, StoredScan("dolphin", Source("r", "2609b", "c"), facts))
+    slots = "".join(f"    {slot}: [{', '.join(f'[GCPad1, {name}]' for name in names)}]\n" for slot, names in PAD_SLOTS.items())
+    (apps_dir / "dolphin.yaml").write_text(
+        "reviewed: {release: 2609b, commit: c, version: 2609b}\nfirst_run: {asks: nothing, checked_on: 2609b}\n"
+        "binds:\n  file: GCPadNew.ini\n  encoder: dolphin_expression\n"
+        "  device: {key: [GCPad1, Device], encoder: device_name, written_as: 'Android/1/{name}'}\n"
+        f"  slots:\n{slots}settings: {{}}\n"
+    )
+    return Apps(apps_dir)
+
+
+def dolphin_bench(tmp_path, config=GAMECUBE, outcome="unchanged"):
+    """Dolphin on the Nova, scoped storage; the controller mode already set. Installed with its files as its first run
+    leaves them, or, with `outcome="install"`, planned for install and not on the device yet."""
+    dev = nova_device()
+    dev.switch = "1"
+    if outcome == "unchanged":
+        install(dev, DOLPHIN, 37, "2609b", uid=10150)
+        dev.remote_files.update({DOLPHIN_INI: b"[Analytics]\nID = 1\n", GCPAD: b""})
+    apps = [planned(tmp_path, "dolphin", DOLPHIN, outcome=outcome, target_sdk=37, permissions=())]
+    return bench(tmp_path, dev, apps, config=config, step=SettingsStep(apps=dolphin_apps(tmp_path)))
+
+
+def test_dolphins_pad_is_tied_to_this_models_and_written_whole(tmp_path):
+    b = dolphin_bench(tmp_path)
+    plan = b.step.plan(b.run, b.earlier)
+    lines = {key_of(l): l.split(" -> ")[1] for l in set_lines(plan)}
+    assert len(set_lines(plan)) == len(lines) == 23 and plan.problems == []  # the device key, 20 slots, 2 of them with two keys
+    assert key_of(set_lines(plan)[0]) == "GCPad1/Device" and lines["GCPad1/Device"] == "'Android/1/Xbox Wireless Controller'"
+    assert lines["GCPad1/Buttons/A"] == "'`Button A`'" and lines["GCPad1/Main Stick/Left"] == "'`Axis 0-`'"
+    assert lines["GCPad1/Triggers/L"] == lines["GCPad1/Triggers/L-Analog"] == "'`Axis 23+`'"  # not key 104, which it sends too
+    outcomes = b.step.apply(b.run, plan, b.earlier)
+    assert Outcome(True, "dolphin: wrote 23 keys in GCPadNew.ini") in outcomes
+    assert b.dev.remote_files[GCPAD].startswith(b"[GCPad1]\nDevice = Android/1/Xbox Wireless Controller\nButtons/A = `Button A`\n")
+    assert set_lines(b.step.plan(b.run, b.earlier)) == []
diff --git a/tests/test_settings_wanted.py b/tests/test_settings_wanted.py
--- a/tests/test_settings_wanted.py
+++ b/tests/test_settings_wanted.py
@@ -4,9 +4,10 @@ import re
 import pytest
 import yaml
 
-from reap.appdata import Apps, Binds, Mapping, Route, data_dir, load_controller, load_settings
+from reap.appdata import Apps, Binds, DeviceKey, Mapping, Route, data_dir, load_controller, load_settings
 from reap.config.builtin import load_builtin
 from reap.config.settings import effective
+from reap.settings.encoders import HANDLERS, Unencodable
 from reap.settings.wanted import (
     SWAP, Instruction, KeyChange, Note, Scoped, app_wanted, arrangement_for, frontend_changes, rescope,
 )
@@ -191,6 +192,42 @@ def test_binds_without_controller_facts_are_one_note():
     assert not [c for c in got if isinstance(c, KeyChange)]
 
 
+PAD = Binds(
+    "GCPadNew.ini", "dolphin_expression",
+    {"south": ["GCPad1", "Buttons/A"], "east": ["GCPad1", "Buttons/B"], "l2": [["GCPad1", "Triggers/L"], ["GCPad1", "Triggers/L-Analog"]]},
+    device=DeviceKey(("GCPad1", "Device"), "device_name", "Android/1/{name}"),
+)
+
+
+def pad_binds(arrangement, values=None, binds=PAD):
+    """The binds' changes and notes for a made-up app that binds a pad and nothing else."""
+    got = app_wanted("fakeapp", Mapping("fakeapp", None, {}, binds=binds), None, settings, values or eff(), arrangement)
+    return [item for item in got if item != Note("fakeapp: no hotkey keys")]
+
+
+def test_the_device_key_comes_first_and_a_slot_writes_each_of_its_keys():
+    assert [(c.label, c.key[1], c.value) for c in pad_binds(RP5.arrangements["xbox"])] == [
+        ("bind device", "Device", "Android/1/Xbox Wireless Controller"),
+        ("bind south", "Buttons/A", "`Button A`"), ("bind east", "Buttons/B", "`Button B`"),
+        ("bind l2", "Triggers/L", "`Axis 17+`"), ("bind l2", "Triggers/L-Analog", "`Axis 17+`"),
+    ]
+    retro = pad_binds(RP5.arrangements["retro"], eff(**{"controls.layout": "nintendo"}))  # another name, the faces swapped
+    assert [c.value for c in retro][:3] == ["Android/1/Retroid Pocket Controller", "`Button A`", "`Button B`"]
+    plain = pad_binds(RP5.arrangements["xbox"], binds=dataclasses.replace(PAD, device=DeviceKey(("GCPad1", "Device"), "device_name")))
+    assert plain[0].value == "Xbox Wireless Controller"  # no written_as: the name alone
+
+
+def test_no_bind_is_written_without_the_device_key(monkeypatch):
+    assert pad_binds(None) == [Note("fakeapp: no controller facts for this model, so no binds")]
+
+    def refuses(value, **_):
+        raise Unencodable("the pad has no name here")
+
+    monkeypatch.setitem(HANDLERS, "device_name", refuses)
+    assert pad_binds(RP5.arrangements["xbox"]) == [Note("fakeapp: the pad has no name here, so no binds")]
+    assert len(pad_binds(RP5.arrangements["xbox"], binds=dataclasses.replace(PAD, device=None))) == 4  # an app with no device key
+
+
 def test_a_route_that_isnt_built_is_a_note():
     mapping = Mapping("fakeapp", None, {"controls.layout": Route("automation", actions=("input tap 1 1",))})
     got = app_wanted("fakeapp", mapping, None, settings, eff(), None)
````

- [x] **Step 3: See them fail**

Run: `uv run --isolated --python 3.13 pytest -q --continue-on-collection-errors tests/test_appdata.py tests/test_settings_encoders.py tests/test_settings_wanted.py tests/test_settings_step.py`
Expected: 6 failed, 2 errors. `test_settings_encoders.py` and `test_settings_wanted.py` don't import (`DOLPHIN_KEYS`, and `written_as` in the made-up pad). The two rows that refuse `l2: []` and `l2: [[a], b]` pass already: they pin that the list form lets neither in.

- [x] **Step 4: The code.** Apply:

````diff
diff --git a/src/reap/appdata/mapping.py b/src/reap/appdata/mapping.py
--- a/src/reap/appdata/mapping.py
+++ b/src/reap/appdata/mapping.py
@@ -21,7 +21,7 @@ from reap.appdata.settings import Setting
 from reap.errors import ConfigError
 
 ROUTES = ("file", "import", "automation", "by_hand")
-ENCODERS = ("text", "keycode", "device_name", "ppsspp_binding")
+ENCODERS = ("text", "keycode", "device_name", "ppsspp_binding", "dolphin_expression")
 FIRST_RUN = ("nothing", "tap", "pick")
 
 
@@ -134,24 +134,37 @@ class Chords:
 
 @dataclass(frozen=True)
 class DeviceKey:
-    """The key an app ties its binds to the pad's name with, and its encoder."""
+    """The key an app ties its binds to the pad's name with, and its encoder, `device_name`. `written_as` is the app's
+    own form around the name, a template over `{name}`, such as Dolphin's `Android/1/{name}`; None writes the name."""
 
     key: tuple[str, ...]
     encoder: str
+    written_as: str | None = None
 
     def __post_init__(self) -> None:
         object.__setattr__(self, "key", _path(self.key))
-        _check("encoder", self.encoder, ENCODERS)
+        _check("encoder", self.encoder, ("device_name",))
+        form = self.written_as
+        if form is not None and (not isinstance(form, str) or re.findall(r"\{[^{}]*\}", form) != ["{name}"]):
+            raise ValueError(f"written_as is text holding {{name}} once and no other placeholder, not {form!r}")
+
+
+def _key_paths(given: Any) -> tuple[tuple[str, ...], ...]:
+    """A bind slot's key paths: one, as a route's `key` is written, or a list of them, each a list."""
+    if isinstance(given, (list, tuple)) and given and all(isinstance(path, (list, tuple)) for path in given):
+        return tuple(_path(path) for path in given)
+    return (_path(given),)
 
 
 @dataclass(frozen=True)
 class Binds:
-    """Where reap writes the app's controller binds: one file, one encoder, the key path of each slot it binds, and
-    the device key where the app ties its binds to the pad's name."""
+    """Where reap writes the app's controller binds: one file, one encoder, the key paths of each slot it binds (a
+    slot is given one key path or a list of them, and holds a tuple of them), and the device key where the app ties
+    its binds to the pad's name."""
 
     file: str
     encoder: str
-    slots: dict[str, tuple[str, ...]]
+    slots: dict[str, tuple[tuple[str, ...], ...]]
     device: DeviceKey | None = None
 
     def __post_init__(self) -> None:
@@ -159,14 +172,14 @@ class Binds:
             raise ValueError(f"file is text, not {self.file!r}")
         _check("encoder", self.encoder, ENCODERS)
         if not isinstance(self.slots, dict):
-            raise ValueError(f"slots maps each slot to its key path, not {self.slots!r}")
+            raise ValueError(f"slots maps each slot to its key path or paths, not {self.slots!r}")
         if not self.slots:
             raise ValueError("slots lists at least one slot")
-        slots: dict[str, tuple[str, ...]] = {}
+        slots: dict[str, tuple[tuple[str, ...], ...]] = {}
         for slot, key in self.slots.items():
             _check("slot", slot, SLOTS)
             try:
-                slots[slot] = _path(key)
+                slots[slot] = _key_paths(key)
             except ValueError as exc:
                 raise ValueError(f"{slot}: {exc}") from None
         object.__setattr__(self, "slots", slots)
@@ -239,11 +252,11 @@ class Mapping:
     emulator: Emulator | None = None
 
     def uses(self) -> set[tuple[str, tuple[str, ...]]]:
-        """(file, key) for every key the mapping writes: each file route's, each bind slot's, the device key, and the
-        emulator's."""
+        """(file, key) for every key the mapping writes: each file route's, each of a bind slot's, the device key, and
+        the emulator's."""
         used = {(route.file, route.key) for route in self.settings.values() if route.route == "file"}
         if self.binds is not None:
-            used |= {(self.binds.file, key) for key in self.binds.slots.values()}
+            used |= {(self.binds.file, key) for keys in self.binds.slots.values() for key in keys}
             if self.binds.device is not None:
                 used.add((self.binds.file, self.binds.device.key))
         if self.emulator is not None:
@@ -446,7 +459,7 @@ def check_mapping(mapping: Mapping, stored: StoredScan | None, settings: dict[st
             elif problem := scoped_problem(binds.file):
                 problems.append(f"binds: {problem}")
             else:
-                keys = [(f"binds.{slot}", key) for slot, key in binds.slots.items()]
+                keys = [(f"binds.{slot}", key) for slot, paths in binds.slots.items() for key in paths]
                 if binds.device is not None:
                     keys.append(("binds.device", binds.device.key))
                 problems.extend(f"{here}: {problem}" for here, key in keys if (problem := key_problem(binds.file, key)))
diff --git a/src/reap/settings/encoders.py b/src/reap/settings/encoders.py
--- a/src/reap/settings/encoders.py
+++ b/src/reap/settings/encoders.py
@@ -6,11 +6,18 @@ Unencodable, whose message is the note `plan` prints for that setting."""
 from __future__ import annotations
 
 from collections.abc import Callable
+from dataclasses import replace
 from typing import Any
 
 from reap.appdata import SLOTS, Arrangement, Signal, text
 
 _NO_FACTS = "no controller facts for this model"
+# Dolphin's names for the keycodes a pad sends, from KEYCODE_NAMES in its ControllerInterface/Android/Android.cpp
+# (tasks/2026-12-22-dolphin-research.md, H, on 2609b).
+DOLPHIN_KEYS = {
+    96: "Button A", 97: "Button B", 99: "Button X", 100: "Button Y", 102: "Button L1", 103: "Button R1",
+    104: "Button L2", 105: "Button R2", 108: "Start", 109: "Select",
+}
 
 _Values = tuple[tuple[str, str], ...] | None
 
@@ -46,6 +53,13 @@ def _signal(arrangement: Arrangement | None, slot: str) -> Signal:
     return signal
 
 
+def _axis_first(arrangement: Arrangement | None, slot: str) -> Signal:
+    """What `slot` sends, as its axis alone where it sends both a key and an axis (the Nova's and the Pocket DMG's
+    triggers): for an app that reads how far a trigger is pressed, which a key can't say."""
+    signal = _signal(arrangement, slot)
+    return replace(signal, key=None) if signal.axis is not None else signal
+
+
 def _one_button(encoder: str, chord: str | None) -> None:
     """An encoder that writes one button can't write a chord: refused, rather than writing the button bare."""
     if chord is not None:
@@ -91,6 +105,22 @@ def _ppsspp_binding(
     return _binding_input(arrangement, value)
 
 
+def _dolphin_expression(
+    value: Any, *, values: _Values, unbound: str | None, arrangement: Arrangement | None, chord: str | None
+) -> str:
+    """One slot as Dolphin's bind expression: the control's name between backticks, `` `Button A` `` for a key,
+    `` `Axis 17+` `` for an axis and the way it moves."""
+    if value == "none":
+        return _unbound(values, unbound)
+    _one_button("dolphin_expression", chord)
+    signal = _axis_first(arrangement, value)
+    if signal.axis is not None:
+        return f"`Axis {signal.axis}{signal.sign}`"
+    if signal.key not in DOLPHIN_KEYS:
+        raise Unencodable(f"{value} sends keycode {signal.key}, which reap has no Dolphin name for")
+    return f"`{DOLPHIN_KEYS[signal.key]}`"
+
+
 def _device_name(value: Any, *, arrangement: Arrangement | None, chord: str | None, **_: Any) -> str:
     _one_button("device_name", chord)
     if arrangement is None:
@@ -103,6 +133,7 @@ HANDLERS: dict[str, Callable[..., str]] = {
     "keycode": _keycode,
     "device_name": _device_name,
     "ppsspp_binding": _ppsspp_binding,
+    "dolphin_expression": _dolphin_expression,
 }
 
 
diff --git a/src/reap/settings/wanted.py b/src/reap/settings/wanted.py
--- a/src/reap/settings/wanted.py
+++ b/src/reap/settings/wanted.py
@@ -191,8 +191,9 @@ def _no_key_notes(app: str, mapping: Mapping, settings: dict[str, Setting], shap
 
 
 def _binds(app: str, mapping: Mapping, effective: _Effective, arrangement: Arrangement | None) -> list[KeyChange | Note]:
-    """The mapping's bind slots, each as this arrangement's input for it; the four face slots swapped for
-    `controls.layout: nintendo` when the app has no key of its own for the layout."""
+    """The mapping's device key, then its bind slots, each as this arrangement's input for it in every key the slot
+    names; the four face slots swapped for `controls.layout: nintendo` when the app has no key of its own for the
+    layout. Without its device key the app ignores the binds, so where that can't be written none are, with a note."""
     binds = mapping.binds
     if binds is None:
         return []
@@ -200,14 +201,21 @@ def _binds(app: str, mapping: Mapping, effective: _Effective, arrangement: Arran
         return [Note(f"{app}: no controller facts for this model, so no binds")]
     swap = text(effective["controls.layout"][0]) == "nintendo" and "controls.layout" not in mapping.settings
     got: list[KeyChange | Note] = []
-    for slot, key in binds.slots.items():
+    if binds.device is not None:
+        try:
+            name = encode(binds.device.encoder, None, values=None, unbound=None, arrangement=arrangement)
+        except Unencodable as exc:
+            return [Note(f"{app}: {exc}, so no binds")]
+        form = binds.device.written_as or "{name}"
+        got.append(KeyChange(binds.file, binds.device.key, form.replace("{name}", name), "bind device"))
+    for slot, keys in binds.slots.items():
         source = SWAP.get(slot, slot) if swap else slot
         try:
             encoded = encode(binds.encoder, source, values=None, unbound=mapping.unbound, arrangement=arrangement)
         except Unencodable as exc:
             got.append(Note(f"{app} bind {slot}: {exc}"))
             continue
-        got.append(KeyChange(binds.file, key, encoded, f"bind {slot}"))
+        got += [KeyChange(binds.file, key, encoded, f"bind {slot}") for key in keys]
     return got
 
 
````

- [x] **Step 5: Both suites green**

```bash
uv run --isolated --python 3.13 pytest -q
```
```bash
uv run --isolated --python 3.11 pytest -q
```

- [x] **Step 6: Commit, alone, and tell the orchestrator.** The scanner thread's mapping can't load without it.

```bash
git add src tests docs tasks && git commit -m "binds: the device key, slots with several keys, dolphin_expression"
```

---

### Task 1: The ROM folder rule

**Built 2026-12-22,** with the ruling (difference 2) and its review's fixes on top of the diffs below, which are no longer the whole of it: the guard of difference 10, `DeviceState.record_listed` dropping the record of the same folder asked the other way, and a test for each. The code on the branch is the current one.

**Interfaces:**
- Consumes: Task 0's `dolphin_apps` and `dolphin_bench`.
- Produces: `scoped._system_folders(values: dict, table: dict[str, str], app: str, root: str) -> dict[str, str]`, each enabled system `app` runs with `<root>/<its folder>`, in the config's order, a system the table lacks left out. The system-files piece calls it with its own root.
- Produces: `scoped._rom_folders(values, effects, table, app, storage) -> dict[str, str]`, empty where `folders.roms` itself is the folder; `moving._moves(…, move_files, roms)`; `moving._refusals(run, settings, apps, work, works)`; `app_wanted(…, storage=…, roms: list[str] | None = None)`; instruction labels `folders.roms.<system>`.
- Produces, in `tests/test_settings_step.py`: `rom_bench`, `enabled`, `pick_line` and the table test that Task 2 adds PPSSPP's row to.

What each app is asked for (the design's table) is `test_each_app_is_asked_for_its_enabled_systems_own_rom_folders`. ARMSX2, hakuX and Flycast run there on a stand-in holding only a ROM folder until their scans ship; then the same test reads the shipped ones.

- [x] **Step 1: The docs and the backlog.** Apply:

````diff
diff --git a/docs/architecture.md b/docs/architecture.md
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -107,12 +107,12 @@ pack release ──────fetch──────────────
 | `obtainium/step.py` | `ObtainiumImportStep` | [Steps](#steps) |
 | `settings/formats.py` | the format handlers (`retroarch_cfg`, `ini`, `es_settings_xml`, `es_gamelist_xml`): `parse` a file's bytes into a `Document` that reads, changes and adds keys and renders every other line, ending and byte as it was; `FormatError` | [writing.md](topics/writing.md#encoders-and-formats) |
 | `settings/encoders.py` | the encoders, one handler per `ENCODERS` name in `HANDLERS` (`text`, `keycode`, `device_name`, `ppsspp_binding`, `dolphin_expression`): `encode` a value or a slot from the route's `values`, the mapping's `unbound` and the arrangement's slots and pad; `_axis_first`, a slot that sends a key and an axis as its axis, for the encoders that write it so; `Unencodable`, whose message is the plan's note | [writing.md](topics/writing.md#encoders-and-formats), [scanning.md](topics/scanning.md#appyaml-the-mapping) |
-| `settings/wanted.py` | each app's wanted values: `app_wanted` puts the values in effect through the mapping's routes, the hotkey shape (modifier, chords or neither), the device key and the bind slots, swapped by `SWAP` for `controls.layout: nintendo`, giving `KeyChange`s, `Instruction`s and `Note`s; a `by_hand` block's one instruction per setting; `arrangement_for`, the arrangement the binds use; `absolute`, a `folders.*` value on the device; `Scoped`, which file of a scoped place a change is for (the values that fill its path's placeholders), carried by a `KeyChange` with `below`, what a key the file doesn't hold compares as; `rescope`, an app's changes moved to a core's or a content folder's file; `frontend_changes`, a frontend's emulator label for each enabled system | [writing.md](topics/writing.md#routes), [writing.md](topics/writing.md#hotkeys), [writing.md](topics/writing.md#controller-binds), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
-| `settings/places.py` | each place of an app: `locate` says where it is now (`Located`: a key reap reads, the grant table, its `at` here, or its marker in the folders reap knows about), a scoped place's one file at a time, from an `AppContext` (the app's facts, its access, the keys read, its grants, the device's paths, where reap last found it); `switched_off`, the key that keeps a place out of use here, with its value; `move` gives the first mover that works here as a `KeyChange`, an `Instruction` or a `Note`; `FolderMove`, the items a key or a pick leaves in the old folder; `within`, whether one place is inside another by its facts; `system_files`, the one note for an app's system-files places; `volume_of`, `is_volume_root` | [writing.md](topics/writing.md#where-a-place-is-now), [writing.md](topics/writing.md#moving-a-place-to-your-folder), [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
+| `settings/wanted.py` | each app's wanted values: `app_wanted` puts the values in effect through the mapping's routes, the hotkey shape (modifier, chords or neither), the device key and the bind slots, swapped by `SWAP` for `controls.layout: nintendo`, giving `KeyChange`s, `Instruction`s and `Note`s; a `by_hand` block's one instruction per setting, its ROM folder its systems' own; `join_and`, a list in words; `arrangement_for`, the arrangement the binds use; `absolute`, a `folders.*` value on the device; `Scoped`, which file of a scoped place a change is for (the values that fill its path's placeholders), carried by a `KeyChange` with `below`, what a key the file doesn't hold compares as; `rescope`, an app's changes moved to a core's or a content folder's file; `frontend_changes`, a frontend's emulator label for each enabled system | [writing.md](topics/writing.md#routes), [writing.md](topics/writing.md#hotkeys), [writing.md](topics/writing.md#controller-binds), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
+| `settings/places.py` | each place of an app: `locate` says where it is now (`Located`: a key reap reads, your folder among the picks in a list key, the grant table, its `at` here, or its marker in the folders reap knows about), a scoped place's one file at a time, from an `AppContext` (the app's facts, its access, the keys read, its grants, the device's paths, where reap last found it); `switched_off`, the key that keeps a place out of use here, with its value; `move` gives the first mover that works here as a `KeyChange`, an `Instruction` or a `Note`; `FolderMove`, the items a key or a pick leaves in the old folder; `within`, whether one place is inside another by its facts; `system_files`, the one note for an app's system-files places; `volume_of`, `is_volume_root` | [writing.md](topics/writing.md#where-a-place-is-now), [writing.md](topics/writing.md#moving-a-place-to-your-folder), [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
 | `settings/controller.py` | the controller mode: `plan_mode` reads the model's switch into a `ModePlan` (its change and plan line, or the note for no switch), `apply_mode` puts it and reads it back | [writing.md](topics/writing.md#the-controller-mode) |
 | `settings/files.py` | an app's files on the device, a scoped place's by each of its files: `Reads`, each file read and parsed once, with where each place is (and `found`, those it has placed) and whether a path is there; `same`, whether a key holds its wanted value (an absent key as the value below it, its default or the unbound word); `rewrite`, one file with only its managed keys changed, its original kept, pushed beside the old one and copied into it (keeping the app's owner), or a scoped file created, then read back and compared with the bytes pushed; `FileWork`, one file's work, `AppWork`, one app's, which the step, `scoped` and `moving` pass between them, and `shown_name`, a file as `plan` names it | [writing.md](topics/writing.md#the-file-route) |
-| `settings/moving.py` | moving an app's files when a folder changes: `_moves`, each place your folders move, with the key or the instruction that moves it and what it leaves behind; `_refusals`, the folders never moved from, since another place of any app uses them or one of your folders (`_yours`) is in them; `_key_folders` and `_keeping`, the keys held back until a folder's items have all moved; `_move_folders`, `--move-files`' moves, never over a file already there | [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
-| `settings/scoped.py` | the files with one per core, content folder or system (`_scoped`, once the app's own files are there): a frontend's emulator for each enabled system (`_frontend`), and the cores' and systems' files of a layered place (`_layered`, `_core_files`, with `_listed` and `_layers` reading the rest of each core's folder); the helpers that work out which files and values from the config and the facts alone, with no device call: `_written`, `_stacked`, `_enabled`, `_runs`, `_cores`, `_below`, `_sets`, `_no_folder_notes`, which a `by_hand` app gets too, `_no_folder_known`, `_with_settings`, `_level_notes` | [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
+| `settings/moving.py` | moving an app's files when a folder changes: `_moves`, each place your folders move, with the key or the instruction that moves it and what it leaves behind, a picked ROM folder once for each system the app runs (`_asked`); `_refusals`, the folders never moved from, since another place of any app uses them or one of your folders (`_yours`) is in them; `_key_folders` and `_keeping`, the keys held back until a folder's items have all moved; `_move_folders`, `--move-files`' moves, never over a file already there | [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
+| `settings/scoped.py` | the files with one per core, content folder or system (`_scoped`, once the app's own files are there): a frontend's emulator for each enabled system (`_frontend`), and the cores' and systems' files of a layered place (`_layered`, `_core_files`, with `_listed` and `_layers` reading the rest of each core's folder); the helpers that work out which files, folders and values from the config and the facts alone, with no device call: `_written`, `_stacked`, `_enabled`, `_runs`, `_system_folders` (the systems an app runs, each with its folder under a given root), `_rom_folders` (the ROM folders an app is asked for), `_cores`, `_below`, `_sets`, `_no_folder_notes`, which a `by_hand` app gets too, `_no_folder_known`, `_with_settings`, `_level_notes` | [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
 | `settings/step.py` | `SettingsStep`: the controller mode, then each wanted app with a mapping (`AppWork`): its build, its access (predicted in `plan`, read in `apply`), its places, its files, its changes by file; `apply` works each app out again, kept to the files, instructions and moves the plan listed, closes the app (or launches it once for a first run), with `--move-files` moves a key's folder before the file and a pick's after it, holding back a key or a pick whose folder didn't all move, writes each file, and lists and records the instructions | [writing.md](topics/writing.md#the-settings-step), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
 | `pipeline.py` | `default_steps` (the only place the step order lives), `plan_device`, `apply_device`, printing | [Steps](#steps) |
 | `commands/` | `common` (loading config, choosing devices), `devices`, `config_show`, `doctor`, `plan_apply`, `pack` | [cli.md](topics/cli.md) |
diff --git a/docs/spec.md b/docs/spec.md
--- a/docs/spec.md
+++ b/docs/spec.md
@@ -217,7 +217,7 @@ checked, and on which device.
     app fixes stay where it keeps them, and `plan` says where.
   - An app that lets you move its own data folder takes `data_folder`, for example `Emulators/PPSSPP`.
   - When a folder changes, `plan` warns about files left in the old folder, and
-    `reap apply --move-files` moves them.
+    `reap apply --move-files` moves them, but never your ROMs when you pick another ROM folder.
   - Everything merges through the waterfall. Settings are checked against reap's own list, and an app's
     own keys against its stored scan (feature 13).
 - **Why:**
@@ -274,7 +274,8 @@ checked, and on which device.
     system. Such a file that isn't there is created, holding only the keys whose wanted value differs from
     what applies without the file.
   - A folder that only the app's own picker can grant is an instruction. reap creates each folder it
-    moves a place to first, before the pick or the key that moves it.
+    moves a place to first, before the pick or the key that moves it. An app that takes its ROM folder by a pick, or
+    by hand, is asked for each enabled system's own, such as `ROMs/gc`.
   - A setting reap can't write itself is listed with what to do, once for each value it takes.
   - reap keeps a copy of every file before it first changes it.
 - **Why:** it's the same promise as installing:
diff --git a/docs/topics/cli.md b/docs/topics/cli.md
--- a/docs/topics/cli.md
+++ b/docs/topics/cli.md
@@ -29,7 +29,7 @@
   ([retroarch.md](retroarch.md#the-record)).
 - `--move-files`: when a folder setting changes, move the files in the old folder into the new one, never
   over a file already there ([writing.md](writing.md#moving-files-when-a-folder-changes)). Without it,
-  `plan` and `apply` warn about the files left behind.
+  `plan` and `apply` warn about the files left behind. A ROM folder you pick is left out of both.
 
 ## Choosing a device
 
diff --git a/docs/topics/settings.md b/docs/topics/settings.md
--- a/docs/topics/settings.md
+++ b/docs/topics/settings.md
@@ -147,6 +147,10 @@ What each app allows is in its stored scan and mapping ([scanning.md](scanning.m
   [scanning.md](scanning.md#the-folder-table) holds all 49). That's what makes a per-system file of
   RetroArch's a content-folder file, and names ES-DE's system for each of reap's
   ([writing.md](writing.md#es-de-and-retroarchs-cores)).
+- **An app that takes its ROM folder by a pick, or by hand,** is asked for each enabled system's own folder under
+  `folders.roms`, such as `ROMs/gc` for Dolphin, not for `ROMs` itself
+  ([writing.md](writing.md#the-rom-folder-an-app-is-asked-for)). A `folders.roms` you set for that app is used as you
+  wrote it: `apps: {dolphin: {settings: {folders: {roms: ROMs}}}}` asks for `ROMs`.
 - **`device.storage`** is the storage the folders live on, `/storage/emulated/0` unless you say
   otherwise. Set it per device in a profile, for example to an SD card such as `/storage/1234-ABCD`.
   - The default is the path apps write themselves. `/sdcard` is a link to it, and writing another form
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -189,7 +189,8 @@ lasts only until the app next saves: reap writes it like any other key, and `pla
   (for a hotkey on an app that takes chords, `<modifier> + <button>`), and records that it did.
 - **every setting by hand:** an app whose mapping says `by_hand` (DuckStation, NetherSX2: no public source, no
   stored scan yet) gets no file read and no build check; `plan` lists each setting's value once, as
-  `<setting> = <value>, <where>`, and records it as for a by-hand route. A wanted emulator (an app a system
+  `<setting> = <value>, <where>`, and records it as for a by-hand route. Its `folders.roms` names its systems' own
+  folders ([The ROM folder an app is asked for](#the-rom-folder-an-app-is-asked-for)). A wanted emulator (an app a system
   names as its `emulator`) with no mapping at all gets one note: `<app>: reap has no facts about its
   settings`. Any other app with no mapping, such as Obtainium, gets none.
 
@@ -273,7 +274,9 @@ through the pick, on either volume. The app's own folders always are.
 - **Moved by a key reap can read:** that key's value; a relative one is under the data folder. A key that
   is empty, at its stored `default`, or RetroArch's `default` leaves the place to its other movers and its
   `at`.
-- **Moved by the picker, with the pick in a key reap can read:** the URI, decoded.
+- **Moved by the picker, with the pick in a key reap can read:** the URI, decoded. Where the key is a list, each pick
+  adding an entry (Dolphin's `ISOPath{n}`), the place is your folder when one of the entries is exactly that folder, in
+  any order. reap reads such a list and never writes it: an entry without the pick behind it gives the app nothing.
 - **Moved by the picker, with the pick in Android's grant table** (`kept: grant`): the picked folder, read
   from `dumpsys activity permissions` for the app's uid ([devices.md](devices.md#open-checks), check 15).
   A grant whose folder isn't there is ignored: Android keeps a grant on a folder that was renamed or picked
@@ -288,10 +291,9 @@ through the pick, on either volume. The app's own folders always are.
     at its `at` where one holds here, else reap looks for its marker as for a place moved privately (below).
     Unless that finds your folder, the pick is listed as an instruction, once for each text, and recorded.
 
-  Where the place is a set of folders, each pick adding one (WatermelonDS's ROM folders), reap treats it as
-  one folder for now: the grant on your folder is it. Listing every other grant as a candidate ROM folder,
-  which would include a picked folder reap doesn't track (WatermelonDS's DLDI SD card, shader, screenshot
-  and WFC settings folders), isn't built.
+  Where the place is a set of folders, each pick adding one (WatermelonDS's ROM folders), reap asks only whether each
+  folder it wants is among the grants. It leaves the others alone: they are folders you added yourself, or picks of
+  places reap doesn't track.
 - **Moved privately,** by a `preference`, a `first_run` pick, or the picker with the pick kept privately: reap
   can't read the pick. Where one of the place's `at` alternatives holds here, the place is there. Otherwise
   reap looks for evidence: the place's `marker`, in the folders reap knows about:
@@ -326,7 +328,7 @@ needs nothing:
 | `by` | what reap does | it works when |
 |---|---|---|
 | `key` | writes your folder's path, by the file route. reap creates the folder first. On a `list` key, adding your folder to the list isn't built yet: `plan` notes it | the app can reach your folder by path: read for `roms`, read and write for the rest |
-| `picker` | an instruction: `pick <folder> as <app>'s <purpose> folder`. Where the mover `needs` a key's value first, the instruction says what to set before picking. reap creates the folder first, and where the pick is kept in the grant table it reads the pick back on the next run | always, for a folder the picker takes ([install.md](install.md#by-volume) lists the ones it refuses); `plan` notes a refused folder instead |
+| `picker` | an instruction: `pick <folder> as <app>'s <purpose> folder`. Where the mover `needs` a key's value first, the instruction says what to set before picking. reap creates the folder first, and where the pick is kept in the grant table or in a key it can read, it reads the pick back on the next run | always, for a folder the picker takes ([install.md](install.md#by-volume) lists the ones it refuses); `plan` notes a refused folder instead |
 | `preference` | an instruction: `set <app>'s <preference> to <folder> in the app` | always |
 | `first_run` | an instruction for the app's first run: `when <app> first runs, choose <folder> as its <purpose> folder` | only while reap finds the place nowhere, which means the app hasn't run. Once it finds the place, `plan` notes that the folder can't move: reap never clears an app's data |
 | `launcher` | nothing: reap keeps the default | never |
@@ -339,11 +341,40 @@ A place that nothing can move on this device stays put:
   expects them: `<app> expects its system files in <folder>`, or `in a folder you pick in the app`;
 - **otherwise:** `plan` notes where the app keeps it: `<app> keeps its <purpose> in <folder>`.
 
+A ROM folder that moves by the picker is asked for system by system ([The ROM folder an app is asked
+for](#the-rom-folder-an-app-is-asked-for)).
+
 With `--move-files`, the place's contents move too ([Moving files when a folder
 changes](#moving-files-when-a-folder-changes)). For a place moved by hand, the marker moves with the files
 before you've made the change. If the app then recreates its files in the old folder, the next run finds
 both and reports it.
 
+### The ROM folder an app is asked for
+
+An app that takes its ROM folder from Android's picker (a `roms` place whose first mover is the picker), or by hand (a
+mapping's `by_hand` block), is asked for one folder for each enabled system it runs: `folders.roms`, then the system's
+folder in the folder table ([scanning.md](scanning.md#the-folder-table)). Each pick is an instruction of its own; a
+by-hand app gets one line naming them all:
+
+```
+  pick             dolphin        pick /storage/emulated/0/ROMs/gc as dolphin's roms folder
+  pick             dolphin        pick /storage/emulated/0/ROMs/wii as dolphin's roms folder
+  by hand          duckstation    folders.roms = /storage/emulated/0/ROMs/psx, in DuckStation's settings
+```
+
+- **An app that runs no enabled system** is asked for `folders.roms` itself, which covers a frontend such as ES-DE.
+- **A `folders.roms` you set for one app** (`apps.<app>.settings`) is used as you wrote it.
+- **A system the folder table has no folder for** gets the note `<app>: no folder known for <system>; reap-scan folders
+  import`, as for any app that runs it, and the app's other systems are still asked for; with no other, the app is
+  asked for `folders.roms`.
+- **A pick of a ROM folder never moves files:** there is no warning about files left in the old folder, and
+  `--move-files` moves none.
+
+*Why:* ES-DE starts these apps with a document address in the system's own folder, and gives no access with it. Its
+guide says that for most emulators the pick "has to be for the specific system" (`ANDROID.md:49`, v3.5.0). At
+`folders.roms`, an app can also list other systems' discs as its own, and one that doesn't look in subfolders lists
+nothing. That a pick of the system's folder is what ES-DE needs hasn't been checked on a device.
+
 ## Hotkeys
 
 `settings.hotkeys` ([settings.md](settings.md#hotkeys)) reaches each app as the app allows. Its stored
@@ -510,7 +541,8 @@ Pointing an app at a new folder doesn't move what's in the old one: the saves, s
 they were, and the app stops seeing them. This applies to any folder setting, a `folders.*` value or an
 app's `data_folder`, whose place moves by a key or a pick ([Moving a place to your
 folder](#moving-a-place-to-your-folder)), when the folder the app uses now is there and holds anything. A
-key's move counts only when the key is written in this run.
+key's move counts only when the key is written in this run. A pick of a ROM folder is the exception: it leaves nothing
+behind and moves nothing ([The ROM folder an app is asked for](#the-rom-folder-an-app-is-asked-for)).
 
 - **By default, reap warns.** `plan` names the old folder and how many items it holds (a file or a folder
   directly in it, each counting as one), and that the app won't see them after the change:
@@ -524,8 +556,8 @@ key's move counts only when the key is written in this run.
   is made: once for a key, and on every run for a pick you haven't made yet. A folder reap can't list gets a
   note, `<app>: can't list <old>, so reap can't say what's left in it: <why>`.
 - **A folder that holds more than the moving place is never moved from.** The old folder may be, or hold,
-  another of your folders (a `folders.*` value or an app's `data_folder`) or another place of any app in this
-  run, one that isn't inside the moving place (ES-DE's `es_settings.xml` is inside its data folder) and isn't
+  another of your folders (a `folders.*` value, an app's `data_folder`, or a system's folder under
+  `folders.roms`, which holds its ROMs) or another place of any app in this run, one that isn't inside the moving place (ES-DE's `es_settings.xml` is inside its data folder) and isn't
   moving to the same folder. Then reap can't tell the moving place's items from the rest: PPSSPP's data
   folder picked as `Emulation` holds `Emulation/roms`, and two keys at one folder share it when only one
   moves. A volume's root is one case: it holds everything on the volume, and is never listed. In place of
@@ -608,8 +640,9 @@ isn't a failure, so the run's exit code doesn't change.
   instruction `apply` listed (a by-hand setting, a folder to pick, a preference to set):
   - `first_install_time`: the app's `firstInstallTime` when the records were made;
   - `listed.<setting>`: `text`, the instruction as `plan` printed it, and `at`, when it was listed. A
-    folder move is recorded under its purpose's setting (`folders.roms`, or `folders.<purpose>.<place>`
-    where the app has more than one place of that purpose), or `data_folder`.
+    folder move is recorded under its purpose's setting (`folders.saves`, or `folders.<purpose>.<place>`
+    where the app has more than one place of that purpose), or `data_folder`. A ROM folder asked for a system adds
+    the system: `folders.roms.nintendo_gamecube`.
 
   The text is what's compared: an instruction is listed again when its text differs from the one recorded,
   so a new value, a new modifier for a chord, or a new `where` in the mapping lists it once more. An app
@@ -619,7 +652,7 @@ isn't a failure, so the run's exit code doesn't change.
 - **`places` in `state.json`,** by app key and place, for each place of a purpose you set a folder for
   (and the data place, when you set `data_folder`) that reap found by its marker, a grant or a key:
   `found`, the folder, and `at`, when. It's something reap saw, not something it asked for, and the marker
-  search looks there next time.
+  search looks there next time. A system's own ROM folder isn't recorded: the place is then several folders, not one.
 - **Originals,** in `var/devices/<serial>/originals/<package>/<path on the device>`: each file as it
   was before reap first changed it. reap never overwrites an original.
 
diff --git a/tasks/backlog.md b/tasks/backlog.md
--- a/tasks/backlog.md
+++ b/tasks/backlog.md
@@ -75,8 +75,6 @@ the item, and where the detail is.
 - 2026-10-13 app-configuration: ES-DE's custom systems: does reap write `custom_systems/es_systems.xml` (a system's
   folder on another volume), or leave ES-DE's systems as bundled? (tasks/2026-10-13-app-configuration.md,
   2026-10-14-esde-research.md)
-- 2026-10-16 watermelonds-scanner: `writing.md:174-175` ends "you say which are ROM folders" without a mechanism
-  (`settings.folders.roms` takes one path); for phase 3's gate. (tasks/2026-10-16-watermelonds-scanner-run.md)
 - 2026-10-16 watermelonds-scanner: two parked reader rules: a typed `android:persistent="false"` element is dropped
   without looking for its writer; a list with no arrays is a `string` without the design view's class condition.
   (tasks/2026-10-16-watermelonds-scanner-run.md)
@@ -249,9 +247,6 @@ the item, and where the detail is.
 - 2026-10-21 impl-08 → RetroArch's next accept: RetroArch's path keys carry no `default` in its stored scan, so
   `places.py` treats RetroArch's word `default` as "unset" for every app's key mover, not only RetroArch's.
   (src/reap/settings/places.py:25)
-- 2026-10-21 impl-08 → the WatermelonDS work (impl-09 didn't take it): writing.md's "set of folders" rule (every
-  grant that is no other place's is a candidate ROM folder) isn't built; the step treats WatermelonDS's ROM folders
-  as one folder. (docs/topics/writing.md "Where a place is now")
 - 2026-11-09 impl-09 final review → the core options plan, the core reader's next change: it doesn't strip `/* */`
   block comments; a fact's `where` names the assignment line, not the macro file; a right-hand side that isn't a
   sequence counts as a call under a macro. (src/reap/scan/cores.py)
````

- [x] **Step 2: The failing tests.** Apply:

````diff
diff --git a/tests/test_settings_places.py b/tests/test_settings_places.py
--- a/tests/test_settings_places.py
+++ b/tests/test_settings_places.py
@@ -3,7 +3,7 @@ import re
 import pytest
 
 from reap.access import LEGACY, SCOPED, Access
-from reap.appdata import Alternative, Apps, Build, Condition, Facts, Mover, Place, data_dir
+from reap.appdata import Alternative, Apps, Build, Condition, Facts, Key, ListRule, Mover, Place, data_dir
 from reap.settings.places import AppContext, Located, absolute, locate, move, switched_off, system_files, volume_of
 from reap.settings.wanted import Instruction, KeyChange, Note, Scoped
 
@@ -346,3 +346,35 @@ def test_a_grant_whose_folder_is_gone_is_ignored():  # design decision 9: a rena
     ctx = esde_ctx(data_folder=f"{STORAGE}/Old-ES-DE", grants=[f"{STORAGE}/Old-ES-DE", f"{STORAGE}/ES-DE"],
                    exists={f"{STORAGE}/ES-DE", f"{STORAGE}/ES-DE/settings/es_settings.xml"})
     assert locate(ctx, "data").path == f"{STORAGE}/ES-DE"
+
+
+def listing(count, held, wanted=f"{STORAGE}/ROMs/gc"):
+    """Where a ROM folder whose picks are kept in a list key is, for `held`, the list's file as `{name: value}`."""
+    path = ("General", "ISOPath{n}")
+    facts = Facts(
+        build=Build("org.example.app", None, None), version="1", input=None,
+        places={
+            "app.ini": Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "app.ini"),)),
+            "roms": Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="key", file="app.ini", key=path),)),
+        },
+        keys=(Key("app.ini", path, "picker_uri", default="", list_=ListRule(0, count)), Key("app.ini", ("General", "ISOPaths"), "int")),
+    )
+    ctx = context("example", facts=facts, folders={"roms": wanted}, read_key=lambda file, key: held.get(key[1]))
+    return locate(ctx, "roms")
+
+
+def test_a_pick_kept_in_a_list_is_found_among_its_entries():
+    tree = "content://com.android.externalstorage.documents/tree/"
+    gc, wii, card = f"{tree}primary%3AROMs%2Fgc", f"{tree}primary%3AROMs%2Fwii", f"{tree}1234-ABCD%3AROMs%2Fgc"
+    found, unknown = Located("roms", f"{STORAGE}/ROMs/gc", "primary", "key"), Located("roms", None, "primary", "unknown")
+    counted = ("General", "ISOPaths")
+    assert listing(counted, {"ISOPaths": "2", "ISOPath0": wii, "ISOPath1": gc}) == found  # in any order
+    assert listing(counted, {"ISOPaths": "2", "ISOPath1": gc}) == found  # past a number that isn't there
+    assert listing(counted, {"ISOPaths": "1", "ISOPath0": wii, "ISOPath1": gc}) == unknown  # past the count: not in the list
+    assert listing(counted, {"ISOPaths": "1", "ISOPath0": f"{tree}primary%3AROMs"}) == unknown  # the folder above isn't it
+    for held in ({}, {"ISOPath0": gc}, {"ISOPaths": "", "ISOPath0": gc}, {"ISOPaths": "-1", "ISOPath0": gc}):
+        assert listing(counted, held) == unknown, held  # no count reap can read
+    assert listing(counted, {"ISOPaths": "1", "ISOPath0": card}, wanted="/storage/1234-ABCD/ROMs/gc").volume == "removable"
+    assert listing(2, {"ISOPath1": gc}) == found and listing(1, {"ISOPath1": gc}) == unknown  # a fixed number of them
+    assert listing(None, {"ISOPath0": wii, "ISOPath1": gc}) == found  # no count: up to the first that isn't there
+    assert listing(None, {"ISOPath1": gc}) == unknown
diff --git a/tests/test_settings_scoped.py b/tests/test_settings_scoped.py
new file mode 100644
--- /dev/null
+++ b/tests/test_settings_scoped.py
@@ -0,0 +1,30 @@
+"""Which systems' folders an app is asked for (docs/topics/writing.md#the-rom-folder-an-app-is-asked-for), from the
+config and the folder table alone."""
+
+from reap.settings.scoped import _rom_folders, _system_folders
+
+STORAGE = "/storage/emulated/0"
+TABLE = {"nintendo_gamecube": "gc", "nintendo_wii": "wii", "sony_playstation": "psx"}
+VALUES = {"systems": {
+    "nintendo_wii": {"enabled": True, "emulator": "dolphin"},
+    "nintendo_gamecube": {"enabled": True, "emulator": "dolphin"},
+    "sony_playstation": {"enabled": False, "emulator": "duckstation"},
+    "made_up": {"enabled": True, "emulator": "dolphin"},
+}}
+
+
+def test_an_apps_enabled_systems_each_with_its_folder_under_a_root():
+    assert list(_system_folders(VALUES, TABLE, "dolphin", f"{STORAGE}/BIOS").items()) == [  # the config's order, any root
+        ("nintendo_wii", f"{STORAGE}/BIOS/wii"), ("nintendo_gamecube", f"{STORAGE}/BIOS/gc"),
+    ]  # made_up isn't in the table
+    assert _system_folders(VALUES, TABLE, "duckstation", STORAGE) == {} == _system_folders(VALUES, TABLE, "esde", STORAGE)
+
+
+def test_the_rom_folders_are_the_systems_own_unless_the_app_sets_one():
+    def folders(value, where, app="dolphin", storage=STORAGE):
+        return _rom_folders(VALUES, {"folders.roms": (value, where)}, TABLE, app, storage)
+
+    assert list(folders("ROMs/", "settings", storage=f"{STORAGE}/").values()) == [f"{STORAGE}/ROMs/wii", f"{STORAGE}/ROMs/gc"]
+    assert list(folders("/storage/1234-ABCD/Games", "settings").values())[0] == "/storage/1234-ABCD/Games/wii"
+    assert folders("ROMs", "apps.dolphin.settings") == {}  # as you wrote it
+    assert folders("ROMs", "settings", app="esde") == {}  # it runs no system
diff --git a/tests/test_settings_step.py b/tests/test_settings_step.py
--- a/tests/test_settings_step.py
+++ b/tests/test_settings_step.py
@@ -1542,3 +1542,141 @@ def test_dolphins_pad_is_tied_to_this_models_and_written_whole(tmp_path):
     assert Outcome(True, "dolphin: wrote 23 keys in GCPadNew.ini") in outcomes
     assert b.dev.remote_files[GCPAD].startswith(b"[GCPad1]\nDevice = Android/1/Xbox Wireless Controller\nButtons/A = `Button A`\n")
     assert set_lines(b.step.plan(b.run, b.earlier)) == []
+
+
+# The ROM folder each app is asked for (writing.md#the-rom-folder-an-app-is-asked-for).
+
+ROMS = f"{STORAGE}/ROMs"
+
+
+def rom_lines(plan):
+    return [l for l in plan.lines if " roms folder" in l or "folders.roms" in l]
+
+
+def pick_line(app, folder):
+    return f"  {'pick':<16} {app:<14} pick {folder} as {app}'s roms folder"
+
+
+def by_hand_line(app, folder, where):
+    return f"  {'by hand':<16} {app:<14} folders.roms = {folder}, in {where}'s settings"
+
+
+def rom_bench(tmp_path, app, config, grants=()):
+    """`app` installed with scoped storage and `grants` picked, the controller mode already set: from its shipped facts,
+    or, for an app that ships none yet, a stand-in whose one place is a ROM folder kept in the grant table."""
+    apps = Apps()
+    if app == "dolphin":
+        apps = dolphin_apps(tmp_path)
+    elif apps.mapping(app) is None:
+        apps_dir = tmp_path / "data" / "apps"
+        apps_dir.mkdir(parents=True)
+        shutil.copy(data_dir() / "folders.json", apps_dir.parent / "folders.json")
+        roms = Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
+        facts = Facts(Build(f"org.example.{app}", None, 34), "1.0", {"roms": roms}, None, ())
+        save_stored(apps_dir, StoredScan(app, Source("r", "v1", "c"), facts))
+        (apps_dir / f"{app}.yaml").write_text("reviewed: {release: v1, commit: c, version: '1.0'}\nsettings: {}\n")
+        apps = Apps(apps_dir)
+    dev = nova_device()
+    dev.switch = "1"
+    package = f"org.example.{app}"
+    install(dev, package, 34, "1.0", uid=10160)
+    held = "".join(f"    UriPermission{{1a2b {TREE}{grant} [user 0]}}\n" for grant in grants)
+    dev.grant_table = f"  * UID 10160 holds:\n{held}"
+    dev.remote_dirs.update({ROMS, *(f"{ROMS}/{name}" for name in ("nds", "gc", "wii", "naomi"))})
+    return bench(tmp_path, dev, [planned(tmp_path, app, package, target_sdk=34, permissions=())], config=config, step=SettingsStep(apps=apps))
+
+
+def enabled(*systems, **emulators):
+    entries = [f"{system}: {{enabled: true}}" for system in systems]
+    entries += [f"{system}: {{enabled: true, emulator: {emulator}}}" for system, emulator in emulators.items()]
+    return f"systems: {{{', '.join(entries)}}}\n"
+
+
+@pytest.mark.parametrize("app, config, lines", [
+    ("dolphin", enabled("nintendo_gamecube"), [pick_line("dolphin", f"{ROMS}/gc")]),
+    ("dolphin", enabled("nintendo_gamecube", "nintendo_wii"), [pick_line("dolphin", f"{ROMS}/gc"), pick_line("dolphin", f"{ROMS}/wii")]),
+    ("watermelonds", enabled("nintendo_ds"), [pick_line("watermelonds", f"{ROMS}/nds")]),
+    ("melonds", enabled(nintendo_ds="melonds"), [pick_line("melonds", f"{ROMS}/nds")]),
+    ("duckstation", enabled("sony_playstation"), [by_hand_line("duckstation", f"{ROMS}/psx", "DuckStation")]),
+    ("nethersx2", enabled(sony_playstation_2="nethersx2"), [by_hand_line("nethersx2", f"{ROMS}/ps2", "NetherSX2")]),
+    ("armsx2", enabled("sony_playstation_2"), [pick_line("armsx2", f"{ROMS}/ps2")]),
+    ("hakux", enabled("microsoft_xbox"), [pick_line("hakux", f"{ROMS}/xbox")]),
+    ("flycast", enabled("sega_dreamcast", "sega_naomi"), [pick_line("flycast", f"{ROMS}/dreamcast"), pick_line("flycast", f"{ROMS}/naomi")]),
+    ("esde", enabled("nintendo_gamecube"), []),  # it runs no system: ROMs, where it is by default
+    ("esde", enabled("nintendo_gamecube") + "settings: {folders: {roms: Games}}\n", [pick_line("esde", f"{STORAGE}/Games")]),
+])
+def test_each_app_is_asked_for_its_enabled_systems_own_rom_folders(tmp_path, app, config, lines):
+    b = rom_bench(tmp_path, app, config)
+    plan = b.step.plan(b.run, b.earlier)
+    assert sorted(rom_lines(plan)) == sorted(lines)
+    b.step.apply(b.run, plan, b.earlier)
+    assert all(f"mkdir -p {l.split('pick ')[-1].split(' as ')[0]}" in b.dev.commands for l in lines if "by hand" not in l)
+    assert rom_lines(b.step.plan(b.run, b.earlier)) == []  # each listed once
+
+
+def test_a_rom_folder_set_for_the_app_or_one_with_no_system_enabled_is_the_folder_as_written(tmp_path):
+    own = enabled("nintendo_ds") + "apps: {watermelonds: {settings: {folders: {roms: ROMs/ds}}}}\n"
+    for name, config, folder in (("own", own, f"{ROMS}/ds"), ("none", "apps: {watermelonds: {install: true}}\n", ROMS)):
+        b = rom_bench(tmp_path / name, "watermelonds", config)
+        plan = b.step.plan(b.run, b.earlier)
+        assert rom_lines(plan) == [pick_line("watermelonds", folder)], name
+        b.step.apply(b.run, plan, b.earlier)
+        assert "folders.roms" in b.run.state.listed("watermelonds"), name
+
+
+def test_a_cards_root_as_the_rom_folder_is_picked_system_by_system(tmp_path):  # the picker refuses the root itself
+    card = enabled("nintendo_ds") + "settings: {folders: {roms: /storage/1234-ABCD}}\n"
+    b = rom_bench(tmp_path, "watermelonds", card)
+    plan = b.step.plan(b.run, b.earlier)
+    assert rom_lines(plan) == [pick_line("watermelonds", "/storage/1234-ABCD/nds")]
+    assert not any("the picker refuses it" in note for note in plan.notes)
+
+
+def test_a_pick_of_roms_made_as_told_before_gets_the_systems_folder_and_its_grant_settles_it(tmp_path):
+    b = rom_bench(tmp_path, "watermelonds", enabled("nintendo_ds"), grants=["primary%3AROMs"])
+    b.run.state.record_listed("watermelonds", "folders.roms", f"pick {ROMS} as watermelonds's roms folder", INSTALLED)
+    plan = b.step.plan(b.run, b.earlier)
+    assert rom_lines(plan) == [pick_line("watermelonds", f"{ROMS}/nds")]
+    assert not any("ROMs won't be seen" in l for l in plan.lines)
+    b.dev.grant_table += f"    UriPermission{{3c4d {TREE}primary%3AROMs%2Fnds [user 0]}}\n"  # you pick it: it adds a folder
+    assert rom_lines(b.step.plan(b.run, b.earlier)) == []
+
+
+def test_a_folder_in_dolphins_list_is_picked_and_the_other_systems_is_still_asked_for(tmp_path):
+    b = dolphin_bench(tmp_path, config=enabled("nintendo_gamecube", "nintendo_wii"))
+    b.dev.remote_files[DOLPHIN_INI] = f"[General]\nISOPaths = 2\nISOPath0 = {TREE}primary%3AMine\nISOPath1 = {TREE}primary%3AROMs%2Fgc\n".encode()
+    plan = b.step.plan(b.run, b.earlier)
+    assert rom_lines(plan) == [pick_line("dolphin", f"{ROMS}/wii")]
+    b.step.apply(b.run, plan, b.earlier)
+    assert list(b.run.state.listed("dolphin")) == ["folders.roms.nintendo_wii"]
+    assert DOLPHIN_INI not in [path.removesuffix(".reap-tmp") for path in b.dev.pushed]  # read, never written
+
+
+def test_a_rom_pick_moves_no_files_and_warns_of_none(tmp_path):
+    b = esde_bench(tmp_path, SNES + "settings: {folders: {roms: Games}}\n")
+    b.dev.remote_files[f"{ROMS}/snes/a.sfc"] = b"rom"
+    for step in (SettingsStep(), SettingsStep(move_files=True)):
+        plan = step.plan(b.run, b.earlier)
+        assert rom_lines(plan) == [pick_line("esde", f"{STORAGE}/Games")] and len(plan.lines) == 1
+    step.apply(b.run, plan, b.earlier)
+    assert f"{ROMS}/snes/a.sfc" in b.dev.remote_files and not any(c.startswith("mv ") for c in b.dev.commands)
+
+
+def test_a_folder_of_roms_is_never_moved_from_though_an_app_keeps_its_saves_there(nova, tmp_path):
+    games = f"{ROMS}/snes"
+    nova.dev.remote_files[CFG_PATH] = CFG.replace(b'"default"', f'"{games}"'.encode())
+    nova.dev.remote_files.update({f"{games}/a.sfc": b"rom", f"{games}/a.srm": b"save"})
+    b = bench(tmp_path / "beside", nova.dev, nova.earlier["apps"].data, step=SettingsStep(move_files=True))
+    plan = b.step.plan(b.run, b.earlier)
+    assert f"retroarch's saves folder, {games}, also holds the ROMs of nintendo_snes: reap doesn't count or move what's in it" in plan.notes
+    assert any(key_of(l) == "savefile_directory" for l in set_lines(plan))  # the change is still made
+    b.step.apply(b.run, plan, b.earlier)
+    assert {f"{games}/a.sfc", f"{games}/a.srm"} <= set(b.dev.remote_files) and not any(c.startswith("mv ") for c in b.dev.commands)
+
+
+def test_a_system_the_folder_table_lacks_is_a_note_and_the_others_are_asked_for(tmp_path, monkeypatch):
+    b = dolphin_bench(tmp_path, config=enabled("nintendo_gamecube", "nintendo_wii"))
+    monkeypatch.setattr(b.step.apps, "folders", lambda: {"nintendo_gamecube": "gc"})
+    plan = b.step.plan(b.run, b.earlier)
+    assert rom_lines(plan) == [pick_line("dolphin", f"{ROMS}/gc")]
+    assert "dolphin: no folder known for nintendo_wii; reap-scan folders import" in plan.notes
diff --git a/tests/test_settings_wanted.py b/tests/test_settings_wanted.py
--- a/tests/test_settings_wanted.py
+++ b/tests/test_settings_wanted.py
@@ -183,6 +183,17 @@ def test_a_by_hand_block_shows_folders_on_this_storage_and_an_absolute_one_as_gi
     assert all(i.folder is None for i in got)
 
 
+def test_a_by_hand_block_names_each_rom_folder_the_app_is_asked_for():
+    def roms(*folders):
+        got = app_wanted("nethersx2", apps.mapping("nethersx2"), None, settings, eff(), None, roms=list(folders))
+        assert len(got) == 12
+        return next(i.text for i in got if i.label == "folders.roms")
+
+    assert roms("/r/ps2") == "folders.roms = /r/ps2, in NetherSX2's settings"
+    assert roms("/r/a", "/r/b", "/r/c") == "folders.roms = /r/a, /r/b and /r/c, in NetherSX2's settings"
+    assert roms() == "folders.roms = /storage/emulated/0/ROMs, in NetherSX2's settings"
+
+
 def test_binds_without_controller_facts_are_one_note():
     got = wanted("retroarch")
     assert notes(got) == [  # the modifier can't be written, so neither are its hotkeys: one note for them
````

- [x] **Step 3: See them fail**

Run: `uv run --isolated --python 3.13 pytest -q --continue-on-collection-errors tests/test_settings_scoped.py tests/test_settings_wanted.py tests/test_settings_places.py tests/test_settings_step.py`
Expected: 17 failed, 1 error (`test_settings_scoped.py` doesn't import). ES-DE's two rows and `test_a_rom_folder_set_for_the_app_…` pass already: they pin what stays as it is.

- [x] **Step 4: The code.** Apply:

````diff
diff --git a/src/reap/settings/moving.py b/src/reap/settings/moving.py
--- a/src/reap/settings/moving.py
+++ b/src/reap/settings/moving.py
@@ -18,7 +18,7 @@ from reap.install.apply import NOT_ATTEMPTED
 from reap.run import DeviceRun, Outcome
 from reap.settings.files import AppWork, FileWork, Reads, _listing, _lost
 from reap.settings.places import (
-    SYSTEM_PURPOSES, FolderMove, Located, is_volume_root, move, system_files, within,
+    SYSTEM_PURPOSES, AppContext, FolderMove, Located, is_volume_root, locate, move, system_files, within,
 )
 from reap.settings.wanted import Instruction, KeyChange, Note, absolute
 
@@ -74,27 +74,46 @@ def _names(dev: DeviceLike, old: str, new: str) -> list[str]:
     return [name for name in _listing(dev, old) if not f"{new}/".startswith(f"{old}/{name}/")]
 
 
+def _asked(ctx: AppContext, purpose: str, folder: str, roms: dict[str, str]) -> list[tuple[str, str | None, str]]:
+    """Each place of `purpose`, with a folder it's wanted in and the system that folder is for: a ROM folder that moves
+    by the picker first is wanted in each system's own (`roms`), where there are any; any other place in the one folder
+    you set, for no system."""
+    got: list[tuple[str, str | None, str]] = []
+    for name, place in ctx.facts.places.items():
+        if place.purpose == purpose:
+            picked = purpose == "roms" and bool(place.moved_by) and place.moved_by[0].by == "picker"
+            got += [(name, *asked) for asked in (roms.items() if picked and roms else [(None, folder)])]
+    return got
+
+
 def _moves(
     reads: Reads, work: AppWork, recorded: dict[str, str], held: dict[str, str], pending: dict[str, str],
-    move_files: bool,
+    move_files: bool, roms: dict[str, str],
 ) -> list[KeyChange | Instruction]:
     """Each place of a purpose you set a folder for (and the data place, with a data_folder), moved there by the
     first of its movers that works: a key to write or an instruction, and what it leaves behind in `work.moves`;
     a note goes to `work.notes`, the system-files places' as one note for the app. A place whose items moved to
     your folder before you picked it (its pick `recorded`, its marker there) goes in `pending`, with a note.
-    `move_files` is --move-files."""
+    `move_files` is --move-files. `roms` holds the ROM folder of each system the app runs, which a ROM folder that
+    moves by the picker is asked for one by one, each its own instruction; a pick of a ROM folder leaves nothing
+    behind, since a set of folders is no one folder to move from, and the ROMs are every app's."""
     ctx = reads.ctx
     wanted = [*ctx.folders.items(), *([("data", ctx.data_folder)] if ctx.data_folder else [])]
     got: list[KeyChange | Instruction] = []
     system: list[Located] = []
     for purpose, folder in wanted:
-        for name in [name for name, place in ctx.facts.places.items() if place.purpose == purpose]:
-            located = reads.located(name)
+        for name, rom_system, target in _asked(ctx, purpose, folder, roms):
+            if rom_system is None:
+                located = reads.located(name)
+            else:  # where that folder is wanted: found when it's among the picked ones
+                located = locate(replace(ctx, folders={**ctx.folders, purpose: target}), name)
             if located.note:
                 work.notes.append(located.note)
-            if located.path is not None and located.how in _FOUND:
+            if rom_system is None and located.path is not None and located.how in _FOUND:
                 work.found[name] = located.path
-            moved = move(ctx, name, located, folder)
+            moved = move(ctx, name, located, target)
+            if rom_system is not None and isinstance(moved, Instruction):
+                moved = replace(moved, label=f"{moved.label}.{rom_system}")
             if purpose in SYSTEM_PURPOSES and isinstance(moved, Note):
                 system.append(located)
             elif isinstance(moved, Note):
@@ -107,7 +126,7 @@ def _moves(
                     pending[name] = moved.folder
                     work.notes.append(f"{work.key}: {name}'s files are in {moved.folder}; pick it in the app before"
                                       " its settings can be written")
-                else:
+                elif purpose != "roms" or isinstance(moved, KeyChange):
                     _left(reads, work, name, located, moved, held, move_files)
     if system:
         work.notes.append(system_files(ctx.app, system).text)
@@ -144,9 +163,10 @@ def _left(
         work.moves.append(FolderMove(work.key, name, old, new, count, by))
 
 
-def _yours(run: DeviceRun, settings: dict[str, Setting]) -> dict[str, str]:
+def _yours(run: DeviceRun, settings: dict[str, Setting], table: dict[str, str]) -> dict[str, str]:
     """Your folders on this device, absolute, each with what it is: every `folders.*` value, the device's and
-    each app's, and each app's `data_folder`."""
+    each app's, each app's `data_folder`, and each system's folder of ROMs, by the folder table (`table`), under every
+    `folders.roms`, enabled or not: an app that keeps its saves beside the games has them in one."""
     storage = text(run.values["device"]["storage"])
     apps = run.values.get("apps") or {}
     got: dict[str, str] = {}
@@ -154,6 +174,9 @@ def _yours(run: DeviceRun, settings: dict[str, Setting]) -> dict[str, str]:
         for name, (value, _where) in effective(run.values, settings, app=app).items():
             if settings[name].group == "folders":
                 got.setdefault(absolute(storage, text(value)), name)
+    for root in [path for path, what in got.items() if what == "folders.roms"]:
+        for system, folder in table.items():
+            got.setdefault(f"{root}/{folder}", f"the ROMs of {system}")
     for app, entry in apps.items():
         folder = entry.get("data_folder") if isinstance(entry, dict) else None
         if folder:
diff --git a/src/reap/settings/places.py b/src/reap/settings/places.py
--- a/src/reap/settings/places.py
+++ b/src/reap/settings/places.py
@@ -13,14 +13,15 @@ Two roots, kept apart:
 
 from __future__ import annotations
 
+import itertools
 import re
 from dataclasses import dataclass, replace
 from typing import Callable, Iterable
 
 from reap.access import Access
-from reap.appdata import Alternative, Condition, Facts, Mover, Place, find_key
+from reap.appdata import Alternative, Condition, Facts, Key, Mover, Place, find_key
 from reap.device.facts import uri_to_path
-from reap.settings.wanted import Instruction, KeyChange, Note, Scoped, absolute
+from reap.settings.wanted import Instruction, KeyChange, Note, Scoped, absolute, join_and
 
 _UNSET = "default"  # RetroArch's value for a path key left unset; its stored keys carry no default of their own
 PRIMARY = "/storage/emulated/0"  # the primary volume: the app_external and shared bases are on it
@@ -33,7 +34,7 @@ _PICKER_REFUSES = re.compile(_VOLUME_ROOT + r"(?:/Download|/Android/(?:data|obb)
 SYSTEM_PURPOSES = ("bios", "firmware")  # system files: never moved; placing them is a later revision (design decision 9)
 DATA_FOLDER = "data_folder"  # the label a data place's move is listed and recorded under
 
-__all__ = [  # absolute: reap.settings.wanted's
+__all__ = [  # absolute and join_and: reap.settings.wanted's
     "DATA_FOLDER", "PRIMARY", "SYSTEM_PURPOSES", "AppContext", "FolderMove", "Located", "absolute", "data_place",
     "is_volume_root", "join_and", "locate", "move", "switched_off", "system_files", "volume_of", "within",
 ]
@@ -114,11 +115,6 @@ def within(facts: Facts, name: str, outer: str, _seen: frozenset[str] = frozense
     return outer in bases or any(within(facts, base, outer, _seen | {name}) for base in bases if base in facts.places)
 
 
-def join_and(items: list[str]) -> str:
-    """`a`, `a and b`, `a, b and c`."""
-    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"
-
-
 def data_place(facts: Facts) -> str | None:
     """The name of the app's data place, the one whose purpose is `data`; None when it has none."""
     return next((name for name, place in facts.places.items() if place.purpose == "data"), None)
@@ -179,6 +175,24 @@ def _grant(ctx: AppContext, place: Place) -> str | None:
     return None
 
 
+def _entries(ctx: AppContext, file: str, key: Key) -> list[str]:
+    """A list key's values in the file, in order: as many as its count says, or, for an app that writes no count, up to
+    the first number the file doesn't hold."""
+    count = key.list_.count
+    if isinstance(count, tuple):
+        held = ctx.read_key(file, count) or ""
+        count = int(held) if held.isdecimal() else 0
+    numbers = range(key.list_.first, key.list_.first + count) if count is not None else itertools.count(key.list_.first)
+    got = []
+    for number in numbers:
+        value = ctx.read_key(file, tuple(part.replace("{n}", str(number)) for part in key.key))
+        if value is not None:
+            got.append(value)
+        elif count is None:
+            break
+    return got
+
+
 def _read(ctx: AppContext, place: Place, mover: Mover, seen: frozenset[str]) -> tuple[str, str] | None:
     """The path a mover reap can read gives, and how; None when it gives none."""
     if mover.by == "key":
@@ -189,6 +203,11 @@ def _read(ctx: AppContext, place: Place, mover: Mover, seen: frozenset[str]) ->
         path = value if value.startswith("/") else _under_data(ctx, value, seen)
         return (path, "key") if path is not None else None
     if mover.by == "picker" and mover.kept == "key":
+        stored = find_key(ctx.facts, mover.file, mover.key)
+        if stored is not None and stored.list_ is not None:  # each pick adds one: yours is there, or it isn't
+            wanted = _wanted(ctx, place)
+            picked = [uri_to_path(entry) for entry in _entries(ctx, mover.file, stored)]
+            return (wanted, "key") if wanted is not None and wanted in picked else None
         value = ctx.read_key(mover.file, mover.key)
         path = uri_to_path(value) if value else None
         return (path, "key") if path is not None else None
diff --git a/src/reap/settings/scoped.py b/src/reap/settings/scoped.py
--- a/src/reap/settings/scoped.py
+++ b/src/reap/settings/scoped.py
@@ -6,14 +6,16 @@ from __future__ import annotations
 
 import posixpath
 
-from reap.appdata import Apps, Arrangement, Facts, Mapping, Setting
+from reap.appdata import Apps, Arrangement, Facts, Mapping, Setting, text
 from reap.config.settings import effective
 from reap.errors import DeviceError
 from reap.run import DeviceRun
 from reap.settings.files import AppWork, Reads, _listing
 from reap.settings.formats import FormatError, parse
 from reap.settings.places import Located, join_and, switched_off, within
-from reap.settings.wanted import Instruction, KeyChange, Note, Scoped, app_wanted, frontend_changes, rescope
+from reap.settings.wanted import (
+    Instruction, KeyChange, Note, Scoped, absolute, app_wanted, frontend_changes, rescope,
+)
 
 # A core's and a system's files in a layered stack (writing.md#es-de-and-retroarchs-cores): which ones, from the config
 # and the facts alone, with no device call.
@@ -47,6 +49,22 @@ def _runs(values: dict, app: str) -> list[tuple[str, dict]]:
     return [(system, spec) for system, spec in _enabled(values) if spec.get("emulator") == app]
 
 
+def _system_folders(values: dict, table: dict[str, str], app: str, root: str) -> dict[str, str]:
+    """The enabled systems `app` runs, in the config's order, each with its folder under `root`: the one the folder
+    table (`Apps.folders`) names. A system the table has no folder for is left out."""
+    return {system: f"{root}/{table[system]}" for system, _spec in _runs(values, app) if system in table}
+
+
+def _rom_folders(values: dict, effects: dict, table: dict[str, str], app: str, storage: str) -> dict[str, str]:
+    """The folder `app` is asked for as its ROM folder, for each enabled system it runs, where it takes the folder by a
+    pick or by hand (docs/topics/writing.md#the-rom-folder-an-app-is-asked-for). Empty where `folders.roms` itself is
+    the one: for an app that runs no system, and where the config sets `folders.roms` for the app."""
+    value, where = effects["folders.roms"]
+    if where == f"apps.{app}.settings":
+        return {}
+    return _system_folders(values, table, app, absolute(storage, text(value)))
+
+
 def _cores(systems: list[tuple[str, dict]]) -> list[str]:
     """The cores these systems run on, each once, sorted."""
     return sorted({spec["core"] for _system, spec in systems if spec.get("core")})
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -26,7 +26,7 @@ from reap.settings.files import AppWork, FileWork, Reads, _lost, rewrite, same,
 from reap.settings.formats import FormatError
 from reap.settings.moving import _count, _keeping, _key_folders, _move_folders, _moves, _refusals, _waits, _yours
 from reap.settings.places import DATA_FOLDER, AppContext, FolderMove, data_place, join_and, within
-from reap.settings.scoped import _no_folder_notes, _scoped
+from reap.settings.scoped import _no_folder_known, _no_folder_notes, _rom_folders, _runs, _scoped
 from reap.settings.wanted import Instruction, KeyChange, Note, Scoped, absolute, app_wanted, arrangement_for
 
 sleep = time.sleep  # the one wait; tests replace it
@@ -168,7 +168,7 @@ class SettingsStep:
             works.append(work)
             notes += work.notes
             problems += work.problems
-        yours = _yours(run, self.settings)
+        yours = _yours(run, self.settings, self.apps.folders())
         for work in works:  # once every app's places are located: a folder another place uses is never moved from
             refused = _refusals(self.apps, work, works, yours)
             work.moves = [folder for folder in work.moves if folder not in refused]
@@ -206,7 +206,12 @@ class SettingsStep:
             first_install_time=info.first_install_time if info is not None else None,
         )
         arrangement = arrangement_for(*_controller(run))[0]
-        wanted = app_wanted(key, mapping, stored, self.settings, effects, arrangement, storage=storage)
+        table = self.apps.folders()
+        roms = _rom_folders(run.values, effects, table, key, storage)
+        wanted = app_wanted(
+            key, mapping, stored, self.settings, effects, arrangement, storage=storage, roms=list(roms.values())
+        )
+        wanted += [_no_folder_known(key, system) for system, _spec in _runs(run.values, key) if system not in table]
         work.notes += [item.text for item in wanted if isinstance(item, Note)]
         listed = run.state.listed(key)
         same_install = work.first_install_time == run.state.settings_first_install(key)
@@ -215,7 +220,7 @@ class SettingsStep:
         if mapping.by_hand is None:  # without a stored scan a mapping is by hand (check_mapping): no places or files
             reads = self._reads(run, app_plan, grants, info, predicted, stored.facts, effects, storage)
             pending: dict[str, str] = {}  # a place whose items moved to its new folder, before you pick it
-            wanted += _moves(reads, work, recorded, held, pending, self._move_files)
+            wanted += _moves(reads, work, recorded, held, pending, self._move_files, roms)
             scoped = _scoped(self.apps, self.settings, run, reads, work, wanted, arrangement, storage, pending)
             work.notes += [item.text for item in scoped if isinstance(item, Note)]
             wanted += scoped
@@ -387,7 +392,8 @@ class SettingsStep:
         if self._move_files:  # without it nothing moves, so there's nothing to keep to the plan
             listed = {(folder.place, folder.old, folder.new) for folder in planned.moves}
             others = [other for other in works if other.key != key]
-            refused = _refusals(self.apps, now, [now, *others], _yours(run, self.settings))
+            yours = _yours(run, self.settings, self.apps.folders())
+            refused = _refusals(self.apps, now, [now, *others], yours)
             for folder in now.moves:
                 planned_it = (folder.place, folder.old, folder.new) in listed
                 if folder in refused:  # as in the plan, a note; planned, it now holds another place too
diff --git a/src/reap/settings/wanted.py b/src/reap/settings/wanted.py
--- a/src/reap/settings/wanted.py
+++ b/src/reap/settings/wanted.py
@@ -97,14 +97,24 @@ def absolute(storage: str, folder: str) -> str:
     return folder if folder.startswith("/") else f"{storage.rstrip('/')}/{folder}"
 
 
-def _by_hand(by_hand: ByHand, settings: dict[str, Setting], effective: _Effective, storage: str) -> list[Instruction]:
-    """Every setting's value once, with where the app sets them all."""
+def join_and(items: list[str]) -> str:
+    """`a`, `a and b`, `a, b and c`."""
+    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"
+
+
+def _by_hand(
+    by_hand: ByHand, settings: dict[str, Setting], effective: _Effective, storage: str, roms: list[str]
+) -> list[Instruction]:
+    """Every setting's value once, with where the app sets them all. `roms` are the folders `folders.roms` names for
+    the app, its systems' own; empty, the setting's value is the folder."""
     got = []
     for name, setting in settings.items():
         if setting.device_wide:
             continue
         value = text(effective[name][0])
         shown = absolute(storage, value) if setting.group == "folders" else value
+        if name == "folders.roms" and roms:
+            shown = join_and(roms)
         got.append(Instruction(name, f"{name} = {shown}, {by_hand.where}"))
     return got
 
@@ -227,12 +237,14 @@ def app_wanted(
     effective: _Effective,
     arrangement: Arrangement | None,
     storage: str = "/storage/emulated/0",
+    roms: list[str] | None = None,
 ) -> list[KeyChange | Instruction | Note]:
     """What `app` should hold for the values in `effective`, in this order: each route in the mapping's order, a note
     for each setting it has no route for (one for all its hotkeys when it routes none), then its binds. A mapping's
-    `by_hand` block gives one instruction per setting instead, its folders on `storage`."""
+    `by_hand` block gives one instruction per setting instead, its folders on `storage` and its ROM folder the ones in
+    `roms`, where there are any."""
     if mapping.by_hand is not None:
-        return _by_hand(mapping.by_hand, settings, effective, storage)
+        return _by_hand(mapping.by_hand, settings, effective, storage, roms or [])
     shape = _shape(mapping, stored)
     mod = text(effective["hotkeys.modifier"][0])
     got: list[KeyChange | Instruction | Note] = []
````

- [x] **Step 5: Both suites green**

```bash
uv run --isolated --python 3.13 pytest -q
```
```bash
uv run --isolated --python 3.11 pytest -q
```

- [x] **Step 6: Commit**

```bash
git add src tests docs tasks && git commit -m "ROM folders: each app that picks, or is set by hand, is asked for its enabled systems' own"
```

---

### Task 2: PPSSPP's `roms` place

**Built 2026-12-22,** with its review's fixes on top of the diffs below: `_roms` reads only the lines Android's build compiles (`_android_lines`), so another platform's Browse button can't stand in for Android's, as it did on 2.0.2; and a first run's note says "pick its data folder", since a ROM pick is now listed beside it. The code on the branch is the current one.

**Interfaces:**
- Consumes: Task 1's rule and table test.
- Produces: `ppsspp.scan.json` with `roms`, still `format` 5, release `v1.20.4`, commit `fa50bb1`.

**How the stored scan is regenerated.** It is never edited by hand. `accept` stores the newest release, which is `v2.0.2` now, and there is no `accept --reviewed` (a backlog line, not built here). So `accept` runs as it is, through `cli.main`'s `scanners` argument, on a scanner whose `newest` is pinned to the reviewed tag. Then `scan --reviewed`, the ordinary command, shows that the shipped scanner reproduces the file.

- [x] **Step 1: The doc.** Apply:

````diff
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -734,7 +734,7 @@ mapping wins, and the row is corrected from it. "Private" means adb can't write
 | RetroArch | `retroarch.cfg`; `Android/data` or `/sdcard/RetroArch`, decided at run time | file | has a hotkey modifier |
 | ES-DE | `es_settings.xml` in `<data>/settings`; the data folder (`ES-DE`) and the ROM folder (`ROMs`) are each picked in Android's folder picker at first run, kept in Android's grant table | file | all-files access; no ROM folder key on Android; no hotkeys. Scanned 2026-10-14 |
 | Dolphin | 6 INI files in `Config/`; `Android/data`, or `/sdcard/dolphin-emu` under legacy storage | file | no hotkeys file after a run (Nova) |
-| PPSSPP | `ppsspp.ini`, `controls.ini` in `<memstick>/PSP/SYSTEM`; the memstick is the root of shared storage with path access, else picked in Android's folder picker (kept in the grant table) or the app's own `Android/data` folder ("Skip for now") | file, once the memstick is set | no default memstick from Android 11 (SDK 30) on a fresh install; no hotkey modifier; no BIOS and no ROM folder. Scanned 2026-10-15 |
+| PPSSPP | `ppsspp.ini`, `controls.ini` in `<memstick>/PSP/SYSTEM`; the memstick is the root of shared storage with path access, else picked in Android's folder picker (kept in the grant table) or the app's own `Android/data` folder ("Skip for now") | file, once the memstick is set | no default memstick from Android 11 (SDK 30) on a fresh install; no hotkey modifier; no BIOS; its ROM folder is picked with the Games tab's Browse button, in the same picker, and kept in the grant table. Scanned 2026-10-15, its ROM folder 2026-12-22 |
 | Eden | `config.ini` in `Android/data` | file | no hotkey keys |
 | Flycast | `emu.cfg`; `Android/data` or `/sdcard/flycast` | file | a private preference can move its home folder |
 | Vita3K | `config.yml` in `Android/data` | file | no hotkey keys |
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -322,8 +322,8 @@ an older install or another storage mode. reap never searches beyond the folders
 ### Moving a place to your folder
 
 reap takes the first of the place's `moved_by` that works on this device, for each place of a purpose
-you set a folder for, and for the data place when you set `data_folder`. A place already in your folder
-needs nothing:
+you set a folder for, and for the data place when you set `data_folder`, which is listed first: PPSSPP asks for its
+data folder before it can show a ROM folder. A place already in your folder needs nothing:
 
 | `by` | what reap does | it works when |
 |---|---|---|
````

- [x] **Step 2: The failing scanner tests.** Apply:

````diff
diff --git a/tests/test_scan_ppsspp.py b/tests/test_scan_ppsspp.py
--- a/tests/test_scan_ppsspp.py
+++ b/tests/test_scan_ppsspp.py
@@ -1,3 +1,5 @@
+import re
+
 import pytest
 
 from reap.appdata import Alternative, Build, Input, Key, ListRule, Mover, Place, key_item, place_item
@@ -603,6 +605,31 @@ bool System_GetPropertyBool(SystemProperty prop) {
 		return true;
 	}
 }
+
+bool System_MakeRequest(SystemRequestType type, int requestId) {
+	switch (type) {
+	case SystemRequestType::BROWSE_FOR_FOLDER:
+		PushCommand("browse_folder", StringFromFormat("%d", requestId));
+		return true;
+	}
+}
+"""
+
+GAME_BROWSER_CPP = """\
+void GameBrowser::BrowseClick(UI::EventParams &e) {
+	auto mm = GetI18NCategory(I18NCat::MAINMENU);
+	System_BrowseForFolder(token_, mm->T("Choose folder"), path_.GetPath(), [this](const std::string &filename, int) {
+		SetPath(Path(filename));
+	});
+}
+
+void GameBrowser::Refresh() {
+	if ((browseFlags_ & BrowseFlags::BROWSE) && System_GetPropertyBool(SYSPROP_HAS_FOLDER_BROWSER)) {
+		// Collapse the button title on very small screens (Retroid Pocket) or portrait mode.
+		std::string_view browseTitle = (g_display.dp_xres <= 550 || portrait_) ? "" : mm->T("Browse");
+		topBar->Add(new Choice(browseTitle, ImageID("I_FOLDER_OPEN")))->OnClick.Handle(this, &GameBrowser::BrowseClick);
+	}
+}
 """
 
 ACTIVITY_JAVA = """\
@@ -724,6 +751,7 @@ FILES = {
     ppsspp.PROXY: PROXY_JAVA,
     ppsspp.MEMSTICK: MEMSTICK_CPP,
     ppsspp.MEMSTICK_SCREEN: MEMSTICK_SCREEN_CPP,
+    ppsspp.GAME_BROWSER: GAME_BROWSER_CPP,
     ppsspp.GAMEPAD_EMU: GAMEPAD_EMU_CPP,
     ppsspp.GRADLE: GRADLE_KTS,
     ppsspp.README: README_MD,
@@ -1112,6 +1140,24 @@ def test_a_pick_kept_without_a_grant_is_a_scanner_problem():
         ppsspp.scan(read)
 
 
+def test_the_rom_folder_is_picked_with_the_browse_button():
+    scan = ppsspp.scan(tree())
+    assert scan.facts.places["roms"] == Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
+    assert scan.where[place_item("roms")] == f"{ppsspp.GAME_BROWSER}:3"
+
+
+@pytest.mark.parametrize("path, old, new, message", [
+    (ppsspp.GAME_BROWSER, "System_GetPropertyBool(SYSPROP_HAS_FOLDER_BROWSER)", "true", "GameBrowser.cpp: the Browse button no longer has"),
+    (ppsspp.GAME_BROWSER, "this, &GameBrowser::BrowseClick", "this, &GameBrowser::HomeClick", "GameBrowser.cpp: the Browse button no longer has"),
+    (ppsspp.GAME_BROWSER, "System_BrowseForFolder(", "System_BrowseForFile(", "GameBrowser.cpp: BrowseClick no longer has"),
+    (ppsspp.GAME_BROWSER, "SetPath(Path(filename));", "AddPath(Path(filename));", "GameBrowser.cpp: BrowseClick no longer has"),
+    (ppsspp.APP_ANDROID, '"browse_folder"', '"browse_file"', "app-android.cpp: the folder request no longer has"),
+])
+def test_a_reshaped_browse_button_is_a_scanner_problem(path, old, new, message):
+    with pytest.raises(ScanError, match=re.escape(message)):
+        ppsspp.scan(edit(path, old, new))
+
+
 def test_the_folders_and_the_psp_name_rule():
     scan = ppsspp.scan(tree())
     assert scan.facts.places["saves"] == Place("folder", purpose="saves", at=(Alternative("data", "PSP/SAVEDATA"),))
@@ -1128,7 +1174,7 @@ def test_the_files_and_the_per_game_places():
     game = Alternative("data", "PSP/SYSTEM/{game_id}_ppsspp.ini")
     assert places[ppsspp.GAME_CONFIG] == Place("file", format="ini", keys_from=INI, takes="per_game", scope="game", layering="stack", at=(game,))
     assert places[ppsspp.GAME_CONTROLS] == Place("file", format="ini", keys_from=CONTROLS, takes="all", scope="game", layering="first", at=(game,))
-    assert set(places) == {"data", "saves", "states", INI, CONTROLS, ppsspp.GAME_CONFIG, ppsspp.GAME_CONTROLS}
+    assert set(places) == {"data", "roms", "saves", "states", INI, CONTROLS, ppsspp.GAME_CONFIG, ppsspp.GAME_CONTROLS}
 
 
 def test_a_per_game_file_without_the_whole_control_map_is_a_scanner_problem():
````

- [x] **Step 3: See them fail**

Run: `uv run --isolated --python 3.13 pytest -q tests/test_scan_ppsspp.py`
Expected: an `AttributeError` at import, `GAME_BROWSER`.

- [x] **Step 4: The scanner.** Apply:

````diff
diff --git a/src/reap/scan/apps/ppsspp.py b/src/reap/scan/apps/ppsspp.py
--- a/src/reap/scan/apps/ppsspp.py
+++ b/src/reap/scan/apps/ppsspp.py
@@ -22,6 +22,8 @@ At the release's commit it reads:
 - UI/NativeApp.cpp, android/jni/app-android.cpp, PpssppActivity.java, DocumentResultProxyActivity.java,
   Core/Util/MemStick.cpp and UI/MemStickScreen.cpp: the memstick's default per storage mode, the SDK
   threshold, the picker with its persisted grant, the private memstick_dir.txt, and the "Skip for now" choice;
+- UI/GameBrowser.cpp and android/jni/app-android.cpp: the ROM folder, picked with the game browser's Browse button in
+  the same folder picker, whose grant the app keeps;
 - Core/Util/PathUtil.cpp and Core/Util/RecentFiles.cpp: the folders under the memstick, the PSP folder-name
   rule, the per-game file, the recent-files keys;
 - android/build.gradle.kts and README.md: the build, and the version. The tree holds no version string; the
@@ -66,6 +68,7 @@ ACTIVITY = "android/src/org/ppsspp/ppsspp/PpssppActivity.java"
 PROXY = "android/src/org/ppsspp/ppsspp/DocumentResultProxyActivity.java"
 MEMSTICK = "Core/Util/MemStick.cpp"
 MEMSTICK_SCREEN = "UI/MemStickScreen.cpp"
+GAME_BROWSER = "UI/GameBrowser.cpp"
 GRADLE = "android/build.gradle.kts"
 README = "README.md"
 INI = "ppsspp.ini"
@@ -183,6 +186,7 @@ def scan(tree: Tree) -> Scan:
         places,
         where,
     )
+    _roms(read(GAME_BROWSER).splitlines(), read(APP_ANDROID).splitlines(), places, where)
     _files(config, path_util, places, where)
     build, where["build"] = _build(read(GRADLE).splitlines())
     version, where["version"] = _version(read(README).splitlines())
@@ -761,6 +765,20 @@ def _memstick(native_app: list[str], app_android: list[str], activity: list[str]
     where[place_item("states")] = f"{PATH_UTIL}:{states}"
 
 
+def _roms(browser: list[str], app_android: list[str], places: dict[str, Place], where: dict[str, str]) -> None:
+    """The ROM folder: the game browser's Browse button asks for a folder and opens it, and on Android that request is
+    the `browse_folder` command, the picker whose grant `_memstick` checks the app keeps. Nothing is picked at first."""
+    button = find(browser, "System_GetPropertyBool(SYSPROP_HAS_FOLDER_BROWSER)", GAME_BROWSER, "the Browse button")
+    find(browser[button - 1 : button + 4], "&GameBrowser::BrowseClick", GAME_BROWSER, "the Browse button")
+    click = find(browser, "void GameBrowser::BrowseClick(", GAME_BROWSER, "the Browse button")
+    line = click - 1 + find(browser[click - 1 : click + 4], "System_BrowseForFolder(", GAME_BROWSER, "BrowseClick")
+    find(browser[line - 1 : line + 2], "SetPath(Path(filename));", GAME_BROWSER, "BrowseClick")
+    request = find(app_android, "case SystemRequestType::BROWSE_FOR_FOLDER:", APP_ANDROID, "the folder request")
+    find(app_android[request - 1 : request + 2], '"browse_folder"', APP_ANDROID, "the folder request")
+    places["roms"] = Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
+    where[place_item("roms")] = f"{GAME_BROWSER}:{line}"
+
+
 def _files(config: list[str], path_util: list[str], places: dict[str, Place], where: dict[str, str]) -> None:
     """ppsspp.ini and controls.ini under PSP/SYSTEM, both loaded before a save (foreign lines stay); the
     per-game file as two places with one path: the per-game subset of ppsspp.ini's keys layered over the main
````

Run: `uv run --isolated --python 3.13 pytest -q tests/test_scan_ppsspp.py`. Expected: all pass.

- [x] **Step 5: Accept again at `v1.20.4`**

```bash
uv run python - <<'PY'
from types import SimpleNamespace
from reap.scan import cli
from reap.scan.apps import ppsspp
from reap.scan.release import tag_release
pinned = SimpleNamespace(SOURCE=ppsspp.SOURCE, scan=ppsspp.scan, newest=lambda cache: tag_release(cache, ppsspp.SOURCE, "v1.20.4"))
raise SystemExit(cli.main(["apps", "accept", "ppsspp"], scanners={"ppsspp": pinned}))
PY
```

Expected: `ppsspp: accepted v1.20.4 (fa50bb1): 885 keys in 8 places`.

- [x] **Step 6: Show what changed, and that it reproduces**

Run: `git diff --stat -- src/reap/data`
Expected: one file, `ppsspp.scan.json`, one insertion and no deletion: the `roms` line. `ppsspp.yaml` is unchanged. Anything else: stop and report.

Run: `uv run reap-scan apps scan ppsspp --reviewed`
Expected: `ppsspp v1.20.4: reproduces the stored scan`, exit 0.

- [x] **Step 7: The step's tests, which now list PPSSPP's ROM pick, after its data folder's.** Apply:

````diff
diff --git a/tests/test_settings_step.py b/tests/test_settings_step.py
--- a/tests/test_settings_step.py
+++ b/tests/test_settings_step.py
@@ -408,6 +408,7 @@ REFUSED_CFG = [
     Outcome(True, "controller mode: system flip_button_layout = 1"),
     Outcome(False, f"retroarch: retroarch.cfg: {REFUSED}"),
     Outcome(True, "ppsspp: wrote 9 keys in controls.ini"),
+    Outcome(True, f"ppsspp: pick {STORAGE}/ROMs as ppsspp's roms folder", pending=True),  # no system enabled runs on it
 ]
 
 
@@ -526,6 +527,7 @@ PPSSPP = "org.ppsspp.ppsspp"
 EMULATORS_PPSSPP = f"{STORAGE}/Emulators/PPSSPP"
 PSP = "systems: {sony_playstation_portable: {enabled: true}}\napps: {ppsspp: {data_folder: Emulators/PPSSPP}}\n"
 PICK_PPSSPP = f"pick {EMULATORS_PPSSPP} as ppsspp's data folder"
+PICK_PSP = f"pick {STORAGE}/ROMs/psp as ppsspp's roms folder"
 WAITS = "ppsspp: controls.ini waits for ppsspp's data folder to be picked; its settings follow on a later run"
 
 
@@ -570,17 +572,17 @@ def test_a_fresh_ppsspp_waits_for_its_first_run_instead_of_failing(tmp_path):
     b = fresh_ppsspp(tmp_path, "systems: {sony_playstation_portable: {enabled: true}}\n")  # no data_folder
     plan = b.step.plan(b.run, b.earlier)
     assert not plan.failed and plan.problems == [] and FIRST_RUN in plan.notes
-    assert set_lines(plan) == [] and plan.lines == []
+    assert plan.lines == [f"  {'pick':<16} {'ppsspp':<14} {PICK_PSP}"]
     install(b.dev, PPSSPP, 36, "v1.20.4", uid=10123)  # the apps step installs it
     b.run.installed = installed_packages(b.dev)
-    assert b.step.apply(b.run, plan, b.earlier) == [Outcome(True, FIRST_RUN, pending=True)]
+    assert b.step.apply(b.run, plan, b.earlier) == [Outcome(True, FIRST_RUN, pending=True), Outcome(True, f"ppsspp: {PICK_PSP}", pending=True)]
     assert not [c for c in b.dev.commands if c.startswith(("input keyevent ", "am force-stop ", "monkey -p "))]
 
 
 def test_a_fresh_ppsspp_with_a_data_folder_lists_the_pick(tmp_path):
     b = fresh_ppsspp(tmp_path, PSP)
     plan = b.step.plan(b.run, b.earlier)
-    assert plan.lines == [f"  {'pick':<16} {'ppsspp':<14} {PICK_PPSSPP}"]
+    assert plan.lines == [f"  {'pick':<16} {'ppsspp':<14} {pick}" for pick in (PICK_PPSSPP, PICK_PSP)]
     assert WAITS in plan.notes and FIRST_RUN not in plan.notes and plan.problems == []
 
 
@@ -600,12 +602,12 @@ def test_a_data_folder_in_two_places_says_so(tmp_path):
 def test_ppsspp_with_no_memstick_lists_the_pick_and_defers_its_keys(tmp_path):
     b = ppsspp_bench(tmp_path)
     plan = b.step.plan(b.run, b.earlier)
-    assert plan.lines == [f"  {'pick':<16} {'ppsspp':<14} {PICK_PPSSPP}"]
+    assert plan.lines == [f"  {'pick':<16} {'ppsspp':<14} {pick}" for pick in (PICK_PPSSPP, PICK_PSP)]
     assert WAITS in plan.notes and plan.problems == [] and not plan.failed and plan.changes
     outcomes = b.step.apply(b.run, plan, b.earlier)
     assert f"mkdir -p {EMULATORS_PPSSPP}" in b.dev.commands
-    assert outcomes == [Outcome(True, f"ppsspp: {PICK_PPSSPP}", pending=True)]
-    assert b.run.state.listed("ppsspp") == {"data_folder": PICK_PPSSPP}
+    assert outcomes == [Outcome(True, f"ppsspp: {pick}", pending=True) for pick in (PICK_PPSSPP, PICK_PSP)]
+    assert b.run.state.listed("ppsspp") == {"folders.roms.sony_playstation_portable": PICK_PSP, "data_folder": PICK_PPSSPP}
     again = b.step.plan(b.run, b.earlier)
     assert again.lines == [] and not again.changes and WAITS in again.notes and again.problems == []
 
@@ -619,7 +621,7 @@ def test_a_file_waiting_for_a_first_run_that_needs_you_closes_nothing(tmp_path):
     assert not any(l.startswith("  warning ") for l in plan.lines)  # apply won't close PPSSPP
     outcomes = b.step.apply(b.run, plan, b.earlier)
     message = "ppsspp: controls.ini doesn't exist yet; open ppsspp once and leave it, then run again"
-    assert outcomes == [Outcome(True, message, pending=True)]
+    assert outcomes == [Outcome(True, message, pending=True), Outcome(True, f"ppsspp: {PICK_PSP}", pending=True)]
     assert not [c for c in b.dev.commands if c.startswith(("input keyevent ", "am force-stop ", "monkey -p "))]
 
 
@@ -632,7 +634,9 @@ def test_a_folder_that_cannot_be_made_fails_its_instruction_and_is_listed_again(
 
     b.dev.on("mkdir -p ", refused)
     outcomes = b.step.apply(b.run, plan, b.earlier)
-    assert outcomes == [Outcome(False, f"ppsspp: {PICK_PPSSPP}: NOVA0001: `mkdir` failed: Permission denied")]
+    assert outcomes == [
+        Outcome(False, f"ppsspp: {pick}: NOVA0001: `mkdir` failed: Permission denied") for pick in (PICK_PPSSPP, PICK_PSP)
+    ]
     assert b.run.state.listed("ppsspp") == {} and b.step.plan(b.run, b.earlier).lines == plan.lines
 
 
@@ -647,9 +651,10 @@ def test_ppsspp_with_its_memstick_picked_writes_controls_ini(tmp_path):
         "Pause", "Load State", "Fast-forward", "Exit App", "Cross", "Circle", "Square", "Triangle",
     )]  # Save State already holds its chord
     assert set_lines(plan)[0].endswith("(absent) -> '10-109:10-99'")  # an absent Pause reads as "", the unbound word
-    assert not any(l.startswith(f"  {'pick':<16}") for l in plan.lines) and plan.problems == []
+    assert [l for l in plan.lines if l.startswith(f"  {'pick':<16}")] == [f"  {'pick':<16} {'ppsspp':<14} {PICK_PSP}"]
+    assert plan.problems == []
     outcomes = b.step.apply(b.run, plan, b.earlier)
-    assert outcomes == [Outcome(True, "ppsspp: wrote 8 keys in controls.ini")]
+    assert outcomes == [Outcome(True, "ppsspp: wrote 8 keys in controls.ini"), Outcome(True, f"ppsspp: {PICK_PSP}", pending=True)]
     assert b"Pause = 10-109:10-99\n" in b.dev.remote_files[f"{system}/controls.ini"]
     assert b.run.state.places_found("ppsspp") == {"data": EMULATORS_PPSSPP}
 
@@ -1597,6 +1602,7 @@ def enabled(*systems, **emulators):
     ("dolphin", enabled("nintendo_gamecube", "nintendo_wii"), [pick_line("dolphin", f"{ROMS}/gc"), pick_line("dolphin", f"{ROMS}/wii")]),
     ("watermelonds", enabled("nintendo_ds"), [pick_line("watermelonds", f"{ROMS}/nds")]),
     ("melonds", enabled(nintendo_ds="melonds"), [pick_line("melonds", f"{ROMS}/nds")]),
+    ("ppsspp", enabled("sony_playstation_portable"), [pick_line("ppsspp", f"{ROMS}/psp")]),
     ("duckstation", enabled("sony_playstation"), [by_hand_line("duckstation", f"{ROMS}/psx", "DuckStation")]),
     ("nethersx2", enabled(sony_playstation_2="nethersx2"), [by_hand_line("nethersx2", f"{ROMS}/ps2", "NetherSX2")]),
     ("armsx2", enabled("sony_playstation_2"), [pick_line("armsx2", f"{ROMS}/ps2")]),
````

Run: `uv run --isolated --python 3.13 pytest -q tests/test_settings_step.py`. Expected: the tests that list both picks fail on their order.

- [x] **Step 8: The order.** Apply:

````diff
diff --git a/src/reap/settings/moving.py b/src/reap/settings/moving.py
--- a/src/reap/settings/moving.py
+++ b/src/reap/settings/moving.py
@@ -98,7 +98,7 @@ def _moves(
     moves by the picker is asked for one by one, each its own instruction; a pick of a ROM folder leaves nothing
     behind, since a set of folders is no one folder to move from, and the ROMs are every app's."""
     ctx = reads.ctx
-    wanted = [*ctx.folders.items(), *([("data", ctx.data_folder)] if ctx.data_folder else [])]
+    wanted = [*([("data", ctx.data_folder)] if ctx.data_folder else []), *ctx.folders.items()]  # data: asked for first
     got: list[KeyChange | Instruction] = []
     system: list[Located] = []
     for purpose, folder in wanted:
````

- [x] **Step 9: Both suites green**

```bash
uv run --isolated --python 3.13 pytest -q
```
```bash
uv run --isolated --python 3.11 pytest -q
```

- [x] **Step 10: Commit** the scanner and the stored scan together.

```bash
git add src tests docs && git commit -m "ppsspp: its ROM folder, picked with the Browse button; accepted again at v1.20.4"
```

---

### Task 3: The first run waits for its files

**Built 2026-12-22,** with its review's fixes on top of the diffs below: a look the device refuses ends the wait but still closes the app, and a test has two missing files. The code on the branch is the current one.

**Interfaces:**
- Consumes: Task 0's `dolphin_bench`.
- Produces: `step._wait_for(dev: DeviceLike, paths: list[str]) -> None`, which takes files or folders and returns early when all are there; `LAUNCH_WAIT = 30`, the most seconds. The system-files piece passes a folder.

`_write_files` keeps its "doesn't exist yet" outcome as it is: Flycast's stage 2 rewords it.

- [x] **Step 1: The docs and the backlog.** Apply:

````diff
diff --git a/docs/architecture.md b/docs/architecture.md
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -113,7 +113,7 @@ pack release ──────fetch──────────────
 | `settings/files.py` | an app's files on the device, a scoped place's by each of its files: `Reads`, each file read and parsed once, with where each place is (and `found`, those it has placed) and whether a path is there; `same`, whether a key holds its wanted value (an absent key as the value below it, its default or the unbound word); `rewrite`, one file with only its managed keys changed, its original kept, pushed beside the old one and copied into it (keeping the app's owner), or a scoped file created, then read back and compared with the bytes pushed; `FileWork`, one file's work, `AppWork`, one app's, which the step, `scoped` and `moving` pass between them, and `shown_name`, a file as `plan` names it | [writing.md](topics/writing.md#the-file-route) |
 | `settings/moving.py` | moving an app's files when a folder changes: `_moves`, each place your folders move, with the key or the instruction that moves it and what it leaves behind, a picked ROM folder once for each system the app runs (`_asked`); `_refusals`, the folders never moved from, since another place of any app uses them or one of your folders (`_yours`) is in them; `_key_folders` and `_keeping`, the keys held back until a folder's items have all moved; `_move_folders`, `--move-files`' moves, never over a file already there | [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
 | `settings/scoped.py` | the files with one per core, content folder or system (`_scoped`, once the app's own files are there): a frontend's emulator for each enabled system (`_frontend`), and the cores' and systems' files of a layered place (`_layered`, `_core_files`, with `_listed` and `_layers` reading the rest of each core's folder); the helpers that work out which files, folders and values from the config and the facts alone, with no device call: `_written`, `_stacked`, `_enabled`, `_runs`, `_system_folders` (the systems an app runs, each with its folder under a given root), `_rom_folders` (the ROM folders an app is asked for), `_cores`, `_below`, `_sets`, `_no_folder_notes`, which a `by_hand` app gets too, `_no_folder_known`, `_with_settings`, `_level_notes` | [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
-| `settings/step.py` | `SettingsStep`: the controller mode, then each wanted app with a mapping (`AppWork`): its build, its access (predicted in `plan`, read in `apply`), its places, its files, its changes by file; `apply` works each app out again, kept to the files, instructions and moves the plan listed, closes the app (or launches it once for a first run), with `--move-files` moves a key's folder before the file and a pick's after it, holding back a key or a pick whose folder didn't all move, writes each file, and lists and records the instructions | [writing.md](topics/writing.md#the-settings-step), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
+| `settings/step.py` | `SettingsStep`: the controller mode, then each wanted app with a mapping (`AppWork`): its build, its access (predicted in `plan`, read in `apply`), its places, its files, its changes by file; `apply` works each app out again, kept to the files, instructions and moves the plan listed, closes the app (or launches it once for a first run, and waits for the files it makes: `_wait_for`), with `--move-files` moves a key's folder before the file and a pick's after it, holding back a key or a pick whose folder didn't all move, writes each file, and lists and records the instructions | [writing.md](topics/writing.md#the-settings-step), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
 | `pipeline.py` | `default_steps` (the only place the step order lives), `plan_device`, `apply_device`, printing | [Steps](#steps) |
 | `commands/` | `common` (loading config, choosing devices), `devices`, `config_show`, `doctor`, `plan_apply`, `pack` | [cli.md](topics/cli.md) |
 | `cli.py`, `__main__.py` | parsing, dispatch, turning a `ReapError` into exit code 1 | [cli.md](topics/cli.md) |
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -207,9 +207,11 @@ For one of an app's own files that isn't there, `plan` lists every managed key a
 What `apply` does follows the mapping's `first_run.asks`:
 
 - **The first run needs no taps:** `apply` launches the app once, before it writes any of that app's
-  files, gives it a few seconds, closes it ([Closing an app](#closing-an-app)), and checks for the file.
-  `plan` notes that it will. If the file still isn't there, the outcome is pending and asks you to open the
-  app once and leave it.
+  files, and looks once a second for the files it will write, for up to 30 seconds: Dolphin copies thousands of files
+  before it makes its settings, while RetroArch makes `retroarch.cfg` as it starts. It then closes the app ([Closing an
+  app](#closing-an-app)) and checks for each file again, since an app may write one only as it closes, at the cost of
+  the full 30 seconds. `plan` notes that it will. If a file still isn't there, the outcome is pending and asks you to
+  open the app once and leave it.
 - **The first run needs you,** such as PPSSPP's folder pick on Android 11+: nothing is launched or closed,
   and the outcome is pending and asks you to open the app once and leave it. Where the pick that comes
   first is the data folder's, `plan` lists the pick instead, and notes that the file's settings follow on a
diff --git a/tasks/backlog.md b/tasks/backlog.md
--- a/tasks/backlog.md
+++ b/tasks/backlog.md
@@ -109,8 +109,6 @@ the item, and where the detail is.
 - 2026-10-21 impl-08 → phase 6 on the Nova: the folder picker's refusal set in `places.py` (a volume root, `Download`
   itself, `Android/data`, `Android/obb` and everything under them, Android 11+) is from the controller's knowledge,
   not a device. (src/reap/settings/places.py:28-31)
-- 2026-10-21 impl-08 → phase 6 on the Nova: whether the first-run launch's 3 s (`LAUNCH_WAIT`) is enough for an app
-  whose first run needs no taps to write its files. (src/reap/settings/step.py:41)
 - 2026-10-21 impl-08 → phase 6 on the Nova: `[ -f ] && [ -r ]` on a file in an app's `Android/data` folder under the
   adb shell user on SDK 33+: a false `-r` would make a readable file "there, but reap can't read it".
   (src/reap/device/adb.py, `read`)
````

- [x] **Step 2: The failing tests.** Apply:

````diff
diff --git a/tests/test_settings_step.py b/tests/test_settings_step.py
--- a/tests/test_settings_step.py
+++ b/tests/test_settings_step.py
@@ -29,7 +29,7 @@ from reap.run import DeviceRun, Outcome, StepPlan
 from reap.settings import step as step_module
 from reap.settings.files import FileWork, Reads, rewrite, same
 from reap.settings.places import AppContext
-from reap.settings.step import CLOSE_WAIT, LAUNCH_WAIT, AppWork, SettingsStep
+from reap.settings.step import CLOSE_WAIT, LAUNCH_WAIT, AppWork, SettingsStep, _wait_for
 from reap.settings.wanted import KeyChange, Scoped, app_wanted, rescope
 from reap.state import DeviceState
 from reap.workspace import Workspace
@@ -498,11 +498,78 @@ def test_an_app_installed_this_run_is_planned_from_its_apk_and_launched_once(tmp
     outcomes = b.step.apply(b.run, plan, b.earlier)
     assert outcomes[-1] == Outcome(True, "retroarch: wrote 13 keys in retroarch.cfg")
     assert [c for c in b.dev.commands if c.startswith("monkey -p ")] == ["monkey -p com.retroarch.aarch64 -c android.intent.category.LAUNCHER 1"]
-    assert b.dev.commands.count("am force-stop com.retroarch.aarch64") == 1 and waits == [LAUNCH_WAIT, CLOSE_WAIT]
+    assert b.dev.commands.count("am force-stop com.retroarch.aarch64") == 1 and waits == [CLOSE_WAIT]
+    waits.clear()
     b, plan = installed_this_run(tmp_path / "never", first_run_writes=False)
     outcomes = b.step.apply(b.run, plan, b.earlier)
     message = "retroarch: retroarch.cfg doesn't exist yet; open retroarch once and leave it, then run again"
     assert outcomes[-1] == Outcome(True, message, pending=True) and not b.dev.pushed
+    assert waits == [1] * LAUNCH_WAIT + [CLOSE_WAIT] and LAUNCH_WAIT == 30
+
+
+def test_a_first_run_is_closed_as_soon_as_its_files_are_there(tmp_path, monkeypatch):
+    waits = []
+    b = dolphin_bench(tmp_path, outcome="install")
+    plan = b.step.plan(b.run, b.earlier)
+    assert "dolphin: its files appear on its first run; apply opens it once and closes it" in plan.notes
+    install(b.dev, DOLPHIN, 37, "2609b", uid=10150)  # the apps step installs it
+    b.run.installed = installed_packages(b.dev)
+
+    def second(seconds):  # Dolphin.ini after 4 seconds, GCPadNew.ini, the one reap writes, after 5
+        waits.append(seconds)
+        if len(waits) == 4:
+            b.dev.remote_files[DOLPHIN_INI] = b"[Analytics]\nID = 1\n"
+        if len(waits) == 5:
+            b.dev.remote_files[GCPAD] = b""
+
+    monkeypatch.setattr(step_module, "sleep", second)
+    outcomes = b.step.apply(b.run, plan, b.earlier)
+    assert Outcome(True, "dolphin: wrote 23 keys in GCPadNew.ini") in outcomes and waits == [1] * 5 + [CLOSE_WAIT]
+    cmds = b.dev.commands
+    assert cmds.index(f"monkey -p {DOLPHIN} -c android.intent.category.LAUNCHER 1") < cmds.index("input keyevent KEYCODE_HOME")
+    assert cmds.count(f"am force-stop {DOLPHIN}") == 1
+
+
+def test_a_file_an_app_writes_only_as_it_closes_is_found_after_the_wait(tmp_path, monkeypatch):
+    waits = []
+    monkeypatch.setattr(step_module, "sleep", waits.append)
+    b, plan = installed_this_run(tmp_path, first_run_writes=False)
+    b.dev.on(f"am force-stop {RETROARCH}", lambda command: b.dev.remote_files.update({CFG_PATH: CFG}) or "")
+    assert b.step.apply(b.run, plan, b.earlier)[-1] == Outcome(True, "retroarch: wrote 13 keys in retroarch.cfg")
+    assert waits == [1] * LAUNCH_WAIT + [CLOSE_WAIT]
+
+
+def test_a_device_lost_while_it_waits_fails_the_file_and_stops(tmp_path, monkeypatch):
+    waits = []
+    monkeypatch.setattr(step_module, "sleep", waits.append)
+    b, plan = installed_this_run(tmp_path, first_run_writes=False)
+    lost = "NOVA0001: `[ -e ]` failed: adb: device 'NOVA0001' not found"
+
+    def gone(*_args):
+        raise DeviceError(lost)
+
+    def launched(command):
+        b.dev.exists = gone
+        b.dev.on("true", gone)
+        return ""
+
+    b.dev.on(f"monkey -p {RETROARCH}", launched)
+    assert b.step.apply(b.run, plan, b.earlier)[-1] == Outcome(False, f"retroarch: retroarch.cfg: {lost}")
+    assert b.dev.commands[-1] == "true" and not b.dev.pushed and waits == []  # the first look failed, so no more
+
+
+def test_the_wait_takes_a_folder_as_well_as_files(monkeypatch):
+    dev, waits = FakeDevice(), []
+
+    def second(seconds):
+        waits.append(seconds)
+        dev.remote_dirs.add("/a/bios")
+
+    monkeypatch.setattr(step_module, "sleep", second)
+    dev.remote_files["/a/x.ini"] = b""
+    _wait_for(dev, ["/a/x.ini", "/a/bios"])
+    _wait_for(dev, [])
+    assert waits == [1]
 
 
 def test_an_app_whose_install_failed_gets_one_failed_outcome(tmp_path):
````

- [x] **Step 3: See them fail**

Run: `uv run --isolated --python 3.13 pytest -q tests/test_settings_step.py`
Expected: an `ImportError`, `_wait_for`.

- [x] **Step 4: The code.** Apply:

````diff
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -29,9 +29,9 @@ from reap.settings.places import DATA_FOLDER, AppContext, FolderMove, data_place
 from reap.settings.scoped import _no_folder_known, _no_folder_notes, _rom_folders, _runs, _scoped
 from reap.settings.wanted import Instruction, KeyChange, Note, Scoped, absolute, app_wanted, arrangement_for
 
-sleep = time.sleep  # the one wait; tests replace it
+sleep = time.sleep  # every wait; tests replace it
 CLOSE_WAIT = 3  # seconds between the Home key and the force-stop: the app saves as it goes to the background
-LAUNCH_WAIT = 3  # seconds an app's first run gets to write its files
+LAUNCH_WAIT = 30  # the most seconds an app's first run gets to make its files, looked for once a second
 
 
 @dataclass
@@ -82,6 +82,15 @@ def _close(dev: DeviceLike, package: str) -> None:
     dev.shell(f"am force-stop {shlex.quote(package)}")
 
 
+def _wait_for(dev: DeviceLike, paths: list[str]) -> None:
+    """Until each of `paths`, files or folders, is there, looked for once a second for up to LAUNCH_WAIT seconds. What
+    isn't there by then is for the caller to look for again: an app may make its files only as it closes."""
+    for _second in range(LAUNCH_WAIT):
+        if all(dev.exists(path) for path in paths):
+            return
+        sleep(1)
+
+
 class _Closing:
     """The gentle close, once for an app in `apply`: before the first file reap moves or writes for it."""
 
@@ -450,17 +459,19 @@ class SettingsStep:
         """Each file with changes: each folder a key in it moves a place to made first (the app may ignore a key's
         folder that isn't there), or, for a scoped file that isn't there, the folder it is created in; then the app
         closed, unless a move closed it. When the app's first run creates a missing own-keys file with no taps, it is
-        launched once, before anything is written, and closed. A DeviceError fails that file; when adb has lost the
+        launched once, before anything is written, and closed once the missing files are there or it has had long enough
+        (`_wait_for`). A DeviceError fails that file; when adb has lost the
         device, the app's other files aren't attempted."""
         dev, key, package = run.device, work.key, work.package
-        launch = work.first_run == "launch" and any(not file.present and file.scoped is None for file in work.files)
+        missing = [file.path for file in work.files if not file.present and file.scoped is None]
+        launch = work.first_run == "launch" and bool(missing)
         outcomes: list[Outcome] = []
         for index, file in enumerate(work.files):
             try:
                 if launch:
                     launch = False  # once, even when it fails
                     dev.shell(f"monkey -p {shlex.quote(package)} -c android.intent.category.LAUNCHER 1")
-                    sleep(LAUNCH_WAIT)
+                    _wait_for(dev, missing)
                     _close(dev, package)
                     close.done = True
                 if file.scoped is not None and not file.present:  # created: rewrite starts it empty
````

- [x] **Step 5: Both suites green**

```bash
uv run --isolated --python 3.13 pytest -q
```
```bash
uv run --isolated --python 3.11 pytest -q
```

- [x] **Step 6: Commit**

```bash
git add src tests docs tasks && git commit -m "First run: wait for the files reap will write, up to 30 seconds"
```

---

## After the tasks

- A review after each task, then one of the whole branch, each by a fresh subagent on Opus.
- `git merge-tree` against `main`; both suites once more.
- `tasks/backlog.md` gains one line for each leftover, and `tasks/2026-12-22-dolphin-step.md` holds the Status sentence for `spec.md`, which the orchestrator writes at merge.
- Not covered by any test here, since only a device shows it: the pad's name and number (check 26), the control names (27), which ROM folder ES-DE needs (28), the list's address form (29), and how long Dolphin's first launch takes (25).

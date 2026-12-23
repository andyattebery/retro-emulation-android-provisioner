# System Files Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** the settings step brings the BIOS and other system files you supply to each app that needs them, and `plan` says when a system can't work without one.

**Architecture:** one new module, `src/reap/settings/system_files.py`, which `SettingsStep` calls when it works an app out and when it applies. What each app takes is data: a `system_files` block in its mapping, which says whose files a place takes and what a system needs. The stored scans don't change.

**Tech Stack:** Python 3.11 and 3.13, pytest, uv. No new dependency.

**Spec:** `plans/2026-12-22-system-files-design.md`, approved as recommended on 2026-12-22; its facts are in `tasks/2026-12-22-system-files-research.md`, and copy-library's in `tasks/2026-12-22-copy-library-facts.md` on `claude/copy-library-facts-4eea1a`.

**Built,** 2026-12-22, on `claude/system-files-design-9f558c`: 2145 passed, 1 skipped, on 3.13 and 3.11. Each task says under its title what was built and in which commits; its diffs are as the task was given out. What the code does now is in `docs/topics/writing.md`, "System files".

## What you get, task by task

| # | task | gives | can start |
|---|---|---|---|
| 1 | the setting's new name | `folders.system_files`; DuckStation's line names `BIOS/sony_playstation` | now |
| 2 | what a system needs | warnings; the instruction for an app only its own screens can fill; PS1's warning | now |
| 3 | ARMSX2's block | **PS2** | now |
| 4 | copying, and RetroArch's block | the six RetroArch systems get their files | now |
| 5 | an app's own storage before its first run | reap opens the app once so that it makes its folder | now |
| 6 | Dolphin's block | GameCube's optional files | now, after Task 5 |
| 7 | picks | WatermelonDS's and melonDS's DS and DSi sets | now |
| 8 | Flycast's block | **NAOMI**; Dreamcast's optional file | now that Flycast is in `main` |
| 9 | closing | `spec.md`, the device checks, the backlog | after Task 8 |

**Meeting Flycast's stage 2.** It merged first (`bdc6121`), and this branch took `main` after Task 3. Stage 2 edited `places.AppContext`, `step._reads` and one outcome in `step._write_files`. This plan changes neither of the first two, but for a line of `AppContext`'s docstring (Task 2). Task 5 moves the launch out of `_write_files`, from just above stage 2's outcome.

## Global Constraints

- Docs before code in each task. `docs/` holds current facts only.
- `src/reap/settings/` names no app: every rule comes from a place, a mapping or the config.
- No stored-scan `format` bump: it stays `5`, and the cores' stays `1`.
- Your folder is only read. A file already in an app's folder is never written over, and nothing is deleted but reap's own `<file>.reap-tmp`.
- For system files, reap makes no folder under `Android/data`, on any volume.
- Not edited: `docs/spec.md`'s Status paragraph and count sentences in shared docs. The Status sentence is in `tasks/2026-12-22-system-files-design.md`.
- Never `adb`. Never merge into `main`, push or rebase. Commits on `claude/system-files-design-9f558c`, a subject line only.
- Every subagent runs on Opus.
- Both suites are green at the end of each task: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`, which can run at the same time. The baseline was 1566 passed, 1 skipped; with `main` merged in after Task 3 it is 1840 passed, 1 skipped.

## Review Focus

The inputs the design doesn't spell out that are likeliest to bite a person, each with the test that pins it:

1. Your file or folder and the core's differ only in case, as in `BIOS_CD_U.BIN` or `FBNeo`: it's the same one, and a file is copied under the name the core writes (Task 4, `test_a_name_in_another_case_is_…`, `test_a_core_folder_in_another_case_is_…`).
2. `BIOS` is on an SD card and saves are on internal storage: files are read, copied and picked from the card, and a card taken out after `plan` is a failure, not silence (Task 4, `test_files_on_a_card_…`, `test_files_the_plan_listed_that_are_gone_fail`; Task 7, `test_a_set_on_a_card_…`).
3. The device runs out of space in the middle of a copy: no half file is left under the real name, and the next system goes on (Task 4, `test_a_copy_the_device_refuses_…`).
4. A wrong file with the right name is in the app's folder already: it's left, it doesn't meet the need, and `plan` says how to replace it (Task 4, `test_a_wrong_file_in_the_apps_folder_…`).
5. A folder that `--move-files` would empty holds an app's system files: it's never moved from, whether or not this run needs them. (Task 4, `test_move_files_never_moves_a_folder_that_holds_system_files`; Task 7, `test_move_files_never_moves_a_data_folder_…`).

## Where this plan differs from the design

1. **Folders are named by system id,** `BIOS/sony_playstation_2`, as copy-library names them. `scoped._system_folders` takes a table, so this is one table of ids to themselves.
2. **The warning says "may not work without",** not "needs". A NAOMI or Neo Geo set can carry its own BIOS, and a Super Game Boy game does start without one.
3. **A file that would need a new folder in the app's own storage isn't copied,** and a note says so. The design covered only the app's main folder. The 42 files in `sega_dreamcast/dc/` are left out by 15.
4. **Names are matched without case,** folders too, and a file the app looks for is copied under the app's spelling.
5. **Sizes count when copying too,** those in `holds` and those any enabled system of the app needs. Flycast's stored scan says `dc_boot.bin` is 2 MiB, so a shorter one isn't copied. A short `SGB1.sfc` in the SNES folder can't keep Super Game Boy's good one out while both are enabled.
6. **When the only thing that would meet a need is a file of yours that isn't copied, the warning says that,** in place of "none in".
7. **Two systems of one app can want different files in one place** (FinalBurn Neo's and Neo Geo's `neogeo.zip`). The first is copied, and a note on every run says the other isn't, while the two differ. A file there already stays.
8. **A pick of your own is left alone only where reap can see it:** the DSi set, by its `nand.bin`. A DS set picked elsewhere looks like any other folder, so reap asks for yours once.
9. **`needs` can carry a `hint`,** added to the warning. ColecoVision's names RetroArch's own downloader, which decision 8 asked for.
10. **The picks name the menu,** read in melonDS 2.0.1's and WatermelonDS 0.8.1's source: `Settings > System > Custom BIOS and firmware`.
11. **Fewer functions change than the design listed:** `places.AppContext`, `_wanted`, `_by`, `_label` and `step._reads` stay as they are.
12. **`only_beside_rom` is a new field of an entry.** MAME 2003-Plus reads ROM sets, a BIOS's among them, only from the folder of the game (`src/fileio.c:215-259` at `60b0504c`), so reap doesn't copy them and names the ROM folder instead.
13. **An empty file is no BIOS:** it isn't copied and meets no need.
14. **More than three files of one folder that differ are one note.**
15. **Where the stored scan lists the files an app looks for (`holds`), only those are copied.** Dolphin and Flycast keep their saves in the same folders. A file of yours that isn't used is said: one an app doesn't look for, one a folder too deep, and one in no folder the app takes.
16. **A folder is asked for once its set is complete.** The design said once it holds a file the app looks for, but both DS apps check for every file, by exact name: with half a set and custom BIOS on, games that start today would stop. Until then a warning says what's wrong with the set.
17. **`--move-files` never moves from a folder with one in it that you picked in an app,** where reap reads the app's grants. This closes a limit of today's: a DS set has nothing that marks it. Folders are compared as Android does, whatever their case, and a move into a parent folder takes nothing of yours along.
18. **NetherSX2's by-hand line names its folder too,** since the rule is for every app set by hand.

**The two functions asked of the Dolphin step thread do what this needs.** `scoped._system_folders(values, table, app, root)` is called with the ids. `step._wait_for(dev, paths)` takes a folder; Task 5 puts the launch around it in `_open_once`.

## Known limits

- A file with the right name and size and the wrong contents isn't noticed.
- An entry in `needs` can go stale when a core changes, and nothing would say so. The test suite only checks that its systems and cores exist.
- For a core whose files go in a subfolder (`fbneo`, `neocd`, `vice`, `Mupen64plus`), RetroArch without its storage permission gets a note instead of a copy, and Neo Geo on `fbneo` a warning too. reap grants it the permission.
- A key of your own can make RetroArch's system folder one of yours, such as `BIOS/sega_cd`. Then other systems' files are copied into it, since that is where RetroArch looks.
- Flycast's first run is `tap`, so on a fresh device reap won't open it: NAOMI's BIOS is copied on the `apply` after you have.
- A file whose name has a line break in it isn't copied right: that system's copy fails.
- A folder standing where a file should go is reported, and listed again on every run until you remove it.
- When `system_directory` names your own folder for a system whose core has a folder of its own (`neocd`), the files aren't moved into it: a note says to.
- A file that got to its place between `plan` and `apply` counts as a failure of that copy, whether or not it's the same as yours.
- RetroArch's `systemfiles_in_content_dir`, off by default, makes a core look beside its game instead. reap doesn't look at it.
- TurboGrafx-CD's need is the core's default, `syscard3.pce`. With another BIOS chosen in the core's option, the warning is wrong.

## Shared functions this changes

| where | task | change |
|---|---|---|
| `src/reap/data/settings.json`, `defaults.yaml`; `config/validate.py` | 1 | the new name, and the hint for the old one |
| `settings/scoped.py` | 1 | new `_system_file_folders` |
| `settings/places.py`: `move`, `SYSTEM_PURPOSES` | 1 | `move` loses its early return for system files; the constant's comment |
| `settings/moving.py`: `_moves` | 1 | its system-files branch goes. The new module locates every system-files place instead, so `--move-files` still sees them |
| `settings/wanted.py`: `_by_hand`, `app_wanted` | 1 | the system-files line names each system's folder (a new `system_files` argument) |
| `settings/wanted.py`: `Instruction`, `join_and` | 2 | new `repeats`; new `join_or` |
| `appdata/mapping.py`: `_MAPPING_BLOCKS`, `Mapping`, `load_mapping`, `check_mapping` | 2 | the `system_files` block: `SystemFiles`, `SystemFeed`, `NeededFile` |
| `settings/files.py`: `AppWork` | 2, 4 | new `warnings` and `copies`; new `Copies` |
| `settings/step.py`: `_work` | 1, 2, 4 | calls the module; keeps listing an instruction that `repeats` |
| `settings/step.py`: `_lines` | 2, 4 | the warnings; the `copy` line |
| `settings/step.py`: `plan`, `apply` | 4 | copies are a change |
| `settings/step.py`: `_apply_app` | 4, 5, 6 | copies are kept to the plan's and made after the files and moves; the app's first run, once, before its files move or are written |
| `settings/step.py`: `_closes` | 5 | an app opened for its folder is one `apply` closes |
| `settings/step.py`: `_write_files` | 5 | it no longer launches the app: `_open_once` does, for all that `_to_make` gives |
| `tests/fakes.py`: `FakeDevice` | 2, 4 | answers the `find … stat` listing and `cmp` |

## Applying a diff

Each diff below is labelled, such as `2-tests`, and applies on the commit before it. To take one from this file:

```bash
python3 -I -c 'import re,sys; t=open(sys.argv[1]).read(); sys.stdout.write(re.search(r"<!-- diff %s -->\n`{5}diff\n(.*?)`{5}\n" % re.escape(sys.argv[2]), t, re.S)[1])' plans/2026-12-22-system-files.md 2-tests | git apply
```

---

### Task 1: The setting's new name, and each system's own folder

**Built in `c1c426e`.**

`folders.bios` becomes `folders.system_files`; the default stays `BIOS`. An app set by hand is told its systems' own folders under it. System-files places leave `_moves` for the new module, which so far only says where an app expects them, as `plan` does today.

**Files:**

- Modify: `docs/topics/configuration.md`
- Modify: `docs/topics/defaults.md`
- Modify: `docs/topics/settings.md`
- Modify: `src/reap/config/validate.py`
- Modify: `src/reap/data/defaults.yaml`
- Modify: `src/reap/data/settings.json`
- Modify: `src/reap/settings/moving.py`
- Modify: `src/reap/settings/places.py`
- Modify: `src/reap/settings/scoped.py`
- Modify: `src/reap/settings/step.py`
- Create: `src/reap/settings/system_files.py`
- Modify: `src/reap/settings/wanted.py`
- Modify: `tests/test_appdata.py`
- Modify: `tests/test_builtin_data.py`
- Modify: `tests/test_resolve.py`
- Modify: `tests/test_settings_places.py`
- Create: `tests/test_settings_system_files.py`
- Modify: `tests/test_validate.py`

**Interfaces:**
- Consumes: `scoped._system_folders(values, table, app, root) -> dict[str, str]`, `wanted.absolute(storage, folder) -> str`.
- Produces: `scoped._system_file_folders(values: dict, app: str, root: str) -> dict[str, str]`, each enabled system `app` runs with its folder under `root`; `app_wanted(…, system_files: list[str] | None = None)`; in `step._work`, `yours`, the absolute `folders.system_files`; the module `reap.settings.system_files`.

- [ ] **Step 1: The docs**

<!-- diff 1-docs -->
`````diff
diff --git a/docs/topics/configuration.md b/docs/topics/configuration.md
index 728cdc8..d09f174 100644
--- a/docs/topics/configuration.md
+++ b/docs/topics/configuration.md
@@ -198,7 +198,7 @@ A raw key that the app's stored scan marks `secret` shows `(secret)` instead of
 | `device.storage` | absolute path | `/storage/emulated/0` | The storage the folders live on; every relative folder is under it ([settings.md](settings.md#folders)). |
 | `settings.hotkeys.<action>` | a button, or `none` | the default scheme ([defaults.md](defaults.md#settings)) | `<action>` is `modifier`, `menu`, `save_state`, `load_state`, `fast_forward`, `exit` or `show_fps` ([settings.md](settings.md#hotkeys)). |
 | `settings.controls.layout` | `xbox` \| `nintendo` | `xbox` | Which way round apps take the four face buttons ([settings.md](settings.md#controls)). |
-| `settings.folders.<name>` | path, relative to `device.storage` unless it starts with `/` | the default scheme | `<name>` is `roms`, `bios`, `saves` or `states` ([settings.md](settings.md#folders)). |
+| `settings.folders.<name>` | path, relative to `device.storage` unless it starts with `/` | the default scheme | `<name>` is `roms`, `system_files`, `saves` or `states` ([settings.md](settings.md#folders)). |
 | `profiles[].name` | string | — | A name for this profile. `config show` names it, and for a profile that matches by serial, `reap -d <name>` selects that device. |
 | `profiles[].match` | map | — | The keys described under [Matching a device](#matching-a-device). |
 | `profiles[].controller` | controller facts | built in for the target models, from `data/models/` ([defaults.md](defaults.md#model-profiles)) | A model's pad: its arrangement switch, and in each arrangement its identity and what each slot sends ([devices.md](devices.md#controllers); the fields are in [scanning.md](scanning.md#the-facts)). Only in a profile that matches by model or serial. |
diff --git a/docs/topics/defaults.md b/docs/topics/defaults.md
index 5018416..ba8c4cb 100644
--- a/docs/topics/defaults.md
+++ b/docs/topics/defaults.md
@@ -205,7 +205,7 @@ these on every app that can take them.
 | `settings.controls.layout` | `xbox` |
 | `device.storage` | `/storage/emulated/0` |
 | `settings.folders.roms` | `ROMs` |
-| `settings.folders.bios` | `BIOS` |
+| `settings.folders.system_files` | `BIOS` |
 | `settings.folders.saves` | `Save Files` |
 | `settings.folders.states` | `Save States` |
 
diff --git a/docs/topics/settings.md b/docs/topics/settings.md
index 5b7f69a..7deab1b 100644
--- a/docs/topics/settings.md
+++ b/docs/topics/settings.md
@@ -26,7 +26,7 @@ settings:                     # every app
   hotkeys:  {modifier: select, menu: west, save_state: r1, load_state: l1,
              fast_forward: r2, exit: start, show_fps: north}
   controls: {layout: xbox}
-  folders:  {roms: ROMs, bios: BIOS, saves: Save Files, states: Save States}
+  folders:  {roms: ROMs, system_files: BIOS, saves: Save Files, states: Save States}
 apps:
   <app>:
     settings: {controls: {layout: nintendo}}      # settings, for this app only
@@ -52,7 +52,7 @@ systems:
 | `hotkeys.exit` | a button, or `none` | leaves the game |
 | `hotkeys.show_fps` | a button, or `none` | shows or hides the frame rate |
 | `controls.layout` | `xbox`, `nintendo` | which way round the app takes the four face buttons |
-| `folders.roms`, `folders.bios`, `folders.saves`, `folders.states` | a path on the device, relative to `device.storage` unless it starts with `/` | where each app looks for games and BIOS files, and where it keeps saves and states |
+| `folders.roms`, `folders.system_files`, `folders.saves`, `folders.states` | a path on the device, relative to `device.storage` unless it starts with `/` | where your games and your system files (BIOS, firmware and disk images) are, and where each app keeps saves and states |
 
 `none` is a value, not a removal, so the waterfall's rule that there is no "unset"
 ([configuration.md](configuration.md#merging)) still holds.
@@ -124,8 +124,8 @@ app's mapping names, which are the ones the app wouldn't get right by itself
 
 ### Folders
 
-The four `folders.*` settings name the **purpose folders**: where every app looks for games and BIOS files,
-and where it keeps saves and save states. For each app and each purpose:
+The four `folders.*` settings name the **purpose folders**: where your games and your system files are, and where
+every app keeps saves and save states. For each app and each purpose:
 
 - **The app lets reap move it:** reap points the app at your folder. It writes a key when the app can
   use paths on that device and its file can be reached; otherwise it lists an instruction, usually a
@@ -137,8 +137,8 @@ and where it keeps saves and save states. For each app and each purpose:
     ([An app's data folder](#an-apps-data-folder)).
 - **System files** (BIOS, firmware and disk images) are placed by a later revision
   ([spec.md](../spec.md#planned-later-revisions)). Until then reap writes no such folder, even where the
-  app would let reap move it (RetroArch's `system_directory`), so `folders.bios` is declared but not used
-  yet, and `plan` notes, once for each app, where it expects them.
+  app would let reap move it (RetroArch's `system_directory`), and `plan` notes, once for each app, where it
+  expects them. An app whose settings are all by hand is told where yours are.
 
 What each app allows is in its stored scan and mapping ([scanning.md](scanning.md#the-two-files-for-each-app)).
 
@@ -147,6 +147,9 @@ What each app allows is in its stored scan and mapping ([scanning.md](scanning.m
   [scanning.md](scanning.md#the-folder-table) holds all 49). That's what makes a per-system file of
   RetroArch's a content-folder file, and names ES-DE's system for each of reap's
   ([writing.md](writing.md#es-de-and-retroarchs-cores)).
+- **`folders.system_files` has one folder per system too, named by reap's own name for the system:**
+  `BIOS/sony_playstation_2`, `BIOS/sega_cd`. That is where copy-library puts them. A `folders.system_files` you set for one
+  app holds the same folders.
 - **An app that takes its ROM folder by a pick, or by hand,** is asked for each enabled system's own folder under
   `folders.roms`, such as `ROMs/gc` for Dolphin, not for `ROMs` itself
   ([writing.md](writing.md#the-rom-folder-an-app-is-asked-for)). A `folders.roms` you set for that app is used as you
@@ -157,6 +160,9 @@ What each app allows is in its stored scan and mapping ([scanning.md](scanning.m
     risks an app normalising it, so that `plan` never settles.
   - A folder is relative to `device.storage` unless it starts with `/`, so `Save Files` means
     `/storage/emulated/0/Save Files`.
+  - **With your games on a card and saves on internal storage,** which is where RetroArch can write them, leave
+    `device.storage` alone and give the two folders that are on the card their full paths:
+    `folders: {roms: /storage/1234-ABCD/ROMs, system_files: /storage/1234-ABCD/BIOS}`.
 - **A folder an app takes only through Android's folder picker** can't be set over adb. The pick is what
   gives the app access to the folder, so writing the folder's address into the app's config achieves
   nothing. reap creates the folder, and `plan` lists an instruction that names the path to pick
`````

- [ ] **Step 2: The tests**

<!-- diff 1-tests -->
`````diff
diff --git a/tests/test_appdata.py b/tests/test_appdata.py
index 0863d19..71b27db 100644
--- a/tests/test_appdata.py
+++ b/tests/test_appdata.py
@@ -715,7 +715,7 @@ def test_the_shipped_settings_list_has_the_14_settings():
     assert sorted(settings) == sorted([
         "device.controller_mode", "device.storage", "hotkeys.modifier", "hotkeys.menu", "hotkeys.save_state",
         "hotkeys.load_state", "hotkeys.fast_forward", "hotkeys.exit", "hotkeys.show_fps", "controls.layout",
-        "folders.roms", "folders.bios", "folders.saves", "folders.states"])
+        "folders.roms", "folders.system_files", "folders.saves", "folders.states"])
     assert settings["device.controller_mode"] == Setting("device.controller_mode", "enum", ("xbox", "retro"))
     assert settings["device.storage"].type == "absolute_path" and settings["device.storage"].device_wide
     assert settings["hotkeys.menu"].type == "button" and not settings["hotkeys.menu"].device_wide
diff --git a/tests/test_builtin_data.py b/tests/test_builtin_data.py
index 4abc02b..0ea62b8 100644
--- a/tests/test_builtin_data.py
+++ b/tests/test_builtin_data.py
@@ -129,7 +129,7 @@ def test_the_default_scheme_is_the_one_defaults_md_tables():
         "hotkeys": {"modifier": "select", "menu": "west", "save_state": "r1", "load_state": "l1",
                     "fast_forward": "r2", "exit": "start", "show_fps": "north"},
         "controls": {"layout": "xbox"},
-        "folders": {"roms": "ROMs", "bios": "BIOS", "saves": "Save Files", "states": "Save States"},
+        "folders": {"roms": "ROMs", "system_files": "BIOS", "saves": "Save Files", "states": "Save States"},
     }
 
 
diff --git a/tests/test_resolve.py b/tests/test_resolve.py
index 19356d3..73e5ae0 100644
--- a/tests/test_resolve.py
+++ b/tests/test_resolve.py
@@ -33,7 +33,7 @@ BUILTIN = Builtin(
             "hotkeys": {"modifier": "select", "menu": "west", "save_state": "r1", "load_state": "l1",
                         "fast_forward": "r2", "exit": "start", "show_fps": "north"},
             "controls": {"layout": "xbox"},
-            "folders": {"roms": "ROMs", "bios": "BIOS", "saves": "Save Files", "states": "Save States"},
+            "folders": {"roms": "ROMs", "system_files": "BIOS", "saves": "Save Files", "states": "Save States"},
         },
     },
     profiles=[
diff --git a/tests/test_settings_places.py b/tests/test_settings_places.py
index ed02c72..eb597fb 100644
--- a/tests/test_settings_places.py
+++ b/tests/test_settings_places.py
@@ -90,10 +90,14 @@ def test_retroarch_saves_move_by_key_when_it_can_write_the_folder():
     assert move(ctx, "saves", locate(ctx, "saves"), "/storage/emulated/0/RetroArch/saves") is None  # already there
 
 
-def test_a_bios_place_is_a_note_only():
+def test_where_an_app_expects_its_system_files_names_each_folder_once():
     ctx = retroarch_ctx(Access(LEGACY, True, False))
-    got = move(ctx, "bios", locate(ctx, "bios"), "/storage/emulated/0/BIOS")
-    assert got == Note("retroarch expects its system files in /storage/emulated/0/RetroArch/system")
+    assert system_files("retroarch", [locate(ctx, "bios")]) == Note("retroarch expects its system files in /storage/emulated/0/RetroArch/system")
+    ctx = melonds_ctx()
+    in_bios = Located("bios_ds", f"{STORAGE}/BIOS", "primary", "grant")
+    assert system_files("melonds", [in_bios, locate(ctx, "bios_ds"), in_bios, locate(ctx, "bios_dsi")]) == Note(
+        "melonds expects its system files in /storage/emulated/0/BIOS and a folder you pick in the app"
+    )
 
 
 def test_ppsspp_data_on_android_13_has_no_default_and_is_found_by_its_marker():
@@ -127,18 +131,7 @@ def test_ppsspp_saves_inside_its_data_folder_stay_put():
     assert got == Note(f"ppsspp keeps its saves in {EMULATORS_PPSSPP}/PSP/SAVEDATA")
 
 
-def test_melonds_two_bios_places_are_two_notes_the_step_joins():
-    bios_folder = "/storage/emulated/0/BIOS"
-    ctx = melonds_ctx(folders={"bios": bios_folder})
-    ds = move(ctx, "bios_ds", locate(ctx, "bios_ds"), bios_folder)
-    dsi = move(ctx, "bios_dsi", locate(ctx, "bios_dsi"), bios_folder)
-    assert isinstance(ds, Note) and isinstance(dsi, Note)
-    assert ds.text.startswith("melonds expects its system files in") and dsi.text.startswith("melonds expects its system files in")
-    assert ds == Note("melonds expects its system files in a folder you pick in the app")
-    in_bios = Located("bios_ds", f"{STORAGE}/BIOS", "primary", "grant")
-    assert system_files("melonds", [in_bios, locate(ctx, "bios_ds"), in_bios, locate(ctx, "bios_dsi")]) == Note(
-        "melonds expects its system files in /storage/emulated/0/BIOS and a folder you pick in the app"
-    )  # the step's one note for the app: each folder once
+def test_melonds_picked_folders_are_labelled_by_their_setting():
     ctx = melonds_ctx(folders={"roms": f"{STORAGE}/ROMs", "saves": f"{STORAGE}/Save Files"})
     roms = move(ctx, "roms", locate(ctx, "roms"), f"{STORAGE}/ROMs")
     saves = move(ctx, "saves", locate(ctx, "saves"), f"{STORAGE}/Save Files")
diff --git a/tests/test_settings_system_files.py b/tests/test_settings_system_files.py
new file mode 100644
index 0000000..c103343
--- /dev/null
+++ b/tests/test_settings_system_files.py
@@ -0,0 +1,24 @@
+"""System files (docs/topics/writing.md#system-files) in the settings step: what each app is asked for, given or warned
+about, on a made-up Retroid Pocket Nova whose files live in `remote_files`."""
+
+import pytest
+
+from tests.test_settings_step import STORAGE, by_hand_line, enabled, rom_bench
+
+BIOS = f"{STORAGE}/BIOS"
+
+
+def bios_line(app, folder, where):
+    return by_hand_line(app, folder, where).replace("folders.roms", "folders.system_files")
+
+
+@pytest.mark.parametrize("app, config, folder, where", [
+    ("duckstation", enabled("sony_playstation"), f"{BIOS}/sony_playstation", "DuckStation"),
+    ("nethersx2", enabled(sony_playstation_2="nethersx2"), f"{BIOS}/sony_playstation_2", "NetherSX2"),
+    ("duckstation", enabled("sony_playstation") + "settings: {folders: {system_files: /storage/1234-ABCD/BIOS}}\n",
+     "/storage/1234-ABCD/BIOS/sony_playstation", "DuckStation"),  # a card, with saves left on internal storage
+    ("duckstation", "apps: {duckstation: {install: true}}\n", BIOS, "DuckStation"),  # it runs no enabled system
+])
+def test_an_app_set_by_hand_names_its_systems_own_folder(tmp_path, app, config, folder, where):
+    b = rom_bench(tmp_path, app, config)
+    assert bios_line(app, folder, where) in b.step.plan(b.run, b.earlier).lines
diff --git a/tests/test_validate.py b/tests/test_validate.py
index 5c444ec..1e94449 100644
--- a/tests/test_validate.py
+++ b/tests/test_validate.py
@@ -244,13 +244,18 @@ def test_settings_are_checked_inside_profiles_too():
     assert "profiles[0].settings.hotkeys.exit: expected a button" in message
 
 
+def test_the_old_name_of_the_system_files_folder_is_refused_with_the_new_one():
+    for data in ({"settings": {"folders": {"bios": "BIOS"}}}, {"apps": {"retroarch": {"settings": {"folders": {"bios": "BIOS"}}}}}):
+        assert "settings.folders: unknown key `bios` (did you mean `system_files`?)" in problems(data)
+
+
 def test_the_resolved_config_needs_a_value_for_every_setting():
     values = {"systems": {}, "apps": {}, "cores": {},
               "device": {"controller_mode": "xbox", "storage": "/storage/emulated/0"},
               "settings": {"hotkeys": {"modifier": "select", "menu": "west", "save_state": "r1", "load_state": "l1",
                                        "fast_forward": "r2", "exit": "start"},
                            "controls": {"layout": "xbox"},
-                           "folders": {"roms": "ROMs", "bios": "BIOS", "saves": "Save Files", "states": "Save States"}}}
+                           "folders": {"roms": "ROMs", "system_files": "BIOS", "saves": "Save Files", "states": "Save States"}}}
     with pytest.raises(ConfigError) as info:
         validate_resolved(values, "config for S1")
     assert "the built-in data gives no value for settings.hotkeys.show_fps; every setting needs a default" in str(info.value)
`````

- [ ] **Step 3: See them fail**

Run: `uv run --isolated --python 3.13 pytest -q`
Expected: 18 failed, 1553 passed, 1 skipped: the renamed setting has no default, and the by-hand lines name `folders.bios`.

- [ ] **Step 4: The code**

<!-- diff 1-code -->
`````diff
diff --git a/src/reap/config/validate.py b/src/reap/config/validate.py
index 19aa1c7..211decd 100644
--- a/src/reap/config/validate.py
+++ b/src/reap/config/validate.py
@@ -39,6 +39,7 @@ ENTRY_KEYS = {
     "cores": ("builds", "settings", "options"),
 }
 BUILD_KEYS = ("id", "min_gles")
+_RENAMED = {"folders.bios": "system_files"}  # a setting's old name, and the leaf it has now
 MATCH_KEYS = ("chipset", "model", "manufacturer", "codename", "serial")
 BOOL_KEYS = {"install", "import", "apps", "cores", "enabled", "hold"}
 TEXT_KEYS = {"emulator", "core", "package"}
@@ -215,7 +216,7 @@ def _check_settings(value, path, problems, settings, *, device, level) -> None:
         known = {s.leaf: s for s in settings.values() if s.group == group}
         for leaf, val in leaves.items():
             if leaf not in known:
-                problems.unknown(here, leaf, known)
+                problems.unknown(here, leaf, known, moved_to=_RENAMED.get(f"{group}.{leaf}"))
             elif (message := known[leaf].check(val)) is not None:
                 problems.add(f"{here}.{leaf}: {message}")
 
diff --git a/src/reap/data/defaults.yaml b/src/reap/data/defaults.yaml
index 66199e2..c8198b5 100644
--- a/src/reap/data/defaults.yaml
+++ b/src/reap/data/defaults.yaml
@@ -21,7 +21,7 @@ device:
 settings:
   hotkeys: {modifier: select, menu: west, save_state: r1, load_state: l1, fast_forward: r2, exit: start, show_fps: north}
   controls: {layout: xbox}
-  folders: {roms: ROMs, bios: BIOS, saves: Save Files, states: Save States}
+  folders: {roms: ROMs, system_files: BIOS, saves: Save Files, states: Save States}
 
 chipsets:
   snapdragon_865:
diff --git a/src/reap/data/settings.json b/src/reap/data/settings.json
index 842f3e0..b41ef51 100644
--- a/src/reap/data/settings.json
+++ b/src/reap/data/settings.json
@@ -10,7 +10,7 @@
   "hotkeys.show_fps": {"type": "button"},
   "controls.layout": {"type": "enum", "values": ["xbox", "nintendo"]},
   "folders.roms": {"type": "path"},
-  "folders.bios": {"type": "path"},
+  "folders.system_files": {"type": "path"},
   "folders.saves": {"type": "path"},
   "folders.states": {"type": "path"}
 }
diff --git a/src/reap/settings/moving.py b/src/reap/settings/moving.py
index 65e4cf9..39abefd 100644
--- a/src/reap/settings/moving.py
+++ b/src/reap/settings/moving.py
@@ -19,7 +19,7 @@ from reap.install.apply import NOT_ATTEMPTED
 from reap.run import DeviceRun, Outcome
 from reap.settings.files import AppWork, FileWork, Reads, _listing, _lost
 from reap.settings.places import (
-    SYSTEM_PURPOSES, AppContext, FolderMove, Located, is_volume_root, locate, move, system_files, within,
+    AppContext, FolderMove, Located, is_volume_root, locate, move, within,
 )
 from reap.settings.wanted import Instruction, KeyChange, Note, absolute
 
@@ -93,14 +93,13 @@ def _moves(
 ) -> list[KeyChange | Instruction]:
     """Each place of a purpose you set a folder for (and the data place, with a data_folder), moved there by the
     first of its movers that works: a key to write or an instruction, and what it leaves behind in `work.moves`;
-    a note goes to `work.notes`, the system-files places' as one note for the app. A place whose items moved to
-    your folder before you picked it (its pick `recorded`, its marker there) goes in `pending`, with a note.
+    a note goes to `work.notes`. A place whose items moved to your folder before you picked it (its pick `recorded`,
+    its marker there) goes in `pending`, with a note. System-files places aren't here (`reap.settings.system_files`).
     `move_files` is --move-files. `roms` holds the ROM folder of each system the app runs, which a ROM folder that
     moves by the picker is asked for one by one, each its own instruction and none leaving anything behind."""
     ctx = reads.ctx
     wanted = [*([("data", ctx.data_folder)] if ctx.data_folder else []), *ctx.folders.items()]  # data: asked for first
     got: list[KeyChange | Instruction] = []
-    system: list[Located] = []
     for purpose, folder in wanted:
         for name, rom_system, target in _asked(ctx, purpose, folder, roms):
             if rom_system is None:
@@ -114,9 +113,7 @@ def _moves(
             moved = move(ctx, name, located, target)
             if rom_system is not None and isinstance(moved, Instruction):
                 moved = replace(moved, label=f"{moved.label}.{rom_system}")
-            if purpose in SYSTEM_PURPOSES and isinstance(moved, Note):
-                system.append(located)
-            elif isinstance(moved, Note):
+            if isinstance(moved, Note):
                 work.notes.append(moved.text)
             elif moved is not None:
                 got.append(moved)
@@ -128,8 +125,6 @@ def _moves(
                                       " its settings can be written")
                 elif rom_system is None:  # else reap doesn't know what else was picked
                     _left(reads, work, name, located, moved, held, move_files)
-    if system:
-        work.notes.append(system_files(ctx.app, system).text)
     return got
 
 
diff --git a/src/reap/settings/places.py b/src/reap/settings/places.py
index ed5c7bc..96f7279 100644
--- a/src/reap/settings/places.py
+++ b/src/reap/settings/places.py
@@ -31,7 +31,7 @@ _VOLUME_ROOT = r"(?:/storage/emulated/0|/sdcard|/storage/[0-9A-F]{4}-[0-9A-F]{4}
 # Android/data and Android/obb folders with everything under them (to confirm on a device in phase 6)
 _PICKER_REFUSES = re.compile(_VOLUME_ROOT + r"(?:/Download|/Android/(?:data|obb)(?:/.*)?)?")
 
-SYSTEM_PURPOSES = ("bios", "firmware")  # system files: never moved; placing them is a later revision (design decision 9)
+SYSTEM_PURPOSES = ("bios", "firmware")  # system files, which reap.settings.system_files brings to each place
 DATA_FOLDER = "data_folder"  # the label a data place's move is listed and recorded under
 
 __all__ = [  # absolute and join_and: reap.settings.wanted's
@@ -420,14 +420,11 @@ def system_files(app: str, located: list[Located]) -> Note:
 
 def move(ctx: AppContext, name: str, located: Located, wanted: str) -> KeyChange | Instruction | Note | None:
     """How place `name` moves from where it is to `wanted` (docs/topics/writing.md#moving-a-place-to-your-folder): the
-    first of its movers that works here. A system-files place (`bios`, `firmware`) is never moved: a note says where
-    the app expects them, which the step joins into one per app. A place nothing moves stays put, with a note; the
-    data place stays put without one."""
+    first of its movers that works here. A place nothing moves stays put, with a note; the data place stays put
+    without one."""
     if located.path == wanted:
         return None
     place = ctx.facts.places[name]
-    if place.purpose in SYSTEM_PURPOSES:
-        return system_files(ctx.app, [located])
     label = _label(ctx, name, place)
     for mover in place.moved_by:
         got = _by(ctx, name, place, mover, located, wanted, label)
diff --git a/src/reap/settings/scoped.py b/src/reap/settings/scoped.py
index bebfd0c..2a01d91 100644
--- a/src/reap/settings/scoped.py
+++ b/src/reap/settings/scoped.py
@@ -65,6 +65,12 @@ def _rom_folders(values: dict, effects: dict, table: dict[str, str], app: str, s
     return _system_folders(values, table, app, absolute(storage, text(value)))
 
 
+def _system_file_folders(values: dict, app: str, root: str) -> dict[str, str]:
+    """The folder each enabled system `app` runs has your system files in, under `root` (`folders.system_files`): named
+    by the system's id, as copy-library names it (docs/topics/writing.md#system-files)."""
+    return _system_folders(values, {system: system for system in values["systems"]}, app, root)
+
+
 def _cores(systems: list[tuple[str, dict]]) -> list[str]:
     """The cores these systems run on, each once, sorted."""
     return sorted({spec["core"] for _system, spec in systems if spec.get("core")})
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index e4a7341..d07ad9c 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -26,7 +26,10 @@ from reap.settings.files import AppWork, FileWork, Reads, _lost, rewrite, same,
 from reap.settings.formats import FormatError
 from reap.settings.moving import _count, _keeping, _key_folders, _move_folders, _moves, _refusals, _waits
 from reap.settings.places import DATA_FOLDER, AppContext, FolderMove, data_place, join_and, within
-from reap.settings.scoped import _no_folder_known, _no_folder_notes, _rom_folders, _runs, _scoped
+from reap.settings.scoped import (
+    _no_folder_known, _no_folder_notes, _rom_folders, _runs, _scoped, _system_file_folders,
+)
+from reap.settings.system_files import _system_files
 from reap.settings.wanted import Instruction, KeyChange, Note, Scoped, absolute, app_wanted, arrangement_for
 
 sleep = time.sleep  # every wait; tests replace it
@@ -226,8 +229,10 @@ class SettingsStep:
         arrangement = arrangement_for(*_controller(run))[0]
         table = self.apps.folders()
         roms = _rom_folders(run.values, effects, table, key, storage)
+        yours = absolute(storage, text(effects["folders.system_files"][0]))  # the folder your system files are in
         wanted = app_wanted(
-            key, mapping, stored, self.settings, effects, arrangement, storage=storage, roms=list(roms.values())
+            key, mapping, stored, self.settings, effects, arrangement, storage=storage, roms=list(roms.values()),
+            system_files=list(_system_file_folders(run.values, key, yours).values()),
         )
         wanted += [_no_folder_known(key, system) for system, _spec in _runs(run.values, key) if system not in table]
         work.notes += [item.text for item in wanted if isinstance(item, Note)]
@@ -239,6 +244,7 @@ class SettingsStep:
             reads = self._reads(run, app_plan, grants, info, predicted, stored.facts, effects, storage)
             pending: dict[str, str] = {}  # a place whose items moved to its new folder, before you pick it
             wanted += _moves(reads, work, recorded, held, pending, self._move_files, roms)
+            _system_files(reads, work)
             scoped = _scoped(self.apps, self.settings, run, reads, work, wanted, arrangement, storage, pending)
             work.notes += [item.text for item in scoped if isinstance(item, Note)]
             wanted += scoped
diff --git a/src/reap/settings/system_files.py b/src/reap/settings/system_files.py
new file mode 100644
index 0000000..a5f971f
--- /dev/null
+++ b/src/reap/settings/system_files.py
@@ -0,0 +1,15 @@
+"""Your system files (BIOS, firmware and disk images), and how each reaches the app that needs it
+(docs/topics/writing.md#system-files), for the settings step. Until a mapping says what a place needs, `plan` says where
+the app expects them."""
+
+from __future__ import annotations
+
+from reap.settings.files import AppWork, Reads
+from reap.settings.places import SYSTEM_PURPOSES, system_files
+
+
+def _system_files(reads: Reads, work: AppWork) -> None:
+    """The one note for the app's system-files places."""
+    places = [name for name, place in reads.facts.places.items() if place.purpose in SYSTEM_PURPOSES]
+    if places:
+        work.notes.append(system_files(work.key, [reads.located(name) for name in places]).text)
diff --git a/src/reap/settings/wanted.py b/src/reap/settings/wanted.py
index b2e9cd3..1f0720c 100644
--- a/src/reap/settings/wanted.py
+++ b/src/reap/settings/wanted.py
@@ -103,18 +103,21 @@ def join_and(items: list[str]) -> str:
 
 
 def _by_hand(
-    by_hand: ByHand, settings: dict[str, Setting], effective: _Effective, storage: str, roms: list[str]
+    by_hand: ByHand, settings: dict[str, Setting], effective: _Effective, storage: str, roms: list[str],
+    system_files: list[str],
 ) -> list[Instruction]:
-    """Every setting's value once, with where the app sets them all. `roms` are the folders `folders.roms` names for
-    the app, its systems' own; empty, the setting's value is the folder."""
+    """Every setting's value once, with where the app sets them all. `roms` and `system_files` are the folders
+    `folders.roms` and `folders.system_files` name for the app, its systems' own; empty, the setting's value is the
+    folder."""
+    own = {"folders.roms": roms, "folders.system_files": system_files}
     got = []
     for name, setting in settings.items():
         if setting.device_wide:
             continue
         value = text(effective[name][0])
         shown = absolute(storage, value) if setting.group == "folders" else value
-        if name == "folders.roms" and roms:
-            shown = join_and(roms)
+        if own.get(name):
+            shown = join_and(own[name])
         got.append(Instruction(name, f"{name} = {shown}, {by_hand.where}"))
     return got
 
@@ -238,13 +241,14 @@ def app_wanted(
     arrangement: Arrangement | None,
     storage: str = "/storage/emulated/0",
     roms: list[str] | None = None,
+    system_files: list[str] | None = None,
 ) -> list[KeyChange | Instruction | Note]:
     """What `app` should hold for the values in `effective`, in this order: each route in the mapping's order, a note
     for each setting it has no route for (one for all its hotkeys when it routes none), then its binds. A mapping's
-    `by_hand` block gives one instruction per setting instead, its folders on `storage` and its ROM folder the ones in
-    `roms`, where there are any."""
+    `by_hand` block gives one instruction per setting instead, its folders on `storage`, and its ROM and system-files
+    folders the ones in `roms` and `system_files`, where there are any."""
     if mapping.by_hand is not None:
-        return _by_hand(mapping.by_hand, settings, effective, storage, roms or [])
+        return _by_hand(mapping.by_hand, settings, effective, storage, roms or [], system_files or [])
     shape = _shape(mapping, stored)
     mod = text(effective["hotkeys.modifier"][0])
     got: list[KeyChange | Instruction | Note] = []
`````

- [ ] **Step 5: See everything pass**

Run at the same time: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: 1571 passed, 1 skipped, on each.

- [ ] **Step 6: Commit**

```bash
git add -A docs src tasks tests
git commit -m "folders.system_files, in place of folders.bios: a folder for each system, named by its id"
```

### Task 2: What a system needs: the mapping's block, the warnings, and asking in the app

**Built in `3d3deb5`. What its review found is fixed in `508798c`.**

The `system_files` block, checked when a mapping loads. For each enabled system reap lists your folder and warns when nothing in it, or in the app's, meets the need. A place whose block says `ask` gets an instruction on every run until the app's folder holds what's needed. DuckStation's block is here. So are three small corrections from Task 1's review: a test row, a docstring in `places.py` and an import in `moving.py`.

**Files:**

- Modify: `docs/architecture.md`
- Modify: `docs/spec.md`
- Modify: `docs/topics/scanning.md`
- Modify: `docs/topics/settings.md`
- Modify: `docs/topics/writing.md`
- Modify: `src/reap/appdata/__init__.py`
- Modify: `src/reap/appdata/mapping.py`
- Modify: `src/reap/data/apps/duckstation.yaml`
- Modify: `src/reap/settings/files.py`
- Modify: `src/reap/settings/moving.py`
- Modify: `src/reap/settings/places.py`
- Modify: `src/reap/settings/step.py`
- Modify: `src/reap/settings/system_files.py`
- Modify: `src/reap/settings/wanted.py`
- Modify: `tests/fakes.py`
- Modify: `tests/test_appdata.py`
- Modify: `tests/test_settings_system_files.py`

**Interfaces:**
- Consumes: Task 1's `_system_file_folders` and `yours`; `scoped._runs(values, app)`; `places.system_files(app, located) -> Note`; `moving._FOUND`; `files._lost(dev) -> bool`.
- Produces: `NeededFile(name="*", sizes=(), range=())` with `named(path) -> bool` and `fits(size) -> bool`; `SystemFeed(needs, source, hint, from_, into, beside_rom)`; `SystemFiles(systems, cores, ask, also)` with `feeds(systems) -> list[tuple[str, SystemFeed]]`; `Mapping.system_files: dict[str, SystemFiles]`; `Instruction.repeats`; `join_or`; `AppWork.warnings`; in the module, `_tree`, `_held`, `_inside`, `_under`, `_unmet`, `_size`, `_sizes`, `_what`, `_lacks`, `_asked`; in the tests, `system_bench`, `of`, `warned`.

- [ ] **Step 1: The docs**

<!-- diff 2-docs -->
`````diff
diff --git a/docs/architecture.md b/docs/architecture.md
index 60f9035..03b8ed4 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -65,7 +65,7 @@ pack release ──────fetch──────────────
 | `appdata/__init__.py` | the names the rest of reap imports, all from `reap.appdata`; the modules below are the package's own business | |
 | `appdata/scan.py` | the stored scans, `data/apps/<app>.scan.json`: the closed schema (`Place`, `Key`, `Facts`, `Scan`, `StoredScan`), reading them (`load_stored`) and writing them deterministically (`dump_stored`, `save_stored`); what is asked of the facts (`own_files`, `raw_files`, `data_folder_moves`, `find_key`, `check_raw_value`) | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
 | `appdata/settings.py` | the settings list, `data/settings.json` (`Setting`, `load_settings`) | [settings.md](topics/settings.md#how-a-setting-is-defined) |
-| `appdata/mapping.py` | the mappings, `data/apps/<app>.yaml`: their schema (`Mapping`, `Route`, `Binds`, `DeviceKey`, `FirstRun`, `Chords`, `Refusal`, `ByHand`, `Emulator`), reading them (`load_mapping`), their one `reviewed` line (`save_reviewed`), and `check_mapping`, what a mapping names against the stored scan and the settings list | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
+| `appdata/mapping.py` | the mappings, `data/apps/<app>.yaml`: their schema (`Mapping`, `Route`, `Binds`, `DeviceKey`, `FirstRun`, `Chords`, `Refusal`, `SystemFiles`, `SystemFeed`, `NeededFile`, `ByHand`, `Emulator`), reading them (`load_mapping`), their one `reviewed` line (`save_reviewed`), and `check_mapping`, what a mapping names against the stored scan and the settings list | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
 | `appdata/controller.py` | the models' controller facts, `data/models/`: their closed schema (`Controller`, `Probed`, `Switch`, `Arrangement`, `Pad`, `Signal`; `controller_from`), a profile's `controller` block (`controller_json`), writing them deterministically (`dump_controller`, `save_controller`), and reading them back, refusing a file edited by hand (`load_controller`) | [scanning.md](topics/scanning.md#the-facts) |
 | `appdata/folders.py` | the folder table, `data/folders.json` (`Folders`; `dump_folders`, `save_folders`, and `load_folders`, refusing a file edited by hand) | [scanning.md](topics/scanning.md#the-folder-table) |
 | `appdata/cores.py` | the cores' facts, `data/cores/` (`StoredCore`, `CoreSource`; `dump_core`, `save_core`, and `load_core`, refusing a file edited by hand) | [scanning.md](topics/scanning.md#cores) |
@@ -107,12 +107,13 @@ pack release ──────fetch──────────────
 | `obtainium/step.py` | `ObtainiumImportStep` | [Steps](#steps) |
 | `settings/formats.py` | the format handlers (`retroarch_cfg`, `ini`, `es_settings_xml`, `es_gamelist_xml`): `parse` a file's bytes into a `Document` that reads, changes and adds keys and renders every other line, ending and byte as it was; `FormatError` | [writing.md](topics/writing.md#encoders-and-formats) |
 | `settings/encoders.py` | the encoders, one handler per `ENCODERS` name in `HANDLERS` (`text`, `keycode`, `device_name`, `ppsspp_binding`, `dolphin_expression`): `encode` a value or a slot from the route's `values`, the mapping's `unbound` and the arrangement's slots and pad; `_axis_first`, a slot that sends a key and an axis as its axis, for the encoders that write it so; `Unencodable`, whose message is the plan's note | [writing.md](topics/writing.md#encoders-and-formats), [scanning.md](topics/scanning.md#appyaml-the-mapping) |
-| `settings/wanted.py` | each app's wanted values: `app_wanted` puts the values in effect through the mapping's routes, the hotkey shape (modifier, chords or neither), the device key and the bind slots, swapped by `SWAP` for `controls.layout: nintendo`, giving `KeyChange`s, `Instruction`s and `Note`s; a `by_hand` block's one instruction per setting, its ROM folder its systems' own; `join_and`, a list in words; `arrangement_for`, the arrangement the binds use; `absolute`, a `folders.*` value on the device; `Scoped`, which file of a scoped place a change is for (the values that fill its path's placeholders), carried by a `KeyChange` with `below`, what a key the file doesn't hold compares as; `rescope`, an app's changes moved to a core's or a content folder's file; `frontend_changes`, a frontend's emulator label for each enabled system | [writing.md](topics/writing.md#routes), [writing.md](topics/writing.md#hotkeys), [writing.md](topics/writing.md#controller-binds), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
+| `settings/wanted.py` | each app's wanted values: `app_wanted` puts the values in effect through the mapping's routes, the hotkey shape (modifier, chords or neither), the device key and the bind slots, swapped by `SWAP` for `controls.layout: nintendo`, giving `KeyChange`s, `Instruction`s and `Note`s; a `by_hand` block's one instruction per setting, its ROM and system-files folders its systems' own; `join_and` and `join_or`, a list in words; `arrangement_for`, the arrangement the binds use; `absolute`, a `folders.*` value on the device; `Scoped`, which file of a scoped place a change is for (the values that fill its path's placeholders), carried by a `KeyChange` with `below`, what a key the file doesn't hold compares as; `rescope`, an app's changes moved to a core's or a content folder's file; `frontend_changes`, a frontend's emulator label for each enabled system | [writing.md](topics/writing.md#routes), [writing.md](topics/writing.md#hotkeys), [writing.md](topics/writing.md#controller-binds), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
 | `settings/places.py` | each place of an app: `locate` says where it is now (`Located`: a key reap reads, your folder among the picks in a list key, the grant table, its `at` here, or its marker in the folders reap knows about), a scoped place's one file at a time, from an `AppContext` (the app's facts, its access, the keys read, its grants, the device's paths, where reap last found it); `switched_off`, the key that keeps a place out of use here, with its value; `move` gives the first mover that works here as a `KeyChange`, an `Instruction` or a `Note`; `FolderMove`, the items a key or a pick leaves in the old folder; `within`, whether one place is inside another by its facts; `system_files`, the one note for an app's system-files places; `volume_of`, `is_volume_root` | [writing.md](topics/writing.md#where-a-place-is-now), [writing.md](topics/writing.md#moving-a-place-to-your-folder), [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
 | `settings/controller.py` | the controller mode: `plan_mode` reads the model's switch into a `ModePlan` (its change and plan line, or the note for no switch), `apply_mode` puts it and reads it back | [writing.md](topics/writing.md#the-controller-mode) |
 | `settings/files.py` | an app's files on the device, a scoped place's by each of its files: `Reads`, each file read and parsed once, with where each place is (and `found`, those it has placed) and whether a path is there; `same`, whether a key holds its wanted value (an absent key as the value below it, its default or the unbound word); `rewrite`, one file with only its managed keys changed, its original kept, pushed beside the old one and copied into it (keeping the app's owner), or a scoped file created, then read back and compared with the bytes pushed; `FileWork`, one file's work, `AppWork`, one app's, which the step, `scoped` and `moving` pass between them, and `shown_name`, a file as `plan` names it | [writing.md](topics/writing.md#the-file-route) |
 | `settings/moving.py` | moving an app's files when a folder changes: `_moves`, each place your folders move, with the key or the instruction that moves it and what it leaves behind, a picked ROM folder once for each system the app runs (`_asked`); `_refusals`, the folders never moved from, since another place of any app uses them, one of your folders (`_yours`) is in them, or they are in or around a ROM folder (`_rom_roots`, `_roms_in`); `_key_folders` and `_keeping`, the keys held back until a folder's items have all moved; `_move_folders`, `--move-files`' moves, never over a file already there | [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
-| `settings/scoped.py` | the files with one per core, content folder or system (`_scoped`, once the app's own files are there): a frontend's emulator for each enabled system (`_frontend`), and the cores' and systems' files of a layered place (`_layered`, `_core_files`, with `_listed` and `_layers` reading the rest of each core's folder); the helpers that work out which files, folders and values from the config and the facts alone, with no device call: `_written`, `_stacked`, `_enabled`, `_runs`, `_system_folders` (the systems an app runs, each with its folder under a given root), `_rom_folders` (the ROM folders an app is asked for), `_cores`, `_below`, `_sets`, `_no_folder_notes`, which a `by_hand` app gets too, `_no_folder_known`, `_with_settings`, `_level_notes` | [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
+| `settings/scoped.py` | the files with one per core, content folder or system (`_scoped`, once the app's own files are there): a frontend's emulator for each enabled system (`_frontend`), and the cores' and systems' files of a layered place (`_layered`, `_core_files`, with `_listed` and `_layers` reading the rest of each core's folder); the helpers that work out which files, folders and values from the config and the facts alone, with no device call: `_written`, `_stacked`, `_enabled`, `_runs`, `_system_folders` (the systems an app runs, each with its folder under a given root), `_rom_folders` (the ROM folders an app is asked for), `_system_file_folders` (the folders your system files for them are in), `_cores`, `_below`, `_sets`, `_no_folder_notes`, which a `by_hand` app gets too, `_no_folder_known`, `_with_settings`, `_level_notes` | [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
+| `settings/system_files.py` | your system files and the app that needs them: `_system_files`, for each place the mapping's `system_files` covers, the instruction for one only the app can fill (`_asked`) and the warning for a system that needs a file and has none (`_unmet`, `_lacks`); `_tree`, the files in a folder with their sizes | [writing.md](topics/writing.md#system-files) |
 | `settings/step.py` | `SettingsStep`: the controller mode, then each wanted app with a mapping (`AppWork`): its build, its access (predicted in `plan`, read in `apply`), its places, its files, its changes by file; `apply` works each app out again, kept to the files, instructions and moves the plan listed, closes the app (or launches it once for a first run, and waits for the files it makes: `_wait_for`), with `--move-files` moves a key's folder before the file and a pick's after it, holding back a key or a pick whose folder didn't all move, writes each file, and lists and records the instructions | [writing.md](topics/writing.md#the-settings-step), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
 | `pipeline.py` | `default_steps` (the only place the step order lives), `plan_device`, `apply_device`, printing | [Steps](#steps) |
 | `commands/` | `common` (loading config, choosing devices), `devices`, `config_show`, `doctor`, `plan_apply`, `pack` | [cli.md](topics/cli.md) |
diff --git a/docs/spec.md b/docs/spec.md
index fdbb981..8fe8448 100644
--- a/docs/spec.md
+++ b/docs/spec.md
@@ -212,9 +212,10 @@ checked, and on which device.
     `device.controller_mode` picks the handheld's controller arrangement, `xbox` unless you say
     otherwise.
   - Folders are relative to `device.storage`, which is `/storage/emulated/0` unless you say otherwise.
-    reap points each app at your folders where the app allows it. BIOS and other system files are
-    placed by a later revision; until then `plan` says where each app expects them. Saves and states an
-    app fixes stay where it keeps them, and `plan` says where.
+    reap points each app at your folders where the app allows it. Saves and states an app fixes stay where it
+    keeps them, and `plan` says where.
+  - BIOS and other system files are yours to supply, in a folder for each system. `plan` warns when a system
+    can't work without one and none is there, and says where in an app to bring them in.
   - An app that lets you move its own data folder takes `data_folder`, for example `Emulators/PPSSPP`.
   - When a folder changes, `plan` warns about files left in the old folder, and
     `reap apply --move-files` moves them, but nothing out of a ROM folder it knows.
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index 8f84fbe..0188a82 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -142,8 +142,8 @@ name, such as `retroarch.cfg`, and other places get a name where a rule needs on
 RetroArch's `core_options` ([Cores](#cores)). A folder that reap's rules use also has a `purpose`, and
 more than one place can share one, so melonDS has a `bios` place for DS and another for DSi:
 - `data`: the app's data folder;
-- `bios`, `saves`, `states` and `roms`: the purpose folders behind `settings.folders`
-  ([settings.md](settings.md#folders));
+- `saves`, `states` and `roms`: the purpose folders behind `settings.folders` ([settings.md](settings.md#folders));
+- `bios`: where the app looks for system files, which come from yours ([writing.md](writing.md#system-files));
 - `firmware`: firmware the app installs itself, which placing system files, a later revision, can't copy
   in.
 
@@ -343,11 +343,31 @@ settings:
 | `chords` | `takes`: whether the app binds two buttons to one action; `checked_on`. Absent: the app takes no chords | true or false; text |
 | `unbound` | what the app writes for a button bound to nothing, such as RetroArch's `nul`: a file route writes it for a button setting's `none` ([writing.md](writing.md#hotkeys)). The app's word, so it's in its mapping, not in an encoder | text; present exactly when a file route serves a button setting, and no such route's `values` names `none` |
 | `binds` | where reap writes the app's controller binds ([writing.md](writing.md#controller-binds)): `file`, `encoder`, `slots` (each slot's key path, or a list of key paths, each written as a list, that all take its input, such as a GameCube trigger's two; written for `controls.layout: xbox`; `nintendo` swaps the four face slots), and `device` (`key`, `encoder`, and optionally `written_as`) for an app that ties its binds to the pad's name, such as Dolphin. `written_as` is the app's own form around the name, a template over `{name}`: Dolphin's is `Android/1/{name}`. Absent: the app gets no binds | `file` is a file place with its own keys and no `scope`; every slot is in the list below, there is at least one, and none names a key twice; every key path, the device key's too, is one of that file's keys; `encoder` is in the list below, and `device`'s is `device_name`; `written_as` holds `{name}` once and no other placeholder |
-| `by_hand` | `where`: every setting of the app is set by hand in the app, there; `checked_on`, where a version was checked. An app with no public source says this instead of routes ([Apps with no public source](#apps-with-no-public-source)); `plan` lists each setting's value once, with where ([writing.md](writing.md#routes)) | text; the mapping then takes no `settings`, `binds`, `unbound` or `emulator`; the one block a mapping with no stored scan may hold |
+| `by_hand` | `where`: every setting of the app is set by hand in the app, there; `checked_on`, where a version was checked. An app with no public source says this instead of routes ([Apps with no public source](#apps-with-no-public-source)); `plan` lists each setting's value once, with where ([writing.md](writing.md#routes)) | text; the mapping then takes no `settings`, `binds`, `unbound` or `emulator`; with `system_files`, all a mapping with no stored scan may hold |
 | `data_folder.refuse` | a list of `{named, why}`: a last path segment the app treats specially, so a `data_folder` ending in it is refused with `why` ([settings.md](settings.md#an-apps-data-folder)) | the app's data place can move by something other than a launcher |
 | `emulator` | for a frontend, where it keeps each system's emulator ([writing.md](writing.md#a-frontends-emulator-for-each-system)): `file`, `key`, and `prefer`, a map from an app to the label to write where more than one of a system's commands launches that app (aPS3e's three for `ps3`). ES-DE's is `emulator: {file: gamelist.xml, key: [alternativeEmulator, label]}`. Absent: reap writes no emulator | the stored scan lists `systems`; `file` is a file place with its own keys and `scope: system`; `key` is one of its keys, with `values_from: systems`; each `prefer` label is a command of some system in the stored scan (whether that command launches the app is the settings step's to check, and a `prefer` naming none of the commands that do is passed over) |
+| `system_files.<place>` | whose system files a `bios` place takes ([writing.md](writing.md#system-files)): `systems`, a map from each system to its entry, or `cores`, a map from each core to its systems' entries, for an app whose cores all look in one folder; `ask`, where in the app you bring them in, when only the app can; `also`, text added to a pick. Absent: `plan` notes where the app expects them | `<place>` is a `bios` place of the stored scan; `systems` or `cores`, one of the two; `ask` goes without `also`, `cores` and `into`. In a `by_hand` mapping the place's name is free, and it takes only `systems`, each with `needs` or `from` |
 | `settings.<name>` | one route per setting the app can express (below) | `<name>` is in `settings.json`, and isn't a `device.*` setting |
 
+A system's entry in `system_files`, all of it optional; `{}` is a system that starts without any:
+
+| field | holds |
+|---|---|
+| `needs` | groups of files; the system's games don't start unless one of each group is there. A file has a `name`, which may be a pattern (absent: any name; a name with no `/` is at the folder's top; case doesn't matter), and `sizes`, the byte counts the emulator takes, or `range`, the smallest and the largest (absent: any size) |
+| `source` | where `needs` was read, a file and line at a commit; required with it. No machine-readable source says what a system needs: libretro's core info files mark a file optional for the whole core, and its docs have been wrong. So a person reads it, and nothing notices when a release changes it |
+| `hint` | where else to get what's needed, added to the warning |
+| `from`, `into` | the subfolder of your folder for the system the files are in; the subfolder of the place they go in |
+| `beside_rom` | `true` where the file also works in the system's ROM folder; then every file in `needs` has a plain name |
+
+DuckStation's, which has no public Android source to read:
+
+```yaml
+system_files:
+  bios:
+    systems:
+      sony_playstation: {needs: [[{sizes: [524288]}]], source: "not read: …"}
+```
+
 Each route:
 
 | route | holds | checked |
@@ -484,7 +504,7 @@ reaches their data folders.
 
   Its `source` is the device instead of a commit: the model, its Android version, the app's version name
   and code, and the date. A new version of the app is what makes it due again.
-- **Until the probe exists,** each has a mapping of one block, `by_hand: {where: …}`, and no stored scan: `plan`
+- **Until the probe exists,** each has a mapping of `by_hand: {where: …}`, DuckStation's with what PS1 needs in `system_files`, and no stored scan: `plan`
   lists every setting's value for the app once, with where to set it, and `apps.<app>.raw` is refused, since
   there are no keys to check it against. The probe is Task 5 of `plans/2026-10-19-impl-06-model-probe.md`, not run.
 
diff --git a/docs/topics/settings.md b/docs/topics/settings.md
index 7deab1b..f24a2ab 100644
--- a/docs/topics/settings.md
+++ b/docs/topics/settings.md
@@ -135,10 +135,9 @@ every app keeps saves and save states. For each app and each purpose:
   - Saves and states stay where the app keeps them, and `plan` says where that is.
   - Moving the app's data folder, where it allows that, moves them too
     ([An app's data folder](#an-apps-data-folder)).
-- **System files** (BIOS, firmware and disk images) are placed by a later revision
-  ([spec.md](../spec.md#planned-later-revisions)). Until then reap writes no such folder, even where the
-  app would let reap move it (RetroArch's `system_directory`), and `plan` notes, once for each app, where it
-  expects them. An app whose settings are all by hand is told where yours are.
+- **System files** (BIOS, firmware and disk images) are yours to supply. `plan` warns when a system can't work without one
+  and none is there, and says where an app expects them, or where in the app to pick your folder
+  ([writing.md](writing.md#system-files)). An app whose settings are all by hand is told where yours are.
 
 What each app allows is in its stored scan and mapping ([scanning.md](scanning.md#the-two-files-for-each-app)).
 
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
index 15c5062..0a0731e 100644
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -63,6 +63,7 @@ What `plan` prints for the step, in the column style of every step (an action, t
   set              esde           psx/gamelist.xml         alternativeEmulator/label      (absent) -> 'DuckStation (Standalone)'
   warning          retroarch      2 items in /storage/emulated/0/RetroArch/saves won't be seen after the change; `reap apply --move-files` moves them
   pick             ppsspp         pick /storage/emulated/0/Emulators/PPSSPP as ppsspp's data folder
+  warning          duckstation    sony_playstation may not work without a file of 512 KiB: none in /storage/emulated/0/BIOS/sony_playstation
   by hand          melonds        controls.layout: Settings > Input > Key mapping: A, B, X, Y = A on the south button, B east, X west, Y north
   warning          writing settings closes retroarch and esde: save any game in progress first
   note             esde: no hotkey keys
@@ -78,8 +79,8 @@ What `plan` prints for the step, in the column style of every step (an action, t
   warning.
 - **`pick`:** an instruction to pick a folder in the app's picker; reap creates the folder first.
 - **`by hand`:** any other instruction.
-- **`warning`:** for an app, the items left in a folder a place leaves; for the step, once, the apps
-  `apply` closes.
+- **`warning`:** for an app, the items left in a folder a place leaves, and a system that needs a system file and has none
+  ([System files](#system-files)); for the step, once, the apps `apply` closes.
 - **`note`** and **`problem`:** as for every step. A problem stops only what it names: a file, or an app.
 
 ## The controller mode
@@ -338,10 +339,8 @@ A place already in your folder needs nothing:
 
 A place that nothing can move on this device stays put:
 - **inside the data folder:** moving the data folder, where the app allows it, moves it too;
-- **system files** (a `bios` or `firmware` place): never moved or written, even where a key could
-  (RetroArch's `system_directory`). Placing them is a later revision
-  ([spec.md](../spec.md#planned-later-revisions)). Until then `plan` notes, once for each app, where it
-  expects them: `<app> expects its system files in <folder>`, or `in a folder you pick in the app`;
+- **system files** (a `bios` or `firmware` place): never moved, even where a key could (RetroArch's `system_directory`):
+  see [System files](#system-files);
 - **otherwise:** `plan` notes where the app keeps it: `<app> keeps its <purpose> in <folder>`.
 
 A ROM folder that moves by the picker is asked for system by system ([The ROM folder an app is asked
@@ -618,6 +617,30 @@ same with `--move-files` or without:
   place's files, since the app still looks in the old folder, and `plan` notes `<app>: <place>'s files are in
   <new>; pick it in the app before its settings can be written`.
 
+## System files
+
+System files are the BIOS, firmware and disk images an emulator needs. You supply them, in `folders.system_files`: a
+folder for each system, named by its id ([settings.md](settings.md#folders)). For each enabled system, reap lists what you
+put there, and an app's mapping says whose files each of its system-files places takes, and what a system can't do
+without ([scanning.md](scanning.md#appyaml-the-mapping)). Hidden files are passed over.
+
+- **A system that needs a file and has none** gets a warning, `<system> may not work without <file>: none in <folders>`,
+  naming the files that would do, with their size where the emulator takes only that. It's not a change or a failure: reap
+  has nothing to do until you supply the file. "May", because some sets of games carry the file themselves.
+- **An app that only takes them from inside the app** (`ask` in its mapping) gets an instruction, `pick <your folder>
+  <where>`, once your folder holds what the system needs at its top. reap sees the app's own folder, so the instruction is
+  listed on every run until a file that meets the need is in there, and not at all when one is there already.
+- **An app set by hand** is told where your files are by its `folders.system_files` line ([Routes](#routes)). reap can't see
+  its folder, so its warnings go by yours alone.
+- **A place its mapping says nothing about** gets one note for the app: `<app> expects its system files in <folder>`, or `in
+  a folder you pick in the app`.
+- **A file is judged by its name and size,** never by a hash: an emulator takes more revisions of a BIOS than any list has,
+  so a hash that isn't known says nothing. A file with the right name and size and the wrong contents isn't noticed.
+- **A folder the device won't list** is a note, and what depends on it is left alone.
+- **`--move-files` leaves them alone:** a folder that holds one of an app's system-files places is never moved from ([Moving
+  files when a folder changes](#moving-files-when-a-folder-changes)). The one it can't know is a DS set you picked outside
+  `folders.system_files`: nothing in Android's grant table says what a picked folder is for.
+
 ## When the app is newer than its mapping
 
 When the installed version name doesn't start with the mapping's reviewed version (RetroArch 1.22.2
@@ -673,7 +696,8 @@ isn't a failure, so the run's exit code doesn't change.
   back to the first way lists its pick again.
 
   The text is what's compared: an instruction is listed again when its text differs from the one recorded,
-  so a new value, a new modifier for a chord, or a new `where` in the mapping lists it once more. An app
+  so a new value, a new modifier for a chord, or a new `where` in the mapping lists it once more. One that reap can see
+  isn't done, a system-files folder still empty ([System files](#system-files)), is listed on every run. An app
   reinstalled since (another `firstInstallTime`) lost its settings, so its records are dropped and
   everything is listed again. An instruction that failed, because its folder couldn't be made or the
   device was lost, isn't recorded, so it's listed again.
`````

- [ ] **Step 2: The tests**

<!-- diff 2-tests -->
`````diff
diff --git a/tests/fakes.py b/tests/fakes.py
index 8ac7057..0f164fc 100644
--- a/tests/fakes.py
+++ b/tests/fakes.py
@@ -29,7 +29,8 @@ def device_props(**overrides: str) -> dict[str, str]:
 class FakeDevice:
     """A scripted device. A shell command with no handler fails the test, so nothing goes unnoticed, except
     `mkdir -p`, `cp` (no flags: it writes into the file that is there), an `rm -f` of a `.reap-tmp` copy, `ls -A1`
-    (each file and folder in the folder, by name) and a `mv` of a file or folder onto a path that isn't there, which
+    (each file and folder in the folder, by name), the `find … stat` that lists each file under a folder with its size,
+    and a `mv` of a file or folder onto a path that isn't there, which
     act on `remote_dirs` and `remote_files` as the device would, and `true`, which answers: the probe a step sends
     after a failed command, to tell a refused command from a lost device (a test that loses the device gives `true` a
     handler that raises). So a step that removes or replaces any other file, or moves one over another, fails every
@@ -102,6 +103,10 @@ class FakeDevice:
                     self.remote_dirs.discard(path)
                     self.remote_dirs.add(target + path[len(source) :])
                 return ""
+        if command.startswith("find "):
+            words = shlex.split(command)
+            if words[2:] == ["-type", "f", "-exec", "stat", "-c", "%s %n", "{}", "+"]:
+                return "".join(f"{len(data)} {path}\n" for path, data in self.remote_files.items() if path.startswith(f"{words[1]}/"))
         raise AssertionError(f"FakeDevice: unexpected shell command {command!r}")
 
     def stream(self, command: str, seconds: int):
diff --git a/tests/test_appdata.py b/tests/test_appdata.py
index 71b27db..358ccd7 100644
--- a/tests/test_appdata.py
+++ b/tests/test_appdata.py
@@ -27,6 +27,7 @@ from reap.appdata import (
     Facts,
     ListRule,
     Mapping,
+    NeededFile,
     Place,
     Refusal,
     Reviewed,
@@ -38,6 +39,8 @@ from reap.appdata import (
     StoredCore,
     StoredScan,
     System,
+    SystemFeed,
+    SystemFiles,
     check_mapping,
     check_raw_value,
     controller_from,
@@ -64,6 +67,7 @@ from reap.appdata import (
     system_item,
     text,
 )
+from reap.config.builtin import load_builtin
 from reap.errors import ConfigError
 
 CFG = "retroarch.cfg"
@@ -830,6 +834,20 @@ def test_a_mapping_carries_first_run_chords_binds_and_refusals(tmp_path):
     ("binds: {file: retroarch.cfg, encoder: keycode, slots: {l2: [a]}, device: {key: [d], encoder: device_name, written_as: 'Android/{n}/{name}'}}\n",
      "binds: device: written_as is text holding {name} once and no other placeholder, not 'Android/{n}/{name}'"),
     ("data_folder: {refuse: [{named: PSP}]}\n", "data_folder: each refusal has named and why"),
+    ("system_files: {bios: {ask: in setup}}\n", "system_files: bios: takes systems or cores, and one of them"),
+    ("system_files: {bios: {systems: {s: {needs: [[{name: a}]]}}}}\n", "system_files: bios.systems.s: needs and source go together"),
+    ("system_files: {bios: {systems: {s: {source: x}}}}\n", "system_files: bios.systems.s: needs and source go together"),
+    ("system_files: {bios: {systems: {s: {needs: [{name: a}], source: x}}}}\n", "system_files: bios.systems.s: needs is a list of groups, each a list of files"),
+    ("system_files: {bios: {systems: {s: {needs: [[]], source: x}}}}\n", "system_files: bios.systems.s: needs: each group lists at least one file"),
+    ("system_files: {bios: {systems: {s: {needs: [[{sizes: [1], range: [1, 2]}]], source: x}}}}\n", "system_files: bios.systems.s: a file has sizes or a range, not both"),
+    ("system_files: {bios: {systems: {s: {needs: [[{range: [2, 1]}]], source: x}}}}\n", "system_files: bios.systems.s: range is the smallest size and the largest, not [2, 1]"),
+    ("system_files: {bios: {systems: {s: {needs: [[{sizes: 1}]], source: x}}}}\n", "system_files: bios.systems.s: sizes is a list of byte counts, not 1"),
+    ("system_files: {bios: {systems: {s: {needs: [[{range: [1, 2]}]], source: x, beside_rom: true}}}}\n", "system_files: bios.systems.s: beside_rom goes with needs that name their files"),
+    ("system_files: {bios: {systems: {s: {from: ../x}}}}\n", "system_files: bios.systems.s: from is a folder's path under another, not '../x'"),
+    ("system_files: {bios: {systems: {s: {into: /x}}}}\n", "system_files: bios.systems.s: into is a folder's path under another, not '/x'"),
+    ("system_files: {bios: {systems: {s: {hint: x}}}}\n", "system_files: bios.systems.s: hint says where to get what a system needs, so it goes with needs"),
+    ("system_files: {bios: {systems: {s: {}}, ask: x, also: y}}\n", "system_files: bios: ask leaves the copying to the app"),
+    ("system_files: {bios: {cores: {c: {s: {from: 1}}}}}\n", "system_files: bios.cores.c.s: from is a folder's path under another, not 1"),
     ("emulator: {file: gamelist.xml}\n", "emulator: Emulator.__init__() missing 1 required positional argument: 'key'"),
     ("emulator: {file: gamelist.xml, key: [a], prefer: {aps3e: [x]}}\n", "emulator: prefer maps an app to a command's label, as text"),
 ])
@@ -853,6 +871,52 @@ def test_a_bind_slot_takes_one_key_path_or_a_list_of_them(tmp_path):
     assert str(info.value) == "retroarch.yaml:\n  binds.l2: retroarch.cfg has no key input_save_state_bt (did you mean `input_save_state_btn`?)"
 
 
+def test_a_mapping_says_whose_system_files_each_place_takes(tmp_path):
+    mapping = write(tmp_path,
+        "system_files:\n  bios:\n    cores:\n"
+        "      mesen: {fds: {needs: [[{name: disksys.rom, sizes: [8192]}, {name: FdsBios.bin}]], source: here, hint: there}}\n"
+        "      neocd: {ngcd: {from: cd, into: neocd}}\n")
+    files = mapping.system_files["bios"]
+    fds = SystemFeed(needs=((NeededFile("disksys.rom", (8192,)), NeededFile("FdsBios.bin")),), source="here", hint="there")
+    assert files.cores == {"mesen": {"fds": fds}, "neocd": {"ngcd": SystemFeed(from_="cd", into="neocd")}} and files.systems == {}
+    systems = [("fds", {"core": "mesen"}), ("nes", {"core": "mesen"}), ("ngcd", {"core": "neocd"}), ("snes", {"core": "snes9x"})]
+    assert files.feeds(systems) == [("fds", fds), ("nes", SystemFeed()), ("ngcd", SystemFeed(from_="cd", into="neocd")), ("snes", SystemFeed())]
+    one = SystemFiles(systems={"ps2": SystemFeed()})  # an app that loads no cores takes only the systems it names
+    assert one.feeds([("ps2", {}), ("ps1", {})]) == [("ps2", SystemFeed())]
+
+
+def test_a_needed_file_is_found_by_its_name_and_its_size():
+    assert NeededFile("a.bin").named("a.bin") and not NeededFile("a.bin").named("sub/a.bin")
+    assert NeededFile("bios_CD_U.bin").named("BIOS_CD_U.BIN")  # as Android's shared storage finds it
+    assert NeededFile().named("anything") and not NeededFile().named("sub/anything")  # the top of the folder
+    assert NeededFile("COL/coleco.rom").named("COL/coleco.rom")
+    assert [NeededFile(range=(4, 8)).fits(size) for size in (3, 4, 8, 9)] == [False, True, True, False]
+    assert [NeededFile(sizes=(4, 8)).fits(size) for size in (4, 5, 8)] == [True, False, True] and NeededFile().fits(1)
+
+
+def test_check_mapping_wants_a_bios_place_for_each_system_files_block(tmp_path):
+    stored = StoredScan("retroarch", Source("r", "v1", "abc"), FACTS)
+    check_mapping(write(tmp_path, "system_files: {bios_dsi: {systems: {s: {}}}}\n"), stored, SETTINGS)
+    with pytest.raises(ConfigError) as info:
+        check_mapping(write(tmp_path, "system_files: {bios_ds: {systems: {s: {}}}, data: {systems: {s: {}}}}\n"), stored, SETTINGS)
+    assert str(info.value) == ("retroarch.yaml:\n  system_files.bios_ds: not a bios place (did you mean `bios_dsi`?)\n"
+                               "  system_files.data: not a bios place")
+    by_hand = "by_hand: {where: in its settings}\nsystem_files: {bios: {%s}}\n"
+    check_mapping(write(tmp_path, by_hand % "systems: {s: {from: x}}"), None, SETTINGS)
+    for body in ("cores: {c: {s: {}}}", "systems: {s: {}}, ask: x", "systems: {s: {}}, also: x", "systems: {s: {into: x}}"):
+        with pytest.raises(ConfigError, match="system_files.bios: by_hand says where, so it takes systems, each with needs or from"):
+            check_mapping(write(tmp_path, by_hand % body), None, SETTINGS)
+
+
+def test_every_shipped_system_files_block_names_systems_and_cores_reap_has():
+    defaults = load_builtin().defaults
+    for path in sorted((data_dir() / "apps").glob("*.yaml")):
+        for files in load_mapping(data_dir() / "apps", path.stem).system_files.values():
+            assert set(files.cores) <= set(defaults["cores"]), path.stem
+            for systems in (files.systems, *files.cores.values()):
+                assert set(systems) <= set(defaults["systems"]), path.stem
+
+
 def test_a_mapping_holds_only_its_blocks(tmp_path):
     # a misspelt block would otherwise read as absent: here, as an app that takes no chords
     with pytest.raises(ConfigError, match=re.escape("retroarch.yaml: unknown key `chord` (did you mean `chords`?)")):
diff --git a/tests/test_settings_system_files.py b/tests/test_settings_system_files.py
index c103343..d3ead10 100644
--- a/tests/test_settings_system_files.py
+++ b/tests/test_settings_system_files.py
@@ -1,9 +1,17 @@
 """System files (docs/topics/writing.md#system-files) in the settings step: what each app is asked for, given or warned
 about, on a made-up Retroid Pocket Nova whose files live in `remote_files`."""
 
+import shutil
+
 import pytest
 
-from tests.test_settings_step import STORAGE, by_hand_line, enabled, rom_bench
+from reap.appdata import Alternative, Apps, Build, Facts, Place, Source, StoredScan, data_dir, save_stored
+from reap.errors import DeviceError
+from reap.run import Outcome
+from reap.settings.step import SettingsStep
+from tests.test_settings_step import (
+    STORAGE, bench, by_hand_line, enabled, install, nova_device, planned, rom_bench,
+)
 
 BIOS = f"{STORAGE}/BIOS"
 
@@ -17,8 +25,136 @@ def bios_line(app, folder, where):
     ("nethersx2", enabled(sony_playstation_2="nethersx2"), f"{BIOS}/sony_playstation_2", "NetherSX2"),
     ("duckstation", enabled("sony_playstation") + "settings: {folders: {system_files: /storage/1234-ABCD/BIOS}}\n",
      "/storage/1234-ABCD/BIOS/sony_playstation", "DuckStation"),  # a card, with saves left on internal storage
+    ("duckstation", enabled("sony_playstation") + "apps: {duckstation: {settings: {folders: {system_files: Mine}}}}\n",
+     f"{STORAGE}/Mine/sony_playstation", "DuckStation"),  # set for one app, it still has a folder for each system
     ("duckstation", "apps: {duckstation: {install: true}}\n", BIOS, "DuckStation"),  # it runs no enabled system
 ])
 def test_an_app_set_by_hand_names_its_systems_own_folder(tmp_path, app, config, folder, where):
     b = rom_bench(tmp_path, app, config)
     assert bios_line(app, folder, where) in b.step.plan(b.run, b.earlier).lines
+
+
+# What a mapping says each place takes: here, a stand-in for ARMSX2, whose setup copies a BIOS out of the folder you pick.
+
+MIB = 1 << 20
+PS2 = enabled("sony_playstation_2")
+PS2_BIOS = f"{BIOS}/sony_playstation_2"
+OWN = f"{STORAGE}/Android/data/org.example.armsx2/files/bios"
+ASKED = f"  {'pick':<16} {'armsx2':<14} pick {PS2_BIOS} on the BIOS page of its setup"
+ASK = """system_files:
+  bios:
+    ask: on the BIOS page of its setup
+    systems: {sony_playstation_2: {needs: [[{range: [4194304, 8388608]}]], source: "BiosTools.cpp:18"}}
+"""
+
+
+def system_bench(tmp_path, app, places, block, config, files=(), first_run="nothing", outcome="unchanged"):
+    """`app` with `places` and a mapping holding `block`, on scoped storage with the controller mode set, and `files`,
+    each path with its size. `outcome="install"`: planned for install and not on the device yet."""
+    apps_dir = tmp_path / "data" / "apps"
+    apps_dir.mkdir(parents=True)
+    shutil.copy(data_dir() / "folders.json", apps_dir.parent / "folders.json")
+    package = f"org.example.{app}"
+    facts = Facts(Build(package, None, 34), "1.0", places, None, ())
+    save_stored(apps_dir, StoredScan(app, Source("r", "v1", "c"), facts))
+    (apps_dir / f"{app}.yaml").write_text(
+        "reviewed: {release: v1, commit: c, version: '1.0'}\n"
+        f"first_run: {{asks: {first_run}, checked_on: '1.0'}}\nsettings: {{}}\n{block}")
+    dev = nova_device()
+    dev.switch = "1"
+    if outcome == "unchanged":
+        install(dev, package, 34, "1.0", uid=10160)
+    dev.remote_files.update({path: bytes(size) for path, size in dict(files).items()})
+    step = SettingsStep(apps=Apps(apps_dir))
+    return bench(tmp_path, dev, [planned(tmp_path, app, package, outcome=outcome, target_sdk=34, permissions=())], config=config, step=step)
+
+
+def ps2_bench(tmp_path, files=(), config=PS2, **kwargs):
+    places = {"bios": Place("folder", purpose="bios", at=(Alternative("app_external", "bios"),))}
+    return system_bench(tmp_path, "armsx2", places, ASK, config, files, **kwargs)
+
+
+def of(plan, *actions):
+    """The plan's lines with one of `actions`, but for the one on closing apps."""
+    return [line for line in plan.lines if line.split()[0] in actions and "closes" not in line]
+
+
+def warned(app, text):
+    return f"  {'warning':<16} {app:<14} {text}"
+
+
+def test_a_place_only_the_app_fills_is_asked_for_on_every_run_until_a_file_is_there(tmp_path):
+    b = ps2_bench(tmp_path, {f"{PS2_BIOS}/SCPH-90001.BIN": 4 * MIB, f"{PS2_BIOS}/SCPH-90001.MEC": 4})
+    for _run in range(2):  # listed again though it's recorded: reap can see it isn't done
+        plan = b.step.plan(b.run, b.earlier)
+        assert of(plan, "pick", "warning") == [ASKED] and plan.changes
+        assert Outcome(True, f"armsx2: {ASKED.split('armsx2')[1].strip()}", pending=True) in b.step.apply(b.run, plan, b.earlier)
+    b.dev.remote_files[f"{OWN}/SCPH-90001.BIN"] = bytes(4 * MIB)  # you did it
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "pick", "warning") == [] and not plan.changes
+    assert not any("expects its system files" in note for note in plan.notes)
+
+
+@pytest.mark.parametrize("files", [
+    {},
+    {f"{PS2_BIOS}/SCPH-90001.MEC": 4, f"{PS2_BIOS}/scph5501.bin": 512 * 1024},  # no file of a PS2 BIOS's size
+    {f"{PS2_BIOS}/old/SCPH-90001.BIN": 4 * MIB},  # the app takes only what's at the top of the folder you pick
+    {f"{PS2_BIOS}/.trashed-SCPH-90001.BIN": 4 * MIB},
+])
+def test_a_system_with_nothing_that_meets_its_need_is_a_warning_and_no_change(tmp_path, files):
+    plan = (b := ps2_bench(tmp_path, files)).step.plan(b.run, b.earlier)
+    lacks = f"sony_playstation_2 may not work without a file of 4 MiB to 8 MiB: none in {PS2_BIOS} or {OWN}"
+    assert of(plan, "pick", "warning") == [warned("armsx2", lacks)]
+    assert not plan.changes and not plan.failed and b.step.apply(b.run, plan, b.earlier) == []
+
+
+def test_a_system_files_folder_on_a_card_is_read_there(tmp_path):
+    card = "/storage/1234-ABCD/BIOS"
+    b = ps2_bench(tmp_path, {f"{card}/sony_playstation_2/bios.bin": 4 * MIB}, PS2 + f"settings: {{folders: {{system_files: {card}}}}}\n")
+    assert of(b.step.plan(b.run, b.earlier), "pick", "warning") == [ASKED.replace(BIOS, card)]
+
+
+def test_a_system_that_is_not_enabled_is_not_mentioned(tmp_path):
+    b = ps2_bench(tmp_path, {f"{PS2_BIOS}/bios.bin": 4 * MIB}, "apps: {armsx2: {install: true}}\n")
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "pick", "warning") == [] and not any("system files" in note for note in plan.notes)
+
+
+def test_a_folder_the_device_will_not_list_is_a_note(tmp_path):
+    b = ps2_bench(tmp_path, {f"{PS2_BIOS}/bios.bin": 4 * MIB})
+
+    def refuse(command):
+        raise DeviceError("Permission denied")
+
+    b.dev.on(f"find {BIOS} ", refuse)
+    plan = b.step.plan(b.run, b.earlier)
+    assert f"armsx2: can't list {BIOS}, so reap can't see the system files in it: Permission denied" in plan.notes
+    assert of(plan, "pick", "warning") == [] and not plan.failed
+
+
+def test_a_device_lost_while_reap_lists_your_files_stops_the_plan_and_fails_the_app(tmp_path):
+    b = ps2_bench(tmp_path, {f"{PS2_BIOS}/bios.bin": 4 * MIB})
+    plan = b.step.plan(b.run, b.earlier)
+
+    def lost(command):
+        raise DeviceError("device offline")
+
+    b.dev.on("true", lost)
+    b.dev.on(f"find {BIOS} ", lost)
+    assert b.step.apply(b.run, plan, b.earlier) == [Outcome(False, "armsx2: device offline")]
+    with pytest.raises(DeviceError, match="device offline"):  # the pipeline then stops this device's plan
+        b.step.plan(b.run, b.earlier)
+
+
+def test_your_folder_for_a_system_is_found_in_any_case(tmp_path):
+    b = ps2_bench(tmp_path, {f"{BIOS}/Sony_PlayStation_2/bios.bin": 4 * MIB})
+    assert of(b.step.plan(b.run, b.earlier), "pick", "warning") == [ASKED]
+
+
+def test_an_app_set_by_hand_is_warned_about_by_your_folder_alone(tmp_path):
+    b = rom_bench(tmp_path, "duckstation", enabled("sony_playstation"))
+    folder = f"{BIOS}/sony_playstation"
+    lacks = f"sony_playstation may not work without a file of 512 KiB: none in {folder}"
+    assert warned("duckstation", lacks) in b.step.plan(b.run, b.earlier).lines
+    b.dev.remote_files[f"{folder}/SCPH1001.BIN"] = bytes(512 * 1024)
+    assert of(b.step.plan(b.run, b.earlier), "warning") == []
`````

- [ ] **Step 3: See them fail**

Run: `uv run --isolated --python 3.13 pytest -q`
Expected: 7 errors while collecting: `cannot import name 'NeededFile' from 'reap.appdata'`.

- [ ] **Step 4: The code**

<!-- diff 2-code -->
`````diff
diff --git a/src/reap/appdata/__init__.py b/src/reap/appdata/__init__.py
index 791f329..93c2a31 100644
--- a/src/reap/appdata/__init__.py
+++ b/src/reap/appdata/__init__.py
@@ -46,9 +46,12 @@ from reap.appdata.mapping import (
     Emulator,
     FirstRun,
     Mapping,
+    NeededFile,
     Refusal,
     Reviewed,
     Route,
+    SystemFeed,
+    SystemFiles,
     check_mapping,
     load_mapping,
     save_reviewed,
diff --git a/src/reap/appdata/mapping.py b/src/reap/appdata/mapping.py
index ed084fb..a21b133 100644
--- a/src/reap/appdata/mapping.py
+++ b/src/reap/appdata/mapping.py
@@ -6,6 +6,7 @@ check_mapping checks what it names against the stored scan and the settings list
 from __future__ import annotations
 
 import difflib
+import fnmatch
 import json
 import re
 from collections.abc import Callable, Iterable
@@ -238,13 +239,117 @@ class Emulator:
             raise ValueError(f"prefer maps an app to a command's label, as text, not {self.prefer!r}")
 
 
+def _byte_counts(name: str, value: Any) -> tuple[int, ...]:
+    if not isinstance(value, (list, tuple)) or not all(type(size) is int and size > 0 for size in value):
+        raise ValueError(f"{name} is a list of byte counts, not {value!r}")
+    return tuple(value)
+
+
+@dataclass(frozen=True)
+class NeededFile:
+    """A file that meets a system's need: its `name`, which may be a pattern (none: any name), and the `sizes` in bytes
+    the emulator takes, or the `range` of them (neither: any size). A name with no `/` is a file at the folder's top. Case
+    doesn't matter, as it doesn't in Android's shared storage."""
+
+    name: str = "*"
+    sizes: tuple[int, ...] = ()
+    range: tuple[int, ...] = ()
+
+    def __post_init__(self) -> None:
+        if not isinstance(self.name, str) or not self.name:
+            raise ValueError(f"name is non-empty text, not {self.name!r}")
+        object.__setattr__(self, "sizes", _byte_counts("sizes", self.sizes))
+        object.__setattr__(self, "range", _byte_counts("range", self.range))
+        if self.range and (len(self.range) != 2 or self.range[0] > self.range[1]):
+            raise ValueError(f"range is the smallest size and the largest, not {list(self.range)}")
+        if self.sizes and self.range:
+            raise ValueError("a file has sizes or a range, not both")
+
+    def named(self, path: str) -> bool:
+        return path.count("/") == self.name.count("/") and fnmatch.fnmatchcase(path.casefold(), self.name.casefold())
+
+    def fits(self, size: int) -> bool:
+        if self.range:
+            return self.range[0] <= size <= self.range[1]
+        return not self.sizes or size in self.sizes
+
+
+def _subfolder(name: str, value: Any) -> None:
+    if value is not None and (not isinstance(value, str) or not value or any(part in ("", ".", "..") for part in value.split("/"))):
+        raise ValueError(f"{name} is a folder's path under another, not {value!r}")
+
+
+@dataclass(frozen=True)
+class SystemFeed:
+    """What one system's files are to a place: `needs`, groups of files of which each must have one for the system's
+    games to start, read at `source`; `hint`, where else to get them; `from_`, the subfolder of your folder for the
+    system they are in; `into`, the subfolder of the place they go in; and whether a file also works in the system's ROM
+    folder (`beside_rom`)."""
+
+    needs: tuple[tuple[NeededFile, ...], ...] = ()
+    source: str | None = None
+    hint: str | None = None
+    from_: str | None = None
+    into: str | None = None
+    beside_rom: bool = False
+
+    def __post_init__(self) -> None:
+        needs = tuple(tuple(group) for group in self.needs)
+        if not all(needs):
+            raise ValueError("needs: each group lists at least one file")
+        object.__setattr__(self, "needs", needs)
+        for name in ("source", "hint"):
+            value = getattr(self, name)
+            if value is not None and (not isinstance(value, str) or not value):
+                raise ValueError(f"{name} is non-empty text, not {value!r}")
+        if bool(needs) != (self.source is not None):
+            raise ValueError("needs and source go together: source says where the need was read")
+        if self.hint is not None and not needs:
+            raise ValueError("hint says where to get what a system needs, so it goes with needs")
+        _subfolder("from", self.from_)
+        _subfolder("into", self.into)
+        if not isinstance(self.beside_rom, bool):
+            raise ValueError("beside_rom is true or false")
+        if self.beside_rom and (not needs or any("*" in item.name for group in needs for item in group)):
+            raise ValueError("beside_rom goes with needs that name their files")
+
+
+@dataclass(frozen=True)
+class SystemFiles:
+    """Whose files a system-files place takes (docs/topics/writing.md#system-files): the `systems`, or, for an app that
+    loads cores, each core's systems in `cores`. `ask` says where in the app you bring them in, when only the app can;
+    `also` is added to a pick."""
+
+    systems: dict[str, SystemFeed] = field(default_factory=dict)
+    cores: dict[str, dict[str, SystemFeed]] = field(default_factory=dict)
+    ask: str | None = None
+    also: str | None = None
+
+    def __post_init__(self) -> None:
+        if bool(self.systems) == bool(self.cores):
+            raise ValueError("takes systems or cores, and one of them")
+        for name in ("ask", "also"):
+            value = getattr(self, name)
+            if value is not None and (not isinstance(value, str) or not value):
+                raise ValueError(f"{name} is non-empty text, not {value!r}")
+        if self.ask is not None and (self.also is not None or self.cores or any(feed.into for feed in self.systems.values())):
+            raise ValueError("ask leaves the copying to the app, so it takes no also, cores or into")
+
+    def feeds(self, systems: list[tuple[str, dict]]) -> list[tuple[str, SystemFeed]]:
+        """Each of `systems` (an id and its config entry) whose files the place takes: every one, for an app that loads
+        cores, since its cores look in one folder."""
+        if self.cores:
+            return [(system, self.cores.get(spec.get("core"), {}).get(system, SystemFeed())) for system, spec in systems]
+        return [(system, self.systems[system]) for system, _spec in systems if system in self.systems]
+
+
 @dataclass(frozen=True)
 class Mapping:
     """An app's mapping: each setting's route, and what a maintainer decided about the app. No first_run means a
     first run that needs you; no chords, that the app takes none; no binds, that reap writes the app none. `unbound`
     is what the app writes for a button bound to nothing, which a file route writes for a button setting's `none`.
     `by_hand` says every setting is set in the app, in place of routes. `emulator`, for a frontend, is where it keeps
-    each system's emulator."""
+    each system's emulator. `system_files` says whose files each of its system-files places takes."""
 
     app: str
     reviewed: Reviewed | None
@@ -256,6 +361,7 @@ class Mapping:
     refusals: tuple[Refusal, ...] = ()
     by_hand: ByHand | None = None
     emulator: Emulator | None = None
+    system_files: dict[str, SystemFiles] = field(default_factory=dict)
 
     def uses(self) -> set[tuple[str, tuple[str, ...]]]:
         """(file, key) for every key the mapping writes: each file route's, each of a bind slot's, the device key, and
@@ -286,7 +392,7 @@ def _read_mapping(path: Path) -> tuple[str, dict[str, Any]]:
 
 
 _MAPPING_BLOCKS = (
-    "reviewed", "first_run", "chords", "unbound", "binds", "data_folder", "by_hand", "emulator", "settings",
+    "reviewed", "first_run", "chords", "unbound", "binds", "data_folder", "by_hand", "emulator", "system_files", "settings",
 )
 
 
@@ -325,6 +431,38 @@ def _refusals_from(data: Any) -> tuple[Refusal, ...]:
     return tuple(refusals)
 
 
+def _named(where: str, build: Callable[[], Any]) -> Any:
+    """`build()`, a shape error in it naming `where` in the block it is."""
+    try:
+        return build()
+    except (ValueError, TypeError) as exc:
+        raise ValueError(f"{where}: {exc}") from None
+
+
+def _feed_from(data: Any) -> SystemFeed:
+    data = dict(_map(data))
+    needs = data.pop("needs", [])
+    if not isinstance(needs, list) or not all(isinstance(group, list) for group in needs):
+        raise ValueError("needs is a list of groups, each a list of files")
+    groups = [[NeededFile(**_map(item)) for item in group] for group in needs]
+    if "from_" in data:
+        raise ValueError("unknown field from_")
+    return SystemFeed(needs=groups, from_=data.pop("from", None), **data)
+
+
+def _system_files_from(data: Any) -> dict[str, SystemFiles]:
+    def feeds(where: str, systems: Any) -> dict[str, SystemFeed]:
+        return {system: _named(f"{where}.{system}", lambda: _feed_from(feed)) for system, feed in _map(systems).items()}
+
+    def place(name: str, given: Any) -> SystemFiles:
+        given = dict(_map(given))
+        systems = feeds(f"{name}.systems", given.pop("systems", {}))
+        cores = {core: feeds(f"{name}.cores.{core}", each) for core, each in _map(given.pop("cores", {})).items()}
+        return _named(name, lambda: SystemFiles(systems, cores, **given))
+
+    return {name: place(name, given) for name, given in _map(data).items()}
+
+
 def _block(path: Path, block: str, build: Callable[[Any], Any], data: Any) -> Any:
     """One block of the mapping, built; a shape error is a ConfigError naming the file and the block."""
     try:
@@ -377,6 +515,7 @@ def load_mapping(apps_dir: Path, app: str) -> Mapping | None:
         refusals=block("data_folder", _refusals_from) or (),
         by_hand=block("by_hand", lambda d: ByHand(**_map(d))),
         emulator=block("emulator", lambda d: Emulator(**_map(d))),
+        system_files=block("system_files", _system_files_from) or {},
     )
 
 
@@ -437,6 +576,10 @@ def check_mapping(mapping: Mapping, stored: StoredScan | None, settings: dict[st
         problems.append("by_hand: every setting is set in the app, so the mapping takes no settings, binds or unbound")
     if mapping.by_hand is not None and mapping.emulator is not None:
         problems.append("emulator: a by_hand mapping takes no emulator block")
+    if mapping.by_hand is not None:
+        for name, files in mapping.system_files.items():
+            if files.cores or files.ask or files.also or any(f.into or f.beside_rom for f in files.systems.values()):
+                problems.append(f"system_files.{name}: by_hand says where, so it takes systems, each with needs or from")
     if stored is None:
         if mapping.by_hand is None or names_more or mapping.refusals:
             problems.append("no stored scan to check the mapping against; without one a mapping says by_hand and nothing that names a file or key")
@@ -471,6 +614,11 @@ def check_mapping(mapping: Mapping, stored: StoredScan | None, settings: dict[st
                 problems.extend(f"{here}: {problem}" for here, key in keys if (problem := key_problem(binds.file, key)))
         if mapping.refusals and not data_folder_moves(facts):
             problems.append("data_folder: this app's data folder can't move")
+        for name in mapping.system_files:
+            place = facts.places.get(name)
+            if place is None or place.purpose != "bios":
+                named = [other for other, each in facts.places.items() if each.purpose == "bios"]
+                problems.append(f"system_files.{name}: not a bios place{_hint(name, named)}")
         if mapping.emulator is not None:
             emulator = mapping.emulator
             named = "/".join(emulator.key)
diff --git a/src/reap/data/apps/duckstation.yaml b/src/reap/data/apps/duckstation.yaml
index fef7fd3..c942583 100644
--- a/src/reap/data/apps/duckstation.yaml
+++ b/src/reap/data/apps/duckstation.yaml
@@ -1,3 +1,9 @@
 # duckstation's mapping (docs/topics/scanning.md#apps-with-no-public-source).
 # No public Android source and no stored scan yet: every setting is set in the app.
 by_hand: {where: "in DuckStation's settings"}
+system_files:
+  bios:
+    systems:
+      sony_playstation:
+        needs: [[{sizes: [524288]}]]
+        source: "not read: no public Android source; the desktop version starts nothing without a BIOS, 512 KiB"
diff --git a/src/reap/settings/files.py b/src/reap/settings/files.py
index 4b3bca2..8efa012 100644
--- a/src/reap/settings/files.py
+++ b/src/reap/settings/files.py
@@ -54,7 +54,7 @@ class AppWork:
     the folders a place leaves that hold anything (writing.md#moving-files-when-a-folder-changes): `plan` warns about
     them, and `apply --move-files` moves them. `located` maps each place reap located to its folder or file, and
     `moving` each place a key or a pick moves to the folder it moves to: what tells a folder that holds only the
-    moving place from one another place shares."""
+    moving place from one another place shares. `warnings` are what `plan` warns about the app's system files."""
 
     key: str
     package: str
@@ -71,6 +71,7 @@ class AppWork:
     moves: list[FolderMove] = field(default_factory=list)
     located: dict[str, str] = field(default_factory=dict)
     moving: dict[str, str] = field(default_factory=dict)
+    warnings: list[str] = field(default_factory=list)
 
 
 def _lost(dev: DeviceLike) -> bool:
diff --git a/src/reap/settings/moving.py b/src/reap/settings/moving.py
index 39abefd..9838984 100644
--- a/src/reap/settings/moving.py
+++ b/src/reap/settings/moving.py
@@ -18,9 +18,7 @@ from reap.errors import DeviceError
 from reap.install.apply import NOT_ATTEMPTED
 from reap.run import DeviceRun, Outcome
 from reap.settings.files import AppWork, FileWork, Reads, _listing, _lost
-from reap.settings.places import (
-    AppContext, FolderMove, Located, is_volume_root, locate, move, within,
-)
+from reap.settings.places import AppContext, FolderMove, Located, is_volume_root, locate, move, within
 from reap.settings.wanted import Instruction, KeyChange, Note, absolute
 
 _FOUND = ("marker", "grant", "key")  # how a place was found that state.json records (writing.md#what-reap-records)
diff --git a/src/reap/settings/places.py b/src/reap/settings/places.py
index 96f7279..d6e08e9 100644
--- a/src/reap/settings/places.py
+++ b/src/reap/settings/places.py
@@ -79,7 +79,7 @@ class Located:
 
 @dataclass
 class AppContext:
-    """What `locate` and `move` read for one app on one device. `folders` maps a purpose to the folder you want it in,
+    """What `locate` and `move` read for one app on one device. `folders` maps each `folders.*` setting to your folder,
     absolute; `data_folder` is the app's, absolute, when you set one. `read_key(file, key)` is the key's value in the
     file as reap read it, None when the file can't be read or lacks the key. `grants` are the folders Android's grant
     table holds for the app's uid; `exists` asks the device whether a path is there; `last_found` maps a place to the
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index d07ad9c..46ebe58 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -149,6 +149,7 @@ def _lines(work: AppWork, moving: bool) -> list[str]:
             )
     for instruction in work.instructions:
         lines.append(f"  {'pick' if instruction.folder else 'by hand':<16} {work.key:<14} {instruction.text}")
+    lines += [f"  {'warning':<16} {work.key:<14} {warning}" for warning in work.warnings]
     return lines
 
 
@@ -244,7 +245,7 @@ class SettingsStep:
             reads = self._reads(run, app_plan, grants, info, predicted, stored.facts, effects, storage)
             pending: dict[str, str] = {}  # a place whose items moved to its new folder, before you pick it
             wanted += _moves(reads, work, recorded, held, pending, self._move_files, roms)
-            _system_files(reads, work)
+            wanted += _system_files(run, reads, work, yours)
             scoped = _scoped(self.apps, self.settings, run, reads, work, wanted, arrangement, storage, pending)
             work.notes += [item.text for item in scoped if isinstance(item, Note)]
             wanted += scoped
@@ -256,6 +257,7 @@ class SettingsStep:
             work.problems += [problem for problem in reads.problems.values() if problem not in work.problems]
         else:  # every setting by hand, so no file per folder: a system's own settings don't reach it
             work.notes += [note.text for note in _no_folder_notes(run.values, self.settings, key)]
+            _system_files(run, None, work, yours)
         if work.first_run == "launch":
             work.notes.append(f"{key}: its files appear on its first run; apply opens it once and closes it")
         if work.waits:
@@ -263,7 +265,8 @@ class SettingsStep:
         work.notes = list(dict.fromkeys(work.notes))
         work.instructions = [  # each listed once for each text, and again after a reinstall
             item for item in wanted
-            if isinstance(item, Instruction) and recorded.get(item.label) != item.text and item.folder not in held
+            if isinstance(item, Instruction) and item.folder not in held
+            and (item.repeats or recorded.get(item.label) != item.text)
         ]
         work.folders = _folders(work.instructions)
         return work
diff --git a/src/reap/settings/system_files.py b/src/reap/settings/system_files.py
index a5f971f..8cc575a 100644
--- a/src/reap/settings/system_files.py
+++ b/src/reap/settings/system_files.py
@@ -1,15 +1,137 @@
 """Your system files (BIOS, firmware and disk images), and how each reaches the app that needs it
-(docs/topics/writing.md#system-files), for the settings step. Until a mapping says what a place needs, `plan` says where
-the app expects them."""
+(docs/topics/writing.md#system-files), for the settings step. They are in `folders.system_files`, a folder for each
+system, and the app's mapping says whose each of its places takes. Some apps only take them from inside the app, which
+is an instruction; and `plan` warns when a system's games won't start for want of one."""
 
 from __future__ import annotations
 
-from reap.settings.files import AppWork, Reads
+import shlex
+
+from reap.appdata import NeededFile, SystemFeed
+from reap.device.adb import DeviceLike
+from reap.errors import DeviceError
+from reap.run import DeviceRun
+from reap.settings.files import AppWork, Reads, _lost
+from reap.settings.moving import _FOUND
 from reap.settings.places import SYSTEM_PURPOSES, system_files
+from reap.settings.scoped import _runs, _system_file_folders
+from reap.settings.wanted import Instruction, join_and, join_or
 
+_Files = dict[str, int]  # each file's path under a folder, with its size in bytes
 
-def _system_files(reads: Reads, work: AppWork) -> None:
-    """The one note for the app's system-files places."""
-    places = [name for name, place in reads.facts.places.items() if place.purpose in SYSTEM_PURPOSES]
-    if places:
-        work.notes.append(system_files(work.key, [reads.located(name) for name in places]).text)
+
+def _tree(dev: DeviceLike, folder: str) -> _Files:
+    """The files in a folder and its subfolders; none when it isn't there. Hidden files, and those in a hidden folder, are
+    left out."""
+    if not dev.exists(folder):
+        return {}
+    got = {}
+    for line in dev.shell(f"find {shlex.quote(folder)} -type f -exec stat -c '%s %n' {{}} +").split("\n"):
+        size, _, path = line.partition(" ")
+        name = path.removeprefix(f"{folder}/")
+        if size.isdecimal() and name != path:
+            if not any(part.startswith(".") for part in name.split("/")):
+                got[name] = int(size)
+    return got
+
+
+def _held(dev: DeviceLike, work: AppWork, folder: str) -> _Files | None:
+    """`_tree`, or None, with a note, for a folder the device won't list. A lost device is raised: what `apply` was to
+    copy then fails, rather than going unsaid."""
+    try:
+        return _tree(dev, folder)
+    except DeviceError as exc:
+        if _lost(dev):
+            raise
+        work.notes.append(f"{work.key}: can't list {folder}, so reap can't see the system files in it: {exc}")
+        return None
+
+
+def _inside(name: str, folder: str) -> str | None:
+    """A file's path under `folder`; None when it isn't in it. Case doesn't matter, as in Android's shared storage."""
+    return name[len(folder) + 1 :] if name.casefold().startswith(f"{folder.casefold()}/") else None
+
+
+def _under(files: _Files, folder: str) -> _Files:
+    """The files in one subfolder, by their path under it."""
+    return {inner: size for name, size in files.items() if (inner := _inside(name, folder)) is not None}
+
+
+def _unmet(feed: SystemFeed, files: _Files) -> list[tuple[NeededFile, ...]]:
+    """The groups of a system's needs that none of `files` meets."""
+    return [
+        group for group in feed.needs
+        if not any(item.named(name) and item.fits(size) for item in group for name, size in files.items())
+    ]
+
+
+def _size(count: int) -> str:
+    """A byte count as a person reads it, exact: `512 KiB`, `4 MiB`, `8208 bytes`."""
+    for unit, size in (("MiB", 1 << 20), ("KiB", 1 << 10)):
+        if count % size == 0:
+            return f"{count // size} {unit}"
+    return f"{count} bytes"
+
+
+def _sizes(item: NeededFile) -> str:
+    return " to ".join(_size(each) for each in item.range) if item.range else join_or([_size(each) for each in item.sizes])
+
+
+def _what(item: NeededFile) -> str:
+    """A needed file in words: its name, or `a file` where any will do, and the size the emulator takes."""
+    name = item.name if item.name != "*" else "a file"
+    return f"{name} of {_sizes(item)}" if item.range or item.sizes else name
+
+
+def _lacks(system: str, feed: SystemFeed, unmet: list[tuple[NeededFile, ...]], looked: list[str]) -> str:
+    what = join_and([join_or([_what(item) for item in group]) for group in unmet])
+    hint = f"; {feed.hint}" if feed.hint is not None else ""
+    return f"{system} may not work without {what}: none in {join_or(list(dict.fromkeys(looked)))}{hint}"
+
+
+def _system_files(run: DeviceRun, reads: Reads | None, work: AppWork, root: str) -> list[Instruction]:
+    """What the app's system-files places get, for the systems it runs, from your folder `root`: the instructions
+    returned, and warnings and notes in `work`. `reads` is None for an app set by hand, which has no place reap knows."""
+    dev, key, block = run.device, work.key, work.mapping.system_files
+    if reads is not None:  # each located, needed here or not: a folder that holds one is never moved from
+        places = {name: reads.located(name) for name, place in reads.facts.places.items() if place.purpose in SYSTEM_PURPOSES}
+        work.found |= {name: each.path for name, each in places.items() if each.path is not None and each.how in _FOUND}
+        unsaid = [each for name, each in places.items() if name not in block]
+        if unsaid:  # until its mapping says whose files they take
+            work.notes.append(system_files(key, unsaid).text)
+    folders = _system_file_folders(run.values, key, root)
+    feeds = [(name, files, *feed) for name, files in block.items() for feed in files.feeds(_runs(run.values, key))]
+    if not feeds:
+        return []
+    yours = _held(dev, work, root)
+    if yours is None:
+        return []
+    got: list[Instruction] = []
+    for name, files, system, feed in feeds:
+        source = f"{folders[system]}/{feed.from_}" if feed.from_ is not None else folders[system]
+        mine = _under(yours, source.removeprefix(f"{root}/"))
+        if reads is None:
+            if unmet := _unmet(feed, mine):
+                work.warnings.append(_lacks(system, feed, unmet, [source]))
+        elif files.ask is not None:
+            got += _asked(dev, reads, work, name, files.ask, system, feed, source, mine)
+    return got
+
+
+def _asked(
+    dev: DeviceLike, reads: Reads, work: AppWork, name: str, ask: str, system: str, feed: SystemFeed, source: str,
+    mine: _Files,
+) -> list[Instruction]:
+    """A place only the app can fill: where in it to pick your folder, while the app's own holds nothing that meets the
+    system's needs. The app takes what is at the top of the folder you pick."""
+    place = reads.located(name).path
+    theirs = _held(dev, work, place) if feed.needs and place is not None else None
+    if theirs is not None and not _unmet(feed, theirs):
+        return []
+    if unmet := _unmet(feed, mine):
+        work.warnings.append(_lacks(system, feed, unmet, [source, *([place] if place is not None else [])]))
+        return []
+    if not any("/" not in path for path in mine):
+        return []
+    text = f"pick {source} {ask}"
+    return [Instruction(f"folders.system_files.{system}", text, folder=source, repeats=theirs is not None)]
diff --git a/src/reap/settings/wanted.py b/src/reap/settings/wanted.py
index 1f0720c..b9847a7 100644
--- a/src/reap/settings/wanted.py
+++ b/src/reap/settings/wanted.py
@@ -66,11 +66,12 @@ class KeyChange:
 @dataclass(frozen=True)
 class Instruction:
     """Something to do in the app by hand, listed once for each text. `folder` is a folder reap creates before listing
-    it (a picker move)."""
+    it (a picker move). `repeats` is for one reap can see isn't done: it is listed on every run until it is."""
 
     label: str
     text: str
     folder: str | None = None
+    repeats: bool = False
 
 
 @dataclass(frozen=True)
@@ -99,7 +100,16 @@ def absolute(storage: str, folder: str) -> str:
 
 def join_and(items: list[str]) -> str:
     """`a`, `a and b`, `a, b and c`."""
-    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"
+    return _join(items, "and")
+
+
+def join_or(items: list[str]) -> str:
+    """`a`, `a or b`, `a, b or c`."""
+    return _join(items, "or")
+
+
+def _join(items: list[str], word: str) -> str:
+    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} {word} {items[-1]}"
 
 
 def _by_hand(
`````

- [ ] **Step 5: See everything pass**

Run at the same time: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: 1601 passed, 1 skipped, on each.

- [ ] **Step 6: Commit**

```bash
git add -A docs src tasks tests
git commit -m "system files: a mapping says what each system needs; plan warns when it isn't there, and names your folder for an app that copies them itself"
```

### Task 3: ARMSX2's block

**Built in `ed76698`. What its review found is fixed in `a870b26`. Then `main`, with Flycast, was merged in (`e59a08d`).**

ARMSX2's setup can't be finished without a BIOS folder picked by hand, and it copies the files in itself. So reap names your folder, warns when no BIOS is in it, and stops once one has arrived. A backlog line about the old note is done.

**Files:**

- Modify: `src/reap/data/apps/armsx2.yaml`
- Modify: `tasks/backlog.md`
- Modify: `tests/test_armsx2_plan.py`

**Interfaces:**
- Consumes: `SystemFiles.ask` and `NeededFile.range` (Task 2); `armsx2_bench` in ARMSX2's own test file.
- Produces: nothing a later task uses.

- [ ] **Step 1: The backlog**

<!-- diff 3-docs -->
`````diff
diff --git a/tasks/backlog.md b/tasks/backlog.md
index c7b1a9c..0ed910e 100644
--- a/tasks/backlog.md
+++ b/tasks/backlog.md
@@ -519,9 +519,6 @@ Recovered from the earlier runs' task files on 2026-10-17 (`tasks/2026-10-17-bac
   the old folder, with no note (ARMSX2: Custom folder, then Internal). A ROM folder taken out of the app's library
   keeps its grant too, so it still reads as picked. When the marker is in both the granted folder and
   the `at` folder, say so for both, as for a place moved privately. (tasks/2026-12-22-armsx2-scanner-run.md)
-- 2026-12-22 armsx2 run → the system files plan: the note `<app> expects its system files in <folder>` can mislead: a BIOS
-  put in ARMSX2's folder doesn't get you past setup's BIOS page when the app is opened from its icon, only when a frontend
-  starts a game. (tasks/2026-12-22-armsx2-scanner-run.md)
 - 2026-12-22 armsx2 run: `apps.<app>.raw` is validated and then never written or mentioned by `plan`, for every app; a
   private key's by-hand line (settings.md, "An app's own keys") isn't built either. (tasks/2026-12-22-armsx2-scanner-run.md)
 - 2026-12-22 armsx2 run: two texts for every app: an installed version older than the mapping's is called "newer than its
`````

- [ ] **Step 2: The tests**

<!-- diff 3-tests -->
`````diff
diff --git a/tests/test_armsx2_plan.py b/tests/test_armsx2_plan.py
index cd11e20..f8cc8da 100644
--- a/tests/test_armsx2_plan.py
+++ b/tests/test_armsx2_plan.py
@@ -33,7 +33,6 @@ def test_a_first_plan_lists_each_hand_step_once(tmp_path):
     assert plan.notes == [
         f"armsx2 keeps its saves in {OWN}/memcards",
         f"armsx2 keeps its states in {OWN}/sstates",
-        f"armsx2 expects its system files in {OWN}/bios",
     ]
     assert not plan.failed and not plan.problems
     b.step.apply(b.run, plan, b.earlier)
@@ -68,7 +67,6 @@ def test_a_picked_data_folder_takes_the_saves_and_states_but_not_the_bios(tmp_pa
     assert plan.notes == [
         f"armsx2 keeps its saves in {STORAGE}/Emulators/ARMSX2/memcards",
         f"armsx2 keeps its states in {STORAGE}/Emulators/ARMSX2/sstates",
-        f"armsx2 expects its system files in {OWN}/bios",
     ]
 
 
@@ -87,3 +85,20 @@ def test_the_layout_texts_follow_the_default_binds_and_the_swap(tmp_path):
     assert dict(load_mapping(apps, "armsx2").settings["controls.layout"].values) == {
         "xbox": text(places), "nintendo": text([(name, SWAP[place]) for name, place in places]),
     }
+
+
+def test_its_bios_is_asked_for_in_its_setup_until_one_is_there(tmp_path):
+    b = armsx2_bench(tmp_path, config="systems: {sony_playstation_2: {enabled: true}}\n")
+    yours, theirs = f"{STORAGE}/BIOS/sony_playstation_2", f"{OWN}/bios"
+
+    def said():
+        return [line for line in b.step.plan(b.run, b.earlier).lines if yours in line]
+
+    lacks = f"sony_playstation_2 may not work without a file of 4 MiB to 8 MiB: none in {yours} or {theirs}"
+    assert said() == [f"  {'warning':<16} {'armsx2':<14} {lacks}"]
+    b.dev.remote_files[f"{yours}/SCPH-90001.BIN"] = bytes(4 << 20)
+    for _run in range(2):  # reap can see it isn't done, so it's listed again
+        assert said() == [f"  {'pick':<16} {'armsx2':<14} pick {yours} on the BIOS page of ARMSX2's setup"]
+        b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
+    b.dev.remote_files[f"{theirs}/SCPH-90001.BIN"] = bytes(4 << 20)
+    assert said() == []
`````

- [ ] **Step 3: See them fail**

Run: `uv run --isolated --python 3.13 pytest -q`
Expected: 3 failed, 1622 passed, 1 skipped: the new test, and the two whose list of notes is now one short.

- [ ] **Step 4: The code**

<!-- diff 3-code -->
`````diff
diff --git a/src/reap/data/apps/armsx2.yaml b/src/reap/data/apps/armsx2.yaml
index fe2a9b9..3efca07 100644
--- a/src/reap/data/apps/armsx2.yaml
+++ b/src/reap/data/apps/armsx2.yaml
@@ -2,6 +2,13 @@
 reviewed: {"release": "3.0.5", "commit": "c1bd6b2a6f3f5d1f204aa04a06629ce9177d1fe1", "version": "3.0.5"}
 first_run: {asks: pick, checked_on: "3.0.5"}
 chords: {takes: true, checked_on: "3.0.5"}
+system_files:
+  bios:  # its setup can't be finished without a BIOS, and copies in every one at the top of the folder you pick
+    ask: on the BIOS page of ARMSX2's setup
+    systems:
+      sony_playstation_2:
+        needs: [[{range: [4194304, 8388608]}]]  # any name: it knows a BIOS by its contents
+        source: "ui/onboarding/OnboardingViewModel.kt:236-282, :381-386, pcsx2/ps2/BiosTools.cpp:18-19, :450-477 at c1bd6b2"
 settings:
   hotkeys.menu:         {route: by_hand, where: "Settings > Hotkeys: Menu / Pause"}
   hotkeys.save_state:   {route: by_hand, where: "Settings > Hotkeys: Quick Save State"}
`````

- [ ] **Step 5: See everything pass**

Run at the same time: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: 1625 passed, 1 skipped, on each.

- [ ] **Step 6: Commit**

```bash
git add -A docs src tasks tests
git commit -m "ARMSX2: its setup is where your PS2 BIOS goes in, and plan says when none is there"
```

### Task 4: Copying, and RetroArch's block

**Built in `6405fb4`. What its review found is fixed in `a5a8246`: a size is checked before a file gets its name, what isn't copied is said, and `only_beside_rom` is new.**

A place that isn't asked for is copied into. `plan` lists one `copy` line for each system; `apply` keeps to those files. In an app's own storage only a folder that's there is copied into. RetroArch's block has 11 entries, each need read in the core's source.

**Files:**

- Modify: `docs/architecture.md`
- Modify: `docs/spec.md`
- Modify: `docs/topics/scanning.md`
- Modify: `docs/topics/settings.md`
- Modify: `docs/topics/writing.md`
- Modify: `src/reap/data/apps/retroarch.yaml`
- Modify: `src/reap/settings/files.py`
- Modify: `src/reap/settings/step.py`
- Modify: `src/reap/settings/system_files.py`
- Modify: `tests/fakes.py`
- Modify: `tests/test_settings_step.py`
- Modify: `tests/test_settings_system_files.py`

**Interfaces:**
- Consumes: Task 2's `_tree`, `_held`, `_inside`, `_unmet`, `_lacks`, `SystemFiles.feeds`; `files._lost(dev) -> bool`.
- Produces: `Copies(system, source, target, files)`; `AppWork.copies`; `_system_files(run, reads, work, root, rom_folders)`; `_Filling`; `_looked_for(reads, name) -> list[NeededFile]`; `_own(path) -> bool`; `_differ(dev, pairs)`; `_copied(…) -> set[str]`; `_still_needs(…)`; `_planned_copies(now, planned) -> tuple[list[Copies], list[str], list[Outcome]]`; `_copy(run, work) -> tuple[list[Outcome], bool]`; in the tests, `retro_bench`, `copied`.

- [ ] **Step 1: The docs**

<!-- diff 4-docs -->
`````diff
diff --git a/docs/architecture.md b/docs/architecture.md
index 6738c11..2c7fd21 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -110,11 +110,11 @@ pack release ──────fetch──────────────
 | `settings/wanted.py` | each app's wanted values: `app_wanted` puts the values in effect through the mapping's routes, the hotkey shape (modifier, chords or neither), the device key and the bind slots, swapped by `SWAP` for `controls.layout: nintendo`, each input given to one of them where the app takes one action for it (`_one_action_each`), giving `KeyChange`s, `Instruction`s and `Note`s; a `by_hand` block's one instruction per setting, its ROM and system-files folders its systems' own; `join_and` and `join_or`, a list in words; `arrangement_for`, the arrangement the binds use; `absolute`, a `folders.*` value on the device; `Scoped`, which file of a scoped place a change is for (the values that fill its path's placeholders), carried by a `KeyChange` with `below`, what a key the file doesn't hold compares as; `rescope`, an app's changes moved to a core's or a content folder's file; `frontend_changes`, a frontend's emulator label for each enabled system | [writing.md](topics/writing.md#routes), [writing.md](topics/writing.md#hotkeys), [writing.md](topics/writing.md#controller-binds), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
 | `settings/places.py` | each place of an app: `locate` says where it is now (`Located`: a key reap reads, your folder among the picks in a list key, the grant table, its `at` here, or its marker in the folders reap knows about), a scoped place's one file at a time, from an `AppContext` (the app's facts, its access, the keys read, its grants, the device's paths, where reap last found it, the pad's name); `named_after_pad`, whether a file has the pad's name in its path; `switched_off`, the key that keeps a place out of use here, with its value; `move` gives the first mover that works here as a `KeyChange`, an `Instruction` or a `Note`; `FolderMove`, the items a key or a pick leaves in the old folder; `within`, whether one place is inside another by its facts; `system_files`, the one note for an app's system-files places; `picker_refuses`, the note for a folder Android's picker won't grant; `volume_of`, `is_volume_root` | [writing.md](topics/writing.md#where-a-place-is-now), [writing.md](topics/writing.md#moving-a-place-to-your-folder), [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
 | `settings/controller.py` | the controller mode: `plan_mode` reads the model's switch into a `ModePlan` (its change and plan line, or the note for no switch), `apply_mode` puts it and reads it back | [writing.md](topics/writing.md#the-controller-mode) |
-| `settings/files.py` | an app's files on the device, a scoped place's by each of its files: `Reads`, each file read and parsed once, with where each place is (and `found`, those it has placed) and whether a path is there; `same`, whether a key holds its wanted value (an absent key as the value below it, its default or the unbound word); `rewrite`, one file with only its managed keys changed, its original kept, pushed beside the old one and copied into it (keeping the app's owner), or a scoped file created, then read back and compared with the bytes pushed; `FileWork`, one file's work, `AppWork`, one app's, which the step, `scoped` and `moving` pass between them, and `shown_name`, a file as `plan` names it | [writing.md](topics/writing.md#the-file-route) |
+| `settings/files.py` | an app's files on the device, a scoped place's by each of its files: `Reads`, each file read and parsed once, with where each place is (and `found`, those it has placed) and whether a path is there; `same`, whether a key holds its wanted value (an absent key as the value below it, its default or the unbound word); `rewrite`, one file with only its managed keys changed, its original kept, pushed beside the old one and copied into it (keeping the app's owner), or a scoped file created, then read back and compared with the bytes pushed; `FileWork`, one file's work, `Copies`, one system's files to copy, `AppWork`, one app's work, which the step, `scoped`, `moving` and `system_files` pass between them, and `shown_name`, a file as `plan` names it | [writing.md](topics/writing.md#the-file-route) |
 | `settings/moving.py` | moving an app's files when a folder changes: `_moves`, each place your folders move, with the key or the instruction that moves it and what it leaves behind, a picked ROM folder once for each system the app runs (`_asked`); `_refusals`, the folders never moved from, since another place of any app uses them, one of your folders (`_yours`) is in them, or they are in or around a ROM folder (`_rom_roots`, `_roms_in`); `_key_folders` and `_keeping`, the keys held back until a folder's items have all moved; `_move_folders`, `--move-files`' moves, never over a file already there | [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
 | `settings/scoped.py` | the files with one per core, content folder or system (`_scoped`, once the app's own files are there): a frontend's emulator for each enabled system (`_frontend`), and the cores' and systems' files of a layered place (`_layered`, `_core_files`, with `_listed` and `_layers` reading the rest of each core's folder); the helpers that work out which files, folders and values from the config and the facts alone, with no device call: `_written`, `_stacked`, `_enabled`, `_runs`, `_system_folders` (the systems an app runs, each with its folder under a given root), `_rom_folders` (the ROM folders an app is asked for), `_system_file_folders` (the folders your system files for them are in), `_cores`, `_below`, `_sets`, `_no_folder_notes`, which a `by_hand` app gets too, `_no_folder_known`, `_with_settings`, `_level_notes` | [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
-| `settings/system_files.py` | your system files and the app that needs them: `_system_files`, for each place the mapping's `system_files` covers, the instruction for one only the app can fill (`_asked`) and the warning for a system that needs a file and has none (`_unmet`, `_lacks`); `_tree`, the files in a folder with their sizes | [writing.md](topics/writing.md#system-files) |
-| `settings/step.py` | `SettingsStep`: the controller mode, then each wanted app with a mapping (`AppWork`): its build, its access (predicted in `plan`, read in `apply`), its places, its files, its changes by file; `apply` works each app out again, kept to the files, instructions and moves the plan listed, closes the app (or launches it once for a first run, and waits for the files it makes: `_wait_for`), with `--move-files` moves a key's folder before the file and a pick's after it, holding back a key or a pick whose folder didn't all move, writes each file, and lists and records the instructions | [writing.md](topics/writing.md#the-settings-step), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
+| `settings/system_files.py` | your system files and the app that needs them: `_system_files`, for each place the mapping's `system_files` covers, the files to copy (`_copied`, into a `_Filling`, whose systems' needs `_still_needs` judges once every system's files are known), or the instruction for one only the app can fill (`_asked`), and the warning for a system that needs a file and has none (`_unmet`, `_lacks`); `_tree`, the files in a folder with their sizes, and `_differ`, which of some pairs aren't the same; `apply`'s copies, kept to the plan's (`_planned_copies`) and made (`_copy`), never in a folder made in an app's own storage (`_own`) | [writing.md](topics/writing.md#system-files) |
+| `settings/step.py` | `SettingsStep`: the controller mode, then each wanted app with a mapping (`AppWork`): its build, its access (predicted in `plan`, read in `apply`), its places, its files, its changes by file; `apply` works each app out again, kept to the files, instructions, moves and copies the plan listed, closes the app (or launches it once for a first run, and waits for the files it makes: `_wait_for`), with `--move-files` moves a key's folder before the file and a pick's after it, holding back a key or a pick whose folder didn't all move, writes each file, copies the system files, and lists and records the instructions | [writing.md](topics/writing.md#the-settings-step), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
 | `pipeline.py` | `default_steps` (the only place the step order lives), `plan_device`, `apply_device`, printing | [Steps](#steps) |
 | `commands/` | `common` (loading config, choosing devices), `devices`, `config_show`, `doctor`, `plan_apply`, `pack` | [cli.md](topics/cli.md) |
 | `cli.py`, `__main__.py` | parsing, dispatch, turning a `ReapError` into exit code 1 | [cli.md](topics/cli.md) |
diff --git a/docs/spec.md b/docs/spec.md
index 8fe8448..e1eaf13 100644
--- a/docs/spec.md
+++ b/docs/spec.md
@@ -186,6 +186,8 @@ checked, and on which device.
   - it deletes no file on the device except its own staged copies, and moves files only when you tell it
     to, with `--move-files`, never over a file already there and never out of a folder something else uses
     ([writing.md](topics/writing.md#moving-files-when-a-folder-changes));
+  - it copies your system files to an app, never over a file already there
+    ([writing.md](topics/writing.md#system-files));
   - a signer mismatch blocks that app and says why;
   - downloads use HTTPS only and send the headers a browser sends.
 - **Why:** saves live inside the apps, so uninstalling destroys them. A public tool must not do
@@ -214,8 +216,9 @@ checked, and on which device.
   - Folders are relative to `device.storage`, which is `/storage/emulated/0` unless you say otherwise.
     reap points each app at your folders where the app allows it. Saves and states an app fixes stay where it
     keeps them, and `plan` says where.
-  - BIOS and other system files are yours to supply, in a folder for each system. `plan` warns when a system
-    can't work without one and none is there, and says where in an app to bring them in.
+  - BIOS and other system files are yours to supply, in a folder for each system. reap copies them where each app
+    looks, or says where in the app to bring them in, and `plan` warns when a system can't work without one and
+    none is there.
   - An app that lets you move its own data folder takes `data_folder`, for example `Emulators/PPSSPP`.
   - When a folder changes, `plan` warns about files left in the old folder, and
     `reap apply --move-files` moves them, but nothing out of a ROM folder it knows.
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index 981b15d..2414056 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -364,9 +364,15 @@ A system's entry in `system_files`, all of it optional; `{}` is a system that st
 | `from`, `into` | the subfolder of your folder for the system the files are in; the subfolder of the place they go in |
 | `beside_rom` | `true` where the file also works in the system's ROM folder; then every file in `needs` has a plain name, with no pattern and no `/` |
 
-DuckStation's, which has no public Android source to read:
+RetroArch's lists its cores; one of them, and DuckStation's, which has no public Android source to read:
 
 ```yaml
+system_files:
+  bios:
+    cores:
+      fbneo:
+        snk_neo_geo: {needs: [[{name: neogeo.zip}]], source: "…", into: fbneo, beside_rom: true}
+---
 system_files:
   bios:
     systems:
diff --git a/docs/topics/settings.md b/docs/topics/settings.md
index c4f68ce..6574f3e 100644
--- a/docs/topics/settings.md
+++ b/docs/topics/settings.md
@@ -135,8 +135,8 @@ every app keeps saves and save states. For each app and each purpose:
   - Saves and states stay where the app keeps them, and `plan` says where that is.
   - Moving the app's data folder, where it allows that, moves them too
     ([An app's data folder](#an-apps-data-folder)).
-- **System files** (BIOS, firmware and disk images) are yours to supply. `plan` warns when a system can't work without one
-  and none is there, and says where an app expects them, or where in the app to pick your folder
+- **System files** (BIOS, firmware and disk images) are yours to supply. reap copies them where the app looks, or says
+  where in the app to pick your folder, and `plan` warns when a system can't work without one and none is there
   ([writing.md](writing.md#system-files)). An app whose settings are all by hand is told where yours are.
 
 What each app allows is in its stored scan and mapping ([scanning.md](scanning.md#the-two-files-for-each-app)).
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
index b3d3089..b91ee27 100644
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -35,9 +35,10 @@ Within the step:
       ([Closing an app](#closing-an-app)).
    5. **Changes:** each setting by its mapping's route, in the mapping's order, each folder by
       [Moving a place to your folder](#moving-a-place-to-your-folder), then the files it has one of per core,
-      per folder or per system ([ES-DE and RetroArch's cores](#es-de-and-retroarchs-cores)).
-   6. **Write,** in `apply` only: the managed keys, then a read-back. An instruction is listed once for
-      each text ([What reap records](#what-reap-records)).
+      per folder or per system ([ES-DE and RetroArch's cores](#es-de-and-retroarchs-cores)), and your [system
+      files](#system-files).
+   6. **Write,** in `apply` only: the managed keys, then a read-back; then the system files to copy. An instruction is
+      listed once for each text ([What reap records](#what-reap-records)).
 
    Steps 1 to 5 only read the device and work out changes, so `plan` runs them too; only `apply` writes.
    A failure in one app stops that app only.
@@ -63,6 +64,7 @@ What `plan` prints for the step, in the column style of every step (an action, t
   set              esde           psx/gamelist.xml         alternativeEmulator/label      (absent) -> 'DuckStation (Standalone)'
   warning          retroarch      2 items in /storage/emulated/0/RetroArch/saves won't be seen after the change; `reap apply --move-files` moves them
   pick             ppsspp         pick /storage/emulated/0/Emulators/PPSSPP as ppsspp's data folder
+  copy             retroarch      3 files /storage/emulated/0/BIOS/sega_cd -> /storage/emulated/0/RetroArch/system
   warning          duckstation    sony_playstation may not work without a file of 512 KiB, 4089584 bytes or 4 MiB: none in /storage/emulated/0/BIOS/sony_playstation
   by hand          melonds        controls.layout: Settings > Input > Key mapping: A, B, X, Y = A on the south button, B east, X west, Y north
   warning          writing settings closes retroarch and esde: save any game in progress first
@@ -77,6 +79,7 @@ What `plan` prints for the step, in the column style of every step (an action, t
 - **`move`:** with `--move-files`, the items `apply` moves from a folder a place leaves to the new one
   ([Moving files when a folder changes](#moving-files-when-a-folder-changes)), in place of that folder's
   warning.
+- **`copy`:** one system's files that `apply` copies into the app's folder ([System files](#system-files)).
 - **`pick`:** an instruction to pick a folder in the app's picker; reap creates the folder first.
 - **`by hand`:** any other instruction.
 - **`warning`:** for an app, the items left in a folder a place leaves, and a system that needs a system file and has none
@@ -647,6 +650,29 @@ without ([scanning.md](scanning.md#appyaml-the-mapping)). Hidden files are passe
 - **A system that needs a file and has none** gets a warning, `<system> may not work without <file>: none in <folders>`,
   naming the files that would do, with their size where the emulator takes only that. It's not a change or a failure: reap
   has nothing to do until you supply the file. "May", because some sets of games carry the file themselves.
+- **An app whose folder reap can write** gets them copied: RetroArch, into the folder `system_directory` names.
+  - Each file keeps its path under your folder for the system, inside the folder its core looks in where that has one of
+    its own (`into`: `fbneo`, `neocd`). A core or a system the mapping has no entry for gets its files too.
+  - A file already there is never written over. `plan` compares it with yours, byte by byte on the device, and notes one
+    that isn't the same: `<file> isn't the same file as <yours>; reap leaves it. Delete it to have yours copied`. When two
+    systems of one app supply different files for a place that is still empty, the first is used and a note names both.
+  - Files and folders are matched without case, as Android's shared storage does (check 46 in
+    [devices.md](devices.md#open-checks)), and a file the app looks for is copied under the name the app writes.
+  - A file of a size that no enabled system of the app takes isn't copied, with a warning: `<file> is 8208 bytes, not 8 KiB: not
+    copied`. It would never work, and it would keep a good one out.
+  - `apply` copies each file beside its place, as `<file>.reap-tmp`, then renames it, so a copy that breaks off never has
+    the file's name. Afterwards it looks at the sizes again. A file the plan listed that can't be copied any more, since a
+    card was taken out or a file has got there since, say, fails with `run plan again`.
+  - When `system_directory` names your own folder for a system, nothing is copied into it from itself. A core with a folder of its
+    own gets a note to move the files there.
+  - Nothing is copied, and a note says so, while reap can't tell where the app's folder is: the file whose key names it can't be
+    read, say.
+  - A need is met by a file that is there already, one to be copied, or, where the emulator looks beside the games, one in
+    the system's ROM folder (`beside_rom`). When all that would meet it is a file of yours that isn't copied, the warning says
+    so: `<system> may not work without <file>: yours in <folder> isn't copied`.
+- **In an app's own storage** (`Android/data/<package>`, on any volume), only the app makes folders: it may not be able to write in one adb
+  made, and Flycast keeps its saves in its BIOS folder. A file that would need a folder made is left out, with a note. When
+  the app's folder itself isn't there yet, the outcome is pending: `open <app> once and leave it, then run again`.
 - **An app that only takes them from inside the app** (`ask` in its mapping) gets an instruction, `pick <your folder>
   <where>`, once your folder holds, at its top, what the system needs and the app's folder doesn't have. reap sees the
   app's folder, so the instruction is listed on every run until all that's needed is in there, and not at all when it is
@@ -761,11 +787,12 @@ These add to the rules in [install.md](install.md#safety-rules):
 
 - reap writes only the keys it manages, and keeps the original of every file it changes;
 - it deletes no file on the device except its own temporary copies (`<file>.reap-tmp`, removed once copied
-  into the file), and the files it moves with `--move-files`, never over a file already there and never
+  into the file, or when a copy fails), and the files it moves with `--move-files`, never over a file already there and never
   from a folder that holds anything but the moving place. It writes into an app's file rather than replacing
   it, so the file keeps the app's owner and mode; a file of a core, a folder or a system that it creates is
   the shell user's ([The file route](#the-file-route));
-- it never writes a `bios` or `firmware` place;
+- it adds files to a `bios` place, never over one already there, and only reads your folder ([System
+  files](#system-files)). It never writes a `firmware` place;
 - it never reaches into private storage. There's no root ([spec.md](../spec.md#not-doing)), so a
   private key goes by another route;
 - in `apply`, it closes an app, ending with a force-stop, before it moves or writes the app's files, reads
`````

- [ ] **Step 2: The tests**

<!-- diff 4-tests -->
`````diff
diff --git a/tests/fakes.py b/tests/fakes.py
index 0f164fc..6c6b62c 100644
--- a/tests/fakes.py
+++ b/tests/fakes.py
@@ -30,7 +30,7 @@ class FakeDevice:
     """A scripted device. A shell command with no handler fails the test, so nothing goes unnoticed, except
     `mkdir -p`, `cp` (no flags: it writes into the file that is there), an `rm -f` of a `.reap-tmp` copy, `ls -A1`
     (each file and folder in the folder, by name), the `find … stat` that lists each file under a folder with its size,
-    and a `mv` of a file or folder onto a path that isn't there, which
+    `cmp -s <a> <b> || echo <n>` for each of some pairs, and a `mv` of a file or folder onto a path that isn't there, which
     act on `remote_dirs` and `remote_files` as the device would, and `true`, which answers: the probe a step sends
     after a failed command, to tell a refused command from a lost device (a test that loses the device gives `true` a
     handler that raises). So a step that removes or replaces any other file, or moves one over another, fails every
@@ -103,6 +103,12 @@ class FakeDevice:
                     self.remote_dirs.discard(path)
                     self.remote_dirs.add(target + path[len(source) :])
                 return ""
+        if command.startswith("cmp -s "):
+            words = shlex.split(command.replace("; cmp -s ", " ; cmp -s "))
+            pairs = [words[at : at + 7] for at in range(0, len(words), 8)]
+            if all(pair[:2] == ["cmp", "-s"] and pair[4:6] == ["||", "echo"] for pair in pairs):
+                files = self.remote_files
+                return "".join(f"{n}\n" for *_, a, b, _or, _echo, n in pairs if files[a] != files[b])
         if command.startswith("find "):
             words = shlex.split(command)
             if words[2:] == ["-type", "f", "-exec", "stat", "-c", "%s %n", "{}", "+"]:
diff --git a/tests/test_settings_step.py b/tests/test_settings_step.py
index 0b98cbc..120d518 100644
--- a/tests/test_settings_step.py
+++ b/tests/test_settings_step.py
@@ -141,7 +141,7 @@ def test_plan_lists_the_mode_each_hotkey_the_face_binds_and_the_saves_key(nova):
     assert any("input_player1_a_btn" in l and l.endswith("-> '96'") for l in plan.lines)
     assert any("savefile_directory" in l and l.endswith("'default' -> '/storage/emulated/0/Save Files'") for l in plan.lines)
     assert plan.changes and not plan.failed and any(l.startswith("  warning          writing settings closes retroarch:") for l in plan.lines)
-    assert "retroarch expects its system files in /storage/emulated/0/RetroArch/system" in plan.notes
+    assert not any("system files" in note for note in plan.notes)  # you supplied none, and SNES needs none
     assert len(set_lines(plan)) == 13  # 7 hotkeys, 4 face binds, savefile_directory, savestate_directory
     assert plan.lines[-1] == "  warning          writing settings closes retroarch: save any game in progress first"
 
@@ -150,7 +150,9 @@ def test_a_storage_written_with_a_trailing_slash_finds_the_same_places(nova, tmp
     slash = bench(tmp_path / "slash", nova.dev, nova.earlier["apps"].data, config=SNES + "device: {storage: /storage/emulated/0/}\n")
     plan = slash.step.plan(slash.run, slash.earlier)
     assert plan.lines == nova.step.plan(nova.run, nova.earlier).lines and len(set_lines(plan)) == 13
-    assert "retroarch expects its system files in /storage/emulated/0/RetroArch/system" in plan.notes
+    nova.dev.remote_files[f"{STORAGE}/BIOS/nintendo_snes/BS-X.bin"] = b"b"
+    copy = f"  copy             retroarch      1 file {STORAGE}/BIOS/nintendo_snes -> {STORAGE}/RetroArch/system"
+    assert copy in slash.step.plan(slash.run, slash.earlier).lines and copy in nova.step.plan(nova.run, nova.earlier).lines
 
 
 def test_an_sd_card_storage_moves_your_folders_not_the_apps_own(tmp_path):
@@ -158,12 +160,13 @@ def test_an_sd_card_storage_moves_your_folders_not_the_apps_own(tmp_path):
     install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE), requested=(READ, WRITE, MANAGE))
     dev.allowed.add((RETROARCH, "MANAGE_EXTERNAL_STORAGE"))  # all-files access: it can write the SD card
     dev.remote_files[CFG_PATH] = CFG
+    dev.remote_files["/storage/1234-ABCD/BIOS/nintendo_snes/BS-X.bin"] = b"b"
     retroarch = planned(tmp_path, "retroarch", RETROARCH, permissions=(READ, WRITE, MANAGE))
     b = bench(tmp_path, dev, [retroarch], config=SNES + "device: {storage: /storage/1234-ABCD}\n")
     plan = b.step.plan(b.run, b.earlier)
     assert len(set_lines(plan)) == 13 and plan.problems == []  # retroarch.cfg found where Android keeps it
     assert any(l.endswith("'default' -> '/storage/1234-ABCD/Save Files'") for l in set_lines(plan))
-    assert "retroarch expects its system files in /storage/emulated/0/RetroArch/system" in plan.notes
+    assert f"  copy             retroarch      1 file /storage/1234-ABCD/BIOS/nintendo_snes -> {STORAGE}/RetroArch/system" in plan.lines
     b.step.apply(b.run, plan, b.earlier)
     assert b'savefile_directory = "/storage/1234-ABCD/Save Files"\n' in dev.remote_files[CFG_PATH]
 
diff --git a/tests/test_settings_system_files.py b/tests/test_settings_system_files.py
index f72472c..d519480 100644
--- a/tests/test_settings_system_files.py
+++ b/tests/test_settings_system_files.py
@@ -7,11 +7,13 @@ import pytest
 
 from reap.appdata import Alternative, Apps, Build, Facts, Mover, Place, Source, StoredScan, data_dir, save_stored
 from reap.errors import DeviceError
+from reap.install.apply import NOT_ATTEMPTED
 from reap.run import Outcome
 from reap.settings.step import SettingsStep
 from reap.settings.system_files import _tree
 from tests.test_settings_step import (
-    STORAGE, TREE, bench, by_hand_line, enabled, install, nova_device, planned, rom_bench,
+    CFG, CFG_PATH, READ, RETROARCH, SNES, STORAGE, TREE, WRITE, bench, by_hand_line, enabled, install, nova_device, planned,
+    rom_bench,
 )
 
 BIOS = f"{STORAGE}/BIOS"
@@ -248,3 +250,431 @@ def test_an_app_set_by_hand_is_warned_about_by_your_folder_alone(tmp_path):
     for size in (512 * 1024, 0x3E66F0, 4 * MIB):  # a PS1's, the PS3's, a PS2's
         b.dev.remote_files[f"{folder}/bios.bin"] = bytes(size)
         assert of(b.step.plan(b.run, b.earlier), "warning") == []
+
+
+# Copying: RetroArch, whose cores all look in one folder.
+
+SYSTEM = f"{STORAGE}/RetroArch/system"
+KIB = 1 << 10
+
+
+def retro_bench(tmp_path, config, files=(), granted=(READ, WRITE)):
+    """The shipped RetroArch, `granted` its storage, with `files`, each path with its size, or its bytes."""
+    dev = nova_device()
+    dev.switch = "1"
+    install(dev, RETROARCH, 28, "1.22.2", granted=granted)
+    dev.remote_files[CFG_PATH] = CFG
+    dev.remote_files.update({path: data if isinstance(data, bytes) else bytes(data) for path, data in dict(files).items()})
+    permissions = granted or ()
+    return bench(tmp_path, dev, [planned(tmp_path, "retroarch", RETROARCH, permissions=permissions)], config=config)
+
+
+def copied(source, target, n, app="retroarch"):
+    return f"  {'copy':<16} {app:<14} {n} file{'' if n == 1 else 's'} {source} -> {target}"
+
+
+def test_your_files_are_copied_where_the_core_looks_and_a_second_plan_is_quiet(tmp_path):
+    cd, sega = f"{BIOS}/sega_cd", enabled("sega_cd")
+    b = retro_bench(tmp_path, sega, {f"{cd}/bios_CD_U.bin": 128 * KIB, f"{cd}/bios_CD_E.bin": 128 * KIB, f"{cd}/.nomedia": 0})
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "copy", "warning") == [copied(cd, SYSTEM, 2)] and plan.changes
+    outcomes = b.step.apply(b.run, plan, b.earlier)
+    assert Outcome(True, f"retroarch: copied 2 files from {cd} to {SYSTEM}") in outcomes
+    files = b.dev.remote_files
+    assert len(files[f"{SYSTEM}/bios_CD_U.bin"]) == len(files[f"{cd}/bios_CD_U.bin"]) == 128 * KIB  # yours stays
+    assert f"{SYSTEM}/.nomedia" not in files and not any(path.endswith(".reap-tmp") for path in files)
+    again = b.step.plan(b.run, b.earlier)
+    assert of(again, "copy", "warning") == [] and not again.changes and not any("same file" in note for note in again.notes)
+
+
+@pytest.mark.parametrize("system, files, targets", [
+    ("cbs_colecovision", ["Machines/COL - ColecoVision/config.ini", "Machines/COL - ColecoVision/coleco.rom"], None),  # a tree stays one
+    ("snk_neo_geo", ["neogeo.zip"], ["fbneo/neogeo.zip"]),
+    ("snk_neo_geo", ["fbneo/neogeo.zip"], ["fbneo/neogeo.zip"]),  # already laid out as the core wants it
+    ("snk_neo_geo_cd", ["neocd_z.rom", "extra/x.bin"], ["neocd/neocd_z.rom", "neocd/extra/x.bin"]),
+    ("sega_saturn", ["mpr-17933.bin"], None),  # any of the names the core takes meets the need
+])
+def test_each_file_goes_where_its_core_looks(tmp_path, system, files, targets):
+    b = retro_bench(tmp_path, enabled(system), {f"{BIOS}/{system}/{name}": 1 for name in files})
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "copy", "warning") == [copied(f"{BIOS}/{system}", SYSTEM, len(files))]
+    b.step.apply(b.run, plan, b.earlier)
+    assert {f"{SYSTEM}/{name}" for name in targets or files} == {path for path in b.dev.remote_files if path.startswith(SYSTEM)}
+
+
+@pytest.mark.parametrize("system, lacks", [
+    ("sega_saturn", f"saturn_bios.bin, sega_101.bin or mpr-17933.bin: none in {BIOS}/sega_saturn or {SYSTEM}"),
+    ("snk_neo_geo", f"neogeo.zip: none in {BIOS}/snk_neo_geo, {SYSTEM}/fbneo or {STORAGE}/ROMs/neogeo"),
+    ("cbs_colecovision", "Machines/COL - ColecoVision/config.ini and Machines/COL - ColecoVision/coleco.rom: none in"
+     f" {BIOS}/cbs_colecovision or {SYSTEM}; RetroArch's Online Updater > Core System Files Downloader > blueMSX.zip brings both"),
+])
+def test_a_core_with_nothing_that_meets_its_systems_need_is_a_warning(tmp_path, system, lacks):
+    plan = (b := retro_bench(tmp_path, enabled(system))).step.plan(b.run, b.earlier)
+    assert of(plan, "copy", "warning") == [warned("retroarch", f"{system} may not work without {lacks}")]
+
+
+@pytest.mark.parametrize("beside", ["Games/neogeo.zip", "Games/neogeo/neogeo.zip"])
+def test_a_rom_folder_set_for_the_app_is_looked_in_both_as_the_systems_and_as_the_one_that_holds_it(tmp_path, beside):
+    config = enabled("snk_neo_geo") + "apps: {retroarch: {settings: {folders: {roms: Games}}}}\n"
+    b = retro_bench(tmp_path, config, {f"{STORAGE}/{beside}": 1})
+    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == []
+
+
+@pytest.mark.parametrize("system, there", [
+    ("sega_saturn", f"{SYSTEM}/sega_101.bin"),  # RetroArch has one
+    ("snk_neo_geo", f"{STORAGE}/ROMs/neogeo/neogeo.zip"),  # beside the games
+    ("snk_neo_geo", f"{SYSTEM}/neogeo.zip"),  # FBNeo looks at the top too
+    ("snk_neo_geo", f"{SYSTEM}/fbneo/neogeo.zip"),
+    ("nintendo_game_boy", None),  # it needs none
+])
+def test_a_need_already_met_or_none_at_all_is_silent(tmp_path, system, there):
+    plan = (b := retro_bench(tmp_path, enabled(system), {there: 1} if there else {})).step.plan(b.run, b.earlier)
+    assert of(plan, "copy", "warning") == [] and not any("system files" in note for note in plan.notes)
+
+
+def test_a_file_already_there_is_never_written_over(tmp_path):
+    cd = f"{BIOS}/sega_cd"
+    b = retro_bench(tmp_path, enabled("sega_cd"), {
+        f"{cd}/bios_CD_U.bin": b"yours", f"{SYSTEM}/bios_CD_U.bin": b"older",  # the same size
+        f"{cd}/bios_CD_E.bin": b"yours", f"{SYSTEM}/bios_CD_E.bin": b"another size"})
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "copy", "warning") == []
+    for name in ("bios_CD_U.bin", "bios_CD_E.bin"):
+        note = f"retroarch: {SYSTEM}/{name} isn't the same file as {cd}/{name}; reap leaves it. Delete it to have yours copied"
+        assert note in plan.notes
+    b.step.apply(b.run, plan, b.earlier)
+    assert b.dev.remote_files[f"{SYSTEM}/bios_CD_U.bin"] == b"older"
+
+
+def test_a_name_in_another_case_is_the_same_file_and_is_copied_as_the_core_writes_it(tmp_path):
+    cd = f"{BIOS}/sega_cd"
+    b = retro_bench(tmp_path / "yours", enabled("sega_cd"), {f"{cd}/BIOS_CD_U.BIN": 9})
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "copy", "warning") == [copied(cd, SYSTEM, 1)]
+    b.step.apply(b.run, plan, b.earlier)
+    assert f"{SYSTEM}/bios_CD_U.bin" in b.dev.remote_files and not b.step.plan(b.run, b.earlier).changes
+    b = retro_bench(tmp_path / "theirs", enabled("sega_cd"), {f"{cd}/bios_CD_U.bin": b"yours", f"{SYSTEM}/Bios_cd_u.bin": b"older"})
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "copy", "warning") == []
+    assert f"retroarch: {SYSTEM}/Bios_cd_u.bin isn't the same file as {cd}/bios_CD_U.bin; reap leaves it. Delete it to have yours copied" in plan.notes
+
+
+def test_names_a_shell_would_trip_on_are_copied_and_compared(tmp_path):
+    names = ["7800 BIOS (U).rom", "[BIOS] Atari Jaguar CD (World).j64", "it's & $HOME;.bin", "Pokémon.min", "line\u2028end.bin"]
+    b = retro_bench(tmp_path, enabled("atari_7800"), {f"{BIOS}/atari_7800/{name}": 1 for name in names})
+    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
+    assert {f"{SYSTEM}/{name}" for name in names} == {path for path in b.dev.remote_files if path.startswith(SYSTEM)}
+    again = b.step.plan(b.run, b.earlier)
+    assert not again.changes and not any("same file" in note for note in again.notes)
+
+
+def test_a_wrong_file_in_the_apps_folder_does_not_meet_the_need_and_keeps_yours_out(tmp_path):
+    name = "nintendo_famicom_disk_system"
+    b = retro_bench(tmp_path, enabled(name), {f"{BIOS}/{name}/disksys.rom": 8192, f"{SYSTEM}/disksys.rom": 100})
+    plan = b.step.plan(b.run, b.earlier)
+    lacks = f"{name} may not work without disksys.rom of 8 KiB or FdsBios.bin of 8 KiB: yours in {BIOS}/{name} isn't copied"
+    assert of(plan, "copy", "warning") == [warned("retroarch", lacks)]
+    assert any(note.endswith("reap leaves it. Delete it to have yours copied") for note in plan.notes)
+
+
+def test_a_file_of_a_size_the_emulator_refuses_is_not_copied(tmp_path):
+    fds = f"{BIOS}/nintendo_famicom_disk_system"
+    b = retro_bench(tmp_path, enabled("nintendo_famicom_disk_system"), {f"{fds}/disksys.rom": 8208})
+    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [
+        warned("retroarch", f"{fds}/disksys.rom is 8208 bytes, not 8 KiB: not copied"),
+        warned("retroarch", f"nintendo_famicom_disk_system may not work without disksys.rom of 8 KiB or FdsBios.bin of 8 KiB: yours in {fds} isn't copied"),
+    ]
+
+
+def test_two_systems_with_the_same_file_copy_it_once(tmp_path):
+    both = {f"{BIOS}/{system}/neogeo.zip": b"zip" for system in ("arcade_finalburnneo", "snk_neo_geo")}
+    b = retro_bench(tmp_path, enabled("arcade_finalburnneo", "snk_neo_geo"), both)
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "copy", "warning") == [copied(f"{BIOS}/arcade_finalburnneo", SYSTEM, 1)]
+    b.step.apply(b.run, plan, b.earlier)
+    again = b.step.plan(b.run, b.earlier)
+    assert not again.changes and not any("same file" in note for note in [*plan.notes, *again.notes])
+
+
+def test_a_file_that_comes_with_one_system_meets_anothers_need(tmp_path):
+    config = "systems: {snk_neo_geo: {enabled: true}, arcade_finalburnneo: {enabled: true}}\n"  # Neo Geo first
+    b = retro_bench(tmp_path, config, {f"{BIOS}/arcade_finalburnneo/neogeo.zip": 1})
+    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [copied(f"{BIOS}/arcade_finalburnneo", SYSTEM, 1)]
+
+
+def test_two_of_your_files_that_want_one_place_and_differ_are_a_note(tmp_path):
+    arcade, geo = (f"{BIOS}/{system}/neogeo.zip" for system in ("arcade_finalburnneo", "snk_neo_geo"))
+    for name, other in (("size", b"longer"), ("bytes", b"yyy")):
+        b = retro_bench(tmp_path / name, enabled("arcade_finalburnneo", "snk_neo_geo"), {arcade: b"xxx", geo: other})
+        note = f"retroarch: {arcade} and {geo} go to one place and aren't the same file; reap uses the first"
+        plan = b.step.plan(b.run, b.earlier)
+        assert note in plan.notes and of(plan, "copy", "warning") == [copied(f"{BIOS}/arcade_finalburnneo", SYSTEM, 1)]
+        b.step.apply(b.run, plan, b.earlier)
+        again = b.step.plan(b.run, b.earlier)
+        assert not again.changes and not any("same file" in each for each in again.notes)
+
+
+def test_a_wrong_file_from_one_system_does_not_take_the_place_of_anothers_good_one(tmp_path):
+    snes, sgb = f"{BIOS}/nintendo_snes/SGB1.sfc", f"{BIOS}/nintendo_super_game_boy/SGB1.sfc"
+    both = enabled("nintendo_snes", "nintendo_super_game_boy")
+    wrong = warned("retroarch", f"{snes} is 100 bytes, not 256 KiB: not copied")
+    b = retro_bench(tmp_path / "both", both, {snes: 100, sgb: 256 * KIB})
+    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [copied(f"{BIOS}/nintendo_super_game_boy", SYSTEM, 1), wrong]
+    b = retro_bench(tmp_path / "wrong", both, {snes: 100})
+    lacks = f"nintendo_super_game_boy may not work without SGB1.sfc of 256 KiB: none in {BIOS}/nintendo_super_game_boy or {SYSTEM}"
+    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [wrong, warned("retroarch", lacks)]
+
+
+def test_the_app_holding_the_second_of_two_rivals_is_one_note(tmp_path):
+    arcade, geo = (f"{BIOS}/{system}/neogeo.zip" for system in ("arcade_finalburnneo", "snk_neo_geo"))
+    b = retro_bench(tmp_path, enabled("arcade_finalburnneo", "snk_neo_geo"), {arcade: b"xxx", geo: b"yyy", f"{SYSTEM}/fbneo/neogeo.zip": b"yyy"})
+    assert [note for note in b.step.plan(b.run, b.earlier).notes if "same file" in note] == [
+        f"retroarch: {SYSTEM}/fbneo/neogeo.zip isn't the same file as {arcade}; reap leaves it. Delete it to have yours copied"]
+
+
+def test_only_the_file_the_plan_listed_is_copied_to_its_place(tmp_path):
+    arcade, geo = (f"{BIOS}/{system}/neogeo.zip" for system in ("arcade_finalburnneo", "snk_neo_geo"))
+    b = retro_bench(tmp_path, enabled("arcade_finalburnneo", "snk_neo_geo"), {arcade: b"xxx", geo: b"yyy"})
+    plan = b.step.plan(b.run, b.earlier)
+    del b.dev.remote_files[arcade]  # the plan said this one
+    outcomes = b.step.apply(b.run, plan, b.earlier)
+    assert Outcome(False, f"retroarch: copying {geo}: not in the plan; run plan again") in outcomes
+    assert f"{SYSTEM}/fbneo/neogeo.zip" not in b.dev.remote_files
+
+
+@pytest.mark.parametrize("theirs", [bytes(9), b"another"])
+def test_a_file_that_got_there_since_the_plan_is_left_and_said(tmp_path, theirs):
+    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{BIOS}/sega_cd/bios_CD_U.bin": 9})
+    plan = b.step.plan(b.run, b.earlier)
+    b.dev.remote_files[f"{SYSTEM}/bios_CD_U.bin"] = theirs
+    why = "1 file the plan listed can't be copied now, or needn't be; run plan again"
+    assert Outcome(False, f"retroarch: copying {BIOS}/sega_cd to {SYSTEM}: {why}") in b.step.apply(b.run, plan, b.earlier)
+    assert b.dev.remote_files[f"{SYSTEM}/bios_CD_U.bin"] == theirs
+
+
+GEO = f"{BIOS}/snk_neo_geo"
+
+
+@pytest.mark.parametrize("named", [GEO, f"{GEO}/", f"{BIOS}/SNK_Neo_Geo", GEO.replace(STORAGE, "/sdcard")])
+def test_a_core_that_looks_in_your_folder_itself_is_given_nothing_twice(tmp_path, named):
+    b = retro_bench(tmp_path, enabled("snk_neo_geo", "sega_cd"), {f"{GEO}/neogeo.zip": 3, f"{BIOS}/sega_cd/bios_CD_U.bin": 9})
+    b.dev.remote_files[CFG_PATH] = CFG + f'system_directory = "{named}"\n'.encode()
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "copy") == [copied(f"{BIOS}/sega_cd", named.rstrip("/").replace("/sdcard", STORAGE), 1)]
+    b.step.apply(b.run, plan, b.earlier)
+    again = b.step.plan(b.run, b.earlier)
+    assert of(again, "copy") == [] and not any("/fbneo" in path for path in b.dev.remote_files)
+    assert not any("move its files" in note for note in plan.notes + again.notes)  # FinalBurn Neo has what it needs
+
+
+def test_your_own_folder_without_the_cores_subfolder_is_said(tmp_path):
+    own = f"{BIOS}/snk_neo_geo_cd"
+    b = retro_bench(tmp_path, enabled("snk_neo_geo_cd"), {f"{own}/neocd_z.rom": 3})
+    b.dev.remote_files[CFG_PATH] = CFG + f'system_directory = "{own}"\n'.encode()
+    said = f"retroarch: snk_neo_geo_cd's core looks in {own}/neocd, inside your own folder; move its files there"
+    plan = b.step.plan(b.run, b.earlier)
+    assert said in plan.notes and of(plan, "copy") == []
+    b.dev.remote_files[f"{own}/neocd/neocd_z.rom"] = b.dev.remote_files.pop(f"{own}/neocd_z.rom")
+    plan = b.step.plan(b.run, b.earlier)
+    assert said not in plan.notes and of(plan, "copy") == []
+
+
+@pytest.mark.parametrize("config, file, size", [
+    ("systems: {nintendo_famicom_disk_system: {enabled: true, core: nestopia}}\n"  # a core the mapping has no sizes for
+     "cores: {nestopia: {builds: [{id: nestopia}]}}\n", "nintendo_famicom_disk_system/disksys.rom", 8208),
+    (SNES, "nintendo_snes/SGB1.sfc", 512 * KIB),  # Super Game Boy, which takes 256 KiB, isn't enabled
+])
+def test_only_what_is_enabled_says_which_sizes_are_wrong(tmp_path, config, file, size):
+    b = retro_bench(tmp_path, config, {f"{BIOS}/{file}": size})
+    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [copied(f"{BIOS}/{file.partition('/')[0]}", SYSTEM, 1)]
+
+
+def test_nothing_is_copied_while_the_file_that_names_the_folder_cannot_be_read(tmp_path):
+    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{BIOS}/sega_cd/bios_CD_U.bin": 9})
+    read = b.dev.read
+
+    def refused(path):
+        if path == CFG_PATH:
+            raise DeviceError("refused")
+        return read(path)
+
+    b.dev.read = refused
+    plan = b.step.plan(b.run, b.earlier)
+    assert plan.failed and of(plan, "copy", "warning") == []
+    assert "retroarch: reap can't tell where its bios folder is, so no system files are copied to it" in plan.notes
+
+
+def test_a_place_in_an_app_folder_found_twice_says_so(tmp_path):
+    data = Place("folder", purpose="data", at=(Alternative("none"),), moved_by=(Mover("first_run", to="app_external"), Mover("first_run", to="shared")), marker="m.ini")
+    places = {"data": data, "bios": Place("folder", purpose="bios", at=(Alternative("data", "bios"),))}
+    both = f"{STORAGE}/Android/data/org.example.flycast/files", STORAGE
+    files = {f"{folder}/m.ini": 1 for folder in both} | {f"{BIOS}/sega_dreamcast/dc_boot.bin": 9}
+    b = system_bench(tmp_path, "flycast", places, "system_files: {bios: {systems: {sega_dreamcast: {}}}}\n", enabled("sega_dreamcast"), files)
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "copy") == [] and f"flycast's data is in {both[0]} and {both[1]}: reap changes neither" in plan.notes
+    assert "flycast: reap can't tell where its bios folder is, so no system files are copied to it" in plan.notes
+
+
+def test_files_on_a_card_are_copied_to_internal_storage(tmp_path):
+    card = "/storage/1234-ABCD/BIOS"
+    config = enabled("sega_cd") + f"settings: {{folders: {{system_files: {card}}}}}\n"
+    b = retro_bench(tmp_path, config, {f"{card}/sega_cd/bios_CD_U.bin": 9})
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "copy", "warning") == [copied(f"{card}/sega_cd", SYSTEM, 1)]
+    b.step.apply(b.run, plan, b.earlier)
+    assert len(b.dev.remote_files[f"{SYSTEM}/bios_CD_U.bin"]) == 9
+
+
+def test_files_the_plan_listed_that_are_gone_fail(tmp_path):  # the card was taken out
+    card = "/storage/1234-ABCD/BIOS"
+    config = enabled("sega_cd") + f"settings: {{folders: {{system_files: {card}}}}}\n"
+    b = retro_bench(tmp_path, config, {f"{card}/sega_cd/bios_CD_U.bin": 9})
+    plan = b.step.plan(b.run, b.earlier)
+    del b.dev.remote_files[f"{card}/sega_cd/bios_CD_U.bin"]
+    gone = f"retroarch: copying {card}/sega_cd to {SYSTEM}: 1 file the plan listed can't be copied now, or needn't be; run plan again"
+    assert Outcome(False, gone) in b.step.apply(b.run, plan, b.earlier)
+
+
+@pytest.mark.parametrize("theirs", ["FBNeo/neogeo.zip", "FBNeo/other.zip"])
+def test_a_core_folder_in_another_case_is_the_same_folder(tmp_path, theirs):
+    b = retro_bench(tmp_path, enabled("snk_neo_geo"), {f"{BIOS}/Snk_Neo_Geo/neogeo.zip": 3, f"{SYSTEM}/{theirs}": 3})
+    exists, shell = b.dev.exists, b.dev.shell
+
+    def real(text):  # as Android's shared storage finds it: in any case, keeping the case it was made with
+        return text.replace(f"{BIOS}/snk_neo_geo", f"{BIOS}/Snk_Neo_Geo").replace(f"{SYSTEM}/fbneo", f"{SYSTEM}/FBNeo")
+
+    b.dev.exists = lambda path: exists(real(path))
+    b.dev.shell = lambda command: shell(real(command))
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "warning") == [] and bool(of(plan, "copy")) == ("other" in theirs)
+    outcomes = b.step.apply(b.run, plan, b.earlier)
+    assert all(outcome.ok for outcome in outcomes) and not b.step.plan(b.run, b.earlier).changes
+
+
+@pytest.mark.parametrize("system_directory", [BIOS, f"{BIOS}/sega_cd"])
+def test_retroarchs_folder_may_be_yours_and_still_gets_each_file_once(tmp_path, system_directory):
+    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{BIOS}/sega_cd/bios_CD_U.bin": 9})
+    b.dev.remote_files[CFG_PATH] = CFG + f'system_directory = "{system_directory}"\n'.encode()
+    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
+    plan = b.step.plan(b.run, b.earlier)
+    assert f"{system_directory}/bios_CD_U.bin" in b.dev.remote_files
+    assert of(plan, "copy", "warning") == [] and not any("same file" in note for note in plan.notes)
+
+
+@pytest.mark.parametrize("volume", ["/storage/1234-ABCD", "/sdcard"])
+def test_no_folder_is_made_in_the_apps_own_storage_on_any_volume(tmp_path, volume):
+    own = f"Android/data/{RETROARCH}/files/system"
+    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{BIOS}/sega_cd/bios_CD_U.bin": 9})
+    b.dev.remote_files[CFG_PATH] = CFG + f'system_directory = "{volume}/{own}"\n'.encode()
+    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
+    assert not any("mkdir" in command and own in command for command in b.dev.commands)
+    assert not any(own in path for path in [*b.dev.remote_files, *b.dev.remote_dirs])
+
+
+@pytest.mark.parametrize("systems", [SNES, "apps: {retroarch: {install: true}}\n"])
+def test_move_files_never_moves_a_folder_that_holds_system_files(tmp_path, systems):  # needed in this run or not
+    emu = f"{STORAGE}/Emu"
+    b = retro_bench(tmp_path, systems, {f"{emu}/system/bios_CD_U.bin": 9, f"{emu}/game.srm": 1})
+    b.dev.remote_files[CFG_PATH] = CFG.replace(b'savefile_directory = "default"', f'savefile_directory = "{emu}"'.encode()) + f'system_directory = "{emu}/system"\n'.encode()
+    b = bench(tmp_path, b.dev, b.earlier["apps"].data, config=systems, step=SettingsStep(move_files=True))
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "move") == [] and any("also holds retroarch's bios" in note for note in plan.notes)
+    b.step.apply(b.run, plan, b.earlier)
+    assert f"{emu}/system/bios_CD_U.bin" in b.dev.remote_files
+
+
+def test_a_folder_where_a_file_should_go_is_left_and_said(tmp_path):
+    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{BIOS}/sega_cd/bios_CD_U.bin": 9, f"{SYSTEM}/bios_CD_U.bin/x": 1})
+    outcomes = b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
+    assert Outcome(False, f"retroarch: bios_CD_U.bin not copied to {SYSTEM}: already there") in outcomes
+
+
+def test_the_folder_retroarchs_own_key_names_is_the_one_copied_into(tmp_path):
+    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{BIOS}/sega_cd/bios_CD_U.bin": 1})
+    b.dev.remote_files[CFG_PATH] = CFG + b'system_directory = "/storage/emulated/0/Mine"\n'
+    assert copied(f"{BIOS}/sega_cd", f"{STORAGE}/Mine", 1) in b.step.plan(b.run, b.earlier).lines
+    b.dev.remote_files[CFG_PATH] = CFG + f'system_directory = "{BIOS}/sega_cd/in"\n'.encode()  # inside yours: not its own files again
+    b.dev.remote_files[f"{BIOS}/sega_cd/in/bios_CD_U.bin"] = bytes(1)
+    assert of(b.step.plan(b.run, b.earlier), "copy") == []
+
+
+def test_in_an_apps_own_storage_reap_makes_no_folder(tmp_path):
+    own = f"{STORAGE}/Android/data/{RETROARCH}/files/system"  # RetroArch without its storage permission
+    files = {f"{BIOS}/sega_cd/bios_CD_U.bin": 1, f"{BIOS}/sega_cd/sub/x.bin": 1}
+    b = retro_bench(tmp_path / "ran", enabled("sega_cd"), {**files, f"{own}/readme": 1}, granted=())
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "copy", "warning") == [copied(f"{BIOS}/sega_cd", own, 1)]
+    assert f"retroarch: 1 file in {BIOS}/sega_cd not copied: only retroarch makes folders in {own}" in plan.notes
+    b.step.apply(b.run, plan, b.earlier)
+    assert f"{own}/bios_CD_U.bin" in b.dev.remote_files and not any(own in c for c in b.dev.commands if c.startswith("mkdir"))
+    b = retro_bench(tmp_path / "fresh", enabled("sega_cd"), files, granted=())  # it hasn't made the folder yet
+    plan = b.step.plan(b.run, b.earlier)
+    assert f"retroarch: its system files are copied once it has made {own}" in plan.notes
+    waits = Outcome(True, f"retroarch: {own} isn't there yet; open retroarch once and leave it, then run again", pending=True)
+    assert waits in b.step.apply(b.run, plan, b.earlier) and f"{own}/bios_CD_U.bin" not in b.dev.remote_files
+
+
+def test_a_copy_the_device_refuses_leaves_no_half_file_and_the_next_system_goes_on(tmp_path):
+    files = {f"{BIOS}/sega_cd/bios_CD_U.bin": 1, f"{BIOS}/sega_saturn/saturn_bios.bin": 1}
+    b = retro_bench(tmp_path, enabled("sega_cd", "sega_saturn"), files)
+    plan = b.step.plan(b.run, b.earlier)
+
+    def full(command):
+        b.dev.remote_files[f"{SYSTEM}/bios_CD_U.bin.reap-tmp"] = b""
+        raise DeviceError("No space left on device")
+
+    b.dev.on(f"cp {BIOS}/sega_cd/", full)
+    outcomes = b.step.apply(b.run, plan, b.earlier)
+    assert Outcome(False, f"retroarch: copying {BIOS}/sega_cd to {SYSTEM}: No space left on device; 0 files copied") in outcomes
+    assert Outcome(True, f"retroarch: copied 1 file from {BIOS}/sega_saturn to {SYSTEM}") in outcomes
+    assert not any("bios_CD_U" in path for path in b.dev.remote_files if path.startswith(SYSTEM))
+
+
+def test_a_copy_that_comes_out_another_size_fails(tmp_path):
+    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{BIOS}/sega_cd/bios_CD_U.bin": 9})
+
+    def short(command):
+        b.dev.remote_files[f"{SYSTEM}/bios_CD_U.bin.reap-tmp"] = b"123"
+        return ""
+
+    b.dev.on(f"cp {BIOS}/sega_cd/", short)
+    outcomes = b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
+    assert Outcome(False, f"retroarch: {SYSTEM}/bios_CD_U.bin isn't the size of yours after copying") in outcomes
+
+
+def test_a_lost_device_while_copying_marks_the_rest_not_attempted(tmp_path):
+    files = {f"{BIOS}/sega_cd/bios_CD_U.bin": 1, f"{BIOS}/sega_saturn/saturn_bios.bin": 1}
+    b = retro_bench(tmp_path, enabled("sega_cd", "sega_saturn"), files)
+    plan = b.step.plan(b.run, b.earlier)
+
+    def lost(command):
+        raise DeviceError("device offline")
+
+    def go(command):
+        b.dev.on("true", lost)
+        lost(command)
+
+    b.dev.on(f"cp {BIOS}/sega_cd/", go)
+    outcomes = b.step.apply(b.run, plan, b.earlier)
+    assert outcomes[-2:] == [
+        Outcome(False, f"retroarch: copying {BIOS}/sega_cd to {SYSTEM}: device offline; 0 files copied"),
+        Outcome(False, f"retroarch: copying {BIOS}/sega_saturn to {SYSTEM}: {NOT_ATTEMPTED}")]
+
+
+def test_a_file_the_plan_did_not_list_is_not_copied(tmp_path):
+    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{BIOS}/sega_cd/bios_CD_U.bin": 1})
+    plan = b.step.plan(b.run, b.earlier)
+    b.dev.remote_files[f"{BIOS}/sega_cd/bios_CD_E.bin"] = b"e"
+    outcomes = b.step.apply(b.run, plan, b.earlier)
+    assert Outcome(False, f"retroarch: copying {BIOS}/sega_cd/bios_CD_E.bin: not in the plan; run plan again") in outcomes
+    assert f"{SYSTEM}/bios_CD_U.bin" in b.dev.remote_files and f"{SYSTEM}/bios_CD_E.bin" not in b.dev.remote_files
+
+
+def test_many_files_already_there_are_compared_a_few_dozen_at_a_time(tmp_path):
+    names = [f"{n}.bin" for n in range(120)]
+    files = {f"{folder}/{name}": b"x" for folder in (f"{BIOS}/nintendo_snes", SYSTEM) for name in names}
+    b = retro_bench(tmp_path, enabled("nintendo_snes"), {**files, f"{SYSTEM}/77.bin": b"y"})
+    plan = b.step.plan(b.run, b.earlier)
+    assert len([c for c in b.dev.commands if c.startswith("cmp ")]) == 3
+    assert [note for note in plan.notes if "same file" in note] == [
+        f"retroarch: {SYSTEM}/77.bin isn't the same file as {BIOS}/nintendo_snes/77.bin; reap leaves it. Delete it to have yours copied"]
`````

- [ ] **Step 3: See them fail**

Run: `uv run --isolated --python 3.13 pytest -q`
Expected: 51 failed, 1845 passed, 1 skipped: no `copy` lines, and no RetroArch warnings.

- [ ] **Step 4: The code**

<!-- diff 4-code -->
`````diff
diff --git a/src/reap/data/apps/retroarch.yaml b/src/reap/data/apps/retroarch.yaml
index c36e35f..8a77bb6 100644
--- a/src/reap/data/apps/retroarch.yaml
+++ b/src/reap/data/apps/retroarch.yaml
@@ -7,6 +7,47 @@ binds:
   file: retroarch.cfg
   encoder: keycode
   slots: {south: [input_player1_a_btn], east: [input_player1_b_btn], west: [input_player1_x_btn], north: [input_player1_y_btn]}
+system_files:  # each need read in the core's source; a core or a system without an entry still gets its files
+  bios:
+    cores:
+      bluemsx:
+        cbs_colecovision:
+          needs: [[{name: Machines/COL - ColecoVision/config.ini}], [{name: Machines/COL - ColecoVision/coleco.rom}]]
+          source: "libretro.c:190-191, :1190-1197 at 75de53a3; the slots in that config.ini"
+          hint: "RetroArch's Online Updater > Core System Files Downloader > blueMSX.zip brings both"
+      fbneo:
+        arcade_finalburnneo: {into: fbneo}
+        snk_neo_geo:
+          needs: [[{name: neogeo.zip}]]
+          source: "libretro/docs library/fbneo.md at 14354bb4; src/burner/libretro/libretro.cpp:972 at 88e7f4a5"
+          into: fbneo
+          beside_rom: true
+      genesis_plus_gx:
+        sega_cd:  # the game's region decides which; reap can't tell which a game wants
+          needs: [[{name: bios_CD_U.bin}, {name: bios_CD_E.bin}, {name: bios_CD_J.bin}]]
+          source: "core/loadrom.c:393-416, :728-734 at 51348f65"
+      mednafen_pce_fast:
+        nec_turbografx_cd:  # the one the core's "CD BIOS" option names unless you change it
+          needs: [[{name: syscard3.pce}]]
+          source: "libretro.c:65, :1172-1181 at 2e08e70f"
+      mesen:
+        nintendo_famicom_disk_system:
+          needs: [[{name: disksys.rom, sizes: [8192]}, {name: FdsBios.bin, sizes: [8192]}]]
+          source: "Core/FdsLoader.cpp:58, :156-162 at db07fcfc"
+      mesen-s:
+        nintendo_super_game_boy:  # without it the games run as plain Game Boy games
+          needs: [[{name: SGB1.sfc, sizes: [262144]}]]
+          source: "Core/BaseCartridge.cpp:628-639, Core/FirmwareHelper.h:116-137 at 9e4fdeb9"
+      mupen64plus_next:
+        nintendo_64: {into: Mupen64plus}
+      neocd:
+        snk_neo_geo_cd: {into: neocd}
+      vice_x64sc:
+        commodore_64: {into: vice}
+      yabasanshiro:
+        sega_saturn:
+          needs: [[{name: saturn_bios.bin}, {name: sega_101.bin}, {name: mpr-17933.bin}]]
+          source: "src/libretro/libretro.c:1074-1096 at 848ad362"
 settings:
   hotkeys.modifier:     {route: file, file: retroarch.cfg, key: input_enable_hotkey_btn, encoder: keycode}
   hotkeys.menu:         {route: file, file: retroarch.cfg, key: input_menu_toggle_btn, encoder: keycode}
diff --git a/src/reap/settings/files.py b/src/reap/settings/files.py
index 8efa012..b1bf7c3 100644
--- a/src/reap/settings/files.py
+++ b/src/reap/settings/files.py
@@ -45,6 +45,17 @@ class FileWork:
         return shown_name(self.place, self.path, self.scoped)
 
 
+@dataclass(frozen=True)
+class Copies:
+    """One system's files to copy into one of an app's folders (writing.md#system-files): `files` holds each file's path
+    under `source`, your folder for the system, its path under `target`, the app's folder, and its size."""
+
+    system: str
+    source: str
+    target: str
+    files: tuple[tuple[str, str, int], ...]
+
+
 @dataclass
 class AppWork:
     """What the step does for one app. `found` maps a place to the folder where its marker, grant or key put it
@@ -54,7 +65,8 @@ class AppWork:
     the folders a place leaves that hold anything (writing.md#moving-files-when-a-folder-changes): `plan` warns about
     them, and `apply --move-files` moves them. `located` maps each place reap located to its folder or file, and
     `moving` each place a key or a pick moves to the folder it moves to: what tells a folder that holds only the
-    moving place from one another place shares. `warnings` are what `plan` warns about the app's system files."""
+    moving place from one another place shares. `copies` are the system files to copy to the app, and
+    `warnings` what `plan` warns about them."""
 
     key: str
     package: str
@@ -71,6 +83,7 @@ class AppWork:
     moves: list[FolderMove] = field(default_factory=list)
     located: dict[str, str] = field(default_factory=dict)
     moving: dict[str, str] = field(default_factory=dict)
+    copies: list[Copies] = field(default_factory=list)
     warnings: list[str] = field(default_factory=list)
 
 
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index 58e140c..fce820f 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -29,7 +29,7 @@ from reap.settings.places import DATA_FOLDER, AppContext, FolderMove, data_place
 from reap.settings.scoped import (
     _no_folder_known, _no_folder_notes, _rom_folders, _runs, _scoped, _system_file_folders,
 )
-from reap.settings.system_files import _system_files
+from reap.settings.system_files import _copy, _count_files, _planned_copies, _system_files
 from reap.settings.wanted import Instruction, KeyChange, Note, Scoped, absolute, app_wanted, arrangement_for
 
 sleep = time.sleep  # every wait; tests replace it
@@ -147,6 +147,9 @@ def _lines(work: AppWork, moving: bool) -> list[str]:
                 f"  {'warning':<16} {work.key:<14} {_count(folder.count)} in {folder.old} won't be seen after the"
                 " change; `reap apply --move-files` moves them"
             )
+    for copies in work.copies:
+        what = f"{_count_files(len(copies.files))} {copies.source} -> {copies.target}"
+        lines.append(f"  {'copy':<16} {work.key:<14} {what}")
     for instruction in work.instructions:
         lines.append(f"  {'pick' if instruction.folder else 'by hand':<16} {work.key:<14} {instruction.text}")
     lines += [f"  {'warning':<16} {work.key:<14} {warning}" for warning in work.warnings]
@@ -208,7 +211,7 @@ class SettingsStep:
             data=SettingsWork(mode_plan, works),
             lines=lines,
             changes=mode_plan.changes
-            or any(work.files or work.instructions or _to_move(work, moving) for work in works),
+            or any(work.files or work.instructions or work.copies or _to_move(work, moving) for work in works),
             failed=bool(problems),
             problems=problems,
             notes=list(dict.fromkeys(notes)),
@@ -231,6 +234,11 @@ class SettingsStep:
         table = self.apps.folders()
         roms = _rom_folders(run.values, effects, table, key, storage)
         yours = absolute(storage, text(effects["folders.system_files"][0]))  # the folder your system files are in
+        whole = absolute(storage, text(effects["folders.roms"][0]))
+
+        def rom_folders(system: str) -> list[str]:  # one you set for the app may be the system's or hold it
+            return [roms[system]] if system in roms else [whole, *([f"{whole}/{table[system]}"] if system in table else [])]
+
         wanted = app_wanted(
             key, mapping, stored, self.settings, effects, arrangement, storage=storage, roms=list(roms.values()),
             system_files=list(_system_file_folders(run.values, key, yours).values()),
@@ -245,7 +253,7 @@ class SettingsStep:
             reads = self._reads(run, app_plan, grants, info, predicted, stored.facts, effects, storage, arrangement)
             pending: dict[str, str] = {}  # a place whose items moved to its new folder, before you pick it
             wanted += _moves(reads, work, recorded, held, pending, self._move_files, roms)
-            wanted += _system_files(run, reads, work, yours)
+            wanted += _system_files(run, reads, work, yours, rom_folders)
             scoped = _scoped(self.apps, self.settings, run, reads, work, wanted, arrangement, storage, pending)
             work.notes += [item.text for item in scoped if isinstance(item, Note)]
             wanted += scoped
@@ -257,7 +265,7 @@ class SettingsStep:
             work.problems += [problem for problem in reads.problems.values() if problem not in work.problems]
         else:  # every setting by hand, so no file per folder: a system's own settings don't reach it
             work.notes += [note.text for note in _no_folder_notes(run.values, self.settings, key)]
-            _system_files(run, None, work, yours)
+            _system_files(run, None, work, yours, rom_folders)
         if work.first_run == "launch":
             work.notes.append(f"{key}: its files appear on its first run; apply opens it once and closes it")
         if work.waits:
@@ -374,7 +382,7 @@ class SettingsStep:
         moving = self._move_files
         todo = [
             app for app in work.apps
-            if app.files or app.instructions or app.found or app.waits or _to_move(app, moving)
+            if app.files or app.instructions or app.found or app.waits or app.copies or _to_move(app, moving)
         ]
         try:
             mode = apply_mode(run.device, work.mode)
@@ -434,11 +442,14 @@ class SettingsStep:
                     held[folder.new] = _waits(folder)
                 else:
                     moves.append(folder)
+        copies, more, gone = _planned_copies(now, planned)
+        unplanned += more
+        outcomes += gone
         outcomes += [Outcome(False, f"{key}: {what}: not in the plan; run plan again") for what in unplanned]
         instructions = [instruction for instruction in now.instructions if instruction.label in labels]
         work = replace(
             now, files=[file for file in now.files if (file.place, file.scoped) in files], instructions=instructions,
-            folders=_folders(instructions),
+            folders=_folders(instructions), copies=copies,
         )
         keyed = _key_folders(work.files)
         first = [folder for folder in moves if folder.by == "key" and folder.new in keyed]  # its key's file is listed
@@ -462,6 +473,11 @@ class SettingsStep:
         else:  # after the files are written, so one in the old folder moves too; before the pick is listed
             moved, lost = _move_folders(run, work, later, close, held)
             outcomes += moved
+        if lost:
+            outcomes += [Outcome(False, f"{key}: copying {c.source} to {c.target}: {NOT_ATTEMPTED}") for c in work.copies]
+        else:
+            copied, lost = _copy(run, work)
+            outcomes += copied
         for instruction in work.instructions:
             if instruction.folder in held:  # not listed, so not recorded: listed again next time
                 outcomes.append(Outcome(False, f"{key}: {instruction.text}: {held[instruction.folder]}"))
diff --git a/src/reap/settings/system_files.py b/src/reap/settings/system_files.py
index 0fab1cb..5c2844f 100644
--- a/src/reap/settings/system_files.py
+++ b/src/reap/settings/system_files.py
@@ -1,23 +1,29 @@
 """Your system files (BIOS, firmware and disk images), and how each reaches the app that needs it
 (docs/topics/writing.md#system-files), for the settings step. They are in `folders.system_files`, a folder for each
-system, and the app's mapping says whose each of its places takes. Some apps only take them from inside the app, which
-is an instruction; and `plan` warns when a system's games won't start for want of one."""
+system, and the app's mapping says whose each of its places takes. A place the app fixes is copied into, never over a
+file already there; some apps only take them from inside the app, which is an instruction; and `plan` warns when a
+system's games won't start for want of one."""
 
 from __future__ import annotations
 
+import posixpath
 import shlex
+from collections.abc import Callable
+from dataclasses import dataclass, field, replace
 
 from reap.appdata import NeededFile, SystemFeed
 from reap.device.adb import DeviceLike
 from reap.errors import DeviceError
-from reap.run import DeviceRun
-from reap.settings.files import AppWork, Reads, _lost
+from reap.install.apply import NOT_ATTEMPTED
+from reap.run import DeviceRun, Outcome
+from reap.settings.files import AppWork, Copies, Reads, _lost
 from reap.settings.moving import _FOUND
-from reap.settings.places import SYSTEM_PURPOSES, picker_refuses, system_files
+from reap.settings.places import PRIMARY, SYSTEM_PURPOSES, picker_refuses, system_files
 from reap.settings.scoped import _runs, _system_file_folders
 from reap.settings.wanted import Instruction, join_and, join_or
 
 _Files = dict[str, int]  # each file's path under a folder, with its size in bytes
+_AT_ONCE = 50  # the pairs of files compared in one command, well under what a command line holds
 
 
 def _tree(dev: DeviceLike, folder: str) -> _Files:
@@ -57,6 +63,16 @@ def _under(files: _Files, folder: str) -> _Files:
     return {inner: size for name, size in files.items() if (inner := _inside(name, folder)) is not None}
 
 
+def _differ(dev: DeviceLike, pairs: list[tuple[str, str]]) -> list[tuple[str, str]]:
+    """The pairs of files on the device whose bytes differ."""
+    got = []
+    for start in range(0, len(pairs), _AT_ONCE):
+        some = pairs[start : start + _AT_ONCE]
+        command = "; ".join(f"cmp -s {shlex.quote(a)} {shlex.quote(b)} || echo {n}" for n, (a, b) in enumerate(some))
+        got += [some[int(line)] for line in dev.shell(command).split()]
+    return got
+
+
 def _unmet(feed: SystemFeed, files: _Files) -> list[tuple[NeededFile, ...]]:
     """The groups of a system's needs that none of `files` meets."""
     return [
@@ -89,10 +105,45 @@ def _lacks(system: str, feed: SystemFeed, unmet: list[tuple[NeededFile, ...]], l
     return f"{system} may not work without {what}: none in {join_or(list(dict.fromkeys(looked)))}{hint}"
 
 
-def _system_files(run: DeviceRun, reads: Reads | None, work: AppWork, root: str) -> list[Instruction]:
+def _count_files(files: int) -> str:
+    return f"{files} file{'' if files == 1 else 's'}"
+
+
+@dataclass
+class _Filling:
+    """A folder of the app's that reap copies into: what it holds, and, for each file reap wants in it, your file, so two
+    systems on one core that share a file (Neo Geo's `neogeo.zip`) copy it once. `same` are the pairs of yours and the
+    app's to compare, `rivals` the pairs of yours that want one place, and `coming` the files that will be in it once
+    `apply` has copied them. Names are looked up in lower case, since Android's shared storage takes `A.bin` and `a.bin`
+    for one file."""
+
+    path: str
+    held: _Files
+    own: bool  # in the app's own storage, where only the app makes folders
+    known: list[NeededFile]  # the files looked for in it, by the stored scan or for a system you've enabled
+    claimed: dict[str, str] = field(default_factory=dict)
+    same: list[tuple[str, str]] = field(default_factory=list)
+    rivals: list[tuple[str, str]] = field(default_factory=list)
+    coming: _Files = field(default_factory=dict)
+    folders: dict[str, bool] = field(default_factory=dict)
+
+    def __post_init__(self) -> None:
+        self.names = {name.casefold(): name for name in self.held}
+
+    def has(self, dev: DeviceLike, folder: str) -> bool:
+        """Whether it, or a folder in it, is there, asked once."""
+        if folder not in self.folders:
+            self.folders[folder] = dev.exists(folder)
+        return self.folders[folder]
+
+
+def _system_files(
+    run: DeviceRun, reads: Reads | None, work: AppWork, root: str, rom_folders: Callable[[str], list[str]]
+) -> list[Instruction]:
     """What the app's system-files places get, for the systems it runs, from your folder `root`: the instructions
-    returned, and warnings and notes in `work`. `reads` is None for an app set by hand, which has no place reap knows."""
-    dev, key, block = run.device, work.key, work.mapping.system_files
+    returned, and copies, warnings and notes in `work`. `reads` is None for an app set by hand, which has no place reap
+    knows. `rom_folders` gives where a system's ROMs may be."""
+    dev, key, block, root = run.device, work.key, work.mapping.system_files, _plain(root)
     if reads is not None:  # each located, needed here or not: a folder that holds one is never moved from
         places = {name: reads.located(name) for name, place in reads.facts.places.items() if place.purpose in SYSTEM_PURPOSES}
         work.found |= {name: each.path for name, each in places.items() if each.path is not None and each.how in _FOUND}
@@ -107,6 +158,8 @@ def _system_files(run: DeviceRun, reads: Reads | None, work: AppWork, root: str)
     if yours is None:
         return []
     got: list[Instruction] = []
+    filling: dict[str, _Filling | None] = {}  # by place; None for one reap can't place or list, whose note says so
+    needs: list[tuple[_Filling, str, SystemFeed, str, set[str]]] = []  # judged last: one system's file can meet another's
     for name, files, system, feed in feeds:
         source = f"{folders[system]}/{feed.from_}" if feed.from_ is not None else folders[system]
         mine = _under(yours, source.removeprefix(f"{root}/"))
@@ -115,9 +168,211 @@ def _system_files(run: DeviceRun, reads: Reads | None, work: AppWork, root: str)
                 work.warnings.append(_lacks(system, feed, unmet, [source]))
         elif files.ask is not None:
             got += _asked(dev, reads, work, name, files.ask, system, feed, source, mine)
+        else:
+            if name not in filling:
+                filling[name] = _filling(dev, reads, work, name, [each for other, _, _, each in feeds if other == name])
+            folder = filling[name]
+            if folder is not None:
+                needs.append((folder, system, feed, source, _copied(dev, work, folder, system, feed, source, mine)))
+    for folder, system, feed, source, supplied in needs:
+        _still_needs(dev, work, folder, system, feed, source, supplied, rom_folders(system))
+    for each in [each for each in filling.values() if each is not None]:
+        for mine, theirs in _differ(dev, each.same):
+            work.notes.append(f"{key}: {theirs} isn't the same file as {mine}; reap leaves it. Delete it to have yours copied")
+        for used, other in _differ(dev, each.rivals):
+            work.notes.append(f"{key}: {used} and {other} go to one place and aren't the same file; reap uses the first")
     return got
 
 
+def _looked_for(reads: Reads, name: str) -> list[NeededFile]:
+    """The files the app looks for in a place, by its stored scan's `holds`."""
+    return [NeededFile(file.name, file.sizes or ()) for file in reads.facts.places[name].holds or ()]
+
+
+def _own(path: str) -> bool:
+    """Whether a folder is in an app's own storage. adb can put a file there that the app reads, but the app may not be
+    able to write in a folder adb made, and an app can keep its saves in the same one (Flycast's `data`). On any volume,
+    by any name for it: RetroArch's key can name a card's, or one under `/sdcard`."""
+    return "/android/data/" in f"{path}/".casefold()
+
+
+def _plain(folder: str) -> str:
+    """A folder as reap writes it, so two names for one are equal: a key can say `/sdcard`, or end in a slash."""
+    folder = folder.rstrip("/")
+    return PRIMARY + folder.removeprefix("/sdcard") if f"{folder}/".startswith("/sdcard/") else folder
+
+
+def _unread(reads: Reads, file: str) -> bool:
+    """Whether a settings file is there and reap can't read it, which `plan` lists as a problem."""
+    path = reads.located(file).path
+    return path is not None and reads.document(file) is None and reads.exists(path)
+
+
+def _filling(dev: DeviceLike, reads: Reads, work: AppWork, name: str, feeds: list[SystemFeed]) -> _Filling | None:
+    """The app's folder for a place, and what the enabled systems it's for look for in it; None, with a note, when reap
+    can't tell where it is (the file whose key names it can't be read, say) or can't list it."""
+    located, movers = reads.located(name), reads.facts.places[name].moved_by
+    if located.note is not None:
+        work.notes.append(located.note)
+    if located.path is None or any(mover.by == "key" and _unread(reads, mover.file) for mover in movers):
+        work.notes.append(f"{work.key}: reap can't tell where its {name} folder is, so no system files are copied to it")
+        return None
+    path = _plain(located.path)
+    held = _held(dev, work, path)
+    if held is None:
+        return None
+    needed = [item for feed in feeds for group in feed.needs for item in group]
+    return _Filling(path, held, _own(path), [*_looked_for(reads, name), *needed])
+
+
+def _copied(
+    dev: DeviceLike, work: AppWork, folder: _Filling, system: str, feed: SystemFeed, source: str, mine: _Files
+) -> set[str]:
+    """A place reap copies into (writing.md#system-files): each of your files it doesn't hold goes in `work.copies`,
+    under the feed's `into` where it has one, which a file already under a folder of that name isn't put in twice. A
+    file of a size that no enabled system takes isn't copied, since it would then keep a good one out; nor is one that would
+    need a folder made in the app's own storage. Returns the names of what you supplied, as the emulator looks for them."""
+    place, into = folder.path, feed.into
+    if place.casefold() == source.casefold():  # the app looks in your folder itself
+        if into is not None and mine and not _under(mine, into) and (not feed.needs or _unmet(feed, mine)):
+            work.notes.append(f"{work.key}: {system}'s core looks in {place}/{into}, inside your own folder; move its files there")
+        return set()
+    if _inside(place, source) is not None:  # the app's folder is in yours: what it holds isn't yours to copy again
+        mine = {name: size for name, size in mine.items() if _inside(f"{source}/{name}", place) is None}
+    supplied: set[str] = set()
+    files: list[tuple[str, str, int]] = []
+    left = 0
+    for name, size in sorted(mine.items()):
+        plain = _inside(name, into) if into is not None else None
+        plain = name if plain is None else plain
+        plain = next((item.name for item in folder.known if item.name.casefold() == plain.casefold()), plain)  # as the app writes it
+        supplied.add(plain)
+        wants = [item for item in folder.known if item.name == plain]
+        if wants and not any(item.fits(size) for item in wants):
+            right = join_or(list(dict.fromkeys(_sizes(item) for item in wants)))
+            work.warnings.append(f"{source}/{name} is {_size(size)}, not {right}: not copied")
+            continue
+        target = f"{into}/{plain}" if into is not None else plain
+        parent = posixpath.dirname(f"{place}/{target}")
+        if folder.own and parent != place and not folder.has(dev, parent):
+            left += 1
+            continue
+        used = folder.claimed.setdefault(target.casefold(), f"{source}/{name}")
+        theirs = folder.names.get(target.casefold())
+        if used != f"{source}/{name}":  # another system's file is the one for this place
+            if theirs is None:
+                folder.rivals.append((used, f"{source}/{name}"))
+        elif theirs is None:
+            files.append((name, target, size))
+            folder.coming[target] = size
+        else:
+            folder.same.append((f"{source}/{name}", f"{place}/{theirs}"))
+    if left:
+        work.notes.append(f"{work.key}: {_count_files(left)} in {source} not copied: only {work.key} makes folders in {place}")
+    if files:
+        work.copies.append(Copies(system, source, place, tuple(files)))
+        if folder.own and not dev.exists(place):
+            work.notes.append(f"{work.key}: its system files are copied once it has made {place}")
+    return supplied
+
+
+def _still_needs(
+    dev: DeviceLike, work: AppWork, folder: _Filling, system: str, feed: SystemFeed, source: str, supplied: set[str],
+    roms: list[str],
+) -> None:
+    """The warning for a system whose needs aren't met by what is in the place, what will be, whichever system it comes
+    with, or, `beside_rom`, a file in its ROM folder. One that a file of yours would have met, had it been copied, says so."""
+    files = {**folder.held, **folder.coming}
+    if feed.into is not None:
+        files |= _under(files, feed.into)
+    unmet = _unmet(feed, files)
+    looked = [source, f"{folder.path}/{feed.into}" if feed.into is not None else folder.path]
+    if feed.beside_rom and unmet:
+        unmet = [group for group in unmet if not any(dev.exists(f"{rom}/{item.name}") for rom in roms for item in group)]
+        looked += roms
+    kept = [group for group in unmet if any(item.named(name) for item in group for name in supplied)]
+    if kept:
+        what = join_and([join_or([_what(item) for item in group]) for group in kept])
+        work.warnings.append(f"{system} may not work without {what}: yours in {source} isn't copied")
+    if missing := [group for group in unmet if group not in kept]:
+        work.warnings.append(_lacks(system, feed, missing, looked))
+
+
+def _planned_copies(now: AppWork, planned: AppWork) -> tuple[list[Copies], list[str], list[Outcome]]:
+    """The copies worked out in `apply`, kept to the files the plan listed; what else there is now, in words; and an
+    outcome for each system whose listed files aren't all to be copied now (a card taken out, a folder reap can't list, a
+    file that has got there since)."""
+
+    def of(work: AppWork) -> set[tuple[str, str, str]]:
+        return {(each.source, each.target, target) for each in work.copies for _name, target, _bytes in each.files}
+
+    listed, wanted = of(planned), of(now)
+    kept, more, gone = [], [], []
+    for each in now.copies:
+        files = tuple(file for file in each.files if (each.source, each.target, file[1]) in listed)
+        more += [f"copying {each.source}/{file[0]}" for file in each.files if file not in files]
+        if files:
+            kept.append(replace(each, files=files))
+    for each in planned.copies:
+        count = sum((each.source, each.target, target) not in wanted for _name, target, _bytes in each.files)
+        if count:
+            why = f"{_count_files(count)} the plan listed can't be copied now, or needn't be; run plan again"
+            gone.append(Outcome(False, f"{now.key}: copying {each.source} to {each.target}: {why}"))
+    return kept, more, gone
+
+
+def _copy(run: DeviceRun, work: AppWork) -> tuple[list[Outcome], bool]:
+    """The copies made (`apply`): each file beside its place as `<file>.reap-tmp`, then renamed onto the name, which
+    nothing has, and all of them looked at again for their sizes. A folder in the app's own storage that isn't there yet
+    waits for the app's first run. A file the device refuses stops that system's. Returns the outcomes, and whether adb
+    lost the device, when the rest aren't attempted."""
+    dev, key = run.device, work.key
+    outcomes: list[Outcome] = []
+    for index, copies in enumerate(work.copies):
+        put: list[tuple[str, int]] = []
+        taken: list[str] = []
+        tmp = None
+        try:
+            if _own(copies.target) and not dev.exists(copies.target):
+                message = f"{key}: {copies.target} isn't there yet; open {key} once and leave it, then run again"
+                outcomes.append(Outcome(True, message, pending=True))
+                continue
+            for name, target, size in copies.files:
+                path = f"{copies.target}/{target}"
+                if dev.exists(path):  # there since reap listed the folder, or a folder of that name: never over it
+                    taken.append(target)
+                    continue
+                if not _own(path):
+                    dev.shell(f"mkdir -p {shlex.quote(posixpath.dirname(path))}")
+                tmp = f"{path}.reap-tmp"
+                dev.shell(f"cp {shlex.quote(f'{copies.source}/{name}')} {shlex.quote(tmp)}")
+                dev.shell(f"mv {shlex.quote(tmp)} {shlex.quote(path)}")
+                put.append((target, size))
+                tmp = None
+            there = {name.casefold(): size for name, size in _tree(dev, copies.target).items()}
+            wrong = next((target for target, size in put if there.get(target.casefold()) != size), None)
+        except DeviceError as exc:
+            done = _count_files(len(put))
+            outcomes.append(Outcome(False, f"{key}: copying {copies.source} to {copies.target}: {exc}; {done} copied"))
+            if _lost(dev):
+                rest = work.copies[index + 1 :]
+                outcomes += [Outcome(False, f"{key}: copying {each.source} to {each.target}: {NOT_ATTEMPTED}") for each in rest]
+                return outcomes, True
+            if tmp is not None:
+                try:
+                    dev.shell(f"rm -f {shlex.quote(tmp)}")
+                except DeviceError:
+                    pass  # left as a .reap-tmp, which the next copy writes over
+            continue
+        if wrong is not None:
+            outcomes.append(Outcome(False, f"{key}: {copies.target}/{wrong} isn't the size of yours after copying"))
+        elif put:
+            outcomes.append(Outcome(True, f"{key}: copied {_count_files(len(put))} from {copies.source} to {copies.target}"))
+        if taken:
+            outcomes.append(Outcome(False, f"{key}: {join_and(taken)} not copied to {copies.target}: already there"))
+    return outcomes, False
+
+
 def _asked(
     dev: DeviceLike, reads: Reads, work: AppWork, name: str, ask: str, system: str, feed: SystemFeed, source: str,
     mine: _Files,
`````

- [ ] **Step 5: See everything pass**

Run at the same time: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: 1896 passed, 1 skipped, on each.

- [ ] **Step 6: Commit**

```bash
git add -A docs src tasks tests
git commit -m "system files: copied where RetroArch's cores look, never over a file already there"
```

### Task 5: An app's own storage before its first run

**Built in `9751865`, then rebuilt in `b9f6023` as the design has it: one first run, before anything is written, for all that waits for it. `_copy` takes no `first_run`.**

Flycast and Dolphin make their folders at their first start. When a copy waits for one and the app's first run needs no taps, `apply` opens the app once, and `plan` names it among the apps it closes. The launch in `_write_files` becomes a function both callers use. Two small things Task 4's second review found are here too: a folder that takes a file's name while `cp` runs, and a set in a folder of yours named as the core's.

**Files:**

- Modify: `docs/architecture.md`
- Modify: `docs/topics/scanning.md`
- Modify: `docs/topics/writing.md`
- Modify: `src/reap/settings/step.py`
- Modify: `src/reap/settings/system_files.py`
- Modify: `tests/fakes.py`
- Modify: `tests/test_settings_system_files.py`

**Interfaces:**
- Consumes: `step._wait_for(dev, paths)`, `step._close`, `step._Closing`; Task 4's `_copy`, `_own`.
- Produces: `step._open_once(dev, package, paths, close) -> None`; `step._to_make(files) -> list[str]`; `_copy(run, work, first_run: Callable[[str], None])`; in the tests, `sega_bench`, a stand-in for Flycast.

- [ ] **Step 1: The docs**

<!-- diff 5-docs -->
`````diff
diff --git a/docs/architecture.md b/docs/architecture.md
index 88adc18..e519f9d 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -113,8 +113,8 @@ pack release ──────fetch──────────────
 | `settings/files.py` | an app's files on the device, a scoped place's by each of its files: `Reads`, each file read and parsed once, with where each place is (and `found`, those it has placed) and whether a path is there; `same`, whether a key holds its wanted value (an absent key as the value below it, its default or the unbound word); `rewrite`, one file with only its managed keys changed, its original kept, pushed beside the old one and copied into it (keeping the app's owner), or a scoped file created, then read back and compared with the bytes pushed; `FileWork`, one file's work, `Copies`, one system's files to copy, `AppWork`, one app's work, which the step, `scoped`, `moving` and `system_files` pass between them, and `shown_name`, a file as `plan` names it | [writing.md](topics/writing.md#the-file-route) |
 | `settings/moving.py` | moving an app's files when a folder changes: `_moves`, each place your folders move, with the key or the instruction that moves it and what it leaves behind, a picked ROM folder once for each system the app runs (`_asked`); `_refusals`, the folders never moved from, since another place of any app uses them, one of your folders (`_yours`) is in them, or they are in or around a ROM folder (`_rom_roots`, `_roms_in`); `_key_folders` and `_keeping`, the keys held back until a folder's items have all moved; `_move_folders`, `--move-files`' moves, never over a file already there | [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
 | `settings/scoped.py` | the files with one per core, content folder or system (`_scoped`, once the app's own files are there): a frontend's emulator for each enabled system (`_frontend`), and the cores' and systems' files of a layered place (`_layered`, `_core_files`, with `_listed` and `_layers` reading the rest of each core's folder); the helpers that work out which files, folders and values from the config and the facts alone, with no device call: `_written`, `_stacked`, `_enabled`, `_runs`, `_system_folders` (the systems an app runs, each with its folder under a given root), `_rom_folders` (the ROM folders an app is asked for), `_system_file_folders` (the folders your system files for them are in), `_cores`, `_below`, `_sets`, `_no_folder_notes`, which a `by_hand` app gets too, `_no_folder_known`, `_with_settings`, `_level_notes` | [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
-| `settings/system_files.py` | your system files and the app that needs them: `_system_files`, for each place the mapping's `system_files` covers, the files to copy (`_copied`, into a `_Filling`, less those a core looks for only beside its games, `_beside_games`; the systems' needs are judged by `_still_needs` once every system's files are known), or the instruction for one only the app can fill (`_asked`), and the warning for a system that needs a file and has none (`_unmet`, `_lacks`); `_tree`, the files in a folder with their sizes, `_differ`, which of some pairs aren't the same, and `_taken`, the notes on your files whose place another has; `apply`'s copies, kept to the plan's (`_planned_copies`) and made (`_copy`), never in a folder made in an app's own storage (`_own`) | [writing.md](topics/writing.md#system-files) |
-| `settings/step.py` | `SettingsStep`: the controller mode, then each wanted app with a mapping (`AppWork`): its build, its access (predicted in `plan`, read in `apply`), its places, its files, its changes by file; `apply` works each app out again, kept to the files, instructions, moves and copies the plan listed, closes the app (or launches it once for a first run, and waits for the files it makes: `_wait_for`), with `--move-files` moves a key's folder before the file and a pick's after it, holding back a key or a pick whose folder didn't all move, writes each file, copies the system files, and lists and records the instructions | [writing.md](topics/writing.md#the-settings-step), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
+| `settings/system_files.py` | your system files and the app that needs them: `_system_files`, for each place the mapping's `system_files` covers, the files to copy (`_copied`, into a `_Filling`, less those a core looks for only beside its games, `_beside_games`; the systems' needs are judged by `_still_needs` once every system's files are known), or the instruction for one only the app can fill (`_asked`), and the warning for a system that needs a file and has none (`_unmet`, `_lacks`); `_tree`, the files in a folder with their sizes, `_differ`, which of some pairs aren't the same, and `_taken`, the notes on your files whose place another has; `apply`'s copies, kept to the plan's (`_planned_copies`) and made (`_copy`, which has the step open an app whose first run makes the folder), never in a folder made in an app's own storage (`_own`) | [writing.md](topics/writing.md#system-files) |
+| `settings/step.py` | `SettingsStep`: the controller mode, then each wanted app with a mapping (`AppWork`): its build, its access (predicted in `plan`, read in `apply`), its places, its files, its changes by file; `apply` works each app out again, kept to the files, instructions, moves and copies the plan listed, closes the app (or launches it once for a first run, and waits for the files and folders it makes: `_open_once`, `_wait_for`), with `--move-files` moves a key's folder before the file and a pick's after it, holding back a key or a pick whose folder didn't all move, writes each file, copies the system files, and lists and records the instructions | [writing.md](topics/writing.md#the-settings-step), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
 | `pipeline.py` | `default_steps` (the only place the step order lives), `plan_device`, `apply_device`, printing | [Steps](#steps) |
 | `commands/` | `common` (loading config, choosing devices), `devices`, `config_show`, `doctor`, `plan_apply`, `pack` | [cli.md](topics/cli.md) |
 | `cli.py`, `__main__.py` | parsing, dispatch, turning a `ReapError` into exit code 1 | [cli.md](topics/cli.md) |
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index a187dcd..fb8b5f7 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -363,7 +363,7 @@ A system's entry in `system_files`, all of it optional; `{}` is a system that st
 | `hint` | where else to get what's needed, added to the warning |
 | `from`, `into` | the subfolder of your folder for the system the files are in; the subfolder of the place they go in |
 | `beside_rom` | `true` where the file also works in the system's ROM folder; then every file in `needs` has a plain name, with no pattern and no `/` |
-| `only_beside_rom` | the files the core looks for only in the system's ROM folder, such as MAME 2003-Plus's `*.zip`: a list of at least one name, which may be a pattern, with no `/`. One at the top of your folder for the system is never copied, and `plan` says where it goes |
+| `only_beside_rom` | the files the core looks for only in the system's ROM folder, such as MAME 2003-Plus's `*.zip`: a list of at least one name, which may be a pattern, with no `/`. One at the top of your folder for the system, or of a folder in it named as `into`, is never copied, and `plan` says where it goes |
 
 RetroArch's lists its cores; one of them, and DuckStation's, which has no public Android source to read:
 
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
index 9586e62..35c4e56 100644
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -212,7 +212,8 @@ For one of an app's own files that isn't there, `plan` lists every managed key a
 What `apply` does follows the mapping's `first_run.asks`:
 
 - **The first run needs no taps:** `apply` launches the app once, before it writes any of that app's
-  files, and looks once a second for the files it will write, for up to 30 seconds: Dolphin copies thousands of files
+  files (or, with none to write, before it copies [system files](#system-files) to a folder that isn't there), and looks once
+  a second for what it's waiting for, for up to 30 seconds: Dolphin copies thousands of files
   before it makes its settings, while RetroArch makes `retroarch.cfg` as it starts. It then closes the app ([Closing an
   app](#closing-an-app)) and checks for each file again, since an app may write one only as it closes, at the cost of
   the full 30 seconds. `plan` notes that it will. If a file still isn't there, the outcome is pending and asks you to
@@ -681,7 +682,9 @@ without ([scanning.md](scanning.md#appyaml-the-mapping)). Hidden files are passe
 - **In an app's own storage** (`Android/data/<package>`, on any volume), only the app makes folders: it may not be able to write in one adb
   made, and Flycast keeps its saves in its BIOS folder. A file that would need a folder made is left out, with a note for each
   such folder: `1 file in <yours> not copied: it goes in <folder>, which isn't there, and only <app> makes folders in its own
-  storage`. When the app's folder itself isn't there yet, the outcome is pending: `open <app> once and leave it, then run again`.
+  storage`. When the app's folder itself isn't there yet, `apply` opens the app once for it, where its first run needs no taps
+  ([Files that don't exist yet](#files-that-dont-exist-yet)); otherwise, or when the folder still isn't there, the outcome is
+  pending: `open <app> once and leave it, then run again`.
 - **An app that only takes them from inside the app** (`ask` in its mapping) gets an instruction, `pick <your folder>
   <where>`, once your folder holds, at its top, what the system needs and the app's folder doesn't have. reap sees the
   app's folder, so the instruction is listed on every run until all that's needed is in there, and not at all when it is
`````

- [ ] **Step 2: The tests**

<!-- diff 5-tests -->
`````diff
diff --git a/tests/fakes.py b/tests/fakes.py
index f29afc8..a08f505 100644
--- a/tests/fakes.py
+++ b/tests/fakes.py
@@ -79,7 +79,7 @@ class FakeDevice:
         if command.startswith("dumpsys package "):
             package = command.split()[-1]
             return self.dumpsys.get(package, f"Unable to find package: {package}\n")
-        if command.startswith(("mkdir -p ", "cp ", "rm -f ", "ls -A1 ", "mv ")):
+        if command.startswith(("mkdir -p ", "cp ", "rm -f ", "ls -A1 ", "mv ", "if [ ! -e ")):
             words, _, then = command.partition(" && ")
             said = [self._on_files(shlex.split(each)) for each in (words, then) if each]
             if None not in said:
@@ -126,6 +126,8 @@ class FakeDevice:
                 self.remote_dirs.discard(path)
                 self.remote_dirs.add(target + path[len(source) :])
             return ""
+        if words[:4] == ["if", "[", "!", "-e"] and words[5:7] == ["];", "then"] and words[-1] == "fi":
+            return "" if self.exists(words[4]) else self._on_files([*words[7:-2], words[-2].removesuffix(";")])
         if words[:3] == ["if", "[", "-e"] and words[4:7] == ["];", "then", "echo"] and words[8:] == ["fi"]:
             return f"{words[7].removesuffix(';')}\n" if self.exists(words[3]) else ""
         return None
diff --git a/tests/test_settings_system_files.py b/tests/test_settings_system_files.py
index 71746c9..22a521c 100644
--- a/tests/test_settings_system_files.py
+++ b/tests/test_settings_system_files.py
@@ -5,7 +5,7 @@ import shutil
 
 import pytest
 
-from reap.appdata import Alternative, Apps, Build, Facts, Mover, Place, Source, StoredScan, data_dir, save_stored
+from reap.appdata import Alternative, Apps, BiosFile, Build, Facts, Mover, Place, Source, StoredScan, data_dir, save_stored
 from reap.errors import DeviceError
 from reap.install.apply import NOT_ATTEMPTED
 from reap.run import Outcome
@@ -636,11 +636,6 @@ def test_in_an_apps_own_storage_reap_makes_no_folder(tmp_path):
     assert f"retroarch: 1 file in {BIOS}/sega_cd not copied: it goes in {own}/sub, {alone}" in plan.notes
     b.step.apply(b.run, plan, b.earlier)
     assert f"{own}/bios_CD_U.bin" in b.dev.remote_files and not any(own in c for c in b.dev.commands if c.startswith("mkdir"))
-    b = retro_bench(tmp_path / "fresh", enabled("sega_cd"), files, granted=())  # it hasn't made the folder yet
-    plan = b.step.plan(b.run, b.earlier)
-    assert f"retroarch: its system files are copied once it has made {own}" in plan.notes
-    waits = Outcome(True, f"retroarch: {own} isn't there yet; open retroarch once and leave it, then run again", pending=True)
-    assert waits in b.step.apply(b.run, plan, b.earlier) and f"{own}/bios_CD_U.bin" not in b.dev.remote_files
 
 
 def test_a_copy_the_device_refuses_leaves_no_half_file_and_the_next_system_goes_on(tmp_path):
@@ -679,12 +674,13 @@ def test_a_copy_that_comes_out_another_size_never_gets_the_name_and_the_others_g
     assert of(plan, "copy", "warning") == [copied(cd, SYSTEM, 1)] and about_files(plan) == []  # listed again, nothing to delete
 
 
-def test_a_file_that_gets_the_name_while_yours_is_copied_is_not_written_over(tmp_path):
+@pytest.mark.parametrize("theirs", ["bios_CD_E.bin", "bios_CD_E.bin/inside.bin"])  # a file, or a folder of that name
+def test_what_gets_the_name_while_yours_is_copied_is_left_alone(tmp_path, theirs):
     cd = f"{BIOS}/sega_cd"
     b = retro_bench(tmp_path, enabled("sega_cd"), {f"{cd}/bios_CD_E.bin": 9, f"{cd}/bios_CD_U.bin": 9})
 
     def meanwhile(command):
-        b.dev.remote_files.update({f"{SYSTEM}/bios_CD_E.bin.reap-tmp": bytes(9), f"{SYSTEM}/bios_CD_E.bin": b"theirs"})
+        b.dev.remote_files.update({f"{SYSTEM}/bios_CD_E.bin.reap-tmp": bytes(9), f"{SYSTEM}/{theirs}": b"theirs"})
         return "9\n"
 
     b.dev.on(f"cp {cd}/bios_CD_E.bin", meanwhile)
@@ -692,7 +688,7 @@ def test_a_file_that_gets_the_name_while_yours_is_copied_is_not_written_over(tmp
     assert outcomes[-2:] == [
         Outcome(True, f"retroarch: copied 1 file from {cd} to {SYSTEM}"),
         Outcome(False, f"retroarch: bios_CD_E.bin not copied to {SYSTEM}: already there")]
-    assert b.dev.remote_files[f"{SYSTEM}/bios_CD_E.bin"] == b"theirs"
+    assert b.dev.remote_files[f"{SYSTEM}/{theirs}"] == b"theirs"
     assert not any(path.endswith(".reap-tmp") for path in b.dev.remote_files)
 
 
@@ -849,6 +845,14 @@ def test_the_rom_folder_you_set_for_the_app_is_the_one_named(tmp_path):
     assert about_files(b.step.plan(b.run, b.earlier)) == []
 
 
+def test_a_set_in_a_folder_named_as_the_cores_goes_beside_its_games_too(tmp_path):
+    b = retro_bench(tmp_path, enabled("arcade_mame2003plus"), {f"{MAME}/mame2003-plus/neogeo.zip": 3})
+    plan = b.step.plan(b.run, b.earlier)
+    assert about_files(plan) == [beside_games("1 file", "it")] and not of(plan, "copy")
+    b.dev.remote_files[f"{ARCADE}/neogeo.zip"] = bytes(3)
+    assert about_files(b.step.plan(b.run, b.earlier)) == []
+
+
 # Runs where the copies meet the rest of the step.
 
 
@@ -928,3 +932,112 @@ def test_each_folder_only_the_app_makes_is_a_note(tmp_path):
     assert sorted(about_files(b.step.plan(b.run, b.earlier))) == [
         f"retroarch: 1 file in {BIOS}/sega_cd not copied: it goes in {own}/sub/deep, {alone}",
         f"retroarch: 2 files in {BIOS}/sega_cd not copied: they go in {own}/sub, {alone}"]
+
+
+# An app's own storage, where its first run makes the folder: a stand-in for Flycast, whose two systems share one.
+
+DATA = f"{STORAGE}/Android/data/org.example.flycast/files/data"
+SEGA = enabled("sega_dreamcast", "sega_naomi")
+SEGA_FILES = {f"{BIOS}/sega_dreamcast/dc_boot.bin": 2 * MIB, f"{BIOS}/sega_dreamcast/dc/junk.bin": 1, f"{BIOS}/sega_naomi/naomi.zip": 1}
+FEEDS = """system_files:
+  bios:
+    systems:
+      sega_dreamcast: {}
+      sega_naomi: {needs: [[{name: naomi.zip}, {name: naomi.7z}]], source: "naomi_cart.cpp:193", beside_rom: true}
+"""
+
+
+def sega_bench(tmp_path, files=SEGA_FILES, opened=None, **kwargs):
+    """`opened` is what the app's first run does to the device's files and folders."""
+    holds = (BiosFile("dc_boot.bin", (2 * MIB,)), BiosFile("naomi.zip"))
+    bios = Place("folder", purpose="bios", at=(Alternative("app_external", "data"),), moved_by=(Mover("picker", kept="grant"),), holds=holds)
+    b = system_bench(tmp_path, "flycast", {"bios": bios}, FEEDS, SEGA, files, **kwargs)
+    b.opens = []
+
+    def launch(command):
+        b.opens.append(command)
+        if opened is not None:
+            opened(b.dev)
+        return ""
+
+    b.dev.on("monkey -p org.example.flycast ", launch)
+    return b
+
+
+def test_a_first_run_that_needs_no_taps_makes_the_folder_and_both_systems_are_copied(tmp_path):
+    b = sega_bench(tmp_path, opened=lambda dev: dev.remote_dirs.add(DATA))
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "copy", "warning") == [copied(f"{BIOS}/sega_dreamcast", DATA, 1, "flycast"), copied(f"{BIOS}/sega_naomi", DATA, 1, "flycast")]
+    assert plan.changes  # copies alone are a change
+    assert plan.lines[-1] == "  warning          writing settings closes flycast: save any game in progress first"  # it's opened and closed
+    assert "flycast: its files appear on its first run; apply opens it once and closes it" in plan.notes
+    assert f"flycast: 1 file in {BIOS}/sega_dreamcast not copied: it goes in {DATA}/dc, which isn't there, and only flycast makes folders in its own storage" in plan.notes
+    outcomes = b.step.apply(b.run, plan, b.earlier)
+    assert all(outcome.ok and not outcome.pending for outcome in outcomes) and len(b.opens) == 1
+    assert {f"{DATA}/dc_boot.bin", f"{DATA}/naomi.zip"} == {path for path in b.dev.remote_files if path.startswith(DATA)}
+    assert "am force-stop org.example.flycast" in b.dev.commands and not any(c.startswith("mkdir") for c in b.dev.commands)
+    assert not b.step.plan(b.run, b.earlier).changes
+
+
+def test_an_app_that_does_not_make_the_folder_is_opened_once_and_you_are_asked(tmp_path):
+    b = sega_bench(tmp_path)
+    outcomes = b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
+    waits = Outcome(True, f"flycast: {DATA} isn't there yet; open flycast once and leave it, then run again", pending=True)
+    assert outcomes == [waits, waits] and len(b.opens) == 1
+
+
+def test_a_first_run_that_needs_you_is_not_opened(tmp_path):
+    b = sega_bench(tmp_path, first_run="tap")
+    plan = b.step.plan(b.run, b.earlier)
+    assert f"flycast: its system files are copied once it has made {DATA}" in plan.notes
+    assert b.step.apply(b.run, plan, b.earlier)[0].pending and b.opens == []
+
+
+def test_an_app_opened_for_its_settings_files_is_not_opened_again_for_the_folder(tmp_path):
+    """RetroArch without its storage permission: its retroarch.cfg and its system folder are both still to come."""
+    own = f"{STORAGE}/Android/data/{RETROARCH}/files/system"
+    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{BIOS}/sega_cd/bios_CD_U.bin": 1}, granted=())
+    del b.dev.remote_files[CFG_PATH]
+    opens = []
+
+    def launch(command):
+        opens.append(command)
+        b.dev.remote_files[CFG_PATH] = CFG
+        return ""
+
+    b.dev.on(f"monkey -p {RETROARCH} ", launch)
+    outcomes = b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
+    assert len(opens) == 1
+    assert Outcome(True, f"retroarch: {own} isn't there yet; open retroarch once and leave it, then run again", pending=True) in outcomes
+
+
+def test_an_app_installed_in_this_run_is_planned_before_it_has_any_folder(tmp_path):
+    plan = (b := sega_bench(tmp_path, outcome="install")).step.plan(b.run, b.earlier)
+    assert len(of(plan, "copy")) == 2 and of(plan, "warning") == []
+
+
+def test_a_folder_you_picked_in_the_app_is_not_where_reap_copies(tmp_path):  # Flycast looks in its list first, then in its own
+    b = sega_bench(tmp_path, {**SEGA_FILES, f"{DATA}/emu": 1})
+    b.dev.grant_table = f"  * UID 10160 holds:\n    UriPermission{{1a2b {TREE}primary%3ABIOS [user 0]}}\n"
+    assert {line.split(" -> ")[1] for line in of(b.step.plan(b.run, b.earlier), "copy")} == {DATA}
+
+
+def test_a_size_the_apps_stored_scan_says_it_refuses_is_not_copied(tmp_path):
+    b = sega_bench(tmp_path, {**SEGA_FILES, f"{BIOS}/sega_dreamcast/dc_boot.bin": MIB, f"{DATA}/emu": 1})
+    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [
+        copied(f"{BIOS}/sega_naomi", DATA, 1, "flycast"),
+        warned("flycast", f"{BIOS}/sega_dreamcast/dc_boot.bin is 1 MiB, not 2 MiB: not copied")]
+
+
+def test_a_place_with_no_needs_is_silent_when_you_supplied_nothing(tmp_path):
+    """Dolphin: a folder for each region, none of them needed, so its scan can't say they're optional."""
+    places = {f"bios_{region.lower()}": Place("folder", purpose="bios", at=(Alternative("app_external", f"GC/{region}"),)) for region in ("USA", "EUR", "JAP")}
+    block = "system_files:\n" + "".join(f"  {name}: {{systems: {{nintendo_gamecube: {{from: {name[5:].upper()}}}}}}}\n" for name in places)
+    b = system_bench(tmp_path, "dolphin", places, block, enabled("nintendo_gamecube"))
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "copy", "warning") == [] and not plan.changes and not any("system files" in note for note in plan.notes)
+    gc = f"{STORAGE}/Android/data/org.example.dolphin/files/GC"
+    b.dev.remote_dirs.update({f"{gc}/{region}" for region in ("USA", "EUR", "JAP")})
+    b.dev.remote_files.update({f"{BIOS}/nintendo_gamecube/{region}/IPL.bin": region.encode() for region in ("USA", "JAP")})
+    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
+    assert (b.dev.remote_files[f"{gc}/USA/IPL.bin"], b.dev.remote_files[f"{gc}/JAP/IPL.bin"]) == (b"USA", b"JAP")
`````

- [ ] **Step 3: See them fail**

Run: `uv run --isolated --python 3.13 pytest -q`
Expected: 4 failed, 1933 passed, 1 skipped: the app is never opened, a folder that takes a file's name takes the copy in, and a MAME 2003-Plus set in a `mame2003-plus` folder is copied.

- [ ] **Step 4: The code**

<!-- diff 5-code -->
`````diff
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index fce820f..4f8ada1 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -106,6 +106,24 @@ class _Closing:
             self.done = True
 
 
+def _open_once(dev: DeviceLike, package: str, paths: list[str], close: _Closing) -> None:
+    """An app's first run, one that needs no taps: opened, then closed once `paths`, the files and folders it makes that
+    reap wants, are there or it has had long enough. Which of them came is for the caller to look for."""
+    dev.shell(f"monkey -p {shlex.quote(package)} -c android.intent.category.LAUNCHER 1")
+    try:
+        _wait_for(dev, paths)
+    except DeviceError:  # one look refused: the app is still closed, and each file looked for again
+        if _lost(dev):
+            raise
+    _close(dev, package)
+    close.done = True
+
+
+def _to_make(files: list[FileWork]) -> list[str]:
+    """The app's own files that aren't there, which only its first run makes."""
+    return [file.path for file in files if not file.present and file.scoped is None]
+
+
 def _folders(instructions: list[Instruction]) -> list[str]:
     """The folders to make before the instructions are listed, each once."""
     return list(dict.fromkeys(instruction.folder for instruction in instructions if instruction.folder))
@@ -118,10 +136,10 @@ def _to_move(work: AppWork, moving: bool) -> bool:
 
 def _closes(work: AppWork, moving: bool) -> bool:
     """Whether apply closes the app: to write a file that's there or a scoped file (created when it isn't), after the
-    first run it launches, or, `moving` (--move-files), to move its files. A file waiting for a first run that needs
-    you closes nothing."""
+    first run it launches for a file or a folder it makes, or, `moving` (--move-files), to move its files. A file
+    waiting for a first run that needs you closes nothing."""
     writes = any(file.present or file.scoped is not None for file in work.files)
-    writes = writes or (bool(work.files) and work.first_run == "launch")
+    writes = writes or (bool(work.files or work.copies) and work.first_run == "launch")
     return writes or _to_move(work, moving)
 
 
@@ -476,7 +494,15 @@ class SettingsStep:
         if lost:
             outcomes += [Outcome(False, f"{key}: copying {c.source} to {c.target}: {NOT_ATTEMPTED}") for c in work.copies]
         else:
-            copied, lost = _copy(run, work)
+            to_open = work.first_run == "launch" and not _to_make(work.files)  # else it was opened for its files
+
+            def first_run(folder: str) -> None:
+                nonlocal to_open
+                if to_open:
+                    to_open = False  # once, even when it fails
+                    _open_once(run.device, work.package, [folder], close)
+
+            copied, lost = _copy(run, work, first_run)
             outcomes += copied
         for instruction in work.instructions:
             if instruction.folder in held:  # not listed, so not recorded: listed again next time
@@ -499,21 +525,14 @@ class SettingsStep:
         (`_wait_for`). A DeviceError fails that file; when adb has lost the device, the app's other files aren't
         attempted."""
         dev, key, package = run.device, work.key, work.package
-        missing = [file.path for file in work.files if not file.present and file.scoped is None]
+        missing = _to_make(work.files)
         launch = work.first_run == "launch" and bool(missing)
         outcomes: list[Outcome] = []
         for index, file in enumerate(work.files):
             try:
                 if launch:
                     launch = False  # once, even when it fails
-                    dev.shell(f"monkey -p {shlex.quote(package)} -c android.intent.category.LAUNCHER 1")
-                    try:
-                        _wait_for(dev, missing)
-                    except DeviceError:  # one look refused: the app is still closed, and each file looked for again
-                        if _lost(dev):
-                            raise
-                    _close(dev, package)
-                    close.done = True
+                    _open_once(dev, package, missing, close)
                 if file.scoped is not None and not file.present:  # created: rewrite starts it empty
                     dev.shell(f"mkdir -p {shlex.quote(posixpath.dirname(file.path))}")
                 elif not file.present and not (work.first_run == "launch" and dev.exists(file.path)):
diff --git a/src/reap/settings/system_files.py b/src/reap/settings/system_files.py
index 8e984a5..6cd6a7c 100644
--- a/src/reap/settings/system_files.py
+++ b/src/reap/settings/system_files.py
@@ -262,11 +262,12 @@ def _empty(source: str, name: str) -> str:
 def _beside_games(
     dev: DeviceLike, work: AppWork, system: str, feed: SystemFeed, source: str, mine: _Files, roms: list[str]
 ) -> _Files:
-    """Your files less those the core looks for only beside its games (`only_beside_rom`), with a note while any of those
-    isn't in one of the system's ROM folders, `roms`."""
+    """Your files less those the core looks for only beside its games (`only_beside_rom`), at the top of your folder or of
+    one in it named as the feed's `into`, with a note while any of those isn't in one of the system's ROM folders, `roms`."""
     only = [NeededFile(name) for name in feed.only_beside_rom or ()]
-    beside = [name for name, size in mine.items() if any(item.named(name) and item.fits(size) for item in only)]
-    if missing := sum(not any(dev.exists(f"{rom}/{name}") for rom in roms) for name in beside):
+    plain = {name: _inside(name, feed.into) or name if feed.into is not None else name for name in mine}
+    beside = [name for name, size in mine.items() if any(item.named(plain[name]) and item.fits(size) for item in only)]
+    if missing := sum(not any(dev.exists(f"{rom}/{plain[name]}") for rom in roms) for name in beside):
         them = "it" if missing == 1 else "them"
         work.notes.append(f"{work.key}: {_count_files(missing)} in {source} not copied: {system} looks for {them} only beside its"
                           f" games; put {them} in {roms[0]}")
@@ -324,8 +325,12 @@ def _copied(
                           f" {work.key} makes folders in its own storage")
     if files:
         work.copies.append(Copies(system, source, place, tuple(files)))
-        if folder.own and not dev.exists(place):
-            work.notes.append(f"{work.key}: its system files are copied once it has made {place}")
+        if folder.own and not folder.has(dev, place):
+            first = work.mapping.first_run
+            if first is not None and first.asks == "nothing":
+                work.first_run = work.first_run or "launch"
+            else:
+                work.notes.append(f"{work.key}: its system files are copied once it has made {place}")
     return supplied
 
 
@@ -374,10 +379,11 @@ def _planned_copies(now: AppWork, planned: AppWork) -> tuple[list[Copies], list[
     return kept, more, gone
 
 
-def _copy(run: DeviceRun, work: AppWork) -> tuple[list[Outcome], bool]:
+def _copy(run: DeviceRun, work: AppWork, first_run: Callable[[str], None]) -> tuple[list[Outcome], bool]:
     """The copies made (`apply`): each file beside its place as `<file>.reap-tmp`, which gets the name once its size is
-    right, and only while nothing has it. A folder in the app's own storage that isn't there yet waits for the app's first
-    run. A file the device refuses stops that system's. Returns the outcomes, and whether adb lost the device, when the
+    right, and only while nothing has it. A folder in the app's own storage that isn't there yet is made by the app's
+    first run: `first_run(folder)` opens the app for it, where that needs no taps, and otherwise you do. A file the device
+    refuses stops that system's. Returns the outcomes, and whether adb lost the device, when the
     rest aren't attempted."""
     dev, key = run.device, work.key
     outcomes: list[Outcome] = []
@@ -389,6 +395,8 @@ def _copy(run: DeviceRun, work: AppWork) -> tuple[list[Outcome], bool]:
         refused: DeviceError | None = None
         tmp = None
         try:
+            if _own(copies.target) and not dev.exists(copies.target):
+                first_run(copies.target)
             if _own(copies.target) and not dev.exists(copies.target):
                 message = f"{key}: {copies.target} isn't there yet; open {key} once and leave it, then run again"
                 outcomes.append(Outcome(True, message, pending=True))
@@ -403,12 +411,12 @@ def _copy(run: DeviceRun, work: AppWork) -> tuple[list[Outcome], bool]:
                     dev.shell(f"mkdir -p {shlex.quote(parent)}")
                     made.add(parent)
                 tmp = f"{path}.reap-tmp"
-                yours, copy = shlex.quote(f"{copies.source}/{name}"), shlex.quote(tmp)
+                yours, copy, free = shlex.quote(f"{copies.source}/{name}"), shlex.quote(tmp), shlex.quote(path)
                 came = dev.shell(f"cp {yours} {copy} && stat -c %s {copy}").strip()
                 if came != str(size):
                     wrong.append(f"{target} not copied to {copies.target}: it came out as {came} bytes, not {size}")
-                elif dev.shell(f"mv -n {copy} {shlex.quote(path)} && if [ -e {copy} ]; then echo kept; fi").strip():
-                    taken.append(target)  # something got the name since the look above
+                elif dev.shell(f"if [ ! -e {free} ]; then mv -n {copy} {free}; fi && if [ -e {copy} ]; then echo kept; fi").strip():
+                    taken.append(target)  # a file or a folder got the name since the look above
                 else:
                     put += 1
                     tmp = None
`````

- [ ] **Step 5: See everything pass**

Run at the same time: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: 1937 passed, 1 skipped, on each.

- [ ] **Step 6: Commit**

```bash
git add -A docs src tasks tests
git commit -m "system files: an app whose first run makes its folder is opened once for it"
```

### Task 6: Dolphin's block, and what Task 5's review left

**Built in `81d95ee`. Then `0b7891b`: where the stored scan lists the files an app looks for (`holds`), only those are copied, and what no folder of its takes is said. What the review found is fixed in `4281977`.**

Dolphin needs none, and its stored scan can't say so. A block with no `needs` keeps it silent until you supply one. Two backlog lines about the old note are done.

Four small corrections to the first run come first, since Dolphin rests on it: the app is opened before its files move, so it's closed once; a launch that adb reports as failed is followed by a close; a folder inside one that a key names isn't waited for; and the note says `folders` when only folders are missing.

**Files:**

- Modify: `docs/topics/writing.md`
- Modify: `src/reap/data/apps/dolphin.yaml`
- Modify: `src/reap/settings/step.py`
- Modify: `src/reap/settings/system_files.py`
- Modify: `tasks/backlog.md`
- Modify: `tests/fakes.py`
- Modify: `tests/test_settings_dolphin.py`
- Modify: `tests/test_settings_step.py`
- Modify: `tests/test_settings_system_files.py`

**Interfaces:**
- Consumes: `SystemFeed.from_` (Task 2); copying (Tasks 4 and 5); `on` in Dolphin's own test file.
- Produces: nothing a later task uses.

- [ ] **Step 1: The backlog**

<!-- diff 6-docs -->
`````diff
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
index 9e329df..49c7cb8 100644
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -211,7 +211,7 @@ writes `settings.xml` on exit, not at first launch (from the earlier project).
 For one of an app's own files that isn't there, `plan` lists every managed key as `(absent) -> <value>`.
 What `apply` does follows the mapping's `first_run.asks`:
 
-- **The first run needs no taps:** `apply` launches the app once, before it writes any of that app's files, for the files
+- **The first run needs no taps:** `apply` launches the app once, before it moves or writes any of that app's files, for the files
   that aren't there and the folders its [system files](#system-files) wait for. It looks once a second for all of them, for up
   to 30 seconds: Dolphin copies thousands of files before it makes its settings, while RetroArch makes `retroarch.cfg` as it
   starts. It then closes the app ([Closing an app](#closing-an-app)) and checks for each again, since an app may make one only
diff --git a/tasks/backlog.md b/tasks/backlog.md
index abc2b98..fd0f6a1 100644
--- a/tasks/backlog.md
+++ b/tasks/backlog.md
@@ -554,8 +554,6 @@ From the Dolphin design, 2026-12-22 (R2 of the GC/PS2 goal):
   `ROMs`, for every app that picks or is set by hand; it changes what melonDS, WatermelonDS and DuckStation say today,
   and gives PPSSPP a pick it lacks.
   (plans/2026-12-22-dolphin-scanner-design.md)
-- 2026-12-22 dolphin design: a stored scan can't say a BIOS file is optional, and Dolphin's `IPL.bin` is; it matters
-  once system files are placed. (tasks/2026-12-22-dolphin-research.md, section G)
 - 2026-12-22 dolphin design: Dolphin matches section and key names without case, reap's `ini` handler exactly; it
   matters only for a file edited by hand. (src/reap/settings/formats.py, `_Ini`)
 - 2026-12-22 dolphin design: Wii has no binds; `WiimoteNew.ini`'s mappings aren't scanned, for a plan that takes Wii.
@@ -579,9 +577,6 @@ From the Dolphin design, 2026-12-22 (R2 of the GC/PS2 goal):
 - 2026-12-22 dolphin run: a section read whole through `GetSection(Config::System::X, …)` isn't swept; only `SDL.cpp` does
   it, which Android doesn't compile. (src/reap/scan/apps/dolphin.py, `_sweep_infos`)
 - 2026-12-22 dolphin run: `docs/architecture.md`'s row of scanners doesn't name `hakux`, nor its test file.
-- 2026-12-22 dolphin run: every `plan` with Dolphin in it notes that it "expects its system files in" three `GC/` folders,
-  though it needs none. So the optional-BIOS line above is about something a person sees now, not only once system files
-  are placed. (src/reap/settings/, the note for a `bios` place)
 - 2026-12-22 dolphin run: with a Wii system on, `plan` lists the GameCube pad's binds and a `ROMs/wii` pick and doesn't
   say that Wii Remote games have no controls; a note needs step code, or the plan that takes Wii. (docs/topics/writing.md,
   "Controller binds")
`````

- [ ] **Step 2: The tests**

<!-- diff 6-tests -->
`````diff
diff --git a/tests/fakes.py b/tests/fakes.py
index a08f505..a7b3a7d 100644
--- a/tests/fakes.py
+++ b/tests/fakes.py
@@ -31,7 +31,7 @@ class FakeDevice:
     `mkdir -p`, `cp` (no flags: it writes into the file that is there), an `rm -f` of a `.reap-tmp` copy, `ls -A1`
     (each file and folder in the folder, by name), the `find … stat` that lists each file under a folder with its size,
     `cmp -s <a> <b> || echo <n>` for each of some pairs, a `mv` of a file or folder onto a path that isn't there, and a
-    `mv -n`, which moves nothing onto a file that is, which act on `remote_dirs` and `remote_files` as the device would,
+    `mv -n`, which moves nothing onto a file that is, also inside `if [ ! -e <path> ]; then …; fi`, which act on `remote_dirs` and `remote_files` as the device would,
     each alone or followed by `&& stat -c %s <file>` (its size) or `&& if [ -e <path> ]; then echo <word>; fi`, and
     `true`, which answers: the probe a step sends
     after a failed command, to tell a refused command from a lost device (a test that loses the device gives `true` a
diff --git a/tests/test_settings_dolphin.py b/tests/test_settings_dolphin.py
index e841c8d..87cd51f 100644
--- a/tests/test_settings_dolphin.py
+++ b/tests/test_settings_dolphin.py
@@ -121,3 +121,19 @@ def test_a_picked_folder_is_found_anywhere_in_dolphins_list(tmp_path):
 
 def test_every_name_the_encoder_writes_is_one_the_scanner_checks():
     assert DOLPHIN_KEYS and DOLPHIN_KEYS.items() <= dolphin.CONTROL_NAMES.items()
+
+
+def test_your_ipls_are_copied_each_to_its_region_and_nothing_is_said_without_them(tmp_path):
+    b = on(tmp_path)
+    gc, yours = f"{STORAGE}/Android/data/{DOLPHIN}/files/GC", f"{STORAGE}/BIOS/nintendo_gamecube"
+    b.dev.remote_dirs.update(f"{gc}/{region}" for region in ("USA", "EUR", "JAP"))  # its first launch makes them
+
+    def said():
+        plan = b.step.plan(b.run, b.earlier)
+        return [line for line in plan.lines if "BIOS" in line] + [note for note in plan.notes if "system files" in note]
+
+    assert said() == []  # a game starts without one, though the stored scan can't say so
+    b.dev.remote_files.update({f"{yours}/USA/IPL.bin": b"usa", f"{yours}/JAP/IPL.bin": b"jap"})
+    assert said() == [f"  {'copy':<16} {'dolphin':<14} 1 file {yours}/{region} -> {gc}/{region}" for region in ("USA", "JAP")]
+    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
+    assert (b.dev.remote_files[f"{gc}/USA/IPL.bin"], b.dev.remote_files[f"{gc}/JAP/IPL.bin"]) == (b"usa", b"jap") and said() == []
diff --git a/tests/test_settings_step.py b/tests/test_settings_step.py
index 4120425..3ee1e2d 100644
--- a/tests/test_settings_step.py
+++ b/tests/test_settings_step.py
@@ -619,13 +619,6 @@ def test_the_wait_takes_a_folder_as_well_as_files(monkeypatch):
     assert waits == [1]
 
 
-def test_an_app_a_move_closed_is_closed_again_after_its_first_run():
-    close = _Closing(dev := nova_device(), DOLPHIN)
-    close()
-    _open_once(dev, DOLPHIN, [], close)
-    assert [c.split()[0] for c in dev.commands] == ["input", "am", "monkey", "input", "am"] and close.done
-
-
 def test_an_app_whose_install_failed_gets_one_failed_outcome(tmp_path):
     b, plan = installed_this_run(tmp_path, first_run_writes=True)
     del b.dev.packages[RETROARCH]
diff --git a/tests/test_settings_system_files.py b/tests/test_settings_system_files.py
index 4442a5b..28f9c8d 100644
--- a/tests/test_settings_system_files.py
+++ b/tests/test_settings_system_files.py
@@ -6,7 +6,7 @@ from dataclasses import replace
 
 import pytest
 
-from reap.appdata import Alternative, Apps, BiosFile, Build, Facts, Mover, Place, Source, StoredScan, data_dir, save_stored
+from reap.appdata import Alternative, Apps, BiosFile, Build, Facts, Key, Mover, Place, Source, StoredScan, data_dir, save_stored
 from reap.errors import DeviceError
 from reap.install.apply import NOT_ATTEMPTED
 from reap.run import Outcome
@@ -53,14 +53,16 @@ ASK = """system_files:
 """
 
 
-def system_bench(tmp_path, app, places, block, config, files=(), first_run="nothing", outcome="unchanged"):
+def system_bench(tmp_path, app, places, block, config, files=(), first_run="nothing", outcome="unchanged", keys=(),
+                 legacy=False, move_files=False):
     """`app` with `places` and a mapping holding `block`, on scoped storage with the controller mode set, and `files`,
-    each path with its size. `outcome="install"`: planned for install and not on the device yet."""
+    each path with its size. `outcome="install"`: planned for install and not on the device yet. `keys`: those
+    its settings files hold. `legacy`: with the storage permission instead, so it can use a folder of yours."""
     apps_dir = tmp_path / "data" / "apps"
     apps_dir.mkdir(parents=True)
     shutil.copy(data_dir() / "folders.json", apps_dir.parent / "folders.json")
-    package = f"org.example.{app}"
-    facts = Facts(Build(package, None, 34), "1.0", places, None, ())
+    package, sdk, granted = f"org.example.{app}", 28 if legacy else 34, (READ, WRITE) if legacy else ()
+    facts = Facts(Build(package, None, sdk), "1.0", places, None, keys)
     save_stored(apps_dir, StoredScan(app, Source("r", "v1", "c"), facts))
     (apps_dir / f"{app}.yaml").write_text(
         "reviewed: {release: v1, commit: c, version: '1.0'}\n"
@@ -68,10 +70,10 @@ def system_bench(tmp_path, app, places, block, config, files=(), first_run="noth
     dev = nova_device()
     dev.switch = "1"
     if outcome == "unchanged":
-        install(dev, package, 34, "1.0", uid=10160)
+        install(dev, package, sdk, "1.0", granted=granted, uid=10160)
     dev.remote_files.update({path: bytes(size) for path, size in dict(files).items()})
-    step = SettingsStep(apps=Apps(apps_dir))
-    return bench(tmp_path, dev, [planned(tmp_path, app, package, outcome=outcome, target_sdk=34, permissions=())], config=config, step=step)
+    step = SettingsStep(apps=Apps(apps_dir), move_files=move_files)
+    return bench(tmp_path, dev, [planned(tmp_path, app, package, outcome=outcome, target_sdk=sdk, permissions=granted)], config=config, step=step)
 
 
 def ps2_bench(tmp_path, files=(), config=PS2, at=("app_external", "bios"), block=ASK, **kwargs):
@@ -977,7 +979,7 @@ def test_a_first_run_that_needs_no_taps_makes_the_folder_and_both_systems_are_co
     assert of(plan, "copy", "warning") == [copied(f"{BIOS}/sega_dreamcast", DATA, 1, "flycast"), copied(f"{BIOS}/sega_naomi", DATA, 1, "flycast")]
     assert plan.changes  # copies alone are a change
     assert closes(plan) == ["flycast"]  # it's opened and closed
-    assert "flycast: its files appear on its first run; apply opens it once and closes it" in plan.notes
+    assert "flycast: its folders appear on its first run; apply opens it once and closes it" in plan.notes
     assert f"flycast: 1 file in {BIOS}/sega_dreamcast not copied: it goes in {DATA}/dc, which isn't there, and only flycast makes folders in its own storage" in plan.notes
     outcomes = b.step.apply(b.run, plan, b.earlier)
     assert all(outcome.ok and not outcome.pending for outcome in outcomes) and len(b.opens) == 1
@@ -1072,8 +1074,8 @@ def first_run(b, monkeypatch, makes):
 
 
 def did(b, package):
-    """What `apply` did for the app, in order: opened it, closed it, wrote a file of its own, copied one of yours."""
-    names = {f"monkey -p {package} ": "open", f"am force-stop {package}": "close", f"cp {STORAGE}/Android/": "write", f"cp {BIOS}/": "copy"}
+    """What `apply` did for the app, in order: opened it, closed it, moved a file, wrote a file of its own, copied one of yours."""
+    names = {f"monkey -p {package} ": "open", f"am force-stop {package}": "close", f"mv {STORAGE}/Android/": "move", f"cp {STORAGE}/Android/": "write", f"cp {BIOS}/": "copy"}
     return [name for command in b.dev.commands for start, name in names.items() if command.startswith(start)]
 
 
@@ -1127,7 +1129,7 @@ def test_a_launch_the_device_refuses_is_said_once_and_the_rest_goes_on(tmp_path)
     plan = b.step.plan(b.run, b.earlier)
     cfg = "retroarch: retroarch.cfg doesn't exist yet; open retroarch once and leave it, then run again"
     assert b.step.apply(b.run, plan, b.earlier) == [Outcome(False, f"retroarch: {OPENING}"), Outcome(True, cfg, pending=True), SYSTEM_WAITS]
-    assert did(b, RETROARCH) == ["open"]  # nothing to close
+    assert did(b, RETROARCH) == ["open", "close"]  # it may be open all the same
 
 
 @pytest.mark.parametrize("times, said", [(1, []), (2, [Outcome(False, f"flycast: {OPENING}")])])
@@ -1173,3 +1175,35 @@ def test_an_app_is_never_opened_for_a_folder_a_key_names(tmp_path, folder):
         assert b.step.apply(b.run, plan, b.earlier)[-1] == waits and did(b, RETROARCH) == writes
     work = plan.data.apps[0]
     assert step_module._to_make(replace(work, first_run="launch")) == []  # nor waited for, when it's opened for a file
+
+
+FLYCAST = f"{STORAGE}/Android/data/org.example.flycast/files"
+INI = Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "a.ini"),))
+ONE_BIOS = "system_files: {bios: {systems: {sega_dreamcast: {}}}}\n"
+
+
+def test_an_app_is_opened_before_its_files_move_and_is_closed_once(tmp_path, monkeypatch):
+    saves = Mover("key", file="a.ini", key=("Dirs", "Saves"))
+    places = {
+        "a.ini": INI, "bios": Place("folder", purpose="bios", at=(Alternative("app_external", "bios"),)),
+        "saves": Place("folder", purpose="saves", at=(Alternative("app_external", "saves"),), moved_by=(saves,))}
+    files = {f"{FLYCAST}/a.ini": 0, f"{FLYCAST}/saves/game.srm": 1, f"{BIOS}/sega_dreamcast/dc_boot.bin": 1}
+    b = system_bench(
+        tmp_path, "flycast", places, ONE_BIOS, enabled("sega_dreamcast"), files, keys=(Key("a.ini", ("Dirs", "Saves"), "path"),),
+        legacy=True, move_files=True)
+    first_run(b, monkeypatch, {f"{FLYCAST}/bios": 1})
+    outcomes = b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
+    assert all(outcome.ok and not outcome.pending for outcome in outcomes)
+    assert did(b, "org.example.flycast") == ["open", "close", "move", "write", "copy"]
+
+
+def test_an_app_is_never_opened_for_a_folder_inside_one_a_key_names(tmp_path):
+    data = Place("folder", purpose="data", at=(Alternative("app_external"),), moved_by=(Mover("key", file="a.ini", key=("Dirs", "Data")),))
+    places = {"a.ini": INI, "data": data, "bios": Place("folder", purpose="bios", at=(Alternative("data", "bios"),))}
+    card = "/storage/1234-ABCD/Android/data/org.example.flycast/files"  # out
+    b = system_bench(
+        tmp_path, "flycast", places, ONE_BIOS, enabled("sega_dreamcast"), {f"{BIOS}/sega_dreamcast/dc_boot.bin": 1},
+        keys=(Key("a.ini", ("Dirs", "Data"), "path"),))
+    b.dev.remote_files[f"{FLYCAST}/a.ini"] = f"[Dirs]\nData = {card}\n".encode()
+    waits = Outcome(True, f"flycast: {card}/bios isn't there yet; open flycast once and leave it, then run again", pending=True)
+    assert b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier) == [waits] and did(b, "org.example.flycast") == []
`````

- [ ] **Step 3: See them fail**

Run: `uv run --isolated --python 3.13 pytest -q`
Expected: 5 failed, 1945 passed, 1 skipped: `plan` notes where Dolphin expects its system files, and the four corrections.

- [ ] **Step 4: The code**

<!-- diff 6-code -->
`````diff
diff --git a/src/reap/data/apps/dolphin.yaml b/src/reap/data/apps/dolphin.yaml
index 540476c..5300db0 100644
--- a/src/reap/data/apps/dolphin.yaml
+++ b/src/reap/data/apps/dolphin.yaml
@@ -27,4 +27,8 @@ binds:
     right_stick_down: [GCPad1, C-Stick/Down]
     right_stick_left: [GCPad1, C-Stick/Left]
     right_stick_right: [GCPad1, C-Stick/Right]
+system_files:  # none needed: an IPL.bin is for the boot animation, which SkipIPL leaves out by default
+  bios_usa: {systems: {nintendo_gamecube: {from: USA}}}
+  bios_eur: {systems: {nintendo_gamecube: {from: EUR}}}
+  bios_jap: {systems: {nintendo_gamecube: {from: JAP}}}
 settings: {}
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index bea4b13..0e67387 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -117,8 +117,12 @@ def _open_once(dev: DeviceLike, package: str, paths: list[str], close: _Closing)
     """An app's first run, one that needs no taps: opened, then closed once each of `paths` is there or it has had long
     enough. Which of them came is for the caller to look for. A close the device refuses is asked for once more, so an app
     reap opened isn't left running without a word."""
-    dev.shell(f"monkey -p {shlex.quote(package)} -c android.intent.category.LAUNCHER 1")
-    close.done = False  # a move may have closed it before
+    try:
+        dev.shell(f"monkey -p {shlex.quote(package)} -c android.intent.category.LAUNCHER 1")
+    except DeviceError:  # it may be open all the same
+        if not _lost(dev):
+            close()
+        raise
     try:
         _wait_for(dev, paths)
     except DeviceError:  # one look refused: the app is still closed, and each path looked for again
@@ -291,7 +295,8 @@ class SettingsStep:
             work.notes += [note.text for note in _no_folder_notes(run.values, self.settings, key)]
             _system_files(run, None, work, yours, rom_folders)
         if work.first_run == "launch":
-            work.notes.append(f"{key}: its files appear on its first run; apply opens it once and closes it")
+            what = "files" if any(not file.present and file.scoped is None for file in work.files) else "folders"
+            work.notes.append(f"{key}: its {what} appear on its first run; apply opens it once and closes it")
         if work.waits:
             work.notes.append(work.waits)
         work.notes = list(dict.fromkeys(work.notes))
@@ -428,7 +433,7 @@ class SettingsStep:
     ) -> tuple[list[Outcome], bool]:
         """One app: its work again from the device as it is now, which decides the values, kept to the files,
         instructions and, with --move-files, folders to move that the plan listed (you see every change first); then
-        its folders made, a key's folder moved, its first run, its files written, a pick's folder moved, its system files
+        its folders made, its first run, a key's folder moved, its files written, a pick's folder moved, its system files
         copied, its instructions listed and recorded. A key or a pick whose folder didn't all move, or whose move the
         plan didn't list, is held: the key isn't written and the pick isn't listed, so the app keeps seeing what's there.
         `works` are every app's, as planned. Returns the outcomes, and whether adb lost the device. A command the device
@@ -484,19 +489,22 @@ class SettingsStep:
             except DeviceError as exc:
                 held[folder] = str(exc)
         close = _Closing(run.device, work.package)
-        moved, lost = _move_folders(run, work, first, close, held)  # before the keys that change the folders
-        outcomes += moved
-        if not lost:
-            work = replace(work, files=_keeping(work.files, held))
-            if work.first_run == "launch" and (to_make := _to_make(work)):  # once, for all of it, before a file is written
-                try:
-                    _open_once(run.device, work.package, to_make, close)
-                except DeviceError as exc:
-                    outcomes.append(Outcome(False, f"{key}: opening it once for its first run: {exc}"))
-                    lost = _lost(run.device)
+        lost = False
+        if work.first_run == "launch" and (to_make := _to_make(work)):  # once, for all of it, before anything of its changes
+            try:
+                _open_once(run.device, work.package, to_make, close)
+            except DeviceError as exc:
+                outcomes.append(Outcome(False, f"{key}: opening it once for its first run: {exc}"))
+                lost = _lost(run.device)
+        if lost:
+            outcomes += [Outcome(False, f"{key}: moving {f.old} to {f.new}: {NOT_ATTEMPTED}") for f in first]
+        else:
+            moved, lost = _move_folders(run, work, first, close, held)  # before the keys that change the folders
+            outcomes += moved
         if lost:
             outcomes += [Outcome(False, f"{key}: {file.shown}: {NOT_ATTEMPTED}") for file in work.files]
         else:
+            work = replace(work, files=_keeping(work.files, held))
             written, lost = self._write_files(run, work, close)
             outcomes += written
         if lost:
diff --git a/src/reap/settings/system_files.py b/src/reap/settings/system_files.py
index 6987f7a..dede1bf 100644
--- a/src/reap/settings/system_files.py
+++ b/src/reap/settings/system_files.py
@@ -239,6 +239,13 @@ def _unread(reads: Reads, file: str) -> bool:
     return path is not None and reads.document(file) is None and reads.exists(path)
 
 
+def _by_default(reads: Reads, name: str) -> bool:
+    """Whether a place is where the app puts it by itself: at its default, and so is any place it's inside."""
+    places = reads.facts.places
+    inside = {alternative.base for alternative in places[name].at if alternative.base in places}
+    return reads.located(name).how == "at" and all(_by_default(reads, each) for each in inside)
+
+
 def _filling(dev: DeviceLike, reads: Reads, work: AppWork, name: str, feeds: list[SystemFeed]) -> _Filling | None:
     """The app's folder for a place, and what the enabled systems it's for look for in it; None, with a note, when reap
     can't tell where it is (the file whose key names it can't be read, say) or can't list it."""
@@ -253,7 +260,7 @@ def _filling(dev: DeviceLike, reads: Reads, work: AppWork, name: str, feeds: lis
     if held is None:
         return None
     needed = [item for feed in feeds for group in feed.needs for item in group]
-    return _Filling(path, held, _own(path), located.how == "at", [*_looked_for(reads, name), *needed])
+    return _Filling(path, held, _own(path), _by_default(reads, name), [*_looked_for(reads, name), *needed])
 
 
 def _empty(source: str, name: str) -> str:
`````

- [ ] **Step 5: See everything pass**

Run at the same time: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: 1950 passed, 1 skipped, on each.

- [ ] **Step 6: Commit**

```bash
git add -A docs src tasks tests
git commit -m "Dolphin: your IPL files are copied to their regions' folders, and nothing is said without them; an app is opened before its files move"
```

### Task 7: Picks: WatermelonDS and melonDS, and what Task 6's review left

**Built in `49c84a3`. Then `f4900cb`: a folder is asked for once its set is complete, since both apps check for every file, by exact name. What the review found is fixed in `0a1ec1d`.**

A place with no folder until you pick one gets the pick as an instruction, once your folder holds a file the app looks for. The instruction says where in the app.

Three small corrections to Task 6's notes are here too: a deeper file isn't to be moved when another system's good one goes to that place, so the notes are written once every system's files are known (`_passed_over`); a name in `holds` is no pattern; and the note for the rest is true of a file that is only in the wrong folder (`doesn't look for it there`).

**Files:**

- Modify: `docs/architecture.md`
- Modify: `docs/topics/scanning.md`
- Modify: `docs/topics/writing.md`
- Modify: `src/reap/data/apps/melonds.yaml`
- Modify: `src/reap/data/apps/watermelonds.yaml`
- Modify: `src/reap/settings/system_files.py`
- Modify: `tests/test_settings_step.py`
- Modify: `tests/test_settings_system_files.py`

**Interfaces:**
- Consumes: `places._by(ctx, name, place, mover, located, wanted, label)`, `places.locate`; Task 4's `_looked_for`.
- Produces: `_picks(…) -> list[Instruction]`; `_looks_for(folder, feed, name) -> bool`; `_passed_over(app, folder, feed, source, over) -> list[str]`; in the tests, `bios_picks`.

- [ ] **Step 1: The docs**

<!-- diff 7-docs -->
`````diff
diff --git a/docs/architecture.md b/docs/architecture.md
index 01fb803..41bf001 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -113,7 +113,7 @@ pack release ──────fetch──────────────
 | `settings/files.py` | an app's files on the device, a scoped place's by each of its files: `Reads`, each file read and parsed once, with where each place is (and `found`, those it has placed) and whether a path is there; `same`, whether a key holds its wanted value (an absent key as the value below it, its default or the unbound word); `rewrite`, one file with only its managed keys changed, its original kept, pushed beside the old one and copied into it (keeping the app's owner), or a scoped file created, then read back and compared with the bytes pushed; `FileWork`, one file's work, `Copies`, one system's files to copy, `AppWork`, one app's work, which the step, `scoped`, `moving` and `system_files` pass between them, and `shown_name`, a file as `plan` names it | [writing.md](topics/writing.md#the-file-route) |
 | `settings/moving.py` | moving an app's files when a folder changes: `_moves`, each place your folders move, with the key or the instruction that moves it and what it leaves behind, a picked ROM folder once for each system the app runs (`_asked`); `_refusals`, the folders never moved from, since another place of any app uses them, one of your folders (`_yours`) is in them, or they are in or around a ROM folder (`_rom_roots`, `_roms_in`); `_key_folders` and `_keeping`, the keys held back until a folder's items have all moved; `_move_folders`, `--move-files`' moves, never over a file already there | [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
 | `settings/scoped.py` | the files with one per core, content folder or system (`_scoped`, once the app's own files are there): a frontend's emulator for each enabled system (`_frontend`), and the cores' and systems' files of a layered place (`_layered`, `_core_files`, with `_listed` and `_layers` reading the rest of each core's folder); the helpers that work out which files, folders and values from the config and the facts alone, with no device call: `_written`, `_stacked`, `_enabled`, `_runs`, `_system_folders` (the systems an app runs, each with its folder under a given root), `_rom_folders` (the ROM folders an app is asked for), `_system_file_folders` (the folders your system files for them are in), `_cores`, `_below`, `_sets`, `_no_folder_notes`, which a `by_hand` app gets too, `_no_folder_known`, `_with_settings`, `_level_notes` | [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
-| `settings/system_files.py` | your system files and the app that needs them: `_system_files`, for each place the mapping's `system_files` covers, the files to copy (`_copied`, into a `_Filling`, less those a core looks for only beside its games, `_beside_games`, and those the app doesn't look for there, `_sought`; the systems' needs are judged by `_still_needs` once every system's files are known), or the instruction for one only the app can fill (`_asked`), and the warning for a system that needs a file and has none (`_unmet`, `_lacks`); `_tree`, the files in a folder with their sizes, `_differ`, which of some pairs aren't the same, `_taken`, the notes on your files whose place another has, and `_untaken`, those on your files in none of the folders the app takes; `apply`'s copies, kept to the plan's (`_planned_copies`) and made (`_copy`), never in a folder made in an app's own storage (`_own`) | [writing.md](topics/writing.md#system-files) |
+| `settings/system_files.py` | your system files and the app that needs them: `_system_files`, for each place the mapping's `system_files` covers, the files to copy (`_copied`, into a `_Filling`, less those a core looks for only beside its games, `_beside_games`, and those the app doesn't look for there, `_sought`, which `_passed_over` says; the systems' needs are judged by `_still_needs` once every system's files are known), or the instruction for one you pick (`_picks`) or only the app can fill (`_asked`), and the warning for a system that needs a file and has none (`_unmet`, `_lacks`); `_tree`, the files in a folder with their sizes, `_differ`, which of some pairs aren't the same, `_taken`, the notes on your files whose place another has, and `_untaken`, those on your files in none of the folders the app takes; `apply`'s copies, kept to the plan's (`_planned_copies`) and made (`_copy`), never in a folder made in an app's own storage (`_own`) | [writing.md](topics/writing.md#system-files) |
 | `settings/step.py` | `SettingsStep`: the controller mode, then each wanted app with a mapping (`AppWork`): its build, its access (predicted in `plan`, read in `apply`), its places, its files, its changes by file; `apply` works each app out again, kept to the files, instructions, moves and copies the plan listed: it launches the app once for a first run and waits for the files and folders it makes (`_to_make`, `_open_once`, `_wait_for`), or else closes it, with `--move-files` moves a key's folder before the file and a pick's after it, holding back a key or a pick whose folder didn't all move, writes each file, copies the system files, and lists and records the instructions | [writing.md](topics/writing.md#the-settings-step), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
 | `pipeline.py` | `default_steps` (the only place the step order lives), `plan_device`, `apply_device`, printing | [Steps](#steps) |
 | `commands/` | `common` (loading config, choosing devices), `devices`, `config_show`, `doctor`, `plan_apply`, `pack` | [cli.md](topics/cli.md) |
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index dd958ce..fe8f3ae 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -144,8 +144,7 @@ more than one place can share one, so melonDS has a `bios` place for DS and anot
 - `data`: the app's data folder;
 - `saves`, `states` and `roms`: the purpose folders behind `settings.folders` ([settings.md](settings.md#folders));
 - `bios`: where the app looks for system files, which come from yours ([writing.md](writing.md#system-files));
-- `firmware`: firmware the app installs itself, which placing system files, a later revision, can't copy
-  in.
+- `firmware`: firmware the app installs itself, which reap can't copy in ([writing.md](writing.md#system-files)).
 
 Each place has a `kind`, `folder` or `file`. A file that holds keys also has its `format`: `retroarch_cfg`,
 `ini`, `xml`, `yaml`, `toml`, `json`, `preferences` (private SharedPreferences, each key in the element
@@ -202,7 +201,8 @@ scanner); left out where the scanner doesn't read the writer.
 4. **`holds`:** for a `bios` folder, the files the app looks for in it, each by `name` with the `sizes` in
    bytes the app accepts, or no `sizes` where any file of that name will do. A `.zip` stands for the `.7z` of that name too:
    Flycast looks for both, and its scanner lists one. Where a folder has `holds`, reap copies only these files into it, and those
-   its mapping's `needs` name ([writing.md](writing.md#system-files)).
+   its mapping's `needs` name; a folder you pick is asked for once yours holds one of them
+   ([writing.md](writing.md#system-files)).
    melonDS's DS folder holds `bios7.bin` (16 KiB), `bios9.bin` (4 KiB) and `firmware.bin` (128, 256 or
    512 KiB); its DSi folder holds `bios7.bin` and `bios9.bin` at 64 KiB, `firmware.bin` at 128 KiB only, and
    `nand.bin`.
@@ -362,7 +362,7 @@ A system's entry in `system_files`, all of it optional; `{}` is a system that st
 | `needs` | groups of files; the system's games don't start unless one of each group is there. A file has a `name`, a path under the folder in which `*`, `?` and `[…]` are patterns (absent: any name; a name with no `/` is at the folder's top; case doesn't matter), and `sizes`, the byte counts the emulator takes, or `range`, the smallest and the largest (absent: any size but 0) |
 | `source` | where `needs` was read, a file and line at a commit; required with it. No machine-readable source says what a system needs: libretro's core info files mark a file optional for the whole core, and its docs have been wrong. So a person reads it, and nothing notices when a release changes it |
 | `hint` | where else to get what's needed, added to the warning |
-| `from`, `into` | the subfolder of your folder for the system the files are in; the subfolder of the place they go in |
+| `from`, `into` | the subfolder of your folder for the system the files are in, such as WatermelonDS's `dsi`; the subfolder of the place they go in |
 | `beside_rom` | `true` where the file also works in the system's ROM folder; then every file in `needs` has a plain name, with no pattern and no `/` |
 | `only_beside_rom` | the files the core looks for only in the system's ROM folder, such as MAME 2003-Plus's `*.zip`: a list of at least one name, which may be a pattern, with no `/`. One at the top of your folder for the system, or of a folder in it named as `into`, is never copied, and `plan` says where it goes |
 
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
index a4803e1..bb5e881 100644
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -657,10 +657,10 @@ without ([scanning.md](scanning.md#appyaml-the-mapping)). Hidden files are passe
   - Where the app's stored scan lists the files it looks for in a folder ([`holds`](scanning.md#places)), only those are copied,
     and any its mapping says the system needs: Dolphin and Flycast keep their saves in the same folders. The rest of yours is
     never compared with what's there. One note for each of your folders counts it: `2 files in <folder> not copied: dolphin looks
-    only for IPL.bin there`, or, where the app looks for more than three names, `<app> looks for none of those names there`.
+    only for IPL.bin there`, or, where the app looks for more than three names, `<app> doesn't look for them there`.
     A file with a name the app looks for that is only in a deeper folder of yours is said by itself: `<yours> not copied: dolphin
     looks for IPL.bin only at the top of <folder>; move it there`. It counts with the rest when a good one of that name is at
-    the top, or in the app's folder. More than three of them share a note, which names one.
+    the top of your folder for this system or another, or in the app's folder. More than three of them share a note, which names one.
   - A file its core looks for only beside the games isn't copied (`only_beside_rom`: MAME 2003-Plus's ROM sets, a BIOS's among
     them). Until it's in one of the system's ROM folders, a note says so: `1 file in <folder> not copied: <system> looks for it
     only beside its games; put it in <ROM folder>`.
@@ -700,6 +700,12 @@ without ([scanning.md](scanning.md#appyaml-the-mapping)). Hidden files are passe
   already. Where reap can't tell which folder is the app's, or its mapping names no need, it's listed once. For a
   folder Android's picker refuses ([install.md](install.md#by-volume) lists which), `plan` notes why instead. An empty file of
   yours gets the same warning as where reap copies.
+- **An app that takes a folder through Android's picker,** and has none until you pick one, gets the pick as an instruction,
+  once your folder holds a file the app looks for: WatermelonDS and melonDS, one for the DS set in `nintendo_ds` and one for
+  the DSi set in `nintendo_ds/dsi`, since the two share file names. The instruction says where in the app, and what to turn on
+  there: whether melonDS uses a BIOS of yours is a private setting reap can't read. A pick reap can see is done isn't asked
+  for: yours, or, for the DSi set, a folder of your own with a `nand.bin` in it. A DS set you picked elsewhere looks like any
+  other folder, so yours is asked for once. An empty file, or one of a size the app doesn't take, gets a warning.
 - **A file of yours in none of the folders an app takes** gets a note, one for each system the app runs. Dolphin's files go in
   `USA`, `EUR` and `JAP` in `nintendo_gamecube`, one folder for each region, since every region's file is `IPL.bin`. One
   anywhere else in there: `dolphin: 1 file in <folder> not copied: dolphin takes only what is in USA, EUR and JAP there`. One in
`````

- [ ] **Step 2: The tests**

<!-- diff 7-tests -->
`````diff
diff --git a/tests/test_settings_step.py b/tests/test_settings_step.py
index 3ee1e2d..e611263 100644
--- a/tests/test_settings_step.py
+++ b/tests/test_settings_step.py
@@ -799,7 +799,7 @@ def test_melonds_with_the_default_modifier_is_one_note_and_with_none_is_by_hand(
     b = melonds_bench(tmp_path / "default")
     plan = b.step.plan(b.run, b.earlier)
     assert plan.notes[0].startswith("melonds can't hold select as a hotkey modifier; set apps.melonds.settings.hotkeys.modifier: none")
-    assert "melonds expects its system files in a folder you pick in the app" in plan.notes  # its two bios places, one note
+    assert not any("system files" in note for note in plan.notes)  # DS games start without any
     assert "melonds keeps saves for a game under its ROM folder beside the game; a folder it picks for the rest" in plan.notes
     assert plan.lines == MELON_LINES and plan.changes and not plan.failed
     b = melonds_bench(tmp_path / "none", MELON_NONE)
diff --git a/tests/test_settings_system_files.py b/tests/test_settings_system_files.py
index 208ec34..5dd4866 100644
--- a/tests/test_settings_system_files.py
+++ b/tests/test_settings_system_files.py
@@ -1042,8 +1042,8 @@ def test_what_the_app_does_not_look_for_is_one_note_and_nothing_is_asked_about_i
 
 
 @pytest.mark.parametrize("yours, said", [
-    (["a.bin"], not_looked_for("1 file", "doesn't look for that name")),
-    (["a.bin", "b.bin"], not_looked_for("2 files", "looks for none of those names")),
+    (["a.bin"], not_looked_for("1 file", "doesn't look for it")),
+    (["a.bin", "b.bin"], not_looked_for("2 files", "doesn't look for them")),
 ])
 def test_an_app_that_looks_for_many_files_does_not_have_them_all_named(tmp_path, yours, said):
     holds = tuple(BiosFile(name) for name in ("dc_boot.bin", "dc_bios.bin", "naomi.zip"))  # and naomi.7z: four
@@ -1098,12 +1098,23 @@ def test_a_needed_file_in_a_deeper_folder_is_still_missed_and_said_to_be_there(t
     assert of(plan, "copy", "warning") == [warned("flycast", lacks)]
 
 
+@pytest.mark.parametrize("deeper, top", [("sega_dreamcast", "sega_naomi"), ("sega_naomi", "sega_dreamcast")])
+def test_a_deeper_file_is_not_to_be_moved_when_another_systems_good_one_goes_to_that_place(tmp_path, deeper, top):
+    b = sega_bench(tmp_path, {f"{BIOS}/{deeper}/dc/naomi.zip": 1, f"{BIOS}/{top}/naomi.zip": 1, f"{DATA}/emu": 1})
+    said = [not_looked_for("1 file").replace("sega_dreamcast", deeper)]
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "copy", "warning") == [copied(f"{BIOS}/{top}", DATA, 1, "flycast")] and about_files(plan) == said
+    b.step.apply(b.run, plan, b.earlier)
+    assert about_files(b.step.plan(b.run, b.earlier)) == said
+
+
 def test_a_zip_the_app_looks_for_may_be_a_7z(tmp_path):
     dreamcast, holds = f"{BIOS}/sega_dreamcast", (BiosFile("set.zip", (2,)), BiosFile("[BIOS] other.zip"))  # a name in it is no pattern
     files = {f"{dreamcast}/SET.7Z": 2, f"{dreamcast}/[BIOS] other.7z": 3, f"{DATA}/naomi.zip": 1}
-    b = sega_bench(tmp_path, files, holds=holds)
+    b = sega_bench(tmp_path, {**files, f"{dreamcast}/b other.zip": 1}, holds=holds)
     plan = b.step.plan(b.run, b.earlier)
-    assert of(plan, "copy", "warning") == [copied(dreamcast, DATA, 2, "flycast")] and about_files(plan) == []
+    assert of(plan, "copy", "warning") == [copied(dreamcast, DATA, 2, "flycast")]
+    assert about_files(plan) == [not_looked_for("1 file", "doesn't look for it")]  # `b other.zip`
     b.step.apply(b.run, plan, b.earlier)
     assert {f"{DATA}/set.7z", f"{DATA}/[BIOS] other.7z", f"{DATA}/naomi.zip"} == {path for path in b.dev.remote_files if path.startswith(DATA)}
     b = sega_bench(tmp_path / "size", {**files, f"{dreamcast}/SET.7Z": 3}, holds=holds)
@@ -1399,3 +1410,97 @@ def test_an_app_is_never_opened_for_a_folder_inside_one_a_key_names(tmp_path):
     b.dev.remote_files[f"{FLYCAST}/a.ini"] = f"[Dirs]\nData = {card}\n".encode()
     waits = Outcome(True, f"flycast: {card}/bios isn't there yet; open flycast once and leave it, then run again", pending=True)
     assert b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier) == [waits] and did(b, "org.example.flycast") == []
+
+
+# Picks: WatermelonDS and melonDS, as shipped.
+
+NDS = f"{BIOS}/nintendo_ds"
+DS_FILES = {f"{NDS}/bios7.bin": 16 * KIB, f"{NDS}/bios9.bin": 4 * KIB, f"{NDS}/firmware.bin": 256 * KIB}
+DSI_FILES = {f"{NDS}/dsi/bios7.bin": 64 * KIB, f"{NDS}/dsi/nand.bin": 1}
+CUSTOM = "Settings > System > Custom BIOS and firmware"
+DS_PICK = f"{NDS} as %s's bios folder ({CUSTOM}: DS BIOS directory, with Use custom BIOS and firmware on)"
+
+
+def bios_picks(plan):
+    return [line.split(" pick ")[-1] for line in of(plan, "pick") if "BIOS" in line]
+
+
+@pytest.mark.parametrize("app, dsi", [
+    ("watermelonds", f"{NDS}/dsi as watermelonds's bios folder ({CUSTOM} > DSi profiles: Add profile)"),
+    ("melonds", f"{NDS}/dsi as melonds's bios folder ({CUSTOM}: DSi BIOS directory)"),
+])
+def test_each_set_you_supplied_is_picked_once(tmp_path, app, dsi):
+    b = rom_bench(tmp_path, app, enabled(nintendo_ds=app))
+    assert bios_picks(b.step.plan(b.run, b.earlier)) == []  # DS games start without one, so there's nothing to say
+    b.dev.remote_files.update({path: bytes(size) for path, size in {**DS_FILES, **DSI_FILES}.items()})
+    plan = b.step.plan(b.run, b.earlier)
+    assert bios_picks(plan) == [DS_PICK % app, dsi] and of(plan, "warning") == []  # nand.bin, the marker, is yours: no pick yet
+    b.step.apply(b.run, plan, b.earlier)
+    assert bios_picks(b.step.plan(b.run, b.earlier)) == []
+
+
+def test_the_dsi_set_loose_in_the_ds_folder_is_not_taken_for_either(tmp_path):  # as copy-library's library has it
+    b = rom_bench(tmp_path, "watermelonds", enabled("nintendo_ds"))
+    b.dev.remote_files.update({f"{NDS}/DSI_{name}": b"x" for name in ("bios7.bin", "nand.bin")})
+    assert bios_picks(b.step.plan(b.run, b.earlier)) == []
+
+
+@pytest.mark.parametrize("grant, left", [
+    ("primary%3ABIOS%2Fnintendo_ds%2Fdsi", [DS_PICK % "watermelonds"]),  # the DSi set, picked as told
+    ("primary%3AMine", [DS_PICK % "watermelonds"]),  # one of your own that holds a nand.bin
+    ("primary%3ABIOS%2Fnintendo_ds", None),  # the DS set
+])
+def test_a_folder_already_picked_is_left_alone(tmp_path, grant, left):
+    b = rom_bench(tmp_path, "watermelonds", enabled("nintendo_ds"), grants=[grant])
+    b.dev.remote_files.update({path: bytes(size) for path, size in {**DS_FILES, **DSI_FILES}.items()})
+    b.dev.remote_files[f"{STORAGE}/Mine/nand.bin"] = b"n"
+    got = bios_picks(b.step.plan(b.run, b.earlier))
+    assert got == left if left is not None else [pick.split(" as ")[0] for pick in got] == [f"{NDS}/dsi"]
+
+
+def test_a_set_in_capitals_is_the_set_the_app_looks_for(tmp_path):
+    b = rom_bench(tmp_path, "watermelonds", enabled("nintendo_ds"))
+    b.dev.remote_files[f"{NDS}/BIOS9.BIN"] = bytes(4 * KIB)
+    assert bios_picks(b.step.plan(b.run, b.earlier)) == [DS_PICK % "watermelonds"]
+
+
+def test_move_files_never_moves_a_data_folder_that_holds_a_dsi_set_you_picked(tmp_path):
+    """PPSSPP's data in `Emulation`, and melonDS's DSi folder picked inside it."""
+    old, nand = f"{STORAGE}/Emulation", f"{STORAGE}/Emulation/dsi/nand.bin"
+    config = enabled("sony_playstation_portable", nintendo_ds="melonds") + "apps: {ppsspp: {data_folder: Emulators/PPSSPP}}\n"
+    melon = rom_bench(tmp_path / "melon", "melonds", config, grants=["primary%3AEmulation%2Fdsi"])
+    dev = melon.dev
+    install(dev, "org.example.ppsspp", 34, "1.0", uid=10161)
+    dev.grant_table += f"  * UID 10161 holds:\n    UriPermission{{1a2b {TREE}primary%3AEmulation [user 0]}}\n"
+    dev.remote_files.update({nand: b"n", f"{old}/PSP/SYSTEM/ppsspp.ini": b"[General]\n", f"{old}/PSP/SYSTEM/controls.ini": b"[ControlMapping]\n"})
+    apps = [*melon.earlier["apps"].data, planned(tmp_path, "ppsspp", "org.example.ppsspp", target_sdk=34, permissions=())]
+    b = bench(tmp_path / "both", dev, apps, config=config, step=SettingsStep(move_files=True))
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "move") == [] and any("also holds melonds's bios_dsi" in note for note in plan.notes)
+    b.step.apply(b.run, plan, b.earlier)
+    assert nand in dev.remote_files
+
+
+def test_an_empty_file_is_a_warning_and_nothing_to_pick_a_folder_for(tmp_path):
+    b = rom_bench(tmp_path, "watermelonds", enabled(nintendo_ds="watermelonds"))
+    b.dev.remote_files.update({f"{NDS}/bios7.bin": b"", f"{NDS}/dsi/nand.bin": b""})
+    empty = [warned("watermelonds", f"{NDS}/{file} is empty: watermelonds won't take it") for file in ("bios7.bin", "dsi/nand.bin")]
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "warning") == empty and bios_picks(plan) == []
+    b.dev.remote_files[f"{NDS}/bios9.bin"] = bytes(4 * KIB)  # another of the set is good
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "warning") == empty and bios_picks(plan) == [DS_PICK % "watermelonds"]
+
+
+def test_a_file_of_a_size_the_app_does_not_take_is_a_warning(tmp_path):
+    b = rom_bench(tmp_path, "watermelonds", enabled("nintendo_ds"))
+    b.dev.remote_files.update({f"{NDS}/bios7.bin": bytes(64 * KIB)})  # the DSi's, in the DS folder
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "warning") == [warned("watermelonds", f"{NDS}/bios7.bin is 64 KiB, not 16 KiB: watermelonds won't take it")]
+
+
+def test_a_set_on_a_card_is_picked_there(tmp_path):
+    card = "/storage/1234-ABCD/BIOS"
+    b = rom_bench(tmp_path, "watermelonds", enabled("nintendo_ds") + f"settings: {{folders: {{system_files: {card}}}}}\n")
+    b.dev.remote_files[f"{card}/nintendo_ds/bios9.bin"] = bytes(4 * KIB)
+    assert [pick.split(" as ")[0] for pick in bios_picks(b.step.plan(b.run, b.earlier))] == [f"{card}/nintendo_ds"]
`````

- [ ] **Step 3: See them fail**

Run: `uv run --isolated --python 3.13 pytest -q`
Expected: 15 failed, 1980 passed, 1 skipped: no pick is listed, an empty file isn't said, and the three corrections.

- [ ] **Step 4: The code**

<!-- diff 7-code -->
`````diff
diff --git a/src/reap/data/apps/melonds.yaml b/src/reap/data/apps/melonds.yaml
index 45b9513..3f13ebb 100644
--- a/src/reap/data/apps/melonds.yaml
+++ b/src/reap/data/apps/melonds.yaml
@@ -1,6 +1,13 @@
 # melonds's mapping (docs/topics/scanning.md#the-two-files-for-each-app).
 reviewed: {"release": "2.0.1", "commit": "5ec3648d68382dea9c17d6fbf02544e5c2c0afed", "version": "2.0.1"}
 first_run: {asks: nothing, checked_on: "2.0.1"}
+system_files:
+  bios_ds:
+    also: "Settings > System > Custom BIOS and firmware: DS BIOS directory, with Use custom BIOS and firmware on"
+    systems: {nintendo_ds: {}}
+  bios_dsi:
+    also: "Settings > System > Custom BIOS and firmware: DSi BIOS directory"
+    systems: {nintendo_ds: {from: dsi}}
 settings:
   hotkeys.menu:         {route: by_hand, where: "Settings > Input > Key mapping: Pause"}
   hotkeys.save_state:   {route: by_hand, where: "Settings > Input > Key mapping: Quick Save"}
diff --git a/src/reap/data/apps/watermelonds.yaml b/src/reap/data/apps/watermelonds.yaml
index 5e5bd63..56b1abd 100644
--- a/src/reap/data/apps/watermelonds.yaml
+++ b/src/reap/data/apps/watermelonds.yaml
@@ -2,6 +2,13 @@
 reviewed: {"release": "0.8.1", "commit": "5545a7585ea015253fcd68b7c743409f967a5ea2", "version": "0.8.1"}
 first_run: {asks: nothing, checked_on: "0.8.1"}
 chords: {takes: true, checked_on: "0.8.1"}
+system_files:
+  bios_ds:
+    also: "Settings > System > Custom BIOS and firmware: DS BIOS directory, with Use custom BIOS and firmware on"
+    systems: {nintendo_ds: {}}
+  bios_dsi:
+    also: "Settings > System > Custom BIOS and firmware > DSi profiles: Add profile"
+    systems: {nintendo_ds: {from: dsi}}
 settings:
   hotkeys.menu:         {route: by_hand, where: "Settings > Input > Key mapping: Pause"}
   hotkeys.save_state:   {route: by_hand, where: "Settings > Input > Key mapping: Quick Save"}
diff --git a/src/reap/settings/system_files.py b/src/reap/settings/system_files.py
index a788a9b..f775e9d 100644
--- a/src/reap/settings/system_files.py
+++ b/src/reap/settings/system_files.py
@@ -1,8 +1,8 @@
 """Your system files (BIOS, firmware and disk images), and how each reaches the app that needs it
 (docs/topics/writing.md#system-files), for the settings step. They are in `folders.system_files`, a folder for each
 system, and the app's mapping says whose each of its places takes. A place the app fixes is copied into, never over a
-file already there; some apps only take them from inside the app, which is an instruction; and `plan` warns when a
-system's games won't start for want of one."""
+file already there; one it takes through Android's picker, or only from inside the app, is an instruction; and `plan`
+warns when a system's games won't start for want of one."""
 
 from __future__ import annotations
 
@@ -18,9 +18,9 @@ from reap.install.apply import NOT_ATTEMPTED
 from reap.run import DeviceRun, Outcome
 from reap.settings.files import AppWork, Copies, Reads, _lost
 from reap.settings.moving import _FOUND
-from reap.settings.places import PRIMARY, SYSTEM_PURPOSES, picker_refuses, system_files
+from reap.settings.places import PRIMARY, SYSTEM_PURPOSES, _by, locate, picker_refuses, system_files
 from reap.settings.scoped import _runs, _system_file_folders
-from reap.settings.wanted import Instruction, join_and, join_or
+from reap.settings.wanted import Instruction, Note, join_and, join_or
 
 _Files = dict[str, int]  # each file's path under a folder, with its size in bytes
 _AT_ONCE = 50  # the pairs of files compared in one command, well under what a command line holds
@@ -128,8 +128,9 @@ class _Clash:
 class _Filling:
     """A folder of the app's that reap copies into: what it holds, and, for each file reap wants in it, your file, so two
     systems on one core that share a file (Neo Geo's `neogeo.zip`) copy it once. `clashes` are the files of yours to
-    compare with what has their place, and `coming` the files that will be in it once `apply` has copied them. Names are
-    looked up in lower case, since Android's shared storage takes `A.bin` and `a.bin` for one file."""
+    compare with what has their place, and `coming` the files that will be in it once `apply` has copied them. `sought` are
+    those of yours the app looks for, and `over` those it doesn't, for each of your folders. Names are looked up in lower
+    case, since Android's shared storage takes `A.bin` and `a.bin` for one file."""
 
     path: str
     held: _Files
@@ -140,6 +141,8 @@ class _Filling:
     claimed: dict[str, str] = field(default_factory=dict)
     clashes: list[_Clash] = field(default_factory=list)
     coming: _Files = field(default_factory=dict)
+    sought: list[tuple[str, int]] = field(default_factory=list)
+    over: list[tuple[SystemFeed, str, list[str]]] = field(default_factory=list)
     folders: dict[str, bool] = field(default_factory=dict)
 
     def __post_init__(self) -> None:
@@ -186,6 +189,8 @@ def _system_files(
                 work.warnings.append(_lacks(system, feed, unmet, [source]))
         elif files.ask is not None:
             got += _asked(dev, reads, work, name, files.ask, system, feed, source, mine)
+        elif _picked(reads.facts.places[name]):
+            got += _picks(reads, work, name, files.also, system, feed, source, mine)
         else:
             if name not in filling:
                 filling[name] = _filling(dev, reads, work, name, [each for other, _, _, each in feeds if other == name])
@@ -196,6 +201,8 @@ def _system_files(
     for folder, system, feed, source, supplied in needs:
         _still_needs(dev, work, folder, system, feed, source, supplied, rom_folders(system))
     for each in [each for each in filling.values() if each is not None]:
+        for feed, source, over in each.over:
+            work.notes += _passed_over(key, each, feed, source, over)
         differ = set(_differ(dev, [(clash.mine, clash.there) for clash in each.clashes]))
         work.notes += _taken(key, each.path, [clash for clash in each.clashes if (clash.mine, clash.there) in differ])
     return got
@@ -242,6 +249,36 @@ def _picked(place: Place) -> bool:
     return all(alternative.base == "none" for alternative in place.at) and any(m.by == "picker" for m in place.moved_by)
 
 
+def _picks(
+    reads: Reads, work: AppWork, name: str, also: str | None, system: str, feed: SystemFeed, source: str, mine: _Files
+) -> list[Instruction]:
+    """A place you pick in Android's picker: your folder for the system, once it holds a file the app looks for there
+    (the place's `holds`), unless reap can see it picked: yours, or, where the place has a marker, one of your own that
+    holds it. An empty file, or one of a size the app doesn't take, is a warning."""
+    place = reads.facts.places[name]
+    looked_for = {item.name.casefold(): item for item in _looked_for(reads, name)}
+    if unmet := _unmet(feed, mine):
+        work.warnings.append(_lacks(system, feed, unmet, [source]))
+    found = {file: size for file, size in mine.items() if (file.casefold() in looked_for if looked_for else "/" not in file)}
+    for file, size in sorted(found.items()):
+        item = looked_for.get(file.casefold(), NeededFile())
+        if not item.fits(size):
+            wrong = f"{_size(size)}, not {_sizes(item)}" if size else "empty"
+            work.warnings.append(f"{source}/{file} is {wrong}: {work.key} won't take it")
+    if not any(found.values()):
+        return []
+    ctx = replace(reads.ctx, folders={**reads.ctx.folders, place.purpose: source})
+    located = locate(ctx, name)
+    if located.how in ("grant", "key"):  # its marker in your folder says only that you supplied it
+        return []
+    mover = next(mover for mover in place.moved_by if mover.by == "picker")
+    pick = _by(ctx, name, place, mover, located, source, f"folders.system_files.{system}.{name}")
+    if isinstance(pick, Note):
+        work.notes.append(pick.text)
+        return []
+    return [replace(pick, text=f"{pick.text}{f' ({also})' if also is not None else ''}")]
+
+
 def _looked_for(reads: Reads, name: str) -> list[NeededFile]:
     """The files the app looks for in a place, by its stored scan's `holds`, where a `.zip` stands for the `.7z` of that name
     too."""
@@ -324,44 +361,48 @@ def _as_written(name: str, items: list[NeededFile]) -> str:
     return next((item.name for item in items if item.name.casefold() == name.casefold()), name)
 
 
-def _sought(work: AppWork, folder: _Filling, feed: SystemFeed, source: str, mine: _Files) -> _Files:
+def _looks_for(folder: _Filling, feed: SystemFeed, name: str) -> bool:
+    """Whether the app looks for a file of this name in the place: one its stored scan lists, which is no pattern, or one a need
+    of the feed's names."""
+    listed = any(item.name.casefold() == name.casefold() for item in folder.holds)
+    return listed or any(item.named(name) for group in feed.needs for item in group)
+
+
+def _sought(folder: _Filling, feed: SystemFeed, source: str, mine: _Files) -> _Files:
     """Your files less those the app doesn't look for in the place, where its stored scan says what it does (`holds`; a need of
-    the feed's counts too). The app may keep files of its own there, so these are compared with nothing, and one note counts
-    them. One that has a name it looks for, but is in a deeper folder of yours, is said by itself, or in one note for them all
-    where there are many (`_ONE_EACH`), unless a good one of that name is at the top of yours or in the app's folder."""
+    the feed's counts too). The app may keep files of its own there, so these are compared with nothing; `_passed_over` says
+    them once every system's files are known."""
     if not folder.holds:
         return mine
-    looks = [*folder.holds, *(item for group in feed.needs for item in group)]
+    found = {name: size for name, size in mine.items() if _looks_for(folder, feed, _in_place(name, feed.into))}
+    folder.sought += [(_in_place(name, feed.into), size) for name, size in found.items()]
+    folder.over.append((feed, source, sorted(name for name in mine if name not in found)))
+    return found
 
-    def named(item: NeededFile, name: str) -> bool:  # a name in `holds` is no pattern
-        return item.name.casefold() == name.casefold() or item.named(name)
 
-    found, others = {}, []
-    for name, size in sorted(mine.items()):
-        if any(named(item, _in_place(name, feed.into)) for item in looks):
-            found[name] = size
-        else:
-            others.append(name)
-    there = [*folder.held.items(), *((_in_place(name, feed.into), size) for name, size in found.items())]
-    good = {name.casefold() for name, size in there if any(named(item, name) and item.fits(size) for item in folder.known)}
-    deeper = {
-        name: last for name in others
-        if (last := posixpath.basename(name)).casefold() not in good and any(named(item, last) for item in looks)
+def _passed_over(app: str, folder: _Filling, feed: SystemFeed, source: str, over: list[str]) -> list[str]:
+    """The notes on your files the app doesn't look for: one counts them. One that has a name it looks for, but is in a deeper
+    folder of yours, is said by itself, or in one note for them all where there are many (`_ONE_EACH`), unless a good one of
+    that name is at the top of your folder for a system, or in the app's."""
+    good = {
+        name.casefold() for name, size in [*folder.held.items(), *folder.sought]
+        if any(item.fits(size) for item in folder.known if item.name.casefold() == name.casefold() or item.named(name))
     }
+    lasts = {name: posixpath.basename(name) for name in over}
+    deeper = {name: last for name, last in lasts.items() if last.casefold() not in good and _looks_for(folder, feed, last)}
+    looks = [*folder.holds, *(item for group in feed.needs for item in group)]
     if len(deeper) > _ONE_EACH:
-        work.notes.append(f"{work.key}: {_count_files(len(deeper))} in {source} not copied: {work.key} looks for them only at the top"
-                          f" of that folder, {source}/{next(iter(deeper))} for one; move them there")
+        notes = [f"{app}: {_count_files(len(deeper))} in {source} not copied: {app} looks for them only at the top of that folder,"
+                 f" {source}/{next(iter(deeper))} for one; move them there"]
     else:
-        work.notes += [f"{work.key}: {source}/{name} not copied: {work.key} looks for {_as_written(last, looks)} only at the top of"
-                       f" {source}; move it there" for name, last in deeper.items()]
-    if rest := len(others) - len(deeper):
+        notes = [f"{app}: {source}/{name} not copied: {app} looks for {_as_written(last, looks)} only at the top of {source}; move"
+                 " it there" for name, last in deeper.items()]
+    if rest := len(over) - len(deeper):
         names = list(dict.fromkeys(item.name for item in looks))
-        if len(names) <= _NAMED:
-            what = f"looks only for {join_and(names)}"
-        else:
-            what = "looks for none of those names" if rest > 1 else "doesn't look for that name"
-        work.notes.append(f"{work.key}: {_count_files(rest)} in {source} not copied: {work.key} {what} there")
-    return found
+        few, them = len(names) <= _NAMED, "it" if rest == 1 else "them"
+        what = f"looks only for {join_and(names)}" if few else f"doesn't look for {them}"
+        notes.append(f"{app}: {_count_files(rest)} in {source} not copied: {app} {what} there")
+    return notes
 
 
 def _copied(
@@ -379,7 +420,7 @@ def _copied(
         return set()
     if _inside(place, source) is not None:  # the app's folder is in yours: what it holds isn't yours to copy again
         mine = {name: size for name, size in mine.items() if _inside(f"{source}/{name}", place) is None}
-    mine = _sought(work, folder, feed, source, mine)
+    mine = _sought(folder, feed, source, mine)
     supplied: set[str] = set()
     files: list[tuple[str, str, int]] = []
     left: dict[str, int] = {}  # how many files would need each folder made in the app's own storage
`````

- [ ] **Step 5: See everything pass**

Run at the same time: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: 1995 passed, 1 skipped, on each.

- [ ] **Step 6: Commit**

```bash
git add -A docs src tasks tests
git commit -m "system files: the DS and DSi sets are picked in WatermelonDS and melonDS, once you supply them"
```

### Task 8: Flycast's block, and what Task 7's review left

**Built in `67b090c`. Then `c9b00d3`: a saves folder shared with a DS app still moves, NAOMI's BIOS in a folder picked in Flycast counts, and folders are compared as Android does. What the review found is fixed in `cc90cc8`.**

One folder serves both systems, and Flycast keeps its saves in it. NAOMI can't start without its BIOS, unless the game's own set holds it. Flycast's first run asks for a tap, so reap doesn't open it for the folder: on a fresh device the files are copied on the `apply` after you've opened it.

Three corrections come with it. `--move-files` never moves from a folder that holds a folder you picked in an app, whatever it's for (`AppWork.picked`, used by `moving._holds`): a DSi set could be moved, since a stray `nand.bin` made two folders look like it, and a DS set has no marker at all. A file in a deeper folder is said to go to the top only when its size is one the app takes. The files in a folder of your own that you picked inside `nintendo_ds` aren't counted as unused, and yours isn't asked for while any DSi folder of your own is picked.

**Files:**

- Modify: `docs/architecture.md`
- Modify: `docs/topics/writing.md`
- Modify: `src/reap/data/apps/flycast.yaml`
- Modify: `src/reap/settings/files.py`
- Modify: `src/reap/settings/moving.py`
- Modify: `src/reap/settings/step.py`
- Modify: `src/reap/settings/system_files.py`
- Modify: `tests/test_settings_system_files.py`

**Interfaces:**
- Consumes: `SystemFeed.beside_rom` and `needs` (Task 2); copying (Tasks 4 and 5); Flycast's stored scan and mapping: a `bios` place at `data/data`, with a picker mover and `holds`.
- Produces: `AppWork.picked: list[str]`.

- [ ] **Step 1: The docs**

<!-- diff 8-docs -->
`````diff
diff --git a/docs/architecture.md b/docs/architecture.md
index d0a3d8a..30a7aff 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -111,7 +111,7 @@ pack release ──────fetch──────────────
 | `settings/places.py` | each place of an app: `locate` says where it is now (`Located`: a key reap reads, your folder among the picks in a list key, the grant table, its `at` here, or its marker in the folders reap knows about), a scoped place's one file at a time, from an `AppContext` (the app's facts, its access, the keys read, its grants, the device's paths, where reap last found it, the pad's name); `named_after_pad`, whether a file has the pad's name in its path; `switched_off`, the key that keeps a place out of use here, with its value; `move` gives the first mover that works here as a `KeyChange`, an `Instruction` or a `Note`; `FolderMove`, the items a key or a pick leaves in the old folder; `within`, whether one place is inside another by its facts; `system_files`, the one note for an app's system-files places; `picker_refuses`, the note for a folder Android's picker won't grant; `volume_of`, `is_volume_root` | [writing.md](topics/writing.md#where-a-place-is-now), [writing.md](topics/writing.md#moving-a-place-to-your-folder), [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
 | `settings/controller.py` | the controller mode: `plan_mode` reads the model's switch into a `ModePlan` (its change and plan line, or the note for no switch), `apply_mode` puts it and reads it back | [writing.md](topics/writing.md#the-controller-mode) |
 | `settings/files.py` | an app's files on the device, a scoped place's by each of its files: `Reads`, each file read and parsed once, with where each place is (and `found`, those it has placed) and whether a path is there; `same`, whether a key holds its wanted value (an absent key as the value below it, its default or the unbound word); `rewrite`, one file with only its managed keys changed, its original kept, pushed beside the old one and copied into it (keeping the app's owner), or a scoped file created, then read back and compared with the bytes pushed; `FileWork`, one file's work, `Copies`, one system's files to copy, `AppWork`, one app's work, which the step, `scoped`, `moving` and `system_files` pass between them, and `shown_name`, a file as `plan` names it | [writing.md](topics/writing.md#the-file-route) |
-| `settings/moving.py` | moving an app's files when a folder changes: `_moves`, each place your folders move, with the key or the instruction that moves it and what it leaves behind, a picked ROM folder once for each system the app runs (`_asked`); `_refusals`, the folders never moved from, since another place of any app uses them, one of your folders (`_yours`) is in them, or they are in or around a ROM folder (`_rom_roots`, `_roms_in`); `_key_folders` and `_keeping`, the keys held back until a folder's items have all moved; `_move_folders`, `--move-files`' moves, never over a file already there | [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
+| `settings/moving.py` | moving an app's files when a folder changes: `_moves`, each place your folders move, with the key or the instruction that moves it and what it leaves behind, a picked ROM folder once for each system the app runs (`_asked`); `_refusals`, the folders never moved from, since another place of any app, or a folder you picked in one, uses them, one of your folders (`_yours`) is in them, or they are in or around a ROM folder (`_rom_roots`, `_roms_in`); `_key_folders` and `_keeping`, the keys held back until a folder's items have all moved; `_move_folders`, `--move-files`' moves, never over a file already there | [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
 | `settings/scoped.py` | the files with one per core, content folder or system (`_scoped`, once the app's own files are there): a frontend's emulator for each enabled system (`_frontend`), and the cores' and systems' files of a layered place (`_layered`, `_core_files`, with `_listed` and `_layers` reading the rest of each core's folder); the helpers that work out which files, folders and values from the config and the facts alone, with no device call: `_written`, `_stacked`, `_enabled`, `_runs`, `_system_folders` (the systems an app runs, each with its folder under a given root), `_rom_folders` (the ROM folders an app is asked for), `_system_file_folders` (the folders your system files for them are in), `_cores`, `_below`, `_sets`, `_no_folder_notes`, which a `by_hand` app gets too, `_no_folder_known`, `_with_settings`, `_level_notes` | [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
 | `settings/system_files.py` | your system files and the app that needs them: `_system_files`, for each place the mapping's `system_files` covers, the files to copy (`_copied`, into a `_Filling`, less those a core looks for only beside its games, `_beside_games`, and those the app doesn't look for there, `_sought`, which `_passed_over` says; the systems' needs are judged by `_still_needs` once every system's files are known), or the instruction for one you pick, once yours is complete (`_picks`, with what's `_wrong` with it until then, and what `_passed_over` says), or only the app can fill (`_asked`), and the warning for a system that needs a file and has none (`_unmet`, `_lacks`); `_tree`, the files in a folder with their sizes, `_differ`, which of some pairs aren't the same, `_taken`, the notes on your files whose place another has, and `_untaken`, those on your files in none of the folders the app takes; `apply`'s copies, kept to the plan's (`_planned_copies`) and made (`_copy`), never in a folder made in an app's own storage (`_own`) | [writing.md](topics/writing.md#system-files) |
 | `settings/step.py` | `SettingsStep`: the controller mode, then each wanted app with a mapping (`AppWork`): its build, its access (predicted in `plan`, read in `apply`), its places, its files, its changes by file; `apply` works each app out again, kept to the files, instructions, moves and copies the plan listed: it launches the app once for a first run and waits for the files and folders it makes (`_to_make`, `_open_once`, `_wait_for`), or else closes it, with `--move-files` moves a key's folder before the file and a pick's after it, holding back a key or a pick whose folder didn't all move, writes each file, copies the system files, and lists and records the instructions | [writing.md](topics/writing.md#the-settings-step), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
index d731fed..473a1b3 100644
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -592,9 +592,9 @@ same with `--move-files` or without:
   is made: once for a key, and on every run for a pick you haven't made yet. A folder reap can't list gets a
   note, `<app>: can't list <old>, so reap can't say what's left in it: <why>`.
 - **A folder that holds more than the moving place is never moved from.** The old folder may be, or hold,
-  another of your folders (a `folders.*` value or an app's `data_folder`) or another place of any app in this
+  another of your folders (a `folders.*` value or an app's `data_folder`), another place of any app in this
   run, one that isn't inside the moving place (ES-DE's `es_settings.xml` is inside its data folder) and isn't
-  moving to the same folder. Then reap can't tell the moving place's items from the rest: PPSSPP's data
+  moving to the same folder, or any other folder you picked in an app, whatever it's for. Then reap can't tell the moving place's items from the rest: PPSSPP's data
   folder picked as `Emulation` holds `Emulation/roms`, and two keys at one folder share it when only one
   moves. A volume's root is one case: it holds everything on the volume, and is never listed. In place of
   the warning or the move, `plan` notes `<app>'s <place> folder, <old>, also holds <what>: reap doesn't
@@ -659,9 +659,10 @@ without ([scanning.md](scanning.md#appyaml-the-mapping)). Hidden files are passe
     and any its mapping says the system needs: Dolphin and Flycast keep their saves in the same folders. The rest of yours is
     never compared with what's there. One note for each of your folders counts it: `2 files in <folder> not copied: dolphin looks
     only for IPL.bin there`, or, where the app looks for more than three names, `<app> doesn't look for them there`.
-    A file with a name the app looks for that is only in a deeper folder of yours is said by itself: `<yours> not copied: dolphin
-    looks for IPL.bin only at the top of <folder>; move it there`. It counts with the rest when a good one of that name is at
-    the top of your folder for this system or another, or in the app's folder. More than three of them share a note, which names one.
+    A file with a name the app looks for, and of a size it takes, that is only in a deeper folder of yours is said by itself:
+    `<yours> not copied: dolphin looks for IPL.bin only at the top of <folder>; move it there`. It counts with the rest when a
+    good one of that name is at the top of your folder for this system or another, or in the app's folder. More than three of
+    them share a note, which names one.
   - A file its core looks for only beside the games isn't copied (`only_beside_rom`: MAME 2003-Plus's ROM sets, a BIOS's among
     them). Until it's in one of the system's ROM folders, a note says so: `1 file in <folder> not copied: <system> looks for it
     only beside its games; put it in <ROM folder>`.
@@ -733,8 +734,8 @@ without ([scanning.md](scanning.md#appyaml-the-mapping)). Hidden files are passe
   so a hash that isn't known says nothing. A file with the right name and size and the wrong contents isn't noticed.
 - **A folder the device won't list,** yours or the app's, is a note, and what depends on it is left alone.
 - **`--move-files` leaves them alone:** a folder that holds one of an app's system-files places is never moved from ([Moving
-  files when a folder changes](#moving-files-when-a-folder-changes)). The one it can't know is a DS set you picked outside
-  `folders.system_files`: nothing in Android's grant table says what a picked folder is for.
+  files when a folder changes](#moving-files-when-a-folder-changes)). Nor is one that holds any folder you picked in an
+  app: nothing in Android's grant table says what it's for, and a DS set looks like any other.
 
 ## When the app is newer than its mapping
 
`````

- [ ] **Step 2: The tests**

<!-- diff 8-tests -->
`````diff
diff --git a/tests/test_settings_system_files.py b/tests/test_settings_system_files.py
index 8254384..a331705 100644
--- a/tests/test_settings_system_files.py
+++ b/tests/test_settings_system_files.py
@@ -1069,6 +1069,7 @@ BOOT = 2 * MIB
     ({"dc_boot.bin": MIB, "dc/dc_boot.bin": BOOT}, {}, 0, [too_deep("dc/dc_boot.bin", "dc_boot.bin")]),  # not a good one
     ({"dc/dc_boot.bin": BOOT}, {"dc_boot.bin": BOOT}, 0, [not_looked_for("1 file")]),  # the app has a good one
     ({"dc/dc_boot.bin": BOOT}, {"dc_boot.bin": 0}, 0, [too_deep("dc/dc_boot.bin", "dc_boot.bin")]),
+    ({"dc/dc_boot.bin": MIB, "dc/naomi.zip": 0}, {}, 0, [not_looked_for("2 files")]),  # no good where it would go either
 ])
 def test_a_file_the_app_looks_for_in_a_deeper_folder_is_said_to_be_there(tmp_path, yours, theirs, copies, said):
     files = {f"{BIOS}/sega_dreamcast/{name}": size for name, size in yours.items()} | {f"{DATA}/{name}": size for name, size in theirs.items()}
@@ -1491,21 +1492,39 @@ def test_a_set_in_capitals_is_not_the_set_the_app_looks_for(tmp_path, app):  # i
     assert said_of(b.step.plan(b.run, b.earlier)) == ([], [incomplete(app, NDS, wrong)], [])
 
 
-def test_move_files_never_moves_a_data_folder_that_holds_a_dsi_set_you_picked(tmp_path):
-    """PPSSPP's data in `Emulation`, and melonDS's DSi folder picked inside it."""
-    old, nand = f"{STORAGE}/Emulation", f"{STORAGE}/Emulation/dsi/nand.bin"
+@pytest.mark.parametrize("folder, file, others, holds", [
+    ("dsi", "nand.bin", [], "melonds's bios_dsi"),
+    ("dsi", "nand.bin", ["BIOS/nintendo_ds"], "a folder picked in melonds"),  # which holds a `nand.bin` too, so reap can't tell which is the DSi's
+    ("ds", "bios7.bin", [], "a folder picked in melonds"),  # and nothing marks a DS set
+])
+def test_move_files_never_moves_a_data_folder_that_holds_a_folder_you_picked(tmp_path, folder, file, others, holds):
+    """PPSSPP's data in `Emulation`, and one of melonDS's BIOS folders picked inside it."""
+    old, theirs = f"{STORAGE}/Emulation", f"{STORAGE}/Emulation/{folder}/{file}"
     config = enabled("sony_playstation_portable", nintendo_ds="melonds") + "apps: {ppsspp: {data_folder: Emulators/PPSSPP}}\n"
-    melon = rom_bench(tmp_path / "melon", "melonds", config, grants=["primary%3AEmulation%2Fdsi"])
+    melon = rom_bench(tmp_path / "melon", "melonds", config)
+    picks(melon, f"Emulation/{folder}", *others)
     dev = melon.dev
+    dev.remote_files.update({f"{STORAGE}/{other}/nand.bin": b"n" for other in others})
     install(dev, "org.example.ppsspp", 34, "1.0", uid=10161)
     dev.grant_table += f"  * UID 10161 holds:\n    UriPermission{{1a2b {TREE}primary%3AEmulation [user 0]}}\n"
-    dev.remote_files.update({nand: b"n", f"{old}/PSP/SYSTEM/ppsspp.ini": b"[General]\n", f"{old}/PSP/SYSTEM/controls.ini": b"[ControlMapping]\n"})
+    dev.remote_files.update({theirs: b"n", f"{old}/PSP/SYSTEM/ppsspp.ini": b"[General]\n", f"{old}/PSP/SYSTEM/controls.ini": b"[ControlMapping]\n"})
     apps = [*melon.earlier["apps"].data, planned(tmp_path, "ppsspp", "org.example.ppsspp", target_sdk=34, permissions=())]
     b = bench(tmp_path / "both", dev, apps, config=config, step=SettingsStep(move_files=True))
     plan = b.step.plan(b.run, b.earlier)
-    assert of(plan, "move") == [] and any("also holds melonds's bios_dsi" in note for note in plan.notes)
+    assert of(plan, "move") == [] and any(f"also holds {holds}: " in note for note in plan.notes)
     b.step.apply(b.run, plan, b.earlier)
-    assert nand in dev.remote_files
+    assert theirs in dev.remote_files
+
+
+@BOTH_APPS
+def test_folders_of_your_own_that_you_picked_are_left_alone(tmp_path, app):
+    mine = ["One", "Two"]  # two DSi sets: WatermelonDS takes several profiles
+    b = nds_bench(tmp_path / "two", app, {**DSI_FILES, **{f"{STORAGE}/{folder}/nand.bin": 1 for folder in mine}}, mine)
+    assert said_of(b.step.plan(b.run, b.earlier)) == ([], [], [])
+    inside = "BIOS/nintendo_ds/mine"  # one in the DS set's folder
+    files = {path.replace(f"{NDS}/dsi", f"{STORAGE}/{inside}"): size for path, size in DSI_FILES.items()}
+    b = nds_bench(tmp_path / "inside", app, files, [inside])
+    assert said_of(b.step.plan(b.run, b.earlier)) == ([], [], [])
 
 
 @BOTH_APPS
@@ -1709,3 +1728,40 @@ def test_a_set_on_a_card_is_picked_there(tmp_path):
     b = rom_bench(tmp_path, "watermelonds", enabled("nintendo_ds") + f"settings: {{folders: {{system_files: {card}}}}}\n")
     b.dev.remote_files.update({path.replace(BIOS, card): bytes(size) for path, size in DS_FILES.items()})
     assert [pick.split(" as ")[0] for pick in bios_picks(b.step.plan(b.run, b.earlier))] == [f"{card}/nintendo_ds"]
+
+
+def test_flycasts_two_systems_share_a_folder_and_naomi_needs_its_bios(tmp_path):
+    """Flycast as shipped, with the folder its first run makes."""
+    dev = nova_device()
+    dev.switch = "1"
+    install(dev, "org.example.flycast", 34, "1.0", uid=10160)
+    own, yours = f"{STORAGE}/Android/data/org.example.flycast/files/data", f"{BIOS}/sega_dreamcast"
+    dev.remote_dirs.add(own)
+    dev.remote_files.update({f"{yours}/dc_boot.bin": bytes(2 * MIB), f"{yours}/dc/vmu.bin": b"v"})
+    apps = [planned(tmp_path, "flycast", "org.example.flycast", target_sdk=34, permissions=())]
+    b = bench(tmp_path, dev, apps, config=enabled("sega_dreamcast", "sega_naomi"), step=SettingsStep(apps=Apps()))
+    folders = f"{BIOS}/sega_naomi, {own} or {STORAGE}/ROMs/naomi"
+    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [
+        copied(yours, own, 1, "flycast"),
+        warned("flycast", f"sega_naomi may not work without naomi.zip or naomi.7z: none in {folders}")]
+    dev.remote_files[f"{STORAGE}/ROMs/naomi/naomi.zip"] = b"zip"  # beside the games
+    assert of(b.step.plan(b.run, b.earlier), "warning") == []
+
+
+def test_a_flycast_that_has_not_run_gets_its_files_after_you_open_it(tmp_path):
+    """Its first run asks for a tap, so reap doesn't open it for the folder."""
+    dev = nova_device()
+    dev.switch = "1"
+    install(dev, "org.example.flycast", 34, "1.0", uid=10160)
+    own, yours = f"{STORAGE}/Android/data/org.example.flycast/files/data", f"{BIOS}/sega_naomi"
+    dev.remote_files[f"{yours}/naomi.zip"] = b"zip"
+    apps = [planned(tmp_path, "flycast", "org.example.flycast", target_sdk=34, permissions=())]
+    b = bench(tmp_path, dev, apps, config=enabled("sega_naomi"), step=SettingsStep(apps=Apps()))
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "copy", "warning") == [copied(yours, own, 1, "flycast")]
+    assert f"flycast: its system files are copied once it has made {own}" in plan.notes
+    waits = Outcome(True, f"flycast: {own} isn't there yet; open flycast once and leave it, then run again", pending=True)
+    assert waits in b.step.apply(b.run, plan, b.earlier) and not any(c.startswith("monkey") for c in dev.commands)
+    dev.remote_dirs.add(own)
+    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
+    assert dev.remote_files[f"{own}/naomi.zip"] == b"zip"
`````

- [ ] **Step 3: See them fail**

Run: `uv run --isolated --python 3.13 pytest -q`
Expected: 7 failed, 2060 passed, 1 skipped: no `copy` line for Flycast, and the three corrections.

- [ ] **Step 4: The code**

<!-- diff 8-code -->
`````diff
diff --git a/src/reap/data/apps/flycast.yaml b/src/reap/data/apps/flycast.yaml
index 9ab7a34..378c4da 100644
--- a/src/reap/data/apps/flycast.yaml
+++ b/src/reap/data/apps/flycast.yaml
@@ -8,6 +8,14 @@ binds:
   file: pad_map
   encoder: flycast_binding
   slots: {south: [btn_a], east: [btn_b], west: [btn_x], north: [btn_y]}
+system_files:
+  bios:  # one folder for both systems, where it keeps its saves too; it looks at that folder's top alone
+    systems:
+      sega_dreamcast: {}
+      sega_naomi:  # unless the game's own set, or its parent's, holds the BIOS
+        needs: [[{name: naomi.zip}, {name: naomi.7z}]]
+        source: "core/hw/naomi/naomi_cart.cpp:193-210, core/oslib/oslib.cpp:168-196 at 5aa091fd"
+        beside_rom: true
 settings:
   hotkeys.menu:         {route: file, file: pad_map, key: [btn_menu], encoder: flycast_binding}
   hotkeys.save_state:   {route: file, file: pad_map, key: [btn_quick_save], encoder: flycast_binding}
diff --git a/src/reap/settings/files.py b/src/reap/settings/files.py
index a97cc8a..52f07c5 100644
--- a/src/reap/settings/files.py
+++ b/src/reap/settings/files.py
@@ -67,7 +67,8 @@ class AppWork:
     outcome in `apply`. `moves` are the folders a place leaves that hold anything
     (writing.md#moving-files-when-a-folder-changes): `plan` warns about them, and `apply --move-files` moves them.
     `located` maps each place reap located to its folder or file, and `moving` each place a key or a pick moves to the
-    folder it moves to: what tells a folder that holds only the moving place from one another place shares. `copies` are
+    folder it moves to: what tells a folder that holds only the moving place from one another place shares, with `picked`,
+    the folders you picked in the app that reap can't tell the place of. `copies` are
     the system files to copy to the app, and `warnings` what `plan` warns about them."""
 
     key: str
@@ -85,6 +86,7 @@ class AppWork:
     moves: list[FolderMove] = field(default_factory=list)
     located: dict[str, str] = field(default_factory=dict)
     moving: dict[str, str] = field(default_factory=dict)
+    picked: list[str] = field(default_factory=list)
     copies: list[Copies] = field(default_factory=list)
     warnings: list[str] = field(default_factory=list)
 
diff --git a/src/reap/settings/moving.py b/src/reap/settings/moving.py
index 9838984..b1316fe 100644
--- a/src/reap/settings/moving.py
+++ b/src/reap/settings/moving.py
@@ -222,9 +222,9 @@ def _roms_in(folder: FolderMove, roots: list[str], names: set[str]) -> str | Non
 
 
 def _holds(apps: Apps, folder: FolderMove, works: list[AppWork], yours: dict[str, str]) -> str | None:
-    """What else the folder a place leaves holds, outside the folder it moves to: one of your folders, or a place
-    of any app in this run that is neither the moving place, a place inside it, nor moving to the same folder.
-    None when it holds only the moving place."""
+    """What else the folder a place leaves holds, outside the folder it moves to: one of your folders, a place of any
+    app in this run that is neither the moving place, a place inside it, nor moving to the same folder, or a folder you
+    picked in an app, whatever it is for (a DS BIOS set looks like any other). None when it holds only the moving place."""
 
     def other(path: str) -> bool:
         return _inside(path, folder.old) and not _inside(path, folder.new)
@@ -240,6 +240,8 @@ def _holds(apps: Apps, folder: FolderMove, works: list[AppWork], yours: dict[str
             if work.key == folder.app and (place == folder.place or within(facts, place, folder.place)):
                 continue
             return f"{work.key}'s {place}"
+        if any(other(path) and (work.key, path) != (folder.app, folder.old) for path in work.picked):
+            return f"a folder picked in {work.key}"
     return None
 
 
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index 1041ce7..42575cd 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -292,6 +292,8 @@ class SettingsStep:
             work.moves = [folder for folder in work.moves if folder.by != "key" or folder.new in keyed]
             work.files = _keeping(work.files, held)
             work.located = reads.found()
+            known = set(work.located.values())
+            work.picked = [grant for grant in reads.ctx.grants if grant not in known and reads.exists(grant)]
             work.problems += [problem for problem in reads.problems.values() if problem not in work.problems]
         else:  # every setting by hand, so no file per folder: a system's own settings don't reach it
             work.notes += [note.text for note in _no_folder_notes(run.values, self.settings, key)]
diff --git a/src/reap/settings/system_files.py b/src/reap/settings/system_files.py
index c6809cd..e9e7b4e 100644
--- a/src/reap/settings/system_files.py
+++ b/src/reap/settings/system_files.py
@@ -142,7 +142,7 @@ class _Filling:
     clashes: list[_Clash] = field(default_factory=list)
     coming: _Files = field(default_factory=dict)
     sought: list[tuple[str, int]] = field(default_factory=list)
-    over: list[tuple[SystemFeed, str, list[str]]] = field(default_factory=list)
+    over: list[tuple[SystemFeed, str, _Files]] = field(default_factory=list)
     folders: dict[str, bool] = field(default_factory=dict)
 
     def __post_init__(self) -> None:
@@ -251,8 +251,8 @@ def _picked(place: Place) -> bool:
 
 
 def _less(source: str, mine: _Files, others: list[str]) -> _Files:
-    """Your files in `source` less those in a folder inside it that is one of `others`, those the system's other entries take
-    (`dsi`)."""
+    """Your files in `source` less those in a folder inside it that is one of `others`: those the system's other entries take
+    (`dsi`), and any you picked."""
     inner = [other for other in others if _inside(other, source) is not None]
     return {name: size for name, size in mine.items() if all(_inside(f"{source}/{name}", other) is None for other in inner)}
 
@@ -264,17 +264,18 @@ def _picks(
     """A place you pick in Android's picker: your folder for the system, `source`, once it holds every file the app looks for
     there (the place's `holds`), since the app takes no part of a set. Where some are there and not all as they must be, or
     yours is picked already, a warning says what's wrong, and notes say which of your files aren't used. One the picker
-    refuses is a note and no more. Nothing is said where reap can see one of your own picked, by the place's marker.
+    refuses is a note and no more. Nothing is said where reap can see one of your own picked, by the place's marker, nor of
+    the files in a folder inside yours that you picked.
     `folders` are your folder for the system and those in it that its entries take: another's is none of your own, and what
     it holds is not counted here."""
     place, others = reads.facts.places[name], {folder.casefold() for folder in folders} - {source.casefold()}
-    grants = [grant for grant in reads.ctx.grants if _plain(grant).casefold() not in others]
+    grants = [grant for grant in map(_plain, reads.ctx.grants) if grant.casefold() not in others and reads.exists(grant)]
+    picked = source.casefold() in {grant.casefold() for grant in grants}
+    if not picked and place.marker is not None and any(reads.exists(f"{grant}/{place.marker}") for grant in grants):
+        return []
     ctx = replace(reads.ctx, folders={**reads.ctx.folders, place.purpose: source}, grants=grants)
-    located = locate(ctx, name)
-    picked = located.how in ("grant", "key")  # its marker in your folder says only that you supplied it
-    if picked and (located.path or "").casefold() != source.casefold():
-        return []
-    mine = _less(source, mine, folders)
+    located = locate(ctx, name)  # its marker in your folder says only that you supplied it
+    mine = _less(source, mine, [*folders, *grants])
     mover = next(mover for mover in place.moved_by if mover.by == "picker")
     pick = _by(ctx, name, place, mover, located, source, f"folders.system_files.{system}.{name}")
     if isinstance(pick, Note) and mine and not picked:  # refused; a grant on yours says it isn't
@@ -415,20 +416,21 @@ def _sought(folder: _Filling, feed: SystemFeed, source: str, mine: _Files) -> _F
         return mine
     found = {name: size for name, size in mine.items() if _looks_for(folder, feed, _in_place(name, feed.into))}
     folder.sought += [(_in_place(name, feed.into), size) for name, size in found.items()]
-    folder.over.append((feed, source, sorted(name for name in mine if name not in found)))
+    folder.over.append((feed, source, {name: size for name, size in sorted(mine.items()) if name not in found}))
     return found
 
 
-def _passed_over(app: str, folder: _Filling, feed: SystemFeed, source: str, over: list[str], done: str) -> list[str]:
+def _passed_over(app: str, folder: _Filling, feed: SystemFeed, source: str, over: _Files, done: str) -> list[str]:
     """The notes on your files the app doesn't look for, which aren't `done`: `copied`, or `used` in a folder you pick. One counts
-    them. One that has a name it looks for, but is in a deeper folder of yours, is said by itself, or in one note for them all
-    where there are many (`_ONE_EACH`), unless a good one of that name is at the top of your folder for a system, or in the
-    app's."""
-    good = {
-        name.casefold() for name, size in [*folder.held.items(), *folder.sought]
-        if any(item.fits(size) for item in folder.known if item.name.casefold() == name.casefold() or item.named(name))
-    }
-    lasts = {name: posixpath.basename(name) for name in over}
+    them. A good one with a name it looks for, but in a deeper folder of yours, is said by itself, or in one note for them all
+    where there are many (`_ONE_EACH`), unless another good one of that name is at the top of your folder for a system, or in
+    the app's."""
+
+    def fits(name: str, size: int) -> bool:
+        return any(item.fits(size) for item in folder.known if item.name.casefold() == name.casefold() or item.named(name))
+
+    good = {name.casefold() for name, size in [*folder.held.items(), *folder.sought] if fits(name, size)}
+    lasts = {name: posixpath.basename(name) for name, size in over.items() if fits(posixpath.basename(name), size)}
     deeper = {name: last for name, last in lasts.items() if last.casefold() not in good and _looks_for(folder, feed, last)}
     looks = [*folder.holds, *(item for group in feed.needs for item in group)]
     if len(deeper) > _ONE_EACH:
`````

- [ ] **Step 5: See everything pass**

Run at the same time: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: 2067 passed, 1 skipped, on each.

- [ ] **Step 6: Commit**

```bash
git add -A docs src tasks tests
git commit -m "Flycast: your Dreamcast and NAOMI files are copied where it looks, and NAOMI's BIOS is missed when it isn't there"
```

### Task 9: Closing

**Built in `c01b1f3`, with 27 corrections to the branch's docs. The whole-branch review's and this task's findings are fixed in `f5ba8eb`, `4ccf0d6` (`apply`'s copies in `settings/copying.py`), `60b287b`, `c87c00b` and `a349e41`.**

`spec.md` gains the term, and system files leave its planned list; the device checks take numbers 46 to 51; five backlog lines are done, one is cut to what's left of it, and four are new; the research's row for DuckStation has the sizes its source takes.

**Files:**
- Modify: `docs/spec.md`, `docs/topics/devices.md`, `tasks/2026-12-22-system-files-research.md`, `tasks/backlog.md`, `tasks/2026-12-22-system-files-design.md`

- [ ] **Step 1: The docs and the backlog**

<!-- diff 9-docs -->
`````diff
diff --git a/docs/spec.md b/docs/spec.md
index e1eaf13..b4f67cd 100644
--- a/docs/spec.md
+++ b/docs/spec.md
@@ -53,6 +53,7 @@ checked, and on which device.
   `reap-scan` records.
 - **Place:** a folder or file of an app that reap finds or changes. A folder's **purpose** says what reap
   uses it for: `data`, `roms`, `bios`, `saves`, `states` or `firmware`.
+- **System files:** the BIOS, firmware and disk images an emulator needs, which you supply.
 - **Stored scan:** `<app>.scan.json`, an app's places and keys, and for a frontend such as ES-DE the systems
   it lists, as `reap-scan` read them from its source at a release.
 - **Mapping:** `<app>.yaml`, for one app, the **route** each setting takes to reach it: a file reap writes,
@@ -280,6 +281,8 @@ checked, and on which device.
   - A folder that only the app's own picker can grant is an instruction. reap creates each folder it
     moves a place to first, before the pick or the key that moves it. An app that takes its ROM folder by a pick, or
     by hand, is asked for each enabled system's own, such as `ROMs/gc`.
+  - Your system files are copied where each app looks for them, never over a file already there. An app that takes them
+    only through its own screens is an instruction.
   - A setting reap can't write itself is listed with what to do, once for each value it takes.
   - reap keeps a copy of every file before it first changes it.
 - **Why:** it's the same promise as installing:
@@ -327,9 +330,6 @@ where the check points.
 These list what each feature does and why. How it works is decided when each one is specified. Both
 build on features 12–14.
 
-- **System files:** the BIOS, firmware and disk images you supply reach every place each app looks for
-  them (an app may look in several), so the systems that need them start. Until then `plan` says where
-  each app expects them (feature 12).
 - **Display:** aspect ratio, scaling, filters, shaders and resolution scale, for each app and each
   core, added as settings ([settings.md](topics/settings.md#adding-a-setting)), so each system
   looks and runs right on each chipset.
diff --git a/docs/topics/devices.md b/docs/topics/devices.md
index fcee179..99e6ba1 100644
--- a/docs/topics/devices.md
+++ b/docs/topics/devices.md
@@ -183,6 +183,12 @@ ES-DE's gamelists, on the Nova; those from 19 on wait on the RP5, where each app
 | 43 | hakuX's first start asks only for the games folder | Start hakuX on a device it has never run on. One setup screen asks for the folder; at most one dialog follows, recommending a Turnip GPU driver, and can be dismissed. | The mapping's `first_run` is corrected. |
 | 44 | A launch from ES-DE before hakuX's setup opens the setup | Start an Xbox game from ES-DE before picking a games folder in hakuX. | None needed: `plan` lists the pick either way. The answer goes into what `plan` says about the first run. |
 | 45 | The Back button opens hakuX's menu | In a game, press Back on the RP5. | Leaving a game and saving a state then need another way in, and hakuX's row in [scanning.md](scanning.md#starting-facts) is corrected. |
+| 46 | adb can list, compare and copy files | `adb shell "find /storage/emulated/0/BIOS -type f -exec stat -c '%s %n' {} +"` prints each file's size and path, and `cmp -s` on two files answers by its exit code. On internal storage and on a card, `cp A T && stat -c %s T` prints the copy's size, `mv -n T P` gives it a free name and leaves both files alone where `P` is there, and `ls` finds a file asked for in another case on both ([writing.md](writing.md#system-files)). | List with `ls -lR`, compare sizes alone, and look for `P` again just before a plain `mv`. |
+| 47 | A core reads a file reap copied | With a Sega CD and a Saturn BIOS in `BIOS/sega_cd` and `BIOS/sega_saturn`, `reap apply` copies them into RetroArch's system folder. Start a game of each. | The copy needs another way in, such as RetroArch's own. |
+| 48 | An app reads a file adb put in its own storage, and still saves beside it | Open a fresh Flycast once. With `naomi.zip` in `BIOS/sega_naomi` and no copy beside the games, run `reap apply`. Start a NAOMI game, leave it, and look for its `.nvmem` in the same folder. | Flycast's becomes a pick. |
+| 49 | ARMSX2's setup takes the folder reap names | Pick `BIOS/sony_playstation_2` on the BIOS page of its setup. A BIOS appears in `Android/data/com.armsx2/files/bios`, the next `plan` no longer asks, and a game starts. | The instruction is recorded like any other pick. |
+| 50 | WatermelonDS starts with a BIOS of yours | Pick `BIOS/nintendo_ds` where the instruction says, with Use custom BIOS and firmware on, and start a game. The instruction's menu path is right, and `BIOS/nintendo_ds/dsi` can be picked as a DSi profile. With `bios7.bin` renamed `BIOS7.BIN`, the app doesn't take the folder. | The path in its mapping changes, or case stops counting for a folder you pick. |
+| 51 | Where DuckStation takes its BIOS | Find the BIOS setting, and whether it takes a folder or a file. | Its line names the folder and no more. |
 
 ### Results
 
diff --git a/tasks/2026-12-22-system-files-research.md b/tasks/2026-12-22-system-files-research.md
index 1cd42cf..7ee4f00 100644
--- a/tasks/2026-12-22-system-files-research.md
+++ b/tasks/2026-12-22-system-files-research.md
@@ -76,7 +76,7 @@ on), **none**. Where the app looks: RetroArch's `system/` is its `bios` place (s
 | 38 | `snk_neo_geo_pocket_color` | RetroArch / `mednafen_ngp` | none | — | — | info, docs |
 | 39 | `sony_playstation_2` | ARMSX2 | **required**: its setup can't be finished without one | any file name; 4 to 8 MiB; recognised by its contents. `.nvm` and `.mec` files of the same name go with it | `Android/data/com.armsx2/files/bios`, fixed, wherever its data folder is. **Setup's BIOS page has you pick a folder and copies every BIOS at the top of it in** (not from subfolders), then selects the first by name | R1; read again: `OnboardingViewModel.kt:236-282`, `:381-386`, `pcsx2/ps2/BiosTools.cpp:18-19`, `:450-477` |
 | 40 | `sony_playstation_portable` | PPSSPP | none | — | — | scan (no `bios` place), scanning.md's PPSSPP row ("no BIOS") |
-| 41 | `sony_playstation` | DuckStation | **required** (upstream DuckStation boots nothing without a BIOS image) | a PS1 BIOS (512 KiB; dat lists 22, `scph5501.bin` etc.) | **unknown**: no public Android source and no stored scan (mapping `by_hand`); upstream keeps a `bios/` folder in its user folder and a BIOS-folder setting | upstream; dat |
+| 41 | `sony_playstation` | DuckStation | **required** (upstream DuckStation boots nothing without a BIOS image) | a PS1 BIOS: 512 KiB, a PS2 image (4 MiB) or the PS3's `ps1_rom.bin` (4,089,584 bytes), as the desktop version takes (`src/core/bios.h:24-26`, `bios.cpp:194` at `a3ebf773`); dat lists 22, `scph5501.bin` etc. | **unknown**: no public Android source and no stored scan (mapping `by_hand`); upstream keeps a `bios/` folder in its user folder and a BIOS-folder setting | upstream; dat |
 
 **Counts:** required 9 (#8, 13, 16, 27, 32, 33, 35, 39, 41), per game 1 (#1), optional 17, none 14; 41 in all. Of the 9
 required, 6 are on RetroArch (ColecoVision, TurboGrafx-CD, Famicom Disk System, Sega CD, Saturn, Neo Geo), and the others
diff --git a/tasks/backlog.md b/tasks/backlog.md
index 6c900cd..bba5772 100644
--- a/tasks/backlog.md
+++ b/tasks/backlog.md
@@ -41,13 +41,6 @@ the item, and where the detail is.
 - 2026-11-09 impl-09 → invoking copy-library from reap to copy a library (the user, 2026-10-14: reap may call it later);
   not designed. The folder table's import is the only use of copy-library's data. (plans/2026-11-08-impl-09-design.md,
   "Not in this plan")
-- 2026-10-20 impl-08 design → the system-files design: the user's framing. "System files" is the umbrella (BIOS, firmware,
-  disk images); apps need several places for them (Dolphin's region boot files, the Xbox emulators' disk image and other
-  files; melonDS's DS and DSi sets share file names, and `nintendo_dsi` is no system id); copy-library will copy system
-  files to destinations, so the choice is a central `system_files/<system>/`, with reap pointing an emulator at the
-  system's folder where it supports that or copying the files where it doesn't; `folders.bios` likely renamed. Until
-  then reap writes no `bios` or `firmware` place and `plan` notes where each app expects them.
-  (plans/2026-10-20-impl-08-design.md, decision 9)
 - 2026-10-20 impl-06: Task 5 of `plans/2026-10-19-impl-06-model-probe.md`, the device probe for an app with no public
   source (`reap-scan apps probe`, `Source`'s device form, format 6, `accept --reviewed`), was not run: the user wanted
   "configure these manually" without a probe, which the `by_hand` mapping block now gives DuckStation and NetherSX2.
@@ -196,9 +189,6 @@ the item, and where the detail is.
 - 2026-10-17 impl-07 → a small change on `main` now that scanner-sweep merged: the scan report's line for a
   mapping's `first_run`/`chords` `checked_on` that no longer matches the scanned version (design decision 10,
   `scan/compare.py`).
-- 2026-10-15 melonds-scanner → the system-files design: melonDS's BIOS folders are used only while `use_custom_bios`
-  is on or the console is DSi; the user put that "in use" condition with the BIOS placement spec.
-  (tasks/2026-10-15-melonds-scanner.md)
 - 2026-10-15 ppsspp-scanner, melonds-scanner → phase 3's routes: stored defaults that aren't what a device shows
   (melonDS's and WatermelonDS's `theme` and `enable_jit`, the random MAC; PPSSPP's 58 touch `Show…` keys store none);
   WatermelonDS's receiver writes `frame_limit_speed_multiplier` as `1.0` where the stored value is `1`.
@@ -232,10 +222,9 @@ the item, and where the detail is.
   line, and `where[bios_dsi]` names only the verifier row; no test for `BiosPick.__post_init__`'s ValueError or for
   the code shape with the profile getter missing; the rc3 sweep test repeats the base one. All zero incidence at rc3.
   (tasks/2026-10-17-watermelonds-rc3-run.md)
-- 2026-10-18 watermelonds-rc3 → the system-files design: rc3 keeps several DSi profiles (`DSiProfileSettings.profiles[]`,
-  each folder holding `nand.bin` in the grant table) while the scan has one `bios_dsi` place; impl-08 writes no `bios`
-  place, so this waits for that design. How a `string_set` value is written stays open: `apps.<app>.raw` validates
-  it as a list of text, and no file reap writes holds one yet. (tasks/2026-10-17-watermelonds-rc3-run.md)
+- 2026-10-18 watermelonds-rc3 → the plan that writes raw keys: how a `string_set` value is written stays open:
+  `apps.<app>.raw` validates it as a list of text, and no file reap writes holds one yet.
+  (tasks/2026-10-17-watermelonds-rc3-run.md)
 - 2026-10-18 watermelonds-rc3 → docs, anyone: the hotkey count is stated in two topic docs (scanning.md's WatermelonDS
   row and writing.md's hotkeys bullet), against "every fact lives in one topic doc". (tasks/2026-10-17-watermelonds-rc3-run.md)
 - 2026-10-18 watermelonds-rc3 → anyone, the run's records: the plan copy's Task 1 and Task 2 counts (plan:243, :403)
@@ -254,8 +243,6 @@ the item, and where the detail is.
   all "optional" or "none" (6, 9, 14, 17-19, 23, 26, 29-31 and the four cores with no info entry). The docs were wrong for
   two of the cores read in source, so a system of these that won't start on the RP5 is first a question for its core's
   source. (tasks/2026-12-22-system-files-research.md)
-- 2026-12-22 system-files plan → Flycast's stage 2: once its `first_run` says `tap`, reap won't open a fresh Flycast for the folder
-  its BIOS goes in, so NAOMI's is copied on the `apply` after you've opened it. (plans/2026-12-22-system-files.md, "Known limits")
 - 2026-12-22 system-files plan → whoever updates a core: a `needs` entry in a mapping's `system_files` block can go stale, and
   no scan compares it with the core's source. (plans/2026-12-22-system-files.md, "Known limits")
 - 2026-12-22 system-files design → a later plan, if `plan` should list every optional file a core knows: import the core info
@@ -279,9 +266,6 @@ the item, and where the detail is.
 - 2026-12-22 ppsspp-2-0-2 → phase 6, on the RP5 with PPSSPP 2.0.2: after the first-run pick both ini files are there with no
   further tap; Select+R1 saves a state without also pressing R; `plan` is empty after `apply` and after PPSSPP has saved
   its files. (tasks/2026-12-22-ppsspp-2-0-2.md)
-- 2026-12-22 hakux-research, for the system-files plan: hakuX needs no BIOS; three optional console dumps can reach it
-  through `Android/data/com.rfandango.haku_x/files/x1box/`, and `holds.sizes`, a list of exact sizes, can't state its
-  `bios.bin`'s range (256 KiB to 4 MiB). (tasks/2026-12-22-hakux-research.md)
 - 2026-12-22 hakux-plan → the next change to the Android readers: a scan doesn't notice a Gradle flavor in a second file
   (`apply(from = …)`) or source added with `java.srcDir(…)`, and takes a `Bundle`'s `putBoolean`/`getInt` in a code
   file for a preference's (it shows as New). (plans/2026-12-22-hakux-scanner.md, "What the scanner doesn't see")
@@ -583,8 +567,6 @@ From the Dolphin design, 2026-12-22 (R2 of the GC/PS2 goal):
 - 2026-12-22 dolphin run: Dolphin draws its on-screen buttons over a game by default even with a pad mapped
   (`[Android] ShowInputOverlay`); no setting of reap's covers it. (src/reap/data/apps/dolphin.scan.json)
 - 2026-12-22 dolphin run: `docs/topics/writing.md`'s list of apps with no `binds` doesn't name hakuX.
-- 2026-12-22 system-files plan: a DS set picked outside `folders.system_files` isn't known to be one, so `--move-files` can move it with
-  the folder it's in, as it can today. (plans/2026-12-22-system-files.md, "Known limits")
 - 2026-12-22 system-files plan: a file whose name has a line break in it isn't copied right; that system's copy fails.
   (plans/2026-12-22-system-files.md, "Known limits")
 - 2026-12-22 system-files plan: a folder standing where a system file should go is listed again on every run.
@@ -601,3 +583,13 @@ From the Dolphin design, 2026-12-22 (R2 of the GC/PS2 goal):
 - 2026-12-22 system-files Task 6 (older than its plan): with `--move-files`, when an app can't be closed before its files move and
   the device is still there, the outcome says the device was lost (`not attempted: the device was lost`). The key that names the new
   folder isn't written, and no outcome says so. (src/reap/settings/moving.py, `_move_folders`)
+- 2026-12-22 system-files Task 8: `places.py` (`_grant`, `move`) compares folders exactly, where Android's shared storage doesn't look at
+  case: with ES-DE's data folder picked as `es-de` and `data_folder: ES-DE`, `plan` asks once for a pick that is made already.
+  (src/reap/settings/places.py)
+- 2026-12-22 system-files Task 8: `--move-files` moves `Old/SNES`, games included, where it leaves `Old/snes` alone: a system's folder is known
+  by its exact name, since a data folder named `PS2` or `PSP` would otherwise never move. (src/reap/settings/moving.py, `_roms_in`)
+- 2026-12-22 system-files Task 8 (older than its plan): two places, one inside the other, that both move to one folder with `--move-files`: with
+  PPSSPP's data in `Emu/PPSSPP`, RetroArch's saves in `Emu/PPSSPP/saves` and both wanted in `All`, the saves end up in `All/saves`, where
+  RetroArch doesn't look, and nothing says so. (src/reap/settings/moving.py, `_holds`)
+- 2026-12-22 system-files Task 3: for an app set by hand, `plan` names your system-files folder even when Android's picker would refuse it,
+  and an empty file in it gets only the "none in" warning. (src/reap/settings/wanted.py, `_by_hand`)
`````

- [ ] **Step 2: Read each changed section of `docs/` against the code,** and `docs/architecture.md`'s row for the module against its functions.

- [ ] **Step 3: See everything pass**

Run at the same time: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: 2101 passed, 1 skipped, on each.

- [ ] **Step 4: The task file's status and progress,** stamped from `date`.

- [ ] **Step 5: Commit**

```bash
git add -A docs tasks
git commit -m "system files: specified as built; device checks 46 to 51"
```

## After the tasks

- The whole branch is reviewed before it is reported ready.
- Device checks 46 to 51 belong to the RP5 run. Checks 46 and 47 come first: they are what copying rests on.

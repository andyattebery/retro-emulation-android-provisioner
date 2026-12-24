# Display Plan 3, ARMSX2's and hakuX's Settings: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
> Every subagent runs on Opus. Each implementer commits its own task on this branch.

**Goal:** `reap-scan` reads every setting ARMSX2 keeps in its one JSON value, and what the app itself shows of a setting: its
label, its values, and where in the app it is. For hakuX that is its settings screen, for ARMSX2 its Renderer tab. With
plan 2 on the branch, it reads each app's 1x size too.

**Architecture:** One new module, `reap.scan.apps.kotlin`, finds the calls, lists and texts of a Compose settings screen.
hakuX's scanner and a new `reap.scan.apps.armsx2settings` each know which of those calls are settings. A key in a stored
scan gains one field, `menu_path`: the titles above the setting in the app.

**Tech Stack:** Python ≥ 3.11, PyYAML, pytest, `git` 2.45+ (maintainers only).

**Spec:** `plans/2026-12-23-display-3-armsx2-hakux-design.md`, whose three questions the user answered on 2026-12-23 ("Yes,
all three"). It details sections 3, 4 and 6 of `plans/2026-12-22-display-first-pieces-design.md`, which is on branch
`claude/display-research-6a517d` (`c0e3bf2`) until that merges. Each fact with its file and line is in
`tasks/2026-12-23-display-3-armsx2-hakux.md`.

**Not in this plan:** anything that uses these facts (plan 4: the settings, their by-hand lines, the ceilings); the labels
of ARMSX2's other tabs; `menu_path` for the other seven apps; `src/reap/settings/`, which another thread is changing; a
device.

**Status: built 2026-12-24;** approved 2026-12-23 ("Approve"). The run's record, with the rulings made on the way, is
`tasks/2026-12-23-display-3-armsx2-hakux-run.md`. The code below was run in a scratch copy of this branch at `aa92ad5`, where
`main` is merged in with display plans 1 and 2 and the smaller test suite: each task's commit passes the whole suite on both
Pythons, and is what the branch has. A reviewer who saw only this file and the sources followed an earlier state of it; its ten
findings are in.

**Changed since the user approved it,** the first two to fit that `main`:
- **Fewer tests.** `main` lost 300 tests that repeated others or restated data, on the user's word, and this plan's own were
  held to the same: a script planted 201 faults in the new code, and the tests notice the same 172 with five fewer of
  them. The five are three that never were the only one to notice something, and a case for each line a 1x size rests on,
  where one an app is now left, as in plan 2.
- **An edit to a test that is gone is gone:** the made-up key in `tests/test_appdata.py`.
- **What the Kotlin readers let by in silence is closed** (`kotlin.py`; found by Task 2's implementer and its reviewer): a
  value that goes on, or starts, on another line (`.reversed()`); a part of the screen written with braces alone
  (`HdrCard { … }`) or with types (`HdrCard<Mode>(…)`); and a function or a value declared twice, where one was taken for
  both. In Task 4, a function that both of the tab's files declare is the caller's own. Each would have stored a wrong or
  missing fact. Nothing either app has today reads differently.
- **Changes hakuX could make to its screen stop the scan now** (Task 3's implementer tried them on the real source): any
  setting the screen so much as mentions that no row read here sets, however it is changed; a heading inside an `if`, and a
  text in no row, which could be a heading; a text with a line break or two spaces; and a property, a label function or a
  value given twice. **ARMSX2's stop it too** (Task 4's implementer tried about 80): any
  setting the tab's two files read or change with no row for it; a row that may not be there, since it isn't
  straight in its section or comes after a `return`, unless it is one of the 13 listed as waiting for another setting: three
  other tabs of the app have parts that only a game's own settings show; a row given an argument the reader doesn't know, or one that changes its
  setting in two ways; a part with a lower-case name given the settings; another map of English texts; a level above the
  tab; a title that isn't one of the app's texts; another way of saving the settings; and a setting the app leaves out of
  its bug reports, as it does its one secret, that the scanner doesn't know.
- **Two tasks more,** for the reviews' small points (Task 6) and the whole branch's review (Task 7). No stored fact changes.

## Decided by the user, 2026-12-23

1. **The scan records every setting in `config.global` that is a single value.** Labels, values and `menu_path` come only
   for the Renderer tab's rows.
2. **A key says where in the app it is, in `menu_path`.**
3. **1x is the usual size:** 640x448 for ARMSX2, its NTSC mode, and 640x480 for hakuX, at its own defaults.

**One number moved since the question was asked: 261 settings, not 262.** ARMSX2 has a setting only a game can have
(`dynamicPacing`) and takes it out before it saves the global ones (`config/Settings.kt:2005`). So it is no key of
`config.global`.

## The pieces

```
 hakuX                                                                   data/apps/hakux.scan.json
   ui/settings/SettingsScreen.kt ─┐                                 ┌─►    15 of its 35 keys gain label and menu_path,
   data/AppPrefs.kt               ├─► hakux._Screen ───┐            │      5 of them values
   res/values/strings.xml        ─┘                    │            │
                                            kotlin.py: calls, lists, texts
 ARMSX2                                      Row.describe(key) ─────┤
   config/Settings.kt, ConfigStore.kt ─┐               │            │    data/apps/armsx2.scan.json
   ui/settings/RendererTab.kt,         ├─► armsx2settings           └─►    261 new keys: type and default;
     RendererBackendSection.kt         │                                   50 of them label and menu_path, 15 values
   ui/settingshub/SettingsScreen.kt,   │
   i18n/I18n.kt, bugreport/Scrubber.kt ─┘
                        what can't be followed: a scanner problem, naming the file and the line
                        what is left on purpose: LEFT, in each scanner, each entry with its reason
```

| file | what it does |
|---|---|
| `src/reap/appdata/scan.py`, `src/reap/scan/compare.py` | `Key.menu_path`, checked, stored after `label`; a report says when it changed |
| `src/reap/scan/apps/kotlin.py` (new) | reads Kotlin as text: comments out, a call's arguments, a list's items, a function's braces; and `Row`, a setting as its screen shows it |
| `src/reap/scan/apps/hakux.py` | the settings screen: 9 switches and 6 choices, each tied to its key by the property it sets |
| `src/reap/scan/apps/armsx2settings.py` (new) | `config.global`'s settings, and the Renderer tab's rows, each tied to its setting by the name it gives |
| `src/reap/scan/apps/armsx2.py` | calls it |
| both, once plan 2 is in | a `FRAME` each, for the 1x size, and the settings it depends on; `scan/apps/native.py` gains the check of those |

## What is stored

Real lines, as the scratch run wrote them:

```json
{"file": "ARMSX2.xml", "key": ["config.global", "aspectRatio"], "type": "enum", "default": "1", "values": [{"value": "0", "label": "Stretch"}, {"value": "1", "label": "Auto"}, {"value": "2", "label": "4:3"}, {"value": "3", "label": "16:9"}, {"value": "4", "label": "10:7"}, {"value": "5", "label": "21:9"}, {"value": "6", "label": "20:9"}, {"value": "7", "label": "19.5:9"}, {"value": "8", "label": "Custom"}], "label": "Display Mode", "menu_path": ["Settings", "Renderer", "Display & Resolution"]}
{"file": "ARMSX2.xml", "key": ["config.global", "fxaa"], "type": "bool", "default": "false", "label": "FXAA", "menu_path": ["Settings", "Renderer", "Display Effects"]}
{"file": "x1box_prefs.xml", "key": ["render_scale"], "type": "enum", "default": "1", "values": [{"value": "1", "label": "1x (native)"}, {"value": "2", "label": "2x"}, {"value": "3", "label": "3x"}, {"value": "4", "label": "4x"}], "label": "Resolution scale", "menu_path": ["Settings", "Graphics"]}
```

| | ARMSX2 `3.0.5` | hakuX `v1.3.0` |
|---|---|---|
| keys | 124 become 385 | 35, as before |
| of them with `label` and `menu_path` | 50 | 15 |
| with `values` | 15 | 5, which become `enum` (four were `string`, `render_scale` was `int`) |
| with no default | 4: the three folder keys, as before, and `customAspectRatio`, which the source works out as `16f / 9f` | 6, as before |
| `native`, with task 5 | `{"size": [640, 448], "aspect": 1.333}` | `{"size": [640, 480], "aspect": 1.333}` |

- **`menu_path`** is a list of titles, from the settings' own down. A key that has one has a `label`; the reverse isn't so.
- **A setting inside `config.global` is a key path,** `["config.global", "<name>"]`, as nested names already are. The loader,
  the check on `apps.<app>.raw` and the comparison take it as it is. So `apps.armsx2.raw` accepts 261 more names; reap
  checks a raw key and writes none yet, whichever app it is for.
- **A value is stored as the app saves it.** `aspectRatio`'s is the place of the choice in the row; `renderer`'s is its id.
  A `Float` is the double its JSON holds: `59.94f` is `59.939998626708984`, and `1.0f` is `1`.
- **A choice is an `enum`, so a raw value that isn't on its list is refused.** For ARMSX2's Upscale that is `1.07`, which the
  app's Custom slider can set, and `2.0`, which is written `2`. The backlog left this open for PPSSPP's keys (2026-12-22
  ppsspp-2-0-2); here a setting needs the values, so they are stored.
- **One key is `secret`:** `localLinkRoomCode`, a code two devices share to play together. ARMSX2's own bug reports leave it
  out. `reap config show` masks it.
- **`format` stays `5`.**

## What the two readers leave

**`LEFT`, in each scanner, names what it passes over,** with the reason:

- **ARMSX2's, 12 entries:** seven choices whose values aren't spelled out beside their labels, which keep the label alone; the
  slider for a custom resolution, a second row for `upscaleFloat`; and four parts of the tab that are in other files. Two
  settings, a list and a map, aren't recorded at all, since no one value can stand for either (`SEVERAL`).
- **hakuX's, 5:** two choices, the clock and the theme; two settings the screen sets some other way, the clock's offset and
  the games folders; and the network's part, which is in another file. The language's values aren't read, and its key keeps
  the label (`NO_VALUES`).

**Any other part of the screen the reader doesn't know stops the scan.** Each scanner also lists the parts that show no
setting, a divider or a file picker (`PLAIN`, 17 names on ARMSX2's tab; `PARTS`, 8 in hakuX's list, 3 of them read). Without
that, a row moved into another file, or a new kind of heading, would go by unseen.
**What it costs:** a release that adds a purely decorative part stops the scan as well, until its name is on the list. Two
of ARMSX2's three updates from 2.9.7 to 3.0.5 would have. So does one that adds a row behind another setting, until the row
is in `SOMETIMES`: ARMSX2's `master` has one.

**What neither sees,** so that nobody takes its silence for an answer:

- **A setting on another screen** has its type and default and no label: those of ARMSX2's other tabs, as decided, and
  anything a row of hakuX's list opens.
- **Where a row went.** When one leaves the screen for another tab or a screen of its own, its setting loses its label, its
  values and its `menu_path`. The scan doesn't stop, the report says Changed, and `accept` would store it. Plan 4 can count
  a by-hand line whose `menu_path` has gone as Broken.
- **A heading that isn't one of the app's own.** hakuX draws them with `Section`. One drawn with the list's `Hint`, or by a
  function with a lower-case name inside an `if` or a `Column`, would go by, and the rows after it would keep the heading
  before. ARMSX2's sections hold their rows, so a heading drawn between two of them is only missing from `menu_path`.
- **A new setting its screen sets without naming it:** hakuX's in a class of its own, as its theme is today, or ARMSX2's
  through a function of its settings class, with the value not shown, or in a part with a lower-case name that isn't given
  the settings. Its key shows as New, with no label.
- **A row that shows only while another setting is on** counts as shown: 13 of ARMSX2's 50, such as the strength of a
  sharpening that is off, each listed in `SOMETIMES`. None is one of the four plan 4 needs, and hakuX has none. Any other row
  that isn't straight in its section or list stops the scan. What a listed row waits for isn't checked again.
- **What the app's own widgets do** with what a row gives them, such as showing fewer of a choice's values.
- **What a slider shows.** Two of ARMSX2's 14 show hundredths of what they save, and one could show the opposite: the key has
  the row's label, and nothing says so. None is one of plan 4's.
- **A secret that neither its name nor the app's list gives away.** It is stored without `secret`, as New.
- **What only a contrived release would do.** Each was tried on the real source and goes by: a part drawn and made invisible;
  a part drawn by a call on an expression (`LocalHdr.current?.Rows(state)`); a row in an `if` whose code isn't indented; all of
  hakuX's screen in an `if`; a slider that saves another setting than its reset does; settings changed on their way through
  `saveGlobal`; a text added after the settings' title; tabs put in groups by a function beside their list; a default under
  0.001, which the app would write with an exponent.
- **A default a first run changes.** On a device without Vulkan 1.1 a new ARMSX2 install starts with `renderer` at `auto`
  (`config/ConfigStore.kt:290-293`); the scan has `vulkan`. Nothing else differs at a first run.
- **A text in another language than English.**
- **Whether a label is what the screen shows.** No device was used.
- **An entry of `LEFT` whose row has gone, or could be read by now.** It is ignored, as the sweep's unread entries are, so
  that one scanner reads both the reviewed release and the newest.

**How far back they read:** hakuX to v1.2.0 (its screen to v1.1.0), ARMSX2 to 3.0.4. On ARMSX2 3.0 and before, which had no
`toGlobalJson`, and on hakuX v1.0.0, whose settings screen was built another way, the scan stops. Only the reviewed release
and newer ones are ever scanned.

## Enforced by code, or convention

| | |
|---|---|
| both files' shape, and no edit by hand | code: `Key`, `dump_stored`; the loader refuses anything `accept` wouldn't write |
| each name, type, default, label, value and `menu_path` comes from the source | code: `reap-scan apps scan --reviewed` has to reproduce the stored scan |
| a row, a value, a title or a saved property the reader can't follow | code: a `ScanError` with the file and line |
| a part of the screen the reader doesn't know, or a setting the screen mentions with no row for it | code: the same |
| a row stands straight in its section or list, with no `return` above it | code: the same |
| a row that waits for another setting | a person lists it in `SOMETIMES`, ARMSX2's |
| a switch shows and saves the setting itself, not its opposite | code: the same |
| a default the reader can't read, but for `customAspectRatio`'s | code: the same, for ARMSX2's |
| a text is stored as the app shows it: no escape, no place for a value, not given twice | code: the same |
| a setting named like a secret, or left out of the app's bug reports, is marked, or known not to be one | code: the same, for ARMSX2's |
| a choice's default is among its values | code: `Row.describe` |
| every line a 1x size rests on, and the default of each setting named in `FRAME_AT` | code: each scan (task 5) |
| a row that left the screen | the report says Changed; nothing stops |
| what is in `LEFT` belongs there, and what is in `PLAIN` or `PARTS` shows no setting | a person, in review |
| which size is the usual one | a person: the user's answer 3 |
| which settings a size depends on, so which `FRAME_AT` names | a person, in review |

## Global Constraints

- Python ≥ 3.11; no dependency beyond PyYAML; every file read or written as `encoding="utf-8"`.
- **Every fact comes from the scanner.** Nothing writes either stored scan but the script in tasks 3 to 5, which runs the
  scanner. If a stored line looks wrong, fix the scanner.
- **`FORMAT` stays `5`** (the user: no format number moves before reap's first release).
- Nothing under `src/reap/settings/` or `src/reap/config/` changes, and neither does a mapping
  (`src/reap/data/apps/*.yaml`). No device is used.
- **`diff` blocks apply with `git apply`** from the repository root; save one to a file first. A `python` block after
  "Create" is the whole file. Where `main` has moved the lines, make the same edit by hand, and say so in the task's
  report.
- Run the whole suite on both Pythons before each commit: `uv run pytest -q` and `uv run --isolated --python 3.11
  pytest -q`. They can run at the same time.
- Each "Expected" total is for this branch at `aa92ad5`, where the suite gives **1938 passed, 1 skipped**.
- Tasks 3 to 5 need the network: `reap-scan` fetches from GitHub into this checkout's `var/sources/`.
- Add a task's files by name. A commit message is a subject line only. Never merge, push or rebase, but for
  the one merge before Task 1.
- Follow the task-file rule: one task file for the run, `tasks/2026-12-23-display-3-armsx2-hakux-run.md`, kept current,
  and every leftover in `tasks/backlog.md` before the run is called done.

## Review Focus

- **A release adds a row in a shape the reader doesn't know,** hands rows to a function in another file, or groups them under
  a new kind of heading. The scan has to stop with the file and line, never store a wrong label, value or place:
  `test_a_settings_screen_that_changed_shape_is_a_scanner_problem` (task 3, 33 cases),
  `test_settings_or_a_tab_that_changed_shape_are_a_scanner_problem` (task 4, 65 cases). A row that leaves the screen is the
  exception above: Changed, not a stop.
- **A choice's values shift under it:** an item is added to the labels and not to the ids, or the row saves something
  other than what it shows. The wrong pairs would send someone to the wrong setting: the "its values" cases of the same two
  tests.
- **A row that is commented out, or that only a debug build shows,** is no setting:
  `test_a_release_that_only_tidies_its_code_still_scans` (task 4),
  `test_the_keys_with_what_the_settings_screen_shows_of_them` (task 3, a switch) and
  `test_a_choice_whose_row_only_a_debug_build_shows_is_as_if_it_had_none` (task 3).
- **A setting that only a game has, or one of several values,** is no key of the global settings, and a secret one is marked:
  `test_every_setting_config_global_holds_with_what_the_renderer_tab_shows_of_it` (task 4).
- **A setting moves to another section, or an older stored scan has no `menu_path`.** The first is Changed, with both paths;
  the second loads: `test_a_key_whose_place_in_the_apps_menus_moved_is_changed` (task 1), and the seven stored scans this
  plan doesn't touch.

## Before Task 1

- [x] **Merge `main` in.** Done on the user's word (`aa92ad5`); one conflict, in `tasks/backlog.md`, both sides kept. Both
  suites: 1938 passed, 1 skipped.
- [x] **All of plan 2 is here:** `tests/test_builtin_data.py` has `test_the_apps_whose_scanner_reads_a_1x_size`.
- [x] **Backlog lines that touch these files.** Three are this plan's to close, in Task 8: "removing-tests → display plan 3"
  (its patches), "native-sizes run → display plan 3, before its Task 5" (the call to `read_native`), and "native-sizes run →
  display plan 4, after plan 3: ARMSX2's and hakuX's `native` is `null`". The rest wait for others:
  - `scan/compare.py`: one Broken rule for both stored-scan cases (2026-10-14 impl-05); the report's line for a stale
    `checked_on` (2026-10-17 impl-07).
  - `scan/apps/android.py`, five lines that wait for its next change or a new Android scanner (2026-10-16 to 2026-12-22):
    this plan uses that module and changes one docstring in it.
  - `reap-scan apps accept APP --reviewed` (2026-10-14 impl-05), which would replace the script in tasks 3 to 5.
  - Six of 2026-12-23, display plan 3 → display plan 4: they came out of this plan.
- [x] **Each implementer reads** its task, `CLAUDE.md`, `docs/architecture.md`, and `docs/topics/scanning.md` ("The two files
  for each app", "The app scan", "Building or fixing a scanner", "Keeping up with releases").

---

### Task 1: The docs, and `menu_path`

The docs come first (`CLAUDE.md`: a feature's change goes in `docs/spec.md`, then its topic doc). They describe the
branch once Task 4 is done.

**Files:**
- Modify: `docs/spec.md`, `docs/topics/scanning.md`, `docs/topics/settings.md`, `docs/architecture.md`
- Modify: `src/reap/appdata/scan.py` (`Key`, `key_json`), `src/reap/scan/compare.py` (`_key_diff`)
- Test: `tests/test_appdata.py`, `tests/test_scan_compare.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `Key(..., label=None, menu_path: tuple[str, ...] | None = None, secret=False, ...)`. A list is taken and kept as
  a tuple. A `ValueError` for anything that isn't a list of titles, and for a `menu_path` on a key with no `label`.

- [x] **Step 1: Edit the docs**

`docs/spec.md`:

```diff
diff --git a/docs/spec.md b/docs/spec.md
index cbfc229..c5b5db4 100644
--- a/docs/spec.md
+++ b/docs/spec.md
@@ -252,7 +252,8 @@ checked, and on which device.
 - **How:**
   - A maintainer command, `reap-scan`, runs one scanner for each app. The scanner reads named files of
     the app's source at a release, and records:
-    - every key in the files it parses (what a scanner promises, and what it can't see, is in
+    - every key in the files it parses, with the app's own name for it, the values it takes and where in the app's
+      menus it is, where the source says (what a scanner promises, and what it can't see, is in
       [Maintenance](#maintenance));
     - which build that describes;
     - its places: where its data folder, its files and its BIOS, save, save-state and ROM folders live,
```

`docs/topics/scanning.md`:

```diff
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index 5801520..00f8b4d 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -67,3 +67,4 @@ there ([install.md](install.md#storage-access)).
 - **`key`:** its key path, as a list. That's `[name]` in RetroArch's `retroarch.cfg`, `[section, name]`
-  in INI, and the nested names in YAML, TOML and XML. `apps.<app>.raw` names keys by the same paths
+  in INI, and the nested names in YAML, TOML and XML. A preference that holds JSON nests the same way: ARMSX2 keeps its
+  settings in one, so its renderer is `["config.global", "renderer"]`. `apps.<app>.raw` names keys by the same paths
   ([settings.md](settings.md#an-apps-own-keys)).
@@ -93,2 +94,5 @@ there ([install.md](install.md#storage-access)).
 - **`label`:** the app's own name for the key, where the source has one. Instructions use it.
+- **`menu_path`:** where in the app a key with a `label` is: the titles above it, from the settings' own down, such as
+  `["Settings", "Renderer", "Display & Resolution"]`. Only a scanner that reads the app's settings screens gives it, as
+  ARMSX2's and hakuX's do.
 - **`secret`:** `true` for a password, a token, a stream key or a user name. reap never prints its value.
@@ -615,4 +619,4 @@ For each app:
      - a key or a place is New or Gone;
-     - a key's type, default, values, `values_from`, `written_as`, label, `secret`, `saved`, `per_game`
-       or `list` Changed;
+     - a key's type, default, values, `values_from`, `written_as`, label, `menu_path`, `secret`, `saved`,
+       `per_game` or `list` Changed;
      - a place's kind, format, purpose, `keeps_foreign`, `at`, `moved_by`, marker, `holds`, scope,
@@ -663,2 +667,9 @@ Each app's exact rule is written with its scanner.
   accepted, because the reviewed release is one side of every comparison.
+- **Read a Compose screen call by call.** An app whose settings screens are Compose has no preference XML: a key's label,
+  its values and the titles above it are arguments of function calls, which `reap.scan.apps.kotlin` finds. The app's
+  scanner knows which calls show a setting and what ties each to its key: for hakuX's settings screen, a property of its
+  settings class; for ARMSX2's Renderer tab, the name the row gives. A row it can't read is a scanner problem, and so is a
+  part of the screen it doesn't know or a setting changed anywhere else, unless the scanner lists it with a reason
+  (`LEFT`). A row that has left the screen is none: its key loses its label, its values and its `menu_path`, and the report
+  says Changed.
 - **State what the scanner doesn't read.** Every scanner names the storage it knows exists and
@@ -976,2 +987,3 @@ not duplicated. `reap-scan models` isn't part of the run: it needs a device.
 | Scanner problem naming `settings.gradle.kts` or a source set: an `include` call the sweep can't read, an `includeBuild`, no `include` call, an included module with no source set, or a source set named neither built nor unbuilt | reads the build files at the release: names the set in the `Spec`'s `built` or `unbuilt` list, or fixes the sweep's include reading |
+| Scanner problem naming a row, a part or a title of a settings screen (ARMSX2, hakuX) | reads it at that line, and teaches the scanner its shape, lists it in `LEFT` with the reason, or, where it shows no setting and no title, lists it among the parts that don't |
 | Scanner problem saying a setting is declared, read or written in a file the scanner doesn't read (Dolphin) | reads the file it names, and has the scanner parse it or list it as one that declares none |
@@ -982,3 +994,3 @@ not duplicated. `reap-scan models` isn't part of the run: it needs a device.
 | Broken | gives that setting another route in the mapping, or asks the user |
-| New or Changed | decides whether the key is a route candidate; accepts the release either way. A changed label may be named in a by-hand line's `where`, which has to follow it |
+| New or Changed | decides whether the key is a route candidate; accepts the release either way. A changed label or `menu_path` may be in a by-hand line's `where`, which has to follow it |
 | Gone, not Broken | accepts the release; the stored scan drops the key, so a raw setting that names it (`apps.<app>.raw`) fails validation at the next `reap plan` instead of being written to an app that no longer reads it |
```

`docs/topics/settings.md`:

```diff
diff --git a/docs/topics/settings.md b/docs/topics/settings.md
index 8f246c6..ff9b2fb 100644
--- a/docs/topics/settings.md
+++ b/docs/topics/settings.md
@@ -241,7 +241,8 @@ Anything the settings don't cover, you write in the app's or core's own terms.
 these keys or say that they're skipped, and `apply` leaves them as they are in the app.
 
 - **`apps.<app>.raw`:** the file, then the key path. That's section and name for an INI file, nested
-  names for YAML, TOML and XML, and just the name for RetroArch's `retroarch.cfg`. The names are the ones
+  names for YAML, TOML and XML and for a preference that holds JSON (ARMSX2's `config.global`), and just the name for
+  RetroArch's `retroarch.cfg`. The names are the ones
   in the app's stored scan ([scanning.md](scanning.md#the-two-files-for-each-app)).
 - **`cores.<core>.options`:** core option names and values, as the core defines them; not built yet, so
   refused ([configuration.md](configuration.md#validation)).
```

`docs/architecture.md`: four insertions, in two of its longest table rows. They are given as text, since plan 2 edits the
same rows. Run it from the repository root, once:

```bash
uv run python - <<'PY'
from pathlib import Path

path = Path("docs/architecture.md")
text = path.read_text(encoding="utf-8")
for before, after in (
    (
        "`flycastoptions` reads Flycast's C++ options for `flycast`; ",
        "`flycastoptions` reads Flycast's C++ options for `flycast`, and `armsx2settings` ARMSX2's settings for `armsx2`; ",
    ),
    (
        'and `armsx2`, `dolphin` and `flycast` the sweep alone; ',
        "and `armsx2`, `dolphin` and `flycast` the sweep alone; `kotlin` holds the Kotlin readers for a Compose settings screen (a call's arguments, a list's items, and `Row`, a setting as its screen shows it), which `hakux` uses for its one screen and `armsx2settings` for ARMSX2's Renderer tab and the settings it keeps as one JSON text; ",
    ),
    (
        'uses its code-key readers and the sweep, and ',
        "uses its code-key readers, its reader of the app's texts and the sweep, and ",
    ),
    (
        "Flycast's lives in `tests/flycast_tree.py` |",
        "Flycast's lives in `tests/flycast_tree.py`; ARMSX2's settings files live in `tests/armsx2_tree.py`, which `tests/test_scan_armsx2settings.py` reads on their own |",
    ),
):
    assert text.count(before) == 1, before
    text = text.replace(before, after)
path.write_text(text, encoding="utf-8")
PY
```

- [x] **Step 2: Write the failing tests**

`tests/test_appdata.py`:

```diff
diff --git a/tests/test_appdata.py b/tests/test_appdata.py
index b8e297f..8ef9caf 100644
--- a/tests/test_appdata.py
+++ b/tests/test_appdata.py
@@ -290,6 +290,14 @@ def test_written_as_needs_values_and_names_the_value():
     assert list(key_json(key)) == ["file", "key", "type", "values", "written_as"]
 
 
+def test_a_menu_path_is_the_titles_above_a_key_with_a_label():
+    for wrong in ("Settings", [], ["Settings", ""], ["Settings", 1]):
+        with pytest.raises(ValueError, match="menu_path is a list of titles, not "):
+            Key(CFG, ("a",), "int", label="A", menu_path=wrong)
+    with pytest.raises(ValueError, match="a key with a menu_path has a label"):
+        Key(CFG, ("a",), "int", menu_path=("Settings",))
+
+
 def test_a_first_run_mover_may_name_where_it_leads():
     assert Mover("first_run", to="app_external").to == "app_external"
     with pytest.raises(ValueError, match="only a first_run mover has to"):
```

`tests/test_scan_compare.py`:

```diff
diff --git a/tests/test_scan_compare.py b/tests/test_scan_compare.py
index bdda5d6..fe2cb94 100644
--- a/tests/test_scan_compare.py
+++ b/tests/test_scan_compare.py
@@ -80,6 +80,14 @@ def test_changed_values_are_json_so_none_and_empty_differ():
     ]
 
 
+def test_a_key_whose_place_in_the_apps_menus_moved_is_changed():
+    def facts(*menu_path):
+        return replace(OLD.facts, keys=(Key("a.cfg", ("speed",), "int", "1", label="Speed", menu_path=menu_path),))
+
+    report = compare("app", "v2", "c2c2c2c2", replace(STORED, facts=facts("Settings", "Video")), Scan(facts("Settings", "System"), OLD.where), set())
+    assert report.changed == ['key a.cfg speed: menu_path ["Settings", "Video"] -> ["Settings", "System"] (Config.cpp:15)']
+
+
 def test_a_changed_place_names_the_fields():
     moved = Place("file", format="ini", keys_from="own", at=(Alternative("shared", "App/a.cfg", "path_access"), Alternative("app_external", "a.cfg")))
     newer = make_scan({"speed": ("int", "1"), "turbo": ("bool", "false")}, places={"a.cfg": moved})
```

- [x] **Step 3: Run them to see them fail**

Run: `uv run pytest -q tests/test_appdata.py tests/test_scan_compare.py`
Expected: 2 failed, each with `TypeError: Key.__init__() got an unexpected keyword argument 'menu_path'`.

- [x] **Step 4: Add the field, and compare it**

`src/reap/appdata/scan.py`:

```diff
diff --git a/src/reap/appdata/scan.py b/src/reap/appdata/scan.py
index b870b56..7902283 100644
--- a/src/reap/appdata/scan.py
+++ b/src/reap/appdata/scan.py
@@ -212,6 +212,7 @@ class Key:
     values_from: str | None = None
     written_as: str | None = None
     label: str | None = None
+    menu_path: tuple[str, ...] | None = None
     secret: bool = False
     saved: bool = True
     per_game: bool = False
@@ -231,6 +232,13 @@ class Key:
             object.__setattr__(self, "values", tuple((str(v), label) for v, label in self.values))
         if self.written_as is not None and (self.values is None or "{value}" not in self.written_as):
             raise ValueError("written_as is a template over {value} and {label} for an enum with values")
+        if self.menu_path is not None:
+            titles = self.menu_path if isinstance(self.menu_path, (list, tuple)) else ()
+            if not titles or not all(isinstance(title, str) and title for title in titles):
+                raise ValueError(f"menu_path is a list of titles, not {self.menu_path!r}")
+            if self.label is None:
+                raise ValueError("a key with a menu_path has a label, the name it goes by there")
+            object.__setattr__(self, "menu_path", tuple(titles))
         if (self.list_ is not None) != any("{n}" in part for part in self.key):
             raise ValueError("a list key holds {n}, and only a list key does")
 
@@ -447,6 +455,7 @@ def key_json(k: Key) -> dict[str, Any]:
             ("values_from", k.values_from),
             ("written_as", k.written_as),
             ("label", k.label),
+            ("menu_path", list(k.menu_path) if k.menu_path is not None else None),
             ("secret", True if k.secret else None),
             ("saved", False if not k.saved else None),
             ("per_game", True if k.per_game else None),
```

`src/reap/scan/compare.py`:

```diff
diff --git a/src/reap/scan/compare.py b/src/reap/scan/compare.py
index aeb8dc1..be30cd0 100644
--- a/src/reap/scan/compare.py
+++ b/src/reap/scan/compare.py
@@ -76,7 +76,7 @@ def _at(scan: Scan, item: str) -> str:
 
 def _key_diff(before: Key, after: Key) -> str:
     old, new = key_json(before), key_json(after)
-    fields = ("type", "default", "values", "values_from", "written_as", "label", "secret", "saved", "per_game", "list")
+    fields = ("type", "default", "values", "values_from", "written_as", "label", "menu_path", "secret", "saved", "per_game", "list")
     return ", ".join(f"{name} {_json(old.get(name))} -> {_json(new.get(name))}" for name in fields if old.get(name) != new.get(name))
 
 
```

- [x] **Step 5: Run the suite on both Pythons.** Expected: 1940 passed, 1 skipped.

- [x] **Step 6: Commit:** `git commit -m "a key in a stored scan can say where in the app it is: menu_path"`

---

### Task 2: Reading a Compose screen's Kotlin

**Files:**
- Create: `src/reap/scan/apps/kotlin.py`
- Test: `tests/test_scan_kotlin.py`

**Interfaces:**
- Consumes: `Key.menu_path` (Task 1).
- Produces, all from `reap.scan.apps.kotlin`; `path` is for a `ScanError`'s message:
  - `code(text, path) -> str`: comments blanked, every other character where it was. The rest take its result.
  - `line(text, index) -> int`; `close(text, start, path) -> int`; `split(text, path) -> list[str]`
  - `calls(text, names, path, start=0, end=None) -> list[Call]`, `names` a regex; `Call(name, start, end, positional,
    named, block)` with `.argument(name, position) -> str`
  - `functions(text, path) -> dict[str, tuple[int, int]]`; `declared(text, name, path) -> str`
  - `items(expression, path) -> list[str] | None`; `string(expression) -> str | None`
  - `Row(label, menu_path, values, at)` with `.describe(key) -> Key`

- [x] **Step 1: Write the failing tests:** create `tests/test_scan_kotlin.py`

```python
"""The Kotlin readers a Compose settings screen is read with (reap.scan.apps.kotlin)."""

import pytest

from reap.errors import ScanError
from reap.scan.apps import kotlin

FILE = "Screen.kt"


def test_comments_are_blanked_and_everything_else_stays_where_it_was():
    text = 'val a = "// kept" // gone, "this too"\n/* gone /* and nested */\n   gone */ val b = \'"\' // gone\nval c = "${if (x) "/*" else "b"}"\n'
    code = kotlin.code(text, FILE)
    assert [line.rstrip() for line in code.split("\n")] == ['val a = "// kept"', "", "           val b = '\"'", 'val c = "${if (x) "/*" else "b"}"', ""]
    assert len(code) == len(text)


def test_a_bracket_or_a_comma_inside_a_text_never_counts():
    text = 'f("a)", \')\', "${g(")", 1)}, b", h { it[0], 1 }, """raw " ) """) + 1'
    assert text[kotlin.close(text, 1, FILE) :] == " + 1"
    assert kotlin.split(text[2:-5], FILE) == ['"a)"', "')'", '"${g(")", 1)}, b"', "h { it[0], 1 }", '"""raw " ) """']


def test_a_call_gives_its_arguments_by_name_or_place_and_the_braces_after_it():
    text = """fun ToggleRow(label: String) {
}
com.app.ui.ToggleRow(
    str("a.label"), on,
    field = "a",
    onChange = { b = it == 1; ToggleRow("inner") },
) {
    apply(it)
}
MyToggleRow(1)
"""
    outer, inner = kotlin.calls(text, "ToggleRow", FILE)
    assert (outer.name, outer.positional, set(outer.named)) == ("ToggleRow", ('str("a.label")', "on", "", ""), {"field", "onChange"})
    assert (outer.argument("label", 0), outer.argument("field", 2), outer.argument("options", 2)) == ('str("a.label")', '"a"', "")
    assert text[slice(*outer.block)] == "{\n    apply(it)\n}" and outer.end == outer.block[1]
    assert inner.positional == ('"inner"',) and inner.block is None and outer.start < inner.start < outer.end
    (alone,) = kotlin.calls("class Tab {\n  fun tab(): Tab { Tab { row(1) } }\n}", "Tab", FILE)  # braces alone, and not a type's
    assert (alone.positional, alone.named, alone.block) == ((), {}, (35, 45))
    assert [call.name for call in kotlin.calls("a ?: Card { }\nCard<List<(Int) -> Unit>>(1)\nCardRow<() -> Unit> { }", "Card(Row)?", FILE)] == ["Card", "Card", "CardRow"]
    (mixed,) = kotlin.calls("Row(label = a, options, 2)", "Row", FILE)
    assert mixed.argument("options", 1) == "options"


def test_a_function_and_a_value_are_found_by_name():
    text = kotlin.code('private fun <T> Box.Tab(a: () -> Unit) {\n    val ids = listOf("a", // the first\n        "b")\n}\nfun short(x: Int) = x\nval SCALES = (1..4).toList()\nval two = 1\nval two = 2\nval last = 3', FILE)
    ((name, (start, end)),) = kotlin.functions(text, FILE).items()
    assert name == "Tab" and text[start] + text[end - 1] == "{}" and "val ids" in text[start:end] and "short" not in text[start:end]
    assert kotlin.items(kotlin.declared(text, "ids", FILE), FILE) == ['"a"', '"b"']
    assert kotlin.declared(text, "SCALES", FILE) == "(1..4).toList()"
    assert [kotlin.declared(text, name, FILE) for name in ("last", "two", "three")] == ["3", "", ""]  # one of each, or none
    assert kotlin.declared("val ids =\n    '(' + a(1)\n    .plus(2)\n    ?.plus(3)\n    ?: b\nval last = 3", "ids", FILE) == "'(' + a(1)\n    .plus(2)\n    ?.plus(3)\n    ?: b"
    assert kotlin.declared("val ids = listOf(1)\nvar ids by remember { a }", "ids", FILE) == ""
    assert kotlin.functions("fun a() {}\n@Composable fun a(x: Int): Int = x\nfun b() {}", FILE).keys() == {"b"}


def test_a_list_and_a_text_are_read_only_where_they_are_spelled_out():
    assert [kotlin.items(expression, FILE) for expression in ("listOf(1, 2,)", 'listOf("a") + more', "listOf(1).plus(2)", "names", "")] == [["1", "2"], None, None, None, None]
    assert [kotlin.string(expression) for expression in ('"4:3"', '"${x}x"', '"a\\n"', '"a" + b', "a", "")] == ["4:3", None, None, None, None, None]


@pytest.mark.parametrize("text, what", [("\nf(b", r"a \( that never closes"), ('\n"b\n"', "a text that never closes"), ('\n"""b"', "a text that never closes"), ("\n/* /* b */", "a comment that never closes")])
def test_what_never_closes_is_a_scanner_problem(text, what):
    with pytest.raises(ScanError, match=rf"^Screen\.kt:2: {what}$"):
        kotlin.close(kotlin.code(text, FILE), 2, FILE)
```

- [x] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/test_scan_kotlin.py`
Expected: `ImportError: cannot import name 'kotlin' from 'reap.scan.apps'`.

- [x] **Step 3: Create `src/reap/scan/apps/kotlin.py`**

```python
"""The Kotlin a Compose settings screen is written in, read as text, and a setting as such a screen shows it
(docs/topics/scanning.md#building-or-fixing-a-scanner). An app whose screens are Compose has no preference XML: a
setting's label, its values and the heading above it are arguments of function calls. These find the calls; each app's
scanner knows which of them are settings.

`code` comes first: it blanks out the comments, so nothing commented out is read, and leaves every other character where
it was, so an index still gives its line. The rest take its text. A bracket or a comma inside a text never counts, and
one that never closes is a ScanError naming the file and the line. A name before a bracket inside a text does count, as a
call (`"Vulkan (beta)"` doesn't, `"Vulkan(beta)"` does): one call too many, never one too few."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, replace

from reap.appdata import Key
from reap.errors import ScanError

_OPEN, _CLOSE = "([{", ")]}"
# Where reading on one character at a time would go wrong: a comment, a text, a character, a bracket, a comma.
_NEXT = re.compile(r"""//|/\*|"{3}|"|'(?:\\u[0-9A-Fa-f]{4}|\\.|[^\\'\n])'|[()\[\]{},]""")
_COMMENT = re.compile(r"/\*|\*/")
_IN_TEXT = re.compile(r'\\.|\$\{|"|\n')
_PLAIN = re.compile(r'"([^"\\$]*)"')
_NAMED = re.compile(r"(\w+)\s*=(?!=)\s*")
_BLOCK = re.compile(r"\s*\{")
_GOES_ON = re.compile(r"\s*(?:\.|\?[.:])")  # how a line starts that goes on with the one above it
_DECLARED = re.compile(r"\bfun\s+(?:<[^<>]*>\s+)?$")  # what comes before a name that is being declared, not called
_TYPE = re.compile(r"(?:\b(?:class|object|interface)\s|(?<!\?):)\s*$")  # and before one whose braces are its body
_TYPES = r"(?:<(?:->|[^<>{}]|<(?:->|[^<>{}])*>)*>)?"  # the types a call is given: `Card<List<(Mode) -> Unit>>(…)`
_FUNCTION = re.compile(r"^(?:(?:private|internal|public|inline) )*fun (?:<[^<>]*> )?(?:\w+\.)?(\w+)\(", re.MULTILINE)
_ANY_FUNCTION = re.compile(r"^(?:\S.*? )?fun (?:<.*?> )?(?:[^\n(]*?\.)?(\w+)\(", re.MULTILINE)  # however it is declared


def line(text: str, index: int) -> int:
    return text.count("\n", 0, index) + 1


def code(text: str, path: str) -> str:
    """`text` with every comment blanked out, a // one to its line's end and a /* one with those nested in it."""
    out: list[str] = []
    done = at = 0
    while match := _NEXT.search(text, at):
        start = match.start()
        if match[0] == "//":
            at = text.find("\n", start)
            at = len(text) if at < 0 else at
        elif match[0] == "/*":
            at = _comment_end(text, start, path)
        else:
            at = _text_end(text, start, path) if match[0].startswith('"') else match.end()
            continue
        out += [text[done:start], re.sub(r"[^\n]", " ", text[start:at])]
        done = at
    return "".join(out) + text[done:]


def _comment_end(text: str, start: int, path: str) -> int:
    depth = 0
    for match in _COMMENT.finditer(text, start):
        depth += 1 if match[0] == "/*" else -1
        if depth == 0:
            return match.end()
    raise ScanError(f"{path}:{line(text, start)}: a comment that never closes")


def _text_end(text: str, start: int, path: str) -> int:
    """The index after the text that starts at `start`: a \"\"\" one, or one on a line, whose ${…} may hold texts of its own."""
    if text.startswith('"""', start):
        end = text.find('"""', start + 3)
        if end >= 0:
            return re.compile('"+').match(text, end).end()  # the text's own last quotes come before the closing three
    else:
        at = start + 1
        while (match := _IN_TEXT.search(text, at)) and match[0] != "\n":
            if match[0] == '"':
                return match.end()
            at = close(text, match.end() - 1, path) if match[0] == "${" else match.end()
    raise ScanError(f"{path}:{line(text, start)}: a text that never closes")


def close(text: str, start: int, path: str) -> int:
    """The index after the bracket that closes the one at `start`."""
    depth, at = 0, start
    while match := _NEXT.search(text, at):
        at = match.end()
        if match[0] in _OPEN:
            depth += 1
        elif match[0] in _CLOSE:
            depth -= 1
            if depth == 0:
                return at
        elif match[0].startswith('"'):
            at = _text_end(text, match.start(), path)
    raise ScanError(f"{path}:{line(text, start)}: a {text[start]} that never closes")


def split(text: str, path: str) -> list[str]:
    """What the commas outside any bracket or text divide: a call's arguments, a list's items. A comma between the types
    of a <…> divides too, so an argument with one reads as two."""
    parts: list[str] = []
    done = at = 0
    while match := _NEXT.search(text, at):
        if match[0] == ",":
            parts.append(text[done : match.start()])
            done = at = match.end()
        elif match[0] in _OPEN:
            at = close(text, match.start(), path)
        else:
            at = _text_end(text, match.start(), path) if match[0].startswith('"') else match.end()
    return [part for part in (part.strip() for part in [*parts, text[done:]]) if part]


@dataclass(frozen=True)
class Call:
    """A call: its function's name without the package, where it starts and ends, its arguments as they are written, and
    the braces after them, which hold its last one. An argument given by name leaves "" at its place in `positional`."""

    name: str
    start: int
    end: int
    positional: tuple[str, ...]
    named: Mapping[str, str]
    block: tuple[int, int] | None

    def argument(self, name: str, position: int) -> str:
        """The argument given by name, else the one at `position`; "" where the call has neither."""
        return self.named.get(name) or (self.positional[position] if position < len(self.positional) else "")


def calls(text: str, names: str, path: str, start: int = 0, end: int | None = None) -> list[Call]:
    """Every call between two indices of a function whose name `names`, a regex, matches, in order, one inside another's
    arguments or block too, and one with a block alone (`Column { … }`)."""
    found = []
    call = re.compile(rf"(?<![\w.])(?:\w+\.)*(?P<name>{names}){_TYPES}(?P<opened>\(|(?= ?\{{))")
    for match in call.finditer(text, start, len(text) if end is None else end):
        if (_DECLARED if match["opened"] else _TYPE).search(text[max(0, match.start() - 100) : match.start()]):
            continue
        after = close(text, match.end() - 1, path) if match["opened"] else match.end()
        positional, named = [], {}
        for part in split(text[match.end() : after - 1], path):
            given = _NAMED.match(part)
            if given:
                named[given[1]] = part[given.end() :]
            positional.append("" if given else part)
        brace = _BLOCK.match(text, after)
        block = (brace.end() - 1, close(text, brace.end() - 1, path)) if brace else None
        found.append(Call(match["name"], match.start(), block[1] if block else after, tuple(positional), named, block))
    return found


def functions(text: str, path: str) -> dict[str, tuple[int, int]]:
    """Each function declared at the left margin that returns nothing and has a body in braces, by name: where the braces
    start and end. A name declared twice, however it is, is left out, since this can't tell which one a call means."""
    declared_as, found = Counter(_ANY_FUNCTION.findall(text)), {}
    for match in _FUNCTION.finditer(text):
        body = _BLOCK.match(text, close(text, match.end() - 1, path))
        if body and declared_as[match[1]] == 1:
            found[match[1]] = (body.end() - 1, close(text, body.end() - 1, path))
    return found


def declared(text: str, name: str, path: str) -> str:
    """What the file's one `val <name>` is set to, to the end of its line or of the brackets left open there, and on over the
    lines that go on with it (`.reversed()`); "" where the file has none, more than one, or one that isn't set to a value."""
    found = re.search(rf"\bval {name}(?:: [^=\n]+)? =\s+", text)
    if found is None or len(re.findall(rf"\bva[lr] {name}\b", text)) != 1:
        return ""
    end = start = found.end()
    while end < len(text) and (text[end] != "\n" or _GOES_ON.match(text, end)):
        token = _NEXT.match(text, end)
        if token and token[0] in _OPEN:
            end = close(text, end, path)
        elif token and token[0].startswith('"'):
            end = _text_end(text, end, path)
        else:
            end = token.end() if token else end + 1
    return text[start:end].strip()


def items(expression: str, path: str) -> list[str] | None:
    """The items of a `listOf(…)`; None for anything else, a list with more added to it among them."""
    if not expression.startswith("listOf(") or close(expression, len("listOf"), path) != len(expression):
        return None
    return split(expression[len("listOf(") : -1], path)


def string(expression: str) -> str | None:
    """A text as the app shows it; None for anything else, a text with an escape or a template among them."""
    match = _PLAIN.fullmatch(expression)
    return match[1] if match else None


@dataclass(frozen=True)
class Row:
    """A setting as its screen shows it: its label, the titles above it from the settings' own down, a choice's values,
    each as the app stores it with the label it goes by, and the row's `path:line`."""

    label: str
    menu_path: tuple[str, ...]
    values: tuple[tuple[str, str], ...] | None
    at: str

    def describe(self, key: Key) -> Key:
        """`key` with what its row says of it. A choice is an enum, whatever the app stores it as."""
        if self.values is None:
            return replace(key, label=self.label, menu_path=self.menu_path)
        if key.default is not None and key.default not in [value for value, _label in self.values]:
            raise ScanError(f"{self.at}: {'/'.join(key.key)}'s default {key.default!r} isn't one of the values its row offers")
        return replace(key, type="enum", values=self.values, label=self.label, menu_path=self.menu_path)
```

- [x] **Step 4: Run them again.** Expected: 9 passed. Then the suite on both Pythons: 1949 passed, 1 skipped. `Row` has no
  test of its own: both scanners' tests run it whole.

- [x] **Step 5: Commit:** `git commit -m "kotlin: the calls, lists and texts of a Compose settings screen"`

---

### Task 3: hakuX's settings screen

A label is tied to its key in four steps, each a line of fixed shape: a `SwitchItem` or a `ChoiceDialog` names a property of
`AppPrefs` it sets; that property's getter and setter name one key; the choice's options name a list, and a function that
labels each item; and the row that opens the dialog gives the heading it is under.

**Files:**
- Modify: `src/reap/scan/apps/hakux.py`, `src/reap/scan/apps/android.py` (one docstring, which said hakuX's `Layout` names
  only its Gradle settings)
- Modify: `src/reap/data/apps/hakux.scan.json`, by the script in Step 5
- Test: `tests/test_scan_hakux.py`

**Interfaces:**
- Consumes: `kotlin` (Task 2); `android.Resources(read, layout=…).string("@string/<name>", from_file)`;
  `android.constant_values`.
- Produces: `hakux.SCREEN`, `hakux.TEXTS`; `hakux._Screen(read).rows() -> dict[str, Row]`, by key.

- [x] **Step 1: Write the failing tests**

`tests/test_scan_hakux.py`:

```diff
diff --git a/tests/test_scan_hakux.py b/tests/test_scan_hakux.py
index 574c3b0..17129b3 100644
--- a/tests/test_scan_hakux.py
+++ b/tests/test_scan_hakux.py
@@ -2,6 +2,7 @@
 project is in a subfolder and its Spec names no key helpers, so this also covers the generic readers for both."""
 
 import json
+import re
 
 import pytest
 
@@ -62,6 +63,24 @@ class AppPrefs(context: Context) {
     get() = sp.getInt(NativeCoreActivity.PREF_SCALE, NativeCoreActivity.DEFAULT_SCALE)
     set(value) = sp.edit { putInt(NativeCoreActivity.PREF_SCALE, value) }
 
+  /** The picture's shape: auto, 4:3 or stretch. */
+  var aspectRatio: String
+    get() = sp.getString(NativeCoreActivity.PREF_ASPECT, NativeCoreActivity.ASPECT_AUTO) ?: NativeCoreActivity.ASPECT_AUTO
+    set(value) = sp.edit { putString(NativeCoreActivity.PREF_ASPECT, value) }
+
+  var upscaleFilter: String
+    get() = sp.getString(NativeCoreActivity.PREF_UPSCALE, NativeCoreActivity.UPSCALE_BILINEAR)
+      ?: NativeCoreActivity.UPSCALE_BILINEAR
+    set(value) = sp.edit { putString(NativeCoreActivity.PREF_UPSCALE, value) }
+
+  var showHitches: Boolean
+    get() = sp.getBoolean(KEY_HITCHES, true)
+    set(value) = sp.edit { putBoolean(KEY_HITCHES, value) }
+
+  var language: String
+    get() = sp.getString(KEY_LANGUAGE, LANG_AUTO) ?: LANG_AUTO
+    set(value) = sp.edit { putString(KEY_LANGUAGE, value) }
+
   var theme: String
     get() = sp.getString(KEY_THEME, THEME_SYSTEM) ?: THEME_SYSTEM
     set(value) = sp.edit { putString(KEY_THEME, value) }
@@ -82,6 +101,9 @@ class AppPrefs(context: Context) {
     private const val KEY_THEME = "app_theme"
     const val THEME_SYSTEM = "system"
     private const val KEY_CLOCK_OFFSET = "console_clock_offset"
+    private const val KEY_HITCHES = "show_hitches"
+    private const val KEY_LANGUAGE = "console_language"
+    const val LANG_AUTO = "auto"
   }
 }
 """
@@ -104,9 +126,141 @@ class NativeCoreActivity : SDLActivity() {
     const val PREF_UNCAP = "uncap_fps"
     const val PREF_SCALE = "render_scale"
     const val DEFAULT_SCALE = 1
+    const val PREF_ASPECT = "aspect_ratio"
+    const val ASPECT_AUTO = "auto"
+    const val PREF_UPSCALE = "upscale_filter"
+    const val UPSCALE_BILINEAR = "bilinear"
+    const val UPSCALE_SGSR = "sgsr"
   }
 }
 """
+SCREEN_KT = """\
+package com.rfandango.haku_x.ui.settings
+
+import com.rfandango.haku_x.BuildConfig
+
+@Composable
+fun SettingsScreen(onBack: () -> Unit) {
+  val pickFolder = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri: Uri? ->
+    prefs.gamesFolders = folders + uri
+  }
+  SubScreen(title = stringResource(R.string.settings_title), onBack = onBack) { padding ->
+    Column(Modifier.padding(padding)) {
+      Section(stringResource(R.string.settings_section_display))
+      SwitchItem(
+        title = stringResource(R.string.settings_uncap),
+        summary = stringResource(R.string.settings_uncap_desc) + " " + stringResource(R.string.settings_next_start),
+        checked = uncapped,
+        onChange = { uncapped = it; prefs.uncapped = it },
+      )
+      ListItem(
+        headlineContent = { Text(stringResource(R.string.settings_aspect)) },
+        modifier = Modifier.clickable { aspectDialog = true },
+      )
+      if (BuildConfig.DEBUG) {
+        SwitchItem(
+          title = stringResource(R.string.settings_show_hitches),
+          summary = null,
+          checked = showHitches,
+          onChange = { showHitches = it; prefs.showHitches = it },
+        )
+      }
+      NetworkSettings(prefs, onInsignia)
+
+      Section(stringResource(R.string.settings_section_graphics))
+      // the title's own resolution, times this
+      ListItem(
+        headlineContent = { Text(stringResource(R.string.settings_scale)) },
+        modifier = Modifier.clickable { scaleDialog = true },
+      )
+      ListItem(
+        headlineContent = { Text(stringResource(R.string.settings_upscale)) },
+        modifier = Modifier.clickable { upscaleDialog = true },
+      )
+      ListItem(
+        headlineContent = { Text(stringResource(R.string.settings_language)) },
+        modifier = Modifier.clickable { languageDialog = true },
+      )
+    }
+  }
+  if (languageDialog) {
+    ChoiceDialog(
+      title = stringResource(R.string.settings_language),
+      options = LANGUAGES.map { it to languageLabel(it) },
+      onPick = { language = it; prefs.language = it; languageDialog = false },
+    )
+  }
+  if (clockDialog) {
+    ChoiceDialog(
+      title = stringResource(R.string.settings_clock),
+      options = listOf(false to stringResource(R.string.settings_clock_phone)),
+      onPick = { set ->
+        prefs.clockOffset = null
+      },
+    )
+  }
+  if (aspectDialog) {
+    ChoiceDialog(
+      title = stringResource(R.string.settings_aspect),
+      options = ASPECTS.map { it to stringResource(aspectLabel(it)) },
+      onPick = { aspect = it; prefs.aspectRatio = it; aspectDialog = false },
+    )
+  }
+  if (upscaleDialog) {
+    ChoiceDialog(
+      title = stringResource(R.string.settings_upscale),
+      options = UPSCALERS.map { it to stringResource(upscaleLabel(it)) },
+      onPick = { upscale = it; prefs.upscaleFilter = it; upscaleDialog = false },
+    )
+  }
+  if (scaleDialog) {
+    ChoiceDialog(
+      title = stringResource(R.string.settings_scale),
+      options = SCALES.map { it to scaleLabel(it) },
+      onPick = { scale = it; prefs.renderScale = it; scaleDialog = false },
+    )
+  }
+}
+
+/** The render scales: native, then 2x and 3x. */
+internal val SCALES = (1..3).toList()
+
+@Composable
+internal fun scaleLabel(value: Int) = if (value == 1) stringResource(R.string.settings_scale_native) else "${value}x"
+
+internal val ASPECTS = listOf("auto", "4:3", "stretch")
+
+internal val UPSCALERS = listOf(NativeCoreActivity.UPSCALE_BILINEAR, NativeCoreActivity.UPSCALE_SGSR)
+
+internal fun aspectLabel(value: String) = when (value) {
+  "4:3" -> R.string.settings_aspect_4_3
+  "stretch" -> R.string.settings_aspect_stretch
+  else -> R.string.settings_aspect_auto
+}
+
+internal fun upscaleLabel(value: String) = when (value) {
+  NativeCoreActivity.UPSCALE_SGSR -> R.string.settings_upscale_sgsr
+  else -> R.string.settings_upscale_bilinear
+}
+"""
+TEXTS_XML = """\
+<resources>
+  <string name="settings_title">Settings</string>
+  <string name="settings_section_display">Display</string>
+  <string name="settings_section_graphics">Graphics</string>
+  <string name="settings_uncap">Uncapped frame rate</string>
+  <string name="settings_aspect">Aspect ratio</string>
+  <string name="settings_aspect_auto">Auto (the game\\'s own)</string>
+  <string name="settings_aspect_4_3">4:3</string>
+  <string name="settings_aspect_stretch">Stretch to the screen</string>
+  <string name="settings_scale">Resolution scale</string>
+  <string name="settings_scale_native">1x (native)</string>
+  <string name="settings_upscale">Upscaling filter</string>
+  <string name="settings_upscale_bilinear">Bilinear</string>
+  <string name="settings_upscale_sgsr">Snapdragon GSR</string>
+  <string name="settings_language">Language</string>
+</resources>
+"""
 SETUP_KT = """\
 package com.rfandango.haku_x.ui.setup
 
@@ -150,6 +304,8 @@ FILES = {
     hakux.GRADLE: GRADLE_KTS,
     hakux.PREFS: APP_PREFS_KT,
     hakux.CORE: CORE_KT,
+    hakux.SCREEN: SCREEN_KT,
+    hakux.TEXTS: TEXTS_XML,
     hakux.SETUP: SETUP_KT,
     hakux.STORAGE: STORAGE_KT,
     hakux.HDD_STORE: HDD_STORE_KT,
@@ -220,15 +376,21 @@ def test_the_places():
     }
 
 
-def test_the_keys_with_their_types_and_defaults():
+def test_the_keys_with_what_the_settings_screen_shows_of_them():
+    display, graphics = ("Settings", "Display"), ("Settings", "Graphics")
+    shapes = (("auto", "Auto (the game's own)"), ("4:3", "4:3"), ("stretch", "Stretch to the screen"))
     assert scan().facts.keys == (
         Key(PREFS, ("app_theme",), "string", "system"),
+        Key(PREFS, ("aspect_ratio",), "enum", "auto", values=shapes, label="Aspect ratio", menu_path=display),
         Key(PREFS, ("console_clock_offset",), "int", "0"),
+        Key(PREFS, ("console_language",), "string", "auto", label="Language", menu_path=graphics),  # its labels aren't read
         Key(PREFS, ("current_game_title",), "string"),
         Key(PREFS, ("gamesFolders",), "string"),
-        Key(PREFS, ("render_scale",), "int", "1"),
+        Key(PREFS, ("render_scale",), "enum", "1", values=(("1", "1x (native)"), ("2", "2x"), ("3", "3x")), label="Resolution scale", menu_path=graphics),
         Key(PREFS, ("show_fps",), "bool", "true"),  # read only by the core's activity
-        Key(PREFS, ("uncap_fps",), "bool", "false"),
+        Key(PREFS, ("show_hitches",), "bool", "true"),  # shown only by a debug build
+        Key(PREFS, ("uncap_fps",), "bool", "false", label="Uncapped frame rate", menu_path=display),
+        Key(PREFS, ("upscale_filter",), "enum", "bilinear", values=(("bilinear", "Bilinear"), ("sgsr", "Snapdragon GSR")), label="Upscaling filter", menu_path=graphics),
     )
 
 
@@ -244,6 +406,8 @@ def test_where_covers_every_fact():
     assert set(got.where) == expected
     assert got.where[place_item("saves")] == f"{hakux.HDD_STORE}:8"
     assert got.where["build"] == f"{hakux.GRADLE}:5" and got.where["version"] == f"{hakux.GRADLE}:10"
+    assert got.where[key_item(PREFS, ("render_scale",))] == f"{hakux.PREFS}:21, {hakux.SCREEN}:35"  # the getter, then the row
+    assert got.where[key_item(PREFS, ("show_hitches",))] == f"{hakux.PREFS}:35"
 
 
 # --- what a release may change -------------------------------------------------------------------------
@@ -268,6 +432,90 @@ def test_a_line_a_fact_rests_on_that_changed_is_a_scanner_problem(path, old, new
         scan(replaced(path, old, new))
 
 
+UNCAP = "        onChange = { uncapped = it; prefs.uncapped = it },\n"
+
+
+@pytest.mark.parametrize("old, new, problem", [
+    # a row, or what it sets, in another shape
+    (UNCAP, "        onChange = { model.uncap(it) },\n", "settings_uncap doesn't set a property of AppPrefs in a way this scanner reads"),
+    (UNCAP, "        onChange = { uncapped = it; prefs.frameCap = it },\n", "settings_uncap doesn't set a property of AppPrefs in a way this scanner reads"),
+    (UNCAP, UNCAP.replace("uncapped = it }", "renderScale = it }"), "settings_scale is the second row for render_scale, after "),
+    ("title = stringResource(R.string.settings_uncap)", 'title = "Uncapped"', 'a title that isn\'t one of the app\'s texts: "Uncapped"'),
+    ("title = stringResource(R.string.settings_uncap)", 'title = stringResource(R.string.settings_uncap) + " (beta)"', 'a title that isn\'t one of the app\'s texts: stringResource(R.string.settings_uncap) + " (beta)"'),
+    (UNCAP, UNCAP.replace("= it }", "= it }.andRestart()"), "settings_uncap doesn't set a property of AppPrefs in a way this scanner reads"),
+    # a setting shown by something else, or by a part of the screen in another file
+    ("      NetworkSettings(prefs, onInsignia)\n", "      SliderItem(stringResource(R.string.settings_sharpness), onChange = { prefs.sharpness = it })\n", "the list has SliderItem, which this scanner doesn't read"),
+    ("NetworkSettings(prefs, onInsignia)", "GraphicsSettings(Modifier.padding(8.dp))", "the list has GraphicsSettings, which this scanner doesn't read"),
+    ("  if (scaleDialog) {\n", "  if (sharpnessDialog) {\n    SliderDialog(onPick = { prefs.sharpness += it })\n  }\n  if (scaleDialog) {\n", "sharpness is a setting this scanner finds no row for"),
+    ("  if (scaleDialog) {\n", "  if (sharpnessDialog) {\n    SharpnessDialog(prefs)\n  }\n  if (scaleDialog) {\n", "the settings are handed to something this scanner doesn't read"),
+    ("      NetworkSettings(prefs, onInsignia)\n", "      networkSettings(prefs, onInsignia)\n", "the list has networkSettings, which this scanner doesn't read"),
+    ("language = it; languageDialog = false }", "language = it; languageDialog = false; restart() }", "language is a setting this scanner finds no row for"),
+    # what the rows are under
+    ("      Section(stringResource(R.string.settings_section_graphics))\n", "      if (hd) {\n        Section(stringResource(R.string.settings_section_graphics))\n      }\n", "Section where this can't tell which rows it is a heading for"),
+    ("      ListItem(\n        headlineContent = { Text(stringResource(R.string.settings_aspect))", "      if (hd) {\n        Text(stringResource(R.string.settings_section_graphics))\n      }\n      ListItem(\n        headlineContent = { Text(stringResource(R.string.settings_aspect))", "Text where this can't tell which rows it is a heading for"),
+    ("Section(stringResource(R.string.settings_section_graphics))", 'Section("Graphics")', 'a title that isn\'t one of the app\'s texts: "Graphics"'),
+    ("Section(stringResource(R.string.settings_section_graphics))", "SectionHeader(stringResource(R.string.settings_section_graphics))", "the list has SectionHeader, which this scanner doesn't read"),
+    ("      Section(stringResource(R.string.settings_section_graphics))\n", "", "settings_language's row comes after a part in another file, so what is above it isn't known"),
+    ("  SubScreen(title = ", "  Scaffold(title = ", "not one screen with a list"),
+    ("/** The render scales", "@Composable\nfun Pacing() {\n  SwitchItem(title = stringResource(R.string.settings_uncap), onChange = { v = it; prefs.showHitches = it })\n}\n\n/** The render scales",
+     "settings_uncap's row isn't in the screen's list, so what is above it isn't known"),
+    ("if (BuildConfig.DEBUG) {", "if (BuildConfig.DEBUG && hitches) {", "what a debug build shows, told apart in a way this scanner doesn't read"),
+    # a choice's dialog, its values and their labels
+    ("clickable { scaleDialog = true }", "clickable(onClick = openScale)", "settings_scale's dialog isn't opened by one row with its title"),
+    ("Text(stringResource(R.string.settings_scale)) }", "Text(stringResource(R.string.settings_scale_native)) }", "settings_scale's dialog isn't opened by one row with its title"),
+    ("SCALES.map { it to scaleLabel(it) }", "SCALES.map { it to scaleLabel(it) } + custom", "options this scanner doesn't read: SCALES.map { it to scaleLabel(it) } + custom"),
+    ("(1..3).toList()", "(1..3).toList() + 6", "SCALES isn't a list this scanner reads"),
+    ('listOf("auto", "4:3", "stretch")', 'listOf("auto", "4:3") + MORE', "ASPECTS isn't a list this scanner reads"),
+    ("NativeCoreActivity.UPSCALE_BILINEAR, ", "NativeCoreActivity.UPSCALE_LANCZOS, ", "UPSCALERS isn't a list this scanner reads"),
+    ('"auto", "4:3", "stretch"', '"auto", "4:3", "16:9", "stretch"', "aspectLabel gives auto and 16:9 one label"),
+    ('  "4:3" -> R.string', '  "4:3", "16:10" -> R.string', 'aspectLabel gives a label in a way this scanner doesn\'t read: "4:3", "16:10" -> R.string.settings_aspect_4_3'),
+    ("  NativeCoreActivity.UPSCALE_SGSR -> R.string", "  NativeCoreActivity.UPSCALE_FSR -> R.string", "upscaleLabel gives a label in a way this scanner doesn't read: NativeCoreActivity.UPSCALE_FSR -> R.string.settings_upscale_sgsr"),
+    ("fun upscaleLabel(value: String) = when (value) {", "fun upscaleLabel(value: String) = when (value.lowercase()) {", "upscaleLabel isn't a function this scanner reads"),
+    ('else "${value}x"', 'else "×$value"', "scaleLabel isn't a function this scanner reads"),
+    ('  "stretch" -> R.string.settings_aspect_stretch\n', '  "stretch" -> R.string.settings_aspect_stretch\n  "4:3" -> R.string.settings_aspect_auto\n', 'aspectLabel gives a label in a way this scanner doesn\'t read: "4:3" -> R.string.settings_aspect_auto'),
+    ("internal val SCALES", "object Short {\n  fun scaleLabel(value: Int) = if (value == 1) stringResource(R.string.settings_scale) else \"${value}\"\n}\n\ninternal val SCALES", "scaleLabel isn't a function this scanner reads"),
+])
+def test_a_settings_screen_that_changed_shape_is_a_scanner_problem(old, new, problem):
+    with pytest.raises(ScanError, match=rf"^{hakux.SCREEN}(:\d+)?: {re.escape(problem)}"):
+        scan(replaced(hakux.SCREEN, old, new))
+
+
+def test_a_choice_whose_row_only_a_debug_build_shows_is_as_if_it_had_none():
+    row = "      ListItem(\n        headlineContent = { Text(stringResource(R.string.settings_scale)) },\n        modifier = Modifier.clickable { scaleDialog = true },\n      )\n"
+    keys = {key.key: key for key in scan(replaced(hakux.SCREEN, row, f"      if (BuildConfig.DEBUG) {{\n{row}      }}\n")).facts.keys}
+    assert keys["render_scale",] == Key(PREFS, ("render_scale",), "int", "1")
+
+
+@pytest.mark.parametrize("written", ["Resolution <b>scale</b>", "Resolution scale (%1$s)", "Resolution\\u00a0scale", "@string/settings_scale_native", '"Resolution scale"', "Resolution\n    scale"])
+def test_a_text_the_app_doesnt_show_as_it_is_written_is_a_scanner_problem(written):
+    with pytest.raises(ScanError, match=rf"^{hakux.TEXTS}: settings_scale is a text this scanner doesn't read: "):
+        scan(replaced(hakux.TEXTS, ">Resolution scale<", f">{written}<"))
+
+
+def test_a_property_the_settings_class_file_has_twice_is_a_scanner_problem():
+    again = 'class GamePrefs(private val sp: SharedPreferences) {\n  var renderScale: Int\n    get() = sp.getInt("game_scale", 1)\n    set(value) = sp.edit { putInt("game_scale", value) }\n}\n'
+    with pytest.raises(ScanError, match=rf"^{hakux.SCREEN}:\d+: settings_scale doesn't set a property of AppPrefs in a way this scanner reads$"):
+        scan({hakux.PREFS: APP_PREFS_KT + again})
+
+
+def test_a_text_or_a_default_the_screen_doesnt_have_is_a_scanner_problem():
+    with pytest.raises(ScanError, match=f"^{hakux.TEXTS}: no string settings_scale, which {hakux.SCREEN} refers to$"):
+        scan(replaced(hakux.TEXTS, 'name="settings_scale"', 'name="settings_render_scale"'))
+    with pytest.raises(ScanError, match=rf"^{hakux.SCREEN}:\d+: render_scale's default '5' isn't one of the values its row offers$"):
+        scan(replaced(hakux.CORE, "DEFAULT_SCALE = 1", "DEFAULT_SCALE = 5"))
+    with pytest.raises(ScanError, match=rf"^{hakux.SCREEN}: no setting this scanner reads$"):
+        scan({hakux.SCREEN: 'SubScreen(title = stringResource(R.string.settings_title)) {\n  Section(stringResource(R.string.settings_section_display))\n}\n'})
+
+
+def test_a_settings_screen_that_only_moved_things_around_still_scans():
+    tidied = SCREEN_KT.replace("        checked = uncapped,\n" + UNCAP, "        // on by default\n" + UNCAP + "        checked = uncapped,\n")
+    tidied = tidied.replace('listOf("auto", "4:3", "stretch")', 'listOf(\n  "auto",  // the game\'s\n  "4:3",\n  "stretch",\n)')
+    display = "      Section(stringResource(R.string.settings_section_display))\n"
+    debug = '      if (BuildConfig.DEBUG) {\n        Section("Debug")\n        DebugPanel(raw)\n        SwitchItem(title = "Raw", onChange = { raw = it })\n      }\n'
+    tidied = tidied.replace(display, display + debug)  # whatever only a debug build shows
+    assert tidied.count("// ") == SCREEN_KT.count("// ") + 2 and "DebugPanel" in tidied and scan({hakux.SCREEN: tidied}).facts == scan().facts
+
+
 @pytest.mark.parametrize("text, marker", [
     (MARKED, "sharedpreferences"), ('package x\n\nclass Net\nval Context.net by preferencesDataStore(name = "network")\n', "datastore"),
 ])
@@ -324,7 +572,7 @@ def test_a_delegate_to_a_store_is_a_second_file_too():
     (hakux.PREFS, "class AppPrefs(", "/**\n * The SharedPreferences (not a DataStore) both processes read.\n */\nclass AppPrefs("),
 ])
 def test_naming_the_type_is_not_opening_a_second_file(path, old, new):
-    assert len(scan(replaced(path, old, new)).facts.keys) == 7
+    assert len(scan(replaced(path, old, new)).facts.keys) == len(scan().facts.keys)
 
 
 def test_a_renamed_preferences_file_takes_its_keys_with_it():
```

- [x] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/test_scan_hakux.py`
Expected: `AttributeError: module 'reap.scan.apps.hakux' has no attribute 'SCREEN'`.

- [x] **Step 3: Read the screen**

`src/reap/scan/apps/hakux.py`:

```diff
diff --git a/src/reap/scan/apps/hakux.py b/src/reap/scan/apps/hakux.py
index f06181b..a83eb1e 100644
--- a/src/reap/scan/apps/hakux.py
+++ b/src/reap/scan/apps/hakux.py
@@ -1,12 +1,13 @@
 """hakuX's scanner: its keys and places, read from hakuX's source with the generic Android readers
-(reap.scan.apps.android).
+(reap.scan.apps.android), and what its settings screen shows of the keys, with the Kotlin ones (reap.scan.apps.kotlin).
 
 hakuX is a fork of X1 BOX, xemu's Android port, that replaced xemu's core at v1.0.0. It keeps every setting in private
 storage, its screens are Compose, not preference XML, and it needs no BIOS, so nothing known of Xemu's storage holds for
-it. At the release's commit this reads the settings class and the core's activity for the keys, the setup screen and the
-storage helper for the picked games folder, the hard disk and savestate classes for saves and states, the controllers'
-default binds, and the Gradle file for the build and the version. The lines below are the facts the places rest on: one
-that has gone or changed is a ScanError (docs/topics/scanning.md#building-or-fixing-a-scanner).
+it. At the release's commit this reads the settings class and the core's activity for the keys, the settings screen and
+the app's texts for their labels, values and headings, the setup screen and the storage helper for the picked games
+folder, the hard disk and savestate classes for saves and states, the controllers' default binds, and the Gradle file for
+the build and the version. The lines below are the facts the places rest on: one that has gone or changed is a ScanError
+(docs/topics/scanning.md#building-or-fixing-a-scanner).
 """
 
 from __future__ import annotations
@@ -14,11 +15,12 @@ from __future__ import annotations
 import re
 from pathlib import Path
 
-from reap.appdata import Alternative, Build, Facts, Input, Key, Mover, Place, Scan, place_item
+from reap.appdata import Alternative, Build, Facts, Input, Key, Mover, Place, Scan, key_item, place_item
 from reap.errors import ScanError
 from reap.net import Http
-from reap.scan.apps import android
-from reap.scan.apps.android import CodeFile, Layout, Spec, Unread
+from reap.scan.apps import android, kotlin
+from reap.scan.apps.android import CodeFile, Layout, Resources, Spec, Unread
+from reap.scan.apps.kotlin import Row
 from reap.scan.gitcache import GitCache
 from reap.scan.release import Release, pack_release
 from reap.scan.tree import Tree
@@ -38,8 +40,10 @@ HDD_STORE = PKG + "data/hdd/HddStore.kt"
 XBOX_HDD = PKG + "data/hdd/XboxHdd.kt"
 STATES = PKG + "data/SaveStateStore.kt"
 CONTROLLERS = PKG + "data/Controllers.kt"
+SCREEN = PKG + "ui/settings/SettingsScreen.kt"
+TEXTS = APP + "src/main/res/values/strings.xml"
 
-LAYOUT = Layout(settings="android/settings.gradle.kts")
+LAYOUT = Layout(settings="android/settings.gradle.kts", strings=TEXTS, values=(TEXTS,))
 SPEC = Spec(
     code_files=(CodeFile(PREFS), CodeFile(CORE)),
     constants_from=((CORE, "NativeCoreActivity"),),
@@ -63,6 +67,21 @@ SPEC = Spec(
 )
 BEYOND = SPEC.beyond
 
+# What the settings screen has that this doesn't read, each with why: a choice by the name of its title, which keeps its
+# label where it sets a property; a property of AppPrefs the screen sets some other way; a part of the screen in a file of
+# its own, by its function.
+LEFT = {
+    "settings_language": "its labels: each language in its own words, from a map, and one the app builds as it runs",
+    "settings_clock": "the console's clock, a time you pick",
+    "settings_theme": "set through AppTheme, not AppPrefs",
+    "clockOffset": "the clock again, as an offset from the phone's time",
+    "gamesFolders": "the folders you pick",
+    "NetworkSettings": "the network's mode and addresses",
+}
+# What the screen's list is made of: the parts this reads, and those that show no setting. Another stops the scan: it might
+# show one, or be a heading for the rows after it.
+PARTS = frozenset({"ActionItem", "Column", "DeleteButton", "Hint", "ListItem", "Section", "SwitchItem", "Text"})
+
 # Each place's facts: (file, line, what it shows). Each is a whole line of the source, not a part of one, so a line that
 # gains a condition or a fallback (`folder ?: File(filesDir, …)`) is a scanner problem. A place's `where` is its first.
 ROMS_LINES = (
@@ -80,6 +99,27 @@ SAVES_LINES = (
 STATES_LINES = ((STATES, 'private val root = File(context.filesDir, "native/states")', "the savestates' folder"),)
 INPUT_LINES = ((CONTROLLERS, "XInput.A to key(KeyEvent.KEYCODE_BUTTON_A),", "the default binds"),)
 
+# A property of AppPrefs, whose getter and setter name one key. The getter may run on for a line.
+_PROPERTY = re.compile(
+    r"^  var (?P<name>\w+): [\w<>?]+\n    get\(\) = sp\.get\w+\((?P<key>[\w.]+), .*\n(?:      .*\n)?"
+    r"    set\(value\) = sp\.edit \{ put\w+\((?P=key), value\) \}$",
+    re.MULTILINE,
+)
+_TITLE = re.compile(r"stringResource\(R\.string\.(\w+)\)")
+# An escape, quotes, another text's name, a place for a value, or a line break or a run of spaces, which Android shows as one.
+_NOT_PLAIN = re.compile(r'\\|^["@]|"$|%(?:\d+\$)?[sd]|\s\s|[^\S ]')
+_HEADLINE = re.compile(r"\{ Text\(stringResource\(R\.string\.(\w+)\)\) \}")
+_SWITCHED = re.compile(r"\{ \w+ = it; prefs\.(\w+) = it \}")
+_PICKED = re.compile(r"\{ \w+ = it; prefs\.(\w+) = it; (\w+) = false \}")  # and the dialog it closes
+_OURS = "val prefs = remember { AppPrefs(context) }"  # how the screen gets the settings
+_MENTIONED = re.compile(r"\bprefs\b(?:\.(\w+))?|\bAppPrefs\(")
+_DEBUG = re.compile(r"\bBuildConfig\.DEBUG\b")
+_DEBUG_ONLY = re.compile(r"\bif \((BuildConfig\.DEBUG)\) \{")
+_OPTIONS = re.compile(r"([A-Z_]+)\.map \{ it to (?:stringResource\((\w+)\(it\)\)|(\w+)\(it\)) \}")
+_RANGE = re.compile(r"\((\d+)\.\.(\d+)\)\.toList\(\)")
+_BRANCH = re.compile(r'([\w.]+|"[^"\\$]*") -> R\.string\.(\w+)')
+_NUMBERED = r'if \(value == (\d+)\) stringResource\(R\.string\.(\w+)\) else "\$\{value\}(\w*)"$'
+
 _APP_ID = re.compile(r'^\s*applicationId = "([^"]+)"\s*$')
 _TARGET = re.compile(r"^\s*targetSdk = (\d+)\s*$")
 _VERSION = re.compile(r'^\s*versionName = "([^"]+)"\s*$')
@@ -108,6 +148,11 @@ def scan(tree: Tree) -> Scan:
         only_file(read(path), prefs, path, read)
     keys: list[Key] = []
     android.code_keys(read, SPEC, {"default": prefs}, [], {}, keys, where)
+    rows = _Screen(read).rows()
+    for index, key in enumerate(keys):
+        if row := rows.get(key.key[0]):
+            keys[index] = row.describe(key)
+            where[key_item(key.file, key.key)] += f", {row.at}"
     places["roms"] = Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
     places["saves"] = Place("folder", purpose="saves", at=(Alternative("private", "files/native/hdd/Partition1/UDATA"),))
     places["states"] = Place("folder", purpose="states", at=(Alternative("private", "files/native/states"),))
@@ -117,6 +162,188 @@ def scan(tree: Tree) -> Scan:
     return Scan(Facts(build_, version, places, Input("by_keycode", None), tuple(keys)), where)
 
 
+# --- the settings screen --------------------------------------------------------------------------------
+
+
+class _Screen:
+    """hakuX's settings screen, for what it shows of each key: its label, the titles above it, and a choice's values.
+
+    It is one list, in order, so what is above a row is the screen's title and the last heading before it. A switch and a
+    choice each set a property of AppPrefs, whose getter and setter name the key. A choice is a dialog, and its place in
+    the list is that of the row that opens it. What only a debug build shows is passed over. A row outside the list is a
+    scanner problem, and so is a part of the list that isn't in PARTS, and any setting this file so much as mentions (every
+    one it can change shows its value first) that no row read here sets, unless LEFT names it. A row that has left the
+    screen is none: its key has no label then."""
+
+    def __init__(self, read: android.Reader) -> None:
+        self.text = kotlin.code(read(SCREEN), SCREEN)
+        self.xml, self.texts = read(TEXTS), Resources(read, layout=LAYOUT)
+        prefs = read(PREFS)
+        self.constants = {f"AppPrefs.{name}": value for name, value in android.constant_values(prefs).items()}
+        self.constants |= {f"NativeCoreActivity.{name}": value for name, value in android.constant_values(read(CORE)).items()}
+        code = kotlin.code(prefs, PREFS)
+        named = {found["name"]: found["key"] for found in _PROPERTY.finditer(code) if len(re.findall(rf"\bva[lr] {found['name']}\b", code)) == 1}
+        self.keys = {name: self.constants.get(key if "." in key else f"AppPrefs.{key}") for name, key in named.items()}
+        screens = kotlin.calls(self.text, "SubScreen", SCREEN)
+        if len(screens) != 1 or screens[0].block is None:
+            raise ScanError(f"{SCREEN}: not one screen with a list")
+        self.title, self.list = self._title(screens[0]), screens[0].block
+        self.debug = self._debug_only()
+        self.headings: list[tuple[int, str | None]] = []  # None: a part in another file, which may have headings of its own
+        parts = [call for call in kotlin.calls(self.text, r"\w+", SCREEN, *self.list) if not _inside(call.start, self.debug)]
+        margin = min((self._column(call) for call in parts if call.name == "Section"), default=0)
+        in_rows = [(call.start + 1, call.end) for call in parts if call.name in PARTS - {"Column", "Text"}]
+        for call in parts:
+            straight = self._column(call) == margin
+            if call.name in {"Section", *LEFT} and not straight or call.name == "Text" and not _inside(call.start, in_rows):
+                # A heading in an `if` is there for some rows and not others, and a Text in no row could be a heading.
+                raise ScanError(f"{self._at(call.start)}: {call.name} where this can't tell which rows it is a heading for")
+            if call.name == "Section" or call.name in LEFT:
+                self.headings.append((call.start, self._title(call) if call.name == "Section" else None))
+            elif call.name not in PARTS and (straight or call.name[0].isupper()):
+                raise ScanError(f"{self._at(call.start)}: the list has {call.name}, which this scanner doesn't read")
+        self.left = [(call.start, call.end) for call in parts if call.name in LEFT]
+
+    def rows(self) -> dict[str, Row]:
+        """The row of each key the screen shows."""
+        rows: dict[str, Row] = {}
+        mentioned = [(found.start(), found[1]) for found in _MENTIONED.finditer(self.text.replace(_OURS, " " * len(_OURS)))]
+        known = {*LEFT, *(name for start, name in mentioned if _inside(start, self.debug))}
+        for call in kotlin.calls(self.text, "SwitchItem|ChoiceDialog", SCREEN):
+            if _inside(call.start, self.debug):
+                continue
+            at, title = self._at(call.start), self._name(call.argument("title", 0), call.start)
+            choice = call.name == "ChoiceDialog"
+            sets = _PICKED.fullmatch(call.named.get("onPick", "")) if choice else _SWITCHED.fullmatch(call.named.get("onChange", ""))
+            if sets is None and title in LEFT:
+                continue
+            key = self.keys.get(sets[1]) if sets else None
+            if sets is None or key is None:
+                raise ScanError(f"{at}: {title} doesn't set a property of AppPrefs in a way this scanner reads")
+            known.add(sets[1])
+            start = self._opener(sets[2], title, at) if choice else call.start
+            if _inside(start, self.debug):  # a choice whose row is in such a block, and its dialog outside it
+                continue
+            if not _inside(start, [self.list]):
+                raise ScanError(f"{self._at(start)}: {title}'s row isn't in the screen's list, so what is above it isn't known")
+            if key in rows:
+                raise ScanError(f"{self._at(start)}: {title} is the second row for {key}, after {rows[key].at}")
+            above = [heading for index, heading in self.headings if index < start]
+            if above[-1:] == [None]:
+                raise ScanError(f"{self._at(start)}: {title}'s row comes after a part in another file, so what is above it isn't known")
+            values = self._values(call, at) if choice and title not in LEFT else None
+            rows[key] = Row(self._text(title), (self.title, *above[-1:]), values, self._at(start))
+        for start, name in mentioned:
+            if name not in known and not _inside(start, self.left):
+                what = f"{name} is a setting this scanner finds no row for" if name else "the settings are handed to something this scanner doesn't read"
+                raise ScanError(f"{self._at(start)}: {what}")
+        if not rows:
+            raise ScanError(f"{SCREEN}: no setting this scanner reads")
+        return rows
+
+    def _at(self, index: int) -> str:
+        return f"{SCREEN}:{kotlin.line(self.text, index)}"
+
+    def _column(self, call: kotlin.Call) -> int:
+        return call.start - self.text.rfind("\n", 0, call.start) - 1
+
+    def _name(self, expression: str, index: int) -> str:
+        """The name of the app's text a title is."""
+        title = _TITLE.fullmatch(expression)
+        if title is None:
+            raise ScanError(f"{self._at(index)}: a title that isn't one of the app's texts: {expression or 'none'}")
+        return title[1]
+
+    def _text(self, name: str) -> str:
+        text = self.texts.string(f"@string/{name}", SCREEN)
+        if _NOT_PLAIN.search(text) or not re.search(rf'<string [^<>]*\bname="{name}"[^<>]*>[^<]*</string>', self.xml):
+            raise ScanError(f"{TEXTS}: {name} is a text this scanner doesn't read: {text}")
+        return text
+
+    def _title(self, call: kotlin.Call) -> str:
+        return self._text(self._name(call.argument("title", 0), call.start))
+
+    def _debug_only(self) -> list[tuple[int, int]]:
+        """Where each block only a debug build shows starts and ends."""
+        blocks = {found.start(1): found.end() - 1 for found in _DEBUG_ONLY.finditer(self.text)}
+        for found in _DEBUG.finditer(self.text):
+            if found.start() not in blocks:
+                raise ScanError(f"{self._at(found.start())}: what a debug build shows, told apart in a way this scanner doesn't read")
+        return [(start, kotlin.close(self.text, start, SCREEN)) for start in blocks.values()]
+
+    def _opener(self, dialog: str, title: str, at: str) -> int:
+        """Where the row that opens a choice's dialog is. It has the dialog's title, which is the label to look for."""
+        opens = [found.start() for found in re.finditer(rf"\b{dialog} = true\b", self.text)]
+        rows = [call for call in kotlin.calls(self.text, "ListItem", SCREEN) if len(opens) == 1 and call.start < opens[0] < call.end]
+        headline = _HEADLINE.fullmatch(rows[0].named.get("headlineContent", "")) if len(rows) == 1 else None
+        if headline is None or headline[1] != title:
+            raise ScanError(f"{at}: {title}'s dialog isn't opened by one row with its title")
+        return rows[0].start
+
+    def _values(self, call: kotlin.Call, at: str) -> tuple[tuple[str, str], ...]:
+        """A choice's values, as the app stores them, each with its label: a list of the file, and the function of the file
+        that gives a value its label."""
+        options = _OPTIONS.fullmatch(call.named.get("options", ""))
+        if options is None:
+            raise ScanError(f"{at}: options this scanner doesn't read: {call.named.get('options', 'none')}")
+        stored = self._stored(options[1], at)
+        if options[3]:
+            number, label, suffix = self._numbered(options[3], at)
+            return tuple((value, label if value == number else value + suffix) for value in stored)
+        labels, other = self._labels(options[2], at)
+        unnamed = [value for value in stored if value not in labels]
+        if len(unnamed) > 1:
+            raise ScanError(f"{at}: {options[2]} gives {' and '.join(unnamed)} one label")
+        return tuple((value, labels.get(value, other)) for value in stored)
+
+    def _stored(self, name: str, at: str) -> list[str]:
+        """The values of a list the file declares: texts and constants, or a range of numbers."""
+        expression = kotlin.declared(self.text, name, SCREEN)
+        if numbers := _RANGE.fullmatch(expression):
+            return [str(number) for number in range(int(numbers[1]), int(numbers[2]) + 1)]
+        values = [self._value(item) for item in kotlin.items(expression, SCREEN) or [""]]
+        if None in values:
+            raise ScanError(f"{at}: {name} isn't a list this scanner reads")
+        return values
+
+    def _value(self, expression: str) -> str | None:
+        return kotlin.string(expression) if expression.startswith('"') else self.constants.get(expression)
+
+    def _labels(self, function: str, at: str) -> tuple[dict[str, str], str]:
+        """The label a `when` gives each value it names, and the one it gives any other."""
+        when = re.search(rf"\bfun {function}\(value: String\) = when \(value\) \{{", self.text)
+        body = self.text[when.end() : kotlin.close(self.text, when.end() - 1, SCREEN) - 1] if when and self._once(function) else ""
+        labels: dict[str, str] = {}
+        for branch in filter(None, (line.strip() for line in body.splitlines())):
+            given = _BRANCH.fullmatch(branch)
+            value = None if given is None else "else" if given[1] == "else" else self._value(given[1])
+            if given is None or value is None or value in labels:
+                raise ScanError(f"{at}: {function} gives a label in a way this scanner doesn't read: {branch}")
+            labels[value] = self._text(given[2])
+        if "else" not in labels:
+            raise ScanError(f"{at}: {function} isn't a function this scanner reads")
+        other = labels.pop("else")
+        return labels, other
+
+    def _once(self, function: str) -> bool:
+        """Whether the file has one function of the name, so that this reads the one that is called."""
+        return len(re.findall(rf"\bfun {function}\b", self.text)) == 1
+
+    def _numbered(self, function: str, at: str) -> tuple[str, str, str]:
+        """The number a function has a text for, that text, and what it puts after any other number."""
+        found = re.search(rf"\bfun {function}\(value: Int\) = {_NUMBERED}", self.text, re.MULTILINE)
+        if found is None or not self._once(function):
+            raise ScanError(f"{at}: {function} isn't a function this scanner reads")
+        return found[1], self._text(found[2]), found[3]
+
+
+def _inside(index: int, spans: list[tuple[int, int]]) -> bool:
+    return any(start <= index < end for start, end in spans)
+
+
+# --- places, build and version ---------------------------------------------------------------------------
+
+
 def shown(read: android.Reader, lines: tuple[tuple[str, str, str], ...]) -> str:
     """Where a fact's first line is, once every one of its lines is there, whole."""
     found: list[str] = []
```

`src/reap/scan/apps/android.py`:

```diff
diff --git a/src/reap/scan/apps/android.py b/src/reap/scan/apps/android.py
index 2fd4c61..bdfd476 100644
--- a/src/reap/scan/apps/android.py
+++ b/src/reap/scan/apps/android.py
@@ -128,8 +128,8 @@ class Unread:
 @dataclass(frozen=True, kw_only=True)
 class Layout:
     """Where an app's source keeps what the readers read, each a path from the repository's root. Only `settings` is
-    needed by every scanner: the rest are for the preference-screen readers, and an app with no such screens (hakuX,
-    whose screens are Compose) leaves them out."""
+    needed by every scanner: the rest are for the preference-screen readers. An app with no such screens leaves them out,
+    but for `strings` and `values` where its scanner reads the app's texts (hakuX, whose screens are Compose)."""
 
     settings: str  # the Gradle settings file; the modules it includes are folders beside it
     java: str = ""  # the folder classes are read from, ending in /: a custom class or a fragment is <java><its dotted name as folders>.kt
```

- [x] **Step 4: Run them again.** Expected: 87 passed.

- [x] **Step 5: Store the reviewed release's scan again.** `accept` would take a newer release if there is one, so this runs
  the scanner on the release the mapping was reviewed at. Don't commit the script:

```bash
uv run python - <<'PY'
from pathlib import Path

from reap import appdata
from reap.scan.apps import SCANNERS
from reap.scan.gitcache import GitCache
from reap.scan.tree import GitTree

apps, cache = Path("src/reap/data/apps"), GitCache(Path("var/sources"))
for app in ("hakux",):
    scanner, source = SCANNERS[app], appdata.load_stored(apps, app).source
    commit = cache.fetch(scanner.SOURCE, f"refs/tags/{source.release}", source.commit)
    scan = scanner.scan(GitTree(cache, scanner.SOURCE, commit, source.release))
    appdata.save_stored(apps, appdata.StoredScan(app, source, scan.facts))
PY
```

- [x] **Step 6: Prove it, and read what changed**

```bash
uv run reap-scan apps scan hakux --reviewed
```

Expected: `hakux v1.3.0: reproduces the stored scan`. Then read `git diff src/reap/data/apps/hakux.scan.json`: 15 lines
change, each a key that gains a `label` and a `menu_path`; five of them become `enum` with `values`; no line is added or
removed. Check three labels and their headings against
`android/app/src/main/res/values/strings.xml` and `…/ui/settings/SettingsScreen.kt` at the release.

- [x] **Step 7: Run the suite on both Pythons.** Expected: 1992 passed, 1 skipped.

- [x] **Step 8: Commit** the scanner and the scan together: `git commit -m "hakuX's scanner reads its settings screen: labels, values, and where each setting is"`

---

### Task 4: ARMSX2's settings and its Renderer tab

ARMSX2 saves its settings with one function, `toJson`: one `put("<name>", <group>.<property>)` a line, whose property has a
type and a default in the class it belongs to. `toGlobalJson` is that, less the names only a game has. A row of a tab names
its setting in `field`, and has to change that same property. The reader starts at `RendererTab` and follows each
function of its two files it calls, so a row is under the titles its function is called under.

**Files:**
- Create: `src/reap/scan/apps/armsx2settings.py`, `tests/armsx2_tree.py`
- Modify: `src/reap/scan/apps/kotlin.py` (`around`, `items`), `src/reap/scan/apps/armsx2.py`
- Modify: `src/reap/data/apps/armsx2.scan.json`, by the script in Step 6
- Test: `tests/test_scan_armsx2settings.py`, `tests/test_scan_armsx2.py`, `tests/test_scan_kotlin.py`

**Interfaces:**
- Consumes: `kotlin` (Task 2), whose `items(expression, path, of="listOf")` takes the name of another call here, and which
  gains `around(text, index, path, start) -> list[int]`, where each bracket open at an index opens;
  `android.constant_values`.
- Produces: `armsx2settings.keys(read, file, where) -> list[Key]`, which adds each key's place to `where`;
  `armsx2settings.FILES`, `SETTINGS`, `STORE`, `TAB`, `BACKEND`, `HUB`, `ENGLISH`, `SCRUBBER`, `SAVED_AS`, `LEFT`,
  `PLAIN`, `ARGUMENTS`, `NO_DEFAULT`, `SECRETS`, `NOT_SECRET`;
  `tests.armsx2_tree.SETTINGS_FILES`, the made-up source of those seven files.

- [x] **Step 1: Write the failing tests**

Create `tests/armsx2_tree.py`:

```python
"""ARMSX2's settings files, made up in the shape of its source at 3.0.5: what reap.scan.apps.armsx2settings reads."""

from reap.scan.apps import armsx2settings

SETTINGS_KT = """package com.armsx2.config

data class Dev9HostMapping(
    val name: String,
)

/** RetroAchievements (one of the emulator core's settings). */
data class AchievementsSettings(
    val enabled: Boolean = true,
)

data class EmuCoreSettings(
    val achievements: AchievementsSettings = AchievementsSettings(),
    val dynamicPacing: Boolean = false,  // only a game has it
)

data class DisplaySettings(
    val gsSplitChoice: Int = Settings.THREAD_AUTO,
    val showOverscan: Boolean = false,
)

data class OutputSettings(
    /** 0 Stretch, 1 Auto, 2 4:3: saved by number, so never renumber. */
    val aspectRatio: Int = 1,
    val customAspectRatio: Float = 16f / 9f,
    val deinterlaceMode: Int = 7,
    val framerateNtsc: Float = 59.94f,
    val renderer: String = "vulkan",
    val upscaleFloat: Float = 1.0f,
)

data class GraphicsSettings(
    val displayBilinear: Int = 1,
    val fxaa: Boolean = false,
    val overlayOpacity: Int = 100,
    val shaderChainEnabled: Boolean = false,
    val shaderChainParams: Map<String, Map<String, Float>> = emptyMap(),
)

data class NetworkSettings(
    val hosts: List<Dev9HostMapping> = emptyList(),
    val localLinkRoomCode: String = "",
)

data class Settings(
    val emuCore: EmuCoreSettings = EmuCoreSettings(),
    val display: DisplaySettings = DisplaySettings(),
    val output: OutputSettings = OutputSettings(),
    val graphics: GraphicsSettings = GraphicsSettings(),
    val network: NetworkSettings = NetworkSettings(),
) {
    private fun put(section: String, key: String, type: String, value: String) {
        else NativeApp.setSetting(section, key, type, value)
    }

    fun applyTo() {
        put("EmuCore/Speedhacks", "EECycleRate", "int", cpu.eeCycleRate.toString())
    }

    internal fun toGlobalJson(): JSONObject = toJson().apply { remove("dynamicPacing") }

    fun toJson(): JSONObject = JSONObject().apply {
        put("achievementsEnabled", emuCore.achievements.enabled)
        put("dynamicPacing", emuCore.dynamicPacing)
        put("gsSplitChoice", display.gsSplitChoice)
        put("showOverscan", display.showOverscan)
        put("aspectRatio", output.aspectRatio)
        put("customAspectRatio", output.customAspectRatio.toDouble())
        put("deinterlaceMode", output.deinterlaceMode)
        put("framerateNtsc", output.framerateNtsc.toDouble())
        put("renderer", output.renderer)
        put("upscaleFloat", output.upscaleFloat.toDouble())
        put("dev9EthHosts", JSONArray().apply {
            network.hosts.forEach { h ->
                put(JSONObject().apply { put("name", h.name) })
            }
        })
        put("localLinkRoomCode", network.localLinkRoomCode)
        // The picture's own.
        put("displayBilinear", graphics.displayBilinear)
        put("fxaa", graphics.fxaa)
        put("overlayOpacity", graphics.overlayOpacity)
        put("shaderChainEnabled", graphics.shaderChainEnabled)
        put("shaderChainParams", shaderChainParamsToJson(graphics.shaderChainParams))
    }

    companion object {
        const val THREAD_AUTO = 0
        const val RENDERER_VULKAN = "vulkan"
    }
}
"""
STORE_KT = """package com.armsx2.config

object ConfigStore {
    private const val KEY_GLOBAL = "config.global"

    fun saveGlobal(s: Settings) {
        MainActivityRuntime.prefs.edit { putString(KEY_GLOBAL, s.toGlobalJson().toString()) }
    }
}
"""
TAB_KT = """package com.armsx2.ui.settings

internal data class UpscaleOption(val value: Float, val label: String)

internal val UPSCALE_OPTIONS = listOf(
    // Fewer pixels than the console's own.
    UpscaleOption(0.5f, "0.5x"),
    UpscaleOption(1.0f, "Native"),
    UpscaleOption(2.0f, "2x"),
)

@Composable
fun RendererTab(state: MutableState<Settings>) {
    val s = state.value
    fun apply(updated: Settings) = InGameOverlay.saveSettings(updated)
    Column(modifier = Modifier.fillMaxWidth()) {
        CollapsibleSection(str("renderer.section.displayResolution"), initiallyExpanded = true) {
            RendererBackendSection(state)
            SettingsDivider()
            SegmentedRow(
                label = str("renderer.gsBackThread.label"),
                options = threadChoiceOptions(),
                selectedIndex = s.display.gsSplitChoice,
                field = "gsSplitChoice",
            ) {
                apply(s.copy(display = s.display.copy(gsSplitChoice = it)))
            }
            val upscaleIndex = if (showCustom) customIndex else presetIndex
            SegmentedGridRow(
                label = str("renderer.upscale.label"),
                options = UPSCALE_OPTIONS.map { it.label } + str("renderer.upscale.custom"),
                selectedIndex = upscaleIndex,
                columns = 4,
                onChange = { index ->
                    val mult = UPSCALE_OPTIONS[index].value
                    apply(s.copy(output = s.output.copy(upscaleFloat = mult)))
                },
                field = "upscaleFloat",
            )
            if (upscaleIndex == customIndex) {
                IntSliderRow(
                    label = str("renderer.upscale.customScale"),
                    value = (s.output.upscaleFloat * 100f).roundToInt(),
                    onChange = { pct -> apply(s.copy(output = s.output.copy(upscaleFloat = pct / 100f))) },
                    field = "upscaleFloat",
                )
            }
            SegmentedRow(
                label = str("renderer.displayMode.label"),
                // A new shape goes last.
                options = listOf("Stretch", "Auto", "4:3"),
                selectedIndex = s.output.aspectRatio.coerceIn(0, 2),
                onChange = { apply(s.copy(output = s.output.copy(aspectRatio = it))) },
                field = "aspectRatio",
            )
        }
        CollapsibleSection(str("renderer.section.displayEffects")) {
            SegmentedRow(
                label = str("renderer.displayFilter.label"),
                options = listOf(str("common.off"), "Smooth"),
                selectedIndex = s.graphics.displayBilinear.coerceIn(0, 1),
                onChange = { apply(s.copy(graphics = s.graphics.copy(displayBilinear = it))) },
                field = "displayBilinear",
            )
            ToggleRow(
                str("renderer.fxaa.label"),
                s.graphics.fxaa,
                description = str("renderer.fxaa.description"),
                field = "fxaa",
            ) {
                apply(s.copy(graphics = s.graphics.copy(fxaa = it)))
            }
            com.armsx2.ui.common.ShaderChainSection(
                enabled = s.graphics.shaderChainEnabled,
                onEnabledChange = { apply(s.copy(graphics = s.graphics.copy(shaderChainEnabled = it))) },
            )
        }
        CollapsibleSection(str("renderer.section.overlayArt")) {
            OverlayArtSection(s) { apply(it) }
        }
    }
}

@Composable
private fun OverlayArtSection(s: Settings, apply: (Settings) -> Unit) {
    IntSliderRow(
        label = str("renderer.overlayArt.opacity"),
        value = s.graphics.overlayOpacity.coerceIn(5, 100),
        field = "overlayOpacity",
        onChange = { apply(s.copy(graphics = s.graphics.copy(overlayOpacity = it))) },
    )
}
"""
BACKEND_KT = """package com.armsx2.ui.settings

@Composable
fun RendererBackendSection(state: MutableState<Settings>) {
    val settings = state.value
    val rendererIds = listOf("auto", "opengl", "vulkan")
    SegmentedRow(
        label = str("backend.graphicsApi.label"),
        options = listOf(str("backend.renderer.auto"), "OpenGL", "Vulkan"),
        selectedIndex = rendererIds.indexOf(settings.output.renderer).coerceAtLeast(0),
        onChange = { index ->
            val renderer = rendererIds[index]
            InGameOverlay.saveSettings(settings.copy(output = settings.output.copy(renderer = renderer)))
        },
        field = "renderer",
    )
    if (settings.output.renderer == "vulkan") {
        com.armsx2.ui.common.DriverManagerSection()
    }
}
"""
HUB_KT = """package com.armsx2.ui.settingshub

@Composable
fun SettingsScreen(viewModel: SettingsViewModel) {
    ArmsTopBar(
        title = scopeGame?.title ?: str("action.settings"),
    )
}

private fun settingsSections() = listOf(
    SettingsSection(SettingsCategory.General, "tab.app", "a"),
    SettingsSection(SettingsCategory.Graphics, "tab.renderer", "b"),
)

@Composable
private fun CategoryContent(category: SettingsCategory, viewModel: SettingsViewModel) {
    when (category) {
        SettingsCategory.General -> AppTab()
        SettingsCategory.Graphics -> RendererTab(viewModel.settings)
    }
}
"""
ENGLISH_KT = """package com.armsx2.i18n

private val BASE_EN: Map<String, String> = mapOf(
    "action.settings" to "Settings",
    "tab.app" to "App",
    "tab.renderer" to "Renderer",
    "common.off" to "Off",
    "backend.graphicsApi.label" to "Graphics API",
    "backend.renderer.auto" to "Auto",
    "renderer.section.displayResolution" to "Display & Resolution",
    "renderer.section.displayEffects" to "Display Effects",
    "renderer.section.overlayArt" to "Overlay Artwork",
    "renderer.gsBackThread.label" to "GS Multi-threading",
    "renderer.upscale.label" to "Upscale",
    "renderer.upscale.custom" to "Custom",
    "renderer.upscale.customScale" to "Custom resolution scale",
    "renderer.displayMode.label" to "Display Mode",
    "renderer.displayFilter.label" to "Display Filter",
    "renderer.fxaa.label" to "FXAA",
    "renderer.fxaa.description" to
        "Smooths jagged edges.",
    "renderer.overlayArt.opacity" to "Overlay opacity",
)

val EN: Map<String, String> = BASE_EN + LSFG_EN
"""
SCRUBBER_KT = """package com.armsx2.bugreport

class Scrubber {
    companion object {
        /** Settings that are removed outright. */
        val DROPPED_SETTINGS = setOf("localLinkRoomCode", "micDevice1", "micDevice2")
    }
}
"""
SETTINGS_FILES = {
    armsx2settings.SETTINGS: SETTINGS_KT,
    armsx2settings.STORE: STORE_KT,
    armsx2settings.TAB: TAB_KT,
    armsx2settings.BACKEND: BACKEND_KT,
    armsx2settings.HUB: HUB_KT,
    armsx2settings.ENGLISH: ENGLISH_KT,
    armsx2settings.SCRUBBER: SCRUBBER_KT,
}
```

Create `tests/test_scan_armsx2settings.py`:

```python
"""ARMSX2's settings and what its Renderer tab shows of them (reap.scan.apps.armsx2settings), on made-up files."""

import re

import pytest

from reap.appdata import Key
from reap.errors import ScanError
from reap.scan.apps import armsx2settings
from reap.scan.apps.armsx2settings import BACKEND, ENGLISH, HUB, SCRUBBER, SETTINGS, STORE, TAB
from reap.scan.tree import DictTree
from tests.armsx2_tree import SETTINGS_FILES

FILE = "ARMSX2.xml"
SCREEN = ("Settings", "Renderer", "Display & Resolution")
EFFECTS = ("Settings", "Renderer", "Display Effects")


def scanned(path=None, old="", new="", where=None):
    files = dict(SETTINGS_FILES)
    if path:
        assert files[path].count(old) == 1, old
        files[path] = files[path].replace(old, new)
    return armsx2settings.keys(DictTree(files).read, FILE, {} if where is None else where)


def key(name, kind, default, **shown):
    return Key(FILE, ("config.global", name), kind, default, **shown)


def test_every_setting_config_global_holds_with_what_the_renderer_tab_shows_of_it():
    assert scanned() == [
        key("achievementsEnabled", "bool", "true"),
        key("gsSplitChoice", "int", "0", label="GS Multi-threading", menu_path=SCREEN),  # its choices aren't read
        key("showOverscan", "bool", "false"),  # on no row of the tab
        key("aspectRatio", "enum", "1", values=(("0", "Stretch"), ("1", "Auto"), ("2", "4:3")), label="Display Mode", menu_path=SCREEN),
        key("customAspectRatio", "float", None),  # a default worked out in the source
        key("deinterlaceMode", "int", "7"),
        key("framerateNtsc", "float", "59.939998626708984"),
        key("renderer", "enum", "vulkan", values=(("auto", "Auto"), ("opengl", "OpenGL"), ("vulkan", "Vulkan")), label="Graphics API", menu_path=SCREEN),
        key("upscaleFloat", "enum", "1", values=(("0.5", "0.5x"), ("1", "Native"), ("2", "2x")), label="Upscale", menu_path=SCREEN),
        key("localLinkRoomCode", "string", "", secret=True),
        key("displayBilinear", "enum", "1", values=(("0", "Off"), ("1", "Smooth")), label="Display Filter", menu_path=EFFECTS),
        key("fxaa", "bool", "false", label="FXAA", menu_path=EFFECTS),
        key("overlayOpacity", "int", "100", label="Overlay opacity", menu_path=("Settings", "Renderer", "Overlay Artwork")),
        key("shaderChainEnabled", "bool", "false"),
    ]


def test_a_key_is_where_it_is_saved_and_where_it_is_shown():
    where = {}
    scanned(where=where)
    assert where[f"key {FILE} config.global/fxaa"] == f"{SETTINGS}:81, {TAB}:65"
    assert where[f"key {FILE} config.global/renderer"] == f"{SETTINGS}:71, {BACKEND}:7"
    assert where[f"key {FILE} config.global/shaderChainEnabled"] == f"{SETTINGS}:83" and len(where) == 14


FXAA = "s.graphics.copy(fxaa = it)"
PART = "            OverlayArtSection(s) { apply(it) }\n"


@pytest.mark.parametrize("path, old, new, problem", [
    # how the settings are saved
    (STORE, "s.toGlobalJson().toString()", "s.toSparseJson().toString()", "the settings aren't saved as toGlobalJson gives them, under config.global"),
    (STORE, "MainActivityRuntime.prefs.edit", "gamePrefs.edit", "the settings aren't saved as toGlobalJson gives them, under config.global"),
    (STORE, '"config.global"', '"config.v2"', "the settings aren't saved as toGlobalJson gives them, under config.global"),
    (SETTINGS, '{ remove("dynamicPacing") }', "{ GAME_ONLY.forEach(::remove) }", "toGlobalJson isn't toJson with names taken out"),
    (SETTINGS, "fun toJson(): JSONObject = JSONObject().apply {", "fun toJson(): JSONObject = toJson(false).apply {", "no fun toJson(): JSONObject = JSONObject().apply {"),
    (SETTINGS, '        put("fxaa", graphics.fxaa)\n', '        if (graphics.fxaa) put("fxaa", true)\n', "toJson saves something this scanner doesn't read"),
    (SETTINGS, '        put("fxaa", graphics.fxaa)\n', '        put(FXAA, graphics.fxaa)\n', "toJson saves something this scanner doesn't read"),
    (SETTINGS, '        put("fxaa", graphics.fxaa)\n', '        put("renderer", graphics.fxaa)\n', "renderer is saved twice"),
    (SETTINGS, "graphics.fxaa)", "graphics.fxaa.not())", "fxaa is saved from graphics.fxaa.not(), which this scanner doesn't read"),
    (SETTINGS, "graphics.fxaa)", "graphics.fxaa.not().toDouble())", "fxaa is saved from graphics.fxaa.not().toDouble(), which this scanner doesn't read"),
    (SETTINGS, "output.framerateNtsc.toDouble())", "output.framerateNtsc)", "framerateNtsc is saved from output.framerateNtsc, which this scanner doesn't read"),
    (SETTINGS, "deinterlaceMode: Int = 7", "deinterlaceMode: Int = 1 shl 3", "deinterlaceMode's default is given in a way this scanner doesn't read: 1 shl 3"),
    (SETTINGS, "= DisplaySettings()", "= DisplaySettings(showOverscan = true)", "gsSplitChoice is saved from display.gsSplitChoice, which this scanner doesn't read"),
    (SETTINGS, "val fxaa: Boolean = false", "val fxaa: Level = Level.Off", "fxaa is saved from graphics.fxaa, which this scanner doesn't read"),
    (SETTINGS, 'put("localLinkRoomCode", ', 'put("localLinkCode", ', "no longer saves localLinkRoomCode, which the scanner keeps secret"),
    (SETTINGS, "        // The picture's own.\n", '        put("shareToken", output.deinterlaceMode)\n', "shareToken is named like a secret, and the scanner doesn't say whether it is one"),
    (SCRUBBER, '"micDevice1"', '"netplayRoom", "micDevice1"', "the bug reports leave out \"netplayRoom\", and the scanner doesn't say whether it is a secret"),
    (SCRUBBER, "= setOf(", "= PRIVATE + setOf(", "what the bug reports leave out isn't a list this scanner reads"),
    # the tab, its sections and its parts
    (HUB, "RendererTab(viewModel.settings)", "GraphicsTab(viewModel.settings)", "the Renderer tab is there 0 times, not once"),
    (HUB, "SettingsSection(SettingsCategory.Graphics, ", "SettingsSection(SettingsCategory.Video, ", "the Renderer tab's title, in one list of tabs, is there 0 times, not once"),
    (HUB, '    SettingsSection(SettingsCategory.Graphics, "tab.renderer", "b"),\n', '    SettingsGroup("tab.video", SettingsSection(SettingsCategory.Graphics, "tab.renderer", "b")),\n', "the Renderer tab's title, in one list of tabs, is there 0 times, not once"),
    (ENGLISH, "BASE_EN + LSFG_EN", "BASE_EN + LSFG_EN + SHORT_EN", "the English texts aren't the map BASE_EN and LSFG_EN, so a label may be another"),
    (ENGLISH, '"Overlay opacity",\n)', '"Overlay opacity",\n) + GRAPHICS_EN', "the English texts aren't the map BASE_EN and LSFG_EN, so a label may be another"),
    (HUB, 'str("action.settings")', "settingsTitle()", "the settings' title is there 0 times, not once"),
    (TAB, "fun RendererTab(", "fun RenderTab(", "no RendererTab"),
    (TAB, 'CollapsibleSection(str("renderer.section.displayEffects"))', 'CollapsibleSection("displayEffects")', 'a label this scanner doesn\'t read: "displayEffects"'),
    (TAB, "            ToggleRow(\n", "            PostProcessRows(s)\n            ToggleRow(\n", "the Renderer tab shows PostProcessRows, which this scanner doesn't read"),
    (TAB, "            ToggleRow(\n", "            HdrCard(state)\n            ToggleRow(\n", "the Renderer tab shows HdrCard, which this scanner doesn't read"),
    (TAB, "            ToggleRow(\n", "            hdrRows(s)\n            ToggleRow(\n", "the Renderer tab shows hdrRows, which this scanner doesn't read"),
    (TAB, "            SettingsDivider()\n", '            GroupTitle(str("renderer.section.overlayArt"))\n', "the Renderer tab shows GroupTitle, which this scanner doesn't read"),
    (TAB, "            ToggleRow(\n", "            Box(Modifier.toggleable(s.display.showOverscan) { save(s.withOverscan(it)) })\n            ToggleRow(\n", "the tab mentions showOverscan, and this scanner finds no row for showOverscan"),
    (BACKEND, "    if (settings", "    Box(Modifier.clickable { save(d.copy(\n        showOverscan = true,\n    )) })\n    if (settings", "the tab mentions showOverscan, and this scanner finds no row for showOverscan"),
    # a row
    (TAB, PART, f"            if (s.graphics.fxaa && scope == SettingsScope.Game) {{\n{PART}            }}\n", "OverlayArtSection may not be there: it rests on s.graphics.fxaa && scope == SettingsScope.Game"),
    (TAB, PART, f"            if (tv) {{\n                Spacer()\n            }} else {{\n{PART}            }}\n", "OverlayArtSection may not be there: it rests on tv"),
    (TAB, PART, f"            if (tv) {{\n                Spacer()\n            }} else if (s.graphics.fxaa) {{\n{PART}            }}\n", "OverlayArtSection may not be there: it rests on tv && s.graphics.fxaa"),
    (TAB, PART, f"            if (tv)\n                Spacer()\n            else\n{PART}", "OverlayArtSection may not be there: it rests on an else"),
    (TAB, PART, f"            LocalGame.current?.let {{ game ->\n{PART}            }}\n", "OverlayArtSection may not be there: it is in the { of line "),
    (TAB, PART, f"            if (tv) return@CollapsibleSection\n{PART}", "OverlayArtSection may not be there: a return comes before it"),
    (TAB, "        CollapsibleSection(str(\"renderer.section.displayEffects", "        if (tv) CollapsibleSection(str(\"renderer.section.displayEffects", "SegmentedRow may not be there: it rests on tv"),
    (TAB, "apply: (Settings) -> Unit) {\n", "apply: (Settings) -> Unit) {\n    val game = LocalGame.current ?: return\n", "IntSliderRow may not be there: a return comes before it"),
    (TAB, 'field = "displayBilinear",\n', 'field = "displayBilinear",\n                hidden = setOf(1),\n', "displayBilinear's row is given hidden, which this scanner doesn't read"),
    (TAB, "                s.graphics.fxaa,\n", "                s.graphics.fxaa,\n                isAdreno,\n", "fxaa's row is given isAdreno, which this scanner doesn't read"),
    (TAB, 'field = "fxaa"', 'field = "smaa"', "a row whose setting isn't the one it names, smaa"),
    (TAB, '                field = "fxaa",\n', "", "a row whose setting isn't the one it names, none"),
    (TAB, FXAA, "s.graphics.copy(shaderChainEnabled = it)", "a row whose setting isn't the one it names, fxaa"),
    (TAB, FXAA, "s.graphics.copy(fxaa = !it)", "a switch that shows or saves something other than fxaa itself"),
    (TAB, "                s.graphics.fxaa,\n", "                s.graphics.fxaa && s.output.hdr,\n", "a switch that shows or saves something other than fxaa itself"),
    (TAB, 'field = "overlayOpacity",\n        onChange = { apply(s.copy(graphics = s.graphics.copy(overlayOpacity = it))) }', f'field = "fxaa",\n        onChange = {{ apply(s.copy(graphics = {FXAA})) }}', "a second row for fxaa, after "),
    (ENGLISH, '"renderer.fxaa.label" to "FXAA"', '"renderer.fxaa.label" to "FXAA \\u2122"', 'a label this scanner doesn\'t read: str("renderer.fxaa.label")'),
    (ENGLISH, '    "tab.app" to "App",\n', '    "tab.app" to "App",\n    "renderer.fxaa.label" to\n        "Fast AA",\n', "renderer.fxaa.label has more than one text"),
    (TAB, 'str("renderer.fxaa.label")', 'str("renderer.fxaa.label") + suffix', 'a label this scanner doesn\'t read: str("renderer.fxaa.label") + suffix'),
    # its values
    (TAB, 'listOf(str("common.off"), "Smooth")', 'listOf("common.off", "Smooth")', 'a label this scanner doesn\'t read: "common.off"'),
    (TAB, "copy(displayBilinear = it))) }", "copy(displayBilinear = it))); if (it == 1) apply(s.copy(graphics = s.graphics.copy(fxaa = true, displayBilinear = 2))) }", "the values of displayBilinear are given in a way this scanner doesn't read"),
    (TAB, "s.output.aspectRatio.coerceIn(0, 2)", "s.output.aspectRatio.coerceIn(0, 1)", "the values of aspectRatio are given in a way this scanner doesn't read"),
    (TAB, "copy(aspectRatio = it)", "copy(aspectRatio = it + 1)", "the values of aspectRatio are given in a way this scanner doesn't read"),
    (TAB, 'listOf("Stretch", "Auto", "4:3")', "SHAPES.map { str(it) }", "the values of aspectRatio are given in a way this scanner doesn't read"),
    (TAB, "s.output.aspectRatio.coerceIn(0, 2)", "s.output.aspectRatio.coerceIn(0, 2) - 1", "the values of aspectRatio are given in a way this scanner doesn't read"),
    (TAB, '+ str("renderer.upscale.custom")', '+ str("renderer.upscale.custom") + more', "the values of upscaleFloat are given in a way this scanner doesn't read"),
    (TAB, 'UpscaleOption(2.0f, "2x")', 'UpscaleOption(DOUBLE, "2x")', "the values of upscaleFloat are given in a way this scanner doesn't read"),
    (TAB, 'UpscaleOption(2.0f, "2x")', 'UpscaleOption(2.0f, "2x").hidden()', "the values of upscaleFloat are given in a way this scanner doesn't read"),
    (BACKEND, ".coerceAtLeast(0)", ".coerceAtLeast(0) + 1", "the values of renderer are given in a way this scanner doesn't read"),
    (TAB, "UPSCALE_OPTIONS[index].value", "UPSCALE_OPTIONS[index].value / 2", "the values of upscaleFloat are given in a way this scanner doesn't read"),
    (BACKEND, 'listOf("auto", "opengl", "vulkan")', 'listOf("auto", "vulkan")', "the values of renderer are given in a way this scanner doesn't read"),
    (BACKEND, "val renderer = rendererIds[index]", "val renderer = rendererIds[index].uppercase()", "the values of renderer are given in a way this scanner doesn't read"),
    (SETTINGS, 'val renderer: String = "vulkan"', 'val renderer: String = "metal"', "config.global/renderer's default 'metal' isn't one of the values its row offers"),
])
def test_settings_or_a_tab_that_changed_shape_are_a_scanner_problem(path, old, new, problem):
    with pytest.raises(ScanError, match=rf"^{re.escape(armsx2settings.PKG)}[\w/]+\.kt(:\d+)?: {re.escape(problem)}"):
        scanned(path, old, new)


@pytest.mark.parametrize("path, old, new", [
    (SETTINGS, "    val fxaa: Boolean = false,\n", "    /** A cheap pass (off by default). */\n    val fxaa: Boolean =\n        false,  // was on\n"),
    (TAB, "                label = str(\"renderer.displayMode.label\"),\n                // A new shape goes last.\n", "                // A new shape goes last, here and in the menu's copy.\n                label = str(\"renderer.displayMode.label\"),\n"),
    (SETTINGS, 'renderer: String = "vulkan"', "renderer: String = Settings.RENDERER_VULKAN"),
    (TAB, PART, f"            val smooth = s.graphics.displayBilinear != 0\n            if (smooth || s.graphics.fxaa) {{\n{PART}            }}\n"),  # while another setting is on
    (TAB, "            SettingsDivider()\n", "            /* SegmentedRow(label = old) */\n            SettingsDivider()\n"),
    (HUB, 'SettingsSection(SettingsCategory.General, "tab.app", "a"),\n', ""),
    (BACKEND, "@Composable\nfun RendererBackendSection(", "private fun OverlayArtSection() {\n}\n\n@Composable\nfun RendererBackendSection("),  # the tab has its own
    (ENGLISH, '    "renderer.overlayArt.opacity" to "Overlay opacity",\n)\n', '    "renderer.overlayArt.opacity" to "Overlay opacity",\n)\n\nprivate val BASE_DE: Map<String, String> = mapOf(\n    "renderer.fxaa.label" to "Kantengl\u00e4ttung",\n)\n'),
])
def test_a_release_that_only_tidies_its_code_still_scans(path, old, new):
    assert scanned(path, old, new) == scanned()
```

`tests/test_scan_armsx2.py`:

```diff
diff --git a/tests/test_scan_armsx2.py b/tests/test_scan_armsx2.py
index 3950107..83e75a3 100644
--- a/tests/test_scan_armsx2.py
+++ b/tests/test_scan_armsx2.py
@@ -11,6 +11,7 @@ from reap.pack.fetch import PACK_API
 from reap.scan.apps import armsx2
 from reap.scan.apps.armsx2 import CARDS, CONFIG, CORE, GRADLE, LAYOUT, MAPPINGS, NATIVE, NATIVE_APP, PKG, PREFS, RELEASE_APK, RUNTIME, SETUP, SETUP_MODEL, STATES
 from reap.scan.tree import DictTree
+from tests.armsx2_tree import SETTINGS_FILES
 from tests.fakenet import FakeWeb
 
 MAPPINGS_KT = '''package com.armsx2.input
@@ -98,13 +99,7 @@ FILES = {
     LAYOUT.settings: 'rootProject.name = "ARMSX2"\ninclude(":app")\n',
     MAPPINGS: MAPPINGS_KT,
     RUNTIME: RUNTIME_KT,
-    CONFIG: '''    fun applyTo() {
-        put("EmuCore/Speedhacks", "EECycleRate", "int", cpu.eeCycleRate.toString())
-    }
-    private fun put(section: String, key: String, type: String, value: String) {
-        else NativeApp.setSetting(section, key, type, value)
-    }
-''',
+    **SETTINGS_FILES,
     SETUP: SETUP_KT,
     SETUP_MODEL: MODEL_KT,
     CARDS: '    private fun cardDirectory(): File = File(MainActivityRuntime.assetCopyRoot(getApplication()), "memcards")\n',
@@ -144,7 +139,8 @@ def edited(path, old, new):
 
 def test_the_hotkeys_and_binds_are_keys_of_the_private_file():
     scan = scanned()
-    keys = {key.key[0]: key for key in scan.facts.keys}
+    assert {key.key for key in scan.facts.keys if key.key[0] == "config.global"} >= {("config.global", "renderer"), ("config.global", "fxaa")}  # test_scan_armsx2settings.py has them all
+    keys = {key.key[0]: key for key in scan.facts.keys if len(key.key) == 1}
     assert set(keys) == {
         "pad.menu.keycode", "pad.menu.keycode.mod", "pad.fastforwardtoggle.keycode", "pad.fastforwardtoggle.keycode.mod",
         "pad.saveslot0.keycode", "pad.saveslot0.keycode.mod", "pad.map.dpad_up", "pad.map.cross", "pad.map.analog", "systemDir", "bios", "romsDirs",
@@ -364,7 +360,7 @@ def test_a_new_file_that_uses_the_apps_accessor_is_a_scanner_problem():
 
 def test_the_stored_scan_holds_what_the_mapping_names():
     stored, mapping = load_stored(data_dir() / "apps", "armsx2"), load_mapping(data_dir() / "apps", "armsx2")
-    names = [key.key[0] for key in stored.facts.keys]
+    names = [key.key[0] for key in stored.facts.keys if len(key.key) == 1]  # the rest are config.global's
     hotkeys = [name for name in names if name.endswith(".keycode")]
     assert hotkeys and {f"{name}.mod" for name in hotkeys} == {name for name in names if name.endswith(".mod")}
     assert {name for name in names if not name.startswith("pad.")} == {"systemDir", "bios", "romsDirs"}
```

`tests/test_scan_kotlin.py`:

```diff
diff --git a/tests/test_scan_kotlin.py b/tests/test_scan_kotlin.py
index 2a81248..7bed2e7 100644
--- a/tests/test_scan_kotlin.py
+++ b/tests/test_scan_kotlin.py
@@ -18,6 +18,7 @@ def test_comments_are_blanked_and_everything_else_stays_where_it_was():
 def test_a_bracket_or_a_comma_inside_a_text_never_counts():
     text = 'f("a)", \')\', "${g(")", 1)}, b", h { it[0], 1 }, """raw " ) """) + 1'
     assert text[kotlin.close(text, 1, FILE) :] == " + 1"
+    assert kotlin.around(text, text.index("it["), FILE, 0) == [1, text.index("{ it")]
     assert kotlin.split(text[2:-5], FILE) == ['"a)"', "')'", '"${g(")", 1)}, b"', "h { it[0], 1 }", '"""raw " ) """']
 
 
```

- [x] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/test_scan_armsx2settings.py tests/test_scan_armsx2.py`
Expected: `ImportError: cannot import name 'armsx2settings' from 'reap.scan.apps'`, for both. The new line in
`tests/test_scan_kotlin.py` fails too: `kotlin` has no `around` yet.

- [x] **Step 3: Create `src/reap/scan/apps/armsx2settings.py`,** with what it needs of `kotlin`: `around`, and `items` for a
  `mapOf` and a `setOf`

```python
"""ARMSX2's own settings, for its scanner (reap.scan.apps.armsx2): the ones it keeps as one JSON text in its private
preferences, under `config.global`, and what its Renderer tab shows of them.

- config/Settings.kt: the settings classes, each property with its type and default, and `toJson`, which names each
  property as it is saved. `toGlobalJson` leaves out the names only a game has, and config/ConfigStore.kt saves its text;
- ui/settings/RendererTab.kt and RendererBackendSection.kt: the tab's rows. A row names its setting (`field = "fxaa"`)
  and changes it. The rest is what the app shows: the label, the values, and the sections it is in;
- ui/settingshub/SettingsScreen.kt: the settings' title and the tab's; i18n/I18n.kt: every label in English;
- bugreport/Scrubber.kt: the settings the app leaves out of its bug reports, where a new secret would be.

A setting on another tab has its type and default and nothing more, since only this tab is read. A property saved or a row
shown in a way these can't follow is a ScanError naming the file and the line. So is a setting the tab so much as mentions
with no row for it, and a row that may not be there, but for other settings. LEFT names what is passed over, with the
reason."""

from __future__ import annotations

import re
import struct
from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass

from reap.appdata import Key, key_item
from reap.errors import ScanError
from reap.scan.apps import android, kotlin
from reap.scan.apps.kotlin import Row

PKG = "platforms/android/app/src/main/java/com/armsx2/"
SETTINGS = PKG + "config/Settings.kt"
STORE = PKG + "config/ConfigStore.kt"
TAB = PKG + "ui/settings/RendererTab.kt"
BACKEND = PKG + "ui/settings/RendererBackendSection.kt"
HUB = PKG + "ui/settingshub/SettingsScreen.kt"
ENGLISH = PKG + "i18n/I18n.kt"
SCRUBBER = PKG + "bugreport/Scrubber.kt"
FILES = (SETTINGS, STORE, TAB, BACKEND, HUB, ENGLISH, SCRUBBER)
SAVED_AS = "config.global"  # the preferences key

# What this doesn't read, each with why: a setting of more than one value, by the name it is saved under; a row of the
# tab, by the name of its label, which still gives its setting the label; a part of the tab kept in another file, by its
# function.
LEFT = {
    "dev9EthHosts": "a list of network hosts",
    "shaderChainParams": "each shader preset's parameters",
    "renderer.upscale.customScale": "the slider of the choice Custom, for the setting of the row above it",
    "renderer.gsBackThread.label": "its choices come from a function of another tab",
    "renderer.portraitPosition.label": "a switch, shown as two choices",
    "renderer.landscapePosition.label": "a switch, shown as two choices",
    "renderer.upscaler.label": "its values are constants, in an order of their own",
    "renderer.trilinear.label": "its values start at -1",
    "renderer.anisotropic.label": "its values are numbers, in a list beside the labels",
    "renderer.overlayArt.label": "its choices are the overlays you have",
    "DriverManagerSection": "the Vulkan driver: those installed, and getting or removing one",
    "AngleDriverSection": "the OpenGL driver, the device's own or ANGLE",
    "ShaderChainSection": "the shader chain: its switch, preset, parameters and scale",
    "ShaderManagerSection": "getting shader packs, which sets nothing",
}
ROWS = frozenset({"ToggleRow", "IntSliderRow", "SegmentedRow", "SegmentedGridRow"})  # the app's widgets for a setting
# What the tab gives them by name. Another might hide a value, or the row.
ARGUMENTS = frozenset({
    "columns", "description", "field", "label", "max", "min", "onChange", "onReset", "options", "selectedIndex", "value",
    "valueFormatter",
})
# What else the tab calls by a name with a capital, or gives its settings to: what it draws with, classes, and two helpers.
# None shows a setting. A name that isn't here stops the scan, since what it draws might, or might be a title for the rows
# after it.
PLAIN = frozenset({
    "Action", "Box", "Column", "ControllerAutoScroll", "File", "OpenDocument", "OpenDocumentTree", "OutlinedButton",
    "Ps2Collected", "Ps2OverlayGetItems", "RoundedCornerShape", "Row", "SettingsDivider", "Spacer", "Text",
    "importTexturePack", "importTexturePackZip",
})
GIVEN = {"s", "state", "settings"}  # what the tab's functions call the settings
KINDS = {"Boolean": "bool", "Int": "int", "Float": "float", "String": "string"}
NO_DEFAULT = frozenset({"customAspectRatio"})  # its default is a sum the source works out, 16f / 9f, so the scan has none
SECRETS = frozenset({"localLinkRoomCode"})  # the code devices share to play together
NOT_SECRET = frozenset({"micDevice1", "micDevice2"})  # a microphone's name, which the bug reports leave out too
_SECRET_LIKE = re.compile(r"(?i:token|pass|secret|login|auth|credential|cookie|api_?key|stream_?key)|[Uu]ser")

_SAVED = re.compile(r"\bMainActivityRuntime\.prefs\.edit \{ putString\(KEY_GLOBAL, \w+\.toGlobalJson\(\)\.toString\(\)\) \}")
_CLASS = re.compile(r"^data class (\w+)\(", re.MULTILINE)
_PROPERTY = re.compile(r"val (\w+): (.+?)\s*=\s*(.+)", re.DOTALL)
_ENGLISH = re.compile(r"^val EN: Map<String, String> = BASE_EN \+ LSFG_EN$", re.MULTILINE)  # the second is frame generation's
_TABS = r"(?:\s*SettingsSection\([^()]*\),?)*"  # one flat list of tabs: a group in it would be a title above them
_TO_JSON = "fun toJson(): JSONObject = JSONObject().apply {"
_LESS = re.compile(r'\bfun toGlobalJson\(\): JSONObject = toJson\(\)\.apply \{ ((?:remove\("\w+"\)(?:; )?)+) \}')
_HELD = re.compile(r"(\w+(?:\.\w+)+)(?:\.toDouble\(\))?")
_ENTRY = re.compile(r'"([\w.]+)" to\s+(.+)', re.DOTALL)
_NAMED = re.compile(r'str\("([\w.]+)"\)')
_PRESETS = re.compile(r'(\w+)\.map \{ it\.label \}(?: \+ str\("[\w.]+"\))?')  # and a choice with no value of its own
_PRESET = re.compile(r'\w+\((-?\d+(?:\.\d+)?f), ("[^"]*")\)')
_IF = re.compile(r"\bif \(")
_ELSE = re.compile(r"\s*\belse\s+")
_SPACE = re.compile(r"\s*")
_RETURN = re.compile(r"\breturn\b(?:@(\w+))?")  # and what it leaves, where that isn't the function


@dataclass(frozen=True)
class Setting:
    """A setting as it is saved: its type and default, the property that holds it with the object that holds that
    (`graphics`, `fxaa`), and where it is saved."""

    type: str
    default: str | None
    holder: str
    name: str
    at: str


def keys(read: Callable[[str], str], file: str, where: dict[str, str]) -> list[Key]:
    """The keys of `config.global` in the preferences file `file`, those the Renderer tab shows with their labels, their
    values and where in the app they are."""
    texts = {path: kotlin.code(read(path), path) for path in FILES}
    if f'const val KEY_GLOBAL = "{SAVED_AS}"' not in texts[STORE] or not _SAVED.search(texts[STORE]):
        raise ScanError(f"{STORE}: the settings aren't saved as toGlobalJson gives them, under {SAVED_AS}")
    settings = _settings(texts[SETTINGS])
    if missing := SECRETS - set(settings):
        raise ScanError(f"{SETTINGS}: no longer saves {', '.join(sorted(missing))}, which the scanner keeps secret")
    withheld = kotlin.items(kotlin.declared(texts[SCRUBBER], "DROPPED_SETTINGS", SCRUBBER), SCRUBBER, "setOf")
    if withheld is None:
        raise ScanError(f"{SCRUBBER}: what the bug reports leave out isn't a list this scanner reads")
    if unknown := {*withheld} - {f'"{name}"' for name in SECRETS | NOT_SECRET}:
        raise ScanError(f"{SCRUBBER}: the bug reports leave out {', '.join(sorted(unknown))}, and the scanner doesn't say whether it is a secret")
    rows = _Tab(texts, settings).rows()
    found = []
    for name, setting in settings.items():
        if setting.type != "bool" and name not in SECRETS and _SECRET_LIKE.search(name):
            raise ScanError(f"{setting.at}: {name} is named like a secret, and the scanner doesn't say whether it is one")
        key, row = Key(file, (SAVED_AS, name), setting.type, setting.default, secret=name in SECRETS), rows.get(name)
        where[key_item(file, key.key)] = f"{setting.at}, {row.at}" if row else setting.at
        found.append(row.describe(key) if row else key)
    return found


# --- the settings ---------------------------------------------------------------------------------------


def _settings(text: str) -> dict[str, Setting]:
    """Each setting `config.global` holds, by the name it is saved under."""
    classes = {}
    for match in _CLASS.finditer(text):
        properties = (_PROPERTY.fullmatch(part) for part in kotlin.split(text[match.end() : kotlin.close(text, match.end() - 1, SETTINGS) - 1], SETTINGS))
        classes[match[1]] = {found[1]: (found[2], found[3]) for found in properties if found}
    constants = android.constant_values(text)
    less = _LESS.search(text)
    if less is None:
        raise ScanError(f"{SETTINGS}: toGlobalJson isn't toJson with names taken out")
    left = {*re.findall(r'"(\w+)"', less[1]), *LEFT}
    settings: dict[str, Setting] = {}
    for name, value, at in _saved(text):
        if name in settings:
            raise ScanError(f"{at}: {name} is saved twice")
        if name in left:
            continue
        held = _HELD.fullmatch(value)
        kind, default = "Settings", "Settings()"
        steps = held[1].split(".") if held else [""]
        for step in steps:  # a group given a value of its own wouldn't have its class's defaults
            kind, default = classes.get(kind, {}).get(step, ("", "")) if default == f"{kind}()" else ("", "")
        if kind not in KINDS or (kind == "Float") != value.endswith(".toDouble()"):  # what _default says of a Float needs it
            raise ScanError(f"{at}: {name} is saved from {value}, which this scanner doesn't read")
        given = _default(kind, default, constants)
        if given is None and name not in NO_DEFAULT:
            raise ScanError(f"{at}: {name}'s default is given in a way this scanner doesn't read: {default}")
        settings[name] = Setting(KINDS[kind], given, steps[-2], steps[-1], at)
    return settings


def _saved(text: str) -> Iterator[tuple[str, str, str]]:
    """Each name `toJson` saves, with what it saves there and where. It does nothing else, so a statement that isn't a
    `put` of a name is a scanner problem."""
    start = text.find(_TO_JSON)
    if start < 0:
        raise ScanError(f"{SETTINGS}: no {_TO_JSON}")
    at = start + len(_TO_JSON)
    end = kotlin.close(text, at - 1, SETTINGS) - 1
    while at < end:
        if text[at].isspace():
            at += 1
            continue
        where = f"{SETTINGS}:{kotlin.line(text, at)}"
        puts = kotlin.calls(text, "put", SETTINGS, at, at + len("put("))
        name = kotlin.string(puts[0].argument("name", 0)) if puts else None
        if name is None:
            raise ScanError(f"{where}: toJson saves something this scanner doesn't read")
        yield name, puts[0].argument("value", 1), where
        at = puts[0].end


def _default(kind: str, given: str, constants: dict[str, str]) -> str | None:
    """A property's default as the JSON would hold it, or None where the source works it out. JSON holds a Float as the
    double it widens to, and a whole one without a point: 59.94f as 59.939998626708984, and 1.0f as 1."""
    constant = constants.get(given.removeprefix("Settings.")) if given.startswith("Settings.") else None
    if kind == "String":
        return kotlin.string(given) if constant is None else constant  # which has no quotes around it
    given = constant or given
    if kind != "Float":
        return given if re.fullmatch(r"true|false" if kind == "Boolean" else r"-?\d+", given) else None
    if not re.fullmatch(r"-?\d+(?:\.\d+)?f", given):
        return None
    number = struct.unpack("<f", struct.pack("<f", float(given[:-1])))[0]
    return str(int(number)) if number.is_integer() else repr(number)


# --- the Renderer tab -----------------------------------------------------------------------------------


class _Tab:
    """The Renderer tab, for what it shows of each setting. It is walked from `RendererTab` through each function of its two
    files it calls, so a row in one of them is under the titles its function is called under."""

    def __init__(self, texts: dict[str, str], settings: dict[str, Setting]) -> None:
        self.texts = texts
        self.settings, self.held = settings, {f"{setting.holder}.{setting.name}" for setting in settings.values()}
        entries = [_ENTRY.fullmatch(entry) for entry in kotlin.items(kotlin.declared(texts[ENGLISH], "BASE_EN", ENGLISH), ENGLISH, "mapOf") or [""]]
        if None in entries or not _ENGLISH.search(texts[ENGLISH]):
            raise ScanError(f"{ENGLISH}: the English texts aren't the map BASE_EN and LSFG_EN, so a label may be another")
        self.english, self.given = {entry[1]: kotlin.string(entry[2]) for entry in entries}, Counter(entry[1] for entry in entries)
        self.functions = {path: kotlin.functions(texts[path], path) for path in (TAB, BACKEND)}
        self.found: dict[str, Row] = {}
        self.left: list[tuple[str, int, int]] = []  # the parts left with a reason

    def rows(self) -> dict[str, Row]:
        """The row of each setting the tab shows, by the name the setting is saved under."""
        tab = self._one(r"\bSettingsCategory\.(\w+) -> RendererTab\(", "the Renderer tab")
        title = self._one(r'\btitle = scopeGame\?\.title \?: (str\("[\w.]+"\))', "the settings' title")
        listed = rf'{_TABS}?\s*SettingsSection\(SettingsCategory\.{tab}, ("[\w.]+"), "[^"]*"\),?{_TABS}\s*'
        chip = self._one(rf"\bfun settingsSections\(\) = listOf\({listed}\)", "the Renderer tab's title, in one list of tabs,")
        self._walk("RendererTab", TAB, (self._label(title, HUB), self._label(f"str({chip})", HUB)))
        rowless = {setting.name: name for name, setting in self.settings.items() if name not in self.found}
        for path in (TAB, BACKEND):
            for index, mentioned in self._mentioned(path):
                if mentioned in rowless and not any(path == of and start <= index < end for of, start, end in self.left):
                    raise ScanError(f"{path}:{kotlin.line(self.texts[path], index)}: the tab mentions {mentioned}, and this scanner finds no row for {rowless[mentioned]}")
        return self.found

    def _mentioned(self, path: str) -> Iterator[tuple[int, str]]:
        """Each property the file reads (`.fxaa`) or changes (`copy(fxaa = it)`), with where."""
        yield from ((found.start(), found[1]) for found in re.finditer(r"\.(\w+)", self.texts[path]))
        yield from ((call.start, name) for call in kotlin.calls(self.texts[path], "copy", path) for name in call.named)

    def _one(self, pattern: str, what: str) -> str:
        found = re.findall(pattern, self.texts[HUB])
        if len(found) != 1:
            raise ScanError(f"{HUB}: {what} is there {len(found)} times, not once")
        return found[0]

    def _walk(self, function: str, caller: str, above: tuple[str, ...]) -> None:
        """Go through a function that the file `caller` calls: its own, or the other file's."""
        path = next((of for of in (caller, TAB, BACKEND) if function in self.functions[of]), None)
        if path is None:
            raise ScanError(f"{TAB}: no {function}")
        text, (start, end) = self.texts[path], self.functions[path][function]
        calls, asked = kotlin.calls(text, r"\w+", path, start, end), self._asked(path, start, end)
        sections: list[tuple[int, int, str]] = []
        for call in calls:
            if not call.name[0].isupper() and not GIVEN & {*call.positional, *call.named.values()}:
                continue
            at = f"{path}:{kotlin.line(text, call.start)}"
            titles = above + tuple(title for first, last, title in sections if first < call.start < last)
            rows = len(self.found)
            if call.name == "CollapsibleSection" and call.block:
                sections.append((*call.block, self._label(call.argument("title", 0), at)))
            elif any(call.name in of for of in self.functions.values()):
                self._walk(call.name, path, titles)
            elif call.name in ROWS:
                self._row(call, path, titles, at)
            elif call.name in LEFT:
                self.left.append((path, call.start, call.end))
            elif call.name not in PLAIN:
                raise ScanError(f"{at}: the Renderer tab shows {call.name}, which this scanner doesn't read")
            if len(self.found) > rows and (doubt := self._doubt(call, calls, asked, path, start)):
                raise ScanError(f"{at}: {call.name} may not be there: {doubt}")

    def _asked(self, path: str, start: int, end: int) -> dict[int, str]:
        """What has to be so for what stands in each `if` of a function, or in its `else`: the condition, by where the braces
        open or, where there are none, where the one thing in it starts."""
        text = self.texts[path]
        asked = {found.end(): "an else" for found in _ELSE.finditer(text, start, end)}  # of an `if` without braces
        for found in _IF.finditer(text, start, end):
            closed = kotlin.close(text, found.end() - 1, path)
            both = asked.get(found.start()), " ".join(text[found.end() : closed - 1].split())  # an `else if` rests on two
            then = _SPACE.match(text, closed).end()
            asked[then] = " && ".join(filter(None, both))
            if text[then] == "{" and (other := _ELSE.match(text, kotlin.close(text, then, path))):
                asked[other.end()] = asked[then]
        return asked

    def _doubt(self, call: kotlin.Call, calls: list[kotlin.Call], asked: dict[int, str], path: str, start: int) -> str | None:
        """Why a row, or a part of the tab with one, may not be there. It may stand in its function, in other parts and in an
        `if` about a setting, and in nothing else; and nothing before it may leave any of them. What shows while another
        setting is on counts as shown. What only a game's own settings show, or a debug build, may never be there."""
        text = self.texts[path]
        blocks = {part.block[0]: part for part in calls if part.block and part.name[0].isupper()}
        opened = kotlin.around(text, call.start, path, start + 1)
        parts = [blocks[index] for index in opened if index in blocks]
        for index in [index for index in opened if index not in blocks] + [part.start for part in (*parts, call)]:
            if index in asked and not self._about_settings(asked[index], path, frozenset()):
                return f"it rests on {asked[index]}"
            if index not in asked and text[index] in "([{":
                return f"it is in the {text[index]} of line {kotlin.line(text, index)}, which this scanner doesn't read"
        left = {*_RETURN.findall(text, start, call.start)}
        return "a return comes before it" if left & {"", *(part.name for part in parts)} else None

    def _about_settings(self, condition: str, path: str, seen: frozenset[str]) -> bool:
        """Whether each part of a condition names a setting (`graphics.fxaa`), itself or through a `val`."""
        return all(
            self.held & {*re.findall(r"(?=\b(\w+\.\w+))", part)}
            or any(self._about_settings(kotlin.declared(self.texts[path], name, path), path, seen | {name}) for name in {*re.findall(r"(?<![\w.])[a-z]\w*", part)} - seen)
            for part in re.split(r"&&|\|\|", condition)
        )

    def _row(self, call: kotlin.Call, path: str, titles: tuple[str, ...], at: str) -> None:
        """Read one row. The setting it names has to be the one it changes: the name is for the app's own marks, and what a
        row changes is what counts."""
        name = kotlin.string(call.named.get("field", "")) or ""
        setting = self.settings.get(name)
        written = self.texts[path][call.start : call.end]
        change = rf"\b{setting.holder}\.copy\({setting.name} = " if setting else ""
        if setting is None or not re.search(change, written):
            raise ScanError(f"{at}: a row whose setting isn't the one it names, {name or 'none'}")
        if more := {*call.named} - ARGUMENTS | {*filter(None, call.positional[2:])}:  # a switch has two by their place
            raise ScanError(f"{at}: {name}'s row is given {', '.join(sorted(more))}, which this scanner doesn't read")
        label = call.argument("label", 0)
        named = _NAMED.fullmatch(label)
        left = named is not None and named[1] in LEFT
        if call.name == "ToggleRow" and not left:  # `!it` would turn its label around
            shown = re.fullmatch(rf"\w+\.{setting.holder}\.{setting.name}", call.argument("value", 1))
            if not shown or not re.search(change + r"it\)", written):
                raise ScanError(f"{at}: a switch that shows or saves something other than {name} itself")
        if name in self.found:
            if left:
                return
            raise ScanError(f"{at}: a second row for {name}, after {self.found[name].at}")
        values = self._values(call, path, setting, written, at) if call.name.startswith("Segmented") and not left else None
        self.found[name] = Row(self._label(label, at), titles, values, at)

    def _label(self, expression: str, at: str) -> str:
        """What the app shows for `str("…")` in English."""
        named = _NAMED.fullmatch(expression)
        if named and self.given[named[1]] > 1:
            raise ScanError(f"{ENGLISH}: {named[1]} has more than one text")
        label = self.english.get(named[1]) if named else None
        if label is None:
            raise ScanError(f"{at}: a label this scanner doesn't read: {expression or 'none'}")
        return label

    def _option(self, expression: str, at: str) -> str:
        """A choice's label, which may be a text of its own (`"4:3"`), but not the name of one of the app's."""
        text = kotlin.string(expression)
        return self._label(expression, at) if text is None or text in self.english else text

    def _values(self, call: kotlin.Call, path: str, setting: Setting, written: str, at: str) -> tuple[tuple[str, str], ...]:
        """A choice's values, as they are saved, each with its label. The row shows labels, and saves the place of the one
        picked, or what is at that place in a list beside them, or the number a preset holds with its label."""
        text, held = self.texts[path], rf"\w+\.{setting.holder}\.{setting.name}"
        options, selected = call.argument("options", 1), call.argument("selectedIndex", 2)
        changes = [copy.named[setting.name] for copy in kotlin.calls(text, "copy", path, call.start, call.end) if setting.name in copy.named]
        saves = changes[0] if len(changes) == 1 else ""
        if saves.isidentifier():  # or what the row gave that name first
            saves = kotlin.declared(written, saves, path) or saves
        shown = kotlin.items(options, path)
        if shown:
            labels = [self._option(option, at) for option in shown]
            if saves == "it" and re.fullmatch(rf"{held}\.coerceIn\(0, {len(labels) - 1}\)", selected):
                return tuple((str(place), label) for place, label in enumerate(labels))
            beside = re.fullmatch(rf"(\w+)\.indexOf\({held}\)\.coerceAtLeast\(0\)", selected)
            if beside and re.fullmatch(rf"{beside[1]}\[\w+\]", saves):
                saved = [kotlin.string(item) for item in kotlin.items(kotlin.declared(text, beside[1], path), path) or []]
                if len(saved) == len(labels) and None not in saved:
                    return tuple(zip(saved, labels))
        presets = _PRESETS.fullmatch(options)
        if presets and re.fullmatch(rf"{presets[1]}\[\w+\]\.value", saves):
            given = [_PRESET.fullmatch(item) for item in kotlin.items(kotlin.declared(text, presets[1], path), path) or []]
            if given and None not in given:
                return tuple((_default("Float", preset[1], {}), self._option(preset[2], at)) for preset in given)
        raise ScanError(f"{at}: the values of {setting.name} are given in a way this scanner doesn't read")
```

`src/reap/scan/apps/kotlin.py`:

```diff
diff --git a/src/reap/scan/apps/kotlin.py b/src/reap/scan/apps/kotlin.py
index 31aa784..8b78e44 100644
--- a/src/reap/scan/apps/kotlin.py
+++ b/src/reap/scan/apps/kotlin.py
@@ -97,6 +97,20 @@ def close(text: str, start: int, path: str) -> int:
     raise ScanError(f"{path}:{line(text, start)}: a {text[start]} that never closes")
 
 
+def around(text: str, index: int, path: str, start: int) -> list[int]:
+    """Where each bracket that is open at `index` opens, from `start` on, the outermost first."""
+    opened, at = [], start
+    while (match := _NEXT.search(text, at)) and match.start() < index:
+        at = match.end()
+        if match[0] in _OPEN:
+            opened.append(match.start())
+        elif match[0] in _CLOSE:
+            opened.pop()
+        elif match[0].startswith('"'):
+            at = _text_end(text, match.start(), path)
+    return opened
+
+
 def split(text: str, path: str) -> list[str]:
     """What the commas outside any bracket or text divide: a call's arguments, a list's items. A comma between the types
     of a <…> divides too, so an argument with one reads as two."""
@@ -180,11 +194,11 @@ def declared(text: str, name: str, path: str) -> str:
     return text[start:end].strip()
 
 
-def items(expression: str, path: str) -> list[str] | None:
-    """The items of a `listOf(…)`; None for anything else, a list with more added to it among them."""
-    if not expression.startswith("listOf(") or close(expression, len("listOf"), path) != len(expression):
+def items(expression: str, path: str, of: str = "listOf") -> list[str] | None:
+    """The items of a `listOf(…)`, or of another such call; None for anything else, one with more added to it among them."""
+    if not expression.startswith(f"{of}(") or close(expression, len(of), path) != len(expression):
         return None
-    return split(expression[len("listOf(") : -1], path)
+    return split(expression[len(of) + 1 : -1], path)
 
 
 def string(expression: str) -> str | None:
```

- [x] **Step 4: Call it from the scanner**

`src/reap/scan/apps/armsx2.py`:

```diff
diff --git a/src/reap/scan/apps/armsx2.py b/src/reap/scan/apps/armsx2.py
index fbddf79..8501ca4 100644
--- a/src/reap/scan/apps/armsx2.py
+++ b/src/reap/scan/apps/armsx2.py
@@ -1,4 +1,5 @@
-"""ARMSX2's scanner: its hotkeys, controller binds and places, read from ARMSX2/ARMSX2's Kotlin, C++ and build files.
+"""ARMSX2's scanner: its hotkeys, controller binds, settings and places, read from ARMSX2/ARMSX2's Kotlin, C++ and build
+files.
 
 ARMSX2 (a PCSX2 fork) keeps its settings as one JSON string, `config.global`, in the private preferences file ARMSX2.xml,
 and pushes them into PCSX2-Android.ini at every game start (Settings.applyTo). So the INI is not a place: a value written
@@ -13,6 +14,8 @@ Files read:
 - runtime/MainActivityRuntime.kt: the preferences file's name, the three folder keys, the default data folder, the fixed
   BIOS folder, and the push at a game start; config/Settings.kt and native-lib.cpp: where the push goes; NativeApp.java:
   that the core is given the fixed BIOS folder;
+- the files of reap.scan.apps.armsx2settings, which reads the settings in config.global and what the Renderer tab shows
+  of them;
 - ui/onboarding/: the data and ROM folder picks, each with its persistable grant;
 - ui/memorycards/, ui/saves/ and pcsx2/Pcsx2Config.cpp: the memory card and save state folders. The core would take
   others from [Folders] in the INI, but the app's own screens read the folders under the data folder, so nothing moves
@@ -23,8 +26,8 @@ Files read:
 The release is the one the pack installs: ARMSX2's workflow tags a commit before it builds, and leaves a draft.
 
 The sweep marks a file by the type's name, by MainActivityRuntime.prefs, the one accessor the app shares, or by
-RecentGamesAccess.prefs. Every marked file is listed as unread with its reason, ControllerMappings.kt too, since only
-its two lists are read.
+RecentGamesAccess.prefs. Every marked file is listed as unread with its reason, those read for one thing too, such as
+ControllerMappings.kt for its two lists.
 
 A pin holds what a fact needs (a key's name, a function's, a folder's) and not the variables around it, so that a release
 that only tidies its code still scans. A `//` comment, or a `#` line in the script, never counts: what is commented out has
@@ -39,7 +42,7 @@ from pathlib import Path
 from reap.appdata import Alternative, Build, Facts, Input, Key, Mover, Place, Scan, key_item, place_item
 from reap.errors import ScanError
 from reap.net import Http
-from reap.scan.apps import android
+from reap.scan.apps import android, armsx2settings
 from reap.scan.apps.android import Layout, Spec, Unread
 from reap.scan.apps.cpp import find, strip_comment
 from reap.scan.gitcache import GitCache
@@ -55,7 +58,7 @@ MAIN = ROOT + "app/src/main/java/"
 PKG = MAIN + "com/armsx2/"
 MAPPINGS = PKG + "input/ControllerMappings.kt"
 RUNTIME = PKG + "runtime/MainActivityRuntime.kt"
-CONFIG = PKG + "config/Settings.kt"
+CONFIG = armsx2settings.SETTINGS
 SETUP = PKG + "ui/onboarding/OnboardingScreen.kt"
 SETUP_MODEL = PKG + "ui/onboarding/OnboardingViewModel.kt"
 CARDS = PKG + "ui/memorycards/MemoryCardViewModel.kt"
@@ -65,7 +68,7 @@ NATIVE_APP = MAIN + "kr/co/iefriends/pcsx2/NativeApp.java"
 CORE = "pcsx2/Pcsx2Config.cpp"
 GRADLE = ROOT + "app/build.gradle.kts"
 RELEASE_APK = ROOT + "tools/build-release-apk.sh"
-FILES = (MAPPINGS, RUNTIME, CONFIG, SETUP, SETUP_MODEL, CARDS, STATES, NATIVE, NATIVE_APP, CORE, GRADLE, RELEASE_APK)
+FILES = (MAPPINGS, RUNTIME, SETUP, SETUP_MODEL, CARDS, STATES, NATIVE, NATIVE_APP, CORE, GRADLE, RELEASE_APK, *armsx2settings.FILES)
 PREFS = "ARMSX2.xml"
 INI = "PCSX2-Android.ini"
 
@@ -126,12 +129,12 @@ SPEC = Spec(
         ("bugreport/ReportCollector.kt", "reads two performance switches into a bug report"),
         ("bugreport/ReportHistory.kt", "the bug reports sent, in armsx2_bugreport"),
         ("config/AutoTuneStore.kt", "what auto-tune changed for each game"),
-        ("config/ConfigStore.kt", "config.global, the settings in one JSON string; config.game.<serial>, a game's own; and what is left of older versions' keys"),
+        ("config/ConfigStore.kt", "read for how config.global is saved; also holds config.game.<serial>, a game's own settings, and what is left of older versions' keys"),
         ("data/library/GameLibraryRepository.kt", "the game library's cache and recent games"),
         ("data/library/RecentGamesAccess.kt", "which apps may read the recent games"),
         ("data/library/RecentGamesAccessActivity.kt", "asks whether an app may read the recent games"),
         ("data/library/RecentGamesContentProvider.kt", "shares the recent games with other apps"),
-        ("i18n/I18n.kt", "the app's language"),
+        ("i18n/I18n.kt", "read for the labels in English; also holds the app's language"),
         ("input/AxisMapping.kt", "an axis map per controller, keyed by its descriptor"),
         ("input/ControllerMappings.kt", "read for its two lists; also holds stick, trigger, gyro, rumble and turbo keys, mapping profiles, and player 2's and per-game binds"),
         ("input/Lightgun.kt", "the light gun"),
@@ -183,7 +186,8 @@ SPEC = Spec(
         ("org/libsdl/app/HIDDeviceManager.java", "SDL's sample Android project, kept with its source and not built into the app"),
     ),
     beyond=(
-        "ARMSX2.xml's other keys, among them config.global, the app's settings in one JSON string, and Discord and RetroAchievements sign-in data",
+        "ARMSX2.xml's other keys, among them config.game.<serial>, a game's own settings, and Discord and RetroAchievements sign-in data",
+        "two settings in config.global that hold more than one value, dev9EthHosts and shaderChainParams, and a custom resolution, any whole percentage from 25 to 800",
         "a new key in a file the sweep lists, and a file that reaches the preferences with none of the sweep's marks on one line: by another helper, or by the accessor written some other way",
         "setup's SD card choice, which moves the data folder to the card's own Android/data/com.armsx2/files with no picker and no grant, in systemDir alone",
         "a data folder moved back to Internal, or a ROM folder taken out of the library: the app keeps its grant on it",
@@ -212,6 +216,7 @@ def scan(tree: Tree) -> Scan:
     version, where["version"] = _version(tree.release, lines)
     places = _places(lines, where)
     keys = _hotkeys(lines[MAPPINGS], where) + _binds(lines[MAPPINGS], where) + _folder_keys(lines[RUNTIME], where)
+    keys += armsx2settings.keys(tree.read, PREFS, where)
     where["input"] = f"{MAPPINGS}:{find(lines[MAPPINGS], 'put(physical, action.targetKeyCode)', MAPPINGS, 'the bind lookup')}"
     _pins(lines)
     android.sweep(tree, SPEC, set(), set(), layout=LAYOUT)
```

- [x] **Step 5: Run the two files again.** Expected: 162 passed.

- [x] **Step 6: Store the reviewed release's scan again,** as in Task 3. Don't commit the script:

```bash
uv run python - <<'PY'
from pathlib import Path

from reap import appdata
from reap.scan.apps import SCANNERS
from reap.scan.gitcache import GitCache
from reap.scan.tree import GitTree

apps, cache = Path("src/reap/data/apps"), GitCache(Path("var/sources"))
for app in ("armsx2",):
    scanner, source = SCANNERS[app], appdata.load_stored(apps, app).source
    commit = cache.fetch(scanner.SOURCE, f"refs/tags/{source.release}", source.commit)
    scan = scanner.scan(GitTree(cache, scanner.SOURCE, commit, source.release))
    appdata.save_stored(apps, appdata.StoredScan(app, source, scan.facts))
PY
```

- [x] **Step 7: Prove it, and read what changed**

```bash
uv run reap-scan apps scan armsx2 --reviewed
```

Expected: `armsx2 3.0.5: reproduces the stored scan`. Then read `git diff src/reap/data/apps/armsx2.scan.json`: 261 lines
added, each `["config.global", "<name>"]`, and none changed or removed. Check the four display settings
(`upscaleFloat`, `aspectRatio`, `displayBilinear`, `renderer`) against `RendererTab.kt`, `RendererBackendSection.kt` and
`I18n.kt` at the release: values, labels, section. One line has `"secret": true`, `localLinkRoomCode`'s.

- [x] **Step 8: Run the suite on both Pythons.** Expected: 2067 passed, 1 skipped.

- [x] **Step 9: Commit** the scanner and the scan together: `git commit -m "ARMSX2's scanner reads the settings in config.global, and what its Renderer tab shows of them"`

---

### Task 5: The two 1x sizes

`Frame`, `Read` and `Stated` are plan 2's: a number a pattern finds, or a value stated. Each names the lines it rests on,
and each of those has to match one place in its file. Here is what each app's number comes from:

| | width | height | aspect |
|---|---|---|---|
| ARMSX2 | read: 640, the first number of the NTSC mode's row (`pcsx2/GS/GSState.cpp:9568`) | stated: that row's 224 lines, two fields to a frame | read: 4:3, the Auto shape of a game that isn't progressive (`pcsx2/GS/Renderers/Common/GSRenderer.cpp:622`) |
| hakuX | read: 640, the first of the widths a game may show (`hw/xbox/hle/pb/pbdraw.c:472`) | read: 480, for a console that isn't at 50 Hz (`:464`) | stated: the frame's own, 640/480 |

The lines each rests on carry it from there to the picture: in ARMSX2 the mode, the table it picks and the merge that the
resolution multiplies; in hakuX the display's size and the surface made from it, times the scale.

**Each size is right at the app's own defaults:** in ARMSX2 with overscan off and the shape at Auto, in hakuX with the shape
at auto, the console set to neither widescreen nor letterbox, and 720p and 1080i off. A `FRAME` pins no such default: plan 2
leaves an app's to its stored scan, which reports a changed one. But that report says nothing of the size. So each scanner
names those settings in `FRAME_AT`, with the default the size was read at, and `at_defaults` checks them against the keys the
scan has just read.

**Files:**
- Modify: `docs/spec.md`, `docs/topics/scanning.md`, `docs/architecture.md`
- Modify: `src/reap/scan/apps/native.py`, `src/reap/scan/apps/hakux.py`, `src/reap/scan/apps/armsx2.py`
- Modify: `src/reap/data/apps/hakux.scan.json`, `src/reap/data/apps/armsx2.scan.json`, by the script in Step 5
- Test: `tests/test_scan_hakux.py`, `tests/test_scan_armsx2.py`, `tests/test_builtin_data.py`

**Interfaces:**
- Consumes, from plan 2: `reap.scan.apps.native.Frame(width, height, aspect)`, `Read(file, pattern, rests_on=())`,
  `Stated(value, rests_on)`, `read_native(tree, frame) -> tuple[Native | None, str]`, the size and where it was read;
  `Facts(..., native=…)`; `reap.appdata.Native(size, aspect)`.
- Produces: `reap.scan.apps.native.at_defaults(keys: Iterable[Key], defaults: Mapping[tuple[str, ...], str]) -> None`, a
  `ScanError` for a key that no longer has the default named; `hakux.FRAME`, `FRAME_AT`, `DISPLAY`, `DEVICE`, `PRESENT`;
  `armsx2.FRAME`, `FRAME_AT`, `VIDEO`, `MODES`, `RENDERER`.

- [x] **Step 1: Edit the docs**

`docs/spec.md`:

```diff
diff --git a/docs/spec.md b/docs/spec.md
index c5b5db4..bb91985 100644
--- a/docs/spec.md
+++ b/docs/spec.md
@@ -273,3 +273,4 @@ checked, and on which device.
     buildbot builds it from: its `library_name`, which RetroArch names the core's own folder and files after, and the
-    size and shape it draws each system at. PPSSPP's, Dolphin's and Flycast's scanners read their app's own size.
+    size and shape it draws each system at. PPSSPP's, Dolphin's, Flycast's, hakuX's and ARMSX2's scanners read their
+    app's own size.
   - `reap-scan folders import` stores each system's folder under `folders.roms`, from a library layout
```

`docs/topics/scanning.md`:

```diff
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index 00f8b4d..a7e0416 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -539,3 +539,5 @@ RetroArch while a game runs, with every option at its default, and the aspect it
 the console's: PokeMini draws 384x256, the console's 96x64 four times, and Mupen64Plus-Next 640x480. For an app it's what
-its resolution setting multiplies: PPSSPP's 480x272, Dolphin's 640x528, Flycast's 640x480. No setting uses one yet.
+its resolution setting multiplies: PPSSPP's 480x272, Dolphin's 640x528, Flycast's 640x480, hakuX's 640x480 and ARMSX2's
+640x448. An Xbox's and a PS2's games differ, so those two are the usual size, each app at its defaults. No setting uses
+one yet.
 
@@ -559,2 +561,5 @@ of two ways:
 
+An app's size is the one at the app's own defaults. hakuX's and ARMSX2's scanners name the settings theirs depends on, each
+with the default it was read at (`FRAME_AT`), and a default that has changed is a scanner problem.
+
 A system whose games each have their own size is a `PerGame`: it has `null`, and names the line that takes the size from
@@ -992,3 +997,3 @@ not duplicated. `reap-scan models` isn't part of the run: it needs a device.
 | Scanner problem saying the Android app names hotkeys, or a pad has default binds (Dolphin) | reads where they are kept, and changes the mapping with the scanner |
-| Scanner problem saying a line that gives a size, or that one rests on, matches nothing, more than one place, or different numbers (PPSSPP, Dolphin, Flycast) | reads how the source works the size out now, and fixes the `Frame`: its pattern, or its stated value and lines |
+| Scanner problem saying a line that gives a size, or that one rests on, matches nothing, more than one place, or different numbers (PPSSPP, Dolphin, Flycast, hakuX, ARMSX2) | reads how the source works the size out now, and fixes the `Frame`: its pattern, or its stated value and lines |
 | Broken | gives that setting another route in the mapping, or asks the user |
```

`docs/architecture.md`, as in Task 1:

```bash
uv run python - <<'PY'
from pathlib import Path

path = Path("docs/architecture.md")
text = path.read_text(encoding="utf-8")
for before, after in (
    (
        '`flycast` and the core scan; ',
        "`flycast`, `hakux`, `armsx2` and the core scan, and checks that a size read at an app's own defaults still is (`at_defaults`); ",
    ),
):
    assert text.count(before) == 1, before
    text = text.replace(before, after)
path.write_text(text, encoding="utf-8")
PY
```

- [x] **Step 2: Write the failing tests**

`tests/test_scan_hakux.py`:

```diff
diff --git a/tests/test_scan_hakux.py b/tests/test_scan_hakux.py
index 17129b3..95e3a41 100644
--- a/tests/test_scan_hakux.py
+++ b/tests/test_scan_hakux.py
@@ -6,7 +6,7 @@ import re
 
 import pytest
 
-from reap.appdata import Alternative, Build, Input, Key, Mover, Place, key_item, place_item
+from reap.appdata import Alternative, Build, Input, Key, Mover, Native, Place, key_item, place_item
 from reap.errors import ScanError
 from reap.net import Http
 from reap.pack.fetch import PACK_API
@@ -89,6 +89,19 @@ class AppPrefs(context: Context) {
     get() = if (sp.contains(KEY_CLOCK_OFFSET)) sp.getLong(KEY_CLOCK_OFFSET, 0L) else null
     set(value) = sp.edit { if (value == null) remove(KEY_CLOCK_OFFSET) else putLong(KEY_CLOCK_OFFSET, value) }
 
+  /** normal (4:3) or widescreen. */
+  var screenFormat: String
+    get() = sp.getString(KEY_SCREEN_FORMAT, FORMAT_NORMAL) ?: FORMAT_NORMAL
+    set(value) = sp.edit { putString(KEY_SCREEN_FORMAT, value) }
+
+  var video720p: Boolean
+    get() = sp.getBoolean(KEY_720P, false)
+    set(value) = sp.edit { putBoolean(KEY_720P, value) }
+
+  var video1080i: Boolean
+    get() = sp.getBoolean(KEY_1080I, false)
+    set(value) = sp.edit { putBoolean(KEY_1080I, value) }
+
   fun rememberLaunch(title: String?) {
     sp.edit(commit = true) {
       putString("current_game_title", title)
@@ -104,6 +117,10 @@ class AppPrefs(context: Context) {
     private const val KEY_HITCHES = "show_hitches"
     private const val KEY_LANGUAGE = "console_language"
     const val LANG_AUTO = "auto"
+    private const val KEY_SCREEN_FORMAT = "video_screen_format"
+    const val FORMAT_NORMAL = "normal"
+    private const val KEY_720P = "video_720p"
+    private const val KEY_1080I = "video_1080i"
   }
 }
 """
@@ -261,6 +278,38 @@ TEXTS_XML = """\
   <string name="settings_language">Language</string>
 </resources>
 """
+DISPLAY_C = """\
+static uint32_t sd_height(uint32_t cur, unsigned hz)
+{
+    if (cur == 480 || cur == 576) {
+        return cur;
+    }
+    return hz == 50 ? 576 : 480;
+}
+static bool mode_size(uint32_t cur, uint32_t *w, uint32_t *h, uint32_t *seq)
+{
+    static const uint32_t k_w[] = { 640, 720, 1280, 1920 };
+    for (unsigned i = 0; bytes && i < ARRAY_SIZE(k_w); i++) {
+        if (k_w[i] * bytes == pitch) {
+            *w = k_w[i];
+            *h = k_w[i] == 1920 ? 1080 : k_w[i] == 1280 ? 720 : sd_height(cur, hz);
+        }
+    }
+}
+"""
+DEVICE_C = "static void cmd_device(const HleCmdDevice *c, bool reset)\n{\n    hle_disp_init(c->disp_w * scale, c->disp_h * scale);\n}\n"
+PRESENT_C = """\
+static void place(uint32_t fw, uint32_t fh, uint32_t ww, uint32_t wh, float *sx, float *sy)
+{
+    float fa = (float)fw / (float)fh;
+    switch (g_aspect) {
+    default:
+        if (g_widescreen && fa < 1.6f) {
+            fa = 16.0f / 9.0f;
+        }
+    }
+}
+"""
 SETUP_KT = """\
 package com.rfandango.haku_x.ui.setup
 
@@ -306,6 +355,9 @@ FILES = {
     hakux.CORE: CORE_KT,
     hakux.SCREEN: SCREEN_KT,
     hakux.TEXTS: TEXTS_XML,
+    hakux.DISPLAY: DISPLAY_C,
+    hakux.DEVICE: DEVICE_C,
+    hakux.PRESENT: PRESENT_C,
     hakux.SETUP: SETUP_KT,
     hakux.STORAGE: STORAGE_KT,
     hakux.HDD_STORE: HDD_STORE_KT,
@@ -391,9 +443,25 @@ def test_the_keys_with_what_the_settings_screen_shows_of_them():
         Key(PREFS, ("show_hitches",), "bool", "true"),  # shown only by a debug build
         Key(PREFS, ("uncap_fps",), "bool", "false", label="Uncapped frame rate", menu_path=display),
         Key(PREFS, ("upscale_filter",), "enum", "bilinear", values=(("bilinear", "Bilinear"), ("sgsr", "Snapdragon GSR")), label="Upscaling filter", menu_path=graphics),
+        Key(PREFS, ("video_1080i",), "bool", "false"),
+        Key(PREFS, ("video_720p",), "bool", "false"),
+        Key(PREFS, ("video_screen_format",), "string", "normal"),
     )
 
 
+def test_a_games_1x_size_is_its_480_lines():
+    got = scan()
+    assert got.facts.native == Native((640, 480), 1.333)
+    assert got.where["native"] == f"{hakux.DISPLAY}:10, {hakux.DISPLAY}:6, {hakux.PRESENT}:3"
+    with pytest.raises(ScanError, match=rf"^{hakux.DEVICE}: .*, which native width rests on, matches nothing"):
+        scan(replaced(hakux.DEVICE, "c->disp_w * scale", "c->disp_w"))
+
+
+def test_a_1x_size_read_at_another_default_is_a_scanner_problem():
+    with pytest.raises(ScanError, match="^the 1x size is the one with video_720p at false, and its default is true now: "):
+        scan(replaced(hakux.PREFS, "sp.getBoolean(KEY_720P, false)", "sp.getBoolean(KEY_720P, true)"))
+
+
 def test_the_build_the_version_and_the_input():
     facts = scan().facts
     assert facts.build == Build("com.rfandango.haku_x", None, 36)
@@ -402,7 +470,7 @@ def test_the_build_the_version_and_the_input():
 
 def test_where_covers_every_fact():
     got = scan()
-    expected = {"build", "version", "input"} | {place_item(name) for name in got.facts.places} | {key_item(k.file, k.key) for k in got.facts.keys}
+    expected = {"build", "version", "input", "native"} | {place_item(name) for name in got.facts.places} | {key_item(k.file, k.key) for k in got.facts.keys}
     assert set(got.where) == expected
     assert got.where[place_item("saves")] == f"{hakux.HDD_STORE}:8"
     assert got.where["build"] == f"{hakux.GRADLE}:5" and got.where["version"] == f"{hakux.GRADLE}:10"
```

`tests/test_scan_armsx2.py`:

```diff
diff --git a/tests/test_scan_armsx2.py b/tests/test_scan_armsx2.py
index 83e75a3..ec4b8dd 100644
--- a/tests/test_scan_armsx2.py
+++ b/tests/test_scan_armsx2.py
@@ -4,12 +4,12 @@ import json
 
 import pytest
 
-from reap.appdata import Alternative, Build, Input, Key, Mover, Place, key_item, data_dir, load_mapping, load_stored, place_item
+from reap.appdata import Alternative, Build, Input, Key, Mover, Native, Place, key_item, data_dir, load_mapping, load_stored, place_item
 from reap.errors import ScanError
 from reap.net import Http
 from reap.pack.fetch import PACK_API
 from reap.scan.apps import armsx2
-from reap.scan.apps.armsx2 import CARDS, CONFIG, CORE, GRADLE, LAYOUT, MAPPINGS, NATIVE, NATIVE_APP, PKG, PREFS, RELEASE_APK, RUNTIME, SETUP, SETUP_MODEL, STATES
+from reap.scan.apps.armsx2 import CARDS, CONFIG, CORE, GRADLE, LAYOUT, MAPPINGS, MODES, NATIVE, NATIVE_APP, PKG, PREFS, RELEASE_APK, RENDERER, RUNTIME, SETUP, SETUP_MODEL, STATES, VIDEO
 from reap.scan.tree import DictTree
 from tests.armsx2_tree import SETTINGS_FILES
 from tests.fakenet import FakeWeb
@@ -114,6 +114,30 @@ Java_kr_co_iefriends_pcsx2_NativeApp_setSetting(JNIEnv *env, jclass clazz,
 ''',
     CORE: '''	Savestates = LoadPathFromSettings(si, DataRoot, "Savestates", "sstates");
 	MemoryCards = LoadPathFromSettings(si, DataRoot, "MemoryCards", "memcards");
+''',
+    VIDEO: '''static inline constexpr GSVector4i VideoModeOffsets[6] = {
+	GSVector4i::cxpr(640, 224, 642, 25),
+	GSVector4i::cxpr(640, 256, 676, 36),
+};
+static inline constexpr GSVector4i VideoModeOffsetsOverscan[6] = {
+	GSVector4i::cxpr(711, 240, 498, 17),
+};
+	videomode = static_cast<int>(videoModeIn) - 1;
+	const GSVector4i offsets = !GSConfig.PCRTCOverscan ? VideoModeOffsets[videomode] : VideoModeOffsetsOverscan[videomode];
+	const bool is_full_height = interlaced || GSConfig.InterlaceMode == GSInterlaceMode::Off;
+	resolution.x = std::min(resolution.x, offsets.x);
+	resolution.y = std::min(resolution.y, is_full_height ? offsets.y << 1 : offsets.y);
+''',
+    MODES: "enum class GSVideoMode : u8\n{\n\tUnknown,\n\tNTSC,\n\tPAL,\n};\n",
+    RENDERER: '''	const GSVector2i resolution = PCRTCDisplays.GetResolution();
+	fs = GSVector2i(static_cast<int>(static_cast<float>(resolution.x) * GetUpscaleMultiplier()),
+		static_cast<int>(static_cast<float>(resolution.y) * GetUpscaleMultiplier()));
+	if (EmuConfig.CurrentAspectRatio == AspectRatioType::RAuto4_3_3_2)
+	{
+		if (is_progressive)
+			targetAr = 3.0f / 2.0f;
+		else
+			targetAr = 4.0f / 3.0f;
 ''',
     GRADLE: '''val armsx2ApplicationId = providers.gradleProperty("armsx2.applicationId").orElse("com.armsx2")
         applicationId = armsx2ApplicationId.get()
@@ -168,10 +192,20 @@ def test_the_places_build_version_and_input():
 
 def test_every_item_says_where_it_was_found():
     scan = scanned()
-    items = {key_item(key.file, key.key) for key in scan.facts.keys} | {place_item(name) for name in scan.facts.places} | {"build", "version", "input"}
+    items = {key_item(key.file, key.key) for key in scan.facts.keys} | {place_item(name) for name in scan.facts.places} | {"build", "version", "input", "native"}
     assert set(scan.where) == items
 
 
+def test_a_games_1x_size_is_the_consoles_ntsc_mode():
+    scan = scanned()
+    assert scan.facts.native == Native((640, 448), 1.333)
+    assert scan.where["native"] == f"{VIDEO}:2, {VIDEO}:1, {RENDERER}:9"
+    with pytest.raises(ScanError, match="^the 1x size is the one with config.global/showOverscan at false, and its default is true now: "):
+        scanned(**edited(CONFIG, "val showOverscan: Boolean = false", "val showOverscan: Boolean = true"))
+    with pytest.raises(ScanError, match=rf"^{RENDERER}: .*, which native width rests on, matches nothing"):
+        scanned(**edited(RENDERER, "(resolution.y) * GetUpscaleMultiplier()", "(resolution.y) * GetOutputScale()"))
+
+
 def test_a_scan_that_isnt_told_its_release_is_a_scanner_problem():
     with pytest.raises(ScanError, match="names no version, and the scan wasn't told its release"):
         scanned(release=None)
@@ -243,7 +277,7 @@ def test_the_named_files_are_fetched_in_one_go_before_any_is_read():
             calls.append((sorted(paths), len(self.reads)))
 
     armsx2.scan(Recording(FILES, "3.0.5"))
-    assert calls[0] == (sorted(armsx2.FILES), 0) and len(calls) == 2  # then the sweep's own
+    assert calls[0] == (sorted(armsx2.FILES), 0) and len(calls) == 3  # then those of the 1x size, and the sweep's own
 
 
 def test_newest_is_the_packs_github_pick(tmp_path):
```

`tests/test_builtin_data.py`:

```diff
diff --git a/tests/test_builtin_data.py b/tests/test_builtin_data.py
index 8bafd3c..264f2f1 100644
--- a/tests/test_builtin_data.py
+++ b/tests/test_builtin_data.py
@@ -87,7 +87,7 @@ def test_every_core_s_facts_hold_the_frames_its_spec_reads():
 def test_the_apps_whose_scanner_reads_a_1x_size():
     apps = load_builtin().apps
     native = {app: apps.stored(app).facts.native for app in SCANNERS}
-    assert {app for app, size in native.items() if size is not None} == {"dolphin", "flycast", "ppsspp"}
+    assert {app for app, size in native.items() if size is not None} == {"armsx2", "dolphin", "flycast", "hakux", "ppsspp"}
 
 
 def shipped_data(tmp_path):
```

- [x] **Step 3: Run them to see them fail**

Run: `uv run pytest -q tests/test_scan_hakux.py tests/test_scan_armsx2.py tests/test_builtin_data.py`
Expected: `AttributeError: module 'reap.scan.apps.hakux' has no attribute 'DISPLAY'`, and `ImportError: cannot import name
'MODES' from 'reap.scan.apps.armsx2'`.

- [x] **Step 4: The check of the defaults, and each scanner's `FRAME`**

`src/reap/scan/apps/native.py`:

```diff
diff --git a/src/reap/scan/apps/native.py b/src/reap/scan/apps/native.py
index 20a33cd..f47d58a 100644
--- a/src/reap/scan/apps/native.py
+++ b/src/reap/scan/apps/native.py
@@ -9,11 +9,11 @@ has none, and PerGame names the lines that say so."""
 from __future__ import annotations
 
 import re
-from collections.abc import Mapping
+from collections.abc import Iterable, Mapping
 from dataclasses import dataclass
 from functools import lru_cache
 
-from reap.appdata import Native
+from reap.appdata import Key, Native
 from reap.errors import ScanError
 from reap.scan.apps.cpp import strip_comment
 from reap.scan.tree import Tree
@@ -77,6 +77,15 @@ def read_native(tree: Tree, frame: Frame) -> tuple[Native | None, str]:
     return reading.native, reading.where
 
 
+def at_defaults(keys: Iterable[Key], defaults: Mapping[tuple[str, ...], str]) -> None:
+    """An app's 1x size is the one at its own defaults. A setting the size depends on that no longer has the default it was
+    read at, or is gone, is a ScanError: a report would say that the setting changed, and nothing of the size."""
+    found = {key.key: key.default for key in keys}
+    for name, default in defaults.items():
+        if found.get(name) != default:
+            raise ScanError(f"the 1x size is the one with {'/'.join(name)} at {default}, and its default is {found.get(name)} now: read the size again, and fix its Frame")
+
+
 def _files(frame: Frame | PerGame) -> set[str]:
     if isinstance(frame, PerGame):
         return {file for file, _pattern in frame.rests_on}
```

`src/reap/scan/apps/hakux.py`:

```diff
diff --git a/src/reap/scan/apps/hakux.py b/src/reap/scan/apps/hakux.py
index a83eb1e..fbee978 100644
--- a/src/reap/scan/apps/hakux.py
+++ b/src/reap/scan/apps/hakux.py
@@ -5,9 +5,9 @@ hakuX is a fork of X1 BOX, xemu's Android port, that replaced xemu's core at v1.
 storage, its screens are Compose, not preference XML, and it needs no BIOS, so nothing known of Xemu's storage holds for
 it. At the release's commit this reads the settings class and the core's activity for the keys, the settings screen and
 the app's texts for their labels, values and headings, the setup screen and the storage helper for the picked games
-folder, the hard disk and savestate classes for saves and states, the controllers' default binds, and the Gradle file for
-the build and the version. The lines below are the facts the places rest on: one that has gone or changed is a ScanError
-(docs/topics/scanning.md#building-or-fixing-a-scanner).
+folder, the hard disk and savestate classes for saves and states, the controllers' default binds, the core for a game's
+1x size, and the Gradle file for the build and the version. The lines below are the facts the places rest on: one that
+has gone or changed is a ScanError (docs/topics/scanning.md#building-or-fixing-a-scanner).
 """
 
 from __future__ import annotations
@@ -21,6 +21,7 @@ from reap.net import Http
 from reap.scan.apps import android, kotlin
 from reap.scan.apps.android import CodeFile, Layout, Resources, Spec, Unread
 from reap.scan.apps.kotlin import Row
+from reap.scan.apps.native import Frame, Read, Stated, at_defaults, read_native
 from reap.scan.gitcache import GitCache
 from reap.scan.release import Release, pack_release
 from reap.scan.tree import Tree
@@ -42,6 +43,9 @@ STATES = PKG + "data/SaveStateStore.kt"
 CONTROLLERS = PKG + "data/Controllers.kt"
 SCREEN = PKG + "ui/settings/SettingsScreen.kt"
 TEXTS = APP + "src/main/res/values/strings.xml"
+DISPLAY = "hw/xbox/hle/pb/pbdraw.c"
+DEVICE = "hw/xbox/hle/vk/back.c"
+PRESENT = "native/app/present.c"
 
 LAYOUT = Layout(settings="android/settings.gradle.kts", strings=TEXTS, values=(TEXTS,))
 SPEC = Spec(
@@ -99,6 +103,20 @@ SAVES_LINES = (
 STATES_LINES = ((STATES, 'private val root = File(context.filesDir, "native/states")', "the savestates' folder"),)
 INPUT_LINES = ((CONTROLLERS, "XInput.A to key(KeyEvent.KEYCODE_BUTTON_A),", "the default binds"),)
 
+# A game's picture, which the resolution scale multiplies: 480 lines, 640 wide, in its own shape. With 720p or 1080i on, some
+# games draw those; some draw 720 wide, and a 50 Hz game may draw 576 lines.
+_HEIGHT = (DISPLAY, r"^            \*h = k_w\[i\] == 1920 \? 1080 : k_w\[i\] == 1280 \? 720 : sd_height\(cur, hz\);$")
+_SCALED = (DEVICE, r"^    hle_disp_init\(c->disp_w \* scale, c->disp_h \* scale\);$")
+FRAME = Frame(
+    Read(DISPLAY, r"^    static const uint32_t k_w\[\] = \{ (\d+), 720, 1280, 1920 \};$", ((DISPLAY, r"^            \*w = k_w\[i\];$"), _SCALED)),
+    Read(DISPLAY, r"^    return hz == 50 \? 576 : (\d+);$", (_HEIGHT, _SCALED)),
+    Stated(640 / 480, (
+        (PRESENT, r"^    float fa = \(float\)fw / \(float\)fh;$"),
+        (PRESENT, r"^        if \(g_widescreen && fa < 1\.6f\) \{$"),
+    )),
+)
+FRAME_AT = {("aspect_ratio",): "auto", ("video_screen_format",): "normal", ("video_720p",): "false", ("video_1080i",): "false"}
+
 # A property of AppPrefs, whose getter and setter name one key. The getter may run on for a line.
 _PROPERTY = re.compile(
     r"^  var (?P<name>\w+): [\w<>?]+\n    get\(\) = sp\.get\w+\((?P<key>[\w.]+), .*\n(?:      .*\n)?"
@@ -159,7 +177,9 @@ def scan(tree: Tree) -> Scan:
     for name, lines in (("roms", ROMS_LINES), ("saves", SAVES_LINES), ("states", STATES_LINES)):
         where[place_item(name)] = shown(read, lines)
     where["input"] = shown(read, INPUT_LINES)
-    return Scan(Facts(build_, version, places, Input("by_keycode", None), tuple(keys)), where)
+    at_defaults(keys, FRAME_AT)
+    native, where["native"] = read_native(tree, FRAME)
+    return Scan(Facts(build_, version, places, Input("by_keycode", None), tuple(keys), native=native), where)
 
 
 # --- the settings screen --------------------------------------------------------------------------------
```

`src/reap/scan/apps/armsx2.py`:

```diff
diff --git a/src/reap/scan/apps/armsx2.py b/src/reap/scan/apps/armsx2.py
index 8501ca4..cff193e 100644
--- a/src/reap/scan/apps/armsx2.py
+++ b/src/reap/scan/apps/armsx2.py
@@ -20,6 +20,7 @@ Files read:
 - ui/memorycards/, ui/saves/ and pcsx2/Pcsx2Config.cpp: the memory card and save state folders. The core would take
   others from [Folders] in the INI, but the app's own screens read the folders under the data folder, so nothing moves
   these places but the data folder;
+- pcsx2/GS/: the size of a game's picture at a resolution of 1x, and its shape;
 - app/build.gradle.kts and tools/build-release-apk.sh: the build. The source names no current version: the script passes
   one in, which ARMSX2's release workflow takes from the tag, so the version is the release's name.
 
@@ -45,6 +46,7 @@ from reap.net import Http
 from reap.scan.apps import android, armsx2settings
 from reap.scan.apps.android import Layout, Spec, Unread
 from reap.scan.apps.cpp import find, strip_comment
+from reap.scan.apps.native import Frame, Read, Stated, at_defaults, read_native
 from reap.scan.gitcache import GitCache
 from reap.scan.models import KEYCODES
 from reap.scan.release import Release, pack_release
@@ -66,12 +68,39 @@ STATES = PKG + "ui/saves/SaveCatalog.kt"
 NATIVE = ROOT + "app/src/main/cpp/native-lib.cpp"
 NATIVE_APP = MAIN + "kr/co/iefriends/pcsx2/NativeApp.java"
 CORE = "pcsx2/Pcsx2Config.cpp"
+VIDEO = "pcsx2/GS/GSState.cpp"
+MODES = "pcsx2/GS/GS.h"
+RENDERER = "pcsx2/GS/Renderers/Common/GSRenderer.cpp"
 GRADLE = ROOT + "app/build.gradle.kts"
 RELEASE_APK = ROOT + "tools/build-release-apk.sh"
 FILES = (MAPPINGS, RUNTIME, SETUP, SETUP_MODEL, CARDS, STATES, NATIVE, NATIVE_APP, CORE, GRADLE, RELEASE_APK, *armsx2settings.FILES)
 PREFS = "ARMSX2.xml"
 INI = "PCSX2-Android.ini"
 
+# A game's picture in the console's NTSC mode, which the resolution multiplies. The table has a field's lines, and two fields
+# make a frame. A PAL game draws up to 512 lines, one in a progressive mode 480 or more.
+_NTSC = r"^static inline constexpr GSVector4i VideoModeOffsets\[6\] = \{\n\tGSVector4i::cxpr\("
+_CARRIED = (  # from the table's first row to the picture: the mode it is for, the table overscan off takes, the resolution
+    (MODES, r"^enum class GSVideoMode : u8\n\{\n\tUnknown,\n\tNTSC,$"),
+    (VIDEO, r"^\tvideomode = static_cast<int>\(videoModeIn\) - 1;$"),
+    (VIDEO, r"^\tconst GSVector4i offsets = !GSConfig\.PCRTCOverscan \? VideoModeOffsets\[videomode\] : "),
+    (RENDERER, r"^\tconst GSVector2i resolution = PCRTCDisplays\.GetResolution\(\);\n\tfs = GSVector2i\("
+     r"static_cast<int>\(static_cast<float>\(resolution\.x\) \* GetUpscaleMultiplier\(\)\),\n"
+     r"\t\tstatic_cast<int>\(static_cast<float>\(resolution\.y\) \* GetUpscaleMultiplier\(\)\)\);$"),
+)
+FRAME = Frame(
+    Read(VIDEO, _NTSC + r"(\d+), 224, ", (*_CARRIED, (VIDEO, r"^\tresolution\.x = std::min\(resolution\.x, offsets\.x\);$"))),
+    Stated(224 * 2, (
+        (VIDEO, _NTSC + r"\d+, 224, "),
+        (VIDEO, r"^\tconst bool is_full_height = interlaced \|\| "),
+        (VIDEO, r"^\tresolution\.y = std::min\(resolution\.y, is_full_height \? offsets\.y << 1 : offsets\.y\);$"),
+        *_CARRIED,
+    )),
+    Read(RENDERER, r"AspectRatioType::RAuto4_3_3_2\)\n\t\{\n\t\tif \(is_progressive\)\n\t\t\ttargetAr = 3\.0f / 2\.0f;\n"
+         r"\t\telse\n\t\t\ttargetAr = ([\d.]+)f / ([\d.]+)f;$"),
+)
+FRAME_AT = {(armsx2settings.SAVED_AS, "showOverscan"): "false", (armsx2settings.SAVED_AS, "aspectRatio"): "1"}  # 1 is Auto
+
 # A label with an escape or a template isn't read: it isn't the text the app shows.
 _HOTKEY = re.compile(r'^\w+\("(?P<key>[\w.]+)", "(?P<label>[^"\\$]+)"\),?$')
 _ACTION = re.compile(r'^Action\("(?P<id>\w+)", "(?P<label>[^"\\$]+)", [\w.]+, KeyEvent\.KEYCODE_(?P<code>\w+)\),?$')
@@ -219,8 +248,10 @@ def scan(tree: Tree) -> Scan:
     keys += armsx2settings.keys(tree.read, PREFS, where)
     where["input"] = f"{MAPPINGS}:{find(lines[MAPPINGS], 'put(physical, action.targetKeyCode)', MAPPINGS, 'the bind lookup')}"
     _pins(lines)
+    at_defaults(keys, FRAME_AT)
+    native, where["native"] = read_native(tree, FRAME)
     android.sweep(tree, SPEC, set(), set(), layout=LAYOUT)
-    return Scan(Facts(build, version, places, Input("by_keycode", None), tuple(keys)), where)
+    return Scan(Facts(build, version, places, Input("by_keycode", None), tuple(keys), native=native), where)
 
 
 def _lines(text: str, path: str) -> list[str]:
```

- [x] **Step 5: Store both reviewed releases' scans again.** Don't commit the script:

```bash
uv run python - <<'PY'
from pathlib import Path

from reap import appdata
from reap.scan.apps import SCANNERS
from reap.scan.gitcache import GitCache
from reap.scan.tree import GitTree

apps, cache = Path("src/reap/data/apps"), GitCache(Path("var/sources"))
for app in ("hakux", "armsx2"):
    scanner, source = SCANNERS[app], appdata.load_stored(apps, app).source
    commit = cache.fetch(scanner.SOURCE, f"refs/tags/{source.release}", source.commit)
    scan = scanner.scan(GitTree(cache, scanner.SOURCE, commit, source.release))
    appdata.save_stored(apps, appdata.StoredScan(app, source, scan.facts))
PY
```

- [x] **Step 6: Prove it**

```bash
uv run reap-scan apps scan armsx2 hakux --reviewed
```

Expected: both reproduce their stored scan. `git diff --stat src/reap/data/apps` shows one line changed in each file:
`"native": {"size": [640, 448], "aspect": 1.333},` and `"native": {"size": [640, 480], "aspect": 1.333},`.

- [x] **Step 7: Run the suite on both Pythons.** Expected: 2070 passed, 1 skipped.

- [x] **Step 8: Commit:** `git commit -m "ARMSX2's and hakuX's 1x sizes, each at the app's own defaults"`

---

### Task 6: The reviews' small points

Added while the plan was being built. The reviews of Tasks 1 to 5 left small points, none about a stored fact; they go in
together, before the review of the whole branch, so that it reads them too:

- **`kotlin.py`:** a call's types are read by a small function. The pattern for them could swallow the calls after a stray
  `Name<`, and took exponentially longer with each `<` that never closes. A second declaration of a function is seen in more
  of the ways it can be written.
- **`hakux.py`:** a setting's row has to be straight in the list, and a `ListItem` with nothing to tap stops the scan, since
  either might not be what it looks like; a debug block's mention of a setting says nothing about the rest of the file; a
  text with a quote anywhere in it isn't read; a text's problem names its line. The language is a choice whose values aren't
  read (`NO_VALUES`), not a part left out.
- **`armsx2settings.py`:** a row counts as shown only in the block of a section or of a part in `PLAIN`; a section's
  arguments are checked as a row's are; a loop, `if(` and `and` are read as conditions; a `val` remembered by a setting isn't
  about it; a `return` counts for what it leaves and no more; `toJson` ends with its braces; two more problems name their line.
- **The 1x sizes:** hakuX's shape rests on its two numbers, and its height on the lines most games' 480 comes from, not on
  the fallback alone; ARMSX2's `FRAME_AT` names each of its settings that changes the picture's size or shape. The problem of
  a default that changed names its line, and tells a setting that is gone from one whose default can't be read.
- **The docs:** which scanners give `menu_path`, a row that may not be there, a default a size was read at, and what
  `armsx2settings` takes from `android`.

**Files:**
- Modify: `src/reap/scan/apps/kotlin.py`, `src/reap/scan/apps/native.py`, `src/reap/scan/apps/hakux.py`,
  `src/reap/scan/apps/armsx2settings.py`, `src/reap/scan/apps/armsx2.py`
- Modify: `docs/spec.md`, `docs/topics/scanning.md`, `docs/architecture.md`
- Test: `tests/armsx2_tree.py`, `tests/test_appdata.py`, `tests/test_scan_kotlin.py`, `tests/test_scan_hakux.py`,
  `tests/test_scan_armsx2.py`, `tests/test_scan_armsx2settings.py`

**Interfaces:** `native.at_defaults(keys, defaults, where)` takes the scan's `where` as well, for the line of a setting.
`hakux.NO_VALUES` is new, and `hakux.LEFT` has the other five.

- [x] **Step 1: Write the failing tests**

`tests/test_appdata.py`:

```diff
diff --git a/tests/test_appdata.py b/tests/test_appdata.py
index 8ef9caf..ad0051b 100644
--- a/tests/test_appdata.py
+++ b/tests/test_appdata.py
@@ -294,6 +294,7 @@ def test_a_menu_path_is_the_titles_above_a_key_with_a_label():
     for wrong in ("Settings", [], ["Settings", ""], ["Settings", 1]):
         with pytest.raises(ValueError, match="menu_path is a list of titles, not "):
             Key(CFG, ("a",), "int", label="A", menu_path=wrong)
+    assert Key(CFG, ("a",), "int", label="A", menu_path=["Settings"]).menu_path == ("Settings",)  # as JSON gives it
     with pytest.raises(ValueError, match="a key with a menu_path has a label"):
         Key(CFG, ("a",), "int", menu_path=("Settings",))
 
```

`tests/test_scan_kotlin.py`:

```diff
diff --git a/tests/test_scan_kotlin.py b/tests/test_scan_kotlin.py
index 7bed2e7..33fea58 100644
--- a/tests/test_scan_kotlin.py
+++ b/tests/test_scan_kotlin.py
@@ -41,7 +41,8 @@ MyToggleRow(1)
     assert inner.positional == ('"inner"',) and inner.block is None and outer.start < inner.start < outer.end
     (alone,) = kotlin.calls("class Tab {\n  fun tab(): Tab { Tab { row(1) } }\n}", "Tab", FILE)  # braces alone, and not a type's
     assert (alone.positional, alone.named, alone.block) == ((), {}, (35, 45))
-    assert [call.name for call in kotlin.calls("a ?: Card { }\nCard<List<(Int) -> Unit>>(1)\nCardRow<() -> Unit> { }", "Card(Row)?", FILE)] == ["Card", "Card", "CardRow"]
+    assert [call.name for call in kotlin.calls("a ?: Card { }\nCard<Map<Mode, List<(Int) -> Unit>>>(1)\nCardRow<Mode> { }", "Card(Row)?", FILE)] == ["Card", "Card", "CardRow"]
+    assert len(kotlin.calls('f("Low<High")\nCard(1)\nf("a->(b)")', "Low|Card", FILE)) == 1  # a < that opens no types hides nothing
     (mixed,) = kotlin.calls("Row(label = a, options, 2)", "Row", FILE)
     assert mixed.argument("options", 1) == "options"
 
@@ -55,7 +56,8 @@ def test_a_function_and_a_value_are_found_by_name():
     assert [kotlin.declared(text, name, FILE) for name in ("last", "two", "three")] == ["3", "", ""]  # one of each, or none
     assert kotlin.declared("val ids =\n    '(' + a(1)\n    .plus(2)\n    ?.plus(3)\n    ?: b\nval last = 3", "ids", FILE) == "'(' + a(1)\n    .plus(2)\n    ?.plus(3)\n    ?: b"
     assert kotlin.declared("val ids = listOf(1)\nvar ids by remember { a }", "ids", FILE) == ""
-    assert kotlin.functions("fun a() {}\n@Composable fun a(x: Int): Int = x\nfun b() {}", FILE).keys() == {"b"}
+    twice = "@Composable fun a(x: Int): Int = x\nfun <\n    T,\n> c(x: T) {}\nobject O {\n    fun d() {}\n}\n"
+    assert kotlin.functions(f"fun a() {{}}\nfun b() {{}}\nfun c() {{}}\nfun d() {{}}\n{twice}", FILE).keys() == {"b"}
 
 
 def test_a_list_and_a_text_are_read_only_where_they_are_spelled_out():
```

`tests/test_scan_hakux.py`:

```diff
diff --git a/tests/test_scan_hakux.py b/tests/test_scan_hakux.py
index 95e3a41..1f379d5 100644
--- a/tests/test_scan_hakux.py
+++ b/tests/test_scan_hakux.py
@@ -11,6 +11,7 @@ from reap.errors import ScanError
 from reap.net import Http
 from reap.pack.fetch import PACK_API
 from reap.scan.apps import SCANNERS, hakux
+from reap.scan.apps.native import at_defaults
 from reap.scan.tree import DictTree
 from tests.fakenet import FakeWeb
 
@@ -158,6 +159,9 @@ import com.rfandango.haku_x.BuildConfig
 
 @Composable
 fun SettingsScreen(onBack: () -> Unit) {
+  val prefs = remember { AppPrefs(context) }
+  var uncapped by remember { mutableStateOf(prefs.uncapped) }
+  var showHitches by remember { mutableStateOf(prefs.showHitches) }
   val pickFolder = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri: Uri? ->
     prefs.gamesFolders = folders + uri
   }
@@ -455,11 +459,16 @@ def test_a_games_1x_size_is_its_480_lines():
     assert got.where["native"] == f"{hakux.DISPLAY}:10, {hakux.DISPLAY}:6, {hakux.PRESENT}:3"
     with pytest.raises(ScanError, match=rf"^{hakux.DEVICE}: .*, which native width rests on, matches nothing"):
         scan(replaced(hakux.DEVICE, "c->disp_w * scale", "c->disp_w"))
+    with pytest.raises(ScanError, match=rf"^{hakux.DISPLAY}: .*, which native aspect rests on, matches nothing"):
+        scan(replaced(hakux.DISPLAY, "{ 640, 720", "{ 704, 720"))  # the shape is stated for these two numbers
 
 
 def test_a_1x_size_read_at_another_default_is_a_scanner_problem():
-    with pytest.raises(ScanError, match="^the 1x size is the one with video_720p at false, and its default is true now: "):
-        scan(replaced(hakux.PREFS, "sp.getBoolean(KEY_720P, false)", "sp.getBoolean(KEY_720P, true)"))
+    for written, now in (("true", "its default is true"), ("defaultHd()", "its default can't be read")):
+        with pytest.raises(ScanError, match=rf"^{hakux.PREFS}:\d+: the 1x size is the one with video_720p at false, and {now} now: "):
+            scan(replaced(hakux.PREFS, "sp.getBoolean(KEY_720P, false)", f"sp.getBoolean(KEY_720P, {written})"))
+    with pytest.raises(ScanError, match="^the 1x size is the one with video_720p at false, and it is gone now: "):
+        at_defaults([], {("video_720p",): "false"}, {})
 
 
 def test_the_build_the_version_and_the_input():
@@ -474,7 +483,7 @@ def test_where_covers_every_fact():
     assert set(got.where) == expected
     assert got.where[place_item("saves")] == f"{hakux.HDD_STORE}:8"
     assert got.where["build"] == f"{hakux.GRADLE}:5" and got.where["version"] == f"{hakux.GRADLE}:10"
-    assert got.where[key_item(PREFS, ("render_scale",))] == f"{hakux.PREFS}:21, {hakux.SCREEN}:35"  # the getter, then the row
+    assert got.where[key_item(PREFS, ("render_scale",))] == f"{hakux.PREFS}:21, {hakux.SCREEN}:38"  # the getter, then the row
     assert got.where[key_item(PREFS, ("show_hitches",))] == f"{hakux.PREFS}:35"
 
 
@@ -511,20 +520,21 @@ UNCAP = "        onChange = { uncapped = it; prefs.uncapped = it },\n"
     ("title = stringResource(R.string.settings_uncap)", 'title = "Uncapped"', 'a title that isn\'t one of the app\'s texts: "Uncapped"'),
     ("title = stringResource(R.string.settings_uncap)", 'title = stringResource(R.string.settings_uncap) + " (beta)"', 'a title that isn\'t one of the app\'s texts: stringResource(R.string.settings_uncap) + " (beta)"'),
     (UNCAP, UNCAP.replace("= it }", "= it }.andRestart()"), "settings_uncap doesn't set a property of AppPrefs in a way this scanner reads"),
+    ("      SwitchItem(\n        title = stringResource(R.string.settings_uncap),", "      if (tv) SwitchItem(\n        title = stringResource(R.string.settings_uncap),", "settings_uncap's row isn't straight in the list, so it may only be there on some condition"),
     # a setting shown by something else, or by a part of the screen in another file
     ("      NetworkSettings(prefs, onInsignia)\n", "      SliderItem(stringResource(R.string.settings_sharpness), onChange = { prefs.sharpness = it })\n", "the list has SliderItem, which this scanner doesn't read"),
     ("NetworkSettings(prefs, onInsignia)", "GraphicsSettings(Modifier.padding(8.dp))", "the list has GraphicsSettings, which this scanner doesn't read"),
-    ("  if (scaleDialog) {\n", "  if (sharpnessDialog) {\n    SliderDialog(onPick = { prefs.sharpness += it })\n  }\n  if (scaleDialog) {\n", "sharpness is a setting this scanner finds no row for"),
+    ("  if (scaleDialog) {\n", "  if (BuildConfig.DEBUG) {\n    Log.d(TAG, prefs.sharpness)\n  }\n  if (sharpnessDialog) {\n    SliderDialog(onPick = { prefs.sharpness += it })\n  }\n  if (scaleDialog) {\n", "sharpness is a setting this scanner finds no row for"),
     ("  if (scaleDialog) {\n", "  if (sharpnessDialog) {\n    SharpnessDialog(prefs)\n  }\n  if (scaleDialog) {\n", "the settings are handed to something this scanner doesn't read"),
     ("      NetworkSettings(prefs, onInsignia)\n", "      networkSettings(prefs, onInsignia)\n", "the list has networkSettings, which this scanner doesn't read"),
-    ("language = it; languageDialog = false }", "language = it; languageDialog = false; restart() }", "language is a setting this scanner finds no row for"),
+    ("language = it; languageDialog = false }", "language = it; languageDialog = false; restart() }", "settings_language doesn't set a property of AppPrefs in a way this scanner reads"),
     # what the rows are under
     ("      Section(stringResource(R.string.settings_section_graphics))\n", "      if (hd) {\n        Section(stringResource(R.string.settings_section_graphics))\n      }\n", "Section where this can't tell which rows it is a heading for"),
     ("      ListItem(\n        headlineContent = { Text(stringResource(R.string.settings_aspect))", "      if (hd) {\n        Text(stringResource(R.string.settings_section_graphics))\n      }\n      ListItem(\n        headlineContent = { Text(stringResource(R.string.settings_aspect))", "Text where this can't tell which rows it is a heading for"),
+    ("Section(stringResource(R.string.settings_section_graphics))", "ListItem(headlineContent = { Text(stringResource(R.string.settings_section_graphics)) })", "ListItem where this can't tell which rows it is a heading for"),
     ("Section(stringResource(R.string.settings_section_graphics))", 'Section("Graphics")', 'a title that isn\'t one of the app\'s texts: "Graphics"'),
     ("Section(stringResource(R.string.settings_section_graphics))", "SectionHeader(stringResource(R.string.settings_section_graphics))", "the list has SectionHeader, which this scanner doesn't read"),
     ("      Section(stringResource(R.string.settings_section_graphics))\n", "", "settings_language's row comes after a part in another file, so what is above it isn't known"),
-    ("  SubScreen(title = ", "  Scaffold(title = ", "not one screen with a list"),
     ("/** The render scales", "@Composable\nfun Pacing() {\n  SwitchItem(title = stringResource(R.string.settings_uncap), onChange = { v = it; prefs.showHitches = it })\n}\n\n/** The render scales",
      "settings_uncap's row isn't in the screen's list, so what is above it isn't known"),
     ("if (BuildConfig.DEBUG) {", "if (BuildConfig.DEBUG && hitches) {", "what a debug build shows, told apart in a way this scanner doesn't read"),
@@ -544,7 +554,7 @@ UNCAP = "        onChange = { uncapped = it; prefs.uncapped = it },\n"
     ("internal val SCALES", "object Short {\n  fun scaleLabel(value: Int) = if (value == 1) stringResource(R.string.settings_scale) else \"${value}\"\n}\n\ninternal val SCALES", "scaleLabel isn't a function this scanner reads"),
 ])
 def test_a_settings_screen_that_changed_shape_is_a_scanner_problem(old, new, problem):
-    with pytest.raises(ScanError, match=rf"^{hakux.SCREEN}(:\d+)?: {re.escape(problem)}"):
+    with pytest.raises(ScanError, match=rf"^{hakux.SCREEN}:\d+: {re.escape(problem)}"):
         scan(replaced(hakux.SCREEN, old, new))
 
 
@@ -554,9 +564,9 @@ def test_a_choice_whose_row_only_a_debug_build_shows_is_as_if_it_had_none():
     assert keys["render_scale",] == Key(PREFS, ("render_scale",), "int", "1")
 
 
-@pytest.mark.parametrize("written", ["Resolution <b>scale</b>", "Resolution scale (%1$s)", "Resolution\\u00a0scale", "@string/settings_scale_native", '"Resolution scale"', "Resolution\n    scale"])
+@pytest.mark.parametrize("written", ["Resolution <b>scale</b>", "Resolution scale (%1$s)", "Resolution\\u00a0scale", "@string/settings_scale_native", 'The "resolution" scale', "Resolution\n    scale"])
 def test_a_text_the_app_doesnt_show_as_it_is_written_is_a_scanner_problem(written):
-    with pytest.raises(ScanError, match=rf"^{hakux.TEXTS}: settings_scale is a text this scanner doesn't read: "):
+    with pytest.raises(ScanError, match=rf"^{hakux.TEXTS}:10: settings_scale is a text this scanner doesn't read: "):
         scan(replaced(hakux.TEXTS, ">Resolution scale<", f">{written}<"))
 
 
@@ -571,6 +581,8 @@ def test_a_text_or_a_default_the_screen_doesnt_have_is_a_scanner_problem():
         scan(replaced(hakux.TEXTS, 'name="settings_scale"', 'name="settings_render_scale"'))
     with pytest.raises(ScanError, match=rf"^{hakux.SCREEN}:\d+: render_scale's default '5' isn't one of the values its row offers$"):
         scan(replaced(hakux.CORE, "DEFAULT_SCALE = 1", "DEFAULT_SCALE = 5"))
+    with pytest.raises(ScanError, match=rf"^{hakux.SCREEN}: not one screen with a list$"):
+        scan(replaced(hakux.SCREEN, "  SubScreen(title = ", "  Scaffold(title = "))
     with pytest.raises(ScanError, match=rf"^{hakux.SCREEN}: no setting this scanner reads$"):
         scan({hakux.SCREEN: 'SubScreen(title = stringResource(R.string.settings_title)) {\n  Section(stringResource(R.string.settings_section_display))\n}\n'})
 
@@ -579,7 +591,7 @@ def test_a_settings_screen_that_only_moved_things_around_still_scans():
     tidied = SCREEN_KT.replace("        checked = uncapped,\n" + UNCAP, "        // on by default\n" + UNCAP + "        checked = uncapped,\n")
     tidied = tidied.replace('listOf("auto", "4:3", "stretch")', 'listOf(\n  "auto",  // the game\'s\n  "4:3",\n  "stretch",\n)')
     display = "      Section(stringResource(R.string.settings_section_display))\n"
-    debug = '      if (BuildConfig.DEBUG) {\n        Section("Debug")\n        DebugPanel(raw)\n        SwitchItem(title = "Raw", onChange = { raw = it })\n      }\n'
+    debug = '      if (BuildConfig.DEBUG) {\n        Section("Debug")\n        DebugPanel(prefs)\n        SwitchItem(title = "Raw", onChange = { raw = it })\n      }\n'
     tidied = tidied.replace(display, display + debug)  # whatever only a debug build shows
     assert tidied.count("// ") == SCREEN_KT.count("// ") + 2 and "DebugPanel" in tidied and scan({hakux.SCREEN: tidied}).facts == scan().facts
 
```

`tests/test_scan_armsx2settings.py`:

```diff
diff --git a/tests/test_scan_armsx2settings.py b/tests/test_scan_armsx2settings.py
index c17abf8..0354f50 100644
--- a/tests/test_scan_armsx2settings.py
+++ b/tests/test_scan_armsx2settings.py
@@ -44,15 +44,20 @@ def test_every_setting_config_global_holds_with_what_the_renderer_tab_shows_of_i
         key("fxaa", "bool", "false", label="FXAA", menu_path=EFFECTS),
         key("overlayOpacity", "int", "100", label="Overlay opacity", menu_path=("Settings", "Renderer", "Overlay Artwork")),
         key("shaderChainEnabled", "bool", "false"),
+        key("stretchY", "int", "100"),
+        *(key(side, "int", "0") for side in ("cropLeft", "cropTop", "cropRight", "cropBottom")),
+        key("displayZoom", "int", "100"),
+        key("enableWideScreenPatches", "bool", "false"),
+        key("autoProgressiveScan", "bool", "false"),
     ]
 
 
 def test_a_key_is_where_it_is_saved_and_where_it_is_shown():
     where = {}
     scanned(where=where)
-    assert where[f"key {FILE} config.global/fxaa"] == f"{SETTINGS}:81, {TAB}:65"
-    assert where[f"key {FILE} config.global/renderer"] == f"{SETTINGS}:71, {BACKEND}:7"
-    assert where[f"key {FILE} config.global/shaderChainEnabled"] == f"{SETTINGS}:83" and len(where) == 14
+    assert where[f"key {FILE} config.global/fxaa"] == f"{SETTINGS}:86, {TAB}:65"
+    assert where[f"key {FILE} config.global/renderer"] == f"{SETTINGS}:76, {BACKEND}:7"
+    assert where[f"key {FILE} config.global/shaderChainEnabled"] == f"{SETTINGS}:88" and len(where) == 22
 
 
 FXAA = "s.graphics.copy(fxaa = it)"
@@ -61,11 +66,13 @@ PART = "            OverlayArtSection(s) { apply(it) }\n"
 
 @pytest.mark.parametrize("path, old, new, problem", [
     # how the settings are saved
-    (STORE, "s.toGlobalJson().toString()", "s.toSparseJson().toString()", "the settings aren't saved as toGlobalJson gives them, under config.global"),
-    (STORE, "MainActivityRuntime.prefs.edit", "gamePrefs.edit", "the settings aren't saved as toGlobalJson gives them, under config.global"),
-    (STORE, '"config.global"', '"config.v2"', "the settings aren't saved as toGlobalJson gives them, under config.global"),
-    (SETTINGS, '{ remove("dynamicPacing") }', "{ GAME_ONLY.forEach(::remove) }", "toGlobalJson isn't toJson with names taken out"),
-    (SETTINGS, "fun toJson(): JSONObject = JSONObject().apply {", "fun toJson(): JSONObject = toJson(false).apply {", "no fun toJson(): JSONObject = JSONObject().apply {"),
+    (STORE, "s.toGlobalJson().toString()", "s.toSparseJson().toString()", ": the settings aren't saved as toGlobalJson gives them, under config.global"),
+    (STORE, "MainActivityRuntime.prefs.edit", "gamePrefs.edit", ": the settings aren't saved as toGlobalJson gives them, under config.global"),
+    (STORE, '"config.global"', '"config.v2"', ": the settings aren't saved as toGlobalJson gives them, under config.global"),
+    (SETTINGS, '{ remove("dynamicPacing") }', '{ remove("dynamicPacing") }\n        .also { it.remove("fxaa") }', ": toGlobalJson isn't toJson with names taken out"),
+    (SETTINGS, "shaderChainParamsToJson(graphics.shaderChainParams))\n    }", 'shaderChainParamsToJson(graphics.shaderChainParams))\n    }.also { it.remove("fxaa") }', "toJson goes on after its braces, in a way this scanner doesn't read"),
+    (SETTINGS, '{ remove("dynamicPacing") }', "{ GAME_ONLY.forEach(::remove) }", ": toGlobalJson isn't toJson with names taken out"),
+    (SETTINGS, "fun toJson(): JSONObject = JSONObject().apply {", "fun toJson(): JSONObject = toJson(false).apply {", ": no fun toJson(): JSONObject = JSONObject().apply {"),
     (SETTINGS, '        put("fxaa", graphics.fxaa)\n', '        if (graphics.fxaa) put("fxaa", true)\n', "toJson saves something this scanner doesn't read"),
     (SETTINGS, '        put("fxaa", graphics.fxaa)\n', '        put(FXAA, graphics.fxaa)\n', "toJson saves something this scanner doesn't read"),
     (SETTINGS, '        put("fxaa", graphics.fxaa)\n', '        put("renderer", graphics.fxaa)\n', "renderer is saved twice"),
@@ -75,18 +82,18 @@ PART = "            OverlayArtSection(s) { apply(it) }\n"
     (SETTINGS, "deinterlaceMode: Int = 7", "deinterlaceMode: Int = 1 shl 3", "deinterlaceMode's default is given in a way this scanner doesn't read: 1 shl 3"),
     (SETTINGS, "= DisplaySettings()", "= DisplaySettings(showOverscan = true)", "gsSplitChoice is saved from display.gsSplitChoice, which this scanner doesn't read"),
     (SETTINGS, "val fxaa: Boolean = false", "val fxaa: Level = Level.Off", "fxaa is saved from graphics.fxaa, which this scanner doesn't read"),
-    (SETTINGS, 'put("localLinkRoomCode", ', 'put("localLinkCode", ', "no longer saves localLinkRoomCode, which the scanner keeps secret"),
+    (SETTINGS, 'put("localLinkRoomCode", ', 'put("localLinkCode", ', ": no longer saves localLinkRoomCode, which the scanner keeps secret"),
     (SETTINGS, "        // The picture's own.\n", '        put("shareToken", output.deinterlaceMode)\n', "shareToken is named like a secret, and the scanner doesn't say whether it is one"),
     (SCRUBBER, '"micDevice1"', '"netplayRoom", "micDevice1"', "the bug reports leave out \"netplayRoom\", and the scanner doesn't say whether it is a secret"),
-    (SCRUBBER, "= setOf(", "= PRIVATE + setOf(", "what the bug reports leave out isn't a list this scanner reads"),
+    (SCRUBBER, "= setOf(", "= PRIVATE + setOf(", ": what the bug reports leave out isn't a list this scanner reads"),
     # the tab, its sections and its parts
-    (HUB, "RendererTab(viewModel.settings)", "GraphicsTab(viewModel.settings)", "the Renderer tab is there 0 times, not once"),
-    (HUB, "SettingsSection(SettingsCategory.Graphics, ", "SettingsSection(SettingsCategory.Video, ", "the Renderer tab's title, in one list of tabs, is there 0 times, not once"),
-    (HUB, '    SettingsSection(SettingsCategory.Graphics, "tab.renderer", "b"),\n', '    SettingsGroup("tab.video", SettingsSection(SettingsCategory.Graphics, "tab.renderer", "b")),\n', "the Renderer tab's title, in one list of tabs, is there 0 times, not once"),
-    (ENGLISH, "BASE_EN + LSFG_EN", "BASE_EN + LSFG_EN + SHORT_EN", "the English texts aren't the map BASE_EN and LSFG_EN, so a label may be another"),
-    (ENGLISH, '"Overlay opacity",\n)', '"Overlay opacity",\n) + GRAPHICS_EN', "the English texts aren't the map BASE_EN and LSFG_EN, so a label may be another"),
-    (HUB, 'str("action.settings")', "settingsTitle()", "the settings' title is there 0 times, not once"),
-    (TAB, "fun RendererTab(", "fun RenderTab(", "no RendererTab"),
+    (HUB, "RendererTab(viewModel.settings)", "GraphicsTab(viewModel.settings)", ": the Renderer tab is there 0 times, not once"),
+    (HUB, "SettingsSection(SettingsCategory.Graphics, ", "SettingsSection(SettingsCategory.Video, ", ": the Renderer tab's title, in one list of tabs, is there 0 times, not once"),
+    (HUB, '    SettingsSection(SettingsCategory.Graphics, "tab.renderer", "b"),\n', '    SettingsGroup("tab.video", SettingsSection(SettingsCategory.Graphics, "tab.renderer", "b")),\n', ": the Renderer tab's title, in one list of tabs, is there 0 times, not once"),
+    (ENGLISH, "BASE_EN + LSFG_EN", "BASE_EN + LSFG_EN + SHORT_EN", ": the English texts aren't the map BASE_EN and LSFG_EN, so a label may be another"),
+    (ENGLISH, '"Overlay opacity",\n)', '"Overlay opacity",\n) + GRAPHICS_EN', ": the English texts aren't the map BASE_EN and LSFG_EN, so a label may be another"),
+    (HUB, 'str("action.settings")', "settingsTitle()", ": the settings' title is there 0 times, not once"),
+    (TAB, "fun RendererTab(", "fun RenderTab(", ": no RendererTab"),
     (TAB, 'CollapsibleSection(str("renderer.section.displayEffects"))', 'CollapsibleSection("displayEffects")', 'a label this scanner doesn\'t read: "displayEffects"'),
     (TAB, "            ToggleRow(\n", "            PostProcessRows(s)\n            ToggleRow(\n", "the Renderer tab shows PostProcessRows, which this scanner doesn't read"),
     (TAB, "            ToggleRow(\n", "            HdrCard(state)\n            ToggleRow(\n", "the Renderer tab shows HdrCard, which this scanner doesn't read"),
@@ -95,14 +102,19 @@ PART = "            OverlayArtSection(s) { apply(it) }\n"
     (TAB, "            ToggleRow(\n", "            Box(Modifier.toggleable(s.display.showOverscan) { save(s.withOverscan(it)) })\n            ToggleRow(\n", "the tab mentions showOverscan, and this scanner finds no row for showOverscan"),
     (BACKEND, "    if (settings", "    Box(Modifier.clickable { save(d.copy(\n        showOverscan = true,\n    )) })\n    if (settings", "the tab mentions showOverscan, and this scanner finds no row for showOverscan"),
     # a row
-    (TAB, PART, f"            if (s.graphics.fxaa && scope == SettingsScope.Game) {{\n{PART}            }}\n", "OverlayArtSection may not be there: it rests on s.graphics.fxaa && scope == SettingsScope.Game"),
+    (TAB, PART, f"            if (s.graphics.fxaa and tv) {{\n{PART}            }}\n", "OverlayArtSection may not be there: it rests on s.graphics.fxaa and tv"),
     (TAB, PART, f"            if (tv) {{\n                Spacer()\n            }} else {{\n{PART}            }}\n", "OverlayArtSection may not be there: it rests on tv"),
     (TAB, PART, f"            if (tv) {{\n                Spacer()\n            }} else if (s.graphics.fxaa) {{\n{PART}            }}\n", "OverlayArtSection may not be there: it rests on tv && s.graphics.fxaa"),
     (TAB, PART, f"            if (tv)\n                Spacer()\n            else\n{PART}", "OverlayArtSection may not be there: it rests on an else"),
+    (TAB, PART, f"            for (game in games)\n{PART}", "OverlayArtSection may not be there: it rests on game in games"),
+    (TAB, PART, f"            ShaderChainSection(on) {{\n{PART}            }}\n", "OverlayArtSection may not be there: it is in the { of line "),  # which may not show its block
+    (TAB, PART, f"            val fast = remember(s.graphics.fxaa) {{ GpuInfo.isAdreno }}\n            if (fast) {{\n{PART}            }}\n", "OverlayArtSection may not be there: it rests on fast"),
+    (TAB, 'str("renderer.section.displayEffects"))', 'str("renderer.section.displayEffects"), enabled = false)', "a section is given enabled, which this scanner doesn't read"),
     (TAB, PART, f"            LocalGame.current?.let {{ game ->\n{PART}            }}\n", "OverlayArtSection may not be there: it is in the { of line "),
-    (TAB, PART, f"            if (tv) return@CollapsibleSection\n{PART}", "OverlayArtSection may not be there: a return comes before it"),
-    (TAB, "        CollapsibleSection(str(\"renderer.section.displayEffects", "        if (tv) CollapsibleSection(str(\"renderer.section.displayEffects", "SegmentedRow may not be there: it rests on tv"),
-    (TAB, "apply: (Settings) -> Unit) {\n", "apply: (Settings) -> Unit) {\n    val game = LocalGame.current ?: return\n", "IntSliderRow may not be there: a return comes before it"),
+    (TAB, PART, f"            if (tv) return@CollapsibleSection\n{PART}", "OverlayArtSection may not be there: the return of line "),
+    (TAB, "        CollapsibleSection(str(\"renderer.section.displayEffects", "        if(tv) CollapsibleSection(str(\"renderer.section.displayEffects", "SegmentedRow may not be there: it rests on tv"),
+    (TAB, "apply: (Settings) -> Unit) {\n", "apply: (Settings) -> Unit) {\n    val game = LocalGame.current ?: return@OverlayArtSection\n", "IntSliderRow may not be there: the return of line "),
+    (BACKEND, "    val settings = state.value\n", "    val settings = state.value ?: return\n", "SegmentedRow may not be there: the return of line "),
     (TAB, 'field = "displayBilinear",\n', 'field = "displayBilinear",\n                hidden = setOf(1),\n', "displayBilinear's row is given hidden, which this scanner doesn't read"),
     (TAB, "                s.graphics.fxaa,\n", "                s.graphics.fxaa,\n                isAdreno,\n", "fxaa's row is given isAdreno, which this scanner doesn't read"),
     (TAB, 'field = "fxaa"', 'field = "smaa"', "a row whose setting isn't the one it names, smaa"),
@@ -131,7 +143,8 @@ PART = "            OverlayArtSection(s) { apply(it) }\n"
     (SETTINGS, 'val renderer: String = "vulkan"', 'val renderer: String = "metal"', "config.global/renderer's default 'metal' isn't one of the values its row offers"),
 ])
 def test_settings_or_a_tab_that_changed_shape_are_a_scanner_problem(path, old, new, problem):
-    with pytest.raises(ScanError, match=rf"^{re.escape(armsx2settings.PKG)}[\w/]+\.kt(:\d+)?: {re.escape(problem)}"):
+    line = "" if problem.startswith(": ") else r":\d+: "  # the file alone, where there is no line to name
+    with pytest.raises(ScanError, match=rf"^{re.escape(armsx2settings.PKG)}[\w/]+\.kt{line}{re.escape(problem)}"):
         scanned(path, old, new)
 
 
@@ -140,6 +153,8 @@ def test_settings_or_a_tab_that_changed_shape_are_a_scanner_problem(path, old, n
     (TAB, "                label = str(\"renderer.displayMode.label\"),\n                // A new shape goes last.\n", "                // A new shape goes last, here and in the menu's copy.\n                label = str(\"renderer.displayMode.label\"),\n"),
     (SETTINGS, 'renderer: String = "vulkan"', "renderer: String = Settings.RENDERER_VULKAN"),
     (TAB, PART, f"            val smooth = s.graphics.displayBilinear != 0\n            if (smooth || s.graphics.fxaa) {{\n{PART}            }}\n"),  # while another setting is on
+    (TAB, "    fun apply(updated: Settings) = InGameOverlay.saveSettings(updated)\n", "    fun apply(updated: Settings) {\n        if (updated == s) return\n        InGameOverlay.saveSettings(updated)\n    }\n"),  # which leaves only that
+    (TAB, "            com.armsx2.ui.common.ShaderChainSection(\n", "            if (tv) return@CollapsibleSection\n            Text(\"Press B to return\")\n            com.armsx2.ui.common.ShaderChainSection(\n"),  # and this only its section
     (TAB, "            SettingsDivider()\n", "            /* SegmentedRow(label = old) */\n            SettingsDivider()\n"),
     (HUB, 'SettingsSection(SettingsCategory.General, "tab.app", "a"),\n', ""),
     (BACKEND, "@Composable\nfun RendererBackendSection(", "private fun OverlayArtSection() {\n}\n\n@Composable\nfun RendererBackendSection("),  # the tab has its own
```

`tests/armsx2_tree.py`:

```diff
diff --git a/tests/armsx2_tree.py b/tests/armsx2_tree.py
index 7217a4f..e166893 100644
--- a/tests/armsx2_tree.py
+++ b/tests/armsx2_tree.py
@@ -26,10 +26,15 @@ data class DisplaySettings(
 data class OutputSettings(
     /** 0 Stretch, 1 Auto, 2 4:3: saved by number, so never renumber. */
     val aspectRatio: Int = 1,
+    val autoProgressiveScan: Boolean = false,
+    val cropLeft: Int = 0, val cropTop: Int = 0, val cropRight: Int = 0, val cropBottom: Int = 0,
+    val displayZoom: Int = 100,
     val customAspectRatio: Float = 16f / 9f,
     val deinterlaceMode: Int = 7,
+    val enableWideScreenPatches: Boolean = false,
     val framerateNtsc: Float = 59.94f,
     val renderer: String = "vulkan",
+    val stretchY: Int = 100,
     val upscaleFloat: Float = 1.0f,
 )
 
@@ -85,6 +90,15 @@ data class Settings(
         put("fxaa", graphics.fxaa)
         put("overlayOpacity", graphics.overlayOpacity)
         put("shaderChainEnabled", graphics.shaderChainEnabled)
+        // What the 1x size was read at, besides.
+        put("stretchY", output.stretchY)
+        put("cropLeft", output.cropLeft)
+        put("cropTop", output.cropTop)
+        put("cropRight", output.cropRight)
+        put("cropBottom", output.cropBottom)
+        put("displayZoom", output.displayZoom)
+        put("enableWideScreenPatches", output.enableWideScreenPatches)
+        put("autoProgressiveScan", output.autoProgressiveScan)
         put("shaderChainParams", shaderChainParamsToJson(graphics.shaderChainParams))
     }
 
```

`tests/test_scan_armsx2.py`:

```diff
diff --git a/tests/test_scan_armsx2.py b/tests/test_scan_armsx2.py
index ec4b8dd..328ebd0 100644
--- a/tests/test_scan_armsx2.py
+++ b/tests/test_scan_armsx2.py
@@ -200,7 +200,7 @@ def test_a_games_1x_size_is_the_consoles_ntsc_mode():
     scan = scanned()
     assert scan.facts.native == Native((640, 448), 1.333)
     assert scan.where["native"] == f"{VIDEO}:2, {VIDEO}:1, {RENDERER}:9"
-    with pytest.raises(ScanError, match="^the 1x size is the one with config.global/showOverscan at false, and its default is true now: "):
+    with pytest.raises(ScanError, match=rf"^{CONFIG}:\d+: the 1x size is the one with config.global/showOverscan at false, and its default is true now: "):
         scanned(**edited(CONFIG, "val showOverscan: Boolean = false", "val showOverscan: Boolean = true"))
     with pytest.raises(ScanError, match=rf"^{RENDERER}: .*, which native width rests on, matches nothing"):
         scanned(**edited(RENDERER, "(resolution.y) * GetUpscaleMultiplier()", "(resolution.y) * GetOutputScale()"))
@@ -306,7 +306,8 @@ def test_newest_is_the_packs_github_pick(tmp_path):
     assert list((tmp_path / "packs").rglob("*.json")) and not (tmp_path.parent / "cache").exists()  # the pack is kept where it was told
 
 
-# Every piece of the source a fact rests on, one per line. Each is commented out in turn, which must stop the scan.
+# Every piece of the source a fact rests on, but for the 1x size, one per line. Each is commented out in turn, which must stop
+# the scan.
 PINNED = [
     (MAPPINGS, 'private const val MOD_SUFFIX = ".mod"'),
     (MAPPINGS, "MainActivityRuntime.prefs.getInt(h.prefKey, KeyEvent.KEYCODE_UNKNOWN)"),
```

- [x] **Step 2: Run them to see them fail**

Run:

```bash
uv run pytest -q tests/test_appdata.py tests/test_scan_kotlin.py tests/test_scan_hakux.py tests/test_scan_armsx2.py tests/test_scan_armsx2settings.py
```

Expected: 30 failed, 420 passed.

- [x] **Step 3: The scanners**

`src/reap/scan/apps/kotlin.py`:

```diff
diff --git a/src/reap/scan/apps/kotlin.py b/src/reap/scan/apps/kotlin.py
index 8b78e44..2d8987d 100644
--- a/src/reap/scan/apps/kotlin.py
+++ b/src/reap/scan/apps/kotlin.py
@@ -29,9 +29,10 @@ _BLOCK = re.compile(r"\s*\{")
 _GOES_ON = re.compile(r"\s*(?:\.|\?[.:])")  # how a line starts that goes on with the one above it
 _DECLARED = re.compile(r"\bfun\s+(?:<[^<>]*>\s+)?$")  # what comes before a name that is being declared, not called
 _TYPE = re.compile(r"(?:\b(?:class|object|interface)\s|(?<!\?):)\s*$")  # and before one whose braces are its body
-_TYPES = r"(?:<(?:->|[^<>{}]|<(?:->|[^<>{}])*>)*>)?"  # the types a call is given: `Card<List<(Mode) -> Unit>>(…)`
+_ALONE = re.compile(r" ?\{")  # the braces of a call that has nothing before them
+_IN_TYPES = re.compile(r"->|[<>()]|[^\w\s.,?*:@]")  # an arrow, a bracket, or what no type holds
 _FUNCTION = re.compile(r"^(?:(?:private|internal|public|inline) )*fun (?:<[^<>]*> )?(?:\w+\.)?(\w+)\(", re.MULTILINE)
-_ANY_FUNCTION = re.compile(r"^(?:\S.*? )?fun (?:<.*?> )?(?:[^\n(]*?\.)?(\w+)\(", re.MULTILINE)  # however it is declared
+_ANY_FUNCTION = re.compile(r"^[ \t]*(?:\S.*? )?fun (?:<[^{}]*?> )?(?:[^\n(]*?\.)?(\w+)\(", re.MULTILINE)  # however, and wherever
 
 
 def line(text: str, index: int) -> int:
@@ -127,6 +128,22 @@ def split(text: str, path: str) -> list[str]:
     return [part for part in (part.strip() for part in [*parts, text[done:]]) if part]
 
 
+def _types_end(text: str, start: int) -> int:
+    """The index after the types a call is given (`<List<(Mode) -> Unit>>`), which start at `start`; `start` where there are
+    none, or the < only compares."""
+    opened = ""
+    for token in _IN_TYPES.finditer(text, start) if text.startswith("<", start) else ():
+        if token[0] in ("<", "("):
+            opened += token[0]
+        elif token[0] != "->":
+            if opened[-1:] + token[0] not in ("<>", "()"):
+                break
+            opened = opened[:-1]
+            if not opened:
+                return token.end()
+    return start
+
+
 @dataclass(frozen=True)
 class Call:
     """A call: its function's name without the package, where it starts and ends, its arguments as they are written, and
@@ -148,13 +165,16 @@ def calls(text: str, names: str, path: str, start: int = 0, end: int | None = No
     """Every call between two indices of a function whose name `names`, a regex, matches, in order, one inside another's
     arguments or block too, and one with a block alone (`Column { … }`)."""
     found = []
-    call = re.compile(rf"(?<![\w.])(?:\w+\.)*(?P<name>{names}){_TYPES}(?P<opened>\(|(?= ?\{{))")
-    for match in call.finditer(text, start, len(text) if end is None else end):
-        if (_DECLARED if match["opened"] else _TYPE).search(text[max(0, match.start() - 100) : match.start()]):
+    for match in re.compile(rf"(?<![\w.])(?:\w+\.)*(?P<name>{names})(?=[<( {{])").finditer(text, start, len(text) if end is None else end):
+        at = _types_end(text, match.end())
+        bracket = text.startswith("(", at)
+        if not bracket and not _ALONE.match(text, at):
             continue
-        after = close(text, match.end() - 1, path) if match["opened"] else match.end()
+        if (_DECLARED if bracket else _TYPE).search(text[max(0, match.start() - 100) : match.start()]):
+            continue
+        after = close(text, at, path) if bracket else at
         positional, named = [], {}
-        for part in split(text[match.end() : after - 1], path):
+        for part in split(text[at + 1 : after - 1], path):
             given = _NAMED.match(part)
             if given:
                 named[given[1]] = part[given.end() :]
@@ -167,7 +187,8 @@ def calls(text: str, names: str, path: str, start: int = 0, end: int | None = No
 
 def functions(text: str, path: str) -> dict[str, tuple[int, int]]:
     """Each function declared at the left margin that returns nothing and has a body in braces, by name: where the braces
-    start and end. A name declared twice, however it is, is left out, since this can't tell which one a call means."""
+    start and end. A name the file declares twice, inside another function or a class too, is left out: this can't tell which
+    one a call means."""
     declared_as, found = Counter(_ANY_FUNCTION.findall(text)), {}
     for match in _FUNCTION.finditer(text):
         body = _BLOCK.match(text, close(text, match.end() - 1, path))
```

`src/reap/scan/apps/hakux.py`:

```diff
diff --git a/src/reap/scan/apps/hakux.py b/src/reap/scan/apps/hakux.py
index fbee978..34667c1 100644
--- a/src/reap/scan/apps/hakux.py
+++ b/src/reap/scan/apps/hakux.py
@@ -71,19 +71,20 @@ SPEC = Spec(
 )
 BEYOND = SPEC.beyond
 
-# What the settings screen has that this doesn't read, each with why: a choice by the name of its title, which keeps its
-# label where it sets a property; a property of AppPrefs the screen sets some other way; a part of the screen in a file of
-# its own, by its function.
+# What the settings screen has that this doesn't read, each with why: a choice by the name of its title; a property of
+# AppPrefs the screen sets some other way; a part of the screen in a file of its own, by its function.
 LEFT = {
-    "settings_language": "its labels: each language in its own words, from a map, and one the app builds as it runs",
     "settings_clock": "the console's clock, a time you pick",
     "settings_theme": "set through AppTheme, not AppPrefs",
     "clockOffset": "the clock again, as an offset from the phone's time",
     "gamesFolders": "the folders you pick",
     "NetworkSettings": "the network's mode and addresses",
 }
+# A choice whose values this doesn't read, by the name of its title, each with why. Its key has the label.
+NO_VALUES = {"settings_language": "each language is in its own words, from a map, and one is built as the app runs"}
 # What the screen's list is made of: the parts this reads, and those that show no setting. Another stops the scan: it might
-# show one, or be a heading for the rows after it.
+# show one, or be a heading for the rows after it. One with a lower-case name does so only where it is straight in the list,
+# since inside another part it may be any function's call.
 PARTS = frozenset({"ActionItem", "Column", "DeleteButton", "Hint", "ListItem", "Section", "SwitchItem", "Text"})
 
 # Each place's facts: (file, line, what it shows). Each is a whole line of the source, not a part of one, so a line that
@@ -106,13 +107,16 @@ INPUT_LINES = ((CONTROLLERS, "XInput.A to key(KeyEvent.KEYCODE_BUTTON_A),", "the
 # A game's picture, which the resolution scale multiplies: 480 lines, 640 wide, in its own shape. With 720p or 1080i on, some
 # games draw those; some draw 720 wide, and a 50 Hz game may draw 576 lines.
 _HEIGHT = (DISPLAY, r"^            \*h = k_w\[i\] == 1920 \? 1080 : k_w\[i\] == 1280 \? 720 : sd_height\(cur, hz\);$")
+_KEPT = (DISPLAY, r"^    if \(cur == 480 \|\| cur == 576\) \{\n        return cur;$")  # a game that draws either; any other gets one
 _SCALED = (DEVICE, r"^    hle_disp_init\(c->disp_w \* scale, c->disp_h \* scale\);$")
 FRAME = Frame(
     Read(DISPLAY, r"^    static const uint32_t k_w\[\] = \{ (\d+), 720, 1280, 1920 \};$", ((DISPLAY, r"^            \*w = k_w\[i\];$"), _SCALED)),
-    Read(DISPLAY, r"^    return hz == 50 \? 576 : (\d+);$", (_HEIGHT, _SCALED)),
+    Read(DISPLAY, r"^    return hz == 50 \? 576 : (\d+);$", (_KEPT, _HEIGHT, _SCALED)),
     Stated(640 / 480, (
         (PRESENT, r"^    float fa = \(float\)fw / \(float\)fh;$"),
         (PRESENT, r"^        if \(g_widescreen && fa < 1\.6f\) \{$"),
+        (DISPLAY, r"^    static const uint32_t k_w\[\] = \{ 640, "),
+        (DISPLAY, r"^    return hz == 50 \? 576 : 480;$"),
     )),
 )
 FRAME_AT = {("aspect_ratio",): "auto", ("video_screen_format",): "normal", ("video_720p",): "false", ("video_1080i",): "false"}
@@ -124,8 +128,9 @@ _PROPERTY = re.compile(
     re.MULTILINE,
 )
 _TITLE = re.compile(r"stringResource\(R\.string\.(\w+)\)")
-# An escape, quotes, another text's name, a place for a value, or a line break or a run of spaces, which Android shows as one.
-_NOT_PLAIN = re.compile(r'\\|^["@]|"$|%(?:\d+\$)?[sd]|\s\s|[^\S ]')
+# An escape, a quote, another text's name, a place for a value, or a line break or a run of spaces: Android shows none of
+# them as it is written.
+_NOT_PLAIN = re.compile(r'\\|"|^@|%(?:\d+\$)?[sd]|\s\s|[^\S ]')
 _HEADLINE = re.compile(r"\{ Text\(stringResource\(R\.string\.(\w+)\)\) \}")
 _SWITCHED = re.compile(r"\{ \w+ = it; prefs\.(\w+) = it \}")
 _PICKED = re.compile(r"\{ \w+ = it; prefs\.(\w+) = it; (\w+) = false \}")  # and the dialog it closes
@@ -177,7 +182,7 @@ def scan(tree: Tree) -> Scan:
     for name, lines in (("roms", ROMS_LINES), ("saves", SAVES_LINES), ("states", STATES_LINES)):
         where[place_item(name)] = shown(read, lines)
     where["input"] = shown(read, INPUT_LINES)
-    at_defaults(keys, FRAME_AT)
+    at_defaults(keys, FRAME_AT, where)
     native, where["native"] = read_native(tree, FRAME)
     return Scan(Facts(build_, version, places, Input("by_keycode", None), tuple(keys), native=native), where)
 
@@ -191,9 +196,9 @@ class _Screen:
     It is one list, in order, so what is above a row is the screen's title and the last heading before it. A switch and a
     choice each set a property of AppPrefs, whose getter and setter name the key. A choice is a dialog, and its place in
     the list is that of the row that opens it. What only a debug build shows is passed over. A row outside the list is a
-    scanner problem, and so is a part of the list that isn't in PARTS, and any setting this file so much as mentions (every
-    one it can change shows its value first) that no row read here sets, unless LEFT names it. A row that has left the
-    screen is none: its key has no label then."""
+    scanner problem, and so is a part of the list that isn't in PARTS, and any property of AppPrefs this file so much as
+    mentions that no row read here sets, unless LEFT names it. Two things go by without one: a row that has left the
+    screen, and a setting in a class of its own, as the theme is. Their keys have no label."""
 
     def __init__(self, read: android.Reader) -> None:
         self.text = kotlin.code(read(SCREEN), SCREEN)
@@ -211,12 +216,15 @@ class _Screen:
         self.debug = self._debug_only()
         self.headings: list[tuple[int, str | None]] = []  # None: a part in another file, which may have headings of its own
         parts = [call for call in kotlin.calls(self.text, r"\w+", SCREEN, *self.list) if not _inside(call.start, self.debug)]
-        margin = min((self._column(call) for call in parts if call.name == "Section"), default=0)
+        self.margin = min((self._column(call.start) for call in parts if call.name == "Section"), default=0)
         in_rows = [(call.start + 1, call.end) for call in parts if call.name in PARTS - {"Column", "Text"}]
         for call in parts:
-            straight = self._column(call) == margin
-            if call.name in {"Section", *LEFT} and not straight or call.name == "Text" and not _inside(call.start, in_rows):
-                # A heading in an `if` is there for some rows and not others, and a Text in no row could be a heading.
+            straight = self._column(call.start) == self.margin
+            loose = call.name == "Text" and not _inside(call.start, in_rows)
+            idle = call.name == "ListItem" and "clickable" not in call.named.get("modifier", "")
+            if call.name in {"Section", *LEFT} and not straight or loose or idle:
+                # A heading in an `if` is there for some rows and not others. A Text in no row, or a row with nothing to
+                # tap, could be a heading.
                 raise ScanError(f"{self._at(call.start)}: {call.name} where this can't tell which rows it is a heading for")
             if call.name == "Section" or call.name in LEFT:
                 self.headings.append((call.start, self._title(call) if call.name == "Section" else None))
@@ -227,36 +235,38 @@ class _Screen:
     def rows(self) -> dict[str, Row]:
         """The row of each key the screen shows."""
         rows: dict[str, Row] = {}
-        mentioned = [(found.start(), found[1]) for found in _MENTIONED.finditer(self.text.replace(_OURS, " " * len(_OURS)))]
-        known = {*LEFT, *(name for start, name in mentioned if _inside(start, self.debug))}
+        known = {*LEFT}
         for call in kotlin.calls(self.text, "SwitchItem|ChoiceDialog", SCREEN):
-            if _inside(call.start, self.debug):
-                continue
-            at, title = self._at(call.start), self._name(call.argument("title", 0), call.start)
             choice = call.name == "ChoiceDialog"
             sets = _PICKED.fullmatch(call.named.get("onPick", "")) if choice else _SWITCHED.fullmatch(call.named.get("onChange", ""))
+            if sets:
+                known.add(sets[1])
+            if _inside(call.start, self.debug):
+                continue
+            at, title = self._at(call.start), self._name(call.argument("title", 0), call.start)
             if sets is None and title in LEFT:
                 continue
             key = self.keys.get(sets[1]) if sets else None
             if sets is None or key is None:
                 raise ScanError(f"{at}: {title} doesn't set a property of AppPrefs in a way this scanner reads")
-            known.add(sets[1])
             start = self._opener(sets[2], title, at) if choice else call.start
             if _inside(start, self.debug):  # a choice whose row is in such a block, and its dialog outside it
                 continue
             if not _inside(start, [self.list]):
                 raise ScanError(f"{self._at(start)}: {title}'s row isn't in the screen's list, so what is above it isn't known")
+            if self._column(start) != self.margin:
+                raise ScanError(f"{self._at(start)}: {title}'s row isn't straight in the list, so it may only be there on some condition")
             if key in rows:
                 raise ScanError(f"{self._at(start)}: {title} is the second row for {key}, after {rows[key].at}")
             above = [heading for index, heading in self.headings if index < start]
             if above[-1:] == [None]:
                 raise ScanError(f"{self._at(start)}: {title}'s row comes after a part in another file, so what is above it isn't known")
-            values = self._values(call, at) if choice and title not in LEFT else None
+            values = self._values(call, at) if choice and title not in NO_VALUES else None
             rows[key] = Row(self._text(title), (self.title, *above[-1:]), values, self._at(start))
-        for start, name in mentioned:
-            if name not in known and not _inside(start, self.left):
-                what = f"{name} is a setting this scanner finds no row for" if name else "the settings are handed to something this scanner doesn't read"
-                raise ScanError(f"{self._at(start)}: {what}")
+        for found in _MENTIONED.finditer(self.text.replace(_OURS, " " * len(_OURS))):
+            if found[1] not in known and not _inside(found.start(), self.left + self.debug):
+                what = f"{found[1]} is a setting this scanner finds no row for" if found[1] else "the settings are handed to something this scanner doesn't read"
+                raise ScanError(f"{self._at(found.start())}: {what}")
         if not rows:
             raise ScanError(f"{SCREEN}: no setting this scanner reads")
         return rows
@@ -264,8 +274,8 @@ class _Screen:
     def _at(self, index: int) -> str:
         return f"{SCREEN}:{kotlin.line(self.text, index)}"
 
-    def _column(self, call: kotlin.Call) -> int:
-        return call.start - self.text.rfind("\n", 0, call.start) - 1
+    def _column(self, index: int) -> int:
+        return index - self.text.rfind("\n", 0, index) - 1
 
     def _name(self, expression: str, index: int) -> str:
         """The name of the app's text a title is."""
@@ -276,8 +286,10 @@ class _Screen:
 
     def _text(self, name: str) -> str:
         text = self.texts.string(f"@string/{name}", SCREEN)
-        if _NOT_PLAIN.search(text) or not re.search(rf'<string [^<>]*\bname="{name}"[^<>]*>[^<]*</string>', self.xml):
-            raise ScanError(f"{TEXTS}: {name} is a text this scanner doesn't read: {text}")
+        written = re.search(rf'<string [^<>]*\bname="{name}"[^<>]*>([^<]*</string>)?', self.xml)
+        if _NOT_PLAIN.search(text) or written is None or written[1] is None:
+            at = f"{TEXTS}:{kotlin.line(self.xml, written.start())}" if written else TEXTS
+            raise ScanError(f"{at}: {name} is a text this scanner doesn't read: {text}")
         return text
 
     def _title(self, call: kotlin.Call) -> str:
```

`src/reap/scan/apps/armsx2settings.py`:

```diff
diff --git a/src/reap/scan/apps/armsx2settings.py b/src/reap/scan/apps/armsx2settings.py
index d11122f..6bbb67e 100644
--- a/src/reap/scan/apps/armsx2settings.py
+++ b/src/reap/scan/apps/armsx2settings.py
@@ -9,9 +9,9 @@ preferences, under `config.global`, and what its Renderer tab shows of them.
 - bugreport/Scrubber.kt: the settings the app leaves out of its bug reports, where a new secret would be.
 
 A setting on another tab has its type and default and nothing more, since only this tab is read. A property saved or a row
-shown in a way these can't follow is a ScanError naming the file and the line. So is a setting the tab so much as mentions
-with no row for it, and a row that may not be there, but for other settings. LEFT names what is passed over, with the
-reason."""
+shown in a way these can't follow is a ScanError naming the file, and the line where there is one. So is a setting the tab
+so much as mentions with no row for it, and a row that may not be there, but for other settings. LEFT names what is passed
+over, with the reason."""
 
 from __future__ import annotations
 
@@ -57,7 +57,7 @@ LEFT = {
     "ShaderManagerSection": "getting shader packs, which sets nothing",
 }
 ROWS = frozenset({"ToggleRow", "IntSliderRow", "SegmentedRow", "SegmentedGridRow"})  # the app's widgets for a setting
-# What the tab gives them by name. Another might hide a value, or the row.
+# What the tab gives them by name.
 ARGUMENTS = frozenset({
     "columns", "description", "field", "label", "max", "min", "onChange", "onReset", "options", "selectedIndex", "value",
     "valueFormatter",
@@ -83,16 +83,18 @@ _PROPERTY = re.compile(r"val (\w+): (.+?)\s*=\s*(.+)", re.DOTALL)
 _ENGLISH = re.compile(r"^val EN: Map<String, String> = BASE_EN \+ LSFG_EN$", re.MULTILINE)  # the second is frame generation's
 _TABS = r"(?:\s*SettingsSection\([^()]*\),?)*"  # one flat list of tabs: a group in it would be a title above them
 _TO_JSON = "fun toJson(): JSONObject = JSONObject().apply {"
-_LESS = re.compile(r'\bfun toGlobalJson\(\): JSONObject = toJson\(\)\.apply \{ ((?:remove\("\w+"\)(?:; )?)+) \}')
+_LESS = re.compile(r'\bfun toGlobalJson\(\): JSONObject = toJson\(\)\.apply \{ ((?:remove\("\w+"\)(?:; )?)+) \}(?!\s*[.?])')
 _HELD = re.compile(r"(\w+(?:\.\w+)+)(?:\.toDouble\(\))?")
 _ENTRY = re.compile(r'"([\w.]+)" to\s+(.+)', re.DOTALL)
 _NAMED = re.compile(r'str\("([\w.]+)"\)')
 _PRESETS = re.compile(r'(\w+)\.map \{ it\.label \}(?: \+ str\("[\w.]+"\))?')  # and a choice with no value of its own
 _PRESET = re.compile(r'\w+\((-?\d+(?:\.\d+)?f), ("[^"]*")\)')
-_IF = re.compile(r"\bif \(")
+_IF = re.compile(r"\b(?:if|for|while) ?\(")
 _ELSE = re.compile(r"\s*\belse\s+")
 _SPACE = re.compile(r"\s*")
-_RETURN = re.compile(r"\breturn\b(?:@(\w+))?")  # and what it leaves, where that isn't the function
+_RETURN = re.compile(r"(?:^|[{};)]|\?:|->|\belse)[ \t]*(return)\b(?:@(\w+))?", re.MULTILINE)  # and what it leaves by name
+_INNER = re.compile(r"\bfun \w+\(")  # a function declared inside another, which a return in it leaves
+_BODY = re.compile(r"(?:: [^={\n]+)?\s*\{")
 
 
 @dataclass(frozen=True)
@@ -120,7 +122,8 @@ def keys(read: Callable[[str], str], file: str, where: dict[str, str]) -> list[K
     if withheld is None:
         raise ScanError(f"{SCRUBBER}: what the bug reports leave out isn't a list this scanner reads")
     if unknown := {*withheld} - {f'"{name}"' for name in SECRETS | NOT_SECRET}:
-        raise ScanError(f"{SCRUBBER}: the bug reports leave out {', '.join(sorted(unknown))}, and the scanner doesn't say whether it is a secret")
+        line = kotlin.line(texts[SCRUBBER], texts[SCRUBBER].index("val DROPPED_SETTINGS"))
+        raise ScanError(f"{SCRUBBER}:{line}: the bug reports leave out {', '.join(sorted(unknown))}, and the scanner doesn't say whether it is a secret")
     rows = _Tab(texts, settings).rows()
     found = []
     for name, setting in settings.items():
@@ -174,6 +177,8 @@ def _saved(text: str) -> Iterator[tuple[str, str, str]]:
         raise ScanError(f"{SETTINGS}: no {_TO_JSON}")
     at = start + len(_TO_JSON)
     end = kotlin.close(text, at - 1, SETTINGS) - 1
+    if re.compile(r"\s*[.?]").match(text, end + 1):
+        raise ScanError(f"{SETTINGS}:{kotlin.line(text, end)}: toJson goes on after its braces, in a way this scanner doesn't read")
     while at < end:
         if text[at].isspace():
             at += 1
@@ -260,6 +265,7 @@ class _Tab:
             titles = above + tuple(title for first, last, title in sections if first < call.start < last)
             rows = len(self.found)
             if call.name == "CollapsibleSection" and call.block:
+                self._given(call, frozenset({"title", "initiallyExpanded"}), 1, "a section", at)
                 sections.append((*call.block, self._label(call.argument("title", 0), at)))
             elif any(call.name in of for of in self.functions.values()):
                 self._walk(call.name, path, titles)
@@ -269,12 +275,12 @@ class _Tab:
                 self.left.append((path, call.start, call.end))
             elif call.name not in PLAIN:
                 raise ScanError(f"{at}: the Renderer tab shows {call.name}, which this scanner doesn't read")
-            if len(self.found) > rows and (doubt := self._doubt(call, calls, asked, path, start)):
+            if len(self.found) > rows and (doubt := self._doubt(call, calls, asked, path, function)):
                 raise ScanError(f"{at}: {call.name} may not be there: {doubt}")
 
     def _asked(self, path: str, start: int, end: int) -> dict[int, str]:
-        """What has to be so for what stands in each `if` of a function, or in its `else`: the condition, by where the braces
-        open or, where there are none, where the one thing in it starts."""
+        """What has to be so for what stands in each `if` or loop of a function, or in an `else`: the condition, by where the
+        braces open or, where there are none, where the one thing in it starts."""
         text = self.texts[path]
         asked = {found.end(): "an else" for found in _ELSE.finditer(text, start, end)}  # of an `if` without braces
         for found in _IF.finditer(text, start, end):
@@ -286,12 +292,13 @@ class _Tab:
                 asked[other.end()] = asked[then]
         return asked
 
-    def _doubt(self, call: kotlin.Call, calls: list[kotlin.Call], asked: dict[int, str], path: str, start: int) -> str | None:
-        """Why a row, or a part of the tab with one, may not be there. It may stand in its function, in other parts and in an
-        `if` about a setting, and in nothing else; and nothing before it may leave any of them. What shows while another
-        setting is on counts as shown. What only a game's own settings show, or a debug build, may never be there."""
-        text = self.texts[path]
-        blocks = {part.block[0]: part for part in calls if part.block and part.name[0].isupper()}
+    def _doubt(self, call: kotlin.Call, calls: list[kotlin.Call], asked: dict[int, str], path: str, function: str) -> str | None:
+        """Why a row, or a part of the tab with one, may not be there. It may stand in its function, in a section, in the parts
+        the tab is drawn with (PLAIN) and in an `if` about a setting, and in nothing else; and nothing before it may leave any
+        of them. What shows while another setting is on counts as shown. What only a game's own settings show, or a debug
+        build, may never be there."""
+        text, (start, _end) = self.texts[path], self.functions[path][function]
+        blocks = {part.block[0]: part for part in calls if part.block and part.name in {"CollapsibleSection", *PLAIN}}
         opened = kotlin.around(text, call.start, path, start + 1)
         parts = [blocks[index] for index in opened if index in blocks]
         for index in [index for index in opened if index not in blocks] + [part.start for part in (*parts, call)]:
@@ -299,15 +306,23 @@ class _Tab:
                 return f"it rests on {asked[index]}"
             if index not in asked and text[index] in "([{":
                 return f"it is in the {text[index]} of line {kotlin.line(text, index)}, which this scanner doesn't read"
-        left = {*_RETURN.findall(text, start, call.start)}
-        return "a return comes before it" if left & {"", *(part.name for part in parts)} else None
+        inner = [(found.start(), kotlin.close(text, body.end() - 1, path)) for found in _INNER.finditer(text, start, call.start)
+                 if (body := _BODY.match(text, kotlin.close(text, found.end() - 1, path)))]
+        for found in _RETURN.finditer(text, start, call.start):
+            index, left = found.start(1), found[2] or function
+            whole = left == function and not any(first < index < last for first, last in inner)
+            if whole or any(left == part.name and part.block[0] < index for part in parts):
+                return f"the return of line {kotlin.line(text, index)} may come before it"
+        return None
 
     def _about_settings(self, condition: str, path: str, seen: frozenset[str]) -> bool:
         """Whether each part of a condition names a setting (`graphics.fxaa`), itself or through a `val`."""
+        if condition.startswith("remember("):  # a `val`, whose keys only say when to work it out again
+            condition = condition[kotlin.close(condition, len("remember"), path) :]
         return all(
             self.held & {*re.findall(r"(?=\b(\w+\.\w+))", part)}
             or any(self._about_settings(kotlin.declared(self.texts[path], name, path), path, seen | {name}) for name in {*re.findall(r"(?<![\w.])[a-z]\w*", part)} - seen)
-            for part in re.split(r"&&|\|\|", condition)
+            for part in re.split(r"&&|\|\||\band\b|\bor\b", condition)
         )
 
     def _row(self, call: kotlin.Call, path: str, titles: tuple[str, ...], at: str) -> None:
@@ -319,8 +334,7 @@ class _Tab:
         change = rf"\b{setting.holder}\.copy\({setting.name} = " if setting else ""
         if setting is None or not re.search(change, written):
             raise ScanError(f"{at}: a row whose setting isn't the one it names, {name or 'none'}")
-        if more := {*call.named} - ARGUMENTS | {*filter(None, call.positional[2:])}:  # a switch has two by their place
-            raise ScanError(f"{at}: {name}'s row is given {', '.join(sorted(more))}, which this scanner doesn't read")
+        self._given(call, ARGUMENTS, 2, f"{name}'s row", at)  # a switch has two by their place
         label = call.argument("label", 0)
         named = _NAMED.fullmatch(label)
         left = named is not None and named[1] in LEFT
@@ -335,11 +349,17 @@ class _Tab:
         values = self._values(call, path, setting, written, at) if call.name.startswith("Segmented") and not left else None
         self.found[name] = Row(self._label(label, at), titles, values, at)
 
+    def _given(self, call: kotlin.Call, known: frozenset[str], places: int, what: str, at: str) -> None:
+        """Refuse an argument that isn't known: it might hide a value, or all that is in the call."""
+        if more := {*call.named} - known | {*filter(None, call.positional[places:])}:
+            raise ScanError(f"{at}: {what} is given {', '.join(sorted(more))}, which this scanner doesn't read")
+
     def _label(self, expression: str, at: str) -> str:
         """What the app shows for `str("…")` in English."""
         named = _NAMED.fullmatch(expression)
         if named and self.given[named[1]] > 1:
-            raise ScanError(f"{ENGLISH}: {named[1]} has more than one text")
+            line = kotlin.line(self.texts[ENGLISH], self.texts[ENGLISH].index(f'"{named[1]}" to'))
+            raise ScanError(f"{ENGLISH}:{line}: {named[1]} has more than one text")
         label = self.english.get(named[1]) if named else None
         if label is None:
             raise ScanError(f"{at}: a label this scanner doesn't read: {expression or 'none'}")
```

`src/reap/scan/apps/native.py`:

```diff
diff --git a/src/reap/scan/apps/native.py b/src/reap/scan/apps/native.py
index f47d58a..12e9b0f 100644
--- a/src/reap/scan/apps/native.py
+++ b/src/reap/scan/apps/native.py
@@ -13,7 +13,7 @@ from collections.abc import Iterable, Mapping
 from dataclasses import dataclass
 from functools import lru_cache
 
-from reap.appdata import Key, Native
+from reap.appdata import Key, Native, key_item
 from reap.errors import ScanError
 from reap.scan.apps.cpp import strip_comment
 from reap.scan.tree import Tree
@@ -77,13 +77,16 @@ def read_native(tree: Tree, frame: Frame) -> tuple[Native | None, str]:
     return reading.native, reading.where
 
 
-def at_defaults(keys: Iterable[Key], defaults: Mapping[tuple[str, ...], str]) -> None:
+def at_defaults(keys: Iterable[Key], defaults: Mapping[tuple[str, ...], str], where: Mapping[str, str]) -> None:
     """An app's 1x size is the one at its own defaults. A setting the size depends on that no longer has the default it was
     read at, or is gone, is a ScanError: a report would say that the setting changed, and nothing of the size."""
-    found = {key.key: key.default for key in keys}
+    found = {key.key: key for key in keys}
     for name, default in defaults.items():
-        if found.get(name) != default:
-            raise ScanError(f"the 1x size is the one with {'/'.join(name)} at {default}, and its default is {found.get(name)} now: read the size again, and fix its Frame")
+        key = found.get(name)
+        if key is None or key.default != default:
+            at = f"{where[key_item(key.file, key.key)]}: " if key else ""
+            now = "it is gone" if key is None else "its default can't be read" if key.default is None else f"its default is {key.default}"
+            raise ScanError(f"{at}the 1x size is the one with {'/'.join(name)} at {default}, and {now} now: read the size again, fix FRAME_AT, and the Frame if the size has moved")
 
 
 def _files(frame: Frame | PerGame) -> set[str]:
```

`src/reap/scan/apps/armsx2.py`:

```diff
diff --git a/src/reap/scan/apps/armsx2.py b/src/reap/scan/apps/armsx2.py
index cff193e..9b6748a 100644
--- a/src/reap/scan/apps/armsx2.py
+++ b/src/reap/scan/apps/armsx2.py
@@ -78,7 +78,7 @@ PREFS = "ARMSX2.xml"
 INI = "PCSX2-Android.ini"
 
 # A game's picture in the console's NTSC mode, which the resolution multiplies. The table has a field's lines, and two fields
-# make a frame. A PAL game draws up to 512 lines, one in a progressive mode 480 or more.
+# make a frame. A PAL game draws up to 512 lines, one in a progressive mode 480 or more, and one that isn't interlaced 224.
 _NTSC = r"^static inline constexpr GSVector4i VideoModeOffsets\[6\] = \{\n\tGSVector4i::cxpr\("
 _CARRIED = (  # from the table's first row to the picture: the mode it is for, the table overscan off takes, the resolution
     (MODES, r"^enum class GSVideoMode : u8\n\{\n\tUnknown,\n\tNTSC,$"),
@@ -99,7 +99,12 @@ FRAME = Frame(
     Read(RENDERER, r"AspectRatioType::RAuto4_3_3_2\)\n\t\{\n\t\tif \(is_progressive\)\n\t\t\ttargetAr = 3\.0f / 2\.0f;\n"
          r"\t\telse\n\t\t\ttargetAr = ([\d.]+)f / ([\d.]+)f;$"),
 )
-FRAME_AT = {(armsx2settings.SAVED_AS, "showOverscan"): "false", (armsx2settings.SAVED_AS, "aspectRatio"): "1"}  # 1 is Auto
+FRAME_AT = {(armsx2settings.SAVED_AS, name): default for name, default in (
+    ("showOverscan", "false"), ("aspectRatio", "1"),  # 1 is Auto
+    # A zoom above 100 takes the place of the crops.
+    ("stretchY", "100"), ("cropLeft", "0"), ("cropTop", "0"), ("cropRight", "0"), ("cropBottom", "0"), ("displayZoom", "100"),
+    ("enableWideScreenPatches", "false"), ("autoProgressiveScan", "false"),  # each for the games that have it
+)}
 
 # A label with an escape or a template isn't read: it isn't the text the app shows.
 _HOTKEY = re.compile(r'^\w+\("(?P<key>[\w.]+)", "(?P<label>[^"\\$]+)"\),?$')
@@ -248,7 +253,7 @@ def scan(tree: Tree) -> Scan:
     keys += armsx2settings.keys(tree.read, PREFS, where)
     where["input"] = f"{MAPPINGS}:{find(lines[MAPPINGS], 'put(physical, action.targetKeyCode)', MAPPINGS, 'the bind lookup')}"
     _pins(lines)
-    at_defaults(keys, FRAME_AT)
+    at_defaults(keys, FRAME_AT, where)
     native, where["native"] = read_native(tree, FRAME)
     android.sweep(tree, SPEC, set(), set(), layout=LAYOUT)
     return Scan(Facts(build, version, places, Input("by_keycode", None), tuple(keys), native=native), where)
```

- [x] **Step 4: The docs**

`docs/spec.md`:

```diff
diff --git a/docs/spec.md b/docs/spec.md
index bb91985..db23cb1 100644
--- a/docs/spec.md
+++ b/docs/spec.md
@@ -253,7 +253,7 @@ checked, and on which device.
   - A maintainer command, `reap-scan`, runs one scanner for each app. The scanner reads named files of
     the app's source at a release, and records:
     - every key in the files it parses, with the app's own name for it, the values it takes and where in the app's
-      menus it is, where the source says (what a scanner promises, and what it can't see, is in
+      menus it is, where its scanner reads them (what a scanner promises, and what it can't see, is in
       [Maintenance](#maintenance));
     - which build that describes;
     - its places: where its data folder, its files and its BIOS, save, save-state and ROM folders live,
```

`docs/topics/scanning.md`:

```diff
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index a7e0416..6ab36ed 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -93,8 +93,8 @@ there ([install.md](install.md#storage-access)).
   the leading number. The encoder writes the template; `values` keep the number.
 - **`label`:** the app's own name for the key, where the source has one. Instructions use it.
 - **`menu_path`:** where in the app a key with a `label` is: the titles above it, from the settings' own down, such as
-  `["Settings", "Renderer", "Display & Resolution"]`. Only a scanner that reads the app's settings screens gives it, as
-  ARMSX2's and hakuX's do.
+  `["Settings", "Renderer", "Display & Resolution"]`. Only ARMSX2's and hakuX's scanners give it; melonDS's and
+  WatermelonDS's, which read preference screens, don't.
 - **`secret`:** `true` for a password, a token, a stream key or a user name. reap never prints its value.
 - **`saved`:** `false` for a key the app reads from its file but never writes back. What a value written to
   it lives through depends on its file's `keeps_foreign` ([Places](#places)): where the app keeps the lines
@@ -566,10 +566,10 @@ A system whose games each have their own size is a `PerGame`: it has `null`, and
 the game. The Jaguar is the exception: its games set their own size too, none of them 320 wide, but it's stored at the
 320x240 its core starts at (twice that in the few games it doubles by default).
 
-**What a person judges is code under review:** a core's is in its `Spec`, an app's is `FRAME` in its scanner. It's which of
-a core's sizes is the one a game runs at, the stated values, and Dolphin's 4:3. An NTSC game is meant throughout, but for
-the Commodore 64: its frame is a PAL machine's, the default, and a game whose path says `(USA)`, `(Japan)` or `NTSC` runs
-on an NTSC one, 384x247 at 1.166. Where a system's games use more than one mode, the `Frame` takes one, and a comment says
+**What a person judges is code under review:** a core's is in its `Spec`, an app's is `FRAME` and `FRAME_AT` in its scanner.
+It's which of a core's sizes is the one a game runs at, the stated values, which of an app's settings its size depends on,
+and Dolphin's 4:3. An NTSC game is meant throughout, but for the Commodore 64: its frame is a PAL machine's, the default,
+and a game whose path says `(USA)`, `(Japan)` or `NTSC` runs on an NTSC one, 384x247 at 1.166. Where a system's games use more than one mode, the `Frame` takes one, and a comment says
 so. The PC Engine's modes in Beetle PCE Fast share their height and aspect, as the Genesis's do in Genesis Plus GX, so
 RetroArch shows them alike. In Beetle SuperGrafx and PicoDrive the aspect goes with the width. A SNES game in a hi-res
 mode keeps its aspect, but may be twice as high.
@@ -637,7 +637,7 @@ For each app:
      `accept` writes still loads), and neither is mistaken for an app change.
    - **A scanner problem stops the comparison:** a file the scanner needs is missing, a file doesn't
      parse, the scan finds no keys, a line that gives a size, or that one rests on, matches nothing or more
-     than it may ([Native sizes](#native-sizes)), the sweep finds a file or a build it can't account for
+     than it may, or a default it was read at has changed ([Native sizes](#native-sizes)), the sweep finds a file or a build it can't account for
      ([Keeping up with releases](#keeping-up-with-releases)), or a sweep's one-go fetch fails or leaves a file
      missing. The report shows the problem instead of a comparison, so an app that moved its files doesn't look
      like one that removed every key.
@@ -674,9 +674,10 @@ Each app's exact rule is written with its scanner.
   its values and the titles above it are arguments of function calls, which `reap.scan.apps.kotlin` finds. The app's
   scanner knows which calls show a setting and what ties each to its key: for hakuX's settings screen, a property of its
   settings class; for ARMSX2's Renderer tab, the name the row gives. A row it can't read is a scanner problem, and so is a
-  part of the screen it doesn't know or a setting changed anywhere else, unless the scanner lists it with a reason
-  (`LEFT`). A row that has left the screen is none: its key loses its label, its values and its `menu_path`, and the report
-  says Changed.
+  part of the screen it doesn't know, or a setting the screen mentions with no row for it, unless the scanner lists it with
+  a reason (`LEFT`). So is a row that may not be there: one shown on a condition that isn't about another setting, as a
+  game's own settings are. A row that has left the screen is none: its key loses its label, its values and its `menu_path`,
+  and the report says Changed.
 - **State what the scanner doesn't read.** Every scanner names the storage it knows exists and
   leaves alone (`beyond`: a free-keyed file, a binds file, per-game files). A scanner whose app keeps
   settings in a mechanism with a mark in source also sweeps for it
@@ -990,12 +991,13 @@ not duplicated. `reap-scan models` isn't part of the run: it needs a device.
 | Scanner problem naming a marked file the `Spec` neither parses nor lists | reads each file it names: each becomes a code file of the `Spec`, or an unread entry with its reason |
 | Scanner problem naming a getter or setter in a file the scanner reads only for its preferences opener | reads each file it names: each becomes a code file of the `Spec`; an unread entry doesn't clear it |
 | Scanner problem naming `settings.gradle.kts` or a source set: an `include` call the sweep can't read, an `includeBuild`, no `include` call, an included module with no source set, or a source set named neither built nor unbuilt | reads the build files at the release: names the set in the `Spec`'s `built` or `unbuilt` list, or fixes the sweep's include reading |
-| Scanner problem naming a row, a part or a title of a settings screen (ARMSX2, hakuX) | reads it at that line, and teaches the scanner its shape, lists it in `LEFT` with the reason, or, where it shows no setting and no title, lists it among the parts that don't |
+| Scanner problem naming a row, a part or a title of a settings screen (ARMSX2, hakuX) | reads it at that line, and teaches the scanner its shape, lists it in `LEFT` with the reason, or, where it shows no setting and no title, lists it among the parts that don't. For a row that may not be there, it finds out when it is, and teaches the scanner that condition, or that its key has no row |
 | Scanner problem saying a setting is declared, read or written in a file the scanner doesn't read (Dolphin) | reads the file it names, and has the scanner parse it or list it as one that declares none |
 | Scanner problem saying a settings file is opened in a file the scanner doesn't know (Dolphin) | reads the file it names, lists it, and names in the scanner's `beyond` the keys it keeps there |
 | Scanner problem saying a key is gone and what replaced it may be a secret (Dolphin) | finds the key's new name in the source and marks that one secret, or drops the entry |
 | Scanner problem saying the Android app names hotkeys, or a pad has default binds (Dolphin) | reads where they are kept, and changes the mapping with the scanner |
 | Scanner problem saying a line that gives a size, or that one rests on, matches nothing, more than one place, or different numbers (PPSSPP, Dolphin, Flycast, hakuX, ARMSX2) | reads how the source works the size out now, and fixes the `Frame`: its pattern, or its stated value and lines |
+| Scanner problem saying the 1x size is the one with a setting at a default that has changed (hakuX, ARMSX2) | works out the size at the new default, and fixes the `Frame` and its `FRAME_AT` |
 | Broken | gives that setting another route in the mapping, or asks the user |
 | New or Changed | decides whether the key is a route candidate; accepts the release either way. A changed label or `menu_path` may be in a by-hand line's `where`, which has to follow it |
 | Gone, not Broken | accepts the release; the stored scan drops the key, so a raw setting that names it (`apps.<app>.raw`) fails validation at the next `reap plan` instead of being written to an app that no longer reads it |
```

`docs/architecture.md`:

```diff
diff --git a/docs/architecture.md b/docs/architecture.md
index e5df4e7..b1e7529 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -96,7 +96,7 @@ pack release ──────fetch──────────────
 | `access.py` | `Access` (an app's storage model, whether it's granted, and what it can read and write by path on each volume); `storage_model`, Android's rules; `predict`, from an APK and the planned grants; `read`, from the device (`dumpsys package`, `appops get`); `op_allowed`, an app op's state, which the grants step also reads | [install.md](topics/install.md#storage-access), [install.md](topics/install.md#by-volume) |
 | `scan/gitcache.py`, `scan/release.py` | the bare, blob-less git caches under `var/sources/`, and a branch's head (`branch`); release rules: the highest tag of a pattern (by its numbers, then a letter after them), a named tag, and the pack's GitHub pick through `reap.pack` | [scanning.md](topics/scanning.md#the-app-scan) |
 | `scan/tree.py` | what a scanner reads from: `Tree` (`read`, `paths`, `fetch`, the paths read, and the release's name), `DictTree` for tests, `GitTree` over the cache, whose `fetch` brings the files a scanner names in one go | [scanning.md](topics/scanning.md#the-app-scan) |
-| `scan/apps/` | one scanner per app (`retroarch`, `esde`, `ppsspp`, `melonds`, `watermelonds`, `hakux`, `armsx2`, `dolphin`, `flycast`), registered in `SCANNERS`; `flycastoptions` reads Flycast's C++ options for `flycast`, and `armsx2settings` ARMSX2's settings for `armsx2`; `cpp` holds source-reading helpers: `find`, a token's line, and `strip_comment`, which most of them use, and the C++ readers: `compiled_lines`, which `esde`, `ppsspp`, `dolphin` and `flycastoptions` use, `method`, which `esde` and `dolphin` use, and `enum`, an enum's names and numbers, which `dolphin` uses; `native` reads a native size, a core's or an app's, by the `Frame` it's given (`Read`, `Stated`, `PerGame`; `read_natives`, and `read_native` for an app's one), for `ppsspp`, `dolphin`, `flycast`, `hakux`, `armsx2` and the core scan, and checks that a size read at an app's own defaults still is (`at_defaults`); `android` holds the Kotlin and Android-XML readers any Android app's scanner can use (preference screens, custom classes, code keys and key helpers, the preferences files), and sweeps every built source file for one that touches SharedPreferences and isn't parsed or listed, and fails on a build it can't follow, driven by the app's `Layout` (where its source keeps classes, screens, values files and the Gradle settings) and its `Spec`: `hakux`, which has no preference screens, uses its code-key readers, its reader of the app's texts and the sweep, and `armsx2`, `dolphin` and `flycast` the sweep alone; `kotlin` holds the Kotlin readers for a Compose settings screen (a call's arguments, a list's items, and `Row`, a setting as its screen shows it), which `hakux` uses for its one screen and `armsx2settings` for ARMSX2's Renderer tab and the settings it keeps as one JSON text; `melondsfamily` holds what melonDS-android and its forks share over those readers (their tree's paths and `LAYOUT`, the readers bound to it, their key helpers, the picked places, the BIOS verifier, the build), driven by each app's `Spec`, which extends `android.Spec` (`melonds`, `watermelonds`) | [scanning.md](topics/scanning.md#building-or-fixing-a-scanner) |
+| `scan/apps/` | one scanner per app (`retroarch`, `esde`, `ppsspp`, `melonds`, `watermelonds`, `hakux`, `armsx2`, `dolphin`, `flycast`), registered in `SCANNERS`; `flycastoptions` reads Flycast's C++ options for `flycast`, and `armsx2settings` ARMSX2's settings for `armsx2`; `cpp` holds source-reading helpers: `find`, a token's line, and `strip_comment`, which most of them use, and the C++ readers: `compiled_lines`, which `esde`, `ppsspp`, `dolphin` and `flycastoptions` use, `method`, which `esde` and `dolphin` use, and `enum`, an enum's names and numbers, which `dolphin` uses; `native` reads a native size, a core's or an app's, by the `Frame` it's given (`Read`, `Stated`, `PerGame`; `read_natives`, and `read_native` for an app's one), for `ppsspp`, `dolphin`, `flycast`, `hakux`, `armsx2` and the core scan, and checks that a size read at an app's own defaults still is (`at_defaults`); `android` holds the Kotlin and Android-XML readers any Android app's scanner can use (preference screens, custom classes, code keys and key helpers, the preferences files), and sweeps every built source file for one that touches SharedPreferences and isn't parsed or listed, and fails on a build it can't follow, driven by the app's `Layout` (where its source keeps classes, screens, values files and the Gradle settings) and its `Spec`: `hakux`, which has no preference screens, uses its code-key readers, its reader of the app's texts and the sweep, `armsx2`, `dolphin` and `flycast` the sweep alone, and `armsx2settings` its constants; `kotlin` holds the Kotlin readers for a Compose settings screen (a call's arguments, a list's items, and `Row`, a setting as its screen shows it), which `hakux` uses for its one screen and `armsx2settings` for ARMSX2's Renderer tab and the settings it keeps as one JSON text; `melondsfamily` holds what melonDS-android and its forks share over those readers (their tree's paths and `LAYOUT`, the readers bound to it, their key helpers, the picked places, the BIOS verifier, the build), driven by each app's `Spec`, which extends `android.Spec` (`melonds`, `watermelonds`) | [scanning.md](topics/scanning.md#building-or-fixing-a-scanner) |
 | `scan/compare.py` | comparing a scan with the stored scan (New, Gone, Changed, Broken), checking that a reviewed scan reproduces it, and the report | [scanning.md](topics/scanning.md#the-app-scan) |
 | `scan/corespecs.py` | `Spec` and `SPECS`: each of the 24 cores' repository, branch and file, where its name's value is, and the `Frame` of each system it may run | [scanning.md](topics/scanning.md#cores) |
 | `scan/cores.py` | the core scanner: `newest`, the head of the core's branch; `library_name`, the reader of a core's name; `compare` and `CoreReport`, a core's report against its stored facts | [scanning.md](topics/scanning.md#cores) |
```

- [x] **Step 5: Run the five files again.** Expected: 450 passed.

- [x] **Step 6: Prove that no fact moved**

```bash
uv run reap-scan apps scan armsx2 hakux --reviewed
```

Expected: both reproduce their stored scan, and `git status` shows neither changed.

- [x] **Step 7: Run the suite on both Pythons.** Expected: 2080 passed, 1 skipped.

- [x] **Step 8: Commit:** `git commit -m "hakuX's and ARMSX2's scanners: the reviews' small points"`

---

### Task 7: The whole branch's review

Added while the plan was being built. The review read the branch as it would be merged, tried both readers on the apps' real
sources, and wrote its fixes as a patch. This is that patch, with what it left open. No stored fact changes:

- **A stop can be cleared by the list the docs name.** Most entries didn't clear theirs, and one dropped a key. `LEFT` takes a
  row by its label whatever its shape, a part by its function wherever it is called, and a setting by its name, and every key
  stays; the two settings of several values have a list of their own (`SEVERAL`). `NOT_SECRET` clears a name that only looks
  like a secret's. A part listed in hakuX's `PARTS` may stand beside its list, and an ARMSX2 row in `LEFT` may be for none of
  these settings. The docs say which list is for what, and what to do for a row that may not be there.
- **Where a row may stand is one rule in both readers, hakuX's:** straight in its section or list, with no `return` above it.
  The 13 rows of ARMSX2's that wait for another setting are listed, each with what it waits for (`SOMETIMES`). The code that
  read Kotlin's conditions goes.
- **hakuX's reader asks what a switch, a choice and a heading are given,** as ARMSX2's does, and that a choice's row opens its
  dialog and does nothing else.
- **Eighteen test cases go** that never alone noticed a planted fault, and more with the simpler rule. One test in each
  scanner's file shows that a listed entry works.
- **Smaller:** what follows ARMSX2's list of tabs stops the scan; an id given by a constant isn't stored as its name;
  `fill_default` keeps a key's other fields.

**Files:**
- Modify: `src/reap/scan/apps/kotlin.py`, `src/reap/scan/apps/android.py` (`fill_default`), `src/reap/scan/apps/hakux.py`,
  `src/reap/scan/apps/armsx2settings.py`
- Modify: `docs/topics/scanning.md`
- Test: `tests/armsx2_tree.py`, `tests/test_scan_kotlin.py`, `tests/test_scan_hakux.py`, `tests/test_scan_armsx2.py`,
  `tests/test_scan_armsx2settings.py`

**Interfaces:** `kotlin.Call.others(known, places=0) -> str` and `kotlin.column(text, index) -> int` are new; `kotlin.around`
goes. `armsx2settings.SEVERAL` and `SOMETIMES`, and `hakux.ARGUMENTS`, are new.

- [x] **Step 1: Write the failing tests**

`tests/armsx2_tree.py`:

```diff
diff --git a/tests/armsx2_tree.py b/tests/armsx2_tree.py
index e166893..a850a5a 100644
--- a/tests/armsx2_tree.py
+++ b/tests/armsx2_tree.py
@@ -41,6 +41,7 @@ data class OutputSettings(
 data class GraphicsSettings(
     val displayBilinear: Int = 1,
     val fxaa: Boolean = false,
+    val overlayArt: String = "",
     val overlayOpacity: Int = 100,
     val shaderChainEnabled: Boolean = false,
     val shaderChainParams: Map<String, Map<String, Float>> = emptyMap(),
@@ -88,6 +89,7 @@ data class Settings(
         // The picture's own.
         put("displayBilinear", graphics.displayBilinear)
         put("fxaa", graphics.fxaa)
+        put("overlayArt", graphics.overlayArt)
         put("overlayOpacity", graphics.overlayOpacity)
         put("shaderChainEnabled", graphics.shaderChainEnabled)
         // What the 1x size was read at, besides.
@@ -203,12 +205,21 @@ fun RendererTab(state: MutableState<Settings>) {
 
 @Composable
 private fun OverlayArtSection(s: Settings, apply: (Settings) -> Unit) {
-    IntSliderRow(
-        label = str("renderer.overlayArt.opacity"),
-        value = s.graphics.overlayOpacity.coerceIn(5, 100),
-        field = "overlayOpacity",
-        onChange = { apply(s.copy(graphics = s.graphics.copy(overlayOpacity = it))) },
+    SegmentedGridRow(
+        label = str("renderer.overlayArt.label"),
+        options = options,
+        selectedIndex = selected,
+        field = "overlayArt",
+        onChange = { idx -> apply(s.copy(graphics = s.graphics.copy(overlayArt = paths[idx]))) },
     )
+    if (s.graphics.overlayArt.isNotBlank()) {
+        IntSliderRow(
+            label = str("renderer.overlayArt.opacity"),
+            value = s.graphics.overlayOpacity.coerceIn(5, 100),
+            field = "overlayOpacity",
+            onChange = { apply(s.copy(graphics = s.graphics.copy(overlayOpacity = it))) },
+        )
+    }
 }
 """
 BACKEND_KT = """package com.armsx2.ui.settings
@@ -275,6 +286,7 @@ private val BASE_EN: Map<String, String> = mapOf(
     "renderer.fxaa.label" to "FXAA",
     "renderer.fxaa.description" to
         "Smooths jagged edges.",
+    "renderer.overlayArt.label" to "Overlay artwork",
     "renderer.overlayArt.opacity" to "Overlay opacity",
 )
 
```

`tests/test_scan_armsx2settings.py`:

```diff
diff --git a/tests/test_scan_armsx2settings.py b/tests/test_scan_armsx2settings.py
index 0354f50..54b2efb 100644
--- a/tests/test_scan_armsx2settings.py
+++ b/tests/test_scan_armsx2settings.py
@@ -14,6 +14,7 @@ from tests.armsx2_tree import SETTINGS_FILES
 FILE = "ARMSX2.xml"
 SCREEN = ("Settings", "Renderer", "Display & Resolution")
 EFFECTS = ("Settings", "Renderer", "Display Effects")
+ARTWORK = ("Settings", "Renderer", "Overlay Artwork")
 
 
 def scanned(path=None, old="", new="", where=None):
@@ -42,7 +43,8 @@ def test_every_setting_config_global_holds_with_what_the_renderer_tab_shows_of_i
         key("localLinkRoomCode", "string", "", secret=True),
         key("displayBilinear", "enum", "1", values=(("0", "Off"), ("1", "Smooth")), label="Display Filter", menu_path=EFFECTS),
         key("fxaa", "bool", "false", label="FXAA", menu_path=EFFECTS),
-        key("overlayOpacity", "int", "100", label="Overlay opacity", menu_path=("Settings", "Renderer", "Overlay Artwork")),
+        key("overlayArt", "string", "", label="Overlay artwork", menu_path=ARTWORK),  # its choices aren't read
+        key("overlayOpacity", "int", "100", label="Overlay opacity", menu_path=ARTWORK),  # shown while there is an overlay
         key("shaderChainEnabled", "bool", "false"),
         key("stretchY", "int", "100"),
         *(key(side, "int", "0") for side in ("cropLeft", "cropTop", "cropRight", "cropBottom")),
@@ -55,9 +57,9 @@ def test_every_setting_config_global_holds_with_what_the_renderer_tab_shows_of_i
 def test_a_key_is_where_it_is_saved_and_where_it_is_shown():
     where = {}
     scanned(where=where)
-    assert where[f"key {FILE} config.global/fxaa"] == f"{SETTINGS}:86, {TAB}:65"
-    assert where[f"key {FILE} config.global/renderer"] == f"{SETTINGS}:76, {BACKEND}:7"
-    assert where[f"key {FILE} config.global/shaderChainEnabled"] == f"{SETTINGS}:88" and len(where) == 22
+    assert where[f"key {FILE} config.global/fxaa"] == f"{SETTINGS}:87, {TAB}:65"
+    assert where[f"key {FILE} config.global/renderer"] == f"{SETTINGS}:77, {BACKEND}:7"
+    assert where[f"key {FILE} config.global/shaderChainEnabled"] == f"{SETTINGS}:90" and len(where) == 23
 
 
 FXAA = "s.graphics.copy(fxaa = it)"
@@ -77,52 +79,37 @@ PART = "            OverlayArtSection(s) { apply(it) }\n"
     (SETTINGS, '        put("fxaa", graphics.fxaa)\n', '        put(FXAA, graphics.fxaa)\n', "toJson saves something this scanner doesn't read"),
     (SETTINGS, '        put("fxaa", graphics.fxaa)\n', '        put("renderer", graphics.fxaa)\n', "renderer is saved twice"),
     (SETTINGS, "graphics.fxaa)", "graphics.fxaa.not())", "fxaa is saved from graphics.fxaa.not(), which this scanner doesn't read"),
-    (SETTINGS, "graphics.fxaa)", "graphics.fxaa.not().toDouble())", "fxaa is saved from graphics.fxaa.not().toDouble(), which this scanner doesn't read"),
     (SETTINGS, "output.framerateNtsc.toDouble())", "output.framerateNtsc)", "framerateNtsc is saved from output.framerateNtsc, which this scanner doesn't read"),
     (SETTINGS, "deinterlaceMode: Int = 7", "deinterlaceMode: Int = 1 shl 3", "deinterlaceMode's default is given in a way this scanner doesn't read: 1 shl 3"),
     (SETTINGS, "= DisplaySettings()", "= DisplaySettings(showOverscan = true)", "gsSplitChoice is saved from display.gsSplitChoice, which this scanner doesn't read"),
-    (SETTINGS, "val fxaa: Boolean = false", "val fxaa: Level = Level.Off", "fxaa is saved from graphics.fxaa, which this scanner doesn't read"),
     (SETTINGS, 'put("localLinkRoomCode", ', 'put("localLinkCode", ', ": no longer saves localLinkRoomCode, which the scanner keeps secret"),
     (SETTINGS, "        // The picture's own.\n", '        put("shareToken", output.deinterlaceMode)\n', "shareToken is named like a secret, and the scanner doesn't say whether it is one"),
     (SCRUBBER, '"micDevice1"', '"netplayRoom", "micDevice1"', "the bug reports leave out \"netplayRoom\", and the scanner doesn't say whether it is a secret"),
     (SCRUBBER, "= setOf(", "= PRIVATE + setOf(", ": what the bug reports leave out isn't a list this scanner reads"),
     # the tab, its sections and its parts
-    (HUB, "RendererTab(viewModel.settings)", "GraphicsTab(viewModel.settings)", ": the Renderer tab is there 0 times, not once"),
-    (HUB, "SettingsSection(SettingsCategory.Graphics, ", "SettingsSection(SettingsCategory.Video, ", ": the Renderer tab's title, in one list of tabs, is there 0 times, not once"),
     (HUB, '    SettingsSection(SettingsCategory.Graphics, "tab.renderer", "b"),\n', '    SettingsGroup("tab.video", SettingsSection(SettingsCategory.Graphics, "tab.renderer", "b")),\n', ": the Renderer tab's title, in one list of tabs, is there 0 times, not once"),
+    (HUB, '"tab.renderer", "b"),\n)', '"tab.renderer", "b"),\n).map { it.short() }', ": the Renderer tab's title, in one list of tabs, is there 0 times, not once"),
     (ENGLISH, "BASE_EN + LSFG_EN", "BASE_EN + LSFG_EN + SHORT_EN", ": the English texts aren't the map BASE_EN and LSFG_EN, so a label may be another"),
     (ENGLISH, '"Overlay opacity",\n)', '"Overlay opacity",\n) + GRAPHICS_EN', ": the English texts aren't the map BASE_EN and LSFG_EN, so a label may be another"),
     (HUB, 'str("action.settings")', "settingsTitle()", ": the settings' title is there 0 times, not once"),
     (TAB, "fun RendererTab(", "fun RenderTab(", ": no RendererTab"),
     (TAB, 'CollapsibleSection(str("renderer.section.displayEffects"))', 'CollapsibleSection("displayEffects")', 'a label this scanner doesn\'t read: "displayEffects"'),
-    (TAB, "            ToggleRow(\n", "            PostProcessRows(s)\n            ToggleRow(\n", "the Renderer tab shows PostProcessRows, which this scanner doesn't read"),
-    (TAB, "            ToggleRow(\n", "            HdrCard(state)\n            ToggleRow(\n", "the Renderer tab shows HdrCard, which this scanner doesn't read"),
     (TAB, "            ToggleRow(\n", "            hdrRows(s)\n            ToggleRow(\n", "the Renderer tab shows hdrRows, which this scanner doesn't read"),
     (TAB, "            SettingsDivider()\n", '            GroupTitle(str("renderer.section.overlayArt"))\n', "the Renderer tab shows GroupTitle, which this scanner doesn't read"),
     (TAB, "            ToggleRow(\n", "            Box(Modifier.toggleable(s.display.showOverscan) { save(s.withOverscan(it)) })\n            ToggleRow(\n", "the tab mentions showOverscan, and this scanner finds no row for showOverscan"),
     (BACKEND, "    if (settings", "    Box(Modifier.clickable { save(d.copy(\n        showOverscan = true,\n    )) })\n    if (settings", "the tab mentions showOverscan, and this scanner finds no row for showOverscan"),
     # a row
-    (TAB, PART, f"            if (s.graphics.fxaa and tv) {{\n{PART}            }}\n", "OverlayArtSection may not be there: it rests on s.graphics.fxaa and tv"),
-    (TAB, PART, f"            if (tv) {{\n                Spacer()\n            }} else {{\n{PART}            }}\n", "OverlayArtSection may not be there: it rests on tv"),
-    (TAB, PART, f"            if (tv) {{\n                Spacer()\n            }} else if (s.graphics.fxaa) {{\n{PART}            }}\n", "OverlayArtSection may not be there: it rests on tv && s.graphics.fxaa"),
-    (TAB, PART, f"            if (tv)\n                Spacer()\n            else\n{PART}", "OverlayArtSection may not be there: it rests on an else"),
-    (TAB, PART, f"            for (game in games)\n{PART}", "OverlayArtSection may not be there: it rests on game in games"),
-    (TAB, PART, f"            ShaderChainSection(on) {{\n{PART}            }}\n", "OverlayArtSection may not be there: it is in the { of line "),  # which may not show its block
-    (TAB, PART, f"            val fast = remember(s.graphics.fxaa) {{ GpuInfo.isAdreno }}\n            if (fast) {{\n{PART}            }}\n", "OverlayArtSection may not be there: it rests on fast"),
+    (TAB, "            ToggleRow(\n", "            if (tv) ToggleRow(\n", "ToggleRow may not be there: it isn't straight in its section"),
+    (TAB, PART, f"            ShaderChainSection(on) {{\n    {PART}            }}\n", "OverlayArtSection may not be there: it isn't straight in its section"),  # which may not show its block
     (TAB, 'str("renderer.section.displayEffects"))', 'str("renderer.section.displayEffects"), enabled = false)', "a section is given enabled, which this scanner doesn't read"),
-    (TAB, PART, f"            LocalGame.current?.let {{ game ->\n{PART}            }}\n", "OverlayArtSection may not be there: it is in the { of line "),
-    (TAB, PART, f"            if (tv) return@CollapsibleSection\n{PART}", "OverlayArtSection may not be there: the return of line "),
-    (TAB, "        CollapsibleSection(str(\"renderer.section.displayEffects", "        if(tv) CollapsibleSection(str(\"renderer.section.displayEffects", "SegmentedRow may not be there: it rests on tv"),
-    (TAB, "apply: (Settings) -> Unit) {\n", "apply: (Settings) -> Unit) {\n    val game = LocalGame.current ?: return@OverlayArtSection\n", "IntSliderRow may not be there: the return of line "),
+    (TAB, "        CollapsibleSection(str(\"renderer.section.displayEffects", "        if(tv) CollapsibleSection(str(\"renderer.section.displayEffects", "SegmentedRow may not be there: it isn't straight in its section"),
     (BACKEND, "    val settings = state.value\n", "    val settings = state.value ?: return\n", "SegmentedRow may not be there: the return of line "),
-    (TAB, 'field = "displayBilinear",\n', 'field = "displayBilinear",\n                hidden = setOf(1),\n', "displayBilinear's row is given hidden, which this scanner doesn't read"),
     (TAB, "                s.graphics.fxaa,\n", "                s.graphics.fxaa,\n                isAdreno,\n", "fxaa's row is given isAdreno, which this scanner doesn't read"),
-    (TAB, 'field = "fxaa"', 'field = "smaa"', "a row whose setting isn't the one it names, smaa"),
-    (TAB, '                field = "fxaa",\n', "", "a row whose setting isn't the one it names, none"),
-    (TAB, FXAA, "s.graphics.copy(shaderChainEnabled = it)", "a row whose setting isn't the one it names, fxaa"),
+    (TAB, 'field = "fxaa"', 'field = "smaa"', "a row that names smaa, and doesn't change it in a way this scanner reads"),
+    (TAB, FXAA, "s.graphics.copy(shaderChainEnabled = it)", "a row that names fxaa, and doesn't change it in a way this scanner reads"),
     (TAB, FXAA, "s.graphics.copy(fxaa = !it)", "a switch that shows or saves something other than fxaa itself"),
     (TAB, "                s.graphics.fxaa,\n", "                s.graphics.fxaa && s.output.hdr,\n", "a switch that shows or saves something other than fxaa itself"),
-    (TAB, 'field = "overlayOpacity",\n        onChange = { apply(s.copy(graphics = s.graphics.copy(overlayOpacity = it))) }', f'field = "fxaa",\n        onChange = {{ apply(s.copy(graphics = {FXAA})) }}', "a second row for fxaa, after "),
+    (TAB, 'field = "overlayOpacity",\n            onChange = { apply(s.copy(graphics = s.graphics.copy(overlayOpacity = it))) }', f'field = "fxaa",\n            onChange = {{ apply(s.copy(graphics = {FXAA})) }}', "a second row for fxaa, after "),
     (ENGLISH, '"renderer.fxaa.label" to "FXAA"', '"renderer.fxaa.label" to "FXAA \\u2122"', 'a label this scanner doesn\'t read: str("renderer.fxaa.label")'),
     (ENGLISH, '    "tab.app" to "App",\n', '    "tab.app" to "App",\n    "renderer.fxaa.label" to\n        "Fast AA",\n', "renderer.fxaa.label has more than one text"),
     (TAB, 'str("renderer.fxaa.label")', 'str("renderer.fxaa.label") + suffix', 'a label this scanner doesn\'t read: str("renderer.fxaa.label") + suffix'),
@@ -131,7 +118,6 @@ PART = "            OverlayArtSection(s) { apply(it) }\n"
     (TAB, "copy(displayBilinear = it))) }", "copy(displayBilinear = it))); if (it == 1) apply(s.copy(graphics = s.graphics.copy(fxaa = true, displayBilinear = 2))) }", "the values of displayBilinear are given in a way this scanner doesn't read"),
     (TAB, "s.output.aspectRatio.coerceIn(0, 2)", "s.output.aspectRatio.coerceIn(0, 1)", "the values of aspectRatio are given in a way this scanner doesn't read"),
     (TAB, "copy(aspectRatio = it)", "copy(aspectRatio = it + 1)", "the values of aspectRatio are given in a way this scanner doesn't read"),
-    (TAB, 'listOf("Stretch", "Auto", "4:3")', "SHAPES.map { str(it) }", "the values of aspectRatio are given in a way this scanner doesn't read"),
     (TAB, "s.output.aspectRatio.coerceIn(0, 2)", "s.output.aspectRatio.coerceIn(0, 2) - 1", "the values of aspectRatio are given in a way this scanner doesn't read"),
     (TAB, '+ str("renderer.upscale.custom")', '+ str("renderer.upscale.custom") + more', "the values of upscaleFloat are given in a way this scanner doesn't read"),
     (TAB, 'UpscaleOption(2.0f, "2x")', 'UpscaleOption(DOUBLE, "2x")', "the values of upscaleFloat are given in a way this scanner doesn't read"),
@@ -139,8 +125,8 @@ PART = "            OverlayArtSection(s) { apply(it) }\n"
     (BACKEND, ".coerceAtLeast(0)", ".coerceAtLeast(0) + 1", "the values of renderer are given in a way this scanner doesn't read"),
     (TAB, "UPSCALE_OPTIONS[index].value", "UPSCALE_OPTIONS[index].value / 2", "the values of upscaleFloat are given in a way this scanner doesn't read"),
     (BACKEND, 'listOf("auto", "opengl", "vulkan")', 'listOf("auto", "vulkan")', "the values of renderer are given in a way this scanner doesn't read"),
+    (BACKEND, 'listOf("auto", ', 'listOf(RENDERER_AUTO, ', "the values of renderer are given in a way this scanner doesn't read"),
     (BACKEND, "val renderer = rendererIds[index]", "val renderer = rendererIds[index].uppercase()", "the values of renderer are given in a way this scanner doesn't read"),
-    (SETTINGS, 'val renderer: String = "vulkan"', 'val renderer: String = "metal"', "config.global/renderer's default 'metal' isn't one of the values its row offers"),
 ])
 def test_settings_or_a_tab_that_changed_shape_are_a_scanner_problem(path, old, new, problem):
     line = "" if problem.startswith(": ") else r":\d+: "  # the file alone, where there is no line to name
@@ -150,15 +136,23 @@ def test_settings_or_a_tab_that_changed_shape_are_a_scanner_problem(path, old, n
 
 @pytest.mark.parametrize("path, old, new", [
     (SETTINGS, "    val fxaa: Boolean = false,\n", "    /** A cheap pass (off by default). */\n    val fxaa: Boolean =\n        false,  // was on\n"),
-    (TAB, "                label = str(\"renderer.displayMode.label\"),\n                // A new shape goes last.\n", "                // A new shape goes last, here and in the menu's copy.\n                label = str(\"renderer.displayMode.label\"),\n"),
     (SETTINGS, 'renderer: String = "vulkan"', "renderer: String = Settings.RENDERER_VULKAN"),
-    (TAB, PART, f"            val smooth = s.graphics.displayBilinear != 0\n            if (smooth || s.graphics.fxaa) {{\n{PART}            }}\n"),  # while another setting is on
-    (TAB, "    fun apply(updated: Settings) = InGameOverlay.saveSettings(updated)\n", "    fun apply(updated: Settings) {\n        if (updated == s) return\n        InGameOverlay.saveSettings(updated)\n    }\n"),  # which leaves only that
-    (TAB, "            com.armsx2.ui.common.ShaderChainSection(\n", "            if (tv) return@CollapsibleSection\n            Text(\"Press B to return\")\n            com.armsx2.ui.common.ShaderChainSection(\n"),  # and this only its section
-    (TAB, "            SettingsDivider()\n", "            /* SegmentedRow(label = old) */\n            SettingsDivider()\n"),
     (HUB, 'SettingsSection(SettingsCategory.General, "tab.app", "a"),\n', ""),
     (BACKEND, "@Composable\nfun RendererBackendSection(", "private fun OverlayArtSection() {\n}\n\n@Composable\nfun RendererBackendSection("),  # the tab has its own
     (ENGLISH, '    "renderer.overlayArt.opacity" to "Overlay opacity",\n)\n', '    "renderer.overlayArt.opacity" to "Overlay opacity",\n)\n\nprivate val BASE_DE: Map<String, String> = mapOf(\n    "renderer.fxaa.label" to "Kantengl\u00e4ttung",\n)\n'),
 ])
 def test_a_release_that_only_tidies_its_code_still_scans(path, old, new):
     assert scanned(path, old, new) == scanned()
+
+
+def test_what_a_list_names_is_passed_over_and_its_key_stays(monkeypatch):
+    monkeypatch.setattr(armsx2settings, "LEFT", {**armsx2settings.LEFT, "renderer.fxaa.label": "", "renderer.hud.label": "", "showOverscan": ""})
+    other = '            ToggleRow(str("renderer.hud.label"), hud.value) { hud.value = it }\n'  # a row for none of these settings
+    assert scanned(TAB, "            ToggleRow(\n", other + "            ToggleRow(\n") == scanned()
+    row = '                description = str("renderer.fxaa.description"),\n                field = "fxaa",\n            ) {\n                apply(s.copy(graphics = s.graphics.copy(fxaa = it)))\n'
+    now = '                badge = s.display.showOverscan,\n                field = "fxaa",\n            ) {\n                applyFxaa(it)\n'
+    assert scanned(TAB, row, now) == scanned()
+    waits = "    if (s.graphics.overlayArt.isNotBlank()) {\n"  # for another setting, in the other way to write it
+    assert scanned(TAB, waits, "    if (s.graphics.overlayArt.isBlank()) return\n    run {\n") == scanned()
+    monkeypatch.setattr(armsx2settings, "NOT_SECRET", {*armsx2settings.NOT_SECRET, "shareToken"})
+    assert key("shareToken", "int", "7") in scanned(SETTINGS, "        // The picture's own.\n", '        put("shareToken", output.deinterlaceMode)\n')
```

`tests/test_scan_armsx2.py`:

```diff
diff --git a/tests/test_scan_armsx2.py b/tests/test_scan_armsx2.py
index 328ebd0..0bcaa76 100644
--- a/tests/test_scan_armsx2.py
+++ b/tests/test_scan_armsx2.py
@@ -306,8 +306,8 @@ def test_newest_is_the_packs_github_pick(tmp_path):
     assert list((tmp_path / "packs").rglob("*.json")) and not (tmp_path.parent / "cache").exists()  # the pack is kept where it was told
 
 
-# Every piece of the source a fact rests on, but for the 1x size, one per line. Each is commented out in turn, which must stop
-# the scan.
+# Every piece of the source a fact rests on, one per line, but for the 1x size and config.global's settings
+# (test_scan_armsx2settings.py). Each is commented out in turn, which must stop the scan.
 PINNED = [
     (MAPPINGS, 'private const val MOD_SUFFIX = ".mod"'),
     (MAPPINGS, "MainActivityRuntime.prefs.getInt(h.prefKey, KeyEvent.KEYCODE_UNKNOWN)"),
```

`tests/test_scan_hakux.py`:

```diff
diff --git a/tests/test_scan_hakux.py b/tests/test_scan_hakux.py
index 1f379d5..7dd858a 100644
--- a/tests/test_scan_hakux.py
+++ b/tests/test_scan_hakux.py
@@ -514,16 +514,14 @@ UNCAP = "        onChange = { uncapped = it; prefs.uncapped = it },\n"
 
 @pytest.mark.parametrize("old, new, problem", [
     # a row, or what it sets, in another shape
-    (UNCAP, "        onChange = { model.uncap(it) },\n", "settings_uncap doesn't set a property of AppPrefs in a way this scanner reads"),
-    (UNCAP, "        onChange = { uncapped = it; prefs.frameCap = it },\n", "settings_uncap doesn't set a property of AppPrefs in a way this scanner reads"),
     (UNCAP, UNCAP.replace("uncapped = it }", "renderScale = it }"), "settings_scale is the second row for render_scale, after "),
-    ("title = stringResource(R.string.settings_uncap)", 'title = "Uncapped"', 'a title that isn\'t one of the app\'s texts: "Uncapped"'),
+    (UNCAP, UNCAP + "        enabled = hd,\n", "settings_uncap is given enabled, which this scanner doesn't read"),
+    ("      Section(stringResource(R.string.settings_section_display))\n", "      Section(stringResource(R.string.settings_section_display))\n      if (tv) return@Column\n", "settings_uncap's row may not be there: the return of line "),
+    ("Section(stringResource(R.string.settings_section_graphics))", "Section(stringResource(R.string.settings_section_graphics), visible = tv)", "a heading is given visible, which this scanner doesn't read"),
     ("title = stringResource(R.string.settings_uncap)", 'title = stringResource(R.string.settings_uncap) + " (beta)"', 'a title that isn\'t one of the app\'s texts: stringResource(R.string.settings_uncap) + " (beta)"'),
     (UNCAP, UNCAP.replace("= it }", "= it }.andRestart()"), "settings_uncap doesn't set a property of AppPrefs in a way this scanner reads"),
     ("      SwitchItem(\n        title = stringResource(R.string.settings_uncap),", "      if (tv) SwitchItem(\n        title = stringResource(R.string.settings_uncap),", "settings_uncap's row isn't straight in the list, so it may only be there on some condition"),
     # a setting shown by something else, or by a part of the screen in another file
-    ("      NetworkSettings(prefs, onInsignia)\n", "      SliderItem(stringResource(R.string.settings_sharpness), onChange = { prefs.sharpness = it })\n", "the list has SliderItem, which this scanner doesn't read"),
-    ("NetworkSettings(prefs, onInsignia)", "GraphicsSettings(Modifier.padding(8.dp))", "the list has GraphicsSettings, which this scanner doesn't read"),
     ("  if (scaleDialog) {\n", "  if (BuildConfig.DEBUG) {\n    Log.d(TAG, prefs.sharpness)\n  }\n  if (sharpnessDialog) {\n    SliderDialog(onPick = { prefs.sharpness += it })\n  }\n  if (scaleDialog) {\n", "sharpness is a setting this scanner finds no row for"),
     ("  if (scaleDialog) {\n", "  if (sharpnessDialog) {\n    SharpnessDialog(prefs)\n  }\n  if (scaleDialog) {\n", "the settings are handed to something this scanner doesn't read"),
     ("      NetworkSettings(prefs, onInsignia)\n", "      networkSettings(prefs, onInsignia)\n", "the list has networkSettings, which this scanner doesn't read"),
@@ -533,7 +531,7 @@ UNCAP = "        onChange = { uncapped = it; prefs.uncapped = it },\n"
     ("      ListItem(\n        headlineContent = { Text(stringResource(R.string.settings_aspect))", "      if (hd) {\n        Text(stringResource(R.string.settings_section_graphics))\n      }\n      ListItem(\n        headlineContent = { Text(stringResource(R.string.settings_aspect))", "Text where this can't tell which rows it is a heading for"),
     ("Section(stringResource(R.string.settings_section_graphics))", "ListItem(headlineContent = { Text(stringResource(R.string.settings_section_graphics)) })", "ListItem where this can't tell which rows it is a heading for"),
     ("Section(stringResource(R.string.settings_section_graphics))", 'Section("Graphics")', 'a title that isn\'t one of the app\'s texts: "Graphics"'),
-    ("Section(stringResource(R.string.settings_section_graphics))", "SectionHeader(stringResource(R.string.settings_section_graphics))", "the list has SectionHeader, which this scanner doesn't read"),
+    ("Section(stringResource(R.string.settings_section_graphics))", "if (hd) SectionHeader(stringResource(R.string.settings_section_graphics))", "the list has SectionHeader, which this scanner doesn't read"),
     ("      Section(stringResource(R.string.settings_section_graphics))\n", "", "settings_language's row comes after a part in another file, so what is above it isn't known"),
     ("/** The render scales", "@Composable\nfun Pacing() {\n  SwitchItem(title = stringResource(R.string.settings_uncap), onChange = { v = it; prefs.showHitches = it })\n}\n\n/** The render scales",
      "settings_uncap's row isn't in the screen's list, so what is above it isn't known"),
@@ -543,7 +541,6 @@ UNCAP = "        onChange = { uncapped = it; prefs.uncapped = it },\n"
     ("Text(stringResource(R.string.settings_scale)) }", "Text(stringResource(R.string.settings_scale_native)) }", "settings_scale's dialog isn't opened by one row with its title"),
     ("SCALES.map { it to scaleLabel(it) }", "SCALES.map { it to scaleLabel(it) } + custom", "options this scanner doesn't read: SCALES.map { it to scaleLabel(it) } + custom"),
     ("(1..3).toList()", "(1..3).toList() + 6", "SCALES isn't a list this scanner reads"),
-    ('listOf("auto", "4:3", "stretch")', 'listOf("auto", "4:3") + MORE', "ASPECTS isn't a list this scanner reads"),
     ("NativeCoreActivity.UPSCALE_BILINEAR, ", "NativeCoreActivity.UPSCALE_LANCZOS, ", "UPSCALERS isn't a list this scanner reads"),
     ('"auto", "4:3", "stretch"', '"auto", "4:3", "16:9", "stretch"', "aspectLabel gives auto and 16:9 one label"),
     ('  "4:3" -> R.string', '  "4:3", "16:10" -> R.string', 'aspectLabel gives a label in a way this scanner doesn\'t read: "4:3", "16:10" -> R.string.settings_aspect_4_3'),
@@ -558,6 +555,16 @@ def test_a_settings_screen_that_changed_shape_is_a_scanner_problem(old, new, pro
         scan(replaced(hakux.SCREEN, old, new))
 
 
+def test_what_a_list_names_is_passed_over(monkeypatch):
+    monkeypatch.setattr(hakux, "PARTS", {*hakux.PARTS, "Spacer"})
+    assert scan(replaced(hakux.SCREEN, "    Column(Modifier.padding(padding)) {\n", "    Spacer(Modifier.height(8.dp))\n    Column(Modifier.padding(padding)) {\n")).facts == scan().facts
+    monkeypatch.setattr(hakux, "LEFT", {**hakux.LEFT, "settings_uncap": "", "HdrDialog": ""})
+    shown = SCREEN_KT.replace("      SwitchItem(\n        title = stringResource(R.string.settings_uncap)", "      if (hd) SwitchItem(\n        title = stringResource(R.string.settings_uncap)")
+    shown = shown.replace("      NetworkSettings(", "      if (net) NetworkSettings(").replace("  if (scaleDialog) {\n", "  if (hdr) HdrDialog(prefs)\n  if (scaleDialog) {\n")
+    keys = {key.key: key for key in scan({hakux.SCREEN: shown}).facts.keys}
+    assert keys["uncap_fps",] == Key(PREFS, ("uncap_fps",), "bool", "false") and keys["render_scale",].label == "Resolution scale"
+
+
 def test_a_choice_whose_row_only_a_debug_build_shows_is_as_if_it_had_none():
     row = "      ListItem(\n        headlineContent = { Text(stringResource(R.string.settings_scale)) },\n        modifier = Modifier.clickable { scaleDialog = true },\n      )\n"
     keys = {key.key: key for key in scan(replaced(hakux.SCREEN, row, f"      if (BuildConfig.DEBUG) {{\n{row}      }}\n")).facts.keys}
```

`tests/test_scan_kotlin.py`:

```diff
diff --git a/tests/test_scan_kotlin.py b/tests/test_scan_kotlin.py
index 33fea58..3baf4b7 100644
--- a/tests/test_scan_kotlin.py
+++ b/tests/test_scan_kotlin.py
@@ -18,7 +18,6 @@ def test_comments_are_blanked_and_everything_else_stays_where_it_was():
 def test_a_bracket_or_a_comma_inside_a_text_never_counts():
     text = 'f("a)", \')\', "${g(")", 1)}, b", h { it[0], 1 }, """raw " ) """) + 1'
     assert text[kotlin.close(text, 1, FILE) :] == " + 1"
-    assert kotlin.around(text, text.index("it["), FILE, 0) == [1, text.index("{ it")]
     assert kotlin.split(text[2:-5], FILE) == ['"a)"', "')'", '"${g(")", 1)}, b"', "h { it[0], 1 }", '"""raw " ) """']
 
 
```

- [x] **Step 2: Run them to see them fail**

Run:

```bash
uv run pytest -q tests/test_scan_kotlin.py tests/test_scan_hakux.py tests/test_scan_armsx2.py tests/test_scan_armsx2settings.py
```

Expected: 11 failed, 238 passed.

- [x] **Step 3: The scanners**

`src/reap/scan/apps/kotlin.py`:

```diff
diff --git a/src/reap/scan/apps/kotlin.py b/src/reap/scan/apps/kotlin.py
index 2d8987d..2aa93dd 100644
--- a/src/reap/scan/apps/kotlin.py
+++ b/src/reap/scan/apps/kotlin.py
@@ -32,13 +32,18 @@ _TYPE = re.compile(r"(?:\b(?:class|object|interface)\s|(?<!\?):)\s*$")  # and be
 _ALONE = re.compile(r" ?\{")  # the braces of a call that has nothing before them
 _IN_TYPES = re.compile(r"->|[<>()]|[^\w\s.,?*:@]")  # an arrow, a bracket, or what no type holds
 _FUNCTION = re.compile(r"^(?:(?:private|internal|public|inline) )*fun (?:<[^<>]*> )?(?:\w+\.)?(\w+)\(", re.MULTILINE)
-_ANY_FUNCTION = re.compile(r"^[ \t]*(?:\S.*? )?fun (?:<[^{}]*?> )?(?:[^\n(]*?\.)?(\w+)\(", re.MULTILINE)  # however, and wherever
+# However it is declared, and wherever.
+_ANY_FUNCTION = re.compile(r"^[ \t]*(?:\S.*? )?fun (?:<[^{}]*?> )?(?:[^\n(]*?\.)?(\w+)\(", re.MULTILINE)
 
 
 def line(text: str, index: int) -> int:
     return text.count("\n", 0, index) + 1
 
 
+def column(text: str, index: int) -> int:
+    return index - text.rfind("\n", 0, index) - 1
+
+
 def code(text: str, path: str) -> str:
     """`text` with every comment blanked out, a // one to its line's end and a /* one with those nested in it."""
     out: list[str] = []
@@ -98,20 +103,6 @@ def close(text: str, start: int, path: str) -> int:
     raise ScanError(f"{path}:{line(text, start)}: a {text[start]} that never closes")
 
 
-def around(text: str, index: int, path: str, start: int) -> list[int]:
-    """Where each bracket that is open at `index` opens, from `start` on, the outermost first."""
-    opened, at = [], start
-    while (match := _NEXT.search(text, at)) and match.start() < index:
-        at = match.end()
-        if match[0] in _OPEN:
-            opened.append(match.start())
-        elif match[0] in _CLOSE:
-            opened.pop()
-        elif match[0].startswith('"'):
-            at = _text_end(text, match.start(), path)
-    return opened
-
-
 def split(text: str, path: str) -> list[str]:
     """What the commas outside any bracket or text divide: a call's arguments, a list's items. A comma between the types
     of a <…> divides too, so an argument with one reads as two."""
@@ -160,10 +151,16 @@ class Call:
         """The argument given by name, else the one at `position`; "" where the call has neither."""
         return self.named.get(name) or (self.positional[position] if position < len(self.positional) else "")
 
+    def others(self, known: frozenset[str], places: int = 0) -> str:
+        """What it is given beside the arguments named in `known` and the first `places` by their place: any of it might
+        hide a value, or all that is in the call."""
+        return ", ".join(sorted({*self.named} - known | {*filter(None, self.positional[places:])}))
+
 
 def calls(text: str, names: str, path: str, start: int = 0, end: int | None = None) -> list[Call]:
     """Every call between two indices of a function whose name `names`, a regex, matches, in order, one inside another's
-    arguments or block too, and one with a block alone (`Column { … }`)."""
+    arguments or block too, and one with a block alone (`Column { … }`). A call on an expression (`tab?.Content(s)`) isn't
+    given."""
     found = []
     for match in re.compile(rf"(?<![\w.])(?:\w+\.)*(?P<name>{names})(?=[<( {{])").finditer(text, start, len(text) if end is None else end):
         at = _types_end(text, match.end())
```

`src/reap/scan/apps/android.py`:

```diff
diff --git a/src/reap/scan/apps/android.py b/src/reap/scan/apps/android.py
index bdfd476..098dacf 100644
--- a/src/reap/scan/apps/android.py
+++ b/src/reap/scan/apps/android.py
@@ -21,7 +21,7 @@ from __future__ import annotations
 
 import re
 import xml.etree.ElementTree as ET
-from dataclasses import dataclass
+from dataclasses import dataclass, replace
 from functools import lru_cache
 from typing import Callable, Mapping
 
@@ -649,7 +649,7 @@ def fill_default(keys: list[Key], prefs: str, name: str, default: str) -> None:
     """A screen key with no android:defaultValue takes the code's default (firmware_settings_colour's 0)."""
     for index, key in enumerate(keys):
         if key.file == prefs and key.key == (name,) and key.default is None and key.type not in ("picker_uri", "string_set"):
-            keys[index] = Key(key.file, key.key, key.type, default, values=key.values, label=key.label, secret=key.secret)
+            keys[index] = replace(key, default=default)
             return
 
 
```

`src/reap/scan/apps/hakux.py`:

```diff
diff --git a/src/reap/scan/apps/hakux.py b/src/reap/scan/apps/hakux.py
index 34667c1..dc0274c 100644
--- a/src/reap/scan/apps/hakux.py
+++ b/src/reap/scan/apps/hakux.py
@@ -86,6 +86,8 @@ NO_VALUES = {"settings_language": "each language is in its own words, from a map
 # show one, or be a heading for the rows after it. One with a lower-case name does so only where it is straight in the list,
 # since inside another part it may be any function's call.
 PARTS = frozenset({"ActionItem", "Column", "DeleteButton", "Hint", "ListItem", "Section", "SwitchItem", "Text"})
+# What the screen gives a switch and a choice. Another might hide a value, or the row.
+ARGUMENTS = frozenset({"checked", "current", "onChange", "onDismiss", "onPick", "options", "summary", "title"})
 
 # Each place's facts: (file, line, what it shows). Each is a whole line of the source, not a part of one, so a line that
 # gains a condition or a fallback (`folder ?: File(filesDir, …)`) is a scanner problem. A place's `where` is its first.
@@ -136,6 +138,7 @@ _SWITCHED = re.compile(r"\{ \w+ = it; prefs\.(\w+) = it \}")
 _PICKED = re.compile(r"\{ \w+ = it; prefs\.(\w+) = it; (\w+) = false \}")  # and the dialog it closes
 _OURS = "val prefs = remember { AppPrefs(context) }"  # how the screen gets the settings
 _MENTIONED = re.compile(r"\bprefs\b(?:\.(\w+))?|\bAppPrefs\(")
+_RETURN = re.compile(r"\breturn\b")
 _DEBUG = re.compile(r"\bBuildConfig\.DEBUG\b")
 _DEBUG_ONLY = re.compile(r"\bif \((BuildConfig\.DEBUG)\) \{")
 _OPTIONS = re.compile(r"([A-Z_]+)\.map \{ it to (?:stringResource\((\w+)\(it\)\)|(\w+)\(it\)) \}")
@@ -195,10 +198,11 @@ class _Screen:
 
     It is one list, in order, so what is above a row is the screen's title and the last heading before it. A switch and a
     choice each set a property of AppPrefs, whose getter and setter name the key. A choice is a dialog, and its place in
-    the list is that of the row that opens it. What only a debug build shows is passed over. A row outside the list is a
-    scanner problem, and so is a part of the list that isn't in PARTS, and any property of AppPrefs this file so much as
-    mentions that no row read here sets, unless LEFT names it. Two things go by without one: a row that has left the
-    screen, and a setting in a class of its own, as the theme is. Their keys have no label."""
+    the list is that of the row that opens it. What only a debug build shows is passed over. A row that isn't straight in
+    the list, or that comes after a `return`, is a scanner problem, and so is a part of the list that isn't in PARTS, and any
+    property of AppPrefs this file so much as mentions that no row read here sets, unless LEFT names it. Three things go by
+    without one: a row that has left the screen, a setting in a class of its own, as the theme is, and one that only a dialog
+    in another file sets. Their keys have no label."""
 
     def __init__(self, read: android.Reader) -> None:
         self.text = kotlin.code(read(SCREEN), SCREEN)
@@ -216,21 +220,25 @@ class _Screen:
         self.debug = self._debug_only()
         self.headings: list[tuple[int, str | None]] = []  # None: a part in another file, which may have headings of its own
         parts = [call for call in kotlin.calls(self.text, r"\w+", SCREEN, *self.list) if not _inside(call.start, self.debug)]
-        self.margin = min((self._column(call.start) for call in parts if call.name == "Section"), default=0)
+        # Where the headings and the rows stand; another part may be beside their list, or round it.
+        listed = [call for call in parts if call.name in {"Section", "SwitchItem", "ListItem"}]
+        self.margin = min((kotlin.column(self.text, call.start) for call in listed), default=0)
         in_rows = [(call.start + 1, call.end) for call in parts if call.name in PARTS - {"Column", "Text"}]
         for call in parts:
-            straight = self._column(call.start) == self.margin
+            straight = kotlin.column(self.text, call.start) == self.margin
             loose = call.name == "Text" and not _inside(call.start, in_rows)
             idle = call.name == "ListItem" and "clickable" not in call.named.get("modifier", "")
-            if call.name in {"Section", *LEFT} and not straight or loose or idle:
-                # A heading in an `if` is there for some rows and not others. A Text in no row, or a row with nothing to
-                # tap, could be a heading.
+            if call.name == "Section" and not straight or loose or idle:
+                # A heading in an `if` is there for some rows and not others. A Text in no row, or a ListItem that isn't
+                # `clickable`, could be a heading.
                 raise ScanError(f"{self._at(call.start)}: {call.name} where this can't tell which rows it is a heading for")
+            if call.name == "Section" and (others := call.others(frozenset({"title"}), 1)):
+                raise ScanError(f"{self._at(call.start)}: a heading is given {others}, which this scanner doesn't read")
             if call.name == "Section" or call.name in LEFT:
                 self.headings.append((call.start, self._title(call) if call.name == "Section" else None))
             elif call.name not in PARTS and (straight or call.name[0].isupper()):
                 raise ScanError(f"{self._at(call.start)}: the list has {call.name}, which this scanner doesn't read")
-        self.left = [(call.start, call.end) for call in parts if call.name in LEFT]
+        self.left = [(call.start, call.end) for call in kotlin.calls(self.text, "|".join(LEFT), SCREEN)]
 
     def rows(self) -> dict[str, Row]:
         """The row of each key the screen shows."""
@@ -244,8 +252,10 @@ class _Screen:
             if _inside(call.start, self.debug):
                 continue
             at, title = self._at(call.start), self._name(call.argument("title", 0), call.start)
-            if sets is None and title in LEFT:
+            if title in LEFT:
                 continue
+            if others := call.others(ARGUMENTS):
+                raise ScanError(f"{at}: {title} is given {others}, which this scanner doesn't read")
             key = self.keys.get(sets[1]) if sets else None
             if sets is None or key is None:
                 raise ScanError(f"{at}: {title} doesn't set a property of AppPrefs in a way this scanner reads")
@@ -254,8 +264,10 @@ class _Screen:
                 continue
             if not _inside(start, [self.list]):
                 raise ScanError(f"{self._at(start)}: {title}'s row isn't in the screen's list, so what is above it isn't known")
-            if self._column(start) != self.margin:
+            if kotlin.column(self.text, start) != self.margin:
                 raise ScanError(f"{self._at(start)}: {title}'s row isn't straight in the list, so it may only be there on some condition")
+            if left := _RETURN.search(self.text, self.list[0], start):
+                raise ScanError(f"{self._at(start)}: {title}'s row may not be there: the return of line {kotlin.line(self.text, left.start())} may come before it")
             if key in rows:
                 raise ScanError(f"{self._at(start)}: {title} is the second row for {key}, after {rows[key].at}")
             above = [heading for index, heading in self.headings if index < start]
@@ -274,9 +286,6 @@ class _Screen:
     def _at(self, index: int) -> str:
         return f"{SCREEN}:{kotlin.line(self.text, index)}"
 
-    def _column(self, index: int) -> int:
-        return index - self.text.rfind("\n", 0, index) - 1
-
     def _name(self, expression: str, index: int) -> str:
         """The name of the app's text a title is."""
         title = _TITLE.fullmatch(expression)
@@ -305,8 +314,7 @@ class _Screen:
 
     def _opener(self, dialog: str, title: str, at: str) -> int:
         """Where the row that opens a choice's dialog is. It has the dialog's title, which is the label to look for."""
-        opens = [found.start() for found in re.finditer(rf"\b{dialog} = true\b", self.text)]
-        rows = [call for call in kotlin.calls(self.text, "ListItem", SCREEN) if len(opens) == 1 and call.start < opens[0] < call.end]
+        rows = [call for call in kotlin.calls(self.text, "ListItem", SCREEN) if call.named.get("modifier") == f"Modifier.clickable {{ {dialog} = true }}"]
         headline = _HEADLINE.fullmatch(rows[0].named.get("headlineContent", "")) if len(rows) == 1 else None
         if headline is None or headline[1] != title:
             raise ScanError(f"{at}: {title}'s dialog isn't opened by one row with its title")
```

`src/reap/scan/apps/armsx2settings.py`:

```diff
diff --git a/src/reap/scan/apps/armsx2settings.py b/src/reap/scan/apps/armsx2settings.py
index 6bbb67e..50df522 100644
--- a/src/reap/scan/apps/armsx2settings.py
+++ b/src/reap/scan/apps/armsx2settings.py
@@ -10,8 +10,8 @@ preferences, under `config.global`, and what its Renderer tab shows of them.
 
 A setting on another tab has its type and default and nothing more, since only this tab is read. A property saved or a row
 shown in a way these can't follow is a ScanError naming the file, and the line where there is one. So is a setting the tab
-so much as mentions with no row for it, and a row that may not be there, but for other settings. LEFT names what is passed
-over, with the reason."""
+so much as mentions with no row for it, and a row that may not be there. LEFT names what is passed over, with the reason,
+and SOMETIMES the rows that wait for another setting."""
 
 from __future__ import annotations
 
@@ -37,12 +37,11 @@ SCRUBBER = PKG + "bugreport/Scrubber.kt"
 FILES = (SETTINGS, STORE, TAB, BACKEND, HUB, ENGLISH, SCRUBBER)
 SAVED_AS = "config.global"  # the preferences key
 
-# What this doesn't read, each with why: a setting of more than one value, by the name it is saved under; a row of the
-# tab, by the name of its label, which still gives its setting the label; a part of the tab kept in another file, by its
-# function.
+# The settings of more than one value, by the name each is saved under: they aren't recorded.
+SEVERAL = {"dev9EthHosts": "a list of network hosts", "shaderChainParams": "each shader preset's parameters"}
+# What the tab has that this doesn't read, each with why: a row, by the name of its label, which still gives its setting the
+# label; a part kept in another file, by its function; a setting it mentions with no row, by the name it is saved under.
 LEFT = {
-    "dev9EthHosts": "a list of network hosts",
-    "shaderChainParams": "each shader preset's parameters",
     "renderer.upscale.customScale": "the slider of the choice Custom, for the setting of the row above it",
     "renderer.gsBackThread.label": "its choices come from a function of another tab",
     "renderer.portraitPosition.label": "a switch, shown as two choices",
@@ -57,7 +56,7 @@ LEFT = {
     "ShaderManagerSection": "getting shader packs, which sets nothing",
 }
 ROWS = frozenset({"ToggleRow", "IntSliderRow", "SegmentedRow", "SegmentedGridRow"})  # the app's widgets for a setting
-# What the tab gives them by name.
+# What the tab gives them by name. Another might hide a value, or the row.
 ARGUMENTS = frozenset({
     "columns", "description", "field", "label", "max", "min", "onChange", "onReset", "options", "selectedIndex", "value",
     "valueFormatter",
@@ -70,11 +69,23 @@ PLAIN = frozenset({
     "Ps2Collected", "Ps2OverlayGetItems", "RoundedCornerShape", "Row", "SettingsDivider", "Spacer", "Text",
     "importTexturePack", "importTexturePackZip",
 })
+# A row that shows only while another setting is on, by its setting: it counts as shown. Another row that isn't straight in its
+# section, or comes after a `return`, stops the scan: it may be there for a game's own settings alone, or on some devices.
+SOMETIMES = {
+    "customAspectRatio": "Display Mode or FMV Aspect Ratio is Custom",
+    "vrSize": "VR mode", "vrDistance": "VR mode", "vrHeight": "VR mode",
+    "shadeBoostBrightness": "Shadeboost", "shadeBoostContrast": "Shadeboost",
+    "shadeBoostSaturation": "Shadeboost", "shadeBoostGamma": "Shadeboost",
+    "sgsrSharpness": "Display upscaler is SGSR", "fsrSharpness": "Display upscaler is FSR 1",
+    "casMode": "Display upscaler is off", "casSharpness": "CAS Sharpening",
+    "overlayOpacity": "an overlay is picked",
+}
 GIVEN = {"s", "state", "settings"}  # what the tab's functions call the settings
 KINDS = {"Boolean": "bool", "Int": "int", "Float": "float", "String": "string"}
 NO_DEFAULT = frozenset({"customAspectRatio"})  # its default is a sum the source works out, 16f / 9f, so the scan has none
 SECRETS = frozenset({"localLinkRoomCode"})  # the code devices share to play together
-NOT_SECRET = frozenset({"micDevice1", "micDevice2"})  # a microphone's name, which the bug reports leave out too
+# Named like a secret, or left out of the app's bug reports as one is, and none: a microphone's name.
+NOT_SECRET = frozenset({"micDevice1", "micDevice2"})
 _SECRET_LIKE = re.compile(r"(?i:token|pass|secret|login|auth|credential|cookie|api_?key|stream_?key)|[Uu]ser")
 
 _SAVED = re.compile(r"\bMainActivityRuntime\.prefs\.edit \{ putString\(KEY_GLOBAL, \w+\.toGlobalJson\(\)\.toString\(\)\) \}")
@@ -89,12 +100,7 @@ _ENTRY = re.compile(r'"([\w.]+)" to\s+(.+)', re.DOTALL)
 _NAMED = re.compile(r'str\("([\w.]+)"\)')
 _PRESETS = re.compile(r'(\w+)\.map \{ it\.label \}(?: \+ str\("[\w.]+"\))?')  # and a choice with no value of its own
 _PRESET = re.compile(r'\w+\((-?\d+(?:\.\d+)?f), ("[^"]*")\)')
-_IF = re.compile(r"\b(?:if|for|while) ?\(")
-_ELSE = re.compile(r"\s*\belse\s+")
-_SPACE = re.compile(r"\s*")
-_RETURN = re.compile(r"(?:^|[{};)]|\?:|->|\belse)[ \t]*(return)\b(?:@(\w+))?", re.MULTILINE)  # and what it leaves by name
-_INNER = re.compile(r"\bfun \w+\(")  # a function declared inside another, which a return in it leaves
-_BODY = re.compile(r"(?:: [^={\n]+)?\s*\{")
+_RETURN = re.compile(r"\breturn\b")
 
 
 @dataclass(frozen=True)
@@ -127,7 +133,7 @@ def keys(read: Callable[[str], str], file: str, where: dict[str, str]) -> list[K
     rows = _Tab(texts, settings).rows()
     found = []
     for name, setting in settings.items():
-        if setting.type != "bool" and name not in SECRETS and _SECRET_LIKE.search(name):
+        if setting.type != "bool" and name not in SECRETS | NOT_SECRET and _SECRET_LIKE.search(name):
             raise ScanError(f"{setting.at}: {name} is named like a secret, and the scanner doesn't say whether it is one")
         key, row = Key(file, (SAVED_AS, name), setting.type, setting.default, secret=name in SECRETS), rows.get(name)
         where[key_item(file, key.key)] = f"{setting.at}, {row.at}" if row else setting.at
@@ -148,7 +154,7 @@ def _settings(text: str) -> dict[str, Setting]:
     less = _LESS.search(text)
     if less is None:
         raise ScanError(f"{SETTINGS}: toGlobalJson isn't toJson with names taken out")
-    left = {*re.findall(r'"(\w+)"', less[1]), *LEFT}
+    left = {*re.findall(r'"(\w+)"', less[1]), *SEVERAL}
     settings: dict[str, Setting] = {}
     for name, value, at in _saved(text):
         if name in settings:
@@ -216,7 +222,7 @@ class _Tab:
 
     def __init__(self, texts: dict[str, str], settings: dict[str, Setting]) -> None:
         self.texts = texts
-        self.settings, self.held = settings, {f"{setting.holder}.{setting.name}" for setting in settings.values()}
+        self.settings = settings
         entries = [_ENTRY.fullmatch(entry) for entry in kotlin.items(kotlin.declared(texts[ENGLISH], "BASE_EN", ENGLISH), ENGLISH, "mapOf") or [""]]
         if None in entries or not _ENGLISH.search(texts[ENGLISH]):
             raise ScanError(f"{ENGLISH}: the English texts aren't the map BASE_EN and LSFG_EN, so a label may be another")
@@ -230,9 +236,9 @@ class _Tab:
         tab = self._one(r"\bSettingsCategory\.(\w+) -> RendererTab\(", "the Renderer tab")
         title = self._one(r'\btitle = scopeGame\?\.title \?: (str\("[\w.]+"\))', "the settings' title")
         listed = rf'{_TABS}?\s*SettingsSection\(SettingsCategory\.{tab}, ("[\w.]+"), "[^"]*"\),?{_TABS}\s*'
-        chip = self._one(rf"\bfun settingsSections\(\) = listOf\({listed}\)", "the Renderer tab's title, in one list of tabs,")
+        chip = self._one(rf"\bfun settingsSections\(\) = listOf\({listed}\)(?!\s*[.?+])", "the Renderer tab's title, in one list of tabs,")
         self._walk("RendererTab", TAB, (self._label(title, HUB), self._label(f"str({chip})", HUB)))
-        rowless = {setting.name: name for name, setting in self.settings.items() if name not in self.found}
+        rowless = {setting.name: name for name, setting in self.settings.items() if name not in {*self.found, *LEFT}}
         for path in (TAB, BACKEND):
             for index, mentioned in self._mentioned(path):
                 if mentioned in rowless and not any(path == of and start <= index < end for of, start, end in self.left):
@@ -256,16 +262,17 @@ class _Tab:
         if path is None:
             raise ScanError(f"{TAB}: no {function}")
         text, (start, end) = self.texts[path], self.functions[path][function]
-        calls, asked = kotlin.calls(text, r"\w+", path, start, end), self._asked(path, start, end)
+        calls = kotlin.calls(text, r"\w+", path, start, end)
         sections: list[tuple[int, int, str]] = []
         for call in calls:
             if not call.name[0].isupper() and not GIVEN & {*call.positional, *call.named.values()}:
                 continue
             at = f"{path}:{kotlin.line(text, call.start)}"
             titles = above + tuple(title for first, last, title in sections if first < call.start < last)
-            rows = len(self.found)
+            before = {*self.found}
             if call.name == "CollapsibleSection" and call.block:
-                self._given(call, frozenset({"title", "initiallyExpanded"}), 1, "a section", at)
+                if others := call.others(frozenset({"title", "initiallyExpanded"}), 1):
+                    raise ScanError(f"{at}: a section is given {others}, which this scanner doesn't read")
                 sections.append((*call.block, self._label(call.argument("title", 0), at)))
             elif any(call.name in of for of in self.functions.values()):
                 self._walk(call.name, path, titles)
@@ -275,85 +282,45 @@ class _Tab:
                 self.left.append((path, call.start, call.end))
             elif call.name not in PLAIN:
                 raise ScanError(f"{at}: the Renderer tab shows {call.name}, which this scanner doesn't read")
-            if len(self.found) > rows and (doubt := self._doubt(call, calls, asked, path, function)):
-                raise ScanError(f"{at}: {call.name} may not be there: {doubt}")
+            if {*self.found} - before - {*SOMETIMES}:  # a row, or a part with one
+                if not self._straight(call, calls, text, (start, end)):
+                    raise ScanError(f"{at}: {call.name} may not be there: it isn't straight in its section")
+                if left := _RETURN.search(text, start, call.start):
+                    raise ScanError(f"{at}: {call.name} may not be there: the return of line {kotlin.line(text, left.start())} may come before it")
 
-    def _asked(self, path: str, start: int, end: int) -> dict[int, str]:
-        """What has to be so for what stands in each `if` or loop of a function, or in an `else`: the condition, by where the
-        braces open or, where there are none, where the one thing in it starts."""
-        text = self.texts[path]
-        asked = {found.end(): "an else" for found in _ELSE.finditer(text, start, end)}  # of an `if` without braces
-        for found in _IF.finditer(text, start, end):
-            closed = kotlin.close(text, found.end() - 1, path)
-            both = asked.get(found.start()), " ".join(text[found.end() : closed - 1].split())  # an `else if` rests on two
-            then = _SPACE.match(text, closed).end()
-            asked[then] = " && ".join(filter(None, both))
-            if text[then] == "{" and (other := _ELSE.match(text, kotlin.close(text, then, path))):
-                asked[other.end()] = asked[then]
-        return asked
-
-    def _doubt(self, call: kotlin.Call, calls: list[kotlin.Call], asked: dict[int, str], path: str, function: str) -> str | None:
-        """Why a row, or a part of the tab with one, may not be there. It may stand in its function, in a section, in the parts
-        the tab is drawn with (PLAIN) and in an `if` about a setting, and in nothing else; and nothing before it may leave any
-        of them. What shows while another setting is on counts as shown. What only a game's own settings show, or a debug
-        build, may never be there."""
-        text, (start, _end) = self.texts[path], self.functions[path][function]
-        blocks = {part.block[0]: part for part in calls if part.block and part.name in {"CollapsibleSection", *PLAIN}}
-        opened = kotlin.around(text, call.start, path, start + 1)
-        parts = [blocks[index] for index in opened if index in blocks]
-        for index in [index for index in opened if index not in blocks] + [part.start for part in (*parts, call)]:
-            if index in asked and not self._about_settings(asked[index], path, frozenset()):
-                return f"it rests on {asked[index]}"
-            if index not in asked and text[index] in "([{":
-                return f"it is in the {text[index]} of line {kotlin.line(text, index)}, which this scanner doesn't read"
-        inner = [(found.start(), kotlin.close(text, body.end() - 1, path)) for found in _INNER.finditer(text, start, call.start)
-                 if (body := _BODY.match(text, kotlin.close(text, found.end() - 1, path)))]
-        for found in _RETURN.finditer(text, start, call.start):
-            index, left = found.start(1), found[2] or function
-            whole = left == function and not any(first < index < last for first, last in inner)
-            if whole or any(left == part.name and part.block[0] < index for part in parts):
-                return f"the return of line {kotlin.line(text, index)} may come before it"
-        return None
-
-    def _about_settings(self, condition: str, path: str, seen: frozenset[str]) -> bool:
-        """Whether each part of a condition names a setting (`graphics.fxaa`), itself or through a `val`."""
-        if condition.startswith("remember("):  # a `val`, whose keys only say when to work it out again
-            condition = condition[kotlin.close(condition, len("remember"), path) :]
-        return all(
-            self.held & {*re.findall(r"(?=\b(\w+\.\w+))", part)}
-            or any(self._about_settings(kotlin.declared(self.texts[path], name, path), path, seen | {name}) for name in {*re.findall(r"(?<![\w.])[a-z]\w*", part)} - seen)
-            for part in re.split(r"&&|\|\||\band\b|\bor\b", condition)
-        )
+    def _straight(self, call: kotlin.Call, calls: list[kotlin.Call], text: str, body: tuple[int, int]) -> bool:
+        """Whether a row, or a part with one, stands straight in its function, and in the sections and the parts the tab is
+        drawn with (PLAIN) around it: each one step in from the brace that closes what it is in, so in no `if` or loop."""
+        parts = [part for part in calls if part.block and part.name in {"CollapsibleSection", *PLAIN} and part.block[0] < call.start < part.block[1]]
+        ends = [body[1], *(part.block[1] for part in parts)]
+        return all(kotlin.column(text, part.start) == kotlin.column(text, end - 1) + 4 for part, end in zip((*parts, call), ends))
 
     def _row(self, call: kotlin.Call, path: str, titles: tuple[str, ...], at: str) -> None:
         """Read one row. The setting it names has to be the one it changes: the name is for the app's own marks, and what a
         row changes is what counts."""
         name = kotlin.string(call.named.get("field", "")) or ""
         setting = self.settings.get(name)
-        written = self.texts[path][call.start : call.end]
-        change = rf"\b{setting.holder}\.copy\({setting.name} = " if setting else ""
-        if setting is None or not re.search(change, written):
-            raise ScanError(f"{at}: a row whose setting isn't the one it names, {name or 'none'}")
-        self._given(call, ARGUMENTS, 2, f"{name}'s row", at)  # a switch has two by their place
-        label = call.argument("label", 0)
+        text, label = self.texts[path], call.argument("label", 0)
         named = _NAMED.fullmatch(label)
         left = named is not None and named[1] in LEFT
+        changes = [copy.named[setting.name] for copy in kotlin.calls(text, "copy", path, call.start, call.end) if setting.name in copy.named] if setting else []
+        if setting is None and left:  # a row for something other than these settings
+            return
+        if setting is None or not (changes or left):
+            raise ScanError(f"{at}: a row that names {name or 'no setting'}, and doesn't change it in a way this scanner reads")
+        if not left and (others := call.others(ARGUMENTS, 2)):  # a switch has two by their place
+            raise ScanError(f"{at}: {name}'s row is given {others}, which this scanner doesn't read")
         if call.name == "ToggleRow" and not left:  # `!it` would turn its label around
             shown = re.fullmatch(rf"\w+\.{setting.holder}\.{setting.name}", call.argument("value", 1))
-            if not shown or not re.search(change + r"it\)", written):
+            if not shown or changes != ["it"]:
                 raise ScanError(f"{at}: a switch that shows or saves something other than {name} itself")
         if name in self.found:
             if left:
                 return
             raise ScanError(f"{at}: a second row for {name}, after {self.found[name].at}")
-        values = self._values(call, path, setting, written, at) if call.name.startswith("Segmented") and not left else None
+        values = self._values(call, path, setting, changes, at) if call.name.startswith("Segmented") and not left else None
         self.found[name] = Row(self._label(label, at), titles, values, at)
 
-    def _given(self, call: kotlin.Call, known: frozenset[str], places: int, what: str, at: str) -> None:
-        """Refuse an argument that isn't known: it might hide a value, or all that is in the call."""
-        if more := {*call.named} - known | {*filter(None, call.positional[places:])}:
-            raise ScanError(f"{at}: {what} is given {', '.join(sorted(more))}, which this scanner doesn't read")
-
     def _label(self, expression: str, at: str) -> str:
         """What the app shows for `str("…")` in English."""
         named = _NAMED.fullmatch(expression)
@@ -370,15 +337,14 @@ class _Tab:
         text = kotlin.string(expression)
         return self._label(expression, at) if text is None or text in self.english else text
 
-    def _values(self, call: kotlin.Call, path: str, setting: Setting, written: str, at: str) -> tuple[tuple[str, str], ...]:
+    def _values(self, call: kotlin.Call, path: str, setting: Setting, changes: list[str], at: str) -> tuple[tuple[str, str], ...]:
         """A choice's values, as they are saved, each with its label. The row shows labels, and saves the place of the one
         picked, or what is at that place in a list beside them, or the number a preset holds with its label."""
         text, held = self.texts[path], rf"\w+\.{setting.holder}\.{setting.name}"
         options, selected = call.argument("options", 1), call.argument("selectedIndex", 2)
-        changes = [copy.named[setting.name] for copy in kotlin.calls(text, "copy", path, call.start, call.end) if setting.name in copy.named]
         saves = changes[0] if len(changes) == 1 else ""
         if saves.isidentifier():  # or what the row gave that name first
-            saves = kotlin.declared(written, saves, path) or saves
+            saves = kotlin.declared(text[call.start : call.end], saves, path) or saves
         shown = kotlin.items(options, path)
         if shown:
             labels = [self._option(option, at) for option in shown]
```

- [x] **Step 4: The docs**

`docs/topics/scanning.md`:

```diff
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index 6ab36ed..c122e54 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -566,13 +566,14 @@ A system whose games each have their own size is a `PerGame`: it has `null`, and
 the game. The Jaguar is the exception: its games set their own size too, none of them 320 wide, but it's stored at the
 320x240 its core starts at (twice that in the few games it doubles by default).
 
-**What a person judges is code under review:** a core's is in its `Spec`, an app's is `FRAME` and `FRAME_AT` in its scanner.
-It's which of a core's sizes is the one a game runs at, the stated values, which of an app's settings its size depends on,
-and Dolphin's 4:3. An NTSC game is meant throughout, but for the Commodore 64: its frame is a PAL machine's, the default,
-and a game whose path says `(USA)`, `(Japan)` or `NTSC` runs on an NTSC one, 384x247 at 1.166. Where a system's games use more than one mode, the `Frame` takes one, and a comment says
-so. The PC Engine's modes in Beetle PCE Fast share their height and aspect, as the Genesis's do in Genesis Plus GX, so
-RetroArch shows them alike. In Beetle SuperGrafx and PicoDrive the aspect goes with the width. A SNES game in a hi-res
-mode keeps its aspect, but may be twice as high.
+**What a person judges is code under review:** a core's is in its `Spec`, an app's is `FRAME` in its scanner, with
+`FRAME_AT` in hakuX's and ARMSX2's. It's which of a core's sizes is the one a game runs at, the stated values, which
+settings those two sizes depend on, and Dolphin's 4:3. An NTSC game is meant throughout, but for the Commodore 64: its
+frame is a PAL machine's, the default, and a game whose path says `(USA)`, `(Japan)` or `NTSC` runs on an NTSC one,
+384x247 at 1.166. Where a system's games use more than one mode, the `Frame` takes one, and a comment says so. The PC
+Engine's modes in Beetle PCE Fast share their height and aspect, as the Genesis's do in Genesis Plus GX, so RetroArch
+shows them alike. In Beetle SuperGrafx and PicoDrive the aspect goes with the width. A SNES game in a hi-res mode keeps
+its aspect, but may be twice as high.
 
 **A config may run a system on another of reap's cores,** so each core has a frame for every system ES-DE has a command
 for it to run, not only for those it runs by default. A test holds the `Spec`s to ES-DE's stored scan: one that lists a
@@ -637,10 +638,10 @@ For each app:
      `accept` writes still loads), and neither is mistaken for an app change.
    - **A scanner problem stops the comparison:** a file the scanner needs is missing, a file doesn't
      parse, the scan finds no keys, a line that gives a size, or that one rests on, matches nothing or more
-     than it may, or a default it was read at has changed ([Native sizes](#native-sizes)), the sweep finds a file or a build it can't account for
-     ([Keeping up with releases](#keeping-up-with-releases)), or a sweep's one-go fetch fails or leaves a file
-     missing. The report shows the problem instead of a comparison, so an app that moved its files doesn't look
-     like one that removed every key.
+     than it may, or a default it was read at has changed ([Native sizes](#native-sizes)), the sweep finds a
+     file or a build it can't account for ([Keeping up with releases](#keeping-up-with-releases)), or a sweep's
+     one-go fetch fails or leaves a file missing. The report shows the problem instead of a comparison, so an
+     app that moved its files doesn't look like one that removed every key.
 5. **Accept:** writes the newest scan into `<app>.scan.json`, and the release, commit and version name
    into the mapping's `reviewed`. It writes neither file while anything is Broken, a scanner problem is
    open, or `reviewed` isn't on one line, as `reviewed: {release: ..., commit: ..., version: ...}`.
@@ -675,9 +676,10 @@ Each app's exact rule is written with its scanner.
   scanner knows which calls show a setting and what ties each to its key: for hakuX's settings screen, a property of its
   settings class; for ARMSX2's Renderer tab, the name the row gives. A row it can't read is a scanner problem, and so is a
   part of the screen it doesn't know, or a setting the screen mentions with no row for it, unless the scanner lists it with
-  a reason (`LEFT`). So is a row that may not be there: one shown on a condition that isn't about another setting, as a
-  game's own settings are. A row that has left the screen is none: its key loses its label, its values and its `menu_path`,
-  and the report says Changed.
+  a reason (`LEFT`). So is a row that doesn't stand straight in its section, or that comes after a `return`, since it may be
+  there only on some devices, or for a game's own settings; ARMSX2's scanner lists those that only wait for another setting
+  (`SOMETIMES`). A row that has left the screen is none: its key loses its label, its values and its `menu_path`, and the
+  report says Changed.
 - **State what the scanner doesn't read.** Every scanner names the storage it knows exists and
   leaves alone (`beyond`: a free-keyed file, a binds file, per-game files). A scanner whose app keeps
   settings in a mechanism with a mark in source also sweeps for it
@@ -991,10 +993,11 @@ not duplicated. `reap-scan models` isn't part of the run: it needs a device.
 | Scanner problem naming a marked file the `Spec` neither parses nor lists | reads each file it names: each becomes a code file of the `Spec`, or an unread entry with its reason |
 | Scanner problem naming a getter or setter in a file the scanner reads only for its preferences opener | reads each file it names: each becomes a code file of the `Spec`; an unread entry doesn't clear it |
 | Scanner problem naming `settings.gradle.kts` or a source set: an `include` call the sweep can't read, an `includeBuild`, no `include` call, an included module with no source set, or a source set named neither built nor unbuilt | reads the build files at the release: names the set in the `Spec`'s `built` or `unbuilt` list, or fixes the sweep's include reading |
-| Scanner problem naming a row, a part or a title of a settings screen (ARMSX2, hakuX) | reads it at that line, and teaches the scanner its shape, lists it in `LEFT` with the reason, or, where it shows no setting and no title, lists it among the parts that don't. For a row that may not be there, it finds out when it is, and teaches the scanner that condition, or that its key has no row |
+| Scanner problem naming a row, a part, a title or a setting of a settings screen (ARMSX2, hakuX) | reads it at that line, and teaches the scanner its shape, or lists it with the reason: a row it can't read, a part in another file or a setting with no row in `LEFT`; ARMSX2's setting of more than one value in `SEVERAL`, which leaves its key out; hakuX's choice whose values alone can't be read in `NO_VALUES`, so that its key keeps the label; a part that shows no setting and no title in `PLAIN` (ARMSX2) or `PARTS` (hakuX). For a row that may not be there, it finds out when it is: one that waits for another setting goes in `SOMETIMES` (ARMSX2), hakuX's goes in `LEFT`, and any other of ARMSX2's has to be taught to the scanner |
 | Scanner problem saying a setting is declared, read or written in a file the scanner doesn't read (Dolphin) | reads the file it names, and has the scanner parse it or list it as one that declares none |
 | Scanner problem saying a settings file is opened in a file the scanner doesn't know (Dolphin) | reads the file it names, lists it, and names in the scanner's `beyond` the keys it keeps there |
-| Scanner problem saying a key is gone and what replaced it may be a secret (Dolphin) | finds the key's new name in the source and marks that one secret, or drops the entry |
+| Scanner problem saying a key is gone and what replaced it may be a secret (Dolphin, Flycast, ARMSX2) | finds the key's new name in the source and marks that one secret, or drops the entry |
+| Scanner problem saying a key is named like a secret, or left out of the app's bug reports (PPSSPP, Flycast, ARMSX2) | reads what the key holds, and lists it in the scanner's `SECRETS`, or as none: in ARMSX2's `NOT_SECRET`, or, for the other two, by narrowing the names they look for |
 | Scanner problem saying the Android app names hotkeys, or a pad has default binds (Dolphin) | reads where they are kept, and changes the mapping with the scanner |
 | Scanner problem saying a line that gives a size, or that one rests on, matches nothing, more than one place, or different numbers (PPSSPP, Dolphin, Flycast, hakuX, ARMSX2) | reads how the source works the size out now, and fixes the `Frame`: its pattern, or its stated value and lines |
 | Scanner problem saying the 1x size is the one with a setting at a default that has changed (hakuX, ARMSX2) | works out the size at the new default, and fixes the `Frame` and its `FRAME_AT` |
```

- [x] **Step 5: Run the four files again.** Expected: 249 passed.

- [x] **Step 6: Prove that no fact moved**

```bash
uv run reap-scan apps scan armsx2 hakux --reviewed
```

Expected: both reproduce their stored scan, and `git status` shows neither changed.

- [x] **Step 7: Run the suite on both Pythons.** Expected: 2058 passed, 1 skipped.

- [x] **Step 8: Commit:** `git commit -m "hakuX's and ARMSX2's scanners: a stop the docs can clear, and one rule for where a row may stand"`

---

### Task 8: Close the run

- [x] **Step 1: Read the affected files end to end,** and check the docs from Task 1 against what was built. Correct any
  sentence that says more than the code does.
- [x] **Step 2: The backlog.**
  - Remove the three this plan closes, named in "Before Task 1".
  - The six of 2026-12-23, display plan 3 → display plan 4, stay.
  - Add whatever the run left.
- [x] **Step 3: The records.** The run's task file: its status, its `Updated:` stamp and its progress match what happened.
  This plan's Status says it is built; the design view no longer says nothing is.
- [x] **Step 4: Commit:** `git commit -m "display plan 3 run: the record and the backlog"`
- [x] **Step 5: Report** to the user: what each stored scan gained, anything that differs from this plan and why, and what is
  in the backlog. The branch waits for their word to merge.

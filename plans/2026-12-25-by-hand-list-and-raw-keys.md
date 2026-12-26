# By-Hand List and Raw Keys Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `reap by-hand` lists everything that is yours to do on a device whenever you ask, and a key under `apps.<app>.raw` is
written where adb can, else asked of you.

**Architecture:** A raw key becomes what a setting becomes, a `KeyChange` or an `Instruction`, in one new module
(`reap.settings.raw`), and `app_wanted` puts it over the settings that write the same key; everything after that (files, read-back,
originals, first runs, records) is the route that is there. For the by-hand list, each step's plan carries all it asks of you
(`StepPlan.asked`), told before or not, and the pipeline prints it.

**Tech Stack:** Python 3.11+, pytest, uv. No new dependency.

**Spec:** `plans/2026-12-25-by-hand-list-and-raw-keys-design.md`; the user chose 1A and 2A on 2026-12-25.

**Tried:** each task was run on a scratch copy of `main` at `e57f6ad`, whole suite after each: 2,501, 2,509 and 2,514 passed, 1 skipped,
on 3.13; the last also on 3.11. The diffs below are those runs' own.

**Built** on 2026-12-25 over `main` at `db723ee`, as `c4636bf` and `4cb1040`. The diffs below are the first version: the code in those
commits also has the refit and the pre-flight's fixes, listed in `tasks/2026-12-25-by-hand-list-and-raw-keys.md`. One claim below was wrong:
a raw `video_driver` did not reach a core's or a system's look by itself.

## Pieces and flow

```
config.yaml  apps.<app>.raw ── validate: known key, right type, not one of the three refused kinds
                                   │
                         raw_wanted(app, raw, scan)
                file adb can write │ private file
                     KeyChange ◄───┴───► Instruction, or a Note where the scan has no name for it
                                   │
     app_wanted: settings ──► _with_raw: raw over a setting for the same key ──► one action per input
                                   │                       │
                         the app's own file          a core's or system's file: only raw keys that beat a
                                   │                 built-in setting; your own value there stands
                                   ▼
                 _files ► plan's lines ► rewrite, read back        instructions ► plan (once each)
                                                                               └► StepPlan.asked ► reap by-hand (always)
```

No file schema changes: `raw` keeps its shape, and `state.json` gains only records under a new form of label,
`settings.<app>.listed["raw[<file>/<key path>]"]`.

## Decided here, not by the user
- `reap by-hand` exits 0, or 1 when part of the plan failed; never 2. It takes `-d` and `--all`, and works out the whole plan.
- It includes the Obtainium tap and an app you must open once. The reminder in `plan` doesn't count the Obtainium tap, or every
  device would have one for good.
- Numbers compare as numbers for every key, a setting's too, to six places.
- The refusals: a key that moves a folder reap has a setting for, a look's switch, a `picker_uri`; a space at either end of an INI
  value; a double quote in RetroArch's cfg, whose parser ends the value there (`src/reap/appdata/presets.py:45`).

## Global Constraints
- Docs change in the task that changes the behaviour, spec first; they hold current facts only.
- The settings code names no app. Nothing a person types into a data file states a fact about an app.
- Tests check behaviour; none restates data or compares a whole expected output.
- No `format` number is bumped.
- Never run `adb`, or any `reap` command that reaches a device. Tests use the fakes.
- Commit messages are one subject line, no trailers. Never push, merge or rebase.
- In a copy of this folder, delete `.venv` first: a copied one runs the original's code.
- Both suites: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`.

## Review Focus
1. A raw key set back to what the app starts with, after reap asked you for another value: the step to go back is listed.
2. A raw key in a chipset or model profile, and one overridden by a more specific tier: one line, the winning value.
3. A raw key in a file the app hasn't made yet: it waits as a setting does, and `reap by-hand` says to open the app.
4. `apps.<app>.raw` for an app this device doesn't have: nothing, no crash.
5. A list key by its number (`Recent: {FileName2: x}`): written under its number.

Task 2's Step 5 is a test for each.

## Refit once the settings fixes are in `main`
Tried on that thread's branch at `85fdb15`: every hunk applies but five, and with those left out two tests fail, as they should.
- `src/reap/settings/files.py`, `same`: its last line changed. Keep that thread's rule, and compare through `same_value`.
- `src/reap/settings/scoped.py`: the imports, the `_core_files` call, its signature and the block after `ours.add(path)`. Same edits,
  new surroundings.
- Read that thread's changes to `_with_settings`, `_level_notes` and the shader notes before Task 2: a raw `video_driver` goes through
  `wanted`, so the notes on a look judge by it.
- Doc hunks: spec.md's Status and writing.md's file route are the likely ones to have moved.

## Backlog
Lines in `tasks/backlog.md` that this closes; remove each in Task 3: 2026-12-22 hakux-plan (`apps.<app>.raw` never written);
2026-10-18 watermelonds-rc3 (`string_set`: only private files hold one, so it's text for a person); 2026-12-22 flycast design (a raw
`true`); "INI values are trimmed by the key regex"; 2026-12-22 armsx2 run (`raw` never written or mentioned); 2026-12-24 rp5-run (a
by-hand line is listed once).
Add: a raw key that moves a folder reap has no setting for (`rgui_config_directory`) needs a second run for what goes in the new
folder, and `plan` doesn't say so; the note for a look that can't load advises `display.backend`, which a raw `video_driver` beats.
Touches the plan's files and stays: 2026-12-22 hakux-run (`plan` lists by-hand lines before the pick; `reap by-hand` puts the pick
first); 2026-12-22 hakux-run (a line recorded by its text alone, so a changed controller mode says nothing).

---

### Task 1: What a raw key's value is, and which keys are refused

**Files:** Modify `src/reap/appdata/scan.py`, `src/reap/appdata/mapping.py`, `src/reap/appdata/__init__.py`,
`src/reap/config/validate.py`, `src/reap/settings/files.py` (`same`), `docs/architecture.md`, `docs/topics/configuration.md`,
`docs/topics/writing.md`. Create `tests/test_settings_raw.py`. Test: `tests/test_validate.py`.

**Interfaces — Produces:** `raw_text(facts: Facts, key: Key, value: Any) -> str`; `same_value(key: Key | None, one: str, other: str) -> bool`;
`raw_refusal(app: str, mapping: Mapping | None, facts: Facts, key: Key) -> str | None`, all from `reap.appdata`.

- [ ] **Step 1:** apply the doc and test hunks of the diff below. Run `uv run pytest -q tests/test_settings_raw.py tests/test_validate.py`.
  Expected: an import error for `raw_text`, and the six refusal cases fail.
- [ ] **Step 2:** apply the `src/` hunks. The same command passes.
- [ ] **Step 3:** both suites. Expected on `e57f6ad`: 2,501 passed, 1 skipped.
- [ ] **Step 4:** commit: `Raw keys: spelled as the app writes them, numbers compared as numbers, three kinds refused`.

````diff
diff --git a/docs/architecture.md b/docs/architecture.md
index a838cfd..46782e8 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -63,9 +63,9 @@ pack release ──────fetch──────────────
 | `context.py` | `Context`: workspace, adb, http, output streams, the yes/no prompt | |
 | `net.py` | `Http`: HTTPS only, browser headers, `GITHUB_TOKEN`, conditional downloads | [pack.md](topics/pack.md#http) |
 | `appdata/__init__.py` | the names the rest of reap imports, all from `reap.appdata`; the modules below are the package's own business | |
-| `appdata/scan.py` | the stored scans, `data/apps/<app>.scan.json`: the closed schema (`Place`, `Key`, `Facts`, `Scan`, `StoredScan`), reading them (`load_stored`) and writing them deterministically (`dump_stored`, `save_stored`); what is asked of the facts (`own_files`, `raw_files`, `data_folder_moves`, `you_pick`, `find_key`, `check_raw_value`), and how the app writes a value in a key (`bool_words`, `spelled`) | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
+| `appdata/scan.py` | the stored scans, `data/apps/<app>.scan.json`: the closed schema (`Place`, `Key`, `Facts`, `Scan`, `StoredScan`), reading them (`load_stored`) and writing them deterministically (`dump_stored`, `save_stored`); what is asked of the facts (`own_files`, `raw_files`, `data_folder_moves`, `you_pick`, `find_key`, `check_raw_value`), how the app writes a value in a key (`bool_words`, `spelled`, `raw_text`), and whether two texts are one value to it (`same_value`) | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
 | `appdata/settings.py` | the settings list, `data/settings.json` (`Setting`, with `rule_for`, the rule that works a derived value out; `load_settings`), the rules' names (`RULES`), and a shader name's form (`shader_name`; `NO_SHADER`, the value for none) | [settings.md](topics/settings.md#how-a-setting-is-defined) |
-| `appdata/mapping.py` | the mappings, `data/apps/<app>.yaml`: their schema (`Mapping`, `Route`, `Binds`, `DeviceKey`, `FirstRun`, `Chords`, `Refusal`, `SystemFiles`, `SystemFeed`, `NeededFile`, `ByHand`, `Emulator`, `Shader`, `KeyRef`), reading them (`load_mapping`), their one `reviewed` line (`save_reviewed`), the keys a mapping uses and those it sends you to (`uses`, `shows`), and `check_mapping`, what a mapping names against the stored scan and the settings list | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
+| `appdata/mapping.py` | the mappings, `data/apps/<app>.yaml`: their schema (`Mapping`, `Route`, `Binds`, `DeviceKey`, `FirstRun`, `Chords`, `Refusal`, `SystemFiles`, `SystemFeed`, `NeededFile`, `ByHand`, `Emulator`, `Shader`, `KeyRef`), reading them (`load_mapping`), their one `reviewed` line (`save_reviewed`), the keys a mapping uses and those it sends you to (`uses`, `shows`), `raw_refusal`, why a raw key can't be set, and `check_mapping`, what a mapping names against the stored scan and the settings list | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
 | `appdata/model.py` | the models' stored facts, `data/models/`: a file's two blocks (`StoredModel`; `model_from`), writing them deterministically (`dump_model`, `save_model`), and reading them back, refusing a file edited by hand (`load_model`) | [scanning.md](topics/scanning.md#the-facts) |
 | `appdata/controller.py` | a model's controller facts: their closed schema (`Controller`, `Switch`, `Arrangement`, `Pad`, `Signal`; `controller_from`) and a profile's `controller` block (`controller_json`) | [scanning.md](topics/scanning.md#the-facts), [devices.md](topics/devices.md#controllers) |
 | `appdata/screen.py` | a model's screen facts: their closed schema (`ScreenFacts`, `Screen`; `screen_from`), a profile's `screen` block (`screen_json`), and a refresh rate as reap stores it (`stored_rate`) | [devices.md](topics/devices.md#screens) |
diff --git a/docs/topics/configuration.md b/docs/topics/configuration.md
index fe68592..bac4386 100644
--- a/docs/topics/configuration.md
+++ b/docs/topics/configuration.md
@@ -203,7 +203,11 @@ reap validates each tier and each device's merged result before doing anything:
     for a float, one of the key's values for an enum, a list of text for a string set (empty allowed), and a
     single value, written as text, for anything else.
     In a file that keeps one key per line (RetroArch's cfg, INI, ES-DE's `es_settings.xml`), text with a line
-    break, such as a YAML block scalar (`|`), is refused.
+    break, such as a YAML block scalar (`|`), is refused. So is text that starts or ends with a space in an INI
+    file, and a double quote in RetroArch's cfg, where the app would read another value.
+  - Three kinds of key are refused, each with what to set instead
+    ([settings.md](settings.md#an-apps-own-keys)): one that moves a folder reap has a setting for, the switch a look
+    goes with, and one that names a folder or file only a pick grants.
     Hexadecimal digits must be text, so quote them, because YAML reads `0x1F` as a number. Likewise an
     unquoted `off`, `on`, `yes` or `no` reads as true or false, and a bare number or `0x…` as a number, so
     quote such a value when it is meant as text, such as an enum's `off`.
@@ -270,7 +274,7 @@ A raw key that the app's stored scan marks `secret` shows `(secret)` instead of
 | `apps.<app>.install` | bool | `false` (`true` for Obtainium) | Install even when no enabled system uses this app. |
 | `apps.<app>.hold` | bool | `false` | Never upgrade this app. |
 | `apps.<app>.settings` | the keys of `settings` | none | Settings for this app only ([settings.md](settings.md#overrides-for-one-app-core-or-system)). |
-| `apps.<app>.raw` | map: file, then key path | none | The app's own keys; checked and shown, not written yet ([settings.md](settings.md#an-apps-own-keys)). |
+| `apps.<app>.raw` | map: file, then key path | none | The app's own keys ([settings.md](settings.md#an-apps-own-keys)). |
 | `apps.<app>.data_folder` | path, relative to `device.storage` unless it starts with `/` | none | The app's own data folder, for an app that lets it move ([settings.md](settings.md#an-apps-data-folder)). |
 | `cores.<core>.builds` | list of `{id, min_gles}` | `[{id: <core>}]` | Buildbot builds, in order of preference ([retroarch.md](retroarch.md#build-choice)). |
 | `cores.<core>.settings` | the keys of `settings` | none | Settings for this core only. |
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
index e2874a7..e709da6 100644
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -158,7 +158,8 @@ A route that waits on you makes `apply` exit 2 ([cli.md](cli.md#exit-codes)).
    which drops an unbound name from `controls.ini` when it saves, and RetroArch's unset binds both settle.
    In a file of a core, a folder or a system, it compares first as what applies without the file: the
    wanted value of the file below it, or, in ES-DE's gamelist, the label of the system's default command.
-   Such a file that isn't there is compared the same way, key by key. `plan` lists every key that differs.
+   Such a file that isn't there is compared the same way, key by key. `plan` lists every key that differs. A number is
+   compared as one, to six decimal places, since an app saves it in a form of its own: `0.75` is `0.750000`.
    A secret key's values print as `(secret)`.
 5. **Write it,** in `apply`:
    1. check that what the plan predicted still holds: the app is installed and the file is still
diff --git a/src/reap/appdata/__init__.py b/src/reap/appdata/__init__.py
index 123698e..2b1054f 100644
--- a/src/reap/appdata/__init__.py
+++ b/src/reap/appdata/__init__.py
@@ -54,6 +54,7 @@ from reap.appdata.mapping import (
     SystemFiles,
     check_mapping,
     load_mapping,
+    raw_refusal,
     save_reviewed,
 )
 from reap.appdata.model import MODEL_FORMAT, StoredModel, dump_model, load_model, model_from, save_model
@@ -106,6 +107,8 @@ from reap.appdata.scan import (
     place_item,
     place_json,
     raw_files,
+    raw_text,
+    same_value,
     save_stored,
     spelled,
     system_item,
diff --git a/src/reap/appdata/mapping.py b/src/reap/appdata/mapping.py
index f39b1b3..94488ee 100644
--- a/src/reap/appdata/mapping.py
+++ b/src/reap/appdata/mapping.py
@@ -17,7 +17,7 @@ from typing import Any
 import yaml
 
 from reap.appdata.common import BUTTONS, SLOTS, _check, _path, _write_atomic, text
-from reap.appdata.scan import Key, StoredScan, bool_words, data_folder_moves, find_key, own_files, you_pick
+from reap.appdata.scan import Facts, Key, StoredScan, bool_words, data_folder_moves, find_key, own_files, you_pick
 from reap.appdata.settings import Setting
 from reap.errors import ConfigError
 
@@ -739,6 +739,23 @@ def _shader_problems(mapping: Mapping, facts: Any, own: dict, settings: dict[str
     return problems
 
 
+def raw_refusal(app: str, mapping: Mapping | None, facts: Facts, key: Key) -> str | None:
+    """Why `apps.<app>.raw` can't set a key, with what to set instead; None when it can (docs/topics/settings.md#an-apps-
+    own-keys). A folder only a pick grants; a key that moves a folder reap has a setting for, which also makes the folder
+    and says what is left behind; and the switch a look goes with."""
+    if key.type == "picker_uri":
+        return "only a pick in the app grants what this key names, so writing it does nothing"
+    for place in facts.places.values():
+        if key.list_ is None and any(mover.by == "key" and (mover.file, mover.key) == (key.file, key.key) for mover in place.moved_by):
+            if place.purpose in ("roms", "saves", "states"):
+                return f"this key moves the app's {place.purpose} folder; set apps.{app}.settings.folders.{place.purpose}"
+            if place.purpose == "data":
+                return f"this key moves the app's data folder; set apps.{app}.data_folder"
+    if mapping is not None and mapping.shader is not None and mapping.shader.switch == KeyRef(key.file, key.key):
+        return f"reap turns shaders on and off with a look; set apps.{app}.settings.{mapping.shader.setting}"
+    return None
+
+
 def check_mapping(mapping: Mapping, stored: StoredScan | None, settings: dict[str, Setting]) -> None:
     """Check what the mapping names against the app's stored scan and the settings list: every setting, file and
     key it names exists, and its values fit the setting. Every problem is listed in one ConfigError."""
diff --git a/src/reap/appdata/scan.py b/src/reap/appdata/scan.py
index 2805a06..b180ed7 100644
--- a/src/reap/appdata/scan.py
+++ b/src/reap/appdata/scan.py
@@ -11,6 +11,7 @@ from __future__ import annotations
 
 import json
 import re
+from collections import Counter
 from dataclasses import dataclass, field
 from pathlib import Path
 from typing import Any
@@ -670,6 +671,37 @@ def spelled(key: Key, value: Any) -> str:
     return key.written_as.replace("{value}", written).replace("{label}", labels[written] or "")
 
 
+def raw_text(facts: Facts, key: Key, value: Any) -> str:
+    """A value of `apps.<app>.raw`, checked by check_raw_value, as the app writes it in `key`. True or false in a key whose
+    source gives no default is spelled as most of its file's other keys are. A list of text is for a person to read: no
+    file reap writes holds one."""
+    if isinstance(value, list):
+        return ", ".join(value)
+    if isinstance(value, bool):
+        if key.type != "bool":
+            return spelled(key, text(value))
+        if bool_words(key) is None:
+            words = Counter(found for other in facts.keys if other.file == key.file and (found := bool_words(other)))
+            if words:
+                return words.most_common(1)[0][0][0 if value else 1]
+            return text(value)
+    return spelled(key, value)
+
+
+def same_value(key: Key | None, one: str, other: str) -> bool:
+    """Whether two texts are one value to the app: a number by what it says, since an app writes its own form of it
+    (RetroArch saves 0.75 as 0.750000), to the six places the shortest of those forms keeps; anything else as text."""
+    if one == other or key is None or key.type not in ("int", "float", "hex"):
+        return one == other
+    try:
+        if key.type == "float":
+            return abs(float(one) - float(other)) < 1e-6
+        base = 16 if key.type == "hex" else 10
+        return int(one, base) == int(other, base)
+    except ValueError:
+        return False
+
+
 _HEX = re.compile(r"^(0x)?[0-9A-Fa-f]+$")
 # reap's handler keeps one key per line in each
 _LINE_FORMATS = ("retroarch_cfg", "ini", "es_settings_xml", "es_gamelist_xml", "flycast_mapping", "shader_preset")
@@ -683,6 +715,10 @@ def check_raw_value(key: Key, value: Any, format: str | None = None) -> str | No
     writes as text. In a file whose `format` keeps one key per line, text holds no line break."""
     if format in _LINE_FORMATS and isinstance(value, str) and ("\n" in value or "\r" in value):
         return "a value on a line format can't hold a line break"
+    if format == "ini" and isinstance(value, str) and value != value.strip():
+        return "a value in an INI file can't start or end with a space"
+    if format == "retroarch_cfg" and isinstance(value, str) and '"' in value:
+        return "a value in this file can't hold a double quote"
     if key.type == "bool":
         return None if isinstance(value, bool) else "expected true or false"
     if key.type == "int":
diff --git a/src/reap/config/validate.py b/src/reap/config/validate.py
index 73affe5..71ff4b1 100644
--- a/src/reap/config/validate.py
+++ b/src/reap/config/validate.py
@@ -21,6 +21,7 @@ from reap.appdata import (
     load_settings,
     no_folder,
     raw_files,
+    raw_refusal,
     resolve_preset,
     screen_from,
     shader_name,
@@ -318,6 +319,10 @@ def _check_raw(value, here, app, problems, apps) -> None:
     if stored is None:
         problems.add(f"{path}: `{app}` has no stored scan, so it takes no raw keys")
         return
+    try:
+        mapping = apps.mapping(app)
+    except ConfigError:  # one that doesn't load is that app's problem in `plan`
+        mapping = None
     files = raw_files(stored.facts)
     for file, keys in value.items():
         if file not in files:
@@ -326,13 +331,15 @@ def _check_raw(value, here, app, problems, apps) -> None:
             problems.add(f"{path}.{file}: expected a map")
         else:
             paths = [key.key for key in stored.facts.keys if key.file == file]
-            _check_raw_level(keys, f"{path}.{file}", (), stored.facts, file, paths, problems, files[file].format)
+            _check_raw_level(keys, f"{path}.{file}", (), stored.facts, file, paths, problems, files[file].format,
+                             lambda key: raw_refusal(app, mapping, stored.facts, key))
 
 
-def _check_raw_level(level, path, prefix, facts, file, paths, problems, format) -> None:
+def _check_raw_level(level, path, prefix, facts, file, paths, problems, format, refusal) -> None:
     """The names at key path `prefix` of a raw file: each a key, whose value is checked by its type and the file's
     `format`, or a section that some key path goes on into, checked a level down. `paths` are the file's key paths;
-    an unknown name is hinted among their next parts after `prefix`, a list key's as stored (`FileName{n}`)."""
+    an unknown name is hinted among their next parts after `prefix`, a list key's as stored (`FileName{n}`). `refusal`
+    says why reap won't set a key it knows."""
     for part, value in level.items():
         full = prefix + (part,)
         key = find_key(facts, file, full)
@@ -342,11 +349,11 @@ def _check_raw_level(level, path, prefix, facts, file, paths, problems, format)
         elif key is not None:
             if isinstance(value, dict):
                 problems.add(f"{path}: `{part}` is a key, not a section")
-            elif (message := check_raw_value(key, value, format)) is not None:
+            elif (message := refusal(key) or check_raw_value(key, value, format)) is not None:
                 problems.add(f"{path}.{part}: {message}")
         elif any(len(other) > len(full) and other[: len(full)] == full for other in paths):
             if isinstance(value, dict):
-                _check_raw_level(value, f"{path}.{part}", full, facts, file, paths, problems, format)
+                _check_raw_level(value, f"{path}.{part}", full, facts, file, paths, problems, format, refusal)
             else:
                 problems.add(f"{path}: `{part}` is a section, not a key")
         else:
diff --git a/src/reap/settings/files.py b/src/reap/settings/files.py
index 9151cea..d7ab60b 100644
--- a/src/reap/settings/files.py
+++ b/src/reap/settings/files.py
@@ -11,7 +11,7 @@ import tempfile
 from dataclasses import dataclass, field
 from pathlib import Path
 
-from reap.appdata import Facts, Key, Mapping, find_key
+from reap.appdata import Facts, Key, Mapping, find_key, same_value
 from reap.device.adb import DeviceLike, MissingFile
 from reap.errors import DeviceError
 from reap.settings.formats import Document, FormatError, parse
@@ -193,7 +193,7 @@ class Reads:
 def same(current: str | None, wanted: str, stored: Key | None, unbound: str | None, below: str | None = None) -> bool:
     """Whether a key holds the wanted value already (design decision 6): an absent key reads as `below` (the file
     below's wanted value, in a scoped file that layers on another), else as the stored key's default, else, for a
-    button or binding key, as the mapping's unbound; else it never matches."""
+    button or binding key, as the mapping's unbound; else it never matches. A number is compared as one (same_value)."""
     if current is None and below is not None:
         current = below
     elif current is None and stored is not None:
@@ -201,7 +201,7 @@ def same(current: str | None, wanted: str, stored: Key | None, unbound: str | No
             current = stored.default
         elif stored.type in ("button", "binding"):
             current = unbound
-    return current is not None and current == wanted
+    return current is not None and same_value(stored, current, wanted)
 
 
 def rewrite(dev: DeviceLike, file: FileWork, facts: Facts, original: Path, tmp: Path) -> str | None:
diff --git a/tests/test_settings_raw.py b/tests/test_settings_raw.py
new file mode 100644
index 0000000..bd13963
--- /dev/null
+++ b/tests/test_settings_raw.py
@@ -0,0 +1,24 @@
+"""An app's own keys from the config, `apps.<app>.raw` (docs/topics/settings.md#an-apps-own-keys), with the shipped facts."""
+
+import pytest
+
+from reap.appdata import Apps, find_key, raw_text, same_value
+
+
+@pytest.mark.parametrize("app, key, value, written", [
+    ("ppsspp", ("General", "GridView4"), True, "True"),  # no stored default: spelled as the file's other keys are
+    ("retroarch", ("audio_respect_silent_mode",), False, "false"),
+    ("flycast", ("config", "rend.WideScreen"), True, "yes"),
+    ("ppsspp", ("Graphics", "GraphicsBackend"), 3, "3 (VULKAN)"),  # the app's own form of a choice
+])
+def test_a_raw_value_is_spelled_as_the_app_writes_it(app, key, value, written):
+    facts = Apps().stored(app).facts
+    stored = next(each for each in facts.keys if each.key == key)
+    assert raw_text(facts, stored, value) == written
+
+
+def test_a_number_is_one_value_in_any_of_its_forms():
+    facts = Apps().stored("retroarch").facts
+    scale, smooth = find_key(facts, "retroarch.cfg", ("menu_scale_factor",)), find_key(facts, "retroarch.cfg", ("video_smooth",))
+    assert same_value(scale, "0.750000", "0.75") and not same_value(scale, "0.750000", "0.76")
+    assert not same_value(scale, "default", "0.75") and not same_value(smooth, "1", "true")
diff --git a/tests/test_validate.py b/tests/test_validate.py
index 1b66b34..255c9ba 100644
--- a/tests/test_validate.py
+++ b/tests/test_validate.py
@@ -296,6 +296,25 @@ def test_a_raw_string_with_a_line_break_is_refused_on_a_line_format():
     assert "apps.ppsspp.raw.ppsspp.ini.Achievements.AchievementsHost: a value on a line format can't hold a line break" in message
 
 
+@pytest.mark.parametrize("app, file, keys, why", [
+    ("retroarch", "retroarch.cfg", {"savefile_directory": "/x"},
+     "savefile_directory: this key moves the app's saves folder; set apps.retroarch.settings.folders.saves"),
+    ("flycast", "emu.cfg", {"config": {"Dreamcast.VMUPath": "/x"}},
+     "config.Dreamcast.VMUPath: this key moves the app's saves folder; set apps.flycast.settings.folders.saves"),
+    ("retroarch", "retroarch.cfg", {"video_shader_enable": True},
+     "video_shader_enable: reap turns shaders on and off with a look; set apps.retroarch.settings.display.shader"),
+    ("dolphin", "Dolphin.ini", {"General": {"ISOPath0": "content://x"}},
+     "General.ISOPath0: only a pick in the app grants what this key names, so writing it does nothing"),
+    ("ppsspp", "ppsspp.ini", {"SystemParam": {"NickName": " x"}},
+     "SystemParam.NickName: a value in an INI file can't start or end with a space"),
+    ("retroarch", "retroarch.cfg", {"netplay_nickname": 'a"b'},
+     "netplay_nickname: a value in this file can't hold a double quote"),
+])
+def test_a_raw_key_or_value_that_would_do_harm_or_nothing_is_refused(app, file, keys, why):  # the shipped facts
+    message = problems({"apps": {app: {"raw": {file: keys}}}})
+    assert f"apps.{app}.raw.{file}.{why}" in message
+
+
 def test_a_scoped_file_takes_no_raw_keys(apps):
     # FACTS' gamelist.xml has its own keys but scope: system, so only the scope rule can refuse it
     message = problems({"apps": {"retroarch": {"raw": {"gamelist.xml": {"alternativeEmulator": {"label": "x"}}}}}}, apps=apps)
````

---

### Task 2: Raw keys written, or asked of you

**Files:** Create `src/reap/settings/raw.py`. Modify `src/reap/settings/wanted.py`, `step.py`, `scoped.py`, `files.py`, `docs/spec.md`,
`docs/architecture.md`, `docs/topics/settings.md`, `docs/topics/writing.md`. Test: `tests/test_settings_raw.py`.

**Interfaces — Consumes:** Task 1's three functions. **Produces:** `raw_wanted(app, raw, stored) -> list[KeyChange | Instruction | Note]`;
`Instruction.ref: tuple[str, tuple[str, ...]] | None`; `app_wanted(..., raw=None, level=False)`; `AppWork.raw: list[KeyChange]`.

- [ ] **Step 1:** apply the doc and test hunks. Run `uv run pytest -q tests/test_settings_raw.py`. Expected: the eight new tests fail (no
  `set` line, no step, no note for a raw key).
- [ ] **Step 2:** apply the `src/` hunks. The same command passes.
- [ ] **Step 3:** both suites. Expected on `e57f6ad`: 2,509 passed, 1 skipped.
- [ ] **Step 4:** plant each fault, one at a time, and see a test fail; put it back: `_with_raw` returning `items`; `level=True` left out in
  `_levels`; `same_value` comparing text only; `where.startswith` never true; `(secret)` replaced by the value.
- [ ] **Step 5:** a test for each line of Review Focus, in `tests/test_settings_raw.py`, asserting what that line says.
- [ ] **Step 6:** commit: `An app's own keys are written where adb can, and asked of you where it can't`.

````diff
diff --git a/docs/architecture.md b/docs/architecture.md
index 46782e8..7903313 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -116,7 +116,8 @@ pack release ──────fetch──────────────
 | `obtainium/step.py` | `ObtainiumImportStep` | [Steps](#steps) |
 | `settings/formats.py` | the format handlers (`retroarch_cfg`, `ini`, `es_settings_xml`, `es_gamelist_xml`, `flycast_mapping`, `shader_preset`): `parse` a file's bytes into a `Document` that reads, changes and adds keys and renders every other line, ending and byte as it was; a `shader_preset` only reads, since a preset is written whole; `FormatError` | [writing.md](topics/writing.md#encoders-and-formats) |
 | `settings/encoders.py` | the encoders, one handler per `ENCODERS` name in `HANDLERS` (`text`, `keycode`, `device_name`, `ppsspp_binding`, `dolphin_expression`, `flycast_binding`): `encode` a value or a slot from the route's `values`, the mapping's `unbound` and the arrangement's slots and pad; `_axis_first`, a slot that sends a key and an axis as its axis, for the encoders that write it so; `Unencodable`, whose message is the plan's note | [writing.md](topics/writing.md#encoders-and-formats), [scanning.md](topics/scanning.md#appyaml-the-mapping) |
-| `settings/wanted.py` | each app's wanted values: `app_wanted` puts the values in effect through the mapping's routes, the hotkey shape (modifier, chords or neither), the device key and the bind slots, swapped by `SWAP` for `controls.layout: nintendo`, each input given to one of them where the app takes one action for it (`_one_action_each`), giving `KeyChange`s, `Instruction`s and `Note`s; a `by_hand` block's one instruction per setting, its ROM and system-files folders its systems' own; `join_and` and `join_or`, a list in words; `arrangement_for`, the arrangement the binds use; `absolute`, a path of yours on the device, and `your_folder`, a `folders.*` value there, or None for `none`; `Scoped`, which file of a scoped place a change is for (the values that fill its path's placeholders), carried by a `KeyChange` with `below`, what a key the file doesn't hold compares as; `rescope`, an app's changes moved to a core's or a content folder's file; `frontend_changes`, a frontend's emulator label for each enabled system | [writing.md](topics/writing.md#routes), [writing.md](topics/writing.md#hotkeys), [writing.md](topics/writing.md#controller-binds), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
+| `settings/wanted.py` | each app's wanted values: `app_wanted` puts the values in effect through the mapping's routes, the hotkey shape (modifier, chords or neither), the device key and the bind slots, swapped by `SWAP` for `controls.layout: nintendo`, the app's own keys from the config over the settings that write the same ones (`_with_raw`), each input given to one of them where the app takes one action for it (`_one_action_each`), giving `KeyChange`s, `Instruction`s and `Note`s; a `by_hand` block's one instruction per setting, its ROM and system-files folders its systems' own; `join_and` and `join_or`, a list in words; `arrangement_for`, the arrangement the binds use; `absolute`, a path of yours on the device, and `your_folder`, a `folders.*` value there, or None for `none`; `Scoped`, which file of a scoped place a change is for (the values that fill its path's placeholders), carried by a `KeyChange` with `below`, what a key the file doesn't hold compares as; `rescope`, an app's changes moved to a core's or a content folder's file; `frontend_changes`, a frontend's emulator label for each enabled system | [writing.md](topics/writing.md#routes), [writing.md](topics/writing.md#hotkeys), [writing.md](topics/writing.md#controller-binds), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
+| `settings/raw.py` | an app's own keys from the config, `raw_wanted`: each a `KeyChange` for a file adb can write, else an `Instruction`, or a `Note` where reap doesn't know the app's name for it | [writing.md](topics/writing.md#an-apps-own-keys) |
 | `settings/rules.py` | the rules that work a derived value out, one handler per `RULES` name in `HANDLERS` (`integer_fit`, `resolution_fit`): `work_out` gives a `Derived` (the plain value and why) from a `Fit` (the screen, the native size, and why that isn't known where it should be) and the values in effect; `screen_of` and `app_fit` give a device's screen and an app's `Fit`, and `for_route` what the app's own setting goes up to; `answers` is what each app's rules come to, for `config show` | [settings.md](topics/settings.md#values-reap-works-out) |
 | `settings/places.py` | each place of an app: `locate` says where it is now (`Located`: a key reap reads, your folder among the picks in a list key, the grant table, its `at` here, or its marker in the folders reap knows about), a scoped place's one file at a time, from an `AppContext` (the app's facts, its access, the keys read, its grants, the device's paths, where reap last found it, the pad's name); `named_after_pad`, whether a file has the pad's name in its path; `switched_off`, the key that keeps a place out of use here, with its value, and `conditions`, the keys a place is in use under, both judged, as `locate` is, by values `Given` for the level a scoped file is for where there are any; `move` gives the first mover that works here as a `KeyChange`, an `Instruction` or a `Note`; `is_default`, whether the app uses a folder for a place by itself; `_picked`, the folders the app holds by a pick reap can read, and `holds_instead`, those of them reap knows by name and the app isn't asked for; `FolderMove`, the items a key or a pick leaves in the old folder; `within`, whether one place is inside another by its facts; `system_files`, the one note for an app's system-files places; `picker_refuses`, the note for a folder Android's picker won't grant; `volume_of`, `is_volume_root`; `_plain`, a folder as reap writes it, and `_alike`, as reap compares it, equal for any of its names | [writing.md](topics/writing.md#where-a-place-is-now), [writing.md](topics/writing.md#moving-a-place-to-your-folder), [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
 | `settings/controller.py` | the controller mode: `plan_mode` reads the model's switch into a `ModePlan` (its change and plan line, or the note for no switch), `apply_mode` puts it and reads it back | [writing.md](topics/writing.md#the-controller-mode) |
diff --git a/docs/spec.md b/docs/spec.md
index 7eb6c67..184756c 100644
--- a/docs/spec.md
+++ b/docs/spec.md
@@ -18,6 +18,7 @@ partly built. Updated 2026-12-24.
   read the RP5's screen.
 - **Writing them (14) is built for the file and by-hand routes.** reap writes keys for RetroArch, ES-DE, PPSSPP, Dolphin and
   Flycast; every setting of melonDS, WatermelonDS, hakuX and ARMSX2 is private, so by hand. The step also covers:
+  - an app's own keys, `apps.<app>.raw`: written where adb can, else an instruction;
   - the controller mode, and the controller binds, with the key or the file that ties an app's binds to the pad;
   - the folders: one to pick, such as a ROM folder for each enabled system, stays listed until the app holds it;
   - RetroArch's per-core and per-system files, and ES-DE's emulator for each enabled system;
@@ -28,8 +29,6 @@ partly built. Updated 2026-12-24.
   - an app's first run, where it needs no taps, and `plan`'s warning about files left in an old folder, with `reap apply
     --move-files`.
 - **Not built yet:**
-  - writing an app's own keys: `apps.<app>.raw` is checked and shown by `reap config show`, then never written, and `plan`
-    doesn't say so;
   - core options: `cores.<core>.options` is refused until each core's options are read from its source;
   - the import and automation routes;
   - writing a folder into a key that holds a list of them;
@@ -238,7 +237,7 @@ checked, and on which device.
     configures every app reap has a mapping for. A setting with no default, such as whether the on-screen controls are
     drawn, is left to each app until you set it.
   - Each app, core and system can override the settings for itself (folders only per app). An app also takes its
-    own keys, and a core its options; neither is written yet.
+    own keys, which beat a setting that writes the same key; a core's options aren't built yet.
     `device.controller_mode` picks the handheld's controller arrangement, `xbox` unless you say
     otherwise.
   - Folders are relative to `device.storage`, which is `/storage/emulated/0` unless you say otherwise.
@@ -333,6 +332,7 @@ checked, and on which device.
   - Your system files are copied where each app looks for them, never over a file already there. An app that takes them
     only through its own screens is an instruction.
   - A setting reap can't write itself is listed with what to do, once for each value it takes, unless the app starts with it.
+  - A key of the app's own goes the same two ways: a file adb can write, listed old → new, or an instruction.
   - A look goes into RetroArch's preset file for the system's folder, the core or the whole app, written whole, and
     shaders are switched on in that level's file alone. A look of several presets is one file that lists every pass,
     and reap refuses a list RetroArch wouldn't load whole. reap records each preset it wrote. One you changed on the device
@@ -371,7 +371,7 @@ where the check points.
 - **Why:**
   - the apps release more often than reap changes, and a full read of each source on each release
     costs more than reap is worth;
-  - what reap writes is the mapping's keys and, once that is built, the raw keys you name yourself (feature 12). The scan
+  - what reap writes is the mapping's keys and the raw keys you name yourself (feature 12). The scan
     checks the mapping's on every release, and a raw key is checked against the stored scan on every
     `reap plan`, so a key a release took away is Broken or fails validation before it is written;
   - a new key a release adds is a candidate for a route, and it has to reach a person without that
diff --git a/docs/topics/settings.md b/docs/topics/settings.md
index b80bf8f..440417a 100644
--- a/docs/topics/settings.md
+++ b/docs/topics/settings.md
@@ -359,10 +359,13 @@ systems:
 
 ## An app's own keys
 
-Anything the settings don't cover, you write in the app's or core's own terms.
+Anything the settings don't cover, you write in the app's or core's own terms:
 
-**Not written yet:** reap checks `apps.<app>.raw` and shows it in `reap config show`, and that's all. `plan` doesn't list
-these keys or say that they're skipped, and `apply` leaves them as they are in the app.
+```yaml
+apps:
+  retroarch: {raw: {retroarch.cfg: {quit_press_twice: false}}}
+  ppsspp:    {raw: {ppsspp.ini: {General: {FirstRun: false}}}}
+```
 
 - **`apps.<app>.raw`:** the file, then the key path. That's section and name for an INI file, nested
   names for YAML, TOML and XML and for a preference that holds JSON (ARMSX2's `config.global`), and just the name for
@@ -380,11 +383,21 @@ Rules:
   its values when it's an enum.
 - **Secrets:** a key the stored scan marks `secret`, such as a password, is never printed. `plan` and
   `reap config show` show `(secret)` in its place.
-- **Once raw keys are written:**
-  - a raw key beats a setting that writes the same key, and `plan` names both;
-  - a true or false is spelled as the key's stored default is (`yes` for a default of `no`), as a setting's is;
-  - one that the app keeps in private storage can't be written over adb, so its route is by hand
-    ([writing.md](writing.md#routes)).
+- **Written as a setting is:** where adb can write the file, `plan` lists the key old → new; one the app keeps in private
+  storage is an instruction ([writing.md](writing.md#an-apps-own-keys)).
+- **A raw key beats a setting that writes the same key,** and `plan` names both. Where the setting's value is yours, `plan`
+  notes on every run that it does nothing. A value of yours for one core or system is the more specific, so it stands there.
+- **You write the value plainly,** whatever the app's file looks like: `true` or `false` for a key that is one or the
+  other, a choice by the app's own value as the stored scan lists it, a number as a number.
+- **Three kinds of key are refused,** since another way does what you mean:
+  - one that moves a folder reap has a setting for, such as RetroArch's `savefile_directory`: `folders.saves` also makes the
+    folder and says what is left in the old one;
+  - the switch that goes with a look, `video_shader_enable`: `display.shader` sets it, with the preset it needs;
+  - one that names a folder or file only Android's picker grants, such as Dolphin's `ISOPath0`: the key alone gives the app
+    nothing.
+- **A key that moves any other folder** (`rgui_config_directory`, `system_directory`) is written like the rest. reap goes by the
+  folder the app has now until then, so run reap again after it for what goes in the new one.
+- **Taking a raw key out of the config** leaves the app as it is, unless a setting writes that key.
 
 ## How a setting is defined
 
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
index e709da6..a4c9b5a 100644
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -216,6 +216,30 @@ reap can't read a setting from private storage, so for these routes it records t
 and lists it again only when that text changes ([What reap records](#what-reap-records)). That keeps those lines out
 of a second `plan`.
 
+### An app's own keys
+
+A key under `apps.<app>.raw` ([settings.md](settings.md#an-apps-own-keys)) goes with the app's settings, by the file it's in:
+
+```
+  set              retroarch      retroarch.cfg            quit_press_twice               'true' -> 'false'   (apps.retroarch.raw)
+  set              retroarch      retroarch.cfg            video_smooth                   'false' -> 'true'   (apps.retroarch.raw, over display.filter)
+  by hand          armsx2         raw ARMSX2.xml config.global/displayBilinear: Settings > Renderer > Display Effects: Display Filter = Nearest
+```
+
+- **A file adb can write:** a managed key like any other, by [the file route](#the-file-route).
+- **A file in the app's own storage:** an instruction, with the app's name for the key, its name for the value and the screen it's on, from the
+  stored scan. Where the scan has no screen, it ends `in <app>'s settings`. A key the scan has no name for gets a note on every
+  run, `<app>: reap can't write <file> <key>, which is in the app's own storage, and doesn't know where the app shows it`. Either
+  is left out for a value the app starts with, as for a setting.
+- **Over a setting for the same key:** the setting's change, or its instruction, is dropped, and the line names it. A setting of
+  yours that is dropped gets a note, `<app> <setting>: apps.<app>.raw sets <key> instead`.
+- **In a core's or a system's file:** a raw key beats a built-in setting there too, or that setting would put its own value
+  back core by core. Your own value for that core or system is written. A raw key no setting writes goes in the app's own file
+  alone, since `raw` has none for a core: where a core's or a system's file already holds another value for it, `plan` notes
+  `retroarch: Snes9x/Snes9x.cfg sets <key> for the games it covers; reap leaves it`.
+- **Spelling:** the app's own ([scanning.md](scanning.md#the-two-files-for-each-app)). True or false in a key the scan has no default for is
+  spelled as most of its file's other keys are.
+
 ### Files that don't exist yet
 
 An app may create its files only on its first run, and some only when they're closed: Cemu
@@ -1076,7 +1100,7 @@ per-system files](#retroarchs-per-core-and-per-system-files)), and `none` there
 - **`settings` in `state.json`** ([install.md](install.md#state-and-cache)), by app key, for each
   instruction `apply` listed (a by-hand setting, a folder to pick, a preference to set):
   - `first_install_time`: the app's `firstInstallTime` when the records were made;
-  - `listed.<setting>`: `text`, the instruction as `plan` printed it, less any wrong ROM folder it names, and `at`, when it
+  - `listed.<setting>`, or `listed.raw[<file>/<key path>]` for a key of the app's own: `text`, the instruction as `plan` printed it, less any wrong ROM folder it names, and `at`, when it
     was listed. A folder move is recorded under its purpose's setting (`folders.saves`, or `folders.<purpose>.<place>`
     where the app has more than one place of that purpose), or `data_folder`. A ROM folder asked for a system adds
     the system: `folders.roms.nintendo_gamecube`. A pick of your system files adds the system and the place:
diff --git a/src/reap/settings/files.py b/src/reap/settings/files.py
index d7ab60b..9288400 100644
--- a/src/reap/settings/files.py
+++ b/src/reap/settings/files.py
@@ -89,7 +89,8 @@ class AppWork:
     isn't on record as written: `plan` lists it and `apply` records it. `unpack` is the key that holds the build whose
     bundle the app last unpacked, with the value it has once it has unpacked this build's, set where a preset waits for
     that. `build` is the app's versionCode once the apps step has run. `later` says the app's own files weren't there, so
-    its per-core and per-system files follow on a later run."""
+    its per-core and per-system files follow on a later run. `raw` holds your keys of the app's own (`apps.<app>.raw`) that
+    adb can write."""
 
     key: str
     package: str
@@ -114,6 +115,7 @@ class AppWork:
     unpack: tuple[str, tuple[str, ...], str] | None = None
     build: int | None = None
     later: bool = False
+    raw: list[KeyChange] = field(default_factory=list)
 
 
 def _lost(dev: DeviceLike) -> bool:
diff --git a/src/reap/settings/raw.py b/src/reap/settings/raw.py
new file mode 100644
index 0000000..d0282c8
--- /dev/null
+++ b/src/reap/settings/raw.py
@@ -0,0 +1,57 @@
+"""An app's own keys from the config, `apps.<app>.raw` (docs/topics/writing.md#an-apps-own-keys), for the settings step:
+each as a change to a file adb can write, or, for one in the app's own storage, as an instruction. `app_wanted` then puts
+them over the settings that write the same keys. Nothing here names an app."""
+
+from __future__ import annotations
+
+from collections.abc import Iterator
+from typing import Any
+
+from reap.appdata import Facts, Key, StoredScan, find_key, raw_text, text
+from reap.settings.wanted import Instruction, KeyChange, Note
+
+
+def _keys(level: dict, facts: Facts, file: str, prefix: tuple[str, ...] = ()) -> Iterator[tuple[tuple[str, ...], Key, Any]]:
+    """Each key under a raw file's map: its key path as the config names it, its stored key and its value."""
+    for name, value in level.items():
+        path = (*prefix, name)
+        key = find_key(facts, file, path)
+        if key is not None:
+            yield path, key, value
+        elif isinstance(value, dict):
+            yield from _keys(value, facts, file, path)
+
+
+def _is_private(facts: Facts, file: str) -> bool:
+    """Whether a file is in the app's own storage wherever the app keeps it, so adb never reaches it."""
+    return all(alternative.base == "private" for alternative in facts.places[file].at)
+
+
+def _by_hand(app: str, file: str, path: tuple[str, ...], key: Key, value: Any, written: str) -> Instruction | Note | None:
+    """A key adb can't write, as a step for you: the app's own name for it, on the screen it's on where the stored scan
+    says which. One the app shows under no name reap knows is a note, unless the app starts with that value."""
+    name = f"{file} {'/'.join(path)}"
+    is_default = written == key.default
+    if key.label is None:
+        if is_default:
+            return None
+        return Note(f"{app}: reap can't write {name}, which is in the app's own storage, and doesn't know where the app shows it")
+    shown = "(secret)" if key.secret else dict(key.values or ()).get(text(value)) or written
+    if key.type == "bool":
+        shown = "on" if value else "off"
+    where = f"{' > '.join(key.menu_path)}: {key.label} = {shown}" if key.menu_path else f"{key.label} = {shown}, in {app}'s settings"
+    return Instruction(f"raw[{file}/{'/'.join(path)}]", f"raw {name}: {where}", is_default=is_default, ref=(file, path))
+
+
+def raw_wanted(app: str, raw: dict[str, dict] | None, stored: StoredScan | None) -> list[KeyChange | Instruction | Note]:
+    """`apps.<app>.raw`, checked as the config loaded: what each key asks for, in the config's order."""
+    got: list[KeyChange | Instruction | Note] = []
+    for file, level in (raw or {}).items():
+        for path, key, value in _keys(level, stored.facts, file):
+            written = raw_text(stored.facts, key, value)
+            if _is_private(stored.facts, file):
+                item = _by_hand(app, file, path, key, value, written)
+                got += [item] if item is not None else []
+            else:
+                got.append(KeyChange(file, path, written, f"raw {file} {'/'.join(path)}", why=f"apps.{app}.raw"))
+    return got
diff --git a/src/reap/settings/scoped.py b/src/reap/settings/scoped.py
index 726bfb9..c18fc16 100644
--- a/src/reap/settings/scoped.py
+++ b/src/reap/settings/scoped.py
@@ -8,12 +8,12 @@ import posixpath
 from collections.abc import Callable
 from dataclasses import dataclass, replace
 
-from reap.appdata import NO_SHADER, Apps, Arrangement, Facts, Mapping, Screen, Setting, StoredCore
+from reap.appdata import NO_SHADER, Apps, Arrangement, Facts, Mapping, Screen, Setting, StoredCore, find_key
 from reap.config.resolve import Resolved
 from reap.config.settings import InEffect, effective
 from reap.errors import DeviceError
 from reap.run import DeviceRun
-from reap.settings.files import AppWork, Reads, _listing
+from reap.settings.files import AppWork, Reads, _listing, same, shown_name
 from reap.settings.formats import FormatError, parse
 from reap.settings.places import Located, _alike, _plain, join_and, switched_off, within
 from reap.settings.rules import Fit
@@ -267,7 +267,7 @@ def _layered(
         elif looks is not None and any(level.look is not None for level in levels):
             looks.pending = True
         got += notes + no_folder
-        got += _core_files(reads, key, located, listed, levels, core_place, folder_place, wanted)
+        got += _core_files(reads, key, located, listed, levels, core_place, folder_place, wanted, work.raw)
     if unused:
         condition, value = off
         got.append(Note(f"{key}: {'/'.join(condition.key)} is {value}, so the settings for {join_and(unused)} won't"
@@ -360,7 +360,8 @@ def _levels(
     def level(system: str | None, below: dict[tuple[str, tuple[str, ...]], str], scoped: Scoped) -> _Level:
         effects = effective(run.resolved, settings, app=key, core=core, system=system)
         fit = Fit(screen) if system is None else _frame(stored, core, system, screen)
-        changes = app_wanted(key, work.mapping, apps.stored(key), settings, effects, arrangement, storage=storage, fit=fit)
+        changes = app_wanted(key, work.mapping, apps.stored(key), settings, effects, arrangement, storage=storage, fit=fit,
+                             raw=work.raw, level=True)
         name, label = (core, f"cores.{core}") if system is None else (system, f"systems.{system}")
         shader = work.mapping.shader
         return _Level(name, label, scoped, changes, below, effects.get(shader.setting) if shader is not None else None)
@@ -379,12 +380,14 @@ def _levels(
 
 def _core_files(
     reads: Reads, key: str, located: Located, listed: list[str], levels: list[_Level], core_place: str,
-    folder_place: str | None, app_level: list[KeyChange | Instruction | Note],
+    folder_place: str | None, app_level: list[KeyChange | Instruction | Note], raw: list[KeyChange],
 ) -> list[KeyChange | Note]:
     """One core's files, `located` being its core file and `listed` what its folder holds: each of `levels`' files, when a
     value wanted there differs from the file below or the file is listed; then the layered-files check of what else the
     folder holds. A key reap wants no value for in the file below compares as what that file holds now, yours or the app's.
-    A note a level's values give that the level below doesn't (a value that can't be encoded) is named by its level."""
+    A note a level's values give that the level below doesn't (a value that can't be encoded) is named by its level. A key of
+    yours in `raw` that no setting writes is only the app's own file's: one of these files that holds another value for it
+    wins for its games, and is left, with a note."""
     facts = reads.facts
     source = facts.places[core_place].keys_from
     twins = [path for path in listed if path != located.path and path.casefold() == located.path.casefold()]
@@ -408,6 +411,14 @@ def _core_files(
         place, scope = (core_place, "core") if index == 0 else (folder_place, "content_folder")
         path = located.path if index == 0 else reads.located(place, level.scoped).path
         ours.add(path)
+        mine = {(each.file, each.key) for each in level.changes if isinstance(each, KeyChange)}
+        alone = [each for each in raw if each.file == source and (each.file, each.key) not in mine]
+        doc = reads.document(place, level.scoped) if alone and (path in listed or (index == 0 and twins)) else None
+        for each in alone if doc is not None else []:
+            held = doc.get(each.key)
+            if held is not None and not same(held, each.value, find_key(facts, each.file, each.key), None):
+                shown = shown_name(place, path, level.scoped)
+                got.append(Note(f"{key}: {shown} sets {'/'.join(each.key)} for the games it covers; reap leaves it"))
         if level.differs(source) or path in listed or (index == 0 and twins):
             got += [
                 change if change.below is not None else replace(change, below=held_below(change.key, index))
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index d252f2c..1956c4e 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -29,6 +29,7 @@ from reap.settings.files import AppWork, FileWork, Reads, _lost, rewrite, same,
 from reap.settings.formats import FormatError, parse
 from reap.settings.moving import _count, _keeping, _key_folders, _move_folders, _moves, _refusals, _waits, _yours
 from reap.settings.places import DATA_FOLDER, AppContext, FolderMove, data_place, join_and, named_after_pad, within
+from reap.settings.raw import raw_wanted
 from reap.settings.rules import app_fit, screen_of
 from reap.settings.scoped import (
     LATER, _known_rom_folders, _no_folder_known, _no_folder_notes, _rom_folders, _runs, _scoped, _system_file_folders,
@@ -317,9 +318,11 @@ class SettingsStep:
                 return []
             return [roms[system]] if system in roms else [whole, *([f"{whole}/{table[system]}"] if system in table else [])]
 
+        raw = raw_wanted(key, (run.values["apps"].get(key) or {}).get("raw"), stored)
+        work.raw = [item for item in raw if isinstance(item, KeyChange)]
         wanted = app_wanted(
             key, mapping, stored, self.settings, effects, arrangement, storage=storage, roms=list(roms.values()),
-            system_files=list(_system_file_folders(run.values, key, yours).values()), fit=fit,
+            system_files=list(_system_file_folders(run.values, key, yours).values()), fit=fit, raw=raw,
         )
         wanted += [_no_folder_known(key, system) for system, _spec in _runs(run.values, key) if system not in table]
         work.notes += [item.text for item in wanted if isinstance(item, Note)]
diff --git a/src/reap/settings/wanted.py b/src/reap/settings/wanted.py
index bde1d60..2042ee0 100644
--- a/src/reap/settings/wanted.py
+++ b/src/reap/settings/wanted.py
@@ -75,7 +75,8 @@ class Instruction:
     """Something to do in the app by hand, listed once for each text. `folder` is a folder reap creates before listing
     it (a picker move). `repeats` is for one reap can see isn't done: it is listed on every run until it is. `has` names
     the folders the app holds instead: `plan` prints them after the text, and the text alone is recorded and compared.
-    `is_default` is for a value the app starts with, by its stored scan: it is listed only to undo one listed before."""
+    `is_default` is for a value the app starts with, by its stored scan: it is listed only to undo one listed before.
+    `ref` is the key it sets, by file and key path, where the mapping or the config names one."""
 
     label: str
     text: str
@@ -83,6 +84,7 @@ class Instruction:
     repeats: bool = False
     has: str | None = None
     is_default: bool = False
+    ref: tuple[str, tuple[str, ...]] | None = None
 
 
 @dataclass(frozen=True)
@@ -217,7 +219,8 @@ def _route(
             return Note(f"{app} {name}: it has no {text(value)}")
         shown = dict(key.values or ()).get(theirs) or theirs
         where = " > ".join(key.menu_path) if key.menu_path is not None else route.where
-        return Instruction(name, f"{name}: {where}: {key.label} = {shown}", is_default=theirs == key.default)
+        return Instruction(name, f"{name}: {where}: {key.label} = {shown}", is_default=theirs == key.default,
+                           ref=(route.file, route.key))
     if route.route == "by_hand":
         shown = encode("text", value, values=route.values, unbound=None, arrangement=None)
         if chord is not None and text(value) != "none":  # a hotkey set to none names no chord
@@ -338,6 +341,57 @@ def _one_action_each(
     return got
 
 
+def _ref(item: KeyChange | Instruction | Note) -> tuple[str, tuple[str, ...]] | None:
+    """The key an item sets, by file and key path; None for one that names none."""
+    if isinstance(item, KeyChange):
+        return item.file, item.key
+    return item.ref if isinstance(item, Instruction) else None
+
+
+def _setting_behind(label: str) -> str:
+    """The setting a change is for, by its label: `controls.layout` for a face slot's bind."""
+    slot = label.removeprefix("bind ")
+    return "controls.layout" if slot != label and slot in SWAP else label
+
+
+def _with_raw(
+    app: str, items: list[KeyChange | Instruction | Note], raw: list[KeyChange | Instruction | Note], effective: _Effective,
+    level: bool,
+) -> list[KeyChange | Instruction | Note]:
+    """`items` with the app's own keys from the config over the settings that write the same ones
+    (docs/topics/writing.md#an-apps-own-keys), the raw ones first, so one has its input before a bind does. A value of
+    yours for one core or system is the more specific, so it stands there. A setting of yours that a raw key beats is a
+    note. At a core's or a system's `level` only the raw keys that beat a setting come along: the others are in the app's
+    own file alone."""
+    raws = {ref: item for item in raw if (ref := _ref(item)) is not None}
+    beaten: dict[tuple[str, tuple[str, ...]], KeyChange | Instruction] = {}
+    kept: list[KeyChange | Instruction | Note] = []
+    for item in items:
+        ref = _ref(item)
+        if ref not in raws:
+            kept.append(item)
+            continue
+        setting = _setting_behind(item.label)
+        here = effective.get(setting)
+        yours = here is not None and here.yours
+        if yours and here.where.startswith(("cores.", "systems.")):
+            kept.append(item)
+            continue
+        beaten[ref] = item
+        if yours:
+            kept.append(Note(f"{app} {setting}: apps.{app}.raw sets {'/'.join(ref[1])} instead"))
+    got: list[KeyChange | Instruction | Note] = []
+    for item in raw:
+        loser = beaten.get(_ref(item))
+        if loser is None:
+            got += [] if level else [item]
+        elif isinstance(item, KeyChange):
+            got.append(replace(item, why=f"{item.why}, over {loser.label}"))
+        else:  # going back to what the app starts with is a step, where the setting asked for something else
+            got.append(replace(item, is_default=item.is_default and loser.is_default))
+    return got + kept
+
+
 def app_wanted(
     app: str,
     mapping: Mapping,
@@ -349,12 +403,15 @@ def app_wanted(
     roms: list[str] | None = None,
     system_files: list[str] | None = None,
     fit: Fit = Fit(),
+    raw: list[KeyChange | Instruction | Note] | None = None,
+    level: bool = False,
 ) -> list[KeyChange | Instruction | Note]:
     """What `app` should hold for the values in `effective`, in this order: each route in the mapping's order, a note
     for each setting of yours it has no route for (one for all its hotkeys when it routes none), then its binds. A setting
     with no value is left alone. A mapping's `by_hand` block gives one instruction per setting instead, its folders on
     `storage`, and its ROM and system-files folders the ones in `roms` and `system_files`, where there are any. A derived
-    value goes through its rule first, by `fit`: one the rule can't work out leaves its setting alone."""
+    value goes through its rule first, by `fit`: one the rule can't work out leaves its setting alone. `raw` is what the app's own keys in the
+    config ask for (reap.settings.raw), which go over the settings; `level` is for a core's or a system's values."""
     if mapping.by_hand is not None:
         return _by_hand(app, mapping.by_hand, settings, effective, storage, roms or [], system_files or [], fit)
     shape = _shape(mapping, stored)
@@ -395,6 +452,7 @@ def app_wanted(
         got.append(replace(change, why=why) if isinstance(change, KeyChange) else change)
     got += _no_key_notes(app, mapping, settings, effective, shape)
     got += _binds(app, mapping, effective, arrangement)
+    got = _with_raw(app, got, raw or [], effective, level)
     return _one_action_each(app, mapping, stored, got, mod)
 
 
diff --git a/tests/test_settings_raw.py b/tests/test_settings_raw.py
index bd13963..3279620 100644
--- a/tests/test_settings_raw.py
+++ b/tests/test_settings_raw.py
@@ -1,8 +1,112 @@
-"""An app's own keys from the config, `apps.<app>.raw` (docs/topics/settings.md#an-apps-own-keys), with the shipped facts."""
+"""An app's own keys from the config, `apps.<app>.raw` (docs/topics/writing.md#an-apps-own-keys), through the settings
+step with the shipped facts."""
+
+import json
 
 import pytest
 
 from reap.appdata import Apps, find_key, raw_text, same_value
+from reap.run import Outcome
+from reap.settings.formats import parse
+from tests.test_settings_flycast import on, pad_file
+from tests.test_settings_step import (
+    CFG, CFG_PATH, CORE_CFG, OVERRIDES_ON, RA_CONFIG, READ, RETROARCH, SNES, WRITE, bench, install, key_of, melonds_bench,
+    nova_bench, nova_device, planned, rom_bench, set_lines,
+)
+
+
+def raw(app, file, keys):
+    return f"apps: {{{app}: {{raw: {{{file}: {json.dumps(keys)}}}}}}}\n"
+
+
+def line_for(plan, key):
+    (line,) = [line for line in set_lines(plan) if key_of(line) == key]
+    return line
+
+
+def test_a_raw_key_is_listed_written_read_back_and_quiet_once_the_app_saves_it_its_own_way(tmp_path):
+    keys = {"quit_press_twice": False, "menu_scale_factor": 0.5, "cheevos_password": "hunter2"}
+    b = nova_bench(tmp_path, config=SNES + raw("retroarch", "retroarch.cfg", keys))
+    b.dev.remote_files[CFG_PATH] += b'quit_press_twice = "true"\n'
+    plan = b.step.plan(b.run, b.earlier)
+    assert line_for(plan, "quit_press_twice").endswith("'true' -> 'false'   (apps.retroarch.raw)")
+    assert line_for(plan, "cheevos_password").endswith("(secret) -> (secret)   (apps.retroarch.raw)")
+    assert "hunter2" not in "\n".join([*plan.lines, *plan.notes])
+    outcomes = b.step.apply(b.run, plan, b.earlier)
+    assert outcomes[-1] == Outcome(True, "retroarch: wrote 16 keys in retroarch.cfg")  # 13 of the settings' and these
+    written = b.dev.remote_files[CFG_PATH]
+    assert b'quit_press_twice = "false"\n' in written and b'cheevos_password = "hunter2"\n' in written
+    b.dev.remote_files[CFG_PATH] = written.replace(b'"0.5"', b'"0.500000"')
+    again = b.step.plan(b.run, b.earlier)
+    assert set_lines(again) == [] and not again.changes
+
+
+def test_a_raw_key_beats_a_setting_and_plan_names_both(tmp_path):
+    config = SNES + "settings: {display: {filter: nearest}}\n" + raw("retroarch", "retroarch.cfg", {"video_smooth": True})
+    b = nova_bench(tmp_path, config=config)
+    plan = b.step.plan(b.run, b.earlier)
+    assert line_for(plan, "video_smooth").endswith("-> 'true'   (apps.retroarch.raw, over display.filter)")
+    note = "retroarch display.filter: apps.retroarch.raw sets video_smooth instead"
+    assert plan.notes.count(note) == 1
+    b.step.apply(b.run, plan, b.earlier)
+    again = b.step.plan(b.run, b.earlier)  # your setting still does nothing, so the note stays
+    assert set_lines(again) == [] and note in again.notes
+
+
+def test_a_raw_key_isnt_put_back_core_by_core_or_system_by_system_by_a_built_in_setting(tmp_path):
+    config = "systems: {nintendo_game_boy: {enabled: true}}\n"  # whose whole-number scaling is worked out as true here
+
+    def scaled(folder, extra):
+        dev = nova_device()
+        install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
+        dev.remote_files[CFG_PATH] = OVERRIDES_ON
+        dev.remote_dirs.add(RA_CONFIG)
+        b = bench(tmp_path / folder, dev, [planned(tmp_path / folder, "retroarch", RETROARCH)], config=config + extra, held=(1920, 1080))
+        return [line for line in set_lines(b.step.plan(b.run, b.earlier)) if key_of(line) == "video_scale_integer"]
+
+    assert [line[34:58].strip() for line in scaled("without", "")] == ["Gambatte/gb.cfg"]
+    assert scaled("with", raw("retroarch", "retroarch.cfg", {"video_scale_integer": False})) == []
+
+
+def test_a_setting_of_yours_for_one_core_stands_over_the_apps_raw_key(tmp_path):
+    config = SNES + "cores: {snes9x: {settings: {display: {filter: nearest}}}}\n" + raw("retroarch", "retroarch.cfg", {"video_smooth": True})
+    b = nova_bench(tmp_path, config=config)
+    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
+    assert b'video_smooth = "true"\n' in b.dev.remote_files[CFG_PATH]
+    assert b.dev.remote_files[CORE_CFG] == b'video_smooth = "false"\n'
+
+
+def test_a_cores_own_value_for_a_raw_key_no_setting_writes_is_left_and_noted(tmp_path):
+    b = nova_bench(tmp_path, config=SNES + raw("retroarch", "retroarch.cfg", {"quit_press_twice": False}))
+    b.dev.remote_files[CORE_CFG] = b'quit_press_twice = "true"\n'
+    plan = b.step.plan(b.run, b.earlier)
+    assert "retroarch: Snes9x/Snes9x.cfg sets quit_press_twice for the games it covers; reap leaves it" in plan.notes
+    b.step.apply(b.run, plan, b.earlier)
+    assert b.dev.remote_files[CORE_CFG] == b'quit_press_twice = "true"\n'
+
+
+def test_a_private_key_is_yours_to_do_and_the_setting_it_beats_is_not_asked_for_too(tmp_path):
+    config = "systems: {sony_playstation_2: {enabled: true}}\nsettings: {display: {filter: bilinear}}\n"
+    keys = {"config.global": {"displayBilinear": 0, "aspectRatio": 1}}  # Nearest, and Auto, which ARMSX2 starts at
+    b = rom_bench(tmp_path, "armsx2", config + raw("armsx2", "ARMSX2.xml", keys))
+    plan = b.step.plan(b.run, b.earlier)
+    asked = [line[34:] for line in plan.lines if "Display Filter" in line or "aspectRatio" in line]
+    assert asked == ["raw ARMSX2.xml config.global/displayBilinear: Settings > Renderer > Display Effects: Display Filter = Nearest"]
+    b.step.apply(b.run, plan, b.earlier)
+    assert not b.dev.pushed and b.run.state.listed("armsx2")["raw[ARMSX2.xml/config.global/displayBilinear]"] == asked[0]
+
+
+def test_a_private_key_with_no_name_in_the_app_is_a_note_and_a_secret_one_is_never_recorded(tmp_path):
+    file = "me.magnum.melonds_preferences.xml"
+    keys = {"firmware_settings_nickname": "hunter2", "ra_token": "hunter2"}
+    b = melonds_bench(tmp_path, "apps: {melonds: {install: true, raw: {%s: %s}}}\n" % (file, json.dumps(keys)))
+    plan = b.step.plan(b.run, b.earlier)
+    assert [line[34:] for line in plan.lines if "nickname" in line][0].endswith("= (secret), in melonds's settings")
+    assert (f"melonds: reap can't write {file} ra_token, which is in the app's own storage, and doesn't know where the app"
+            " shows it") in plan.notes
+    b.step.apply(b.run, plan, b.earlier)
+    b.run.state.save()
+    assert "hunter2" not in b.run.state.path.read_text() + "\n".join([*plan.lines, *plan.notes])
 
 
 @pytest.mark.parametrize("app, key, value, written", [
@@ -22,3 +126,13 @@ def test_a_number_is_one_value_in_any_of_its_forms():
     scale, smooth = find_key(facts, "retroarch.cfg", ("menu_scale_factor",)), find_key(facts, "retroarch.cfg", ("video_smooth",))
     assert same_value(scale, "0.750000", "0.75") and not same_value(scale, "0.750000", "0.76")
     assert not same_value(scale, "default", "0.75") and not same_value(smooth, "1", "true")
+
+
+def test_a_raw_bind_has_its_input_before_a_setting_that_wants_it(tmp_path):  # Flycast gives an input one action
+    b = on(tmp_path, settings=raw("flycast", "pad_map", {"btn_z": "109,99"}))  # the menu hotkey's chord
+    plan = b.step.plan(b.run, b.earlier)
+    assert "flycast hotkeys.menu: raw pad_map btn_z has that button" in plan.notes
+    b.step.apply(b.run, plan, b.earlier)
+    pad = parse("flycast_mapping", b.dev.remote_files[pad_file()])
+    assert pad.get(("btn_z",)) == "109,99" and pad.get(("btn_menu",)) is None
+    assert set_lines(b.step.plan(b.run, b.earlier)) == []
````

---

### Task 3: `reap by-hand`

**Files:** Create `src/reap/commands/by_hand.py`, `tests/test_by_hand.py`. Modify `src/reap/run.py`, `pipeline.py`, `cli.py`,
`commands/plan_apply.py`, `obtainium/step.py`, `settings/files.py`, `settings/step.py`, `settings/system_files.py`, `docs/spec.md`,
`docs/architecture.md`, `docs/topics/cli.md`, `docs/topics/writing.md`, `tasks/backlog.md`.

**Interfaces — Produces:** `Asked(app: str, text: str, unseen: bool, told: bool = False)`; `StepPlan.asked: list[Asked]`,
`StepPlan.waiting: bool`; `DevicePlan.asked`; `render_by_hand(plan: DevicePlan) -> str`; `plans_for(ctx, args, steps)`.

- [ ] **Step 1:** apply the doc and test hunks. Run `uv run pytest -q tests/test_by_hand.py`. Expected: five fail, `invalid choice:
  'by-hand'` and no `asked` on `StepPlan`.
- [ ] **Step 2:** apply the `src/` hunks. The same command passes.
- [ ] **Step 3:** both suites. Expected on `e57f6ad`: 2,514 passed, 1 skipped, and Task 2 Step 5's tests.
- [ ] **Step 4:** the backlog lines above, removed and added.
- [ ] **Step 5:** commit: `reap by-hand lists everything that is yours to do, whenever you ask`.

````diff
diff --git a/docs/architecture.md b/docs/architecture.md
index 7903313..3b74950 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -95,7 +95,7 @@ pack release ──────fetch──────────────
 | `pack/github.py`, `pack/html.py`, `pack/links.py`, `pack/compare.py` | Obtainium's GitHub and HTML sources, ported | [pack.md](topics/pack.md#resolving-an-entry-to-one-apk) |
 | `pack/choose.py`, `pack/resolve.py` | choosing one APK; the resolver, memoised per run | [pack.md](topics/pack.md#choosing-one-apk) |
 | `apk/axml.py`, `apk/signing.py`, `apk/inspect.py` | manifest (package, versions, min and target SDK, each `uses-permission` with its `maxSdkVersion`, the legacy-storage flag), signers, `ApkInfo` | [install.md](topics/install.md#download-and-inspect), [install.md](topics/install.md#storage-access) |
-| `run.py` | `DeviceRun`, `StepPlan`, `Outcome`, `Step` | [Steps](#steps) |
+| `run.py` | `DeviceRun`, `StepPlan`, `Asked`, `Outcome`, `Step` | [Steps](#steps) |
 | `access.py` | `Access` (an app's storage model, whether it's granted, and what it can read and write by path on each volume); `storage_model`, Android's rules; `predict`, from an APK and the planned grants; `read`, from the device (`dumpsys package`, `appops get`); `op_allowed`, an app op's state, which the grants step also reads | [install.md](topics/install.md#storage-access), [install.md](topics/install.md#by-volume) |
 | `scan/gitcache.py`, `scan/release.py` | the bare, blob-less git caches under `var/sources/`, and a branch's head (`branch`); release rules: the highest tag of a pattern (by its numbers, then a letter after them), a named tag, and the pack's GitHub pick through `reap.pack` | [scanning.md](topics/scanning.md#the-app-scan) |
 | `scan/tree.py` | what a scanner reads from: `Tree` (`read`, `paths`, `fetch`, the paths read, and the release's name), `DictTree` for tests, `GitTree` over the cache, whose `fetch` brings the files a scanner names in one go | [scanning.md](topics/scanning.md#the-app-scan) |
@@ -128,8 +128,8 @@ pack release ──────fetch──────────────
 | `settings/system_files.py` | your system files and the app that needs them: `_system_files`, for each place the mapping's `system_files` covers, the files to copy (`_copied`, into a `_Filling`, less those a core looks for only beside its games, `_beside_games`, and those the app doesn't look for there, `_sought`, which `_passed_over` says; the systems' needs are judged by `_still_needs` once every system's files are known), or the instruction for one you pick, once yours is complete (`_picks`, with what's `_wrong` with it until then, and what `_passed_over` says), or only the app can fill (`_asked`), and the warning for a system that needs a file and has none (`_unmet`, `_lacks`), with those of yours that would do but for the folder they are in (`_would_do`); `_tree`, the files in a folder with their sizes, `_differ`, which of some pairs aren't the same, `_taken`, the notes on your files whose place another has, `_untaken`, those on your files in none of the folders the app takes, and `_loose_notes`, the run's one on those in no system's folder; `_own`, whether a folder is in an app's own storage, where only the app makes folders | [writing.md](topics/writing.md#system-files) |
 | `settings/copying.py` | `apply`'s copies of your system files, those `system_files` worked out: kept to the plan's (`_planned_copies`) and made (`_copy`), each beside its place first, never over a file already there and never in a folder made in an app's own storage | [writing.md](topics/writing.md#system-files) |
 | `settings/step.py` | `SettingsStep`: the controller mode, then each wanted app with a mapping (`AppWork`): its build, its access (predicted in `plan`, read in `apply`), its places, its files, its changes by file; `apply` works each app out again, kept to the files, instructions, moves and copies the plan listed: it launches the app once for a first run and waits for the files and folders it makes (`_to_make`, `_open_once`, `_wait_for`), or else closes it, opens it once more where a shader preset waits for the app to unpack its bundle (`_await_unpack`), with `--move-files` moves a key's folder before the file and a pick's after it, holding back a key or a pick whose folder didn't all move, writes each file, copies the system files, and lists and records the instructions | [writing.md](topics/writing.md#the-settings-step), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
-| `pipeline.py` | `default_steps` (the only place the step order lives), `plan_device`, `apply_device`, printing | [Steps](#steps) |
-| `commands/` | `common` (loading config, choosing devices), `devices`, `config_show`, `doctor`, `plan_apply`, `pack` | [cli.md](topics/cli.md) |
+| `pipeline.py` | `default_steps` (the only place the step order lives), `plan_device`, `apply_device`, printing a plan, its outcomes, and what is yours to do (`render_by_hand`) | [Steps](#steps) |
+| `commands/` | `common` (loading config, choosing devices), `devices`, `config_show`, `doctor`, `plan_apply`, `by_hand`, `pack` | [cli.md](topics/cli.md) |
 | `cli.py`, `__main__.py` | parsing, dispatch, turning a `ReapError` into exit code 1 | [cli.md](topics/cli.md) |
 
 ## Steps
@@ -144,7 +144,8 @@ The contract lives in `reap/run.py`:
   yet, so a plan is a prediction: the device as it is, plus what earlier steps plan to change.
   `earlier` maps the names of the steps before it to their plans, and is read-only.
 - **`StepPlan`:** the step's own data, the lines `reap plan` prints, and `changes`, `failed`,
-  `problems` and `notes`.
+  `problems` and `notes`; `asked`, everything the step has for you to do, whether or not `lines` has it, for `reap by-hand`;
+  and `waiting`, that its changes are all yours to make.
 - **`Step.apply(run, plan, earlier) -> list[Outcome]`:** carries out its own plan and nothing else,
   but first checks that what the plan predicted still holds, because an earlier step may have failed.
   Work whose precondition is gone becomes a failed `Outcome`, not an action. For example, a grant for
@@ -251,7 +252,7 @@ FEATURE 3 · WRITING                `reap plan` / `reap apply` (reap.settings)
        changes go by each setting's route:
          file        diff the managed keys ─► close, write, read back; a core's, a folder's or a
                      system's file that isn't there is created
-         by hand     listed once per text, recorded in state.json; pending, as it needs you
+         by hand     listed once per text, recorded in state.json; pending, as it needs you; `reap by-hand` lists all
          a pick      the same, but listed until the app holds the folder, where reap can read that
          import      ┐ not built yet: a note
          automation  ┘
diff --git a/docs/spec.md b/docs/spec.md
index 184756c..521fd22 100644
--- a/docs/spec.md
+++ b/docs/spec.md
@@ -332,6 +332,8 @@ checked, and on which device.
   - Your system files are copied where each app looks for them, never over a file already there. An app that takes them
     only through its own screens is an instruction.
   - A setting reap can't write itself is listed with what to do, once for each value it takes, unless the app starts with it.
+    `reap by-hand` lists everything there is for you to do on the device whenever you ask, what you were told before
+    included, and `plan` ends with a reminder of it while there is any.
   - A key of the app's own goes the same two ways: a file adb can write, listed old → new, or an instruction.
   - A look goes into RetroArch's preset file for the system's folder, the core or the whole app, written whole, and
     shaders are switched on in that level's file alone. A look of several presets is one file that lists every pass,
@@ -341,12 +343,13 @@ checked, and on which device.
 - **Why:** it's the same promise as installing:
   - you see every change first;
   - a second `plan` lists nothing but what is left for you to do;
+  - the person who holds the device may not be the one who ran reap, so what is theirs can be asked for again;
   - a changed file can be put back.
 - **Details:** [writing.md](topics/writing.md)
 
 ## Commands
 
-`reap devices`, `reap config show`, `reap plan`, `reap apply`, `reap pack`, `reap doctor`. See
+`reap devices`, `reap config show`, `reap plan`, `reap apply`, `reap by-hand`, `reap pack`, `reap doctor`. See
 [cli.md](topics/cli.md). Maintainers also have `reap-scan` ([scanning.md](topics/scanning.md)).
 
 ## Maintenance
diff --git a/docs/topics/cli.md b/docs/topics/cli.md
index e2d4cf9..b9ad1fe 100644
--- a/docs/topics/cli.md
+++ b/docs/topics/cli.md
@@ -16,6 +16,7 @@
 | `reap config show [-d DEVICE]` | Prints the device's merged config, with the tier and entry, or the system set, behind every value ([configuration.md](configuration.md#reap-config-show)). |
 | `reap plan [-d DEVICE \| --all]` | Prints what `apply` would do and changes nothing. That covers each app's outcome and source URL, grants, cores, the apps' settings ([writing.md](writing.md#the-settings-step)), and the Obtainium import ([install.md](install.md#outcomes)). |
 | `reap apply [-d DEVICE \| --all] [--yes] [--reimport] [--reinstall-cores] [--move-files]` | Prints the plan, asks for confirmation, then carries it out ([install.md](install.md#order-of-an-apply)). |
+| `reap by-hand [-d DEVICE \| --all]` | Lists everything there is for you to do on the device, by app, and changes and records nothing ([writing.md](writing.md#what-is-yours-to-do)). It works out the same plan as `reap plan`, so it takes as long. |
 | `reap pack [-d DEVICE] [--resolve]` | Shows the pack release for the device and its number of entries. With `--resolve`, it resolves every app the device needs to its APK URL and version, without installing anything ([pack.md](pack.md)). |
 | `reap doctor` | Checks `adb` (present, version), connected and authorized devices, access to the GitHub API and the libretro buildbot, the GitHub rate limit remaining, and the workspace (`config.yaml` parses, `extra-apks/` exists). |
 
@@ -39,7 +40,7 @@
   devices, so `-d` refuses its name and asks for a serial.
 - **Without `-d`:** when exactly one device is connected, that one is used. Otherwise reap lists the
   connected devices and asks for `-d` or `--all`.
-- **`--all`** (`plan` and `apply`) works through every connected device in turn. Downloads and
+- **`--all`** (`plan`, `apply` and `by-hand`) works through every connected device in turn. Downloads and
   resolution are shared between them.
 - **A connected device reap can't use** still counts as connected: one that is unauthorized, offline,
   without USB permissions, or whose properties can't be read. reap never skips it or picks around it.
@@ -52,7 +53,7 @@
 |---|---|
 | 0 | nothing to do, or everything done |
 | 1 | at least one failure, including any app that is **blocked**, and a command line reap can't parse |
-| 2 | nothing failed, but something is pending: `plan` found changes, you answered no to `apply`, or `apply` sent an Obtainium import that needs a tap on the device or listed a setting for you to make in an app ([writing.md](writing.md#routes)) |
+| 2 | nothing failed, but something is pending: `plan` found changes, you answered no to `apply`, or `apply` sent an Obtainium import that needs a tap on the device or listed a setting for you to make in an app ([writing.md](writing.md#routes)). `reap by-hand` never exits 2: it lists, and 0 says the list is whole |
 
 ## Workspace
 
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
index a4c9b5a..71ea23a 100644
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -214,7 +214,7 @@ lasts only until the app next saves: reap writes it like any other key, and `pla
 
 reap can't read a setting from private storage, so for these routes it records the instruction it listed,
 and lists it again only when that text changes ([What reap records](#what-reap-records)). That keeps those lines out
-of a second `plan`.
+of a second `plan`; `reap by-hand` lists them all ([What is yours to do](#what-is-yours-to-do)).
 
 ### An app's own keys
 
@@ -240,6 +240,39 @@ A key under `apps.<app>.raw` ([settings.md](settings.md#an-apps-own-keys)) goes
 - **Spelling:** the app's own ([scanning.md](scanning.md#the-two-files-for-each-app)). True or false in a key the scan has no default for is
   spelled as most of its file's other keys are.
 
+### What is yours to do
+
+`plan` lists an instruction reap can't check once, so that a second `plan` shows only what is new. `reap by-hand` lists every
+instruction, whenever you ask:
+
+```
+RP5A0001 (Retroid Retroid Pocket 5): 4 things for you to do
+
+watermelonds
+  to do  pick /storage/emulated/0/ROMs/nds as watermelonds's roms folder
+  check  hotkeys.menu: Settings > Input > Key mapping: Pause = select + west
+  check  hotkeys.exit: Settings > Input > Key mapping: Exit game = select + start
+
+obtainium
+  check  tap Continue in its Import apps dialog, if you haven't (pack v9.0.0, sent 2026-12-24); reap apply --reimport opens the dialog again
+
+to do: reap can see it isn't done yet
+check: reap can't see whether it's done
+north, east, south and west are the four face buttons, by where they sit
+```
+
+- **It is for whoever holds the device,** who may not be the one who ran `apply`. It's plain text, to print or send.
+- **`to do`** is what reap can see isn't done: a pick it can read back, a BIOS the app lacks, an app to open once. It comes
+  first in each app, and goes when it's done.
+- **`check`** is what reap can't see. It stays, whether or not you have done it: the line says what the app should show.
+  reap keeps no record that you did it.
+- **What it leaves out** is what `plan` leaves out for good: a value the app starts with, a folder set to `none`. A system file
+  you have yet to supply is a warning in `plan`.
+- **It works out the whole plan,** apps still to be installed included, and says when `apply` still has changes of its own.
+  Where part of the plan failed, it says that an app may be missing, and exits 1.
+- **The reminders:** while there are instructions you were told before and reap can't check, `plan` notes how many, and that `reap
+  by-hand` lists them; an `apply` that leaves anything pending ends by naming the command. The Obtainium tap isn't counted.
+
 ### Files that don't exist yet
 
 An app may create its files only on its first run, and some only when they're closed: Cemu
diff --git a/src/reap/cli.py b/src/reap/cli.py
index 9991a2c..a31ace3 100644
--- a/src/reap/cli.py
+++ b/src/reap/cli.py
@@ -18,7 +18,7 @@ Run = Callable[[Context, argparse.Namespace], int]
 
 def commands() -> dict[str, tuple[AddParser, Run]]:
     """Every subcommand: name -> (adds its parser, runs it). Later tasks add entries here."""
-    from reap.commands import config_show, devices, doctor, pack, plan_apply
+    from reap.commands import by_hand, config_show, devices, doctor, pack, plan_apply
 
     return {
         "devices": (devices.add_parser, devices.run),
@@ -26,6 +26,7 @@ def commands() -> dict[str, tuple[AddParser, Run]]:
         "doctor": (doctor.add_parser, doctor.run),
         "plan": (plan_apply.add_plan_parser, plan_apply.run_plan),
         "apply": (plan_apply.add_apply_parser, plan_apply.run_apply),
+        "by-hand": (by_hand.add_parser, by_hand.run),
         "pack": (pack.add_parser, pack.run),
     }
 
diff --git a/src/reap/commands/by_hand.py b/src/reap/commands/by_hand.py
new file mode 100644
index 0000000..ff1295f
--- /dev/null
+++ b/src/reap/commands/by_hand.py
@@ -0,0 +1,18 @@
+"""`reap by-hand` (docs/topics/cli.md#commands): what is yours to do on each device, worked out as `reap plan` does."""
+
+from __future__ import annotations
+
+from reap.commands.common import add_device_options
+from reap.commands.plan_apply import plans_for
+from reap.pipeline import default_steps, render_by_hand
+
+
+def add_parser(sub) -> None:
+    parser = sub.add_parser("by-hand", help="list everything there is for you to do on the device; change nothing")
+    add_device_options(parser, allow_all=True)
+
+
+def run(ctx, args) -> int:
+    plans = plans_for(ctx, args, default_steps(ctx, args))
+    print("\n\n".join(render_by_hand(plan) for plan in plans), file=ctx.out)
+    return 1 if any(plan.failed for plan in plans) else 0
diff --git a/src/reap/commands/plan_apply.py b/src/reap/commands/plan_apply.py
index 4f1581c..6ed6db4 100644
--- a/src/reap/commands/plan_apply.py
+++ b/src/reap/commands/plan_apply.py
@@ -24,14 +24,15 @@ def add_apply_parser(sub) -> None:
     )
 
 
-def _plans(ctx, args, steps):
+def plans_for(ctx, args, steps):
+    """Each chosen device's plan."""
     builtin, user = load_configs(ctx)
     chosen = select(ctx, builtin, user, args.device, args.all, offer_all=True)
     return [plan_device(ctx, c.device, c.facts, builtin, user, steps) for c in chosen]
 
 
 def run_plan(ctx, args) -> int:
-    plans = _plans(ctx, args, default_steps(ctx, args))
+    plans = plans_for(ctx, args, default_steps(ctx, args))
     for plan in plans:
         print(render_plan(plan), file=ctx.out)
     if any(p.failed for p in plans):
@@ -43,7 +44,7 @@ def run_apply(ctx, args) -> int:
     """Exit codes as in docs/topics/cli.md#exit-codes: 1 for any failure, planned or applied; else 2 when
     you answer no, or an outcome waits on you; else 0."""
     steps = default_steps(ctx, args)
-    plans = _plans(ctx, args, steps)
+    plans = plans_for(ctx, args, steps)
     for plan in plans:
         print(render_plan(plan), file=ctx.out)
     to_apply = [p for p in plans if p.changes]
diff --git a/src/reap/obtainium/step.py b/src/reap/obtainium/step.py
index ab8c1ba..566d8c4 100644
--- a/src/reap/obtainium/step.py
+++ b/src/reap/obtainium/step.py
@@ -5,7 +5,7 @@ from __future__ import annotations
 from reap.device.facts import package_info
 from reap.install.step import AppsPlan
 from reap.obtainium.link import pack_link, send
-from reap.run import DeviceRun, Outcome, StepPlan
+from reap.run import Asked, DeviceRun, Outcome, StepPlan
 
 SKIPPED = "Obtainium import skipped: Obtainium is not installed"
 # Why the pack is sent (docs/topics/obtainium.md#when-it-is-sent). `plan` prints the reason under the import line.
@@ -49,7 +49,10 @@ class ObtainiumImportStep:
             return StepPlan(self.name, notes=[SKIPPED])
         reason = self._due(run, package)
         if reason is None:
-            return StepPlan(self.name)
+            sent = run.state.data["obtainium_import"]
+            tap = f"tap Continue in its Import apps dialog, if you haven't (pack {sent['tag']}, sent {sent['sent_at'][:10]});"
+            again = " reap apply --reimport opens the dialog again"
+            return StepPlan(self.name, asked=[Asked("obtainium", tap + again, unseen=True)])
         lines = [
             f"  {'import':<16} pack {run.pack.tag} into Obtainium; you tap Continue in its Import apps dialog",
             f"  {'':<16} {reason}",
diff --git a/src/reap/pipeline.py b/src/reap/pipeline.py
index 9476fd9..3c261eb 100644
--- a/src/reap/pipeline.py
+++ b/src/reap/pipeline.py
@@ -2,6 +2,7 @@
 
 from __future__ import annotations
 
+import re
 from dataclasses import dataclass
 from pathlib import Path
 
@@ -12,7 +13,7 @@ from reap.errors import ReapError
 from reap.install.step import AppsStep, GrantsStep
 from reap.obtainium.step import ObtainiumImportStep
 from reap.pack.fetch import fetch_pack
-from reap.run import DeviceRun, Outcome, Step, StepPlan
+from reap.run import Asked, DeviceRun, Outcome, Step, StepPlan
 from reap.settings.step import SettingsStep
 from reap.state import DeviceState
 
@@ -36,6 +37,12 @@ class DevicePlan:
         return self.error is not None or any(s.failed or s.problems for s in self.steps.values())
 
 
+    @property
+    def asked(self) -> list[Asked]:
+        """Everything there is for you to do on the device, in the steps' order."""
+        return [asked for step in self.steps.values() for asked in step.asked]
+
+
 def default_steps(ctx, args) -> list[Step]:
     """The pipeline, in docs/topics/install.md#order-of-an-apply order. The order lives here and nowhere else."""
     return [
@@ -107,10 +114,47 @@ def render_plan(plan: DevicePlan) -> str:
         lines += [f"  {'problem':<16} {problem}" for problem in step_plan.problems]
     if plan.error:
         lines.append(f"  {'problem':<16} {plan.error}; planning stopped, so nothing is applied to this device")
+    told = sum(asked.told for asked in plan.asked)
+    if told:
+        lines.append(f"  {'note':<16} {told} thing{'' if told == 1 else 's'} for you to do {'was' if told == 1 else 'were'} listed"
+                     f" before, and reap can't see whether {'it is' if told == 1 else 'they are'} done: `reap by-hand` lists"
+                     f" {'it' if told == 1 else 'them'}")
     if not plan.changes and not plan.failed:
         lines.append("  nothing to do")
     return "\n".join(lines)
 
 
 def render_outcomes(serial: str, outcomes: list[Outcome]) -> str:
-    return "\n".join([f"{serial}:"] + [f"  {'ok  ' if o.ok else 'FAIL'}  {o.message}" for o in outcomes])
+    lines = [f"{serial}:"] + [f"  {'ok  ' if o.ok else 'FAIL'}  {o.message}" for o in outcomes]
+    if any(o.pending for o in outcomes):
+        lines.append("  `reap by-hand` lists what is yours to do, at any time")
+    return "\n".join(lines)
+
+
+_POSITION = re.compile(r"\b(?:north|east|south|west)\b")
+
+
+def render_by_hand(plan: DevicePlan) -> str:
+    """What `reap by-hand` prints for one device (docs/topics/writing.md#what-is-yours-to-do): by app, what reap can see
+    isn't done before what it can't check."""
+    facts, asked = plan.facts, plan.asked
+    count = f"{len(asked)} thing{'' if len(asked) == 1 else 's'}" if asked else "nothing"
+    lines = [f"{facts.serial} ({facts.manufacturer} {facts.model}): {count} for you to do"]
+    if plan.error:
+        lines.append(f"{plan.error}; planning stopped, so something may be missing here")
+    elif plan.failed:
+        lines.append("something failed in this device's plan, so an app may be missing here: `reap plan` says what")
+    if any(step.changes and not step.waiting for step in plan.steps.values()):
+        lines.append("`reap apply` still has changes of its own to make")
+    for app in dict.fromkeys(each.app for each in asked):
+        lines += ["", app]
+        theirs = sorted((each for each in asked if each.app == app), key=lambda each: each.unseen)
+        lines += [f"  {'check' if each.unseen else 'to do':<6} {each.text}" for each in theirs]
+    legend = []
+    if any(not each.unseen for each in asked):
+        legend.append("to do: reap can see it isn't done yet")
+    if any(each.unseen for each in asked):
+        legend.append("check: reap can't see whether it's done")
+    if any(_POSITION.search(each.text) for each in asked):
+        legend.append("north, east, south and west are the four face buttons, by where they sit")
+    return "\n".join(lines + ([""] + legend if legend else []))
diff --git a/src/reap/run.py b/src/reap/run.py
index 4d863e4..80a3890 100644
--- a/src/reap/run.py
+++ b/src/reap/run.py
@@ -30,9 +30,22 @@ class DeviceRun:
         return self.resolved.values
 
 
+@dataclass(frozen=True)
+class Asked:
+    """One thing reap asks you to do on the device, for `reap by-hand`. `unseen` is for one reap can't check: it can't say
+    whether you have done it. `told` is for one an earlier `apply` listed, which `plan` no longer lists."""
+
+    app: str
+    text: str
+    unseen: bool
+    told: bool = False
+
+
 @dataclass
 class StepPlan:
-    """One step's part of `reap plan`: its own data, what to print, and whether it changes or fails anything."""
+    """One step's part of `reap plan`: its own data, what to print, and whether it changes or fails anything. `asked` is
+    everything the step has for you to do, what `lines` leaves out because you were told before included. `waiting` is for
+    changes that are all yours to make: `apply` has none of its own."""
 
     name: str
     data: Any = None
@@ -41,6 +54,8 @@ class StepPlan:
     failed: bool = False
     problems: list[str] = field(default_factory=list)
     notes: list[str] = field(default_factory=list)
+    asked: list[Asked] = field(default_factory=list)
+    waiting: bool = False
 
 
 @dataclass(frozen=True)
diff --git a/src/reap/settings/files.py b/src/reap/settings/files.py
index 9288400..c09ebc4 100644
--- a/src/reap/settings/files.py
+++ b/src/reap/settings/files.py
@@ -14,6 +14,7 @@ from pathlib import Path
 from reap.appdata import Facts, Key, Mapping, find_key, same_value
 from reap.device.adb import DeviceLike, MissingFile
 from reap.errors import DeviceError
+from reap.run import Asked
 from reap.settings.formats import Document, FormatError, parse
 from reap.settings.places import AppContext, FolderMove, Given, Located, locate
 from reap.settings.wanted import Instruction, KeyChange, Scoped
@@ -63,13 +64,14 @@ class Copies:
     """One system's files to copy into one of an app's folders (writing.md#system-files): `files` holds each file's path
     under `source`, your folder for the system, its path under `target`, and its size. `target` is the app's folder, or the
     one in it that the system's core looks in. `to_make`: it isn't there yet, and the app makes it in its first run, which
-    needs no taps."""
+    needs no taps. `waits`: it isn't there either, and you have to open the app for it."""
 
     system: str
     source: str
     target: str
     files: tuple[tuple[str, str, int], ...]
     to_make: bool = False
+    waits: bool = False
 
 
 @dataclass
@@ -90,7 +92,7 @@ class AppWork:
     bundle the app last unpacked, with the value it has once it has unpacked this build's, set where a preset waits for
     that. `build` is the app's versionCode once the apps step has run. `later` says the app's own files weren't there, so
     its per-core and per-system files follow on a later run. `raw` holds your keys of the app's own (`apps.<app>.raw`) that
-    adb can write."""
+    adb can write, and `asked` everything there is for you to do in the app, what you were told before included."""
 
     key: str
     package: str
@@ -116,6 +118,7 @@ class AppWork:
     build: int | None = None
     later: bool = False
     raw: list[KeyChange] = field(default_factory=list)
+    asked: list[Asked] = field(default_factory=list)
 
 
 def _lost(dev: DeviceLike) -> bool:
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index 1956c4e..cf742bc 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -22,7 +22,7 @@ from reap.install.apply import NOT_ATTEMPTED
 from reap.install.grants import Grant
 from reap.install.plan import AppPlan
 from reap.install.step import CHANGES, AppsPlan
-from reap.run import DeviceRun, Outcome, StepPlan
+from reap.run import Asked, DeviceRun, Outcome, StepPlan
 from reap.settings.controller import ModePlan, apply_mode, plan_mode
 from reap.settings.copying import _copy, _planned_copies
 from reap.settings.files import AppWork, FileWork, Reads, _lost, rewrite, same, shown_name
@@ -177,6 +177,27 @@ def _folders(instructions: list[Instruction]) -> list[str]:
     return list(dict.fromkeys(instruction.folder for instruction in instructions if instruction.folder))
 
 
+def _open_first(work: AppWork, stored: StoredScan, files: list[FileWork]) -> str:
+    """What you do for an app to make the files it hasn't yet, in words."""
+    press = any(named_after_pad(stored.facts.places[file.place]) for file in files)
+    return f"open {work.key} once{', press any button on the pad' if press else ''} and leave it"
+
+
+def _asked(work: AppWork, stored: StoredScan | None, instructions: list[Instruction], recorded: dict[str, str]) -> list[Asked]:
+    """Everything there is for you to do in the app: a first run that needs you, then each instruction, whether or not an
+    earlier apply listed it (docs/topics/writing.md#what-is-yours-to-do)."""
+    files = [file for file in work.files if not file.present and not file.created]
+    got = []
+    if work.waits:
+        got.append(Asked(work.key, f"{work.waits.removeprefix(f'{work.key}: ')}", unseen=False))
+    elif (files and work.first_run == "pending") or any(copies.waits for copies in work.copies):
+        got.append(Asked(work.key, f"{_open_first(work, stored, files)}, then run reap apply", unseen=False))
+    for item in instructions:
+        text = f"{item.text} (it has {item.has})" if item.has is not None else item.text
+        got.append(Asked(work.key, text, unseen=not item.repeats, told=not item.repeats and recorded.get(item.label) == item.text))
+    return got
+
+
 def _to_move(work: AppWork, moving: bool) -> bool:
     """Whether apply moves any of the app's files: with --move-files (`moving`), what a place leaves, ROMs aside."""
     return moving and any(not folder.stays for folder in work.moves)
@@ -279,12 +300,15 @@ class SettingsStep:
         if closes:
             closing = join_and(closes)
             lines.append(f"  {'warning':<16} writing settings closes {closing}: save any game in progress first")
+        own = mode_plan.changes or any(work.files or work.copies or work.adopt or _to_move(work, moving) for work in works)
+        yours = any(work.instructions for work in works)
         return StepPlan(
             self.name,
             data=SettingsWork(mode_plan, works),
             lines=lines,
-            changes=mode_plan.changes
-            or any(work.files or work.instructions or work.copies or work.adopt or _to_move(work, moving) for work in works),
+            changes=own or yours,
+            asked=[each for work in works for each in work.asked],
+            waiting=yours and not own,
             failed=bool(problems),
             problems=problems,
             notes=list(dict.fromkeys(notes)),
@@ -363,12 +387,13 @@ class SettingsStep:
         if work.waits:
             work.notes.append(work.waits)
         work.notes = list(dict.fromkeys(work.notes))
+        every = [  # what the app starts with is asked for only to go back to it
+            item for item in wanted if isinstance(item, Instruction) and (item.label in recorded or not item.is_default)
+        ]
         work.instructions = [  # one that repeats every time, any other once for each text, and again after a reinstall
-            item for item in wanted
-            if isinstance(item, Instruction) and item.folder not in held
-            and (item.repeats or recorded.get(item.label) != item.text)
-            and (item.label in recorded or not item.is_default)  # what the app starts with is asked for only to go back to it
+            item for item in every if item.folder not in held and (item.repeats or recorded.get(item.label) != item.text)
         ]
+        work.asked = _asked(work, stored, every, recorded)
         work.folders = _folders(work.instructions)
         return work
 
@@ -651,9 +676,8 @@ class SettingsStep:
                 if file.created:  # rewrite starts it empty, or writes it whole
                     dev.shell(f"mkdir -p {shlex.quote(posixpath.dirname(file.path))}")
                 elif not file.present and not (work.first_run == "launch" and dev.exists(file.path)):
-                    place = self.apps.stored(key).facts.places[file.place]
-                    press = ", press any button on the pad" if named_after_pad(place) else ""
-                    message = f"{key}: {file.shown} doesn't exist yet; open {key} once{press} and leave it, then run again"
+                    first = _open_first(work, self.apps.stored(key), [file])
+                    message = f"{key}: {file.shown} doesn't exist yet; {first}, then run again"
                     outcomes.append(Outcome(True, message, pending=True))
                     continue
                 for folder in dict.fromkeys(change.folder for change in file.changes if change.folder):
diff --git a/src/reap/settings/system_files.py b/src/reap/settings/system_files.py
index 930ad10..9226edc 100644
--- a/src/reap/settings/system_files.py
+++ b/src/reap/settings/system_files.py
@@ -555,7 +555,7 @@ def _copied(
     if files:
         waits, first = folder.own and not folder.has(dev, place), work.mapping.first_run
         to_make = waits and folder.default and first is not None and first.asks == "nothing"
-        work.copies.append(Copies(system, source, place if into is None else f"{place}/{into}", tuple(files), to_make))
+        work.copies.append(Copies(system, source, place if into is None else f"{place}/{into}", tuple(files), to_make, waits and not to_make))
         if to_make:
             work.first_run = "launch"
         elif waits:
diff --git a/tests/test_by_hand.py b/tests/test_by_hand.py
new file mode 100644
index 0000000..9f8515a
--- /dev/null
+++ b/tests/test_by_hand.py
@@ -0,0 +1,65 @@
+"""`reap by-hand` and the reminders of it (docs/topics/writing.md#what-is-yours-to-do)."""
+
+import pytest
+
+from reap.appdata.mapping import ByHand, Mapping
+from tests.test_plan_apply_commands import device, run, web, workspace
+from tests.test_settings_flycast import on
+from tests.test_settings_step import melonds_bench
+
+ASPECT = "display.aspect = original, in its settings"
+
+
+@pytest.fixture
+def ppsspp_by_hand(monkeypatch):
+    """PPSSPP as an app whose every setting is by hand: what the settings step makes of a mapping is its own tests'."""
+    by_hand = Mapping("ppsspp", None, {}, by_hand=ByHand("in its settings"))
+    monkeypatch.setattr("reap.appdata.Apps.mapping", lambda self, app: by_hand if app == "ppsspp" else None)
+
+
+@pytest.mark.usefixtures("ppsspp_by_hand")
+def test_what_apply_listed_once_is_there_whenever_you_ask(tmp_path):
+    dev, net = device(), web()
+    before = run(workspace(tmp_path), ["by-hand"], dev, net)[1]
+    assert "`reap apply` still has changes of its own to make" in before and f"  check  {ASPECT}" in before
+    _code, applied = run(tmp_path, ["apply", "--yes"], dev, net)
+    assert applied.rstrip().endswith("`reap by-hand` lists what is yours to do, at any time")
+    code, plan = run(tmp_path, ["plan"], dev, net)
+    assert code == 0 and "nothing to do" in plan and ASPECT not in plan
+    assert "were listed before, and reap can't see whether they are done: `reap by-hand` lists them" in plan
+    state = (tmp_path / "var" / "devices" / "THOR0001" / "state.json").read_bytes()
+    dev.commands.clear()
+    for _time in range(2):
+        code, text = run(tmp_path, ["by-hand"], dev, net)
+        assert code == 0 and "\nppsspp\n" in text and f"  check  {ASPECT}" in text
+        assert "changes of its own" not in text and "\nobtainium\n  check  tap Continue in its Import apps dialog" in text
+    assert (tmp_path / "var" / "devices" / "THOR0001" / "state.json").read_bytes() == state
+    assert not [c for c in dev.commands if c.startswith(("mkdir", "settings put", "am ", "monkey", "sh "))]
+
+
+@pytest.mark.usefixtures("ppsspp_by_hand")
+def test_a_device_with_nothing_for_you_says_so(tmp_path):
+    config = "systems: {sony_playstation_portable: {enabled: false}}\nobtainium: {import: false}\n"
+    code, text = run(workspace(tmp_path, config=config), ["by-hand"], device(), web())
+    assert code == 0 and "THOR0001 (AYN TestThor): nothing for you to do" in text and "check:" not in text
+
+
+@pytest.mark.usefixtures("ppsspp_by_hand")
+def test_an_app_that_failed_is_not_passed_over_in_silence(tmp_path):
+    code, text = run(workspace(tmp_path), ["by-hand"], device(), web(ppsspp_min_sdk=40))
+    assert code == 1 and "an app may be missing here: `reap plan` says what" in text
+
+
+def test_a_pick_still_to_make_is_told_apart_from_what_reap_cant_check(tmp_path):
+    b = melonds_bench(tmp_path)
+    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
+    asked = b.step.plan(b.run, b.earlier).asked
+    assert [(each.unseen, each.told) for each in asked] == [(True, True), (False, False), (False, False), (True, True)]
+    assert asked[1].text == "pick /storage/emulated/0/ROMs as melonds's roms folder"
+
+
+def test_a_first_run_that_needs_you_is_yours_to_do(tmp_path):
+    b = on(tmp_path, pads=())
+    assert "open flycast once, press any button on the pad and leave it, then run reap apply" in [
+        each.text for each in b.step.plan(b.run, b.earlier).asked if not each.unseen
+    ]
````
